# Content Lab Deliverables Inventory (`overnight_pack/{content,carousels}/`)

**Owner:** `content-lab`
**Completed:** 2026-12-27
**Fact-Check / QA Status:**
- **Wave 1 Written Launch Packs:** Rigorously audited by Astra (`gpt-6.3-astra --audit --effort high`, `overnight_pack/qa/astra_wave1_content_audit.md`) against `engine/src/**`, `docs/study_100k_results.json`, `docs/gto_showcase_game.json`, `training/model.py`, and `solver-engine.js`. All 25 critical findings (`C01`–`C25`) + minor precision notes applied, all 22 X posts verified strictly `<= 280` chars (`over_280 = 0`), and Wave 2/live `daily.html` updates synced.
- **Wave 2 Swipeable Visual Carousels:** All **39 PNGs (`1080×1350`)** across 5 carousels rendered deterministically via `render_carousels.py` using real `5:7` physical Splendor card scans (`web/public/cards/`), verified `Arial Bold.ttf` / `Arial.ttf` glyph coverage (zero tofu boxes), visually inspected **every single PNG via `read_file`**, re-rendered to resolve every minor chart/diagram collision, and re-verified via `read_file` for zero overlap/clipping and Astra mathematical precision.
- **Wave 3 Long-Form Substack Essay:** Complete publication-grade technical essay integrating baseline `study_100k_results.json`, Seed 206, Wave 2 upgraded engine (`wave2_upgrade_benchmark.json`: `0/100` deck-reversal failures, `54.69%` balanced 480-game Championship), 1,000-game upgraded Base mirror (`base_1000_gto.json`: `110,832` decisions), and all 4 *Cities of Splendor* expansion studies (`expansions_gto_study.json`: `69,720` decisions). Audited by Astra (`gpt-6.3-astra --audit --effort high`, `overnight_pack/qa/astra_wave3_essay_audit.md`) with all 21 critical findings (`C01`–`C21`) and 14 precision notes applied!

---

## 1. Written Launch Packs & Long-Form Essay (`overnight_pack/content/`)

| File | Scope & Highlights | Astra Audit Report |
| :--- | :--- | :--- |
| `Show_HN_Launch_Pack.md` | 5 Show HN title variants, tight technical author post linking `matthewlandonyin.com/demos/splendor-gto/`, `daily.html`, and `github.com/mlyin/splendor-gto-solver`, plus 15-question tough HN FAQ covering SO-ISMCTS vs local RM+, 4p equilibrium non-uniqueness/CCE, 3D simplex $\Delta^3$, zero-dep Rust, JS solver parity + `C07` fix, `C06` Wave 2 leak fix, Max^n bounds, seat-order SE, and ResNet architecture. | `overnight_pack/qa/astra_wave1_content_audit.md` (C01–C25 fixed) |
| `Reddit_Deep_Dives.md` | 4 authentically tailored community posts (zero spam tone): `r/boardgames` (5 table takeaways), `r/splendor` (exact Turn-1/build/U-curve/Seed 206 data study), `r/rust` (10.3k LOC zero-dep pure `std` architecture + Wave 2 upgrades + refactor warts), and `r/MachineLearning` ($\Delta^3$ dynamics, hybrid SO-ISMCTS + local RM+, Wave 2 `0/100` leak fix, residual MLP). | `overnight_pack/qa/astra_wave1_content_audit.md` (C01–C25 fixed) |
| `X_Twitter_Launch_Kit.md` | 12-tweet flagship mega-thread with exact chart/clip/carousel media cues + 10 standalone data-backed micro-posts. All **22 posts verified `<= 280` chars** (X `t.co` 23-char URL counting, `max_len = 280`, `over_280 = 0`). | `overnight_pack/qa/astra_wave1_content_audit.md` (C01–C25 fixed) |
| `LinkedIn_Systems_Post.md` | Crisp engineering/quant systems post covering zero-dep Rust (`32,051 games/sec`, `~3.61M main turns/sec`, `13 ms` median Base opening), 4p blocking penalty, 100k vs Championship, browser solver + `daily.html`, plus PDF swipe attachment cue (`carousel_05`). | `overnight_pack/qa/astra_wave1_content_audit.md` (C01–C25 fixed) |
| `Substack_100k_Splendor_GTO_Essay.md` | ~5,495-word publication-grade technical monograph weaving together the 3D simplex $\Delta^3$, 100k fast benchmark, 40,072 baseline + 180,552 upgraded solver turns (`220,624` total across 2,000 games), Seed 206 play-by-play, Wave 2 audit-driven upgrades (`54.69%` globally balanced 480-game Championship, `0/100` opening deck-reversal failures, `0/88,081` JS stale-edge picks), 1,000-game Base study, and all 4 *Cities of Splendor* expansion paradoxes (Cities, Trading Posts, Orient, Strongholds). | `overnight_pack/qa/astra_wave3_essay_audit.md` (C01–C21 + Minor 1–14 fixed) |
| `CONTENT_INVENTORY.md` | This verified master manifest. | — |

