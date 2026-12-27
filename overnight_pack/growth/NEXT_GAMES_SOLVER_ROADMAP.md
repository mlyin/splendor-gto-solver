# Next-Games Rust Solver & Daily Puzzle Roadmap (Astra Technical Feasibility Audit)

> **Executive Verdict:** **Build Azul (2P first) as Game #2, Catan (Initial Placement + Robber Lab) as Game #3, and 7 Wonders Duel as Game #4.**
>
> If raw brand recognition were the only objective, Catan would come first. When optimizing for **provably correct daily puzzles (`Proven` vs `Estimated`), blistering zero-allocation Rust speed, 3-second mobile visual clarity, and realistic solo engineering velocity**, **2-Player Azul** delivers the highest return on engineering effort (`R = 12.60`) — directly solving Splendor's biggest product vulnerability (proving that the recommended move is truly exact!).
>
> **Audit Scope:** Co-authored with Astra (`gpt-6.3-astra --audit --effort high`), grounded in direct source inspection of `splendor-engine` (`state.rs`, `is_mcts.rs`, `cfr.rs`, `endgame.rs`, `nn_bridge.rs`, `mine_puzzles.rs`) and `guandan-solver` (`DanZero-v4`), 30 matched release-CLI solves, 10,000-trial branching-factor probes, BGA's 2025 Annual Report, BGG/Reddit/Colonist.io demand telemetry, and official publisher rulebooks.

---

## 1. Master Priority Scorecard & Return on Engineering Effort

We score every candidate on four 1–10 dimensions and rank by **Return on Engineering Effort**:

$$R = \frac{\text{Audience Demand} \times \text{Viral 30s Puzzle Clarity} \times \text{Algorithmic Novelty}}{\text{Midpoint Solo Calendar Days}}$$

| Build Rank | Game / Scope | Audience Demand (`/10`) | 30s Puzzle Clarity (`/10`) | Algorithmic Novelty (`/10`) | Solo Rust Build Effort (Days) | Relative Return ($R$) | Strategic Verdict |
| :-: | :--- | :-: | :-: | :-: | :-: | :-: | :--- |
| **#2** | **Azul (2P Competitive)** | 9 | **9** | 7 | **34–56** *(mid 45)* | **12.60** | **BUILD IMMEDIATELY** — Exact tactical proofs + gorgeous mobile clarity |
| **#3a** | **Catan (Initial Placement Only)** | **10** | 8 | 6 | **35–61** *(mid 48)* | **10.00** | **PHASE 2A WEDGE** — Massive TAM, 7-pick lookahead beyond pip calculators |
| **#3b** | **Catan (Placement + Robber Lab)** | **10** | 8 | 8 | **67–114** *(mid 90.5)* | **7.07** | **PHASE 2B CORE** — Belief-tracked robber steals + continuation sim |
| **#4** | **7 Wonders Duel (2P Base)** | 8 | 8 | 8 | **69–121** *(mid 95)* | **5.39** | **FLAGSHIP AI BENCHMARK** — Open-source challenger to closed ZeusAI |
| **#5** | **Ticket to Ride (4P USA)** | 9 | 6 | **9** | 90–160 *(mid 125)* | 3.89 | **DEFER** — Needs mature Bayesian ticket-belief particle filter first |
| **#6** | **Dominion (2P Base 2nd Ed.)** | 7 | 6 | 8 | 102–178 *(mid 140)* | 2.40 | **DEFER** — Resumable effect VM + 5.31M kingdom generalization + Temple Gates AI |
| **Research** | **Catan (Full Domestic Trading)** | **10** | 4 | **10** | 158–280 *(mid 219)* | 1.83 | **SEPARATE R&D TRACK** — Negotiation abstraction + opponent-model sensitivity |
| **Skip** | **Wingspan (2P + 4P Base)** | 8 | 3 | 8 | 170–290 *(mid 230)* | 0.83 | **SKIP** — 170 unique birds + pink interrupts + low 3s mobile legibility |

*Note: Calendar day estimates assume one experienced solo Rust/ML engineer shipping a verified, benchmarked engine + zero-backend browser demo + QA'd daily puzzle miner (NOT a quick weekend prototype).*

### Grounded Market Demand Signals (BGA 2025, BGG, Reddit & Digital Platforms)

