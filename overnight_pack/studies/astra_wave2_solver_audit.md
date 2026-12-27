# Splendor 4P Hybrid GTO — solver audit

**The highest-ROI improvement is bank-aware evaluation and color scarcity.** It gained **6.25 percentage points** across 1,920 paired, seat-rotated Championship games. The second priority is correcting the information leak in the CFR refinement.

The most important finding about T3 reserves is that **91.1% of genuinely unconverted first reserves never became affordable despite the player having another turn.** The primary problem is target selection and subsequent resource allocation.

## Verification status

I audited commit `967a190` and all seven requested files, plus the underlying rules, state representation and card database.

I reproduced the original results using the existing Rust probe and an independent, in-memory C++ implementation of the base-game solver. The independent implementation matched the published benchmarks, including their individual opening-action counts.

| Baseline | Original | Independent replay |
|---|---:|---:|
| P1 opening hot Take-3 | 335/360 | 335/360 |
| Seats reserving T3 | 1,218 | 1,218 |
| Recorded first T3 purchases | 326 | 326 |
| Blind T3 reserves | 59 | 59 |
| Hybrid Championship | 44% | 44% |
| Over-Builder | 32% | 32% |
| GTO Eval 1-Ply | 20% | 20% |
| Noble Hunter | 4% | 4% |

**Important limitation:** The workspace is read-only. Cargo could not open `target/debug/.cargo-lock`, and the approval system rejected the isolated build and Cargo execution requests with `approval request failed`. I ran the existing compiled Rust test suite successfully, **7/7 passed**, but could not compile the proposed Rust changes. All experimental results below are independent replay measurements. I have left the production source unchanged.

---

# 1. Why 73.2% of first T3 reserves go unbought

## 1.1 The probe contains a measurement bug

