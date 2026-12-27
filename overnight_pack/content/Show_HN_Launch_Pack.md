# Show HN Launch Pack — 4-Player Splendor Hybrid Solver (Astra-Audited)

- **Live Zero-Backend Browser Demo:** https://matthewlandonyin.com/demos/splendor-gto/
- **Daily 4-Player Splendor GTO Puzzle (30 Verified Tactical Spots):** https://matthewlandonyin.com/demos/splendor-gto/daily.html
- **Source Repository:** https://github.com/mlyin/splendor-gto-solver
- **Audit Status:** Every claim below has been audited by Astra (`gpt-6.3-astra --audit --effort high`, `overnight_pack/qa/astra_wave1_content_audit.md`) against `engine/src/**`, `docs/study_100k_results.json`, `docs/gto_showcase_game.json`, `training/model.py`, and `solver-engine.js`, with all 25 critical findings (`C01`–`C25`) and precision tightening applied.

---

## 1. Five Show HN Title Variants

1. **Show HN: A zero-dependency Rust solver for four-player Splendor, tested over 100k games** *(Recommended — exact, credible, zero overclaiming)*
2. **Show HN: Why 2-player minimax breaks on the 3D four-player simplex – a Splendor solver in Rust** *(Strongest conceptual hook for systems/AI readers)*
3. **Show HN: A four-player Splendor solver in 10.3k LOC of dependency-free Rust (+ live browser demo)** *(Highlights systems craft + instant playability)*
4. **Show HN: SO-ISMCTS, local RM+ refinement, and Max^n for four-player Splendor (pure Rust + JS demo)** *(Most explicit about algorithms)*
5. **Show HN: Four-player Splendor (+ all 4 Cities expansions) solver and 100k-game study in pure Rust** *(Best when emphasizing full expansion catalog)*

---

## 2. Tight Technical Launch Post (First Comment by Author)

Hi HN,

I built a source-available solver and interactive GTO Wizard–style analyzer for **4-player Splendor** plus all four *Cities of Splendor* expansions (Cities, Trading Posts, The Orient, and Strongholds).

- **Live browser demo (no backend required):** https://matthewlandonyin.com/demos/splendor-gto/
- **Source repository (Rust engine, PyTorch trainer, React studio, 100k-game study):** https://github.com/mlyin/splendor-gto-solver

### Why 4-player Splendor breaks 2-player game-tree intuition

In 2-player constant-sum games, payoffs live on a 1D interval ($u_1 + u_2 = 1$): hurting your opponent directly helps you by the exact same amount, so scalar minimax and alpha-beta pruning work cleanly. In a 4-player race, win shares live on the **3-dimensional probability simplex** $\Delta^3 = \{u \in \mathbb{R}_{\ge 0}^4 : \sum_{i=1}^4 u_i = 1\}$ (a tetrahedron). Spending a turn to deny one opponent slows both of you and can push probability mass straight toward the two uninvolved players instead of toward you.

In a 19,992-game test pitting 1 Aggressive Blocker archetype against 3 one-ply evaluation bots (`splendor-100k`), the blocker earned **4.27%** win share while the three non-blocking seats averaged **31.91%** each (vs. 25.0% four-player parity). That tests the full blocking archetype rather than isolating individual blocking moves, but it illustrates how badly 2-player denial habits translate to a 4-player table.

### Architecture (10,319 tracked LOC of dependency-free Rust)

`engine/Cargo.toml` has **zero external dependencies** — custom Xoshiro256++ PRNG seeded with SplitMix64 (`rng.rs`), recursive-descent JSON parser/serializer (`json.rs`), multithreaded `TcpListener` HTTP/1.1 + static server (`server.rs`), and optional pure-Rust neural network inference (`nn_bridge.rs`).

