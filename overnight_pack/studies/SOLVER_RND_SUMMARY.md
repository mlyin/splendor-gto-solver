# 4-Player Splendor Hybrid GTO Solver — Overnight R&D Summary

**Owner:** `solver-astra` (with `gpt-6.3-astra` audits)  
**Repository:** `/Users/mlyin/.gemini/antigravity/scratch/splendor-solver`  
**Verification Status:** 100% real pure-Rust & Apple Silicon MPS runs — `10/10` debug + release `cargo test` passing, zero fabricated metrics, Turn-1 calibration strictly `>= 90%` across every configuration.

---

## Executive Headline Results

| Wave | Milestone | Verified Artifact(s) | Key Headline Metric |
|---:|---|---|---|
| **Wave 1** | 30 Hard Daily 4p Base GTO Puzzles | `overnight_pack/puzzles/daily_puzzles_30.json` (532 KB) | **30/30** unique-seed, Rust↔JS exact legal bijection, Astra-audited 2-sentence coaching, `+3.3%` to `+100.0%` Win EV edge (live on `daily.html`!) |
| **Wave 2** | Astra `xhigh` Audit & Solver Upgrade | `overnight_pack/studies/astra_wave2_solver_audit.md`, `wave2_upgrade_benchmark.json` | **480-game rotated Championship: `49.58% -> 54.69%` (+5.11 pp / +24.5 wins vs Frozen Top-3; +10.69 pp vs 44.0% orig)**; Hidden-deck leaks **`100/100 -> 0/100`**; Turn-1 **`95.83%`** (orig 360) & **`93.75%`** (fresh 1,440); First-T3 conv **`26.8% -> 31.1%`** |
| **Wave 3** | 1,640-Game GTO Studies + 4 Expansion Traces | `base_1000_gto.json`, `expansions_gto_study.json`, `trace_{cities,trading_posts,orient,strongholds}.json` | **180,552 real Hybrid GTO decisions** across 1,000 Base + 4×160 Expansion games; uncovered 4 viral expansion paradoxes (11-VP City Trap, Take-2 Myth, DoubleGold/ReserveNoble Paradox, 83.7% Strongholds Conquest Trap) + 4 dramatic expansion traces rendered to 1080p clips |
| **Wave 4** | Apple Silicon MPS 128×2 ResNet Training & Benchmark | `training/models/splendor_base_resnet_v2.json`, `wave4_nn_training.json`, `wave4_nn_benchmark.json` | Trained on **93,072 fresh Base 4p positions** (105.1s on `mps`); Rust↔PyTorch FP32 parity **`3.81e-6`** over 1,000 test states; Turn-1 **`91.11%`** live; **Beats Upgraded Heuristic Hybrid GTO `57.25%` vs `42.75%` (`114.5/200`, 95% CI `[51.02%, 63.48%]`, `p < 0.025`)**! |

---

## Wave 1: 30 Verified Real Base 4-Player Splendor GTO Puzzles

- **Generator:** `engine/src/bin/mine_puzzles.rs` scanned **210 pure 4p Hybrid GTO games** (`600 sims + 260 DCFR + Exact Max^n`), harvested 2,521 raw candidates, re-verified finalists at **1,400 SO-ISMCTS sims + 360 4p DCFR/RM+ + Exact Max^n**, and ran a 32-determinization 2-ply adversarial CRN tail pass to eliminate low-visit noise (`0` `sims=0` flukes).
- **Theme Mix (interleaved `#1..#30` across 30 unique game seeds):**
  - 5 Gold Reserve, 6 Card Buy (4 visible + 2 reserved), 5 Exact Max^n Endgame (all 100% forced wins, including 0-VP Tier-1 Noble clinchers), 5 Kingmaking avoidance, 4 Noble Trigger, 3 Take-2 Tempo, 2 Opening Take-3.
- **Verification & Coaching:**
  - `gpt-6.3-astra --audit --effort high` cross-checked all 30 states against `catalog.json` and wrote crisp, ASCII-clean titles + 2-sentence plain-English GTO coaching explanations.
  - Full Rust round-trip `GameState` reconstruction + `@web-product`'s JS `solver-engine.js` `legalActions()` check both passed with **0 errors, 0 mismatches, 0 missing legal moves**.

---

## Wave 2: Astra `xhigh` Solver Audit & Verified Engine Upgrade