---

## 2. Swipeable Visual Carousels (`overnight_pack/carousels/`, 39 PNGs @ `1080×1350`)

- **Deterministic Renderer:** `overnight_pack/carousels/render_carousels.py` (Python venv `video/.venv/bin/python`, PIL + matplotlib, real card scans from `web/public/cards/`, `Arial Bold.ttf` / `Arial.ttf`, zero missing unicode glyphs).

| Directory | Title | Slides | Exact Filenames |
| :--- | :--- | :---: | :--- |
| `carousel_01_six_gto_rules/` | *6 Rules to Beat Everyone at 4-Player Splendor (40,072 GTO Turns)* | 8 | `slide_01_cover.png`, `slide_02_rule1_turn1.png`, `slide_03_rule2_focused_t1.png`, `slide_04_rule3_gold_reserves.png`, `slide_05_rule4_never_spite_block.png`, `slide_06_rule5_nobles.png`, `slide_07_rule6_16vp_endgame.png`, `slide_08_cta.png` |
| `carousel_02_what_gto_never_does/` | *9 Things Our 4-Player GTO Solver NEVER Does* | 8 | `slide_01_cover.png`, `slide_02_turn1_gimmicks.png`, `slide_03_empty_gold_reserves.png`, `slide_04_blind_reserves.png`, `slide_05_turn1_any_reserve.png`, `slide_06_pipe_dream_reserves.png`, `slide_07_cap_and_rainbow.png`, `slide_08_full_ranking_cta.png` |
| `carousel_03_kingmaking_paradox/` | *The 4-Player Kingmaking Paradox Explained Visually* | 7 | `slide_01_cover.png`, `slide_02_2p_illusion.png`, `slide_03_4p_leakage.png`, `slide_04_20k_experiment.png`, `slide_05_when_blocking_works.png`, `slide_06_seed206_example.png`, `slide_07_takeaway_cta.png` |
| `carousel_04_five_t1_myth/` | *The "5 T1 Engine" Myth vs What GTO Actually Buys* | 8 | `slide_01_cover.png`, `slide_02_100k_leaderboard.png`, `slide_03_why_naive_fails.png`, `slide_04_championship_flip.png`, `slide_05_true_gto_anatomy.png`, `slide_06_u_shaped_curve.png`, `slide_07_endgame_t1_surprise.png`, `slide_08_takeaway_cta.png` |
| `carousel_05_minimax_vs_4p_simplex/` | *Why Chess AI Breaks at 4-Player Board Games* | 8 | `slide_01_cover.png`, `slide_02_2p_line.png`, `slide_03_4p_simplex.png`, `slide_04_why_paranoid_fails.png`, `slide_05_four_stage_engine.png`, `slide_06_dcfr_mixing_curve.png`, `slide_07_exact_maxn_pruning.png`, `slide_08_open_source_cta.png` |

---

## 3. Audit Artifacts & Preview Screenshots

- **Astra Wave 1 Audit:** `overnight_pack/qa/astra_wave1_content_audit.md`
- **Astra Wave 3 Essay Audit:** `overnight_pack/qa/astra_wave3_essay_audit.md`
- **Standout Preview Screenshots (`1080×1350`, saved under artifact dir):**
  - `/Users/mlyin/.gemini/antigravity/brain/a9fd1abf-3a54-4c8c-b1fb-e051b2047f36/preview_carousel_01_cover.png`
  - `/Users/mlyin/.gemini/antigravity/brain/a9fd1abf-3a54-4c8c-b1fb-e051b2047f36/preview_carousel_03_kingmaking.png`
  - `/Users/mlyin/.gemini/antigravity/brain/a9fd1abf-3a54-4c8c-b1fb-e051b2047f36/preview_carousel_04_t1_ucurve.png`
  - `/Users/mlyin/.gemini/antigravity/brain/a9fd1abf-3a54-4c8c-b1fb-e051b2047f36/preview_carousel_05_simplex.png`
