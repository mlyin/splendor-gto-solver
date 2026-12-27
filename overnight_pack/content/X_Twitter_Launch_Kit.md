# X / Twitter Launch Kit — 4-Player Splendor Solver (Astra-Audited, <=280 Chars)

Every tweet and standalone micro-post below is strictly **<= 280 characters** (plain-text verified, counting URLs as 23 chars per X `t.co` rules) and strictly aligned with `overnight_pack/qa/astra_wave1_content_audit.md`.
- **Live Browser Demo:** https://matthewlandonyin.com/demos/splendor-gto/
- **Source Repo:** https://github.com/mlyin/splendor-gto-solver

---

## Part 1: 12-Tweet Flagship Mega-Thread

### Tweet 1 (Hook)
I built a 4-player Splendor solver in 10,319 LOC of zero-dependency Rust and ran 100,000 benchmark games + 40,072 hybrid self-play turns.

One aggressive hate-drafting bot crashed to 4.27% win share. Here's what the data found (+ live browser demo) 🧵👇

**[MEDIA CUE]:** Attach `docs/clips/Clip1_HybridGTO_Opening_R1_to_R4.mp4`

---

### Tweet 2 (Why 4-Player Breaks 2-Player Minimax)
Why doesn't Chess-style minimax fit 4-player Splendor?

2-player constant-sum games live on a 1D line (u1 + u2 = 1): opposing changes cancel 1-for-1.

4-player win shares live on a 3D simplex Δ³ (sum = 1). Hurting P2 can push win equity straight to P3 and P4.

**[MEDIA CUE]:** Attach `overnight_pack/carousels/carousel_05_minimax_vs_4p_simplex/slide_03_4p_simplex.png`

---

### Tweet 3 (19,992-Game Blocking Test)
We tested an Aggressive Blocker archetype against 3 strong 1-ply eval bots across 19,992 rotated games (25.0% parity):

- Aggressive Blocker: 4.27% win share
- Other 3 seats (avg): 31.91% each

In 4p Splendor, policing the board without advancing yourself burns your own tempo.

**[MEDIA CUE]:** Attach `overnight_pack/carousels/carousel_03_kingmaking_paradox/slide_04_20k_experiment.png`

---

### Tweet 4 (Player 1 Turn-1 Telemetry)
What did our hybrid solver (SO-ISMCTS + local RM+ refiner + selective Max^n) do across 360 pure 4p mirror openings for P1?

- 93.1% Take 3 (Board-Hot: >=2 of top-3 demand colors)
- 5.8% Take 3 (Off-color)
- 0.8% Take 2 same
- 0.3% Reserve T2
- 0.0% Reserve T1/T3 or Blind

**[MEDIA CUE]:** Attach `docs/charts/chart_01_p1_opening.png`

---

### Tweet 5 (The Gold-Reserve Economy)
Big surprise in the 360 mirror games:

Winning seats averaged 4.96 reservation actions per game!

Visible reserves hit 22.9% of Early (R1–8) decisions and 19.2% of Mid (R9–16).

With 7 of each gem but only 5 Gold for 4 seats, locking reachable T2s + Gold denies wilds to 3 rivals.

**[MEDIA CUE]:** Attach `docs/clips/Clip2_HybridGTO_Midgame_T3_Reserve.mp4`

---

### Tweet 6 (Rare Actions Across 40,072 Turns)
Yet the solver reserved with strict discipline across 40,072 main decisions:

- 0.00% Turn-1 Blind or T1 Reserve
- 0.21% Turn-1 Take-2 (all seats)
- 0.40% Reserves when bank Gold = 0
- 0.51% Blind deck reserves
- 3.21% Visible reserves at deficit >= 6
- 6.50% Nontrivial discards

**[MEDIA CUE]:** Attach `overnight_pack/carousels/carousel_02_what_gto_never_does/slide_08_full_ranking_cta.png`

---

### Tweet 7 (Mirror Winner Anatomy & The T1 U-Curve)
Avg mirror winner tableau (~27.8 completed rounds, 15.73 VP):
- 4.93 Tier-1 cards
- 5.13 Tier-2 cards
- 1.00 Tier-3 card
- 3.82 max bonuses in one color (only 6.7% of all seats finished rainbow)

57.2% of winner share came from 3–6 T1s (peaking at 5 T1s: 17.2%).

**[MEDIA CUE]:** Attach `docs/charts/chart_03_winners_vs_losers.png`

---

### Tweet 8 (The Noble Paradox)
What about Nobles in 4-player Splendor?

In our 360 hybrid mirror games:
- 52.8% of winners finished with ZERO Nobles
- 36.8% finished with 1 Noble
- 10.4% finished with 2+ Nobles

Yet winners still averaged 0.60 Nobles vs 0.05 for non-winners (~12x ratio).

**[MEDIA CUE]:** Attach `overnight_pack/carousels/carousel_01_six_gto_rules/slide_06_rule5_nobles.png`

---