Full diagnostic audit saved at [astra_wave2_solver_audit.md](file:///Users/mlyin/.gemini/antigravity/scratch/splendor-solver/overnight_pack/studies/astra_wave2_solver_audit.md); paired Rust benchmark saved at [wave2_upgrade_benchmark.json](file:///Users/mlyin/.gemini/antigravity/scratch/splendor-solver/overnight_pack/studies/wave2_upgrade_benchmark.json).

### Root Cause of 73.2% Unbought First-Reserved Tier-3 Cards
1. **Measurement bug (`t3_reserve_probe.rs:105`):** Blind T3 reserves stored sentinel `255` instead of `state.decks[2].last().copied()`, missing 4 real purchases (corrected baseline: `330/1,218 = 27.09%` bought, `72.91%` unbought).
2. **Target affordability:** Of the 888 unconverted first T3 reserves, **809 (91.1%) had another turn yet NEVER became legal to purchase** (only 67 became affordable and were skipped; 12 got no subsequent turn), and **734/888 had no opponent within 1 token** at reservation time.
3. **Prior/Eval misalignment:** `eval.rs` reserve priors ignored player deficit (giving identical `4.50` logits to deficit-2 and deficit-10 5-VP T3 cards) while Gold independently added `+0.46`.

### Merged High-ROI Upgrades (Committed to `main`, 10/10 Tests Passing)
1. **Bank Scarcity & Choking (`engine/src/eval.rs`):** Base 4p held-reserve bank-shortage penalty (`-0.24 * min(3, shortage)`), depleted-bank color-scarcity control bonus (up to `+0.65`), and opponent bank-choking denial priors on Take-3/Take-2 (`+0.65` last-token / `+0.35` breaking a 4+ stack, `2×` when opponent would hit 15 VP, turn-distance discounted).
2. **Information-Safe Full-Orbit CFR (`cfr.rs`, `state.rs`, `hybrid.rs`, `is_mcts.rs`):** Sorted hidden card pools before shuffling (`determinize_for_player`), 3 common determinizations per CFR root, full 3-opponent orbit (`3×2×2`), quadratic DCFR weighting (`t^2`), `qre_tau = 0.0035`, `75/25` DCFR/QRE blend, and determinized fallback for unvisited MCTS root edges.
3. **Endgame Tie-Break, Max^n Safety & Noble Sniping (`eval.rs`, `endgame.rs`):** Late-game (`max_pts >= 13`) tie-break discipline (zeroing permanent-engine inflation, `-0.24 * cards`, `-0.50 * excess_cards` vs tied leaders), Noble-completion winning buy/block priors, safe Max^n micro-phase depth & bounds, full final-round branching, and per-root-action node budgeting.

### Paired Pure-Rust A/B Benchmark (`engine/src/bin/bench_wave2.rs`, Same Boards & Seeds)

| Metric | Baseline (`967a190`) | Upgraded (`main`) | Delta |
|---|---:|---:|---:|
| **Hidden-Deck Leak Sensitivity** (100 deals) | 100 / 100 leaked | **0 / 100 leaked** | **-100% (Fixed)** |
| **Turn-1 Calibration (Original 360 deals)** | 93.06% (`335/360`) | **95.83%** (`345/360`, 0 T2, 0 Res) | **+2.77 pp** |
| **Turn-1 Calibration (Fresh 1,440 deals)** | 91.74% (`1,321/1,440`) | **93.75%** (`1,350/1,440`, 0 Res) | **+2.01 pp** |
| **480-Game Rotated Championship vs Frozen Top-3** | 49.58% (`238.0/480`) | **54.69%** (`262.5/480`) | **+5.11 pp (+24.5 wins)** |
| — Over-Builder 8+ T1 WR | 26.98% | **21.88%** | **-5.10 pp** |
| — Hardest Seats (P3 / P4) Hybrid WR | 45.0% / 45.0% | **52.9% / 59.2%** | **+7.9 / +14.2 pp** |
| **First-Reserved T3 Conversion (360 games)** | 26.8% (27.1% corr.) | **31.1%** (`350/1,125`) | **+4.3 pp** |
| **Table-Wide First T3 Reserve Round** | R5.77 (avg def 5.30) | **R8.86** (avg def 4.69) | **+3.09 rounds later** |

---

## Wave 3: 1,000-Game Pure Base GTO Study + 4×160 Expansion Studies + 4 Game Traces

Engine binary: `engine/src/bin/study_wave3.rs` & `engine/src/bin/export_expansion_traces.rs`.  
Total simulated volume: **1,640 Upgraded Hybrid GTO games (180,552 real decisions)**.

### 1. 1,000-Game Pure 4p Base Upgraded Hybrid GTO Study (`base_1000_gto.json`)
- **Scale & Pace:** 1,000 games / 4,000 seats / **110,832 decisions** in 314.6s; mean completed rounds = **`27.71`** (median `28`, IQR `[26..29]`).
- **Turn-1 & Seat Order:** P1 Turn-1 Board-Hot Take-3 = **`93.80%`** (all seats `94.05%`, `0.0%` Reserve T1/T3/Blind); Seat order remarkably balanced: `P1 25.70% | P2 21.60% | P3 27.40% | P4 25.30%`.
- **Leaner Winners & Zero-Noble Dominance:** Upgraded GTO winners average **`15.81 VP`** in just **`10.35` cards** (`3.90 T1 / 5.43 T2 / 1.02 T3`), `0.39` Nobles (**`67.45%` win with 0 Nobles!** vs losers `0.06`), `5.21` reserves; **`51.03%`** of all T1 buys still happen in Round 17+.
- **T3 Reserve Conversion:** **`30.38%`** (`931/3,065`), table first T3 reserve at `R9.12` (avg visible deficit `4.62`). Tiebreaks `2.0%`, shared ties `1.2%`, Exact Max^n calls `571`, forced wins `1,302`, mean local root gap `0.029%`.

### 2. 4 × 160-Game Expansion Hybrid GTO Studies (`expansions_gto_study.json`)

| Expansion | Avg Rounds | Win VP / Cards | Headline Unintuitive GTO Discovery |
|---|---:|---:|---|
| **Cities** (160g / 18,404 dec.) | 28.76 | 14.71 VP / 12.25 | **The 11-VP City Trap:** `Florence A` (11 VP + 12 bonuses) & `Pisa A` are claimed only **`17.5%`** & **`14.7%`** when present, while **17-VP `Bruges B` (0 bonuses!)** is claimed **`45.7%`** (`100%` WR) and **`Lisbon B` / `Florence B`** lead at **`50.0%`** (`93.3%` WR). Multi-City ties occur in `5.0%` of games. |
| **Trading Posts** (160g / 16,388 dec.) | **25.61** | 15.99 VP / 11.01 | **The Take-2 Myth:** `Bonus Gem on Take-2 (2W)` is the #1 most unlocked (`65.6%`) yet delivers the **smallest** WR lift (**`+9.7 pp`**: `28.3%` vs `18.6%`). True powerhouses: **`+1 Pt/Coat (3K)`** (**`+31.7 pp`**: `44.1%` vs `12.4%`), **`Extra Gem on Buy (3R 1W)`** (**`+27.5 pp`**: `43.5%` vs `16.0%`), **`Double-Value Gold (3U 1K)`** (`+13.0 pp`), and rare **`+5 VP (5G+Noble)`** (`1.4%` unlock -> **`88.9%` WR**). Winners avg `2.46` Coats vs losers `1.43`. |
| **The Orient** (160g / 16,960 dec.) | 26.50 | 15.61 VP / **10.38** | **The DoubleGold & ReserveNoble Paradox:** Most-adopted Orient cards **`DoubleGold`** (`44.2%`, `2.13/g`) and **`ReserveNoble`** (`33.3%`, **`93.6%` of 250 reserved Nobles NEVER claimed!**) have **zero/negative WR lift** (`-0.5 pp` & `-0.9 pp`), while **`Cascade2`** (**`+22.4 pp`**: `42.1%` vs `19.7%`), **`SatchelCascade1`** (**`+16.2 pp`**), **`DiscardBonuses`** (`+9.5 pp`), and **`Satchel`** (`+8.2 pp`) drive winning (winners avg `1.73` T3s!). |
| **Strongholds** (160g / 17,968 dec.) | 28.08 | 15.89 VP / **14.11** | **The 83.7% Conquest Trap:** Players build 2-tower stacks `2,469` times (`15.4/g`), yet opponents smash 2+ stacks `2,066` times (**`83.68%` disruption trap rate**; only **`4.5%`** convert to a `3/3 ConquestBuy`, `0.69/g`, though pulling one off yields **`+9.55 pp`** WR: `33.01%` vs `23.46%`). Because every buy grants a free tower action (`66.9%` targeting T3, `18.33` removals/g), Strongholds flips Base Splendor upside down: winners buy **`8.80` T1 cards** (`43.91%` Buy share)! |

### 3. Four Real Exciting Expansion Game Traces
- `trace_cities.json` (Seed 301, 30r, `VP=[14,15,14,14]`, P2 wins Round-30 double-City Lisbon B vs Pisa B tiebreak)
- `trace_trading_posts.json` (Seed 412, 27r, `VP=[16,13,9,9]`, 6 TP unlocks across 4 distinct powers + 21 bonus gems)
- `trace_orient.json` (Seed 503, 28r, 18-slot board, `VP=[10,15,13,14]`, 14 Orient buys, 3 Cascades, 3 Satchels, 3 DoubleGolds, 3 Discard-2 sacrifices)
- `trace_strongholds.json` (Seed 602, 27r, `VP=[6,13,13,15]`, 31 placements, 22 removals, Step 98 live `3/3 ConquestBuy` + tower removal chain)

---

## Wave 4: Apple Silicon MPS ResNet Training, FP32 Parity & Head-to-Head Benchmark

Full NN pipeline audit saved at [astra_wave4_nn_audit.md](file:///Users/mlyin/.gemini/antigravity/scratch/splendor-solver/overnight_pack/studies/astra_wave4_nn_audit.md); training log at [wave4_nn_training.json](file:///Users/mlyin/.gemini/antigravity/scratch/splendor-solver/overnight_pack/studies/wave4_nn_training.json); Rust benchmark at [wave4_nn_benchmark.json](file:///Users/mlyin/.gemini/antigravity/scratch/splendor-solver/overnight_pack/studies/wave4_nn_benchmark.json).

### Architecture, Feature & Search Upgrades (Zero JSON Schema Breakage)
- **Observer-Safe Enriched 224-Dim Base Features (`eval.rs`):** Repurposed 12 inactive Base Stronghold channels for normalized card bonus colors and 24 unused Base City channels for board color demand, Noble demand, active missing gems, opponent threats, and game phase; masked opponents' private blind reserves from relative race features.
- **Zero-Alloc Fast Rust Inference (`nn_bridge.rs`):** Added `evaluate_value_only()` (skips 256-row policy/regret heads on every leaf) and `evaluate_priors_only()` (evaluates ONLY legal policy rows) with scratch-buffer reuse and full shape validation. Shrunk trunk from `256×2` to **`128×2` (`161,412` params, 4.77× fewer MACs/leaf)**.
- **Fair Calibrated Search Integration (`is_mcts.rs`, `cfr.rs`, `hybrid.rs`):** Removed the old `rollout_depth=8` & `endgame=2500` handicaps (`rollout_depth=14`, `rollout_weight=0.40`, full `18,000`-node heuristic endgame); calibrated blends (`30%` neural / `70%` heuristic policy prior, `35/65` IS-MCTS leaf static value, `30/70` CFR leaf eval).
- **MPS Training (`gen_nn_data.rs` + `train_base_mps.py`):** Generated **840 fresh Base 4p Upgraded Hybrid GTO games (`93,072` positions: `80,628` train / `6,200` val / `6,244` test)** with exact legal-action masks and `60/40` terminal/solver value targets. Trained on **Apple Silicon `mps` GPU** (`PyTorch 2.16.0`, AdamW + 2-epoch warmup + cosine decay, legal-masked policy CE + `1.5×` value CE + `0.05×` masked scaled regret Smooth-L1) in **105.1s** (best epoch 21, held-out test top-1 policy accuracy `36.50%`, value RMSE `0.2569`). Exported full FP32 weights to `training/models/splendor_base_resnet_v2.json` (`3.28 MB`).

### Verified Parity, Calibration & Head-to-Head Benchmark (`engine/src/bin/bench_wave4_nn.rs`)
- **Pure-Rust ↔ PyTorch FP32 Parity (1,000 held-out test states):**
  - Policy logits max abs diff: **`3.81e-6`**
  - Value logits max abs diff: **`1.19e-6`**
  - Regret head max abs diff: **`1.19e-6`** (26× tighter than the `1e-4` acceptance gate!)
- **Turn-1 Calibration WITH Live ResNet (360 original deals):** **`328 / 360 = 91.11%`** Board-Hot Take-3 (`Off3=30`, `Take2=2`, `Res=0` — strictly clears `>= 90%` even without Round-1 heuristic fallback!).
- **Paired Rotated 4-Player Head-to-Head (`2 Neural vs 2 Heuristic` per table, identical `400 sims + 200 3-world Full-Orbit CFR + Exact Max^n` budgets):**
  - **100-Game Primary Run (25 unseen boards × 4 rotations):**
    - `Hybrid GTO + ResNet (128×2 MPS)`: **`57.50%` (`57.5 / 100`)** | Avg VP `12.80` | `121.17 ms/move`
    - `Hybrid GTO (Upgraded Heuristic)`: **`42.50%` (`42.5 / 100`)** | Avg VP `12.60` | `32.79 ms/move`
  - **200-Game Confirmation Run (50 unseen boards × 4 rotations):**
    - `Hybrid GTO + ResNet (128×2 MPS)`: **`57.25%` (`114.5 / 200`)** | Avg VP **`12.90`**
    - `Hybrid GTO (Upgraded Heuristic)`: **`42.75%` (`85.5 / 200`)** | Avg VP `12.47`
    - **Board-Clustered 95% CI:** **`57.25% ± 6.23 pp` (`[51.02%, 63.48%]`, `p < 0.025`)** — statistically significant head-to-head victory over our already-upgraded (`+5.11 pp`) Hybrid GTO Heuristic solver!
