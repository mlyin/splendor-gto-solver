# 4-Player Splendor GTO Solver (+ All 4 *Cities of Splendor* Expansions)

A real-time, game-theoretic equilibrium (GTO) solver and interactive GTO Wizard–style studio for **4-player Splendor** plus every expansion module from ***Cities of Splendor*** (**Cities**, **Trading Posts**, **The Orient**, and **Strongholds** — individually or all four combined simultaneously).

- **Live Zero-Backend Browser Demo:** [matthewlandonyin.com/demos/splendor-gto](https://matthewlandonyin.com/demos/splendor-gto/index.html)
- **Complete 19-Page Technical PDF Handbook (6 Worked Examples):** [`docs/Splendor_4P_GTO_Solver_Complete_Guide.pdf`](docs/Splendor_4P_GTO_Solver_Complete_Guide.pdf)
- **1080p 60fps 3Blue1Brown-Style Manim Episode:** [`video/Splendor_GTO_3Blue1Brown_Episode.mp4`](video/Splendor_GTO_3Blue1Brown_Episode.mp4)

---

## Key Highlights

- **Exact Rules & Full Card Catalog:** All 90 Base cards + 30 Orient cards (120 total), 10 Nobles, 14 City faces (7 double-sided physical pairs), 5 Trading Posts, and Strongholds occupation + 3/3 Conquest.
- **12-State Micro-Phase Turn Automaton:** Collapses ~30,000 compound expansion combinations per turn into ~25 clean sequential branches per step.
- **Zero-Dependency Pure Rust Engine (~10–14 ms/turn):**
  - **4-Thread SO-ISMCTS** (1,600 determinized simulations with 4-color win-equity vectors and availability-damped PUCT).
  - **4-Player Subgame DCFR(1.5, 0, 2.0) / Regret-Matching+ & QRE Mixing** (400 iterations driving ε-Nash exploitability near zero).
  - **Exact & PIMC-Maxⁿ Endgame Solver** with shallow upper-bound pruning ($\sum u_i = 1$) and transposition table caching.
  - **83.3% 4-Player Arena Win Rate (10/12)** across all expansions combined (vs. 25% 4-player parity).
- **PyTorch Self-Play RL & Deep CFR Pipeline (Apple Silicon MPS):**
  - 224-float seat-rotated board encoding → 2-block Residual Network → 3 heads (256-slot Policy, 4p Value, 256-slot Deep CFR Regret).
  - Exports pure `float32` JSON snapshots hot-loaded into Rust with **zero FFI overhead**.
- **Interactive GTO Studio Web UI:** Real physical card scans (165 images), plain-English ML Coach + glowing board overlays, Live Move Grader (`Best` / `Good` / `Inaccuracy` / `Blunder`), VP & Purchased Card Inspector, Zero-Bounce Auto-Play 4p GTO, non-destructive Time-Travel Replay Scrubbing & Branching, and live State Editor.

---

## Quick Start

### 1. Build & Run the Rust GTO Server + Web UI
```bash
# Build pure-Rust engine & HTTP server (release LTO)
cd engine
cargo test --release
cargo build --release

# Build React + Vite studio UI
cd ../web
npm install
npm run build

# Launch live studio at http://127.0.0.1:8787
cd ../engine
./target/release/splendor-server --port 8787 --web-dist ../web/dist
```

### 2. Run 4-Player Arena Benchmarks
```bash
cd engine
./target/release/splendor-cli arena --games 12 --sims 400 --expansions all
```

### 3. Train Self-Play RL & Deep CFR Models (PyTorch MPS / CUDA / CPU)
```bash
cd training
uv venv --python 3.12
uv pip install torch numpy

# Iterative Rust self-play + PyTorch multi-task training
.venv/bin/python train_selfplay.py \
  --generations 4 --games-per-gen 12 --sims 200 --epochs 8 --expansions mixed

# Deep CFR advantage & Regret-Matching+ alignment refinement
.venv/bin/python train_deep_cfr.py \
  --data-dir models/data --ckpt models/splendor_gto_latest.pt \
  --out models/splendor_deep_cfr.json --epochs 12
```

---

## Repository Structure

| Directory | Contents |
| :--- | :--- |
| `engine/` | Zero-dependency Rust rules engine, SO-ISMCTS, 4p DCFR/RM+, PIMC-Maxⁿ endgame solver, zero-FFI NN bridge, HTTP/JSON server, and CLI |
| `training/` | PyTorch `SplendorGTONet` residual architecture, self-play RL trainer, Deep CFR refiner, weight exporter, and trained JSON snapshots |
| `web/` | React 18 + TypeScript + Vite GTO Studio frontend, 165 physical card scans, cinema video player, and interactive visual math sandbox |
| `docs/` | Reproducible Python/Chrome PDF generator (`build_guide_pdf.py`) and complete 19-page illustrated technical handbook |
| `video/` | Manim Community scene source (`splendor_episode.py`), Computer Modern SVG math renderer, Pi-Creatures, and 1080p60 mastered episode |
