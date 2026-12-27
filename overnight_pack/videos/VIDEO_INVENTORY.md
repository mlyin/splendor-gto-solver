# Video Studio Production Inventory & QA Manifest

All 25 visual media deliverables (**14 Vertical 9:16 Shorts/Reels — 2 full weeks of daily posts!**, **1 Flagship 16:9 Launch Trailer**, **4 Slow-Motion 16:9 Expansion Gameplay Clips**, and **6 High-CTR YouTube & Shorts Thumbnails**) have been rendered deterministically from verified JSON datasets (`docs/study_100k_results.json`, `docs/gto_showcase_game.json`, `t3_reserve_probe`, `overnight_pack/puzzles/daily_puzzles_30.json`, `overnight_pack/studies/expansions_gto_study.json`, `overnight_pack/studies/base_1000_gto.json`, and `overnight_pack/studies/trace_{cities,trading_posts,orient,strongholds}.json`), mastered to **-14.0 LUFS** (all 15 voiced assets), and visually verified frame-by-frame via `read_file`.

---

## 1. Vertical 9:16 Shorts / Reels (`overnight_pack/videos/`)

Specs: `1080×1920` (9:16), `30 fps`, H.264 (`libx264`, `yuv420p`, `+faststart`), AAC `192 kbps / 48 kHz`, `en-US-BrianMultilingualNeural` TTS (`WordBoundary` karaoke-highlighted captions inside YouTube Shorts / Reels safe zone), warm low-passed ambient pad + procedural Foley (`pop` transitions, `tick` 5-second countdown, `chime` reveals), two-pass EBU R128 `-14.0 LUFS` loudnorm.

| # | Filename | Duration | Resolution | Size | Measured LUFS | Data Source & Core Hook |
|---|---|---:|---|---:|---:|---|
| 1 | `Short01_Why_99pct_Throw_Turn1.mp4` | `54.07s` | `1080x1920 @ 30fps` | `3.67 MB` | `-14.01 LUFS` | `study_100k_results.json` + Seed 206: `93.1%` P1 board-hot Take-3 (`98.9%` total Take-3) vs `0.21%` Take-2 / `0.97%` Reserve / `0.00%` Blind |
| 2 | `Short02_Kingmaking_Trap_4pct_WR.mp4` | `52.03s` | `1080x1920 @ 30fps` | `2.81 MB` | `-14.03 LUFS` | `study_100k_results.json` (`19,992` Kingmaking games): `4.27%` Aggressive Blocker vs `31.91%` each GTO Bystander on 4p simplex `Δ³` |
| 3 | `Short03_Noble_Myth_52pct_Zero_Nobles.mp4` | `53.99s` | `1080x1920 @ 30fps` | `2.96 MB` | `-13.97 LUFS` | `study_100k_results.json`: `52.8%` 0-Noble GTO wins vs `12×` Winner/Loser gap (`0.60` vs `0.05`) & `4%` Noble Hunter Championship finish |
| 4 | `Short04_Half_Tier1_Bought_In_Endgame.mp4` | `54.00s` | `1080x1920 @ 30fps` | `3.11 MB` | `-14.01 LUFS` | `study_100k_results.json`: `52.3%` of all GTO T1 buys happen R17+ (`49.5%` are 0-VP T1s at R15+); `4.93` T1s wins `44%` Championship |
| 5 | `Short05_Why_GTO_Reserves_5x_Per_Game.mp4` | `58.33s` | `1080x1920 @ 30fps` | `3.78 MB` | `-14.01 LUFS` | `study_100k_results.json` + `t3_reserve_probe`: `4.96` reserves/win, 5-Gold scarcity arbitrage, only `26.8%` (`326/1,218`) first T3 reserves bought |
| 6 | `Short06_Spot_The_GTO_Move_Puzzle1.mp4` | `49.53s` | `1080x1920 @ 30fps` | `3.02 MB` | `-14.01 LUFS` | Seed 206 Step 84 (R22 P1) 5s countdown quiz: **Take 2 Blue** (`99.9%` GTO, `+5.0%` EV over Take-3) sets up next-turn 4-VP T3 bomb (`21.5% → 41.0%`) |
| 7 | `Short07_Puzzle2.mp4` | `40.92s` | `1080x1920 @ 30fps` | `2.55 MB` | `-14.00 LUFS` | `daily_puzzles_30.json` **Daily #1** (Gold Reserve · Hard): **Reserve T2-2 + Gold** (`35.0%` EV) beats buying T2-4 (`-18.0%` blunder -> P2 `81%`) |
| 8 | `Short08_Puzzle3.mp4` | `43.83s` | `1080x1920 @ 30fps` | `2.69 MB` | `-14.00 LUFS` | `daily_puzzles_30.json` **Daily #2** (Card Buy · Medium): **Buy 0-VP Blue T1-1** (`29.8%` EV) unlocks 3-VP Blue reserve, beating 1-VP T2-2 by `+10.8%` EV |
| 9 | `Short09_Puzzle4.mp4` | `43.13s` | `1080x1920 @ 30fps` | `2.78 MB` | `-13.97 LUFS` | `daily_puzzles_30.json` **Daily #22** (Kingmaking · GM): **Buy Blue T2-2 + Noble N1** (`65.3%` EV, `10 → 15 VP`) beats Reserve-blocking T2-4 by `+38.8%` EV |
| 10 | `Short10_Puzzle5.mp4` | `46.60s` | `1080x1920 @ 30fps` | `2.68 MB` | `-14.02 LUFS` | `daily_puzzles_30.json` **Daily #5** (Exact Maxⁿ · GM): **Free White T1-1 + Noble N6** (`100.0%` forced `17–16` walk-off win vs `0.0%` any other move) |
| 11 | `Short11_Cities_11VP_Trap.mp4` | `44.96s` | `1080x1920 @ 30fps` | `2.58 MB` | `-14.04 LUFS` | `expansions_gto_study.json` (160 Cities games): **11-VP City Trap** — `Florence A` (`17.5%`) & `Pisa A` (`14.7%`) vs 0-bonus 17-VP `Bruges B` (`45.7%`, `100%` WR) & `Lisbon B`/`Florence B` (`50.0%`, `93.3%` WR) |
| 12 | `Short12_TradingPosts_Take2_Myth.mp4` | `50.30s` | `1080x1920 @ 30fps` | `3.27 MB` | `-14.02 LUFS` | `expansions_gto_study.json` (160 TP games): **Take-2 Myth** — `65.6%` unlock `2W Take-2` for smallest lift (`+9.7 pp`), while `+1 Pt/Coat (3K)` gives **`+31.7 pp`** (`44.1%` vs `12.4%`) & `Extra Gem on Buy` **`+27.5 pp`** |
| 13 | `Short13_Orient_DoubleGold_Paradox.mp4` | `52.80s` | `1080x1920 @ 30fps` | `3.15 MB` | `-14.02 LUFS` | `expansions_gto_study.json` (160 Orient games): `DoubleGold` (`-0.5 pp`) & `ReserveNoble` (`-0.9 pp`, `93.6%` of 250 unclaimed!) vs **`Cascade2` (`+22.4 pp`)** & `SatchelCascade1` (`+16.2 pp`) |
| 14 | `Short14_Strongholds_83pct_Conquest_Trap.mp4` | `53.53s` | `1080x1920 @ 30fps` | `3.21 MB` | `-14.02 LUFS` | `expansions_gto_study.json` + `base_1000_gto.json`: **`83.68%`** 2-tower disruption trap (`4.5%` Conquest conversion) + Strongholds flips Base's engine upside down (`8.80` T1s vs `3.90`, `43.9%` Buy rate, `66.9%` towers on T3) |

