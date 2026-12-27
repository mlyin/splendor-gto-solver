# Multi-Account Growth & Brand Playbook (Astra Red-Team Hardened)

> **Core Thesis:** Matthew Yin's unfair advantage is **not** "$0 video rendering" — any creator can wire up PIL and TTS. His genuine moat is **turning an argument about multiplayer strategy into a reproducible Rust simulation experiment, a playable browser experience, and an unmistakable visual proof** without hiring a research team, engineering team, or animation studio.
>
> **Hard Operating Rules:**
> 1. Never create external accounts or post publicly from this repo.
> 2. Zero fabricated statistics or conflated claims — every Splendor metric is strictly verified against [`study_100k_results.json`](file:///Users/mlyin/.gemini/antigravity/scratch/splendor-solver/docs/study_100k_results.json) (100,000 4p archetype games in 3.12s; 360 pure Hybrid GTO mirror games / 40,072 turns; 19,992-game Kingmaking pod; 100-game Championship) and audited by Astra (`gpt-6.3-astra`) directly against `engine/src/solver/cfr.rs` and `splendor_100k.rs`.
> 3. **Launch Discipline (Astra Verdict):** Design all 5 accounts cleanly so the architecture scales, **but DO NOT run 5 disconnected brands on Day 1** (~39 hrs/week solo burnout trap). Launch **2 flagship identities** on Day 1 (**Matthew Yin** + **Fourth Seat**), absorb **Zero-to-Solver** as a weekly Matthew Yin series, gate **Fourth Seat Daily** on Day-30 retention telemetry, and unlock **Fourth Seat Theory** at Day 60 once recurring audience questions prove demand.

---

## Executive Architecture: The 5-Account Ecosystem & Phased Rollout

| # | Account Concept | Recommended Master Identity | Launch Phase | Weekly Solo Cap | Primary Objective |
| :-: | :--- | :--- | :--- | :-: | :--- |
| **1** | **Personal Builder Flagship** | **Matthew Yin** (`@mlyin`) | **Day 1** | 4 hrs | Technical authority, `matthewlandonyin.com` traffic, $5k–$10k solver inbound & recruiting signal |
| **2** | **Faceless "GTO Board Game Lab"** | **Fourth Seat** (`@FourthSeat`) | **Day 1** | 6 hrs | Short-form discovery engine built around *"Who did you just help?"* 4-player equity bars |
| **3** | **"Multiplayer Game Theory" Explainer** | **Fourth Seat Theory** (`@FourthSeatTheory`) | **Day 60 Gate** | +4 hrs (1 ep / 3–4 wks) | High-trust long-form YouTube authority & interactive challengeable research sandboxes |
| **4** | **"Daily Board Puzzle" Hub / Bot / Digest** | **Fourth Seat Daily** (`/demos/splendor-gto/daily.html`) | **Day 30 Gate** (beta Day 1) | +3 hrs | Daily 60-second habit, mistake-taxonomy retention loop, viral `🟩🟦🟨🟥` share grids |
| **5** | **"Zero-to-Solver" Rust / AI / Benchmark** | **Zero to Solver** *(Matthew Yin Series → optional spinout)* | **Day 1 inside #1** *(spinout only at 50k+)* | Included in #1 | Dev-virality, GitHub stars, Rust/PyTorch systems credibility, paid engineering workshops |

---

## Account 1: Personal Builder Flagship — **Matthew Yin**

### Strategic Positioning
Stop positioning like an ML résumé (*"Zero-backend interactive demos"*). Nobody opens X hoping for a zero-backend architecture. They stop scrolling for **an extraordinary working machine that proves human intuition wrong**. Lead with the result and playable link; reveal the bare-metal Rust/PyTorch engineering underneath.

### 5 Handle Ideas (Ranked)
1. `@mlyin` *(Top pick — matches existing GitHub `github.com/mlyin`, short, category-agnostic)*
2. `@matthewlandonyin` *(Exact match to `matthewlandonyin.com`)*
3. `@matthewyin` *(Cleanest personal brand if available)*
4. `@mlyinbuilds` *(Builder-forward fallback if short handles are taken)*
5. `@yin_solvers` *(Fallback for X only if strictly solver-focused — avoid `_ai` suffixes that age poorly)*

> **Astra Rejected Handles:** `@matthewyin_ai` (ties identity to a transient buzzword rather than Matthew's cross-domain range across hardware, vision, quant, and games).

### Exact Bio Copy (Copy-Paste Ready)
- **X (160 chars):** `I build machines that play games, test human strategy, and prove me wrong. Rust solvers, smart-glasses HUDs & playable demos → matthewlandonyin.com`
- **LinkedIn Headline:** `Builder · Multiplayer Game Solvers (Rust/PyTorch), Wearable HUDs & Interactive Simulation Systems · matthewlandonyin.com`
- **YouTube Personal (Demo Archive):** `Working demos, 100,000-game experiments, and bare-metal Rust/PyTorch builds. Every video links to something you can play or inspect at matthewlandonyin.com.`

### Visual Identity System
- **Palette:** Deep Obsidian `#070B13` canvas · Slate Panel `#0E1422` · Warm Gold `#F4D03F` (primary highlight) · Electric Cyan `#58C4DD` (code/data) · Crisp Off-White `#F1F5F9` text · Muted Steel `#94A3B8`.
- **Typography:** `Inter` / `Helvetica Neue` Bold headlines + `JetBrains Mono` for exact terminal outputs, latencies (`3.12s`, `12.5ms`), and benchmark diffs.
- **0.5-Second Visual Signature:** Screen-recorded or POV interactive artifact in the top 70% of frame (mouse cursor actually clicking a live browser demo, or Meta Ray-Ban Display chess HUD snapping onto a wooden board) + clean floating benchmark pill (`100,000 4P GAMES · 3.12s RUST`).
- **Editorial Ratio:** 50% live working demos (Splendor, Guan Dan, Glasses Chess, Local GTO Studio) · 30% counterintuitive empirical experiments · 20% honest engineering teardowns & failure postmortems.

### 3 Signature Recurring Formats
1. **"Play Against My Machine" Demo Drop (15–45s native X/LinkedIn video + live URL)**
   - *0–3s:* Silent or crisp-voiced provocation over live interactive screen (*"I made eight kinds of Splendor players fight 100,000 times. Pick your move—my browser will argue with you."*).
   - *3–25s:* Real cursor plays a tempting move (`Buy T1` or `Reserve T3`), browser instantly grades `INACCURACY 🟨 (-7.9% ΔEV)` and reveals the 4-player equity shift.
   - *25–35s:* One-line honest architectural reveal + direct reply link to `matthewlandonyin.com/demos/splendor-gto/daily.html`.
2. **"Controlled Experiment" Data Thread (6–9 tweets / LinkedIn carousel)**
   - *Tweet 1:* Single falsifiable question + one clean dark-editorial chart (e.g., `chart_06_leaderboard_100k.png` vs `chart_07_gto_championship.png` showing Over-Builder winning `52.15%` in 100k 1-ply games then dropping to `32.0%` against Hybrid Search at `44.0%`).
   - *Tweets 2–5:* Exact methodology, opponent definitions, sample size, and **explicit limitations** (e.g., explaining that `0.090%` is an internal root-subgame gap, NOT a global 4p exploitability proof — this single move earns massive HN/quant respect!).
   - *Final Tweet:* Interactive sandbox URL so skeptics can change opponent assumptions and test their own counter-hypothesis.
3. **"Hardware / Zero-to-Demo" Build Breakdown (45–90s vertical or horizontal)**
   - Showcases Matthew's cross-domain unfair range: **Glasses Chess** (`"before" -> b4`, `"detour" -> d2` homophone × legal-move sieve + Stockfish 18), **Guan Dan DanZero-v4** (`0.000e+00` PyTorch-to-TS parity, `76.00%` WR at `12.5 ms/turn`), **Local GTO Studio** (`65,381` flops on 4 Macs, `10 MB -> 3 KB` compression), and **Flock / Racquet Printing**.
   - **Strict Guardrail (Astra):** Keep **Glasses Poker HUD** strictly framed as **`OFFLINE TRAINING DEMO`** using synthetic hands/lens simulator only — never live felt/casino clickbait! Lead wearable content with **Glasses Chess** and hands-free accessibility/vision engineering.

### Exact Automated `$0` Production Workflow
- **Trigger:** Any new Rust benchmark JSON (`overnight_pack/studies/*.json`) or live demo deploy.
- **Pipeline:** Rust CLI outputs verified JSON metrics -> `docs/generate_charts.py` renders retina dark-editorial PNGs (`#070B13` theme) -> quick 60-second screen recording of live browser URL (QuickTime/OBS) -> `ffmpeg` trims & normalizes audio to `-14 LUFS` -> Matthew spends **20 minutes personally writing the hook, methodological caveats, and first 3 comments**. Never automate personal-account copy.

### Realistic Monetization Paths
1. **Bespoke Solver & Simulation Engineering (Highest EV — Rank #1):** Productized deliverable (*"Reproducible Rust simulator + strategy tournament + interactive browser decision explorer"*), priced at **$5,000–$10,000/project**. One engagement/month = **$90,000/yr gross** (equivalent to ~192 annual $39 consumer subscriptions per client!).
2. **B2B Tabletop Publisher Balance Audits (Rank #2 — Overlooked Goldmine):** Automated 100,000-game playtesting, first-player advantage quantification, dominant-strategy detection, and difficulty-calibrated AI opponents for indie/mid-sized board game publishers before print run. Wedge offer: **$2,500 Balance Diagnostic** -> **$10,000 Full AI/Prototype Pilot** (4 pilots/yr = **$40,000/yr** — AND turns publishers into IP licensing partners instead of takedown risks!).
3. **Elite Quant / AI / Frontier Product Inbound:** Demonstrable end-to-end systems mastery (Rust + PyTorch + Game Theory + Hardware + Deployed Product) acts as a permanent unfair recruiting and advisory magnet.

---

## Account 2: Faceless "GTO Board Game Lab" — **Fourth Seat**

### Strategic Positioning
**Critical Astra Pivot:** Drop *"GTO"* from the consumer brand name. Poker players love "GTO"; casual-to-midcore board gamers find it intimidating, jargony, or smug. Instead, own the single most visual, emotionally universal insight of multiplayer board games:
> **Signature Brand Idea:** **Fourth Seat** — *"One move. Four players. Who actually benefits?"*
Every video makes **the overlooked opponent who quietly profits from your move** the protagonist. A generic chess-puzzle channel cannot copy 4-player incentive redistribution!

### 5 Handle Ideas (Ranked)
1. `@FourthSeat` *(Top pick — unmistakable, domain-owned, naturally evokes 4-player tables & shifting equity)*
2. `@FourthSeatLab` *(Fallback if `@FourthSeat` is taken)*
3. `@TabletopTrials` *(Strong experiment-first alternative)*
4. `@FourPlayerMath` *(Clear descriptive positioning)*
5. `@BoardGameQuant` *(Only if leaning explicitly into stats/analytics crowd)*

> **Astra Rejected Handles:** `@solvedtabletop` (falsely claims mathematical solution), `@optimalmove_lab` (generic & overpromising), `@gtoboardlab` (poker jargon alienates tabletop audience).

### Exact Bio Copy (Copy-Paste Ready)
- **TikTok (80 chars):** `One move. Four players. Who actually benefits? Play today's spot ↓`
- **YouTube Shorts / Channel:** `Multiplayer board game puzzles and 100,000-game experiments. Watch how one move shifts all four players' winning chances—then try today's position yourself.`
- **Instagram Reels:** `One move. Four players. Who actually benefits? 🧩 Daily multiplayer puzzles & real simulation experiments. Play free ↓`

### Visual Identity System
- **Palette:** Broadcast Midnight `#070B14` · Card Stage `#121A2D` · **4-Seat Signature Spectrum** (the brand's unmistakable visual trademark across EVERY game!):
  - **Seat 1 (Gold):** `#F4D03F`
  - **Seat 2 (Cyan):** `#58C4DD`
  - **Seat 3 (Emerald):** `#34D399`
  - **Seat 4 (Rose/Pink):** `#F472B6`
  - **Blunder Alert:** `#FB7185`
- **Typography:** `Arial Bold` / `Space Grotesk Bold` oversized mobile-legible headers (minimum `44pt` on `1080×1920` canvas; zero tofu unicode glyphs).
- **0.5-Second Visual Signature:** Four live horizontal animated equity bars (`P1 | P2 | P3 | P4`, summing to `100%`) pinned permanently at the top of the frame. The second a move happens, viewers *watch* Seat 2's attack drain Seat 1 AND Seat 2 while Seat 3 and Seat 4 surge upward!
- **CRITICAL IP UPGRADE (Pre-Commercialization Mandatory):** While internal/editorial commentary uses existing assets, **before running sponsorships or linking to any paid tier**, replace all 165 Space Cowboys card JPG scans (`web/public/cards/`) with an **original procedural minimalist vector card renderer** (distinct geometric gem icons, bespoke borders, zero publisher art/logos — keeping only uncopyrightable functional rules data: cost, bonus color, VP, tier). Bonus: this unified minimalist style scales cleanly to Azul, Catan, Ticket to Ride, and 7 Wonders Duel so every game looks unmistakably like a *Fourth Seat* production!

### 3 Signature Recurring Formats
1. **"Who Did You Just Help?" (35–42s Interactive Dilemma — 40% of feed)**
   - *0–3s:* Concrete stakes hook (*"You can stop Blue from winning next turn. Should you?"*) with all 4 equity bars pulsing.
   - *3–8s:* Clean zoomed highlight showing ONLY the 2–3 relevant board cards, VP scores, and opponent threat (zero 45-second full-board visual clutter!).
   - *8–12s:* 4-second crisp visual decision pause (pulsing ring + subtle tick SFX; no shouting).
   - *12–24s:* Side-by-side branch animation: Option A (block Blue) shows YOUR bar dropping while **Green's bar jumps +14%**; Option B (build your own win line) keeps you ahead.
   - *24–34s:* One-sentence plain-English takeaway + **"My solver can't even decide"** occasional wild-card episode (when 2 moves sit within 0.5% EV, inviting genuine debate!).
   - *34–40s:* Spoken & on-screen short memorable URL (`matthewlandonyin.com/demos/splendor-gto/daily.html` — crucial because YT Shorts links aren't clickable and TikTok needs 1,000 followers for bio links!).
2. **"100,000-Game Myth Test" (38–50s Empirical Reveal — 30% of feed)**
   - Tests a single real tabletop belief using strictly qualified simulation data:
     - *"Why did my stronger Splendor bots stop needing Nobles?"* (`23.60%` 0-Noble winners in 100k archetypes → `52.78%` in Hybrid self-play, yet `12×` winner-vs-loser Noble gap!)
     - *"My AI reserved on Turn 1 exactly once in 360 games."* (`356/360` P1 Turn-1 Take-3!)
     - *"This blocking strategy won 20.9% against mixed bots—then crashed to 4.27% against disciplined opponents."*
3. **"Table Betrayal / Endgame Overtake Breakdown" (40–60s Narrative — 30% of feed)**
   - Walks through a real dramatic turning point from a solver mirror game (e.g., Seed 206 Round 4–7, or one of the `46.39%` of Hybrid mirror wins finishing at `16–18+ VP` via card+Noble bursts or equal-turns final-round overtakes!).
   - Note: Aim selected high-retention storytelling cuts at **61–65 seconds** on TikTok to unlock TikTok Creator Rewards eligibility (which strictly requires >60s original video!).

### Exact Automated `$0` Production Workflow
```text
Rust Engine (`mine_puzzles` / `splendor-100k`)
  │  └─ Mines 10,000 candidate positions → filters for >= 3.0% ΔEV,
  │     >= 7/8 multi-seed top-move agreement, & clear 4p equity swing
  ▼
HUMAN EDITORIAL GATE (15 min/week — THE ACTUAL MOAT!)
  │  └─ Picks only the 4 most surprising spots/week; writes 1-sentence
  │     plain-English hook & "Who did you just help?" explanation
  ▼
Deterministic Python Renderer (`PIL` / `Three.js` Original Vector Cards)
  │  └─ Renders 1080×1920 30fps frames + animated 4-seat equity bars
  │     + synced burnt-in captions (`Arial Bold.ttf`)
  ▼
Audio Mastering (`edge-tts` `en-US-BrianMultilingualNeural` + subtle tick/chime Foley)
  │  └─ `ffmpeg` H.264 + `-14 LUFS` loudnorm → clean watermark-free native exports
  ▼
Automated Visual QA (`read_file` frame inspection: zero overlap, crisp contrast)
```
> **Anti-Slop Rule (Astra):** Automate *experimentation, validation, and rendering* ruthlessly — NEVER automate editorial selection or script writing. Mining 10,000 spots to publish 4 killer videos beats publishing 30 robotic quizzes every single time.

### Realistic Monetization Paths
- **Treat Shorts/TikTok ad revenue as $0 base case** (at $0.02–$0.10 Shorts RPM, 1M monthly views yields just $20–$100; TikTok requires >60s for Creator Rewards).
- **Primary Revenue Role:** Top-of-funnel consumer acquisition feeding **Fourth Seat Daily** (one-time $9/$19 strategy packs → $39/yr Pro Trainer) AND generating audience proof for **Kickstarter / Indie Board Game Publisher Sponsorships** ($500–$2,000 per dedicated integration once channel averages 50k+ views/video — tabletop Kickstarters have high CPA budgets and tiny dedicated media inventory!).
- **Affiliate Baseline:** Physical game & expansion affiliate links only as minor bonus; **never** model BGA affiliate/sponsorship revenue until an official agreement exists.

---

## Account 3: "Multiplayer Game Theory" Visual Explainer — **Fourth Seat Theory**

### Strategic Positioning
**Launch Timing: Day 60 Gate** (only launch once Accounts 1 & 2 validate which multiplayer questions trigger the deepest viewer debates!). Do NOT compete head-on with 3Blue1Brown purely on math animation beauty — **outflank via original computational experiments viewers can interactively challenge**. Every video asks a human question without academic jargon, runs a controlled Rust experiment, visualizes the geometry (4-player simplex, Bayesian beliefs, counterfactual regrets), and drops viewers into a live browser sandbox where they can tweak opponent assumptions and try to break the result!

### 5 Handle Ideas (Ranked)
1. `@FourthSeatTheory` *(Top pick — creates cohesive brand family with `@FourthSeat` while signaling deep long-form essays)*
2. `@MultiplayerMath` *(Ultra-clear YouTube search & curiosity positioning)*
3. `@IncentiveLab` *(Expands naturally beyond games into auctions, voting, and mechanism design)*
4. `@SimplexTheory` *(Mathematically distinctive; slightly more niche)*
5. `@NashTable` *(Clean tabletop-meets-game-theory fusion)*

> **Astra Rejected Handles:** `@4playersimplex` (sounds like a problem set; kills casual YouTube CTR).

### Exact Bio Copy (Copy-Paste Ready)
- **YouTube Long-Form:** `The mathematics of games where everyone gets a vote. Original 100,000-game Rust simulations, 3D visual proofs, and interactive browser sandboxes you can test yourself.`
- **Substack Companion:** `Deep dives into multiplayer equilibria, kingmaking paradoxes, and computational game theory—complete with reproducible Rust code and interactive demos.`

### Visual Identity System
- **Palette:** 3Blue1Brown-inspired Cinema Noir `#070B13` · Warm Parchment/Gold Equations `#F4D03F` · Simplex Cyan `#58C4DD` · Counterfactual Violet `#B189C6` · Soft Emerald `#34D399` · Coral Conflict `#FB7185`.
- **Typography:** Computer Modern (`tex_svg.py`) for equations + clean geometric sans (`Inter` / `Helvetica Neue`) for titles and annotations.
- **0.5-Second Visual Signature:** 3D translucent **4-Player Probability Tetrahedron (Simplex)** rotating slowly in dark space (`p₁ + p₂ + p₃ + p₄ = 1`), with glowing particle trajectories showing how 10,000 simulated games flow toward different vertices when rules or opponent policies change.

### 3 Signature Recurring Formats (1 Flagship Episode Every 3–4 Weeks)
1. **"Controlled Paradox Experiment" Flagship Essay (10–14 min)**
   - *5-Beat Structure:* (1) Plain-English human puzzle → (2) Ask viewers to predict → (3) Controlled Rust simulation with matched random seeds & counterfactual opponents → (4) 3D Manim/Three.js geometric intuition → (5) Live browser sandbox link (*"Think my blocker bot is unrealistic? Change its parameters here."*).
   - *First 3 Planned Episodes:*
     - **Ep 1:** *"Why Stopping the Leader Can Make You Lose"* (Matched-state counterfactual blocking experiment extending the `4.27%` vs `31.91%` study).
     - **Ep 2:** *"Can Four Rational Players Even Agree on the Best Move?"* (Visualizing `40.01%` early mixed play, opponent-model sensitivity, and why Nash equilibria aren't unique in 4p games).
     - **Ep 3:** *"I Built Eight Types of Board-Game Players. One Dominated 100,000 Games—Until Search Exposed It."* (The `52.15%` 1-ply horizon trap vs `44.0%` Hybrid Search flip!).
2. **"Paradox in 5 Minutes" Focused Visual Proof (5–7 min)**
   - Single mechanism-design deep dive: Equal-Turns Overtake Curse (`P1: 12.16 VP` yet `22.36% WR` vs `P2: 27.36%`), 5-Gold Scarcity Bottleneck, Double-Board PLO4 `10×10` Bare-Half Quartering, or Bayesian Pass-Reading in 2v2 Guan Dan.
3. **"Viewer Challenge Lab" Interactive Companion**
   - Every essay ships paired with an embeddable interactive webpage (`explorer.html` / `daily.html`) listing the research question, exact opponent policies, sample size, engine commit hash, known limitations, and sliders to test alternative hypotheses.

### Exact Automated `$0` Production Workflow
- Leverages Matthew's **already-proven** `video/splendor_base_episode.py` (Manim Community 1080p60) + `explainer-video` Three.js 133-template studio + `tex_svg.py` Computer Modern SVG renderer.
- Rust engine exports exact simulation trajectory CSVs/JSONs directly into Manim/Three.js scene parameters (every animated curve is literally real simulation data, zero hand-faked keyframes!).
- Voiceover: For long-form YouTube authority, **record Matthew's real voice** (15 minutes on a clean USB mic, normalized to `-14 LUFS`) instead of synthetic TTS — dramatically lifts viewer trust, AdSense monetization safety (avoids YouTube's "repetitive/mass-produced" policy flags), and sponsor CPMs!

### Realistic Monetization Paths
- **YouTube AdSense:** Modeling conservatively (treat $8–$15 edu RPM as *upside*, not guaranteed base case — 100k views at $10 RPM = $1,000).
- **Direct Technical Education & Paid Workshops (Rank #3 Overall Wedge):** Funnel math/CS viewers into live cohort workshops (**"Build a Multiplayer Game Solver in Rust"**, 4 cohorts × 25 students × $299 = **$29,900/yr gross**), followed by a $49–$99 recorded handbook once live demand proves out.
- **High-Fit Sponsorships (Upside Only — Do NOT Bake Into Base Forecast):** Quant/math/stem brands (Brilliant, Nebula, Jane Street/HRT campus recruiting, technical publishers) ONLY once channel proves repeatable 50k–100k+ long-form views.

---

## Account 4: "Daily Board Puzzle" Hub / Bot / Digest — **Fourth Seat Daily**

### Strategic Positioning
**Launch Timing:** Beta live immediately at `matthewlandonyin.com/demos/splendor-gto/daily.html` as a **product underneath Account 2 (`Fourth Seat`)** — do NOT spin up a separate X account, standalone newsletter brand, and Discord server until Day-30 retention gates clear (`>= 60%` landing completion, `>= 20%` Day-7 return, `>= 5%` share rate over `n >= 500` first-time completers).

**Critical Product Design Upgrade (Astra Trust Audit):**
In `study_100k_results.json`, `40.01%` of early Hybrid GTO decisions are genuinely mixed (2+ moves >= 10% weight). Punishing a human player for picking a `-0.2%` move in a noisy 4-player game destroys trust instantly. Therefore, **Fourth Seat Daily** splits every puzzle explicitly into two transparent modes:
1. **`FIND THE WIN`** (Dominant tactical spots: `>= 3.0%` ΔEV gap, `>= 7/8` independent-seed agreement, opponent-policy robust -> sharp `🟩 BEST / 🟦 GOOD / 🟨 INACCURACY / 🟥 BLUNDER` grading).
2. **`MAKE THE CALL`** (Close strategic/mixed spots -> *"My solver can't decide. Can you?"* Shows full multi-move equity breakdown & how the best move shifts depending on whether rivals play passive or aggressive!).

### 5 Handle / Brand Ideas (Ranked)
1. **Fourth Seat Daily** (`@FourthSeatDaily` — clean sub-brand of Account 2, zero trademark exposure)
2. **Daily Fourth Seat** (`@DailyFourthSeat`)
3. **One Move Daily** (`@OneMoveDaily`)
4. **Tabletop Daily Tactic** (`@TabletopTactic`)
5. **The Daily Simplex** (`@DailySimplex` — best if leaning toward math/strategy newsletter audience)

> **Astra Rejected Handles:** `@boardwordle` (derivative + NYT Wordle trademark risk), `@gtopuzzle` (poker-coded), `@dailyoptimal` (generic/forgettable).

### Exact Bio Copy (Copy-Paste Ready)
- **Web App Header (`daily.html`):** `Fourth Seat Daily · One 4-player decision a day. 60 seconds to play. See who you actually helped.`
- **X Automated Daily Bot (ONLY if Day-30 gates pass — MUST carry X's official Automated Account label linked to `@mlyin`!):** `Automated daily multiplayer board game puzzle by @FourthSeat (run by @mlyin). One move a day. See what you missed → matthewlandonyin.com/demos/splendor-gto/daily.html`
- **Weekly Sunday Digest (Beehiiv / Substack):** `One weekly 3-minute breakdown of the trickiest multiplayer board game decision of the week—plus your recurring mistake patterns.`

### Visual Identity System
- **Palette:** Matches `daily.html` dark-tactile studio (`#070B13` canvas, `#0E1422` panels, `#F4D03F` gold accent) + unmistakable **Wordle-grade feedback system**:
  - `🟩 BEST` (`#34D399` · `0.0%` to `-0.5%` ΔEV)
  - `🟦 GOOD` (`#58C4DD` · `-0.5%` to `-2.0%` ΔEV)
  - `🟨 INACCURACY` (`#F59E0B` · `-2.0%` to `-5.0%` ΔEV)
  - `🟥 BLUNDER` (`#FB7185` · `> 5.0%` ΔEV loss)
- **60-Second Mobile Comprehension Layout:** Highlight ONLY the 2–3 relevant board cards + 4 player VP/threat badges + 3–4 clickable candidate actions (with full board expandable) so mobile users spend **5 seconds parsing, not 45 seconds reconstructing a 4-player state**.
- **Spoiler-Free Share Grid Format:**
  ```text
  Fourth Seat Daily #14 · Splendor 4P (Gold Reserve)
  Move: 🟩 BEST (0.0% ΔEV) · Streak: 🔥 6
  Who I helped: P1 +11.4% | P2 -6.2% | P3 -3.1% | P4 -2.1%
  matthewlandonyin.com/demos/splendor-gto/daily.html
  ```

### 3 Signature Recurring Formats
1. **60-Second Daily Decision (`daily.html` + Single X/Threads Graphic)**
   - Curated across 5 strategic archetypes (so players NEVER burn out on repetitive Turn-1 Take-3 puzzles where P1 takes 3 gems `356/360` times!): *Gold Arbitrage, Kingmaking Trap, Noble Bait, Hand-Cap Squeeze, Exact Maxⁿ Endgame*.
2. **Personal Mistake-Taxonomy Report (The True Day-7/Day-30 Retention Hook!)**
   - Tracked initially in `localStorage` across tagged puzzle themes: *"This week: 5/5 on immediate VP buys, 1/4 on third-party kingmaking blocks. Click for a rematch puzzle."* Far stickier than a hollow streak counter!
3. **Weekly Sunday "Hardest Spot" Digest Email**
   - One high-craft email per week (never noisy daily email spam!) showcasing the single highest-disagreement puzzle, a visual 4-player branch replay, and a link to next week's theme pack.
   - **Data Integrity Rule (Astra):** NEVER fabricate *"Only 19% of players found this move!"* on a zero-backend static page. Only publish community solve rates AFTER adding lightweight opt-in anonymous completion telemetry with an explicit denominator (`n = 1,420`).

### Exact Automated `$0` Production Workflow
- **Mining & QA:** Rust `mine_puzzles` binary generates candidate bank -> automated 8-seed stability verifier + opponent-policy sensitivity check (`>= 7/8` agreement for `Find the Win`, else tagged `Make the Call`) -> Astra `--audit` generates plain-English 2-sentence explanations -> validated `daily_puzzles_30.json` deployed statically to Cloudflare (`$0/mo` hosting!).
- **Bot / Digest Automation (Post-Day-30):** GitHub Action at 09:00 EST reads day-index from `daily_puzzles_30.json`, renders clean original-vector preview card, posts to X (with required X automation disclosure label — zero duplicate copy across accounts!).

### Realistic Monetization Paths
- **Validation Ladder (Test One-Time Purchases BEFORE Subscriptions!):**
  1. **Always Free:** Daily Puzzle + 7-day archive + personal mistake-pattern summary.
  2. **One-Time Strategy Packs ($9 Intro / $19 Advanced Multiplayer Mastery):** 100 curated interactive drills + video breakdowns + offline printable cheat sheet. (Proves real tabletop WTP before building auth/billing!).
  3. **Fourth Seat Pro ($39/yr — ONLY if one-time packs convert cleanly):** Unlimited multi-game archive (Splendor -> Azul -> Catan Placement -> 7 Wonders Duel), custom position analyzer, mistake-remediation queue, cross-device Elo & sync. Realistic sensitivity: 500 subscribers = **$19,500/yr** (requiring ~25,000 MAU at 2% conversion — real consumer work, never assume poker-like $49/mo WTP!).
  4. **Kickstarter Tabletop Newsletter Sponsorships:** Once weekly digest reaches 5,000+ opt-in strategy board gamers, tabletop publishers actively pay $250–$600/issue for targeted pre-launch clicks.

---

## Account 5: "Zero-to-Solver" Rust / AI / Benchmark Reels

### Strategic Positioning
**Critical Astra Consolidation Decision:** Running a separate anonymous Rust/AI account on Day 1 **cannibalizes Matthew Yin's highest-EV commercial audience** (quant engineers, AI researchers, CTOs, technical recruiters, and consulting buyers). Anyone blown away by *"100,000 4-player games in 3.12 seconds with zero crates"* MUST remember **Matthew Yin's name**, not an anonymous logo!
- **Days 1–90 Execution:** Run **Zero to Solver** as **Matthew Yin's flagship weekly technical series** inside Account 1 (X, YouTube playlist, LinkedIn, GitHub, `r/rust`, Show HN).
- **Spin-Out Condition:** Only split into a dedicated standalone account if it develops a self-sustaining developer-education business (`>= 25,000` dev subscribers or recurring Rust Systems cohorts).

### 5 Handle Ideas (For Series Branding & Future Optional Spin-Out)
1. **Zero to Solver** (`@ZeroToSolver` — crisp, iconic series/course name)
2. `@BareMetalGames` *(Strong systems-meets-AI identity)*
3. `@RustGameAI` *(Ultra-clear search intent for GitHub/YouTube)*
4. `@SolverBench` *(Benchmark-first engineering focus)*
5. `@FastEquilibrium` *(Distinctive quant/systems crossover)*

### Exact Bio Copy (Series Header & Standalone-Ready Bio)
- **YouTube Playlist / GitHub Series Description:** `Zero to Solver — Build the engine. Measure everything. Zero-dependency Rust game engines, Apple Silicon PyTorch RL, exact endgame solvers, and reproducible benchmarks by Matthew Yin.`
- **Standalone X / TikTok Bio (Post-Spinout Only):** `Zero to Solver · Build the engine. Measure everything. Bare-metal Rust solvers, PyTorch MPS RL & brutal benchmarks. By @mlyin → github.com/mlyin`

### Visual Identity System
- **Palette:** Terminal Pitch `#05080F` · Code Editor Slate `#0D1117` · Rust Orange Accent `#F97316` · Benchmark Pass Emerald `#34D399` · Regression Crimson `#FB7185` · Monospace White `#F8FAFC`.
- **Typography:** `JetBrains Mono` / `SF Mono` crisp code diffs + bold sans metric overlays (`32,051 GAMES/SEC`, `0 CRATES`, `10 MB -> 3 KB`, `0.000e+00 PARITY`).
- **0.5-Second Visual Signature:** Split-screen **Code Diff / Terminal Profiler (top)** + **Live Benchmark Bar Race (bottom)** with mandatory hardware & thread spec badge (`Apple M-Series · release LTO · 0 external crates`) so senior engineers instantly trust the numbers.

### 3 Signature Recurring Formats
1. **"What Intelligence Actually Costs" Benchmark Teardown (45–60s)**
   - Compares fast archetype rollouts (`100,000 games in 3.12s = 32,051 games/sec`) vs full Hybrid IS-MCTS + 4p DCFR + Exact Maxⁿ (`360 games / 40,072 decisions in 34.82s`) — showing *why* paying 300× more compute unlocked the `+24.0pp` Championship win-rate flip (`20.0%` 1-ply → `44.0%` Hybrid)!
   - *Reproducibility Checklist (Every Episode):* hardware, thread count, baseline, optimization, exact correctness parity check, GitHub commit link.
2. **"10 MB → 3 KB" Systems & Memory Compression Micro-Postmortem (35–50s)**
   - Deep single-technique visual breakdowns from Matthew's real repos:
     - Collapsing `~30,000` Splendor expansion compound moves into a `12-state` micro-phase automaton (`~25` branches/step).
     - Compressing 9-way Double-Board PLO4 Bomb Pot wire payloads from `~10 MB` to `3 KB` (`hero_only` mode).
     - Hot-loading Apple Silicon PyTorch ResNet `float32` weights straight into zero-dependency Rust (no ONNX/LibTorch FFI) + `0.000e+00` Python-to-TypeScript parity in Guan Dan (`DanZero-v4`).
     - Presolving `65,381` poker flops on a 4-Mac apartment cluster for `79–132ms` SQLite lookups.
3. **"Methodological Bug / Assumption Audit" (Honest Failure Postmortem — 45–60s)**
   - Shows real debugging honesty that engineers obsessively share: e.g., why `epsilon_nash_gap` in `cfr.rs` measures root-candidate gap rather than global exploitability, why 1-ply evaluation fooled 100k games into over-buying `10.9` T1 cards, or fixing intra-worker DCFR discount sign inversion in multi-epoch poker merging!

### Exact Automated `$0` Production Workflow
- Rust `cargo bench` / `splendor-100k` outputs deterministic JSON -> Python script auto-generates crisp `1080×1920` or `1920×1080` animated terminal + Matplotlib/PIL benchmark frames -> FFmpeg compiles with crisp voiceover (Matthew's voice preferred for dev trust; `en-US-BrianMultilingualNeural` acceptable for quick benchmark flashes) at `-14 LUFS`.

### Realistic Monetization Paths
1. **Live Cohort Workshop & Recorded Handbook (Rank #3 Overall Wedge):** *"Build a Multiplayer Game Solver in Rust"* — 4-week live technical cohort (**$299/seat**, 25 engineers/cohort × 4/yr = **$29,900/yr**) using a clean original teaching game + reusable Rust engine architecture, followed by a **$49–$99** self-paced technical handbook.
2. **Direct Funnel Into Account 1's Bespoke Solver Consulting ($5k–$10k/project):** Every viral Rust benchmark reel ends with *"Built by Matthew Yin — full repo & interactive demos at matthewlandonyin.com"*.
3. **Devtool / Cloud / Quant Recruiting Sponsorships (Upside):** Cloudflare, Fly.io, Modal, JetBrains, or quant engineering teams once playlist hits consistent 20k+ technical views.

---

## Cross-Promotion Flywheel & Anti-Cannibalization Architecture

### Traffic & Audience Routing Graph

```mermaid
flowchart LR
    A2["Account 2: Fourth Seat\n(TikTok / Shorts / Reels)\n'Who did you just help?'"] -->|"Memorable URL & Profile Link"| A4["Account 4: Fourth Seat Daily\n(/daily.html · 60s Habit)\n🟩🟦🟨🟥 Share Grids"]
    A4 -->|"Organic Emoji Share Grids\n(X / Discord / iMessage)"| A2
    A4 -->|"Weekly Mistake Report\n& Deep Question"| A3["Account 3: Fourth Seat Theory\n(YouTube Long-Form · Day 60)\nInteractive Sandboxes"]
    A3 -->|"Challengeable Sandbox CTA"| A4
    A3 -->|"Engine & Math Credit"| A1["Account 1: Matthew Yin\n(X / LinkedIn / GitHub)\n+ Series 5: Zero to Solver"]
    A1 -->|"Playable Demo Drops\n& Show HN / Reddit"| A4
    A1 -->|"B2B Solver & Publisher\nInbound ($5k-$10k)"| REV["Primary Revenue Engine\n1. Bespoke Solvers ($90k/yr)\n2. Publisher Audits ($40k/yr)\n3. Rust Workshops ($30k/yr)\n4. Consumer Packs ($19.5k/yr)"]
    A4 -->|"One-Time Packs -> Pro"| REV
```

### Hard Anti-Cannibalization & Platform-Safety Routing Rules
1. **One Audience Owns Each Question (Zero Editorial Duplication):**
   - *Who built this & how fast is the engine?* → **Matthew Yin** (+ *Zero to Solver* series)
   - *What should I play in this spot?* → **Fourth Seat** Shorts/TikTok/Reels
   - *Can I practice this daily?* → **Fourth Seat Daily** (`/daily.html`)
   - *Why does this happen mathematically?* → **Fourth Seat Theory** (YouTube Long-Form)
2. **Strict One-Video-One-Account Rule:** Never upload the identical Short/Reel to multiple accounts on the same platform (triggers YouTube's repetitive-content monetization demonetization and TikTok's duplicate-content suppression). Never disguise duplicates via speed tweaks or mirroring.
3. **One Research Experiment → 4 Distinct Native Assets:** Example using the Kingmaking study (`19,992` games):
   - *Matthew Yin:* Transparent methodology thread + interactive opponent-config sandbox + limitations.
   - *Fourth Seat:* 38-second playable dilemma (*"Block Blue? Watch Green's equity jump +14%"*).
   - *Fourth Seat Daily:* Fresh undisclosed Round-14 position testing third-party kingmaking.
   - *Fourth Seat Theory (Day 60):* 12-minute matched-seed counterfactual essay proving exact conditions for positive-externality blocking.
4. **Separate Email Lists:** Keep Matthew Yin's technical/engineering subscribers (workshops, Rust, quant/AI) **strictly separate** from Fourth Seat's consumer tabletop list (daily puzzles, board game strategy packs).
5. **Short-Form Link Reality Workaround:** YouTube Shorts descriptions/comments do NOT render clickable links, and TikTok personal accounts require 1,000 followers for a bio URL. Bake a crisp spoken + on-screen vanity URL (recommend registering `fourthseat.gg` or `fourthseat.app` redirecting to `/demos/splendor-gto/daily.html`!) AND use YouTube's clickable **Related Video** link on every Short pointing to the long-form/demo trailer.

---

## Astra Red-Team Audit & Hardening Matrix

Summary of all critical vulnerabilities caught by Astra (`gpt-6.3-astra`) inspecting our draft, `study_100k_results.json`, `cfr.rs`, `splendor_100k.rs`, and external legal/platform policies — and the exact hardening applied:

| Risk Category | Red-Team Finding (Astra Audit) | Severity | Hardening Applied in This Playbook |
| :--- | :--- | :---: | :--- |
| **Scientific Credibility (`cfr.rs:261`)** | `epsilon_nash_gap = (best_ev - root_equity[p0]).max(0.0)` measures internal root-candidate gap, NOT global 4p exploitability. Also never conflate 100k archetype games (`3.12s`) with 360 Hybrid GTO games (`34.82s`), or claim "99% of human players" without human telemetry. | **CRITICAL** | Strict disclosure wording everywhere; reframe hooks around verified empirical deltas (`356/360` P1 Turn-1 Take-3; `52.78%` vs `23.60%` 0-Noble shift; `4.27%` vs `20.92%` blocker collapse). |
| **IP / Copyright (Space Cowboys Scans)** | Repo tracks 165 real Splendor card scans (`web/public/cards/`). Space Cowboys is **absent** from Asmodee North America's fan-content policy list. Commercializing scans in sponsored accounts or paid apps carries High/Very High takedown exposure. | **CRITICAL** | Mandatory pre-monetization milestone: replace card scans with an **original procedural minimalist vector card renderer** (distinct visuals, functional data only) + seek written permission or IP counsel before paid subscriptions. |
| **Reputational Risk (Smart-Glasses Poker)** | Poker TDA Rule 5 explicitly targets smart glasses & covert assistance; PokerStars bans real-time advice. "Casinos should be terrified" clickbait risks burning quant/employer/publisher trust. | **HIGH** | Keep Glasses Poker strictly labeled **`OFFLINE TRAINING DEMO`** using synthetic hands/lens simulator only; never film at real felt; lead wearable demos with **Glasses Chess** & vision accessibility. |
| **Solo-Builder Bandwidth Trap** | Running 5 standalone accounts simultaneously takes ~39 hrs/week *excluding* coding new solvers or selling. Automation cuts rendering time, NOT editorial selection or QA. | **HIGH** | Phased launch: Day 1 = **2 accounts only** (`Matthew Yin` + `Fourth Seat`), merge #5 into #1, gate #4 at Day 30 and #3 at Day 60. Cap total content time at **10–13 hrs/week**. |
| **Daily Puzzle Trust Fracture** | `40.01%` of early Hybrid GTO turns are mixed (`2+` moves >= `10%` weight). Grading a `-0.2%` move as an inaccuracy destroys player trust; static HTML cannot fabricate "Only 19% solved this!" stats. | **HIGH** | Split puzzles into **`FIND THE WIN`** (`>= 3.0%` ΔEV, `>= 7/8` seed agreement) and **`MAKE THE CALL`** (transparent mixed/tradeoff spots). Never display community solve % without real logged telemetry. |
| **Monetization Fantasy** | Short-form CPMs yield pennies ($20–$100/M views); TikTok Creator Rewards requires >60s; tabletop players have far lower WTP than poker players ($39/yr × 1,000 subs needs ~50k MAU). | **MEDIUM** | Reprioritize revenue around **4 realistic wedges**: #1 Bespoke Solver Engineering ($5k–$10k/proj), #2 Publisher Balance Audits ($2.5k–$10k), #3 Live Rust Solver Workshops ($299/seat), #4 Consumer Packs ($9/$19 -> $39/yr). |

### Day-30 Go / No-Go Validation Gates (Founder Kill Criteria)
Before expanding beyond the initial 2 flagship identities (`Matthew Yin` + `Fourth Seat`), collect `n >= 500` first-time `daily.html` puzzle completers and audit:
- **Green Light (Scale Consumer + Launch Day-30 Daily Push):** `>= 60%` landing-to-first-puzzle completion · `>= 35%` Day-1 return · `>= 20%` Day-7 return · `>= 5%` Share Grid clicks · `< 5%` answer disputes.
- **Pivot Signal (Double Down on B2B Solvers + Publisher Audits):** Technical viewers are requesting consulting, solver integrations, or publisher playtesting audits even if consumer Day-7 retention sits `< 15%`.
- **Hard Stop (Do NOT Launch Accounts 3–5):** If Day-7 retention is `< 10%` AND zero B2B/engineering inbound appears, fix comprehension & original experiment quality before adding a single new account.
