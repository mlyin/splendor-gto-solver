# LinkedIn Systems & Quant Engineering Post (Astra-Audited)

**Target Audience:** Quant engineers, ML/RL researchers, systems engineers, Rust developers, technical founders.
**Tone:** Crisp, data-driven, engineering-first, mathematically honest (zero hype, zero unverified claims).

---

## Post Copy

I built a four-player Splendor solver (+ all four *Cities of Splendor* expansions) in 10,319 lines of zero-dependency Rust, benchmarked 100,000 games and 40,072 hybrid self-play turns, and shipped a simplified zero-backend browser demo.

Most game-AI builds target 2-player constant-sum games (Chess, Go, Heads-Up Poker), where payoffs live on a 1D interval ($u_1 + u_2 = 1$) and opposing changes cancel pairwise. Four-player games live on the 3-dimensional probability simplex $\Delta^3$ ($\sum_{i=1}^4 u_i = 1$): spending tempo to hurt one rival can transfer win equity straight to passive bystanders instead of to you.

### 1. Zero-Dependency Rust Systems Architecture (10,319 Tracked LOC)
`engine/Cargo.toml` has zero external crates (`opt-level = 3`, `lto = true`, `codegen-units = 1`) — custom Xoshiro256++ PRNG, recursive-descent JSON parser/serializer, multithreaded `TcpListener` HTTP/1.1 server, and optional pure-Rust inference for a PyTorch residual MLP exported as JSON weights.

- **12-variant `TurnPhase` state machine:** Decomposes compound multi-expansion turns (Orient Satchel/Cascade/Reserve Noble, Trading Post bonus gems, Strongholds placement/Conquest, discards, Noble/City choice, GameOver) into compact sequential decisions.
- **Measured simulation throughput (archived 14-worker release run):** **100,000 four-player Base games** (400,000 seats, ~28.15 completed rounds/game $\approx$ 11.26M main turns across 8 archetypes including 49,842 exhaustive 1-ply lookahead seats) in **3.12 seconds** (**~32,051 games/sec**, **~128,205 seats/sec**, **~3.61M main turns/sec**).
- **Hybrid solver dispatch:** Eligible near-endgame states ($\ge 13$ VP, final round, or near a City claim) dispatch first to a depth- and budget-limited **PIMC-Max^n** search with shallow $\sum u_i = 1$ cutoffs. All other positions run multi-threaded **SO-ISMCTS** (4-player `[f64; 4]` value vectors, availability-damped PUCT) followed by a **DCFR-inspired local RM+ root refiner** blended with a truncated logit response ($\tau = 0.0055$).
- **Interactive native latency (local 10-run release benchmark, 1,600 sims, 400 refiner iters, 4 threads):** Base opening median **13 ms** (range 12–26 ms); all expansions **14 ms** (12–35 ms); Cities endgame Max^n **49.5 ms** (46–70 ms).

### 2. Three Empirical Findings (and Honest Methodological Caveats)
1. **The 4-Player Blocking Penalty (19,992 rotated games):** Pitting 1 Aggressive Blocker archetype against 3 strong one-ply evaluation bots dropped the blocker to **4.27%** win share while the three non-blocking seats averaged **31.91%** each (vs. 25.0% parity). While that tests the full archetype rather than isolating individual blocks, it illustrates the multiplayer tempo penalty of aggressive denial.
2. **100k Fast Benchmark vs. 100-Game Championship:** Over 100,000 fast games without multi-turn search, `Over-Builder (8+ T1)` (**52.15%**) and exhaustive 1-ply `GTO Eval` (**51.53%**, avg 10.91 T1s across all seats) led the 8-archetype field. In a separate 100-game Championship against the Top 3, the full Hybrid solver recorded **44.0%** vs. `Over-Builder` (**32.0%**), `GTO Eval 1-Ply` (**20.0%**), and `Noble Hunter` (**4.0%**) — a +24 percentage-point descriptive gap over the 1-ply evaluator (noting $N=100$ ~5 pp SE and fixed relative opponent seat ordering in that harness).
3. **Pure Hybrid Mirror Anatomy (360 games, 40,072 main decisions):** Winning seats averaged **4.93 T1, 5.13 T2, 1.00 T3, 4.96 reservation actions, and 0.60 Nobles** (yet **52.78%** of winners finished with 0 Nobles). Visible reserves accounted for **22.90%** of R1–8 turns and **19.18%** of R9–16 turns, while empty-Gold reserves made up just **0.402%** of all main decisions.

### 3. Simplified Zero-Backend Browser Demo
To let anyone inspect 4-player equity vectors and grade moves without running server infrastructure, I built a simplified client-side JS solver sharing the canonical 120-card / 10-Noble / 14-City catalog and core evaluation coefficients, paired with CRN resampling and a shallower regret/logit refiner (with full native rules, endgame Max^n, and multithreading in the Rust engine).

- **Live Browser Demo:** https://matthewlandonyin.com/demos/splendor-gto/
- **Daily 4-Player Splendor GTO Puzzle (30 Verified Spots):** https://matthewlandonyin.com/demos/splendor-gto/daily.html
- **Source Repository (Rust + PyTorch + React + Studies):** https://github.com/mlyin/splendor-gto-solver

Happy to compare notes with anyone working on multiplayer imperfect-information search, equilibrium approximations beyond 2-player constant-sum games, or zero-dependency Rust simulation engines.

---

### Recommended Visual Attachment for LinkedIn
Attach `docs/charts/chart_07_gto_championship.png` or package `overnight_pack/carousels/carousel_05_minimax_vs_4p_simplex/` (8 slides, 1080x1350) as a native LinkedIn swipe document.