### Tweet 9 (100,000 Fast Games in 3.12s Rust)
Over 100,000 fast 4p games (400k seats in 3.12s = 32,051 games/sec!), brute-force Over-Build 8+ T1 (#1, 52.2%) and exhaustive 1-ply GTO Eval (#2, 51.5%, avg 10.9 T1s) crushed low-T1 scripts (Big-Money Rush: 0.64%).

Then we ran a 100-game Championship with full hybrid search...

**[MEDIA CUE]:** Attach `docs/charts/chart_06_leaderboard_100k.png`

---

### Tweet 10 (100-Game Championship Results)
In the 100-game Championship pod vs the Top 3 benchmark bots:
- Hybrid Solver: 44.0%
- Over-Build 8+ T1: 32.0%
- GTO Eval (1-Ply): 20.0%
- Noble Hunter: 4.0%

(Note: N=100 has ~5 pp SE and fixed opponent seat order; still a +24 pp gap over the 1-ply evaluator!)

**[MEDIA CUE]:** Attach `docs/charts/chart_07_gto_championship.png`

---

### Tweet 11 (Final Scores & Late-Game Sharpness)
Two sharp endgame stats from the 360 mirror games:

1. 53.6% ended at exactly 15 VP, while 46.4% finished at 16, 17, or 18+ VP.
2. Mixed spots (>=2 moves >=10% weight) dropped from 40.0% in R1–8 -> 28.4% in R9–16 -> 25.4% in R17+ as forced lines emerged.

**[MEDIA CUE]:** Attach `docs/clips/Clip3_HybridGTO_Endgame_Noble_Win.mp4`

---

### Tweet 12 (Try the Browser Demo + Open Source)
Full engine is 10,319 LOC of dependency-free Rust (+ optional PyTorch MLP & all 4 Cities expansions).

Try the simplified zero-backend browser demo right on your CPU:
https://matthewlandonyin.com/demos/splendor-gto/

Source + 100k study:
https://github.com/mlyin/splendor-gto-solver

**[MEDIA CUE]:** Screenshot of the live browser GTO Studio UI.

---

## Part 2: 10 Standalone Punchy Data-Backed Micro-Posts (All <= 280 Chars)

### Micro-Post 1 (19,992-Game Blocking Test)
We ran 19,992 rotated 4p Splendor games pitting 1 Aggressive Blocker against 3 strong 1-ply eval bots:

- Aggressive Blocker: 4.27% win share
- Other 3 seats (avg): 31.91% each (25% parity)

4-player games aren't 2p zero-sum. Know who actually profits before blocking.

### Micro-Post 2 (Championship Flip)
100,000 fast 4p Splendor games (no search): Over-Build 8+ T1 won 52.2% and 1-ply GTO Eval won 51.5%.

100-game Championship pod with full SO-ISMCTS + local RM+ + Max^n:
Hybrid 44.0% | Over-Build 32.0% | 1-Ply Eval 20.0% | Noble Hunter 4.0%.

Multi-turn search changes the meta.

### Micro-Post 3 (Zero-Dep Rust Systems Flex)
Wrote a 4-player Splendor solver in 10,319 LOC of pure Rust with zero external crates in Cargo.toml:
- Xoshiro256++ PRNG
- Custom JSON parser + HTTP/1.1 server
- SO-ISMCTS + local RM+ refiner + PIMC-Max^n + zero-FFI NN bridge

100,000 full 4p games (400k seats) in 3.12 seconds.

### Micro-Post 4 (Turn-1 Discipline)
Across 360 pure 4-player Splendor hybrid mirror openings for Player 1:
- Take 3 (Board-Hot): 93.1%
- Take 3 (Off-Color): 5.8%
- Take 2 same color: 0.8%
- Reserve T2: 0.3%
- Reserve T1 / T3 / Blind: 0.0%

Taking 2 instead of 3 gives up 33.3% immediate gem intake on Turn 1.

### Micro-Post 5 (The Eval Economic Invariant)
Classic game-AI lesson from building a Splendor solver:

If your eval scores temporary gems too close to permanent bonus cards, the bot happily hoards 9–10 chips and refuses to buy cards!

Permanent discounts (2.65 early) & VP (4.4+) must strictly dominate temporary gems (0.34).

### Micro-Post 6 (The Noble Paradox)
In 360 pure 4-player Splendor hybrid mirror games:
- 52.8% of winners finished with ZERO Nobles.
- Yet winners still averaged ~12x more Nobles than non-winners (0.60 vs 0.05).

Hypothesis for human tables: build a clean 1–2 color engine first and treat Nobles as a bonus dividend.

### Micro-Post 7 (5-Gold Scarcity)
In 4-player Splendor there are 7 of each gem color — but only 5 Gold wilds for 4 seats.

Our hybrid mirror winners averaged 4.96 reserves/game (22.9% of R1–8 turns), yet empty-Gold reserves were only 0.40% of all main decisions.

Gold liquidity is half the value of reserving.

### Micro-Post 8 (16+ VP Winning Scores)
In 360 pure 4-player Splendor mirror games:
- 53.6% finished with a winning score of 15 VP
- 27.8% finished at 16 VP
- 13.1% finished at 17 VP
- 5.6% finished at 18+ VP

Nearly half (46.4%) of winning scores exceeded 15 VP! Count rival reserves & Gold before ending the race.

### Micro-Post 9 (Phase Strategy Sharpness)
Cool empirical curve across 40,072 4-player Splendor solver turns:

Spots where >=2 moves earned >=10% strategy weight fell steadily by phase:
- Early (R1–8): 40.0%
- Mid (R9–16): 28.4%
- Endgame (R17+): 25.4%

Open boards stay flexible; late VP races snap sharp.

### Micro-Post 10 (Live Browser Demo CTA)
Want to test a 4-player Splendor opening or endgame line right in your browser?

Built a simplified zero-backend JS solver (Base + all 4 Cities expansions, live Move Grader & 4p equity bars, zero login):
https://matthewlandonyin.com/demos/splendor-gto/
