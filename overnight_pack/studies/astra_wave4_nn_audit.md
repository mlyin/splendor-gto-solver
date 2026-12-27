## Verdict

**Retrain from scratch with a 128-wide, 2-block ResNet, approximately 250,000 Base 4p positions, legal-action masking, and substantially more conservative neural search weights.**

The current checkpoint is severely undertrained. I inspected both saved training generations and found:

| Metric | Current checkpoint |
|---|---:|
| Total training positions | 1,626 |
| Base 4p positions | **243** |
| Base 4p games | **2** |
| Median positive Base regret | 0.000802 |
| Neural reserve probability on both saved openings | ~37.5% |

Both saved Base opening targets actually favor reserving at >90%. They predate the upgraded heuristic solver. **Do not reuse these trajectories or warm-start from this checkpoint.** The compiled `splendor-cli` also predates the latest solver upgrade. Rebuild it first.

## 1. Pipeline audit

| Component | Finding | Priority |
|---|---|---|
| `eval.rs:13–143` | Feature dimensions and rotation are correct. Board features omit card costs by color, bonus color and explicit turn phase. The network cannot reliably distinguish opening gem demand. | **Critical** |
| `eval.rs:130,349` | `raw_player_scores()` incorporates opponents' private blind reservations into the final six features, despite earlier visibility filtering. | **High** |
| `types.rs:354` | No simultaneous Base legal-action collisions found. Discard and Noble indices overlap across mutually exclusive phases. Expansion double-gold and Stronghold collisions exist. | Medium |
| `train_selfplay.py:115` | Policy CE normalizes over all 256 logits. Rust normalizes over legal actions only. | **Critical** |
| `splendor_cli.rs:226` | Serialization drops probabilities ≤0.0001, making exact legal masks unrecoverable from existing trajectories. | **Critical** |
| Value rotation | Correct throughout. I verified consistent absolute winners across all 243 saved Base rows after reversing rotation. | Pass |
| `train_selfplay.py:123` | Tiny positive regrets averaged over 256 outputs produce negligible useful supervision. | High |
| `nn_bridge.rs:216` | Regret predictions are computed but never consumed by search. | High |
| `export_weights.py:19` | Six-decimal rounding introduces unnecessary numerical error. Architecture and row-major layout otherwise match. | Medium |
| `train_selfplay.py:70` | Silently truncates training data to the latest 100,000 positions. | **High** |
| `hybrid.rs:187,279` | Loading a model reduces rollout depth from 14 to 8 and endgame budget from 18,000 to 2,500. This handicaps neural comparisons. | **Critical** |

One additional CFR issue: `cfr.rs:113–131` propagates `reach_weight` without using it in regret updates. Its exported regret is a positive root EV advantage, not accumulated counterfactual regret. Treat this as approximate strategy distillation.

## 2. Recommended checkpoint configuration

My concrete first production candidate is below. An exact empirical optimum requires controlled experiments.

| Parameter | Recommendation |
|---|---|
| Dataset | **2,048 fresh Base 4p games**, approximately 230–250k positions |
| Teacher | Latest Hybrid GTO heuristic, no neural weights |
| Teacher search | 400 simulations, 200 CFR iterations, endgame enabled |
| Split | 1,792 training / 128 validation / 128 test games |
| `hidden_dim` | **128** |
| `num_blocks` | **2** |
| Input / outputs | 224 → 256 policy, 4 value, 256 regret |
| Optimizer | AdamW, weight decay `1e-4` |
| Batch size | 512, MPS FP32 |
| Epochs | 24 maximum, early stopping patience 4 |
| Learning rate | 2-epoch warmup to `1e-3`, cosine decay to `3e-5` |
| Gradient clipping | 1.0 |
| Value target | **60% terminal payoff + 40% solver equity** |
| Replay cap | 300,000 minimum |

Use equal sample weights for the initial frozen-teacher dataset. Reject unfinished games before assigning terminal outcomes.

### Improve features without changing the JSON schema

Repurpose the 24 unused Base city features at indices `194:218`:

- 5 normalized board color-demand values.
- 5 normalized Noble color-demand values.
- 5 active-player missing gem demand values.
- 5 opponent purchase-threat values by color.
- 4 turn-phase indicators.

Additionally, reuse the 12 inactive Base Stronghold board channels for normalized card bonus colors. Filter private opponent reservations from the race features.