| Game | BGG Rank & Ratings | Reddit / Community Footprint | Digital Competitive Ecosystem |
| :--- | :--- | :--- | :--- |
| **Catan** | ~#621 · **145,000+** ratings · **45M+** physical copies sold | `r/Catan` (~138,000 members) | **Colonist.io** (~500k+ MAU, ~5.7M monthly visits, 9–10k peak CCU) + **BGA #3 distinct players (2025)** |
| **Azul** | ~#99 · **111,000+** ratings (7.71 avg) | Active inside `r/boardgames` (2.5M+) | **BGA #2 distinct players (2025)**, ~4,000 BGA tournaments, Top-3 BGA Arena title |
| **7 Wonders Duel** | **~#24 overall** · 76,000+ ratings (8.08 avg) | `r/7Wonders` (~1.4k) + huge BGA 2P ladder | Premier 2P BGA competitive staple; viral AI benchmark via **ZeusAI** (`arXiv:2406.00741`) |
| **Ticket to Ride** | ~#102 · 33,000+ base ratings · household classic | Mainstream gateway hub on `r/boardgames` | **Top-3 BGA Arena game** (alongside Azul & Ark Nova; 4M+ combined Arena tables) |
| **Dominion** | ~#146 · 97,000+ ratings (7.60 avg) | `r/dominion` (~20–21k) | Active `dominion.games` League (Seasons 79–80), World Cup, DOC (240+ elite); **Steam daily challenge + Temple Gates neural AI** |
| **Wingspan** | **~#38 overall** · **115,000+** ratings (8.00 avg) | `r/wingspan` (~19k) | Massive Steam/Switch/BGA casual-to-midcore player base; 170 base birds |

---

## 2. Phase 0 Prerequisite: Auditing & Refactoring `splendor-engine` (12–22 Days)

Before cloning `splendor-engine` into six separate repositories, Astra's source-level audit identified **five foundational upgrades** that pay compound dividends across Azul, Catan, 7 Wonders Duel, and every future daily puzzle:

1. **Extract a Monomorphized Shared Workspace (`solver-workspace/`)**:
   - Split reusable crates (`game-core`, `search-core`, `belief`, `neural-runtime`, `arena`, `puzzle-miner`, `solver-server`) while keeping each game's hot state struct zero-allocation and const-generic over player count (`trait Game<const N: usize>` with `apply`/`undo` + `observe`).
   - *Source catch:* Splendor's current `GameState` (`engine/src/state.rs:94`) holds heap-allocated `Vec` decks cloned during search; Azul and Catan should use purely stack-allocated bitmasks (`u32`/`u64`/`u128`).
2. **Add Explicit `NodeKind::Chance` & Observation Splitting to SO-ISMCTS**:
   - *Source catch:* `is_mcts.rs:207` currently maps each action edge to a single child node, conflating distinct public outcomes after the same move. That breaks immediately on Catan dice rolls, 7 Wonders Duel card reveals, Dominion draws, and Wingspan birdfeeder rerolls. Introduce explicit `NodeKind::{Decision { player }, Chance, Terminal}` before Game #2/#3.
