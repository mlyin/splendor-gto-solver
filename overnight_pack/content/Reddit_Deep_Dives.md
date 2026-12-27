# Reddit Deep-Dive Posts (4 Tailored Community Posts — Astra-Audited)

Zero marketing spam. Every single figure, denominator, caveat, and algorithmic claim below has been audited against `engine/src/**`, `docs/study_100k_results.json`, `docs/gto_showcase_game.json`, and `solver-engine.js` (`overnight_pack/qa/astra_wave1_content_audit.md`).

---

## Post 1: `r/boardgames`

### Title
**I built a 4-player Splendor solver in Rust and ran 100,000 benchmark games + 40,072 hybrid self-play turns — here are 5 surprising strategy takeaways (and caveats)**

### Body
I've always wondered how much of standard 4-player Splendor table wisdom ("build 5–6 Tier 1s first", "chase Nobles", "rarely reserve early", "hate-draft opponents") holds up when you put strong multi-turn search bots at all four seats.

So I built a source-available 4-player Splendor solver in zero-dependency Rust (combining Information-Set MCTS, a discounted regret-matching root refiner, and selective Max^n endgame search) and ran three experiments:
1. **100,000 fast 4-player Base Splendor games** (400,000 seats) across 8 distinct strategy archetypes.
2. **19,992 seat-rotated blocking-test games** pitting 1 Aggressive Blocker archetype against 3 strong one-ply evaluation bots.
3. **360 pure 4-player Hybrid self-play mirror games** (**40,072 main decisions**, 1,440 seats) plus a **100-game Championship** against the top 3 benchmark archetypes.

(Quick honesty note up front: these are simulated policies, not human tournament logs, and our hybrid solver is a practical search approximation — not a mathematically proven global Nash equilibrium. Still, the patterns are fascinating to compare against real tabletop play!)

Here are the 5 biggest takeaways:

**1. Aggressive blocking collapsed to 4.27% in our 19,992-game test**
In 2-player constant-sum games, lowering your opponent's win odds increases yours one-for-one. In 4-player Splendor, win probabilities live on a 3D simplex ($p_1 + p_2 + p_3 + p_4 = 1$): if you burn tempo denying Seat 2, the surplus can flow to Seats 3 and 4 instead of to you.
In **19,992 games** of 1 Aggressive Blocker vs. 3 strong one-ply evaluation bots, the blocker earned just **4.27%** win share while the other three seats averaged **31.91%** each (vs. 25.0% parity). Even across the more mixed 8-archetype 100k field, Aggressive Blocker finished #5 at **20.92%**. That tests the full blocking archetype rather than isolating individual denial moves, but it's a sharp reminder to ask *who actually benefits* before hate-drafting at a 4-player table.

**2. On Turn 1, the hybrid solver took 3 distinct gems 98.9% of the time**
Across 360 Player 1 openings, the solver grabbed 3 distinct gems **356/360 times (98.89%)** — specifically **93.06%** picking at least 2 of the top-3 highest-demand colors across visible Tier 1–3 cards and Nobles, **5.83%** off-color Take-3, **0.83%** Take-2 same color, **0.28%** Reserve Tier 2, and **0.00%** Reserve Tier 1, Reserve Tier 3, or Blind Reserve. Taking 2 gems instead of 3 gives up 33.3% immediate token intake right out of the gate.

**3. The solver reserved ~5 times per winning game — with strict Gold discipline**
Hybrid mirror winners averaged **4.96 reservation actions per game**, with visible reservations making up **22.90%** of Early-game decisions (R1–8) and **19.18%** of Midgame decisions (R9–16).
Why so much reserving? In 4-player Splendor there are 7 chips of each color, but only **5 Gold tokens total** — and three opponents act between every turn you take. Notice how disciplined those reserves were, though:
- Reservations made when bank Gold was empty accounted for just **0.402%** of all 40,072 main decisions.
- Blind deck reserves were **0.512%** of all main decisions.
- Visible reserves of far-away cards (gem deficit $\ge 6$) were **3.214%** of all main decisions.