Keep `FEATURE_DIM=224`, regenerate all trajectories, and version the checkpoint name to distinguish the new feature semantics.

## 3. Correct training loss

In `splendor_cli.rs`, serialize **every legal policy index**, including zero-frequency actions, using the existing `[index, probability]` format. This preserves the JSON schema.

Build the Boolean mask from those indices. Never derive legality from `pol > 0`.

```python
# legal: [B, 256] bool
masked = p_logits.float().masked_fill(~legal, -1e9)
log_p = F.log_softmax(masked, dim=-1)

p_loss = -(pol * log_p).sum(-1).mean()
v_loss = -(val * F.log_softmax(v_logits.float(), -1)).sum(-1).mean()

r_target = (reg * 1000.0).clamp(max=5.0)
r_err = F.smooth_l1_loss(r_pred, r_target, reduction="none")
r_loss = ((r_err * legal).sum(-1) / legal.sum(-1).clamp_min(1)).mean()

loss = p_loss + 1.5 * v_loss + 0.05 * r_loss
```

Validate nonempty legal masks and normalized targets when loading data. Divide regret predictions by 1,000 in Rust if exposed in original payoff units. Keep regret predictions out of search until independently validated.

For MPS throughput, avoid three `.item()` synchronizations per batch and accumulate detached metrics on-device until epoch completion.

## 4. Rust search integration

The current coefficients are implemented correctly, with an important distinction. IS-MCTS's actual leaf evaluation includes rollout blending, and CFR's neural leaf is subsequently blended with its MCTS anchor.

| Component | Current | Recommended initial |
|---|---:|---:|
| Neural policy / heuristic prior | 70 / 30 | **30 / 70** |
| Neural / heuristic static value | 75 / 25 | **35 / 65** |
| CFR neural / heuristic leaf | 100 / 0 | **30 / 70** |
| CFR MCTS anchor / response leaf | 65 / 35 | Keep |
| Rollout depth | 8 | **14** |
| Rollout weight | 0.30 | **0.40** |
| Endgame | Neural, 2,500 budget | **Heuristic, 18,000 budget** |
| First-round search | Neural enabled | **Heuristic only initially** |

The first-round fallback protects the existing opening calibration while the network proves its strength elsewhere.

### Inference optimization

- Add `evaluate_value_only()` for IS-MCTS and CFR leaves.
- Compute only legal policy rows during prior evaluation.
- Skip the regret head during search.
- Reuse residual scratch buffers instead of allocating two vectors per block.
- Validate every loaded layer dimension and reject invalid weights.

| Architecture | Full forward MACs | Value-only MACs |
|---|---:|---:|
| Current 256 × 2 | 451,584 | 320,512 |
| **Recommended 128 × 2** | **160,256** | **94,720** |

That is **4.77× less arithmetic per value evaluation** compared with today's full forward. Actual wall-clock speedup needs benchmarking.

## 5. Acceptance gates

**Parity:** Remove six-decimal rounding and export full FP32 values. My independent NumPy comparison of the existing `.pt` and JSON weights across all 243 Base positions produced these maximum absolute differences:

| Output | Maximum difference |
|---|---:|
| Policy logits | 0.0000401 |
| Value logits | 0.0000132 |
| Regret predictions | 0.0000208 |

These pass the numerical threshold in simulation. Require native Rust versus PyTorch parity below `1e-4` across 1,000 held-out positions before promotion.

**Playing strength:** The existing CLI arena faces three greedy opponents and cannot establish superiority against Hybrid GTO. Run 25 unseen boards × four seat rotations, with two neural Hybrid seats and two heuristic Hybrid seats, identical search budgets and fractional tie scoring. Target >50% neural win share and report a board-clustered confidence interval. A narrow 100-game victory is preliminary evidence.

**Turn-1:** Require ≥90% Hot-Take3 on both existing calibration sets. The recorded upgraded heuristic benchmarks are 95.83% over 360 deals and 93.75% over 1,440 fresh deals. Also measure the neural-enabled opening separately.

**Bottom line:** Fix feature information loss, legal masking, stale teacher data and unequal search budgets first. Those are the largest identifiable obstacles to beating the heuristic solver.

This was a read-only audit. Native PyTorch initialization failed with an Xbyak error in this environment, so I could verify checkpoint arithmetic independently but could not run native MPS training, Rust parity or the 100-game tournament. The proposed hyperparameters and blends remain experimental.