1. **12-Variant Turn Phase Automaton (`TurnPhase`):** Handles Base Splendor + all 4 expansions (120 cards, 10 Nobles, 14 City faces across 7 physical double-sided pairs, 5 Trading Posts, Strongholds) by breaking compound turn effects (Orient Satchel/Cascade/Reserve Noble, Trading Post bonus gems, Stronghold placement/Conquest, discards, Noble/City choice, GameOver) into compact sequential decisions.
2. **Dispatcher (`hybrid.rs`):** Eligible near-endgame positions ($\ge 13$ VP, final round, or near a City claim) dispatch first to a depth- and budget-limited **PIMC-Max^n endgame search** (`endgame.rs`) with prior ordering, selective branching, transposition memoization, and shallow $\sum u_i = 1$ cutoffs.
3. **General-Game Search (`is_mcts.rs` + `cfr.rs`):** All other positions run multi-threaded **SO-ISMCTS** (scoped independent worker trees merged at the root, propagating 4-player `[f64; 4]` value vectors with availability-damped PUCT and policy-guided rollouts), followed by a **DCFR-inspired local RM+ root refiner** over the top 8 candidates (2 opponent plies, depth-limited leaves blended 65% MCTS anchor / 35% explicit continuation evaluation) mixed 55/45 with a truncated logit response ($\tau = 0.0055$, logit zeroed beyond a 2.5-percentage-point gap). We call this pipeline "Hybrid GTO" as a product shorthand; it is a practical heuristic/search approximation and makes no full-game Nash or CCE convergence guarantee.
4. **Optional PyTorch Residual MLP (`training/`):** 224 seat-rotated input features $\to$ 256-dim 2-block ResNet $\to$ 256-slot policy logits, 4 seat-relative value logits, and 256-slot advantage/regret predictions exported to JSON and loaded into Rust with zero FFI. (All archived 100k and mirror study runs below pass `None` for neural weights and rely purely on the calibrated `eval.rs` heuristic.)

The browser demo (`solver-engine.js`) shares the canonical card/noble/city catalog and several `eval.rs` coefficients, implementing a simplified client-side deck-randomized MCTS with Common Random Numbers (CRN) resampling and a shallower 1-opponent-ply regret/logit refiner so it runs locally with zero server costs.

### Benchmarks & Empirical Findings (`docs/study_100k_results.json`)

- **Throughput (archived 14-worker release LTO run):** **100,000 four-player Base games** (400,000 seats, ~28.15 completed rounds/game $\approx$ 11.26M main turns across 8 archetypes including 49,842 exhaustive 1-ply lookahead seats) completed in **3.12 seconds** (**~32,051 games/sec**, **~128,205 seats/sec**, **~3.61M main turns/sec**).
- **Interactive native latency (local 10-run release benchmark, 1,600 sims, 400 refiner iters, 4 threads):** Base opening median **13 ms** (range 12–26 ms); all expansions **14 ms** (12–35 ms); Cities endgame Max^n **49.5 ms** (46–70 ms).
- **360-game Pure Hybrid Self-Play Mirror (`40,072` main decisions, `1,440` seats, `34.82s` across workers):**
  - **P1 Turn 1:** 335/360 (**93.06%**) took 3 distinct gems containing $\ge 2$ of the top-3 board-demand colors; 21/360 (**5.83%**) off-color Take-3; 3/360 (**0.83%**) Take-2; 1/360 (**0.28%**) Reserve T2; 0/360 (**0.00%**) Reserve T1, Reserve T3, or Blind Reserve.
  - **Winner Anatomy (avg 15.73 VP, ~27.83 completed rounds):** **11.05** total cards (**4.93** T1, **5.13** T2, **1.00** T3), **4.96** reservation actions, **3.82** max single-color bonuses, **0.60** Nobles vs. **0.05** for non-winners (~12x ratio). Yet **52.78%** of mirror winners finished with **0 Nobles**.
  - **Reservation discipline:** Visible reserves made up **22.90%** of R1–8 decisions and **19.18%** of R9–16 decisions; reservations made while bank Gold = 0 were **0.402%** of all main decisions; blind deck reserves were **0.512%**; visible reserves at deficit $\ge 6$ were **3.214%**.
  - **16+ VP finishes:** **53.61%** of mirror games ended with a winning score of 15 VP and **46.39%** ended at 16–18+ VP.