3. **Quarantine Experimental 4p DCFR & Upgrade Exactness Labeling**:
   - *Source catch:* `cfr.rs:153` runs `build_opponent_subtree(..., 2, ...)` (omitting the 4th seat's explicit response), ignores `reach_weight` in regret updates, and blends 55% RM+ with 45% softmax; `endgame.rs:62` passes opponent-style upper bounds across same-player micro-phases.
   - **Upgrade:** Introduce explicit `enum SolutionQuality { ProvenExact, CompleteGivenWorld, SampledEstimate, DepthLimited, Heuristic }` so every daily puzzle transparently displays **`Proven`** (exhaustive alpha-beta/Maxⁿ) vs **`Estimated`** (paired CRN confidence interval!).
4. **Replace Fixed 256-Logit Policy With Action-Conditioned Neural Scoring**:
   - Current ResNet (`224 → 256×2 → 256 policy / 4 value / 256 unused regret`) runs CPU inference at `~718–858 ms` median on 1,400-sim openings vs `13.5 ms` heuristic (Astra matched-seed test). Moving to batched action-conditioned scoring $s_a = f_\theta(h_{\text{state}}, e_a)$ unlocks variable action spaces (Azul factories, Catan vertices, Dominion kingdoms) without slot collisions.
5. **Harden the Shared Puzzle Verification Gate**:
   - Require paired Common Random Numbers (CRN) validation + independent multi-seed stability (`>= 7/8` agreement) + strict zero-leak browser serialization (strip private opponent reserves/hands from client JSON!) + `>= 5.0%` ΔEV threshold (at 5,000 independent paired rollouts, 95% half-width narrows to `±2.0pp`, vs `±6.2pp` at 500 rollouts).

---

## 3. Deep Technical & Market Evaluation: Top 6 Next Games

---

### Candidate #1 (Build #2): **Azul (2-Player Competitive → 4-Player Extension)**

- **Demand:** `9/10` (#2 distinct players on BGA 2025, ~4,000 tournaments, 111k+ BGG ratings).
- **Viral 30s Puzzle Suitability:** **`9/10` (2P) · `7/10` (4P)** — High-contrast ceramic tiles on a clean 5×5 wall grid are instantly legible on a smartphone screen without reading card text!
- **Algorithmic Novelty:** `7/10` (Existing academic work includes NNUE-based Azul search, Rzepecki 2025; Matthew's moat is **provably exact tactical analysis** + zero-backend interactive browser puzzles).

#### Formal Game-Theoretic Structure
- **Players & Utility:** 2P constant-sum ($u_1 + u_2 = 1$, exact minimax/alpha-beta valid!) and 4P simplex ($\mathbf{u} \in \Delta^3$, vector Maxⁿ with completed-horizontal-line tie-breaker).
- **Information & Stochasticity:** **Zero private hands!** Once factories are populated from the 100-tile bag (5 factories in 2P, 9 in 4P), the entire round is **100% deterministic perfect information**. Randomness is cleanly isolated to inter-round bag refill chance nodes.
- **Measured Branching Factor (Astra 10,000-trial analytical probe):**
  - 2P Opening Move: **89.50** legal moves (expected distinct colors per factory $5(1 - \binom{80}{4}/\binom{100}{4})$, × 6 destinations) → mean across Round 1 = **38.91** → collapses to **6.79** on the final 3 picks!
  - 4P Opening Move: **161.10** → mean Round 1 = **70.83** → collapses to **7.89** on the final 3 picks.
- **Exact Endgame Potential:** **Exceptional** — Exhaustive alpha-beta solves late rounds and complete final rounds **provably exact**.

#### Rust Architecture & `splendor-engine` Reuse
- **Stack-Only Zero-Heap Hot State:**
  ```rust
  struct AzulPlayer { wall: u32, patterns: [u8; 5], floor: u8, score: i16 }
  struct AzulState<const N: usize> {
      players: [AzulPlayer; N], factories: [u16; 9],
      center: [u8; 5], bag: [u8; 5], discard: [u8; 5],
      current: u8, first_player: u8,
  }
  ```
- **Search Stack:** Early game = chance-aware MCTS / sampled-refill expectiminimax; mid/late round = iterative-deepening alpha-beta with transposition tables; final round = **proven exact minimax** (2P) / vector Maxⁿ (4P). Skip Splendor's CFR and hidden-card determinization completely for 2P!

#### Top 2 Hidden Engineering / Algorithmic Traps
1. **Top-Down Sequential Wall Scoring:** Tiles resolve from Row 1 down to Row 5 sequentially — a tile placed in Row 2 alters the vertical adjacency chain for Row 3! Also enforce floor-clamping at `>= 0`, first-player `-1` marker timing, and endgame bonuses (+2 row, +7 column, +10 five-of-a-color).
2. **Factory Permutation Symmetry & Refill Horizon:** Identical factory multisets explode transposition tables unless factories are canonically sorted before hashing. Furthermore, exact intra-round minimax only proves a *full-game* win when the round terminates the game (a row of 5 completed); earlier rounds still depend on heuristic refill continuation values.

#### Viral 30-Second Puzzle Hook
- *"Three tile groups left. Which color forces your opponent to eat -6 floor points and hands you the game?"* — Animates the forced continuation and stamps **`PROVEN EXACT`**!

#### Honest Solo Rust Build Effort
| Workstream | 2P Core | 2P + 4P Cumulative |
| :--- | :-: | :-: |
| Rules + zero-alloc rollout engine | 10–15 days | 14–21 days |
| Search (Alpha-Beta + Refill MCTS + validation) | 14–24 days | 26–44 days |
| Browser demo + original SVG tiles + Puzzle Miner | 10–17 days | 14–23 days |
| **Total Solo Calendar Days** | **34–56 days** | **54–88 days** |

---

### Candidate #2 (Build #3): **Catan (4-Player — Placement & Robber Lab First; Full Trading Deferred)**

- **Demand:** **`10/10`** (Largest mainstream household brand in modern tabletop: 45M+ copies sold, Colonist.io ~500k+ MAU / 5.7M visits, `r/Catan` ~138k, BGA #3 distinct players 2025).
- **Viral 30s Puzzle Suitability:** **`8/10`** (for highlighted 3-option Initial Placement & Robber dilemmas) · `4/10` (for full midgame trade boards).
- **Algorithmic Novelty:** `8/10` (Placement + Robber) · **`10/10`** (Full Domestic Trading — genuinely unsolved frontier!).

#### Formal Game-Theoretic Structure
- **Players & Utility:** 4P constant-sum simplex ($\sum_{i=1}^4 u_i = 1$), acute kingmaking & leader-bashing dynamics (*perfect fit for Fourth Seat's `"Who did you just help?"` brand!*).
- **Board & Hidden State:** 19 land hexes, 54 vertices, 72 road edges, 9 ports, 5 resources. Private hands + development cards + random steals: an opponent with $h=8$ unknown resources has $\binom{12}{4} = 495$ possible hands → $>121\text{ million}$ joint 3-opponent resource states before public-history conditioning!
- **Measured Branching Factor (Astra 10,000-trial probe & IntelliSys 2017):**
  - Opening first settlement: **54** vertices (**144** settlement+road pairs); mean across all 8 snake-draft picks (`A, B, C, D, D, C, B, A`) = **41.85** settlements (**110.99** with roads).
  - Midgame with compressed trading (IntelliSys 2017): ~**63–69** average moves (~65 trade offers alone when trading is open).

#### Smart Two-Stage Product Split (Astra Recommendation)
**Do NOT attempt full domestic negotiation in Version 1.** Ship as **"Catan Opening & Robber Lab"** (reserve "GTO" label strictly for mathematically defended claims!):
- **Stage 3A — Catan Placement Analyzer (35–61 days):** Static bitmask board (`u64` vertices, `u128` roads, precomputed neighbor tables). Outclasses dumb pip-count calculators (e.g., `catansim.vercel.app`) by solving the **full 8-pick reverse snake draft** jointly with resource covariance, port synergy, 2nd-settlement starting-resource grants, road direction, and simulated continuation win equity!
- **Stage 3B — Catan Robber & Continuation Lab (+32–53 days, 67–114 cumulative):** Evaluates $\text{Robber EV} = \text{Production Denied} + \text{Expected Steal} + \text{Race Shifts} + \text{Third-Party Externalities}$ using a **resource-belief particle filter** conditioned on public dice rolls, builds, bank trades, 7-discards, and steals, paired with bank/port trades + documented domestic-trade sensitivity profiles.
- **Stage 3C — Full Domestic Trading (158–280 days — Separate R&D Track):** Restricted trade abstraction (1:1, 2:1, selected 2:2, max 1 counteroffer) + learned acceptance models + progressive widening + **multi-table sensitivity reporting** (cooperative vs hostile vs tournament tables).

#### Top 2 Hidden Engineering / Algorithmic Traps
1. **Pip-Count Fallacy vs Complementarity & Road Races:** Naive expected-production scoring completely misses expansion lockouts, missing wheat/ore paralysis, and 4th-seat double-pick combinations (`D, D`). Without full-game continuation rollouts, win-rate claims (`43% vs 34%`) are indefensible.
2. **Opponent-Model Nonstationarity & Uniform Steal Bias:** Resampling hidden opponent hands uniformly ignores public production history (e.g., Player 2 just collected 3 Ore on an 8!). Furthermore, optimal robber placement changes depending on whether the table trades cooperatively or embargoes the leader — report sensitivity across opponent populations!

#### Viral 30-Second Puzzle Hook
- *"You're 4th seat with back-to-back picks (`D1 + D2`). Highlighted intersections A, B, or C — which pair locks out Wheat and swings your simulated win rate +11%?"*

#### Honest Solo Rust Build Effort (Cumulative)
| Workstream | Placement Only | Placement + Robber | Full Trading (R&D) |
| :--- | :-: | :-: | :-: |
| Rules + bitmask board + sim | 9–15 days | 23–37 days | 45–75 days |
| Search + belief filter + validation | 16–29 days | 30–53 days | 90–165 days |
| Browser hex UI + Puzzle Miner | 10–17 days | 14–24 days | 23–40 days |
| **Total Solo Calendar Days** | **35–61 days** | **67–114 days** | **158–280 days** |

---

### Candidate #3 (Build #4): **7 Wonders Duel (2-Player Base — Flagship Competitive AI)**

- **Demand:** `8/10` (#24 overall BGG, 8.08 avg rating, 76k+ ratings, premier 2P competitive BGA ladder).
- **Viral 30s Puzzle Suitability:** **`8/10`** — Crisp 2-player forcing tactics with three instant victory cliffs (Civilian VP, Military Supremacy, Science Supremacy!).
- **Algorithmic Novelty:** `8/10` — **Legitimate open-source challenger to ZeusAI** (`arXiv:2406.00741`: 92M-param 12-layer Transformer, 420k self-play games, 26/38 vs top humans — *authors explicitly refuse to open-source the code!*).

#### Formal Game-Theoretic Structure
- **Players & Utility:** 2P constant-sum ($u_1 + u_2 = 1$) — zero kingmaking ambiguity!
- **Information & Stochasticity:** Symmetrically hidden face-down pyramid cards (8 hidden + 3 unseen removed in Age I → $P(11,8) = 6,652,800$ layouts), Guild selection, and Progress Tokens. No hidden opponent hand to infer!
- **Measured Branching Factor (Astra recursive accessibility probe):** Only **2.99** accessible cards on average in Age I and **2.72** in Age II (multiplied by 3 intents: build, discard for coins, or tuck for Wonder — ~7–10 total legal moves/turn!).
- **Exact Endgame Potential:** **Excellent** in late Age III once pyramid reveals finish (exact alpha-beta + expectiminimax over final 1–3 face-down cards!).

#### Rust Architecture & `splendor-engine` Reuse
- Immutable Age I/II/III DAG dependency tables, compact `u64` card-ownership bitsets, fixed resource/coin/military/science/wonder arrays.
- **Search Stack:** 2P PUCT with **explicit stochastic afterstates** and progressive widening over card-reveal outcomes (mirroring ZeusAI's 11-child reveal cap), transitioning into exact alpha-beta in late Age III.
- **Neural Upgrade Path:** Start with compact action-conditioned ResNet (reusing PyTorch MPS → pure Rust zero-FFI pipeline); scale to a compact Transformer only if ResNet plateaus (note: matching ZeusAI's 92M-param human strength is a separate 6–12 month compute research project!).

#### Top 2 Hidden Engineering / Algorithmic Traps
1. **Extra-Turn Wonder Tempo & Reveal Sequencing:** Wonders granting immediate extra turns invert the entire pyramid parity! Action resolution → immediate supremacy check → newly uncovered card reveal → *same player acts again* must execute in exact rulebook order.
2. **Conditional Hidden-Pool Accounting:** Resampling a fresh Age deck on every determinization leaks illegal cards; the hidden pool must strictly track the 3 unseen removed cards, Age III's 3 Guilds, discarded cards, and cards tucked face-down under Wonders.

#### Viral 30-Second Puzzle Hook
- *"One military step from instant defeat. Three cards are exposed — only ONE move flips the turn parity and forces a Science victory before your opponent's next turn."*

#### Honest Solo Rust Build Effort
- Rules + fast Age-DAG simulator: **19–31 days** · Search, self-play RL & validation: **35–65 days** · Browser pyramid UI + Puzzle Miner: **15–25 days** → **Total: 69–121 solo calendar days**.

---

### Candidate #4 (Build #5 — Defer): **Ticket to Ride (4-Player USA Map)**

- **Demand:** `9/10` (Top-3 BGA Arena game, iconic household classic recognizable to every casual viewer).
- **Viral 30s Puzzle Suitability:** `6/10` — The USA map is instantly recognizable, *but* hidden opponent tickets make full-board comprehension tough unless cropped to a regional corridor with explicit visible objectives.
- **Algorithmic Novelty:** **`9/10`** — Genuine multiplayer Bayesian opponent-intention inference!

#### Formal Structure, Traps & Effort
- **State Space:** 36 cities, 100 routes (`u128` bitmask), 30 destination tickets, 110 train cards, 45 trains/player. Opening branching = **39.27** (collapsed by payment) or **81.12** (distinct locomotive/color payment combos).
- **Hidden-Ticket Combinatorics:** Even before train hands, knowing your 3 tickets leaves $\binom{27}{2}\binom{25}{2}\binom{23}{2} = 26,640,900$ possible 2-ticket opponent assignments!
- **Core Algorithmic Requirement:** **Bayesian Particle Filter** over opponent destination tickets ($w_i' \propto w_i \, P(a_t \mid H_i, \text{public})$), updating beliefs dynamically as rivals draw colored cards and claim regional segments.
- **Top 2 Traps:** (1) *Longest Continuous Path* is an **edge-disjoint longest trail** (cities CAN be revisited; routes CANNOT — simple vertex paths or shortest paths score wrong!); (2) *Route-Blocking Kingmaking* — uniform ticket resampling makes speculative blocks look wildly mispriced.
- **Effort:** **90–160 solo calendar days** (20–34 rules/graph + 50–92 belief filter & search + 20–34 map UI & miner). **Verdict: Defer** until shared belief-particle crate matures via Catan Robber.

---

### Candidate #5 (Build #6 — Defer): **Dominion (2-Player Base 2nd Edition)**

- **Demand:** `7/10` (97k+ BGG ratings, `r/dominion` ~20k, dedicated Dominion League Season 79–80 / World Cup / DOC).
- **Viral 30s Puzzle Suitability:** `6/10` — Great for hardcore Dominion fans (*"$8 and 2 buys: win without buying a Province via 3-pile empty!"*), poor for general audiences who must read 10 unfamiliar kingdom cards.
- **Algorithmic Novelty:** `8/10` (Strong ML generalization problem, *but* **commercial competition already exists**: Temple Gates ships a strong neural Dominion AI AND Steam's official digital Dominion already has a built-in Daily Challenge!).

#### Formal Structure, Traps & Effort
- **Official Rules Correction (Astra):** Base 2nd Edition has **26 kingdom cards** (25 Action + Gardens), yielding $\binom{26}{10} = \mathbf{5,311,735}$ possible 10-card kingdoms (`3,268,760` excluding Gardens). A single 20-card deck of 10 pairs has $\frac{20!}{(2!)^{10}} \approx \mathbf{2.38 \times 10^{15}}$ permutations! Opening buy branching averages **9.74** choices.
- **Top 2 Traps:** (1) *Card Resolution Is a Mini-VM:* Throne Room nested actions, Merchant's first-Silver trigger, Sentry top-deck ordering, Library set-asides, and Moat reactions break flat enums — requires a **resumable effect stack**. (2) *3-Pile Endgame Timing:* Emptying the 3rd pile ends the game at *end of turn*, not mid-action — extra buys, Gardens thresholds, and fewer-turns tie-breakers invert naive greed.
- **ML Architecture:** Kingdom-conditioned Deep Sets / Set Transformer (cannot hardcode a fixed 10-card board).
- **Effort:** **102–178 solo calendar days** (30–48 VM rules + 55–100 generalizing RL + 17–30 UI/miner). **Verdict: Defer** to future ML generalization research.

---

### Candidate #6 (Skip): **Wingspan (2-Player / 4-Player Base)**

- **Demand:** `8/10` (#38 overall BGG, 115k+ ratings, `r/wingspan` ~19k, huge casual/Steam/BGA audience).
- **Viral 30s Puzzle Suitability:** **`3/10` (4P) · `4/10` (2P)** — Worst mobile puzzle legibility of all 6 candidates! Understanding one late-game turn requires parsing 12 played bird texts, food, eggs, bonus cards, round goals, and remaining turns.
- **Algorithmic Novelty:** `8/10`, but dominated by **brutal card-scripting engineering overhead**, not elegant game theory.

#### Formal Structure, Traps & Effort
- **State Space:** 170 unique base birds, $8+7+6+5 = 26$ action turns/player, $2\binom{10}{5} = 504$ initial bird/food/bonus keeps, ~**874 million** hidden 5-bird hands from remaining deck.
- **Top 2 Traps:** (1) *Pink "Once Between Turns" Interrupts:* Active decision maker jumps across players mid-turn, breaking single-owner turn loops. (2) *Birdfeeder Reroll & Brown-Power Ordering Edge Cases:* Identical-face rerolls (including single remaining die), empty-tray refills, and left-to-right habitat power resolution create endless silent rules bugs.
- **Effort:** **124–215 days (2P) · 170–290 days (2P + 4P)**. **Verdict: Hard Skip** (at most, a lightweight narrow *"Final-Turn Points Optimizer"* widget later — never a full 4p equilibrium solver!).

---

## 4. Honorable Mentions & "Opportunistic / Hard Skip" Appendix

| Candidate | Puzzle Score | Differentiation | Solo Build Days | Strategic Verdict |
| :--- | :-: | :-: | :-: | :--- |
| **Big Two / Pusoy Dos** *(Fast Port)* | **9/10** *(13-card hand: break the straight flush?)* | 7/10 | **22–41 days** | **BEST OPPORTUNISTIC SIDE BET!** Reuses Matthew's `guandan-solver` (`DanZero-v4` 128D ResMLP + combination/partition logic — ported from TS/Python to Rust with explicit regional ruleset choice). Unlocks Philippines / East Asia growth between Azul and Catan! |
| **Riichi Mahjong** | **10/10** *(Discard puzzles are legendary)* | **3/10** *(Crowded!)* | 180–365+ days | **DO NOT BUILD FROM SCRATCH.** World-class Rust/RL engines already dominate (**Mortal** [Rust open-source], **NAGA** [commercial], **Suphx**). Only touch if building a licensed explanation/UX wrapper on top of an existing engine. |
| **Ark Nova** | **2/10** *(Unreadable in 30s)* | 8/10 | 240–450+ days | **HARD SKIP.** Massive BGA hours (7.1M) come from long heavy games, not quick puzzle clarity. 255 cards + spatial zoo tiling + conservation tracks = brutal solo scope trap. |

---

## 5. Sequenced 12-Month Multi-Game Engineering & Content Roadmap

| Phase | Milestone | Incremental Solo Days | Unlocks for `Fourth Seat` & `Matthew Yin` |
| :-: | :--- | :-: | :--- |
| **Phase 0** | Shared Rust Workspace (`game-core`, `NodeKind::Chance`, `SolutionQuality`, paired-CRN Puzzle Miner, original SVG card renderer) | **12–22** | Eliminates Space Cowboys scan IP risk + upgrades Splendor Daily to `Proven` vs `Estimated` trust standard |
| **Phase 1** | **Azul 2P Exact Tactical Solver** + Zero-Backend Browser Demo + Daily Puzzle Track | **34–56** | **Solves #1 product trust gap** (*"PROVEN EXACT -6 floor trap"*) + taps BGA #2 player base |
| **Optional Fast Track** | *Big Two / Pusoy Dos* Rust Port (from `DanZero-v4`) | *(22–41)* | Optional regional viral sprint if testing East Asia / Philippines card-game acquisition |
| **Phase 2A** | **Catan Initial Placement Analyzer** (8-pick reverse snake draft + continuation rollouts) | **35–61** | Breaks out of hobby-gamer niche into 45M-copy mainstream audience (`r/Catan` + Colonist.io) |
| **Phase 2B** | **Catan Robber & Continuation Lab** (resource-belief particle filter + multi-table sensitivity) | **32–53** | Powers peak *"Who did you just help?"* 4-player shorts + lays Bayesian belief foundation |
| **Phase 3** | **7 Wonders Duel Competitive Solver** (Stochastic PUCT + Late Exact Alpha-Beta + Action-Conditioned ResNet) | **69–121** | Flagship open-source AI milestone challenging closed-source **ZeusAI** (`Show HN` + `r/MachineLearning` gold!) |
| **Phase 4** | **Azul 4P Vector Maxⁿ Extension** | **20–32** | Completes 4-player multiplayer expansion across the Azul engine |

**Combined Core Roadmap (Phases 0–4, excl. optional Big Two):** **202–345 calendar days** for one focused builder leveraging shared Rust crates, parallel MPS training, and an original multi-game SVG visual engine.