---

## 2. Flagship 16:9 Launch Trailer (`overnight_pack/videos/`)

Designed specifically for Matthew's pinned X launch tweet & Show HN post, 100% hardened against `overnight_pack/qa/astra_wave1_content_audit.md` (`C01–C25`).

| Filename | Duration | Resolution | Size | Measured LUFS | Contents |
|---|---:|---|---:|---:|---|
| `Trailer_Splendor_4P_GTO_Launch.mp4` | `87.92s` | `1920x1080 @ 30fps` | `5.61 MB` | `-13.99 LUFS` | 7-act trailer: 4p simplex hook (`Δ³`), zero-dep Rust 4-stage engine (`100k` games in `3.12s`, `40,072` Hybrid turns), 3 paradoxes (`4.27%`, `52.8%`, `52.3%`), live browser solver + `daily.html` Puzzle #1 showcase, CTA links |

---

## 3. Slow-Motion 16:9 Expansion Gameplay Clips (`overnight_pack/clips/`)

Specs: `1920×1080` (16:9), `24 fps`, H.264 (`libx264`, `yuv420p`, `+faststart`, silent broadcast replay — all `< 3 MB`, Cloudflare-ready for `public/media/splendor-gto/clips/`). Rendered directly from Wave 3 upgraded Hybrid GTO expansion game traces (`overnight_pack/studies/trace_*.json`).