**4. The Noble Paradox: 52.8% of mirror winners finished with ZERO Nobles**
More than half (**52.78%**) of hybrid mirror winners never claimed a Noble (36.81% claimed 1, 10.42% claimed 2+). Yet winners still averaged **0.60 Nobles** vs. **0.05** for non-winners (~12x ratio).
The dedicated `Noble Hunter` archetype also dropped to **4.0%** in the 100-game Championship (though with an unfavorable late-seat skew in that harness). Hypothesis for tabletop play: don't contort your engine chasing Nobles; stack 3–4 cards in 1–2 core colors (winners averaged **3.82** in their highest color; only **6.74%** of all 1,440 seats finished "rainbow" with max color $\le 2$) and let Nobles fall into your lap as a bonus closer.

**5. Nearly half of mirror games ended at 16–18+ VP**
In the 360 hybrid mirror games (~27.83 completed rounds on average), **53.61%** ended with a winning score of exactly 15 VP, while **46.39%** ended at **16, 17, or 18+ VP** (27.78% at 16, 13.06% at 17, 5.56% at 18+). Our study didn't log how often a 15-VP trigger was overtaken vs. someone crossing straight to 16+ VP, and the 360-game seat-order gap (P2 27.36% vs. P1 22.36%, ~1.34 SE) isn't statistically decisive yet — whereas across 100,000 faster games P1 led monotonically (`26.21% -> 25.20% -> 24.77% -> 23.82%`).

If you want to poke at positions yourself (or try our Wordle-style **Daily 4-Player Splendor GTO Puzzle** with 30 verified tactical spots), both run client-side in the browser with zero login: https://matthewlandonyin.com/demos/splendor-gto/ and https://matthewlandonyin.com/demos/splendor-gto/daily.html (source repository: https://github.com/mlyin/splendor-gto-solver).

Curious how experienced 4-player Splendor players feel about that ~5 reserves/game cadence — do top human BGA tables reserve that heavily for Gold + T2 locks, or is our solver leaning harder on Gold than humans do?

---

## Post 2: `r/splendor`

### Title
**[Data Study] 40,072 4-player Hybrid solver turns: exact P1 Turn-1 rates, the "5 T1 Engine" U-curve, surgical Gold reserves, and Seed 206 breakdown**

### Body
I built a 4-player Base Splendor hybrid solver (SO-ISMCTS + DCFR-inspired local RM+ root refiner + selective PIMC-Max^n endgame search) and logged **40,072 main decisions** across 360 pure 4-player mirror games (plus 100,000 fast benchmark games and a 100-game Championship). Wanted to share the exact numbers with fellow Splendor obsessives and compare against high-Elo BGA intuition.

### 1. Exact P1 Opening Telemetry (360 Pure Hybrid Mirror Games)
- **Turn 1 (P1):**
  - Take 3 (Board-Hot — $\ge 2$ of top 3 demand colors across visible T1/T2/T3 cards & Nobles): **93.06%** (335/360)
  - Take 3 (Off-Color): **5.83%** (21/360)
  - Take 2 Same Color: **0.83%** (3/360; all 1,440 seats: **0.21%**)
  - Reserve Tier 2: **0.28%** (1/360; all seats: **0.42%**)
  - Reserve Tier 3: **0.00%** (0/360; all seats: **0.56%**)
  - Reserve Tier 1 / Blind Deck Reserve: **0.00%** (0/360; note that 0/360 still leaves a ~0.83% one-sided 95% upper bound)
- **P1 Rounds 1–5 action mix:** Distinct gems (**54.78%**), Reserve Visible (**24.17%**), Buy T1 (**13.00%**), Buy T2 (**5.78%**), Take 2 (**2.28%**), Blind Reserve (**0.00%**).
- **P1 First Purchase:** Avg Round **4.38** · **61.11%** Tier 1 vs. **38.89%** non-Tier-1 · Avg printed gem cost **4.91**.

### 2. Mirror Winner vs. Non-Winner Anatomy (Avg ~27.83 Completed Rounds)
| Metric | Mirror Winners (avg 15.73 VP) | Non-Winners (avg 10.48 VP) |
| :--- | :---: | :---: |
| Total Cards | **11.05** | 9.48 |
| Tier-1 Cards | **4.93** | 4.40 |
| Tier-2 Cards | **5.13** | 4.57 |
| Tier-3 Cards | **1.00** | 0.51 |
| Nobles Claimed | **0.60** | 0.05 (~12x ratio) |
| Reservation Actions | **4.96** | 4.81 |
| Max Single-Color Bonuses | **3.82** | 3.49 |

Conditional on seats that purchased each tier, average first T1 landed at Round **7.41**, average first T2 at Round **8.17**, and average first T3 at Round **20.20**. In Midgame (R9–16), `Buy T2` overtook `Buy T1` (`19.42%` vs. `13.89%`).