- **100-game Championship vs. Top 3 Fast-Benchmark Archetypes:** Hybrid earned **44.0%** win share vs. `Over-Builder (8+ T1)` (**32.0%**), `GTO Eval 1-Ply` (**20.0%**), and `Noble Hunter` (**4.0%**). (Caveat: at $N=100$, Hybrid's binomial SE is ~4.96 pp, and the benchmark harness kept fixed relative seat order for the three heuristic opponents — we're fixing full seat randomization in our next benchmark pass.)

Happy to dig into the audit-driven fixes too — after our read-only code audit flagged hidden-deck leakage in `cfr.rs` (`100/100` deals), a `0.331%` stale-edge legality bug in `solver-engine.js`, and fixed opponent ordering in the 100-game Championship, we fixed all three (`0/100` hidden-deck leaks via 3-world full-orbit `3x2x2` CFR, `0%` JS illegal sim picks with availability-damped PUCT, and **54.69%** win share across a fully balanced 480-game rotated Championship vs. Frozen Top-3, plus a 1,000-game Base study and 4x160-game *Cities of Splendor* expansion studies in `overnight_pack/studies/`).

---

## 3. Tough Hacker News FAQ (15 Technical Questions & Rigorous Answers)

### Q1: Is this *actually* a GTO / CFR equilibrium solver, or MCTS with a local regret refiner bolted onto the root?
Be completely direct: **it is a heuristic/search hybrid (SO-ISMCTS + restricted local RM+ root refiner + selective PIMC-Max^n), NOT a full-game tabular CFR or Nash equilibrium solver.**
- `is_mcts.rs` samples observer-consistent determinizations of hidden deck orders and opponent blind reserves, estimating 4-player win-share vectors `[p1, p2, p3, p4]` for root actions (unvisited actions receive fallback leaf evaluation).
- `cfr.rs` constructs a compact heuristic-payoff subgame over at most 8 root candidates, at most 3 replies by the next seat, and at most 2 replies by the seat after that (the fourth seat's utility is tracked in `[f64; 4]` but does not generally receive a decision node). Depth-limited leaves blend 65% MCTS Q-values with 35% explicit continuation evaluation (terminal states return exact terminal utilities).
- `endgame.rs` runs **before** MCTS on eligible near-endgame positions; when it triggers, it bypasses MCTS and `cfr.rs` completely (`cfr_iterations: 0`) and computes an exponential action distribution directly over Max^n values.

We use "Hybrid GTO" as a concise interface label, not a mathematical claim of global equilibrium play.

### Q2: Wait — is `cfr.rs` actually canonical DCFR(1.5, 0, 2.0), and what does your `0.090%` gap measure?
No — calling it canonical DCFR(1.5, 0, 2.0) is imprecise, and our `0.090%` metric is **not** a global exploitability bound. Specifically:
1. **Update rule differences vs. Brown & Sandholm (2019):** `cfr.rs` uses $R_t(a) = \max(0, \frac{t^{1.5}}{t^{1.5}+1} R_{t-1}(a) + r_t(a))$ and $S_t(a) = S_{t-1}(a) + (\frac{t}{t+1})^2 \sigma_t(a)$. Unlike canonical DCFR($1.5, 0, 2$), it floors regrets at zero (`disc_neg = 0.0`) instead of discounting negative regrets by $1/2$, applies $(\frac{t}{t+1})^2$ only to the newly added strategy contribution rather than discounting historical accumulated strategy sums, and propagates `reach_weight` recursively without using it in the updates. It is accurately described as a **DCFR-inspired local RM+ refiner**.
2. **What `0.090%` actually measures:** Across recorded non-exact solver reports (excluding single-legal-action turns and reports flagged exact, so $\le 39,844$ of the 40,072 main decisions), `epsilon_nash_gap` computes $\max_{a \in K} Q_{p_0}(a) - \sum_{a \in K} \sigma_{\text{blend}}(a) Q_{p_0}(a)$ over the retained candidate set $K$ (top 8 in Rust). It measures only the root player's estimated action-selection gap relative to the highest-valued retained candidate under the solver's own continuation model — excluding omitted actions, multi-turn deviations, other seats' incentives, and heuristic model error.

### Q3: What about 4-player Nash non-uniqueness and CCE convergence?
Multiplayer constant-sum games ($N > 2$) **can** admit multiple Nash equilibria with different player payoffs (unlike 2-player constant-sum games, which have a unique game value). In game theory, standard external-regret minimization guarantees that the empirical **joint distribution of play** approaches the Coarse Correlated Equilibrium (CCE) set when every player's average external regret vanishes — not that separately averaged marginal strategies converge to Nash, especially after adding logit blending. We have **not** established Nash or CCE convergence for this hybrid solver; its strength is empirical, not certified by a global theorem.

### Q4: Why blend a truncated logit response (`0.55 RM+ + 0.45 logit`) instead of outputting pure RM+ average strategies?
Strictly speaking, this is a **truncated logit response**, not a formal McKelvey–Palfrey Quantal Response Equilibrium (which requires a mutually consistent fixed point across all players' quantal responses).
- In Rust (`cfr.rs`), the final root mixture blends **55%** weighted RM+ average strategy with **45%** truncated logit weights ($\propto \exp(-\Delta/\tau)$ with $\tau = 0.0055$, where the logit term drops to 0 for actions $> 2.5$ percentage points below the best retained estimate; note that the 55% RM+ term can still assign small positive mass outside 2.5 pp).
- In JS (`solver-engine.js`), $\tau = 0.0025$ with an adaptive blend (35% RM+ / 65% logit only when `max(cfrAvg) < 0.72`, otherwise 100% logit).
- The goal is pragmatic smoothing across Monte Carlo near-ties without manually asserting a formal QRE fixed point.

### Q5: Does your solver leak hidden information inside the refinement or heuristic evaluation paths?
Our original baseline (`commit 967a190`, audited in `astra_wave1_content_audit.md`, finding `C06`) **did** leak concrete hidden-deck state in `cfr.rs:174–181` (`100/100` deals leaked on a hidden-deck invariance test) and unvisited-root MCTS fallbacks!
We fixed this directly in our Wave 2 engine upgrade (`wave2_upgrade_benchmark.json`): `cfr.rs` now averages a full-orbit 3-opponent (`3x2x2`) continuation tree across **3 sorted-pool observer-consistent common determinizations**, and `is_mcts.rs` determinizes unvisited-root fallbacks — dropping hidden-deck leak sensitivity from **`100/100` leaked to `0/100` leaked** across 100 paired deals while lifting balanced 480-game rotated Championship win share from `49.58%` to **`54.69%`** (`262.5/480`)!

### Q6: Doesn't determinized search suffer from strategy fusion and non-locality?
PIMC solves sampled worlds independently and is well-known to suffer from strategy fusion and non-locality. Single-Observer ISMCTS (Cowling et al., 2012) shares one action-history tree across determinizations for the acting observer, which mitigates some strategy fusion at the root, though determinized search still ignores signaling / belief updates from opponent moves. In Base Splendor, hidden state consists primarily of **unresolved chance** (unseen deck order) rather than private hands, with genuine **opponent-private information** limited to blind deck reserves (`is_public = false`, used on **0.512%** of mirror turns). That structure makes SO-ISMCTS a practical baseline once concrete-state leakage in `cfr.rs`/`eval.rs` is closed.

### Q7: Why does 2-player minimax break in 4-player Splendor? What about paranoid search?
In 2-player constant-sum games, payoffs live on a 1D segment ($u_1 + u_2 = 1$), so opposing payoff changes cancel one-for-one ($\Delta u_1 = -\Delta u_2$). In 4-player Splendor, win shares live on the **3-dimensional simplex $\Delta^3$**. Lowering seat $j$'s win share via a costly move does not force your own share up — probability mass can migrate to seats $k$ and $l$.
Paranoid search collapses 4 players back to 2 by modeling all three opponents as a 3-vs-1 coalition maximizing $-u_{\text{me}}$. That pessimistic coalition model is useful if your objective is worst-case robustness against collusion, but in self-interested 4-player Splendor it assumes rivals will destroy their own winning tempo solely to block you. Vector-valued search (`[f64; 4]`) models each opponent as maximizing its own component $u_i$.

### Q8: Wait — your telemetry shows `49.48%` of Tier-1 purchases are late 0-VP visible T1s and `35.23%` are printed-cost $\ge 5$, 0-VP T1s. Is that real strategy or `eval.rs` bias?
That is genuinely an open question — and a fair critique of the heuristic backbone:
- First, exact definition: `late_0vp_t1_pct_of_t1 = 49.48%` counts **visible** Tier-1 purchases at Round 15+ with 0 printed VP that did not immediately satisfy a 1-missing-bonus Noble check (`splendor_100k.rs:1105–1125`), divided by total T1 purchases (including reserved T1s). Total endgame T1 buys (Round 17+, all VP) account for **3,412 / 6,528 = 52.3%** of all T1 purchases.
- Why does it happen? Partly because late-game bonus discounts can make T1 cards cheap to pick up for Noble paths or T2/T3 discounts (though we did not export exact net token payments), and partly because `eval.rs` retains a base `engine_weight` of **1.80** after Round 22 (before demand weighting and diminishing returns above 5 bonuses of one color), which can keep incentivizing permanent bonuses even when only 2–3 turns remain in the game. Diagnosing how much is legitimate endgame discounting vs. evaluation bias is an active next step.

### Q9: Why did `Over-Builder (8+ T1)` win the 100k benchmark (`52.15%`), while Hybrid led the 100-game Championship (`44.0%` vs `32.0%` vs `20.0%` vs `4.0%`)?
Let's separate the verified facts from over-claimed causation:
- In the **100,000-game fast benchmark** (one exhaustive 1-ply successor-evaluating bot `GTO Eval 1-Ply` at **51.53%** and seven action-scoring heuristic bots led by `Over-Builder 8+ T1` at **52.15%**, `Noble Hunter` **28.39%**, `Adaptive Hybrid` **23.16%**, `Aggressive Blocker` **20.92%**, `5–6 T1` **18.57%**, `2-Color` **4.85%**, `Big-Money Rush` **0.64%**), heavy Tier-1 accumulation beat rigid low-T1 scripts.
- In the separate **100-game Championship**, Hybrid (`best_action()`, 400 sims / 200 refiner iters + Max^n) recorded **44.0%** vs. `Over-Builder` **32.0%**, `GTO Eval 1-Ply` **20.0%**, and `Noble Hunter` **4.0%**.
- **Two important methodological caveats:** (1) At $N=100$, Hybrid's 44% has a binomial SE of ~4.96 pp (the 12-pp gap over Over-Builder is ~1.39 SE under a simple multinomial approximation), and (2) `splendor_100k.rs:1501–1525` rotated Hybrid's seat across workers (28/28/28/16 under 14 threads) while keeping the three heuristic opponents in fixed relative seat order (putting `Over-Builder` in P1/P2 100% of games and `Noble Hunter` in P4 84% of games). Also, the Championship did not export card-count breakdowns, so the `4.93 T1 / 5.13 T2 / 1.00 T3 / 4.96 reserves` anatomy comes from the separate **360-game pure mirror study**, not the Championship.

### Q10: Why write the Rust engine with zero external dependencies, and how fast is it?
`engine/Cargo.toml` lists zero external crates (`opt-level = 3`, `lto = true`, `codegen-units = 1`). All **10,319 tracked lines of Rust** (`rng.rs` 62, `json.rs` 319, `is_mcts.rs` 470, `cfr.rs` 393, `endgame.rs` 266, `nn_bridge.rs` 240, `server.rs` 947, `splendor_100k.rs` 1,917, core rules/state/types/data 2,944, plus binaries/codec/eval) depend solely on `std`.
Measured benchmarks:
- **Fast study (archived 14-worker run):** 100,000 Base games (400,000 seats, ~28.15 completed rounds/game $\approx$ 11.26M main turns) in **3.12 seconds** (**~32,051 games/sec**, **~128,205 seats/sec**, **~3.61M main turns/sec**). *(Note: `rules.rs` increments `state.round` before setting `GameOver`, so raw exported `avg_100k_round = 29.15` corresponds to ~28.15 completed rounds, and `avg_winning_round = 28.83` corresponds to ~27.83 completed rounds — verified directly by $40,072 / (360 \times 4) = 27.828$.)*
- **Mirror study:** 360 Hybrid games (40,072 main decisions) in **34.82 seconds** across workers (~0.87 ms amortized aggregate time per main decision).
- **Interactive native solve (local 10-run release benchmark, 1,600 sims, 400 refiner iters, 4 threads):** Base opening median **13 ms** (12–26 ms); Orient cascade **17.5 ms** (15–21 ms); Strongholds conquest **10 ms** (7–14 ms); All expansions **14 ms** (12–35 ms); Cities endgame Max^n **49.5 ms** (46–70 ms).

### Q11: How faithful is the live browser solver (`solver-engine.js`) compared to the native Rust engine?
Do **not** call it exact parity — it is a simplified client-side port sharing the canonical 120-card / 10-Noble / 14-City catalog (`catalog.json`) and several `eval.rs` coefficients, with concrete differences:
- **What JS adds for low-budget stability:** CRN full-coverage seeding (3 sampled deck configurations per action), a top-6 CRN playoff topping contenders up to $\ge 45$ visits, and a 16-candidate category-stratified refiner (`index.html` requests 750 sims manually / 360 in autoplay, 220 refiner iters; function default is 480 sims).
- **What native Rust has that JS simplifies or omits:** Multi-threaded search, availability-damped PUCT, PIMC-Max^n endgame search, 2-opponent-ply refinement (JS uses 1 ply), optional ResNet inference, full explicit micro-phase decisions for Orient Noble reservation / Satchel pairing / Stronghold moves / discards / multi-Noble choices (JS automates or simplifies several of these), and slightly different reserved-card / Cities-wildcard / Strongholds eval terms.
- **Audit-driven JS search fix (`C07` resolved):** Our read-only audit caught that early `solver-engine.js` reused cached child edges across different deck determinizations without re-filtering `legalActions(st)` (`302 / 91,206 = 0.331%` invalid internal simulation picks on Seed 42). We patched Phase 1b in production (`matthewlandonyin.com/demos/splendor-gto/`) to re-check `legalActions(st)` per determinization at every non-root node and use true availability-damped PUCT (`Math.sqrt(e.avail)`), eliminating stale cached edges (`0%` illegal internal sim picks verified across all 5 presets).

### Q12: How does your Max^n endgame solver prune a 4-player tree, and are those 228 exact calls mathematically certified?
First, the correct shallow pruning bound (Luckhardt & Irani / Korf / Sturtevant):
- Because payoffs are non-negative and sum to 1 ($\sum_{i=0}^3 u_i = 1$), if the parent player $p$ already has an incumbent value $b = \text{best\_val}[p]$, then at a child node controlled by a **distinct** player $q \ne p$, once $q$ finds a move yielding $u_q \ge 1 - b$, we necessarily have $u_p \le 1 - u_q \le b$ — so that child cannot improve $p$'s incumbent and can be cut off immediately. (Note: $q$'s attainable utility *can* exceed $1-b$; $1-b$ is the cutoff threshold, not an upper cap on $q$.)
- Second, honest caveat on `endgame.rs` exactness (`C09`): in the 360-game mirror study, **228** calls were flagged `endgame_exact: true` (including **4** flagged `forced_win: true`, meaning root value $\ge 0.995$). However, auditing `endgame.rs:174–265` revealed that the current implementation passes `1 - best_val[p]` even across same-player micro-phases, caches cutoff values in the transposition table without storing the incoming bound, stops at `0.9999`, and sets `has_hidden = false` in final rounds whenever no opponent holds a blind reserve even if deck refills matter. So treat those 228 flags as heuristic solver labels pending exhaustive small-state validation, not formal proofs.

### Q13: In the 100k benchmark P1 won `26.21%` (monotonic P1 > P2 > P3 > P4), yet in the 360 mirror games P2 (`27.36%`) and P3 (`26.81%`) beat P1 (`22.36%`). Is P1 disadvantaged?
No — the 360-game sample is far too small to conclude P1 is disadvantaged!
- Because the four seat outcomes in a single game are mutually exclusive (negatively correlated), under a simplified equal-seat multinomial null model ($p_i = 0.25$), the approximate standard error of the *difference* $P2 - P1$ is $\sqrt{(0.25 + 0.25) / 360} \approx \mathbf{3.73\text{ pp}}$ (not the single-seat SE of $2.28\text{ pp}$).
- The observed 5.0-pp P2–P1 gap is only **$z \approx 1.34$** — well within ordinary sampling noise.
- What *is* a verified descriptive pattern in the 360 mirror games is the average VP ordering (**P1 12.16 > P2 12.04 > P3 11.67 > P4 11.36**), alongside **46.39%** of games ending at 16+ VP (`16: 27.78%`, `17: 13.06%`, `18+: 5.56%`). Note that our exporter recorded final winning VP, not how often an initial 15-VP trigger was actually overtaken on the final round.

### Q14: How does the PyTorch neural network pipeline work, and is it canonical Deep CFR?
`training/model.py` defines an optional 224-input, 256-hidden, 2-residual-block MLP (`SplendorGTONet`) outputting raw logits for three heads: 256-slot compact action policy (note: the 256-slot encoding includes hash collisions for Stronghold moves rather than unique IDs for every action), 4 seat-relative values, and 256-slot positive-advantage/regret predictions.
- `training/export_weights.py` writes JSON decimal weights rounded to 6 decimal places, which Rust (`nn_bridge.rs`) loads into `f32`, masks policy outputs onto legal actions, and rotates normalized values back into absolute seat indices (blending 70% neural policy / 30% heuristic prior and 75% neural value / 25% heuristic value before rollout blending).
- The code supports Apple Silicon MPS, CUDA, or CPU. `train_deep_cfr.py` distills solver-generated regret targets rather than implementing full canonical Deep CFR reservoir sampling / neural-regret traversal, and Rust's `action_regrets` head is not currently wired into the demonstrated search loop. All archived benchmark numbers in `study_100k_results.json` ran with `model = None`.

### Q15: What tests exist, what is the license, and how reproducible is the 100k study?
- **Tests (`engine/src/lib.rs`):** 7 targeted tests checking canonical catalog counts (120 cards, 10 Nobles, 14 Cities), randomized games across 8 expansion configurations, selected expansion mechanics, determinization, and solver-output sanity checks. (Not an exhaustive test of every individual card interaction.)
- **Reproducibility:** The repository includes the seeded benchmark harness (`engine/src/bin/splendor_100k.rs`) and archived JSON (`docs/study_100k_results.json`). Note that `splendor_100k.rs` partitions work using `std::thread::available_parallelism()`, so exact strategy counts and the blocker count ($T \lfloor 20,000 / T \rfloor = 19,992$) match a **14-worker** release run; different core counts will produce slight seed/partition shifts.
- **License:** Currently source-available on GitHub (`engine/Cargo.toml` does not yet declare an SPDX license file; an explicit `LICENSE` file is planned before tagging v1.0).