| # | Filename | Duration | Resolution | Size | Source Trace & Highlight Sequence |
|---|---|---:|---|---:|---|
| 1 | `Clip_Exp01_Cities_GTO.mp4` | `48.00s` | `1920x1080 @ 24fps` | `2.55 MB` | `trace_cities.json` (Seed 301, Steps 106–119, R27–30): Active 2:1 City tiles (`Lisbon B`, `Pisa B`, `Florence A`), Round-30 double-City claim showdown (P2 wins `15–14` tiebreak) |
| 2 | `Clip_Exp02_Trading_Posts_GTO.mp4` | `48.00s` | `1920x1080 @ 24fps` | `2.59 MB` | `trace_trading_posts.json` (Seed 412, Steps 94–107, R24–27): Live 5-power Trading Posts panel + Coat-of-Arms stamps (`+1/Coat` & `Gold=2x` unlocks + bonus gem triggers, P1 wins `16 VP`) |
| 3 | `Clip_Exp03_The_Orient_GTO.mp4` | `57.00s` | `1920x1080 @ 24fps` | `2.82 MB` | `trace_orient.json` (Seed 503, Steps 95–111, R24–28): Exact `5:7` 18-slot board (4 Base + 2 Orient per tier + `orient_deck_counts`), back-to-back O3 Free T2 Cascades (`Steps 95 & 97`), `2G`/`RN` badges, P2 wins `15 VP` |
| 4 | `Clip_Exp04_Strongholds_GTO.mp4` | `45.00s` | `1920x1080 @ 24fps` | `2.27 MB` | `trace_strongholds.json` (Seed 602, Steps 95–107, R24–27): Colored tower badges (`P1..P4 x1..x3`), Step 98 live `3/3` Conquest chain + rival tower removals + `TRIGGER:` micro-event banners, P4 wins `15 VP` |

---

## 4. High-CTR YouTube & Shorts Thumbnails (`overnight_pack/thumbnails/`)

All 6 thumbnails use real Splendor scans (`5:7` dev cards, `1:1` nobles, circular tokens), zero unicode tofu glyphs, high contrast at mobile preview sizes, and Astra-verified numeric claims.

| # | Filename | Resolution | Size | Target Platform & Hook |
|---|---|---|---:|---|
| 1 | `Thumb_YT_01_Turn1_Trap_1280x720.png` | `1280x720` | `463.4 KB` | YouTube 16:9 — `98.9% GTO TURN 1 SECRET!` (`93.1%` Take-3 vs `0.21%` Take-2 Same) |
| 2 | `Thumb_YT_02_Kingmaking_4pct_1280x720.png` | `1280x720` | `369.5 KB` | YouTube 16:9 — `4.27% STOP BLOCKING IN 4P SPLENDOR` (`19,992`-Game Rust Proof) |
| 3 | `Thumb_YT_03_Solved_4P_Splendor_1280x720.png` | `1280x720` | `509.6 KB` | YouTube 16:9 — `I SOLVED 4-PLAYER SPLENDOR` (`44% WR`, `100K GMS`, 4-stage engine) |
| 4 | `Thumb_Short_01_Noble_Myth_1080x1920.png` | `1080x1920` | `626.9 KB` | Shorts/Reels 9:16 — `52.8% WIN WITH ZERO NOBLES!` (`Hybrid 44% vs Noble Hunter 4%`) |
| 5 | `Thumb_Short_02_5Gold_CallOption_1080x1920.png` | `1080x1920` | `608.3 KB` | Shorts/Reels 9:16 — `ONLY 26.8% GET BOUGHT?!` (5-Gold Tier-3 Call Option) |
| 6 | `Thumb_Short_03_Spot_The_GTO_Move_1080x1920.png` | `1080x1920` | `560.9 KB` | Shorts/Reels 9:16 — `SPOT THE 99.9% GTO MOVE!` (Seed 206 Quiz, `-5.0% Win EV` trap) |

---

## 5. Visual & Audio QA Verification Log

- **Font & Glyph Safety**: Verified `Arial Bold.ttf` & `Arial.ttf` glyph tables via `fontTools` (`✓` and `★` excluded everywhere; zero tofu glyphs across all 21 deliverables).
- **Aspect Ratios**: Strict `5:7` (`0.714`) on every base & Orient development card (`dev/0..119.jpg`), `1:1` on every Noble tile (`nobles/0..9.jpg`), `2:1` on every City tile (`cities/0..13.jpg`), native ratio on Trading Post banners (`tp/0..4.png`) and Coat-of-Arms badges (`tp/coat0..3.png`).
- **Frame Inspection Fixes Applied**:
  1. `Short02`: Shifted simplex `P4 (+Equity)` vertex label right of dot to eliminate dot overlap.
  2. `Short05`: Lifted Turn 2–16 anchor cards for clean separation above `+1 GOLD` badge.
  3. `Short10`: Shortened top header pill text so right border padding matches cleanly.
  4. `Trailer_Splendor_4P_GTO_Launch`: Reduced Act 1 headline font size for right-panel clearance, reduced Act 7 CTA URL font size for generous card margins, tightened pacing (`94.1s → 87.9s`).
  5. `Clip_Exp02_Trading_Posts_GTO`: Shortened title card headline to eliminate overlap with top-right `tp/0.png` banner.
  6. `Thumb_YT_01..02` & `Thumb_Short_02..03`: Auto-sized header pills, separated card/token spacing, and hardened copy to 100% solver-verified statistics.
  7. `Short14_Strongholds_83pct_Conquest_Trap`: Widened `P1 x2 -> SMASHED!` pill cleanly below cost icons and positioned `2.26x MORE TIER-1s!` badge over the left column for open vertical balance.
- **Audio Verification**: Every voiced MP4 measured via FFmpeg `loudnorm=print_format=json`; all 15 land strictly within `-13.97` to `-14.04 LUFS`.