### 3. The "5 T1 Engine" Distribution — Modal Peak *and* U-Shaped Observational Curve
Looking at final Tier-1 count across all 1,440 mirror seats:
- **57.22%** of total winner share came from seats finishing with **3–6 Tier-1 cards**, peaking right at **5 T1s (17.22% of winner share)**.
- Observationally, conditional win share by final T1 count is roughly **U-shaped**: `0 T1` = **47.06%** (17 seats), dipping to `3–4 T1` = **19.83% / 19.39%**, climbing back to `9+ T1` = **53.39%** (59 seats). *(Caveat: final card count is outcome-dependent with small extreme bins and strong board-selection effects — this doesn't mean blindly targeting 0 T1 or 9+ T1 works on every board!)*
- Also notable: **52.3%** of all mirror Tier-1 purchases (`3,412 / 6,528`) happened in Rounds 17+, and visible 0-VP T1 buys at Round 15+ not immediately completing a visible Noble accounted for **49.48%** of all T1 buys. Whether that's mostly efficient late-game discounting or partly `eval.rs` keeping a `1.80` late base bonus weight is an open question we're actively testing!

### 4. Eight Rare Behaviors Logged Across 40,072 Decisions
- Turn-1 Blind Reserve: **0.00%** (0/1,440 seats) | Turn-1 Reserve T1: **0.00%** (0/1,440 seats)
- Turn-1 Take 2 Same Color: **0.21%** (all seats)
- Reservations made with bank Gold = 0: **0.402%** of all main decisions *(joint rate, not conditioned on empty-Gold turns)*
- Blind deck reserves (all turns): **0.512%** of all main decisions
- Turn-1 Reserve (any tier, all seats): **0.97%** (14/1,440 seats)
- Visible reserves at gem deficit $\ge 6$: **3.214%** of all main decisions
- Turns with a nontrivial discard decision (>10-token cap): **6.50%** of main decisions
- Seats finishing "rainbow" (max single color $\le 2$): **6.74%** of all 1,440 seats

### 5. Selected Showcase Game (Seed 206, 420 Sims / 220 Refiner Iters)
In our annotated Seed 206 showcase (100 main turns, 25 completed rounds, P3 wins — final scores in seat order: **P1 12, P2 8, P3 15, P4 7**):
- Round 1: all four seats open with Take-3 (`W+U+G` or `U+G+R`).
- Round 2, Move 8: after Blue and Green both hit 0 in the bank, P4 flips to `Reserve T2-2 (Red, 2 VP) + Gold` (**78.9%** frequency) and cashes it in on Round 5 (Move 20).
- Round 4, Move 15: P3 buys `T2-2 (Black, 1 VP)` directly with zero Gold at **99.9%** frequency (**+7.9 pp** EV ahead of #2).
- Round 24–25: P1 peaked at **84.3%** estimated equity on P1's Round 24 turn (still **73.9%** on P3's Round 24 turn), came up just short, and on Move 99 P3 bought `T2-1 (White, 2 VP)` + claimed a 3-VP Noble (estimated **100.0%** rounded EV, `endgame_exact: false`) before P4 played the final turn (Move 100, `endgame_exact: true`).

You can test positions in our simplified client-side browser solver (https://matthewlandonyin.com/demos/splendor-gto/) or play the 30 verified Daily 4p Splendor GTO Puzzles (https://matthewlandonyin.com/demos/splendor-gto/daily.html) — full Rust engine + 1,000-game Base & 640-game 4-expansion studies at https://github.com/mlyin/splendor-gto-solver.

Where do these numbers line up with — or clash against — 500+ Elo 4p BGA meta?

---

## Post 3: `r/rust`

### Title
**I wrote a 4-player Splendor solver in 10,319 LOC of zero-dependency Rust: 100k games in 3.12s, scoped SO-ISMCTS, local RM+ refinement, Max^n, and zero-FFI NN inference**

### Body
I wanted to build a real-time solver for 4-player Splendor (plus all four *Cities of Splendor* expansions) with one strict constraint: **zero external crates in `Cargo.toml`**.

Source repository: https://github.com/mlyin/splendor-gto-solver
Client-side JS demo inspired by the native engine: https://matthewlandonyin.com/demos/splendor-gto/

### Architecture Across 10,319 Tracked Lines of Pure `std` Rust
`engine/Cargo.toml` has no `[dependencies]` section and builds with `opt-level = 3`, `lto = true`, `codegen-units = 1`:
- `rng.rs` (62 LOC): Xoshiro256++ PRNG seeded via SplitMix64 + Fisher-Yates shuffle.
- `json.rs` (319 LOC): Recursive-descent JSON parser and serializer powering the HTTP API, 100k study exporter, and neural net weight loader.
- `types.rs` / `data.rs` / `state.rs` / `rules.rs` (2,944 LOC): Full 120-card catalog (90 Base + 30 Orient), 10 Nobles, 14 City faces (7 physical double-sided pairs), 5 Trading Posts, Strongholds, and a **12-variant `TurnPhase` enum** (including `GameOver`, with branching/optional transitions) that decomposes compound expansion turns into compact sequential moves.
- `solver/is_mcts.rs` (470 LOC): Multi-threaded Single-Observer Information-Set MCTS using `std::thread::scope` (spawning independent worker trees per solve and aggregating root `ActionStats`), propagating 4-player `[f64; 4]` value vectors with availability-damped PUCT.
- `solver/cfr.rs` (393 LOC): DCFR-inspired local RM+ root refiner (positive-regret discounting, nonnegative regret clipping, weighted strategy averaging) blended with a truncated logit response over the top 8 MCTS candidates across 2 opponent plies.
- `solver/endgame.rs` (266 LOC): Depth- and budget-limited PIMC-Max^n endgame search with prior ordering, selective branching, `(infoset_hash, depth)` transposition table, and shallow $\sum u_i = 1$ cutoffs (dispatched before MCTS on eligible near-endgame states).
- `solver/nn_bridge.rs` (240 LOC): Optional zero-FFI pure-Rust inference for a 224-input, 256-hidden, 2-block residual MLP exported from PyTorch as JSON weights rounded to 6 decimals and loaded into `f32`.
- `server.rs` (947 LOC): Multithreaded `TcpListener` HTTP/1.1 API + static asset server with timeline replay and branching (truncating the previous future when branching).
- `bin/splendor_100k.rs` (1,917 LOC): Multi-threaded harness for the 100k benchmark + 20k blocking pod + 360 pure Hybrid mirror games + 100-game Championship.

### Measured Benchmarks
- **100,000 four-player Base games** (400,000 seats, ~28.15 completed rounds/game $\approx$ 11.26M main turns, archived 14-worker run including 49,842 exhaustive 1-ply lookahead seats): **3.12 seconds** (**~32,051 games/sec**, **~128,205 seats/sec**, **~3.61M main turns/sec**).
- **360 pure Hybrid self-play games** (40,072 main decisions, 220 sims / 160 refiner iters): **34.82 seconds** across workers (~0.87 ms amortized aggregate time per main decision).
- **Interactive native solve (local 10-run release benchmark, 1,600 sims, 400 refiner iters, 4 threads):** Base opening median **13 ms** (range 12–26 ms); Orient cascade **17.5 ms** (15–21 ms); Strongholds conquest **10 ms** (7–14 ms); All expansions **14 ms** (12–35 ms); Cities endgame Max^n **49.5 ms** (46–70 ms).

### Real Bugs & Refactor Targets I'd Fix Next
1. **Inline fixed-capacity `GameState` (`Copy`):** Right now `PlayerState` (`purchased`, `reserved`, `nobles`, `reserved_nobles`) and `GameState` (`decks`, `nobles`, `cities`) own heap `Vec`s, so every MCTS rollout clone allocates. Moving all of those to small fixed-capacity inline arrays + length bytes is my #1 profiling target.
2. **Closed hidden-deck leakage (`100/100 -> 0/100` leaks):** Our first audit caught concrete-state leakage in `cfr.rs` and MCTS unvisited fallbacks; Wave 2 replaced that with 3-world sorted-pool common determinizations across a full 3-opponent orbit (`3x2x2`), cutting leaks to `0/100` while raising a balanced 480-game rotated Championship win share from `49.58%` to **`54.69%`** (`262.5/480`).
3. **Endgame Max^n safety & round counter:** Wave 2 fixed safe Max^n micro-phase depth & upper-bound handling plus full final-round branching (`10/10` debug + release `cargo test` passing); fixing the off-by-one round increment in `rules.rs:1244–1254` and `pure_pct` denominator in legacy `splendor_100k.rs` remains on the cleanup list.
4. **Potential `wasm32` target & SIMD in `nn_bridge.rs`:** Zero external crates makes a `wasm32` build attractive to replace the simplified JS demo (requiring work on threading, timing, and bindings), and profiling explicit SIMD/unrolling in `LinearLayer::forward` is on the list once we scale neural inference.

Would love feedback from Rust systems folks on inline `Copy` board representations and root-parallel vs. shared-tree MCTS tradeoffs!

---

## Post 4: `r/MachineLearning`

### Title
**[P] Four-Player Imperfect-Information Splendor: 3D Probability Simplex Dynamics, Hybrid SO-ISMCTS + Local RM+ Refinement, Selective Max^n, and Optional Seat-Rotated Residual MLPs**

### Body
Most open-source game-solving projects focus on 2-player perfect-information games (Chess/Go) or 2-player zero-sum imperfect-information games (Heads-Up Poker). Moving to a **4-player constant-sum imperfect-information race** like Splendor changes the payoff geometry from a 1D interval to the 3-dimensional simplex $\Delta^3$, breaks scalar minimax, and raises subtle engineering and evaluation-methodology pitfalls.

I built a source-available solver and benchmark testbed for 4-player Splendor (+ all 4 *Cities of Splendor* expansions) in pure Rust + PyTorch:
- Source repository: https://github.com/mlyin/splendor-gto-solver
- Simplified client-side JS demo: https://matthewlandonyin.com/demos/splendor-gto/

### 1. Payoff Geometry on $\Delta^3$
In 4-player Splendor, win shares lie on the **3-dimensional probability simplex** $\Delta^3 = \{u \in \mathbb{R}_{\ge 0}^4 : \sum_{i=1}^4 u_i = 1\}$. Opposing utility changes do not cancel pairwise ($\Delta u_i \ne -\Delta u_j$): a costly denial move against seat $j$ can shift probability mass to seats $k$ and $l$.
As a concrete illustration, in **19,992 games** of 1 Aggressive Blocker archetype against 3 one-ply evaluation bots, the blocker earned **4.27%** win share while the three non-blocking seats averaged **31.91%** each (vs. 25.0% parity; note this tests the full blocking archetype rather than isolating marginal individual moves).

### 2. Hybrid Search Architecture (and Exact Caveats)
Rather than attempting intractable full-game tabular CFR, the dispatcher (`hybrid.rs`) routes each position through one of two paths:
1. **Selective PIMC-Max^n Endgame Path (`endgame.rs`):** Checked *first* at $\ge 13$ VP, final round, or near a City claim. Uses prior ordering, selective branching, `(infoset_hash, depth)` memoization, and shallow sum-of-payoffs cutoffs (when distinct child player $q$ attains $u_q \ge 1 - b$, parent $p$ satisfies $u_p \le 1 - u_q \le b$). When this path returns, it bypasses MCTS and `cfr.rs` (`cfr_iterations: 0`) and forms an exponential distribution ($\exp(-120\Delta)$ for gaps $\le 0.015$).
2. **General-Game Path (`is_mcts.rs` + `cfr.rs`):**
   - **SO-ISMCTS:** Scoped independent worker trees sample observer-consistent determinizations (unseen deck orders + opponent blind reserves), propagate 4-player `[f64; 4]` value vectors with availability-damped PUCT, and blend static evaluation with depth-bounded policy-guided rollouts.
   - **DCFR-Inspired Local RM+ Root Refiner:** Takes the top 8 MCTS candidates, builds a 2-opponent-ply continuation tree (depth-limited leaves blended 65% MCTS anchor / 35% explicit continuation eval; terminal leaves return exact payoffs), and runs positive-regret-discounted RM+ ($R_t = \max(0, \frac{t^{1.5}}{t^{1.5}+1} R_{t-1} + r_t)$, $S_t = S_{t-1} + (\frac{t}{t+1})^2 \sigma_t$; unlike canonical DCFR(1.5, 0, 2), negative regrets are floored at 0 rather than discounted by $1/2$, strategy weights apply only to new contributions, and `reach_weight` is not applied in the update).
   - **Truncated Logit Smoothing:** Blends 55% weighted RM+ average with 45% truncated logit weights ($\tau = 0.0055$, logit zeroed for gaps $> 2.5$ pp). This is a practical smoothing step, not a McKelvey–Palfrey QRE fixed point.

**Equilibrium honesty:** Multiplayer constant-sum games may admit multiple Nash equilibria with different payoffs, and standard external-regret guarantees apply to the empirical joint distribution of play under full no-regret assumptions — not separately averaged marginal strategies with heuristic blending. We have **not** established full-game Nash or CCE convergence. Our recorded **0.090 pp** mean root action-selection gap across non-exact solver reports measures only $\max_{a \in K} Q_{p_0}(a) - \sum_{a \in K} \sigma_{\text{blend}}(a) Q_{p_0}(a)$ over the 8 retained candidates under the solver's modeled continuation values.

### 3. Empirical Results & Open Methodological Findings
All archived results in `docs/study_100k_results.json` ran with `model = None` (calibrated `eval.rs` heuristic):
- **100,000-game fast benchmark (3.12s, 14 workers, ~32,051 games/sec):** `Over-Builder (8+ T1)` (**52.15%**) and exhaustive 1-ply `GTO Eval 1-Ply` (**51.53%**, avg **10.91 T1s** across all 49,842 seats) led six other action-scoring archetypes (`Noble Hunter` 28.39%, `Adaptive Hybrid` 23.16%, `Aggressive Blocker` 20.92%, `5–6 T1` 18.57%, `2-Color` 4.85%, `Big-Money Rush` 0.64%).
- **100-game Championship vs. Top 3:** Hybrid (`best_action()`, 400 sims / 200 refiner iters + Max^n) recorded **44.0%** vs. `Over-Builder` **32.0%**, `GTO Eval 1-Ply` **20.0%**, and `Noble Hunter` **4.0%**. *(Caveats: $N=100$ gives ~4.96 pp binomial SE on Hybrid; the harness held the three heuristic opponents in fixed relative seat order; and this comparison does not causally isolate search vs. rollout policy vs. endgame dispatch.)*
- **360-game Pure Hybrid Mirror (`40,072` main decisions):** Mirror winners averaged **4.93 T1, 5.13 T2, 1.00 T3, 4.96 reserves, 0.60 Nobles** (with **52.78%** winning with 0 Nobles). Decisions with $\ge 2$ actions receiving $\ge 10\%$ weight declined across phases from **40.01%** (R1–8) to **28.43%** (R9–16) to **25.37%** (R17+).

### 4. Optional Seat-Rotated Multi-Head Residual MLP (`training/`)
`SplendorGTONet` maps a 224-float seat-rotated state vector (16 global + 4x24 players + 18x4 board + 5x2 Nobles + 3x8 Cities + 6 relative race) through a 256-dim 2-block residual MLP to 256-slot policy logits (compact encoding with hash collisions on Stronghold moves), 4 seat-relative value logits, and 256-slot advantage predictions trained by distilling solver targets. Rust loads JSON-exported weights (6 decimal places) into `f32`, applies legal masking and seat un-rotation, and blends 70% neural policy / 30% heuristic prior and 75% neural value / 25% heuristic value prior to rollout blending.

### 5. Three Open Technical Warts & Questions for `r/MachineLearning`
1. **Closed hidden-deck leakage (`100/100 -> 0/100` leaks):** Auditing our baseline `cfr.rs` caught concrete-state hidden-deck leakage; our Wave 2 upgrade replaced it with 3-world sorted-pool common determinizations over a full 3-opponent orbit (`3x2x2`) + determinized MCTS fallback, cutting opening deck-reversal sensitivity from `100/100` to `0/100` while pushing a globally balanced 480-game rotated Championship (120 boards x 4 seat rotations, with all 6 opponent permutations distributed evenly across the 120 boards) from `49.58%` to **`54.69%`**!
2. **Endgame Max^n micro-phase safety (`endgame.rs`):** Wave 2 tightened micro-phase depth/upper-bound safety and full final-round branching (`10/10` tests passing), though we still flag exact counts as heuristic labels until validated against exhaustive small-state solves.
3. **Evaluation bias vs. genuine late discounting:** Even after Wave 2 zeroed permanent-engine inflation at `>=13 VP` in `eval.rs`, our 1,000-game upgraded Base mirror study (`110,832` decisions) STILL showed **51.03%** of all T1 buys occurring in Round 17+ (`51.24%` late R15+ 0-VP T1s) — suggesting heavily discounted late T1 pickups are structural, not just late-game bonus-weight bias! For researchers working on $N$-player imperfect-information games, what diagnostics do you trust most when global best-response exploitability is intractable?
