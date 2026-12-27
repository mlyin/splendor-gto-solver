# 100,000 Games of 4-Player Splendor: What a Zero-Dependency Rust Solver Taught Us About Multiplayer Game Theory, Horizon Traps, and the 3D Simplex

*By Matthew Yin · Interactive Zero-Backend Browser Demo: [matthewlandonyin.com/demos/splendor-gto](https://matthewlandonyin.com/demos/splendor-gto/) · Daily 4p Splendor GTO Puzzle: [matthewlandonyin.com/demos/splendor-gto/daily.html](https://matthewlandonyin.com/demos/splendor-gto/daily.html) · Source Code: [github.com/mlyin/splendor-gto-solver](https://github.com/mlyin/splendor-gto-solver)*

---

> **TL;DR:** We built a dependency-free Rust solver for 4-player Splendor (plus all four *Cities of Splendor* expansions: 10,319 tracked LOC at baseline commit `967a190`, expanding to 12,266 tracked LOC after our Wave 2 upgrade), simulated 100,000 fast benchmark games in 3.12 seconds, logged **220,624** hybrid self-play main decisions across 2,000 baseline, upgraded Base, and expansion games, and stress-tested conventional tabletop wisdom. Along the way, we watched an aggressive hate-drafting archetype collapse to a 4.27% win share, ran adversarial code audits that caught real hidden-deck and JS-legality bugs, fixed them to lift a globally balanced 480-game Championship to **54.69%** (reducing opening deck-reversal leaks from 100/100 to 0/100 and JS stale-edge PUCT errors from 302/91,206 to 0/88,081), and uncovered four striking observational paradoxes across *Cities*, *Trading Posts*, *The Orient*, and *Strongholds*.

---

## 1. Why Chess AI Breaks the Moment You Add a Third and Fourth Seat

If you have ever built a game-playing AI for Chess, Checkers, Connect 4, or Heads-Up Poker, you absorbed a quiet geometric simplification on day one: **with normalized constant-sum utilities, everything lives on a one-dimensional line segment.**

In a two-player constant-sum game where normalized utilities (or win shares with equally split ties) satisfy $u_1 + u_2 = 1$, the payoff vector has just one degree of freedom: $\Delta u_1 = -\Delta u_2$. Opposing utility changes cancel pairwise. That symmetry underpins scalar minimax, enables alpha-beta cutoffs (whose practical savings depend on move ordering, depth, and branching structure), guarantees a unique game value in two-player constant-sum games, and makes tactical denial straightforward.

Now sit down at a four-player table of *Splendor*.

With equally split ties, normalized win shares no longer live on a 1D segment. They live inside the **three-dimensional probability simplex** $\Delta^3$:

$$\Delta^3 = \left\{ (u_1, u_2, u_3, u_4) \in \mathbb{R}_{\ge 0}^4 \;\middle|\; u_1 + u_2 + u_3 + u_4 = 1 \right\}$$

Geometrically, $\Delta^3$ is a tetrahedron whose four corners represent a 100% win for Player 1, Player 2, Player 3, or Player 4, and whose center $[0.25, 0.25, 0.25, 0.25]$ is four-player parity.

In three dimensions, **reducing one opponent's win equity does not guarantee an increase in your own.** If you spend a turn reserving a shiny 3-VP card solely to stop Player 2 from buying it — a card that doesn't fit your own color engine — you can lower both your own and Player 2's win shares, causing Players 3 and 4 to gain in aggregate without spending a turn.

To see how harsh aggressive denial looks in our engine, we ran **19,992 seat-rotated Base Splendor games** (`engine/src/bin/splendor_100k.rs`) pitting one `Aggressive Blocker` archetype against three one-ply evaluation bots (`GTO Eval 1-Ply`). At four-player parity, every seat should win 25.00% of the time. Instead:

- **Aggressive Blocker:** **4.27%** win share
- **Other 3 seats (pooled average per seat):** **31.91%** each (+6.91 percentage points above parity)

Let's be scientifically precise about what that experiment establishes — and what it does not. The harness pools all three non-blocking seats (`(100 - 4.27) / 3 = 31.91%`) rather than tracking the targeted victim separately from uninvolved seats, and it tests a complete aggressive-blocking archetype against those specific opponents rather than isolating the marginal cost of individual defensive reserves. Across the more diverse 8-archetype 100,000-game field, `Aggressive Blocker` ranked #5 at **20.92%**. Even with those qualifications, the contrast is vivid: blind two-player denial instincts fare poorly against strong four-player opposition.

Rescuing scalar minimax with **paranoid search** (modeling Seats 2, 3, and 4 as a 3-vs-1 coalition optimizing $-u_1$) is a worst-case coalition model whose failure mode at a self-interested table is excessive pessimism (we did not benchmark paranoid search directly here). Our solver instead propagates a **four-component value estimate** $[u_1, u_2, u_3, u_4] \in \Delta^3$ (one convenient representation of $\Delta^3$'s three independent degrees of freedom) and models each acting seat as maximizing *its own* coordinate.

---

## 2. Building a Four-Player Solver in Dependency-Free Rust

*This section describes baseline commit `967a190`, which contained **10,319 tracked lines of pure Rust `std` source** (`12,266` tracked lines after our Wave 2 upgrades in Section 6).*

We wanted a solver fast enough to simulate 100,000 games in seconds and responsive enough to power an interactive GTO Wizard–style analysis studio — while supporting Base Splendor (90 development cards, 10 Nobles) plus all four *Cities of Splendor* expansion modules (**Cities**, **Trading Posts**, **The Orient**, and **Strongholds**, individually or combined).

We enforced one engineering constraint on the native engine (`engine/`): **zero external crates in `Cargo.toml`.**

No `serde`, no `rand`, no `rayon`, no `axum`, no FFI bindings. Compiled with `opt-level = 3`, `lto = true`, and `codegen-units = 1`, the baseline codebase comprised:
- `rng.rs` (62 LOC): deterministic Xoshiro256++ PRNG seeded via SplitMix64, plus Fisher-Yates shuffling.
- `json.rs` (319 LOC): a recursive-descent JSON parser and serializer powering the HTTP API, study exporter, and neural weight loader.
- `types.rs` / `data.rs` / `state.rs` / `rules.rs` (2,944 LOC): canonical catalog of 120 cards (90 Base + 30 Orient), 10 Nobles, 14 City faces (7 physical double-sided pairs so opposite faces never co-occur), 5 Trading Posts, Strongholds occupation and Conquest, and a **12-variant `TurnPhase` state machine** (`MainAction`, `TpBonusGemOnTake2`, `OrientPairSatchel`, `OrientCascade`, `OrientReserveNoble`, `TpBonusGemOnBuy`, `StrongholdAction`, `StrongholdConquest`, `DiscardGem`, `ChooseNoble`, `ChooseCity`, `GameOver`). Decomposing compound expansion turns into compact sequential decisions keeps branching manageable while supporting compound expansion turns.
- `server.rs` (947 LOC): a multithreaded `TcpListener` HTTP/1.1 API and static asset server with timeline replay and branching.
- `solver/nn_bridge.rs` (240 LOC): optional pure-Rust forward pass for a 224-input, 256-hidden, 2-residual-block PyTorch MLP (`training/model.py`) exported historically as JSON weights rounded to six decimal places and loaded into `f32`.

### How the Baseline Hybrid Dispatcher Works (`967a190`)

Full-game tabular Counterfactual Regret Minimization (CFR) is intractable for four-player Splendor, and in $N > 2$ constant-sum games, multiple Nash equilibria with different payoffs may exist while standard external-regret guarantees apply to the empirical *joint* distribution of play rather than separately averaged marginal strategies. So **"Hybrid GTO" is a product shorthand for a practical search-and-refinement approximation — not a certified full-game Nash or CCE solver.**

Inside baseline `solver/hybrid.rs`, each main decision routes through two paths:

1. **Selective PIMC-Max^n Endgame Path (`endgame.rs`, checked first):** Triggered when any player reaches $\ge 13$ VP, the final round starts, or (in Cities) a player claims a City or is within 3 VP and 1 fixed-color bonus of an open City (note: the detector does not include `any_same_color` in that proximity check). It runs depth- and budget-limited Max^n search (depth 4 normally / 5 in the final round; up to 6 / 4 determinizations) with prior ordering, selective branching, and `(infoset_hash, depth)` memoization. Mathematically, for distinct players $p \ne q$ and normalized nonnegative payoffs summing to 1, if $p$ holds incumbent $b$ and child $q$ finds $u_q \ge 1 - b$, then $u_p \le 1 - u_q \le b$, permitting a shallow cutoff. *(Baseline `967a190` had bugs in passing that bound across same-player micro-phases and caching cutoff bounds; Wave 2 disables the inherited bound altogether, leaving near-unit exit and budget cutoffs.)* When the endgame path returns, it bypasses MCTS and `cfr.rs` (`cfr_iterations: 0`) and forms an exponential distribution ($\exp(-120\Delta)$ for gaps $\le 0.015$).
2. **General-Game Path (`is_mcts.rs` + `cfr.rs`):** All other states run two stages:
   - **Multi-Threaded SO-ISMCTS (`is_mcts.rs`):** Spawns independent scoped worker trees (`std::thread::scope`) that determinize unseen deck orders and opponents' blind reserves, propagate `[f64; 4]` value vectors with availability-damped PUCT, and blend static evaluation (`eval.rs`) with depth-bounded policy-guided rollouts.
   - **DCFR-Inspired Local RM+ & Truncated Logit Refiner (`cfr.rs`):** Takes up to 8 root candidates, builds a compact 2-opponent-ply continuation tree (3 replies for the next seat, 2 for the seat after; depth-limited leaves blended 65% MCTS anchor / 35% explicit continuation eval), and runs positive-regret-discounted Regret-Matching+: $R_t(a) = \max(0, \frac{t^{1.5}}{t^{1.5}+1} R_{t-1}(a) + r_t(a))$ and $S_t(a) = S_{t-1}(a) + (\frac{t}{t+1})^2 \sigma_t(a)$. Unlike canonical Brown & Sandholm DCFR(1.5, 0, 2), negative regrets are floored at 0 rather than discounted by $1/2$, strategy weights apply only to new contributions, and reach weights are unused in updates. Baseline Rust blends **55%** RM+ average with **45%** **truncated logit response** ($\tau = 0.0055$, logit zeroed beyond a 2.5-pp gap) to smooth over Monte Carlo ties.

### Measured Speed

In our archived 14-worker baseline release run (`docs/study_100k_results.json`, with `model = None` relying purely on `eval.rs`):
- **100,000 four-player Base Splendor games** (400,000 player seats, ~28.15 completed rounds/game $\approx$ 11.26 million main turns, including 49,842 exhaustive 1-ply lookahead seats) ran in **3.12 seconds** — **~32,051 games/sec**, **~128,205 seats/sec**, and **~3.61 million main turns/sec**. *(Note: `rules.rs` increments `state.round` before setting `GameOver`, so exported `avg_100k_round = 29.15` corresponds to ~28.15 completed rounds, and baseline mirror `avg_winning_round = 28.83` corresponds to ~27.83 completed rounds — verified by $40,072 / (360 \times 4) = 27.828$.)*
- **360 baseline Hybrid self-play mirror games** (**40,072 main decisions**, 1 search thread per game parallelized across workers) finished in **34.82 seconds** (~0.87 ms amortized aggregate time per main decision).
- **Interactive native solve** (10-run local release benchmark corroborated in `astra_wave1_content_audit.md` at 1,600 sims, 400 refiner iters, 4 threads): Base opening median **13 ms** (range 12–26 ms); Orient cascade **17.5 ms**; Strongholds conquest **10 ms**; all expansions **14 ms** (12–35 ms); Cities endgame Max^n **49.5 ms** (46–70 ms).

---

## 3. The 100,000-Game Fast Benchmark — and the Championship Reversal

Before trusting any solver intuition, we ran **100,000 four-player Base games**, randomly selecting and seating four distinct strategies from eight archetypes without replacement in each game (400,000 seats total):

| Rank | Archetype | Win Share | Elo-Style Rating (25% = 1500) | Avg VP | Avg T1 | Avg T2 | Avg T3 | Avg Nobles | Avg Reserves |
| ---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| #1 | **Over-Builder (8+ T1 Engine)** | **52.15%** | 1706 | 13.88 | 9.46 | 4.15 | 0.77 | 1.04 | 0.12 |
| #2 | **GTO Eval Backbone (1-Ply)** | **51.53%** | 1701 | 13.61 | 10.91 | 4.19 | 0.30 | 1.35 | 3.65 |
| #3 | **Noble Hunter (Bonus-Aligned)** | **28.39%** | 1530 | 11.21 | 7.68 | 4.11 | 0.34 | 0.81 | 0.08 |
| #4 | **Adaptive Hybrid (3–5 T1 -> VP)** | **23.16%** | 1482 | 11.35 | 5.74 | 4.97 | 0.46 | 0.31 | 0.39 |
| #5 | **Aggressive Blocker (Hate-Draft)** | **20.92%** | 1460 | 11.68 | 2.90 | 5.58 | 0.28 | 0.04 | 4.27 |
| #6 | **5–6 T1 Engine -> T2/T3** | **18.57%** | 1434 | 10.69 | 5.56 | 4.73 | 0.47 | 0.20 | 0.51 |
| #7 | **2-Color Specialist** | **4.85%** | 1174 | 7.30 | 3.55 | 3.36 | 0.21 | 0.04 | 0.30 |
| #8 | **Big-Money T2/T3 Rush** | **0.64%** | 815 | 5.05 | 0.79 | 2.63 | 0.03 | 0.00 | 1.90 |

*(The Elo-style rating applies the parity-centered log-odds formula $1500 + 400 \log_{10}(\frac{p/(1-p)}{0.25/0.75})$ rather than a fitted Elo rating.)*

If you stopped after those 100,000 games, you might conclude that hoarding **9.5 to 11 Tier-1 cards** and stacking Nobles is the dominant way to play 4-player Splendor while sleek 5-T1 scripts (`18.57%`) and Big-Money rushes (`0.64%`) collapse.

One plausible explanation is a **planning-horizon limitation** in the fast archetypes: seven score immediate moves via heuristics, and `#2 GTO Eval (1-Ply)` evaluates immediate successor states exhaustively using `eval.rs` (note that the 1-ply evaluator clones the concrete state before testing moves, giving it an information-handling limitation as an imperfect-information opponent). Without multi-turn lookahead, multi-turn Tier-2/3 plans are brittle against three rivals.

When we pitted the baseline **Hybrid Solver** (choosing `best_action()` at 400 sims / 200 refiner iters + selective Max^n) against the Top 3 fast-benchmark strategies in a separate **100-game Championship**, the table flipped:

| Baseline Championship Contender (100 Games) | Win Share | Notes & Caveats |
| :--- | :---: | :--- |
| **Hybrid Solver (`best_action()`)** | **44.0%** | Binomial SE ~4.96 pp (+24 pp descriptive gap over 1-ply eval) |
| **Over-Builder (8+ T1)** | **32.0%** | Sat P1/P2 in all 100 games (~1.39 SE gap behind Hybrid) |
| **GTO Eval (1-Ply)** | **20.0%** | Sat P2/P3 in all 100 games; shares static `eval.rs` |
| **Noble Hunter** | **4.0%** | Confounded by seat assignment (sat P4 in 84% of games) |

At $N = 100$, sampling noise is substantial, the three heuristic opponents kept fixed relative seat order (confounding `Noble Hunter`'s 4.0%), and the Championship differs from the fast benchmark in search depth, rollout policies, refinement, endgame dispatch, and move selection — so controlled ablations are needed to isolate individual causes. (In Section 6, we fix seat balance cleanly across a 480-game Championship!)

---

## 4. Inside 40,072 Baseline Mirror Turns: Five Empirical Discoveries

To observe how the baseline hybrid solver plays against itself (all four seats sampling from `sample_gto_action()` at 220 sims + 160 refiner iters + selective Max^n on main turns, with 1-ply heuristic micro-decisions), we logged **360 pure 4-player mirror games** (**1,440 seats**, **40,072 main decisions**, averaging **~27.83 completed rounds**). Across non-exact main solver reports, the mean local root action-selection gap relative to the best retained candidate was **0.090 percentage points** (an internal root-model metric, not a global exploitability certificate).

### Discovery 1: Turn 1 Is Nearly Unanimous (98.89% Take 3)
Across all 360 Player 1 openings:
- **93.06%** (335/360) took **3 distinct "board-hot" gems** (containing $\ge 2$ of the top-3 highest-demand colors across visible Tier 1–3 cards and Nobles).
- **5.83%** (21/360) took 3 off-color distinct gems.
- **0.83%** (3/360) took 2 identical gems (**0.21%** across all 1,440 Turn-1 seats).
- **0.28%** (1/360) reserved a visible Tier-2 card (**0.97%** for all Turn-1 reserves across all seats).
- **0.00%** (0/360) reserved Tier 1, Tier 3, or blind-reserved from a deck.

Taking 2 tokens instead of 3 forfeits 33.3% of immediate Turn-1 token intake. P1's first purchase averaged **Round 4.38** and **4.91** printed gems, with **61.11%** selecting Tier 1 and **38.89%** selecting a non-Tier-1 card.

### Discovery 2: Surgical Gold-Reserve Cadence (~5 Reserves per Win) — and the 72.9% Unconverted T3 Observation
In the 360 mirror games, win-share-weighted winners averaged **4.96 reservation actions per game** (non-winners averaged 4.81). Visible reservations made up **22.90%** of Early-game (R1–8) decisions and **19.18%** of Midgame (R9–16) decisions.

Look at Splendor's bank arithmetic: 7 tokens of each gem color, but only **5 Gold wildcards for four seats**. Yet across all 40,072 main decisions:
- Reservations made with an empty Gold bank were just **0.402%** of all main decisions (consistent with ~97.7% of solver reserves securing a Gold token).
- Blind deck reservations were **0.512%** of all main decisions.
- Visible reservations at gem deficit $\ge 6$ were **3.214%** of all main decisions.

In a companion 360-game baseline probe (`t3_reserve_probe`, after Wave 2's measurement fix recovering 4 missed blind-reserve card IDs), **1,218 of 1,440 seats** reserved at least one Tier-3 card (table-wide mean first T3 reserve Round **5.77**; per-seat mean Round **11.54** at avg deficit **5.30**) — yet only **330 of 1,218 (27.09%)** of those first-reserved Tier-3 cards were ever bought later, leaving **888 (72.91%)** unpurchased. One plausible hypothesis is that many early T3 reserves acted like a Gold-plus-denial call option — though our Wave 2 audit also revealed that baseline reserve priors ignored deficit, motivating the Wave 2 fix in Section 6!

### Discovery 3: The "5 T1 Engine" Modal Peak — and an Observational U-Curve
Compare win-share-weighted mirror winners against zero-payoff non-winners across 1,440 seats:

| Metric | Mirror Winners (15.73 VP) | Non-Winners (10.48 VP) |
| :--- | :---: | :---: |
| **Total Cards** | **11.05** | 9.48 |
| **Tier-1 Cards** | **4.93** | 4.40 |
| **Tier-2 Cards** | **5.13** | 4.57 |
| **Tier-3 Cards** | **1.00** | 0.51 |
| **Nobles Claimed** | **0.60** | 0.05 (~12x ratio) |
| **Reservation Actions** | **4.96** | 4.81 |
| **Max Single-Color Stack** | **3.82** | 3.49 |

Conditional on purchasing each tier, average first Tier-2 landed at **Round 8.17** (right behind first Tier-1 at **Round 7.41**, versus first Tier-3 at **Round 20.20**), and `Buy T2` overtook `Buy T1` in Midgame (`19.42%` vs. `13.89%`). Meanwhile, **57.22%** of winner share came from seats finishing with **3 to 6 Tier-1 cards**, peaking right at **5 T1s (17.22%)**.

Observationally, conditional win share by final Tier-1 count is U-shaped: `0 T1` won **47.06%** (n=17), dipping to **19.39%** at `4 T1` (n=263), and rising to **53.39%** at `9+ T1` (n=59). Because final card count is outcome-dependent with small extreme bins and selection effects, that pattern does not prove targeting either extreme works on arbitrary boards — it shows how solver outcomes vary across board textures.

### Discovery 4: Half of All Tier-1 Purchases Happened in the Endgame
Across the 40,072 baseline mirror turns, **52.3% of all Tier-1 purchases (`3,412 / 6,528`) occurred in Round 17+** (matching the `50.2%` reported by the companion `t3_breakdown` binary). Visible 0-VP Tier-1 purchases at Round 15+ not detected as immediately completing a visible Noble accounted for **49.48%** of all Tier-1 buys.

Two hypotheses compete here: late-game bonus discounts making Tier-1 cards cheap to pick up, versus baseline `eval.rs` keeping a `1.80` permanent-engine base weight from Round 22 onward (compared to colored tokens at `0.34` up to 6 and `0.18` beyond 6, adjusted by demand weighting, with base Gold at `0.46`). We test what happens when we suppress late engine weight in Section 6.

### Discovery 5: The Noble Paradox and 16+ VP Winning Scores
More than half (**52.78%**) of baseline mirror winners finished with **zero Nobles** (36.81% claimed 1; 10.42% claimed 2+), yet winners still averaged **0.60 Nobles** vs. **0.05** for non-winners (~12x ratio). Only **6.74%** of all 1,440 seats finished "rainbow" (max single color $\le 2$, which won just 0.0%–0.44% in our 100k study), while mirror winners averaged **3.82** in their highest color.

Finally, **53.61%** of baseline mirror games ended with a winning score of 15 VP and **46.39%** ended at **16–18+ VP** (`16: 27.78%`, `17: 13.06%`, `18+: 5.56%`). Across the 100,000 fast games, Player 1 led monotonically (`26.21% -> 25.20% -> 24.77% -> 23.82%`). In the 360 mirror games, P1 led average VP (**12.16 > 12.04 > 11.67 > 11.36**), while P2 (**27.36%**) and P3 (**26.81%**) edged P1 (**22.36%**) — an observed 5-pp P2–P1 difference of only **$z \approx 1.34$** (multinomial null SE $\approx 3.73$ pp), insufficient to establish a seat advantage.

---

## 5. Anatomy of a Real Game: Seed 206 in Slow Motion

In our selected showcase game (`docs/gto_showcase_game.json`, Seed 206, 420 sims / 220 refiner iters, 100 main moves across 25 completed rounds; final scores in seat order: **P1 12, P2 8, P3 15, P4 7**):

- **Round 1 (Moves 1–4):** All four seats open with Take-3 (`W+U+G` or `U+G+R`).
- **Round 2, Move 8:** After Blue and Green both hit **0 in the bank**, Player 4 pivots to **`Reserve T2-2 (Red · 2 VP) + Gold`** at **78.9% frequency** (+0.7 pp estimated EV over Take `W+R+K`) — then cashes that exact card (ID 58) on Round 5 (Move 20) at **99.9% frequency**, jumping from 21.9% to 34.4% root equity.
- **Round 4, Move 15:** Player 3 buys **`T2-2 (Black · 1 VP)`** with zero Gold at **99.9% frequency** (+7.9 pp estimated EV ahead of #2).
- **Rounds 24–25 (The Finish):** P1's estimated root equity reached **84.3%** on Move 93 (P1's turn) and peaked at **86.0%** on Move 94 (P2's turn), before falling to **73.9%** on Move 95. On Move 99, P3 bought **`T2-1 (White · 2 VP)`** and claimed a **+3 VP Noble** to hit **15 VP** — the chosen action had **100.0%** rounded estimated EV (P3 root equity **99.9%**, `endgame_exact: false`) before P4's final Move 100 (`endgame_exact: true`).

Across the separate **360-game baseline mirror study**, the share of all phase decisions recorded with $\ge 2$ actions receiving $\ge 10\%$ strategy weight declined steadily from **40.01%** in Early game (R1–8) to **28.43%** in Midgame (R9–16) and **25.37%** in Endgame (R17+) (with exact reports excluded from the numerator and retained in the phase denominator).

---

## 6. Closing the Audit Loop: The Wave 2 Upgrade, 1,000-Game Base Study, and All Four *Cities of Splendor* Expansions

Before publishing, we ran two adversarial read-only code audits (`overnight_pack/qa/astra_wave1_content_audit.md` and `overnight_pack/studies/astra_wave2_solver_audit.md`) across our Rust engine, JSON studies, and browser JS port — and turned the catches into a live engineering sprint.

### Four Audit Catches Turned Into Merged Fixes (`commit 3f6348d`)

1. **Opening hidden-deck leak (`cfr.rs`, `is_mcts.rs`):** Baseline `967a190` cloned the concrete root state inside `cfr.rs` and unvisited-root MCTS fallbacks; reversing hidden Base decks altered decisions or equity on **100/100** opening deals. Wave 2 (`cfr.rs`, `state.rs`, `is_mcts.rs`) moved to sorted hidden-card pools, **3 common determinizations** averaged across a full **3-opponent (`3x2x2`)** continuation tree, quadratic `t^2` strategy weighting, `qre_tau = 0.0035`, a **75/25** RM+/logit blend, and determinized MCTS fallbacks.
2. **Bank scarcity, choking & late-game tie-break discipline (`eval.rs`, `endgame.rs`):** Wave 2 added held-reserve bank-shortage penalties, depleted-bank color scarcity bonuses, opponent bank-choking Take-3/Take-2 priors, late-game (`>=13 VP` in non-Cities) card-count tie-break discipline suppressing permanent-engine inflation, Noble-completion priors, corrected Max^n micro-phase depth handling, disabled the inherited shallow bound, uncapped final-round branching, and divided the 18,000-node budget per root action. *(Note: Wave 2 remains a DCFR-inspired local RM+ determinization approximation with independently modeled continuation worlds — not canonical full-game DCFR or an exhaustive equilibrium proof.)*
3. **Browser JS stale-edge legality bug (`solver-engine.js`):** Auditing historical JS (`d07d507`) caught **302 / 91,206 (0.331%)** invalid internal PUCT selections when cached child edges were reused across different deck shuffles. Patching Phase 1b to regenerate legal non-root actions per determinization and apply availability-weighted exploration (`1.45 * P(a) * sqrt(avail) / (1 + N)`) reduced invalid action keys to **0 / 88,081** in the repeated Seed 42 test. *(Important caveat: the browser demo retains a simplified 1-opponent-ply concrete-state refiner and has not achieved the native Rust engine's tested deck-order invariance — reversing hidden decks on Seed 42 still nudged JS P1 root equity by ~0.056 pp.)*
4. **Globally balanced 480-game Championship (`bench_wave2.rs`):** To fix the 100-game fixed opponent ordering, we ran **120 distinct boards played four times each** (Hybrid occupying every seat once per board), with all **6 opponent permutations distributed evenly across the 120 boards** (20 boards / 80 games per permutation = **480 games**; note the frozen baseline heuristics inside `bench_wave2.rs` use a smaller `0.0001` score tie-break jitter than the original 100k harness's `0.025`, held constant across baseline vs. upgraded).

| Paired Pure-Rust Verification (`wave2_upgrade_benchmark.json`) | Baseline (`967a190`) | Wave 2 Upgraded (`3f6348d`) | Recomputed Delta |
| :--- | :---: | :---: | :---: |
| **Opening Deck-Reversal Sensitivity (100 deals)** | 100 / 100 failed | **0 / 100 failed** | **-100 failures** |
| **Turn-1 Board-Hot Take-3 (Original 360 deals)** | 93.06% (335/360) | **95.83%** (345/360) | **+2.78 pp** (0 Take-2, 0 Res) |
| **Turn-1 Board-Hot Take-3 (Fresh 1,440 deals)** | 91.74% (1,321/1,440) | **93.75%** (1,350/1,440) | **+2.01 pp** (0 Reserves) |
| **480-Game Balanced Championship — Hybrid** | 49.58% (238.0/480) | **54.69%** (262.5/480) | **+5.10 pp (+24.5 win equiv.)** |
| **480-Game Balanced Championship — Over-Builder** | 26.98% | **21.88%** | **-5.10 pp** |
| **480-Game Balanced Championship — Frozen 1-Ply Eval** | 21.77% | **20.83%** | **-0.94 pp** *(33.85 pp behind Upgraded Hybrid)* |
| **First-Reserved T3 Conversion (360 Pure Mirror Games)** | 27.09% (330/1,218) | **31.11%** (350/1,125) | **+4.02 pp** (1st T3 R5.77 -> R8.86) |

By seat in the 480-game Championship, P1 dipped slightly from **55.0% to 53.3%** (-1.7 pp), P2 held at **53.3%**, while the largest observed gains came in **P3 (45.0% -> 52.9%, +7.9 pp)** and **P4 (45.0% -> 59.2%, +14.2 pp)** — with all 10 Rust tests passing in both debug and release profiles.

### The 1,000-Game Upgraded Base Mirror Study (`base_1000_gto.json`)

We next scaled pure Base self-play nearly 3x to **1,000 games (4,000 seats, 110,832 main decisions in 314.6 seconds)** using 200 SO-ISMCTS simulations and 120 iterations of three-world local RM+ refinement on the general path, with selective PIMC-Max^n endgame dispatch:

- **Even leaner winning engines:** Win-share-weighted winners averaged **15.81 VP** (~27.71 completed rounds; median 28, IQR `[26..29]`) in **10.35 cards** (**3.90 T1 / 5.43 T2 / 1.02 T3**), with **5.21 reservation actions** (across all 110,832 main decisions: `0.340%` empty-Gold reserves, `0.436%` blind reserves, `2.329%` visible deficit-6+ reserves).
- **Two-thirds of winners claimed zero Nobles:** **67.45%** of winner share finished with 0 Nobles (27.15% with 1; 5.40% with 2+), averaging **0.39 Nobles** vs. **0.06** for the losing share (~6.5x ratio; note the upgraded exporter weights losing contributions by $1 - w$).
- **Turn-1 discipline held steady:** P1 chose Board-Hot Take-3 **93.80%** of the time (all 4,000 Turn-1 seats: **94.05%**, 0% Reserve T1/T3/Blind, 0.30% P1 Take-2).
- **Seat shares & 16+ VP scores:** Seat win shares ranged from **21.60%** (P2) to **27.40%** (P3), with P1 at **25.70%** (highest avg VP at **12.34**) and P4 at **25.30%** (an exploratory equal-seat $\chi^2 \approx 7.16, p \approx 0.067$ — insufficient to establish a reliable seat advantage). Winning scores ended at **15 VP in 50.9%** of games and **16–18+ VP in 49.1%** (`16: 27.9%`, `17: 14.3%`, `18+: 6.9%`).
- **Late Tier-1 purchasing remained common:** Across all Tier-1 purchases, **51.03%** still occurred in Round 17 or later, and **51.24%** were zero-point Tier-1 purchases at Round 15+ (note the upgraded counter includes both visible and reserved buys and drops the baseline Noble exclusion, so it shouldn't be compared 1-to-1 with baseline 49.48%). Because Wave 2's engine-weight suppression triggers only when `max_pts >= 13`, late T1 persistence suggests the original permanent-engine weight alone does not explain the pattern, though controlled ablations are still needed to separate strategic value from residual evaluation/search biases.
- **T3 conversion & solver telemetry:** First-reserved T3 conversion held at **30.38%** (`931 / 3,065`, table first T3 at Round 9.12, avg visible deficit 4.62). Across *all* main decisions, the mean local root-selection gap was **0.029 percentage points** (not directly comparable to baseline's 0.090 pp across non-exact reports, and sensitive to sharper weights / lower $\tau$). The endgame module emitted **571** exact-search flags and **1,302** estimated forced-win flags (best-action EV $\ge 99.5\%$; separate counters).

### Four *Cities of Splendor* Expansions, Four Observational Paradoxes (`expansions_gto_study.json`)

Finally, we ran the upgraded solver across **640 expansion games (4 $\times$ 160 games, 69,720 main decisions in 146.27 seconds)** — bringing our upgraded dataset to **180,552 main decisions** (and **220,624** combined with baseline).

*Methodological note: The power and City comparisons below are **observational associations within solver self-play** ($E[W \mid A=1] - E[W \mid A=0]$, with count-based percentage-point differences reported). Because acquiring a power or Conquest depends on the board and a player's existing lead, these spreads do not estimate the causal benefit of chasing that power.*

| Expansion (160 Games Each) | Avg Completed Rounds | Winner Avg VP | Winner T1 / T2 / T3 | Winner Total Cards | Headline Observational Finding |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Cities** | 28.76 | 14.71 | 5.87 / 5.31 / 1.08 | **12.25** | **11-VP City Trap:** `Florence A` (11 VP) & `Pisa A` (11 VP) claimed in **17.50% / 14.71%** of appearances; **17-VP `Bruges B` (0 bonuses)** claimed **45.71%** (100% win share when claimed). |
| **Trading Posts** | **25.61** | **15.99** | 5.64 / 4.54 / 0.83 | **11.01** | **Take-2 Spread:** Most-unlocked `Bonus Gem on Take-2 (2W)` (**65.63%**) had the *smallest* conditional spread (**+9.70 pp**); `+1 Pt/Coat (3K)` (**+31.66 pp**) & `Extra Gem on Buy (3R 1W)` (**+27.53 pp**) led. |
| **The Orient** | 26.50 | 15.61 | 3.44 / 5.20 / **1.73** | **10.38** | **DoubleGold & ReserveNoble:** `DoubleGold` (#1 adopted, **44.22%**) & `ReserveNoble` (#5, **33.28%**, **234/250 = 93.6%** unclaimed) showed **-0.48 pp / -0.88 pp** spreads; `Cascade2` (**+22.43 pp**) & `SatchelCascade1` (**+16.23 pp**) led. |
| **Strongholds** | 28.08 | 15.89 | **8.80** / 4.64 / 0.66 | **14.11** | **83.7 Disruptions / 100 Two-Tower Transitions:** `2,066` 2+-tower removals & `111` Conquests per `2,469` 2-tower transitions (`83.68%` / `4.50%`); `Buy` surged to **43.91%** of turns and winners averaged **8.80 T1s**! |

*(Displayed tier means sum within 0.01 of the exported winner total due to independent rounding.)*

1. **Cities — High-VP Flexibility vs. Low-VP Bonus Lock:** Rigid low-VP Cities were rarely claimed when present (`Lisbon A` 13 VP: **7.69%**; `Pisa A` 11 VP: **14.71%**; `Florence A` 11 VP: **17.50%**). Meanwhile, **17-VP `Bruges B`** (0 fixed bonuses) was claimed **45.71%** of appearances (**100%** win share when claimed), and **`Lisbon B` (15 VP)** and **`Florence B` (12 VP)** topped claim frequency at **50.00%** (**93.33%** win share). Multiple players finished holding a City in **5.0% (8/160)** of games — illustrated in our separate Seed 301 showcase (`trace_cities.json`, 30 completed rounds), where P2 claimed `Lisbon B` at 15 VP and edged P3's `Pisa B` at 14 VP.
2. **Trading Posts — Fastest Format and Biggest Coat Spreads:** *Trading Posts* was the fastest tested format (**25.61** completed rounds — **2.10** fewer than upgraded Base and **0.89** fewer than Orient). While `Bonus Gem on Take-2 (2W)` was unlocked by **65.63%** of seats, it showed the smallest conditional win-share difference (**28.33%** vs. **18.64%**, **+9.70 pp**). Much larger conditional spreads were associated with **`+1 Pt per Coat of Arms (3K)`** (**44.09%** vs. **12.44%**, **+31.66 pp**; winners averaged **2.46** Coats vs. **1.43** for the losing share), **`Extra Gem on Purchase (3R 1W)`** (**43.54%** vs. **16.01%**, **+27.53 pp**), **`Double-Value Gold (3U 1K)`** (**34.22%** vs. **21.19%**, **+13.03 pp**), and the rare **`+5 VP (5G + Noble)`** tile (**1.41%** unlock rate $\to$ **88.89%** win share — 8 win equivalents across just 9 qualifying seats).
3. **The Orient — Smallest Expansion Collection, Highest Tier-3 Volume:** Among the four expansion studies, *The Orient* produced the smallest average terminal card collection (**10.38** cards — just above upgraded Base's **10.35**, noting `purchased` excludes separate DoubleGold vouchers, removes sacrificed cards, and includes free cascade acquisitions) and the highest average Tier-3 count of any format (**1.73**; winners made **3.21** direct Orient purchases vs. **2.51** for the losing share). `DoubleGold` (#1 purchased power, **44.22%** seat adoption, **341** buys) and `ReserveNoble` (#5, **33.28%**, **250** buys, with **16/250** claimed and **234/250 = 93.6%** remaining unclaimed) were associated with slightly negative conditional spreads (**-0.48 pp** and **-0.88 pp**). By contrast, **`Cascade2`** (**42.11%** vs. **19.67%**, **+22.43 pp**), **`SatchelCascade1`** (**38.39%** vs. **22.16%**, **+16.23 pp**), **`DiscardBonuses`** (**+9.52 pp**), and **`Satchel`** (**+8.25 pp**) showed the largest positive conditional associations.
4. **Strongholds — Board Control Flips Splendor's Tier-1 Curve:** In *Strongholds*, every card purchase lets you place a tower, move an existing tower when your supply is exhausted, or remove an opponent's tower; reaching 3 towers on a card enables an optional additional **Conquest** purchase of that card when affordable (normal gem/Gold payment required). Across 160 games, the solver logged **2,469** transitions to two-tower stacks (`15.4/game`), **2,066** opponent removals from stacks of 2+ towers (**83.68** disruption events per 100 two-tower transitions), and **111** Conquest purchases across **103** seats (**4.50** Conquests per 100 two-tower transitions; seats executing at least one Conquest showed **33.01%** vs. **23.46%** win share, **+9.55 pp**). With **66.94%** of placements aimed at Tier-3 cards and **18.33** opponent removals per game, *Strongholds* completely inverted Base Splendor's build profile: `Buy` actions surged to **43.91%** of main decisions and winners accumulated **14.11 cards — including 8.80 Tier-1 cards!**

---

## 7. Why Radical Transparency Beat Marketing Polish

Running adversarial read-only audits across every file in this project was the single highest-leverage step we took:

- It kept us from overclaiming global Nash convergence, canonical DCFR guarantees, or causal interpretations on observational expansion spreads.
- It caught our off-by-one round-counter export, incompatible `pure_pct` denominator, fixed opponent ordering in the 100-game Championship, and superseded T3 probe count.
- Most importantly, it caught real search bugs — concrete-state opening deck leakage in baseline `cfr.rs` and stale-edge PUCT reuse in historical `solver-engine.js` — directly driving our Wave 2 fixes (`0/100` deck-reversal failures, `0/88,081` JS stale-edge picks, and `54.69%` across a globally balanced 480-game Championship).

Open engineering frontiers remain: profiling inline fixed-capacity `Copy` arrays inside `GameState` to eliminate rollout heap allocations, targeting `wasm32` so the browser runs the native Rust core directly, and benchmarking neural value/policy models trained on large-scale upgraded self-play trajectories against calibrated `eval.rs`.

---

## 8. Try It Yourself

- **Interactive Zero-Backend Browser Studio & Move Grader:** https://matthewlandonyin.com/demos/splendor-gto/
- **Daily 4-Player Splendor GTO Puzzle (30 Verified Tactical Spots):** https://matthewlandonyin.com/demos/splendor-gto/daily.html
- **Slow-Motion Annotated Base & Expansion Replays:** https://matthewlandonyin.com/demos/splendor-gto/#clips
- **Source Repository (Rust Engine, PyTorch Trainer & Study Harnesses):** https://github.com/mlyin/splendor-gto-solver

Multiplayer games are messier, richer, and far less solved than the tidy two-player zero-sum world most AI textbooks inhabit. Four-player Splendor turns out to be a nearly ideal laboratory for seeing why — fast enough to simulate 32,000 times a second in pure Rust, yet subtle enough to break scalar minimax, expose subtle horizon and audit traps, and reward genuine curiosity over rigid rules of thumb.