[`t3_reserve_probe.rs:105–123`](engine/src/bin/t3_reserve_probe.rs#L105) assigns a sentinel ID to blind reserves.

```diff
- seat_first_cid[p] = Some(255);
+ seat_first_cid[p] = state.decks[2].last().copied();
```

The actual purchase comparison subsequently checks the real card ID against `255`, which cannot match any base-game T3.

The replay recovered four previously uncounted purchases.

| Corrected outcome | Seats | Share |
|---|---:|---:|
| Bought the reserved T3 | 330 | 27.09% |
| Subsequently affordable, never purchased | 67 | 5.50% |
| Had another turn, never affordable | 809 | 66.42% |
| No subsequent turn | 12 | 0.99% |
| **Total** | **1,218** | **100%** |

The corrected unbought rate is **72.91%**.

This establishes that fixing blind-card tracking alone will barely change the headline result.

## 1.2 The solver reserves cards too far from completion

The original Rust probe reproduced these figures.

- First table-wide T3 reserve happens in round 5.77 on average.
- First individual T3 reserve happens in round 11.54.
- The reserving player averages 3.04 purchased cards and 2.69 VP.
- The selected visible T3 averages 4.15 VP and a 5.30-token deficit.

The instrumented replay reveals a steep conversion curve.

| Deficit before reserving | Reserved | Purchased | Conversion |
|---|---:|---:|---:|
| 0–3 | 219 | 133 | **60.7%** |
| 4 | 251 | 74 | 29.5% |
| 5 | 205 | 52 | 25.4% |
| 6 | 245 | 39 | 15.9% |
| 7 | 109 | 16 | 14.7% |
| 8+ | 189 | 16 | **8.5%** |

There were **453 first reserves with a deficit of at least six and no opponent within one token**. Only 66 were subsequently purchased.

The solver's blocking explanation cannot account for most abandoned cards. Of the 888 corrected misses, 734 occurred when no opponent was within one token at reservation time.

## 1.3 The policy prior and evaluation disagree

The main source is [`eval.rs:596–620`](engine/src/eval.rs#L596).

The current visible-reserve logit in base Splendor is:

\[
L_R=1+0.55V+0.75G+1.1\sum_{o\ne p}
\mathbf1[d_o\le1 \land V\ge2]
\]

Where \(V\) is the card VP and \(G\) indicates available gold.

**There is no term for the reserving player's own affordability.**

Consequently, two five-point cards with deficits of two and ten receive identical base reserve logits of 4.50.

Meanwhile, [`eval.rs:325–334`](engine/src/eval.rs#L325) evaluates held reserves using:

\[
R(d,V)=
\begin{cases}
0.30V/(1+0.5d)&d\le3\\
0&d=4,5\\
-0.30&d\ge6
\end{cases}
\]

Gold independently contributes +0.46 at lines 291–296.

A reserve with a pre-action deficit of six therefore receives gold, moves to deficit five, and contributes approximately **+0.46** before other board changes. Even an extremely distant reserve can contribute +0.16.

Other reinforcing effects include:

- **No reserve-slot opportunity cost.** Filling the third slot can eliminate future tactical reserves.
- **Unbounded demand from distant targets.** Lines 467–473 add `need × (1.2 + 0.35 × VP)` to wanted gems. A five-point card needing seven of one color contributes 20.65 before the later cap.
- **Rollout amplification.** Priors use temperature 1.65 at lines 694–704. [`is_mcts.rs:450–469`](engine/src/solver/is_mcts.rs#L450) then squares them, producing an effective rollout temperature of 0.825.
- **The 10-token constraint.** A card requiring 14 tokens needs at least four relevant permanent discounts before it can be purchased. The replay found 224 first reserves whose cost after existing bonuses exceeded ten.

## 1.4 Actual game example

In [`docs/gto_showcase_game.json`](docs/gto_showcase_game.json), seed 206:

| Round | P1 action | Deficit on reserved card 84 |
|---|---|---:|
| 16 | Reserve the four-point T3 | 6 before receiving gold |
| 17 | Buy a two-point T2 using both gold | 5 |
| 18 | Take three gems | 7 |
| 23 | Buy a different four-point T3 | 7 |
| 25 | Take three gems | 7 |

The solver assigned the original reservation **99.9% frequency**. Card 84 remained unpurchased through the end of the game.

This illustrates how a reservation can be valuable as a gold acquisition or denial action while the nominal target is abandoned. Conversion should remain a diagnostic metric alongside win rate.

---

# 2. Why Hybrid scores 44% in the Championship

## 2.1 The Championship is a separate 100-game experiment

[`splendor_100k.rs:27–30`](engine/src/bin/splendor_100k.rs#L27) defines three distinct studies.

| Study | Games | Hybrid decision procedure |
|---|---:|---|
| Archetype leaderboard | 100,000 | Fast strategy policies |
| Pure Hybrid self-play | 360 | 220 simulations, 160 CFR iterations, sampled |
| Championship | 100 | 400 simulations, 200 CFR iterations, deterministic |

The Championship uses `best_action()` at [`splendor_100k.rs:1530–1538`](engine/src/bin/splendor_100k.rs#L1530). Pure self-play samples the mixed policy at lines 995–1023.

That distinction matters when interpreting the effect of QRE temperature and low-frequency reserve decisions.

## 2.2 The seat rotation is biased

At lines 1511–1525:

```rust
let gidx = tid * 100 + g;
let gto_seat = gidx % 4;
```

With this machine's 14 workers, every local block starts in seat zero because `100 % 4 == 0`.

The reproduced distribution is:

| Hybrid seat | Games | Wins | WR |
|---|---:|---:|---:|
| P1 | 28 | 16 | 57.1% |
| P2 | 28 | 8 | 28.6% |
| P3 | 28 | 10 | 35.7% |
| P4 | 16 | 10 | 62.5% |

The three opponents also retain a fixed relative assignment. Noble Hunter occupies P4 in 84 games.

The sample is too small to treat these individual seat rates as stable estimates. Hybrid's original 44/100 result has an approximate 95% Wilson interval of **34.7–53.8%**.

## 2.3 The opponent policies explain much of the separation

The independent replay of the original 100-game Championship produced the following per-game averages.

| Metric | Hybrid | Over-Builder | 1-Ply | Noble Hunter |
|---|---:|---:|---:|---:|
| Final VP | **13.74** | 11.95 | 10.28 | 5.99 |
| Purchased cards | 10.95 | 13.44 | 13.85 | 6.76 |
| T1 purchases | 5.10 | 8.66 | 9.94 | 3.64 |
| T2 purchases | **5.38** | 3.92 | 3.76 | 2.99 |
| T3 purchases | 0.47 | **0.86** | 0.15 | 0.13 |
| Nobles | 0.28 | 0.76 | **0.86** | 0.07 |
| Reservations | 4.93 | 0.00 | 3.36 | 0.00 |
| Individual token discards | **0.34** | 2.53 | 1.87 | **26.32** |

**Hybrid's advantage is efficient T2 scoring and resource conversion.** Over-Builder remains competitive through its permanent discount engine, greater T3 acquisition and noble access.

Noble Hunter has a particularly serious policy defect.

At [`splendor_100k.rs:307–314`](engine/src/bin/splendor_100k.rs#L307), noble alignment increases demand for many cards simultaneously. Lines 480–490 let a saturated Take-3 achieve:

\[
1.9+3(0.72)+3(5)(0.62)-2.2=11.16
\]

Even while exceeding the token limit, this can outrank affordable purchases.

The replay found that Noble Hunter:

- Took gems while a purchase was available **13.71 times per game**.
- Averaged **2.17 completely resource-neutral take/discard turns**.
- Claimed only 0.07 nobles per game.

Its 4% result substantially reflects a malfunctioning archetype. It provides weak evidence about the strength of competent noble-focused play.

---

# 3. Ranked improvements and experimental results

I ran a separate paired experiment using **240 fresh boards × four rotations = 960 games per version**. All three opponent policies were frozen at baseline. Each opponent ordering appears equally often, and all variants share board and solver seeds.

The baseline scored **45.68%**.

| Rank | Change | Hybrid WR | Gain | Paired 95% interval | Original P1 hot-3 | Fresh P1 hot-3 |
|---:|---|---:|---:|---:|---:|---:|
| — | Baseline | 45.68% | — | — | 93.06% | 91.74% |
| 1 | Bank scarcity and choking | **51.56%** | **+5.89 pp** | +1.39 to +10.38 | 92.78% | 90.63% |
| 2 | Information-safe full-orbit CFR | 49.38% | +3.70 pp | −0.67 to +8.07 | 92.78% | 93.54% |
| 3 | Endgame and noble tactics | 48.13% | +2.45 pp | −0.98 to +5.88 | 93.06% | 91.74% |
| 4 | Reserve prior/eval alignment | 46.77% | +1.09 pp | −3.13 to +5.32 | 92.78% | 90.14% |
| 5 | Balanced MCTS rollouts and PUCT | 46.56% | +0.89 pp | −3.38 to +5.15 | 93.06% | 91.74% |
| | **All five combined** | **52.86%** | **+7.19 pp** | **+2.68 to +11.70** | **93.89%** | **92.15%** |

The original calibration sample contains 360 openings. The fresh sample contains 1,440 additional openings.

Intervals use paired differences clustered by board, with the four rotations averaged within each board. They are approximate and unadjusted for multiple comparisons.

**Only the bank change demonstrated a clearly replicated individual gain.** The other rankings are experimental point estimates with substantial uncertainty.

A second independent 960-game bank experiment returned 52.45% versus 45.83%. Pooling both experiments gives:

| | Baseline | Bank-aware |
|---|---:|---:|
| Games | 1,920 | 1,920 |
| Win rate | 45.76% | **52.01%** |
| Paired gain | | **+6.25 pp** |
| Approximate 95% interval | | **+3.08 to +9.42 pp** |

---

# 4. Exact changes to test in Rust

The formulas below describe the measured base-game variants. Initially restrict them to `state.expansions.mask() == 0` and keep the existing expansion behavior intact.

## #1 — Bank-aware evaluation and choking

**Files:** [`eval.rs:188–219`](engine/src/eval.rs#L188), [275–334](engine/src/eval.rs#L275), [572–595](engine/src/eval.rs#L572).

The current evaluator measures board demand but barely considers whether the bank can provide the required gems. The distinction between a bank containing four tokens and one containing three is especially valuable because `TakeTwo` becomes illegal below four.

Define:

\[
n_{pc}(i)=\max(0,cost_{ic}-bonus_{pc}-gems_{pc})
\]

For every held reserve, apply a bank-shortage penalty:

\[
S_i=\max\left(0,\sum_c\max(0,n_{pc}(i)-bank_c)-gold_p\right)
\]

```rust
score -= 0.24 * (shortage.min(3) as f64);
```

For each color held by the player with at most two remaining in the bank, compute:

\[
B_c=(3-bank_c)
\max_{\substack{i\ visible\\d_i\le2\\cost_{ic}>bonus_{pc}}}
0.04(1+VP_i)
\]

Add:

```rust
score += scarcity_bonus.min(0.65);
```

For Take-3 and Take-2 priors, award the maximum applicable opponent denial bonus when the take fits within the token cap.

| Condition | Logit increase |
|---|---:|
| Take the last token needed for an opponent's one-token deficit | +0.65 |
| Reduce a stack from ≥4 to <4 when an opponent needs a double | +0.35 |
| Opponent would reach 15 VP | Multiply by 2 |

Require a visible card worth at least two VP with all remaining colored demand concentrated in that color. Discount by opponent turn distance:

\[
\Delta L=\max_o\frac{B_o}{1+0.25((o-p+3)\bmod4)}
\]

The pure self-play reserve experiment also improved.

| Metric | Baseline | Bank-aware |
|---|---:|---:|
| Seats making a first T3 reserve | 1,218 | 1,120 |
| First T3 purchases | 330 | 329 |
| Conversion | 27.09% | **29.38%** |
| Average visible deficit | 5.30 | **4.87** |
| Average reservation round | 11.54 | **13.75** |

This is my first implementation choice.

## #2 — Correct the CFR information leak and complete the orbit

**Files:** [`cfr.rs:164–201`](engine/src/solver/cfr.rs#L164), [216–252](engine/src/solver/cfr.rs#L216), [329–379](engine/src/solver/cfr.rs#L329), [`hybrid.rs:284–285`](engine/src/solver/hybrid.rs#L284), [`state.rs:269–299`](engine/src/state.rs#L269).

This is the most significant game-theoretic correctness defect.

MCTS determinizes hidden information. CFR subsequently does this:

```rust
let mut s1 = root_state.clone();
apply_action(&mut s1, cand.action);
```

A visible purchase or reserve reveals the actual next card through the real deck. Opponents' private reserves also enter subsequent evaluation.

I isolated the issue by keeping every MCTS action value fixed and reversing only unseen deck order.

| Opening sensitivity test | Baseline CFR | Revised CFR |
|---|---:|---:|
| Changed candidate EVs | 360/360 | 0/360 |
| Changed mixed frequencies | 360/360 | 0/360 |
| Changed top action | 25/360 | 0/360 |
| Changed sampled action | 31/360 | 0/360 |

### Tested subgame design

1. Sort each hidden deck/reserve pool before its deterministic shuffle.
2. Draw three common determinizations per root using `seed ^ 0x434652`.
3. Evaluate every candidate against those same three worlds.
4. Expand all three opponents with branching `3 × 2 × 2`.
5. Average continuation utilities across worlds before the final root regret solve.

```diff
- let child = build_opponent_subtree(&s1, &cand.q_values, 2, model);
+ let child = build_opponent_subtree(&s1, &cand.q_values, 3, model);

- let branch = if opp_plies_left >= 2 { 3 } else { 2 };
+ let branch = if opp_plies_left == 3 { 3 } else { 2 };

- let iter_weight = (tf / (tf + 1.0)).powi(2);
+ let iter_weight = tf * tf;

- let qre_tau = 0.0055;
+ let qre_tau = 0.0035;

- root_avg_strat[i] = 0.55 * cfr_avg_strat[i] + 0.45 * qre_p;
+ root_avg_strat[i] = 0.75 * cfr_avg_strat[i] + 0.25 * qre_p;
```

Retain the measured 65% MCTS / 35% leaf blend and the 0.025 QRE cutoff.

### Remaining theoretical limitations

- `cfr.rs:81–115` passes `reach_weight` recursively but never uses it in the regret update.
- The `max(0.05)` reach floor therefore currently has no effect on regret.
- The RM+ floor discards negative regrets.
- The existing iteration weight approaches one, giving nearly uniform late iterations.
- `cfr.rs:261` computes the best shortlisted root utility minus mixed root utility. This is a **local deviation gap**, not an exploitability certificate for the entire four-player game.

The tested revision removes the direct deck-order leak and adds the missing opponent. Its independent continuations still approximate imperfect-information equilibrium. A full infoset-consistent multiplayer CFR implementation would require shared policies across observationally equivalent histories.

## #3 — Endgame tie-break, Maxⁿ safety and noble sniping

**Files:** [`eval.rs:267–273`](engine/src/eval.rs#L267), [336–354](engine/src/eval.rs#L336), [395–404](engine/src/eval.rs#L395), [`endgame.rs:77–123`](engine/src/solver/endgame.rs#L77), [206–265](engine/src/solver/endgame.rs#L206).

### The terminal tie-break is already correct

[`state.rs:215–263`](engine/src/state.rs#L215) ranks players by VP, then fewer purchased cards, then splits exactly tied payoffs.

The problem is cutoff evaluation. At round 22+, a permanent bonus still contributes approximately 1.75–2.18 raw score, while the card-count penalty is only 0.12.

The evaluator can prefer a larger engine in a tied race even when extra development cards lose the terminal tie-break.

### Tested late-game formula

When `max_points >= 13`:

- Remove the permanent-engine contribution.
- Replace the existing card-count penalty with `−0.24 × card_count`.
- For players tied at the highest VP, subtract another `0.50 × excess_cards`, relative to the smallest engine among the leaders.

Keep exact terminal payoffs untouched.

### Maxⁿ corrections

The inherited bound at `endgame.rs:230–247` requires particular care. A constant-sum sibling cutoff can be valid against a different maximizing player. Applying that bound through same-player discard or noble decisions can incorrectly prune a better continuation.

The tested changes used:

```diff
- max_depth.saturating_sub(1)
+ max_depth.saturating_sub(u8::from(next.current_player != p0))

- let child_bound = 1.0 - best_val[p].max(0.0);
+ let child_bound = 1.0;

- if best_val[p] >= upper_bound - 1e-6 || best_val[p] >= 0.9999 {
+ if best_val[p] >= 1.0 {
      break;
  }
```

Additional measured settings:

- Allocate `18_000 / root_actions.len()` nodes per root action per determinization.
- Reset the node count per root action.
- Search every legal final-round action within the budget.
- Avoid caching budget-exhausted evaluations.
- Sample final-round deck uncertainty when another seat still acts.

Endgame changes alone achieved **48.07%**, a gain of 2.40 points.

### Noble sniping

At [`eval.rs:524–564`](engine/src/eval.rs#L524), immediate win detection uses printed card VP. A zero-point card triggering a noble can win the game but receive no corresponding finishing bonus.

When the table leader has at least ten VP, compute the colors that complete a noble exactly.

```rust
if completes_noble {
    logit += 3.0;
    if my_vp + card.points < 15 && my_vp + card.points + 3 >= 15 {
        logit += 5.0;
    }
}
```

Give a visible reservation +4.0 when an opponent can afford the card immediately and its bonus would complete a noble and reach 15.

Use the maximum threat across opponents.

The combined endgame/noble variant reached **48.13%**. The independent measured contribution of the noble extension was small. Broad noble-proximity inflation performed worse in the exploratory games.

## #4 — Align reserve selection, holding value and gem demand

**Files:** [`eval.rs:325–334`](engine/src/eval.rs#L325), [467–473](engine/src/eval.rs#L467), [596–620](engine/src/eval.rs#L596).

Define:

- \(d'\) as the deficit after receiving available gold.
- \(K\) as total discounted cost before using held tokens.
- \(r\) as the number of currently occupied reserve slots.

Replace the existing visible-reserve logit with:

\[
\begin{aligned}
L_R={}&1+0.75G+
0.55V e^{-0.32\max(0,d'-1)}\\
&-0.18\max(0,d'-3)\\
&-0.70\mathbf1[K>10]\\
&-0.35\mathbf1[r=2]+T
\end{aligned}
\]

For cards worth at least two VP, let \(T\) be the maximum opponent threat.

| Opponent condition | \(T\) |
|---|---:|
| Immediately affordable and wins | 4.50 |
| Immediately affordable | 1.10 |
| One token away | 0.35 |
| Otherwise | 0 |

Replace held reserve evaluation with:

\[
R(d,V)=
\frac{0.38V}{1+0.65d}
-0.14\max(0,d-2)
-0.50\mathbf1[K>10]
\]

Subtract 0.20 once when all three reserve slots are occupied.

Replace distant reserved-card gem demand with:

```rust
if def > 0 {
    let w = (1.2 + 0.35 * card.points as f64) / def as f64;
    wanted_gems[c] += w * need.min(2) as f64;
}
```

**Experimental warning:** This variant reduced extremely distant reservations but produced more blind reservations. Its pure self-play first-T3 conversion was 257/979, or 26.25%, and its Championship improvement was statistically inconclusive.

I would keep this as an isolated experiment. The bank-aware change provides stronger evidence for improving reserve behavior.

## #5 — Symmetric rollout horizons and availability-aware PUCT

**Files:** [`is_mcts.rs:233–309`](engine/src/solver/is_mcts.rs#L233), [392–469](engine/src/solver/is_mcts.rs#L392), [`hybrid.rs:275–284`](engine/src/solver/hybrid.rs#L275).

The existing rollout consumes 14 **actions**. In a four-player game, this can provide two players an extra main turn. Discard and noble micro-phases further distort the horizon.

The tested revision:

1. Retains the existing solver unchanged for roots in round one.
2. Completes outstanding same-player micro-phases before static evaluation.
3. Evaluates after 12 and 16 completed main turns.
4. Uses the following value vector:

\[
V=0.60V_{\text{static}}+0.20V_{12}+0.20V_{16}
\]

Terminal states use their actual payoff vector.

For PUCT, replace the availability-clamped expression with:

```rust
let u = config.c_puct * edge.prior
    * (edge.avail as f64).sqrt()
    / (1.0 + edge.visits as f64);
```

Keep `c_puct = 1.45`. Determinize before evaluating an unvisited root edge instead of cloning the real hidden state.

### Why preserve the original opening search?

The unrestricted balanced version scored 49.22% in the Championship, but fell to **87.99%** on the fresh opening sample. It fails your calibration requirement.

The round-one-preserving version passed both opening samples and scored 46.56%.

There is also a structural SO-ISMCTS issue at lines 302–309. A single `child` per action merges histories with distinct publicly revealed replacement cards. Explicitly splitting those observations is theoretically cleaner, but the tested split version dropped to **39.69%** at 400 simulations. It fragmented the search budget too aggressively.

I would retain the current tree structure at this budget while testing the balanced horizon independently.

---

# 5. Required regression and benchmark discipline

## Turn-1 calibration

Use the existing hot-color classifier unchanged at [`splendor_100k.rs:86–132`](engine/src/bin/splendor_100k.rs#L86).

The original seed schedule on this machine can be reproduced independently of runtime worker count:

```rust
let seed = 42_000_001u64
    + (i % 14) as u64 * 100_000
    + (i / 14) as u64;
```

Use the original configuration:

```rust
SolveConfig {
    simulations: 220,
    cfr_iterations: 160,
    threads: 1,
    use_endgame_solver: true,
    seed: seed * 31,
}
```

Sample using the first RNG draw from `seed ^ 0xD1B5_4A32_D192_ED03`.

| Regression gate | Minimum | Combined replay |
|---|---:|---:|
| Original 360 deals | 324 | **338** |
| Fresh 1,440 deals starting at seed 51,000,000 | 1,296 | **1,327** |

Every ranked variant passed both observed thresholds. The reserve-only variant cleared the fresh threshold by just two decisions, so it deserves particular caution.

## Championship rotation

Replace the thread-dependent seat allocation at `splendor_100k.rs:1511–1525` with a board-index-based schedule.

```rust
let board_idx = game_idx / 4;
let hybrid_seat = game_idx % 4;
let board_seed = 86_000_000 + board_idx as u64;
let permutation = board_idx % 6;
```

Cycle through all six permutations of the three opponents, then rotate all four players around the same board. Keep the baseline opponents frozen, especially GTO Eval 1-Ply, which otherwise inherits changes to `eval.rs`.

The measured main comparison used board indices 600–839. The bank replication used 1200–1439. Solver seeds were `88_000 + game_idx * 1_000 + step`, with separate opponent RNG streams seeded from `13 * board_seed + role_id`.

## Cargo verification

The current [`lib.rs:138–179`](engine/src/lib.rs#L138) solver test checks finite features, legal output, probability normalization and equity normalization across presets. It does not test calibration, decision quality, hidden-information invariance or tie-break strategy.

The following remain necessary before treating these variants as Rust-verified:

```bash
cargo test --offline --manifest-path engine/Cargo.toml
cargo test --release --offline --manifest-path engine/Cargo.toml
```

Add dedicated regressions for blind T3 identity, tied VP with unequal purchased-card counts, noble-triggered wins, same-player endgame micro-phases, identical public states with reordered hidden decks, and both opening calibration samples.

---

# Final recommendation

| Priority | Decision |
|---|---|
| **Bank scarcity** | Implement first. Strongest replicated evidence. |
| **CFR information safety** | Implement next. Corrects a demonstrated hidden-information defect. |
| **Endgame and noble tactics** | Implement with targeted tactical regression tests. |
| Reserve alignment | Keep experimental. Watch blind-reserve substitution. |
| Balanced MCTS | Preserve opening behavior. Benchmark additional simulation budgets. |

The combined replay reached **52.86% Championship WR with 93.89% original Turn-1 calibration**, compared with 45.68% and 93.06% for its paired baseline.

My strongest recommendation is to start with bank scarcity. It captured most of the combined improvement independently, increased first-T3 conversion, and replicated on a second board set.

The existing Hybrid solver is a competitive, approximate four-player search policy. Its current CFR implementation and reported epsilon-Nash metric do not establish GTO convergence. The next release should distinguish empirical playing strength from equilibrium guarantees.

