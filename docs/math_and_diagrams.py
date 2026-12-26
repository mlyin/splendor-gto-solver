"""
Vector math (Computer Modern via matplotlib.mathtext) and editorial-grade SVG figures
for the 4-Player Splendor GTO Solver Complete Handbook PDF.
"""

from __future__ import annotations

import base64
import hashlib
import math
import re
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

DOCS_DIR = Path(__file__).resolve().parent
CARDS_DIR = DOCS_DIR.parent / "web" / "public" / "cards"
TEX_CACHE = DOCS_DIR / "cache" / "pdf_tex"
TEX_CACHE.mkdir(parents=True, exist_ok=True)


def img_uri(rel_path: str) -> str:
    """Return a base64 data URI for a physical Splendor card/tile/token image."""
    p = CARDS_DIR / rel_path
    ext = p.suffix.lower().lstrip(".")
    mime = "image/png" if ext == "png" else "image/jpeg"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def tex_svg(expr: str, color: str = "#0F172A", height_px: int = 34) -> str:
    """
    Render a LaTeX math expression into a crisp, transparent, inline <svg> using
    matplotlib's Computer Modern fontset with path outlines (zero external fonts required).
    """
    key = hashlib.sha256(f"{expr}|{color}".encode("utf-8")).hexdigest()[:16]
    cache_file = TEX_CACHE / f"m_{key}.svg"
    if not cache_file.exists():
        plt.rcParams["mathtext.fontset"] = "cm"
        plt.rcParams["svg.fonttype"] = "path"
        fig = plt.figure(figsize=(10, 1.4), dpi=200)
        fig.patch.set_visible(False)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.patch.set_visible(False)
        ax.axis("off")
        s = expr if (expr.startswith("$") and expr.endswith("$")) else f"${expr}$"
        ax.text(0.5, 0.5, s, fontsize=24, ha="center", va="center", color=color)
        fig.savefig(
            cache_file,
            format="svg",
            transparent=True,
            bbox_inches="tight",
            pad_inches=0.04,
        )
        plt.close(fig)

    raw = cache_file.read_text(encoding="utf-8")
    # Strip XML declaration, DOCTYPE, and matplotlib background patches
    raw = re.sub(r"<\?xml.*?\?>", "", raw, flags=re.DOTALL)
    raw = re.sub(r"<!DOCTYPE.*?>", "", raw, flags=re.DOTALL)
    raw = re.sub(r'<g id="patch_\d+">.*?</g>', "", raw, flags=re.DOTALL)
    # Remove fixed pt width/height and bind clean responsive height while preserving viewBox
    raw = re.sub(r'\swidth="[^"]+"', "", raw, count=1)
    raw = re.sub(r'\sheight="[^"]+"', f' style="height:{height_px}px;width:auto;max-width:100%;vertical-align:middle;"', raw, count=1)
    return raw.strip()


# =============================================================================
# FIGURE 1: 2-Player 1D Minimax Line vs 4-Player 3D Tetrahedron Simplex
# =============================================================================
def fig_simplex_comparison() -> str:
    return """
<svg viewBox="0 0 820 295" xmlns="http://www.w3.org/2000/svg" class="diagram-svg">
  <defs>
    <marker id="arr-slate" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
    <marker id="arr-green" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#047857"/>
    </marker>
    <linearGradient id="tet-face" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#E0F2FE" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="#FEF3C7" stop-opacity="0.35"/>
    </linearGradient>
  </defs>

  <!-- Left Panel: 2-Player Minimax -->
  <rect x="8" y="8" width="352" height="279" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4"/>
  <text x="26" y="34" font-family="-apple-system,Helvetica,sans-serif" font-size="12" font-weight="700" fill="#0369A1" letter-spacing="0.8">2-PLAYER ZERO-SUM (1D LINE)</text>
  <text x="26" y="53" font-family="Georgia,serif" font-size="14" fill="#334155">Every +10% for P1 is exactly −10% for P2</text>

  <!-- Tug of war line -->
  <line x1="48" y1="148" x2="320" y2="148" stroke="#0284C7" stroke-width="4" stroke-linecap="round"/>
  <circle cx="48" cy="148" r="9" fill="#D97706" stroke="#fff" stroke-width="2"/>
  <circle cx="320" cy="148" r="9" fill="#0284C7" stroke="#fff" stroke-width="2"/>
  <text x="48" y="177" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="12" font-weight="700" fill="#B45309">P1 = 100%</text>
  <text x="320" y="177" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="12" font-weight="700" fill="#0369A1">P2 = 100%</text>

  <!-- Active state dot & arrows -->
  <circle cx="158" cy="148" r="14" fill="none" stroke="#D97706" stroke-width="1.8" stroke-dasharray="3 2"/>
  <circle cx="158" cy="148" r="7" fill="#0F172A"/>
  <line x1="140" y1="126" x2="88" y2="126" stroke="#475569" stroke-width="1.6" marker-end="url(#arr-slate)"/>
  <line x1="176" y1="126" x2="228" y2="126" stroke="#475569" stroke-width="1.6" marker-end="url(#arr-slate)"/>
  <text x="114" y="117" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10.5" fill="#B45309" font-weight="600">P1 pushes left</text>
  <text x="204" y="117" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10.5" fill="#0369A1" font-weight="600">P2 pushes right</text>

  <!-- Equation summary box -->
  <rect x="28" y="210" width="312" height="58" rx="8" fill="#FFFFFF" stroke="#E2E8F0"/>
  <text x="184" y="233" text-anchor="middle" font-family="Georgia,serif" font-size="14" font-weight="700" fill="#0F172A">v₁ + v₂ = 1  ⇒  v₂ = 1 − v₁</text>
  <text x="184" y="254" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" fill="#475569">Unique Minimax saddle point · Hurting opponent = helping self</text>

  <!-- Right Panel: 4-Player Simplex -->
  <rect x="378" y="8" width="434" height="279" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.4"/>
  <text x="396" y="34" font-family="-apple-system,Helvetica,sans-serif" font-size="12" font-weight="700" fill="#B45309" letter-spacing="0.8">4-PLAYER SPLENDOR (3D TETRAHEDRON SIMPLEX Δ³)</text>
  <text x="396" y="53" font-family="Georgia,serif" font-size="14" fill="#334155">Kingmaking: blocking the leader can crown Player 3</text>

  <!-- Tetrahedron vertices: P1(545,82), P2(648,186), P3(448,226), P4(696,238) -->
  <polygon points="545,82 448,226 696,238" fill="url(#tet-face)" stroke="#0284C7" stroke-width="1.8"/>
  <!-- Back edge dashed -->
  <line x1="448" y1="226" x2="648" y2="176" stroke="#94A3B8" stroke-width="1.3" stroke-dasharray="4 3"/>
  <line x1="545" y1="82" x2="648" y2="176" stroke="#64748B" stroke-width="1.4" stroke-dasharray="4 3"/>
  <line x1="696" y1="238" x2="648" y2="176" stroke="#64748B" stroke-width="1.4" stroke-dasharray="4 3"/>

  <!-- State shift: before block (near P2) -> after P1 blocks P2 (drifts hard toward P3!) -->
  <circle cx="595" cy="176" r="6" fill="#94A3B8" stroke="#fff" stroke-width="1.5"/>
  <line x1="600" y1="170" x2="634" y2="128" stroke="#94A3B8" stroke-width="1.1" stroke-dasharray="2 2"/>
  <rect x="612" y="108" width="186" height="22" rx="5" fill="#FFFFFF" stroke="#CBD5E1"/>
  <text x="705" y="123" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" font-weight="600" fill="#475569">Before block (P2 leads 46%)</text>

  <path d="M 590 179 Q 545 198 506 205" fill="none" stroke="#047857" stroke-width="2.4" marker-end="url(#arr-green)"/>
  <circle cx="497" cy="206" r="11" fill="none" stroke="#047857" stroke-width="1.8"/>
  <circle cx="497" cy="206" r="6" fill="#0F172A"/>

  <!-- Vertex dots & labels -->
  <circle cx="545" cy="82" r="8" fill="#D97706" stroke="#fff" stroke-width="2"/>
  <text x="545" y="70" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="12" font-weight="700" fill="#B45309">P1 (22%)</text>

  <circle cx="648" cy="176" r="7.5" fill="#0284C7" stroke="#fff" stroke-width="2"/>
  <text x="692" y="180" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="700" fill="#0369A1">P2 (16%)</text>

  <circle cx="448" cy="226" r="8" fill="#047857" stroke="#fff" stroke-width="2"/>
  <text x="448" y="248" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="12" font-weight="700" fill="#047857">P3 (49%!)</text>

  <circle cx="696" cy="238" r="8" fill="#BE123C" stroke="#fff" stroke-width="2"/>
  <text x="738" y="242" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="700" fill="#BE123C">P4 (13%)</text>

  <!-- Callout caption inside right box -->
  <rect x="498" y="248" width="295" height="28" rx="6" fill="#ECFDF5" stroke="#6EE7B7"/>
  <text x="645" y="266" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11" font-weight="600" fill="#065F46">P1 spends a turn blocking P2 → P3 jumps to 49%!</text>
</svg>
"""


# =============================================================================
# FIGURE 2: End-to-End 3-Tier System Architecture Diagram
# =============================================================================
def fig_system_architecture() -> str:
    return """
<svg viewBox="0 0 820 315" xmlns="http://www.w3.org/2000/svg" class="diagram-svg">
  <defs>
    <marker id="arr-b" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0284C7"/>
    </marker>
    <marker id="arr-g" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#047857"/>
    </marker>
    <marker id="arr-p" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#7C3AED"/>
    </marker>
  </defs>

  <!-- Layer 1: Web UI -->
  <rect x="12" y="18" width="195" height="190" rx="12" fill="#F0F9FF" stroke="#0284C7" stroke-width="1.6"/>
  <text x="110" y="42" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#0369A1" letter-spacing="0.6">1. REACT GTO STUDIO UI</text>
  <rect x="26" y="54" width="167" height="34" rx="7" fill="#FFFFFF" stroke="#BAE6FD"/>
  <text x="110" y="75" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="600" fill="#0F172A">165 Real Physical Card Scans</text>
  <rect x="26" y="96" width="167" height="34" rx="7" fill="#FFFFFF" stroke="#BAE6FD"/>
  <text x="110" y="117" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="600" fill="#0F172A">ML Coach &amp; Move Grader</text>
  <rect x="26" y="138" width="167" height="34" rx="7" fill="#FFFFFF" stroke="#BAE6FD"/>
  <text x="110" y="159" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="600" fill="#0F172A">Time-Travel Replay &amp; Editor</text>
  <text x="110" y="194" text-anchor="middle" font-family="SF Mono,Menlo,monospace" font-size="10" fill="#0369A1">http://127.0.0.1:8787</text>

  <!-- Arrow UI <-> Rust -->
  <line x1="209" y1="98" x2="256" y2="98" stroke="#0284C7" stroke-width="2" marker-end="url(#arr-b)"/>
  <line x1="256" y1="118" x2="209" y2="118" stroke="#0284C7" stroke-width="2" marker-end="url(#arr-b)"/>
  <text x="232" y="88" text-anchor="middle" font-family="SF Mono,Menlo,monospace" font-size="9.5" fill="#475569">HTTP</text>
  <text x="232" y="134" text-anchor="middle" font-family="SF Mono,Menlo,monospace" font-size="9.5" fill="#475569">JSON</text>

  <!-- Layer 2: Rust Core Engine -->
  <rect x="260" y="12" width="338" height="292" rx="12" fill="#FFFBEB" stroke="#D97706" stroke-width="1.8"/>
  <text x="429" y="36" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="12" font-weight="800" fill="#B45309" letter-spacing="0.6">2. PURE RUST ENGINE (ZERO DEPENDENCIES)</text>

  <!-- Dispatcher box -->
  <rect x="276" y="48" width="306" height="40" rx="8" fill="#FFFFFF" stroke="#FCD34D" stroke-width="1.4"/>
  <text x="429" y="65" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="12" font-weight="700" fill="#0F172A">Hybrid GTO Dispatcher (hybrid.rs)</text>
  <text x="429" y="80" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10.5" fill="#64748B">Rules Engine · 12 Micro-Phases · ~10–14 ms / solve</text>

  <!-- Branch left: Endgame -->
  <rect x="276" y="108" width="142" height="72" rx="8" fill="#ECFDF5" stroke="#10B981" stroke-width="1.4"/>
  <text x="347" y="127" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="700" fill="#065F46">Exact PIMC-Maxⁿ</text>
  <text x="347" y="143" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" fill="#047857">Engages at ≥13 VP,</text>
  <text x="347" y="156" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" fill="#047857">City range, or final rd</text>
  <text x="347" y="170" text-anchor="middle" font-family="SF Mono,monospace" font-size="9.5" fill="#065F46">endgame.rs</text>

  <!-- Branch right: SO-ISMCTS -> DCFR -->
  <rect x="432" y="108" width="150" height="72" rx="8" fill="#EFF6FF" stroke="#3B82F6" stroke-width="1.4"/>
  <text x="507" y="127" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="700" fill="#1D4ED8">4-Thread SO-ISMCTS</text>
  <text x="507" y="143" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" fill="#1E40AF">1,600 determinized sims</text>
  <text x="507" y="156" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" fill="#1E40AF">4-color vector PUCT</text>
  <text x="507" y="170" text-anchor="middle" font-family="SF Mono,monospace" font-size="9.5" fill="#1D4ED8">is_mcts.rs</text>

  <line x1="347" y1="88" x2="347" y2="105" stroke="#047857" stroke-width="1.6" marker-end="url(#arr-g)"/>
  <line x1="507" y1="88" x2="507" y2="105" stroke="#0284C7" stroke-width="1.6" marker-end="url(#arr-b)"/>

  <!-- 4p DCFR box -->
  <rect x="432" y="196" width="150" height="52" rx="8" fill="#FEF2F2" stroke="#F43F5E" stroke-width="1.4"/>
  <text x="507" y="214" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="700" fill="#BE123C">4p DCFR / RM+ + QRE</text>
  <text x="507" y="229" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" fill="#9F1239">400 iters · mixed GTO freq</text>
  <text x="507" y="242" text-anchor="middle" font-family="SF Mono,monospace" font-size="9.5" fill="#BE123C">cfr.rs</text>
  <line x1="507" y1="180" x2="507" y2="193" stroke="#0284C7" stroke-width="1.6" marker-end="url(#arr-b)"/>

  <!-- Zero-FFI NN Bridge + Eval -->
  <rect x="276" y="196" width="142" height="52" rx="8" fill="#F5F3FF" stroke="#8B5CF6" stroke-width="1.4"/>
  <text x="347" y="214" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="700" fill="#6D28D9">Zero-FFI NN Bridge</text>
  <text x="347" y="229" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" fill="#5B21B6">224→256→ResNet×2</text>
  <text x="347" y="242" text-anchor="middle" font-family="SF Mono,monospace" font-size="9.5" fill="#6D28D9">nn_bridge.rs + eval.rs</text>

  <!-- Plain-English Coach Output -->
  <rect x="276" y="260" width="306" height="32" rx="7" fill="#0F172A"/>
  <text x="429" y="280" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.6" font-weight="600" fill="#F8FAFC">Outputs: GTO Mix · 4p Equity · ΔEV · ε-Nash · Coach Reasons</text>

  <!-- Layer 3: PyTorch Self-Play Trainer -->
  <rect x="634" y="18" width="174" height="238" rx="12" fill="#F5F3FF" stroke="#7C3AED" stroke-width="1.6"/>
  <text x="721" y="42" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#6D28D9" letter-spacing="0.6">3. PYTORCH TRAINER</text>
  <text x="721" y="58" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10.5" fill="#5B21B6">Apple Silicon MPS GPU</text>

  <rect x="648" y="72" width="146" height="46" rx="7" fill="#FFFFFF" stroke="#DDD6FE"/>
  <text x="721" y="90" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11" font-weight="700" fill="#0F172A">Self-Play RL Loop</text>
  <text x="721" y="106" text-anchor="middle" font-family="SF Mono,monospace" font-size="9.5" fill="#6D28D9">train_selfplay.py</text>

  <rect x="648" y="128" width="146" height="46" rx="7" fill="#FFFFFF" stroke="#DDD6FE"/>
  <text x="721" y="146" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11" font-weight="700" fill="#0F172A">Deep CFR Refiner</text>
  <text x="721" y="162" text-anchor="middle" font-family="SF Mono,monospace" font-size="9.5" fill="#6D28D9">train_deep_cfr.py</text>

  <rect x="648" y="184" width="146" height="54" rx="7" fill="#FFFFFF" stroke="#DDD6FE"/>
  <text x="721" y="202" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11" font-weight="700" fill="#0F172A">JSON Weight Export</text>
  <text x="721" y="217" text-anchor="middle" font-family="SF Mono,monospace" font-size="9" fill="#475569">splendor_gto_latest.json</text>
  <text x="721" y="230" text-anchor="middle" font-family="SF Mono,monospace" font-size="9" fill="#475569">splendor_deep_cfr.json</text>

  <!-- Arrows Rust <-> PyTorch -->
  <line x1="598" y1="95" x2="632" y2="95" stroke="#7C3AED" stroke-width="1.8" marker-end="url(#arr-p)"/>
  <text x="615" y="85" text-anchor="middle" font-family="SF Mono,monospace" font-size="8.5" fill="#6D28D9">.jsonl</text>
  <line x1="632" y1="215" x2="598" y2="215" stroke="#7C3AED" stroke-width="1.8" marker-end="url(#arr-p)"/>
  <text x="615" y="232" text-anchor="middle" font-family="SF Mono,monospace" font-size="8.5" fill="#6D28D9">hot-load</text>
</svg>
"""


# =============================================================================
# FIGURE 3: Information Set I_p & Parallel Determinization (Real Splendor Cards!)
# =============================================================================
def fig_determinization() -> str:
    c_pub1 = img_uri("dev/75.jpg")
    c_pub2 = img_uri("dev/78.jpg")
    c_pub3 = img_uri("dev/50.jpg")
    c_pub4 = img_uri("dev/53.jpg")
    c_b1 = img_uri("backs/tier3.jpg")
    c_b2 = img_uri("backs/orient3.jpg")
    w1a = img_uri("dev/86.jpg")
    w1b = img_uri("dev/115.jpg")
    w2a = img_uri("dev/88.jpg")
    w2b = img_uri("dev/110.jpg")
    w3a = img_uri("dev/81.jpg")
    w3b = img_uri("dev/118.jpg")

    return f"""
<svg viewBox="0 0 820 278" xmlns="http://www.w3.org/2000/svg" class="diagram-svg">
  <defs>
    <marker id="arr-y" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#D97706"/>
    </marker>
    <marker id="arr-c" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0284C7"/>
    </marker>
    <marker id="arr-v" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#7C3AED"/>
    </marker>
  </defs>

  <!-- Left: Known Public Market -->
  <rect x="10" y="14" width="215" height="250" rx="12" fill="#ECFDF5" stroke="#059669" stroke-width="1.6"/>
  <text x="117" y="36" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#065F46">PUBLIC MARKET (FIXED)</text>
  <image href="{c_pub1}" x="28" y="48" width="80" height="98" preserveAspectRatio="xMidYMid slice"/>
  <rect x="28" y="48" width="80" height="98" rx="4" fill="none" stroke="#059669" stroke-width="1.5"/>
  <image href="{c_pub2}" x="122" y="48" width="80" height="98" preserveAspectRatio="xMidYMid slice"/>
  <rect x="122" y="48" width="80" height="98" rx="4" fill="none" stroke="#059669" stroke-width="1.5"/>
  <image href="{c_pub3}" x="28" y="156" width="80" height="98" preserveAspectRatio="xMidYMid slice"/>
  <rect x="28" y="156" width="80" height="98" rx="4" fill="none" stroke="#059669" stroke-width="1.5"/>
  <image href="{c_pub4}" x="122" y="156" width="80" height="98" preserveAspectRatio="xMidYMid slice"/>
  <rect x="122" y="156" width="80" height="98" rx="4" fill="none" stroke="#059669" stroke-width="1.5"/>

  <!-- Center: Dashed Information Set Cloud -->
  <circle cx="364" cy="136" r="96" fill="#F0F9FF" stroke="#0284C7" stroke-width="2.2" stroke-dasharray="7 5"/>
  <text x="364" y="72" text-anchor="middle" font-family="Georgia,serif" font-size="22" font-style="italic" font-weight="700" fill="#0369A1">Iₚ</text>
  <image href="{c_b1}" x="298" y="88" width="60" height="86" preserveAspectRatio="xMidYMid slice"/>
  <rect x="298" y="88" width="60" height="86" rx="4" fill="none" stroke="#0284C7" stroke-width="1.4"/>
  <image href="{c_b2}" x="370" y="88" width="60" height="86" preserveAspectRatio="xMidYMid slice"/>
  <rect x="370" y="88" width="60" height="86" rx="4" fill="none" stroke="#BE123C" stroke-width="1.4"/>
  <text x="364" y="196" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10.5" font-weight="600" fill="#0369A1">Hidden Decks +</text>
  <text x="364" y="210" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10.5" font-weight="600" fill="#0369A1">Blind Reserves</text>
  <text x="364" y="254" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10.5" fill="#475569">Only unknown cards shuffled</text>

  <!-- Branching Arrows -->
  <path d="M 462 115 Q 505 70 538 56" fill="none" stroke="#D97706" stroke-width="2" marker-end="url(#arr-y)"/>
  <line x1="464" y1="136" x2="538" y2="136" stroke="#0284C7" stroke-width="2" marker-end="url(#arr-c)"/>
  <path d="M 462 157 Q 505 204 538 220" fill="none" stroke="#7C3AED" stroke-width="2" marker-end="url(#arr-v)"/>

  <!-- Right: 3 Parallel Consistent Worlds -->
  <!-- World 1 -->
  <rect x="546" y="16" width="262" height="74" rx="10" fill="#FFFBEB" stroke="#D97706" stroke-width="1.6"/>
  <text x="562" y="44" font-family="-apple-system,sans-serif" font-size="13" font-weight="800" fill="#B45309">World w₁</text>
  <text x="562" y="61" font-family="-apple-system,sans-serif" font-size="10.5" fill="#78350F">Consistent shuffle #1</text>
  <image href="{w1a}" x="692" y="23" width="48" height="60" preserveAspectRatio="xMidYMid slice"/>
  <rect x="692" y="23" width="48" height="60" rx="3" fill="none" stroke="#D97706"/>
  <image href="{w1b}" x="748" y="23" width="48" height="60" preserveAspectRatio="xMidYMid slice"/>
  <rect x="748" y="23" width="48" height="60" rx="3" fill="none" stroke="#D97706"/>

  <!-- World 2 -->
  <rect x="546" y="101" width="262" height="74" rx="10" fill="#F0F9FF" stroke="#0284C7" stroke-width="1.6"/>
  <text x="562" y="129" font-family="-apple-system,sans-serif" font-size="13" font-weight="800" fill="#0369A1">World w₂</text>
  <text x="562" y="146" font-family="-apple-system,sans-serif" font-size="10.5" fill="#0C4A6E">Consistent shuffle #2</text>
  <image href="{w2a}" x="692" y="108" width="48" height="60" preserveAspectRatio="xMidYMid slice"/>
  <rect x="692" y="108" width="48" height="60" rx="3" fill="none" stroke="#0284C7"/>
  <image href="{w2b}" x="748" y="108" width="48" height="60" preserveAspectRatio="xMidYMid slice"/>
  <rect x="748" y="108" width="48" height="60" rx="3" fill="none" stroke="#0284C7"/>

  <!-- World 3 -->
  <rect x="546" y="186" width="262" height="74" rx="10" fill="#F5F3FF" stroke="#7C3AED" stroke-width="1.6"/>
  <text x="562" y="214" font-family="-apple-system,sans-serif" font-size="13" font-weight="800" fill="#6D28D9">World w₃</text>
  <text x="562" y="231" font-family="-apple-system,sans-serif" font-size="10.5" fill="#4C1D95">Consistent shuffle #3</text>
  <image href="{w3a}" x="692" y="193" width="48" height="60" preserveAspectRatio="xMidYMid slice"/>
  <rect x="692" y="193" width="48" height="60" rx="3" fill="none" stroke="#7C3AED"/>
  <image href="{w3b}" x="748" y="193" width="48" height="60" preserveAspectRatio="xMidYMid slice"/>
  <rect x="748" y="193" width="48" height="60" rx="3" fill="none" stroke="#7C3AED"/>
</svg>
"""


# =============================================================================
# FIGURE 4: 4-Color SO-ISMCTS Tree & Vector Backpropagation
# =============================================================================
def fig_ismcts_tree() -> str:
    cols = ["#D97706", "#0284C7", "#059669", "#DB2777"]
    l1_xs = [135, 320, 505, 685]
    l1_lbls = ["Buy T2-3 (780 visits)", "Take W+R+K (460)", "Reserve T3 (240)", "Take 2 Red (120)"]
    widths = [5.2, 3.3, 2.0, 1.4]
    parts = [
        '<svg viewBox="0 0 820 260" xmlns="http://www.w3.org/2000/svg" class="diagram-svg">',
        '<rect x="6" y="6" width="808" height="248" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.3"/>',
        '<text x="24" y="30" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#0369A1" letter-spacing="0.6">SINGLE-OBSERVER INFORMATION-SET MCTS · 4 PARALLEL THREADS × 400 SIMS</text>',
        '<text x="796" y="30" text-anchor="end" font-family="-apple-system,sans-serif" font-size="11" font-weight="700" fill="#047857">c_puct = 1.45 · ~10 ms</text>',
    ]
    rx, ry = 410, 58
    for i, x in enumerate(l1_xs):
        ec = "#D97706" if i == 0 else "#0284C7"
        op = "1.0" if i == 0 else "0.55"
        parts.append(f'<line x1="{rx}" y1="{ry+20}" x2="{x}" y2="122" stroke="{ec}" stroke-width="{widths[i]}" stroke-opacity="{op}"/>')
        parts.append(f'<circle cx="{x}" cy="138" r="17" fill="#FFFFFF" stroke="#0284C7" stroke-width="2.2"/>')
        parts.append(f'<text x="{x}" y="143" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="12" font-weight="800" fill="#0369A1">P2</text>')
        parts.append(f'<text x="{x}" y="114" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10.5" font-weight="700" fill="#0F172A">{l1_lbls[i]}</text>')
        for j, dx in enumerate([-44, 44]):
            lx = x + dx
            parts.append(f'<line x1="{x}" y1="155" x2="{lx}" y2="196" stroke="#94A3B8" stroke-width="1.4"/>')
            parts.append(f'<circle cx="{lx}" cy="202" r="6" fill="#059669"/>')
            vals = [0.43 - i * 0.06, 0.25 + j * 0.05, 0.19 + i * 0.02, 0.13]
            s = sum(vals)
            vals = [v / s for v in vals]
            bw = 74.0
            ox = lx - bw / 2
            for pi, v in enumerate(vals):
                w = bw * v
                parts.append(f'<rect x="{ox:.1f}" y="214" width="{w:.1f}" height="10" fill="{cols[pi]}"/>')
                ox += w
    parts.append(f'<circle cx="{rx}" cy="{ry}" r="21" fill="#FEF3C7" stroke="#D97706" stroke-width="2.6"/>')
    parts.append(f'<text x="{rx}" y="{ry+5}" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="13" font-weight="800" fill="#B45309">P1</text>')
    # Legend at bottom
    parts.append('<rect x="215" y="234" width="10" height="10" rx="2" fill="#D97706"/><text x="230" y="243" font-family="-apple-system,sans-serif" font-size="10" fill="#334155">P1 Win%</text>')
    parts.append('<rect x="310" y="234" width="10" height="10" rx="2" fill="#0284C7"/><text x="325" y="243" font-family="-apple-system,sans-serif" font-size="10" fill="#334155">P2 Win%</text>')
    parts.append('<rect x="405" y="234" width="10" height="10" rx="2" fill="#059669"/><text x="420" y="243" font-family="-apple-system,sans-serif" font-size="10" fill="#334155">P3 Win%</text>')
    parts.append('<rect x="500" y="234" width="10" height="10" rx="2" fill="#DB2777"/><text x="515" y="243" font-family="-apple-system,sans-serif" font-size="10" fill="#334155">P4 Win%  (each seat maximizes its own color!)</text>')
    parts.append("</svg>")
    return "\n".join(parts)


# =============================================================================
# FIGURE 5: DCFR / Regret-Matching+ Convergence Plot
# =============================================================================
def fig_dcfr_convergence() -> str:
    ts = np.linspace(1, 400, 100)
    c1 = 0.25 + 0.43 * (1 - np.exp(-ts / 55.0)) + 0.03 * np.sin(ts / 14.0) * np.exp(-ts / 90.0)
    c2 = 0.25 - 0.11 * (1 - np.exp(-ts / 60.0)) - 0.025 * np.sin(ts / 14.0) * np.exp(-ts / 90.0)
    c3 = 0.25 - 0.15 * (1 - np.exp(-ts / 52.0))
    c4 = np.clip(1.0 - c1 - c2 - c3, 0.01, 0.3)

    x0, x1, y0, y1 = 68.0, 500.0, 212.0, 44.0

    def poly(arr):
        return " ".join(
            f"{x0 + (t / 400.0) * (x1 - x0):.1f},{y0 - v * (y0 - y1):.1f}"
            for t, v in zip(ts, arr)
        )

    return f"""
<svg viewBox="0 0 820 258" xmlns="http://www.w3.org/2000/svg" class="diagram-svg">
  <rect x="6" y="6" width="808" height="246" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.3"/>
  <!-- Gridlines -->
  <line x1="68" y1="212" x2="500" y2="212" stroke="#64748B" stroke-width="1.6"/>
  <line x1="68" y1="44" x2="68" y2="212" stroke="#64748B" stroke-width="1.6"/>
  <line x1="68" y1="170" x2="500" y2="170" stroke="#E2E8F0" stroke-dasharray="4 3"/>
  <line x1="68" y1="128" x2="500" y2="128" stroke="#E2E8F0" stroke-dasharray="4 3"/>
  <line x1="68" y1="86" x2="500" y2="86" stroke="#E2E8F0" stroke-dasharray="4 3"/>
  <line x1="68" y1="44" x2="500" y2="44" stroke="#E2E8F0" stroke-dasharray="4 3"/>

  <!-- Axis ticks -->
  <text x="58" y="216" text-anchor="end" font-family="SF Mono,monospace" font-size="10" fill="#64748B">0%</text>
  <text x="58" y="174" text-anchor="end" font-family="SF Mono,monospace" font-size="10" fill="#64748B">25%</text>
  <text x="58" y="132" text-anchor="end" font-family="SF Mono,monospace" font-size="10" fill="#64748B">50%</text>
  <text x="58" y="90" text-anchor="end" font-family="SF Mono,monospace" font-size="10" fill="#64748B">75%</text>
  <text x="58" y="48" text-anchor="end" font-family="SF Mono,monospace" font-size="10" fill="#64748B">100%</text>

  <text x="68" y="229" text-anchor="middle" font-family="SF Mono,monospace" font-size="10" fill="#64748B">0</text>
  <text x="176" y="229" text-anchor="middle" font-family="SF Mono,monospace" font-size="10" fill="#64748B">100</text>
  <text x="284" y="229" text-anchor="middle" font-family="SF Mono,monospace" font-size="10" fill="#64748B">200</text>
  <text x="392" y="229" text-anchor="middle" font-family="SF Mono,monospace" font-size="10" fill="#64748B">300</text>
  <text x="500" y="229" text-anchor="middle" font-family="SF Mono,monospace" font-size="10" fill="#64748B">400 iters</text>
  <text x="284" y="244" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11" font-weight="600" fill="#334155">DCFR(1.5, 0.0, 2.0) Subgame Iterations (t)</text>
  <text x="68" y="30" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="700" fill="#0F172A">Average GTO Strategy Frequency σ̄(a)</text>

  <!-- Curves -->
  <polyline fill="none" stroke="#D97706" stroke-width="3.2" points="{poly(c1)}"/>
  <polyline fill="none" stroke="#0284C7" stroke-width="2.4" points="{poly(c2)}"/>
  <polyline fill="none" stroke="#059669" stroke-width="2.2" points="{poly(c3)}"/>
  <polyline fill="none" stroke="#BE123C" stroke-width="2.0" points="{poly(c4)}"/>

  <!-- Right summary card -->
  <rect x="530" y="28" width="268" height="202" rx="10" fill="#FFFFFF" stroke="#D97706" stroke-width="1.5"/>
  <text x="664" y="52" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="12.5" font-weight="800" fill="#B45309">Converged GTO Mix (55% DCFR + 45% QRE)</text>

  <circle cx="550" cy="78" r="5" fill="#D97706"/>
  <text x="562" y="82" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="600" fill="#0F172A">Take White + Red + Black</text>
  <text x="782" y="82" text-anchor="end" font-family="SF Mono,monospace" font-size="11.5" font-weight="700" fill="#B45309">68.0%</text>

  <circle cx="550" cy="104" r="5" fill="#0284C7"/>
  <text x="562" y="108" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="600" fill="#0F172A">Take Blue + Red + Black</text>
  <text x="782" y="108" text-anchor="end" font-family="SF Mono,monospace" font-size="11.5" font-weight="700" fill="#0369A1">14.0%</text>

  <circle cx="550" cy="130" r="5" fill="#059669"/>
  <text x="562" y="134" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="600" fill="#0F172A">Take White + Blue + Green</text>
  <text x="782" y="134" text-anchor="end" font-family="SF Mono,monospace" font-size="11.5" font-weight="700" fill="#047857">10.0%</text>

  <circle cx="550" cy="156" r="5" fill="#BE123C"/>
  <text x="562" y="160" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="600" fill="#0F172A">Reserve Tier 3-2</text>
  <text x="782" y="160" text-anchor="end" font-family="SF Mono,monospace" font-size="11.5" font-weight="700" fill="#BE123C">8.0%</text>

  <rect x="546" y="176" width="236" height="40" rx="7" fill="#ECFDF5" stroke="#6EE7B7"/>
  <text x="664" y="193" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#065F46">ε-Nash Exploitability Gap: 0.11%</text>
  <text x="664" y="208" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" fill="#047857">Dominated lines (&gt;2.5% EV loss) zeroed to 0%</text>
</svg>
"""


# =============================================================================
# FIGURE 6: Micro-Phase Turn State Machine Pipeline (Taming All 4 Expansions)
# =============================================================================
def fig_microphase_pipeline() -> str:
    stages = [
        ("1. MainAction", "Take / Buy /\nReserve", "#D97706", "#FFFBEB"),
        ("2. OrientSatchel", "Attach wild\nbonus color", "#0284C7", "#F0F9FF"),
        ("3. OrientCascade", "Free T1 / T2\nmarket card", "#059669", "#ECFDF5"),
        ("4. TpBonusGem", "Free extra gem\non Buy/Take-2", "#7C3AED", "#F5F3FF"),
        ("5. Stronghold", "Place / Move /\nRemove tower", "#BE123C", "#FFF1F2"),
        ("6. Conquest/End", "3/3 Free Buy,\nDiscard, Noble", "#B45309", "#FEF3C7"),
    ]
    parts = [
        '<svg viewBox="0 0 820 176" xmlns="http://www.w3.org/2000/svg" class="diagram-svg">',
        '<defs><marker id="arr-mp" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/></marker></defs>',
        '<rect x="6" y="6" width="808" height="164" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.3"/>',
        '<text x="24" y="28" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#BE123C">NAIVE COMPOUND TURN: 18 Buys × 6 Cascades × 5 Satchels × 5 TP Gems × 18 Strongholds ≈ 30,000 actions</text>',
    ]
    w, gap = 114, 21
    x = 18
    for i, (ttl, sub, sc, bg) in enumerate(stages):
        parts.append(f'<rect x="{x}" y="44" width="{w}" height="74" rx="9" fill="{bg}" stroke="{sc}" stroke-width="1.6"/>')
        parts.append(f'<text x="{x+w/2}" y="66" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10.5" font-weight="800" fill="{sc}">{ttl}</text>')
        lines = sub.split("\n")
        parts.append(f'<text x="{x+w/2}" y="86" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" fill="#334155">{lines[0]}</text>')
        parts.append(f'<text x="{x+w/2}" y="100" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" fill="#334155">{lines[1]}</text>')
        if i < len(stages) - 1:
            parts.append(f'<line x1="{x+w+2}" y1="81" x2="{x+w+gap-3}" y2="81" stroke="#475569" stroke-width="1.8" marker-end="url(#arr-mp)"/>')
        x += w + gap

    parts.append('<rect x="170" y="130" width="480" height="28" rx="7" fill="#ECFDF5" stroke="#6EE7B7"/>')
    parts.append('<text x="410" y="148" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#065F46">SEQUENTIAL MICRO-PHASES (TurnPhase): 30,000 → ~25 clean branches/step!</text>')
    parts.append("</svg>")
    return "\n".join(parts)


# =============================================================================
# FIGURE 7: Exact Max^n Shallow Upper-Bound Pruning Tree
# =============================================================================
def fig_maxn_pruning() -> str:
    return """
<svg viewBox="0 0 820 218" xmlns="http://www.w3.org/2000/svg" class="diagram-svg">
  <rect x="6" y="6" width="808" height="206" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.3"/>
  <text x="24" y="28" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#065F46" letter-spacing="0.6">EXACT PIMC-MAXⁿ ENDGAME SEARCH · SHALLOW UPPER-BOUND PRUNING</text>

  <!-- Root -->
  <circle cx="410" cy="54" r="24" fill="#FEF3C7" stroke="#D97706" stroke-width="2.5"/>
  <text x="410" y="59" text-anchor="middle" font-family="Georgia,serif" font-size="15" font-weight="700" fill="#B45309">Maxⁿ</text>

  <!-- Edges -->
  <line x1="390" y1="68" x2="122" y2="118" stroke="#059669" stroke-width="3.6"/>
  <line x1="402" y1="76" x2="314" y2="118" stroke="#F43F5E" stroke-width="1.8" stroke-opacity="0.45"/>
  <line x1="418" y1="76" x2="506" y2="118" stroke="#F43F5E" stroke-width="1.8" stroke-opacity="0.45"/>
  <line x1="430" y1="68" x2="698" y2="118" stroke="#F43F5E" stroke-width="1.8" stroke-opacity="0.45"/>

  <!-- Red X cutoffs -->
  <g stroke="#E11D48" stroke-width="3" stroke-linecap="round">
    <line x1="348" y1="88" x2="366" y2="106"/><line x1="366" y1="88" x2="348" y2="106"/>
    <line x1="454" y1="88" x2="472" y2="106"/><line x1="472" y1="88" x2="454" y2="106"/>
    <line x1="560" y1="86" x2="578" y2="104"/><line x1="578" y1="86" x2="560" y2="104"/>
  </g>

  <!-- Branch 1: Forced win -->
  <rect x="26" y="118" width="186" height="74" rx="9" fill="#ECFDF5" stroke="#059669" stroke-width="2.2"/>
  <text x="119" y="140" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="12" font-weight="800" fill="#0F172A">Buy T3-1 (15 VP)</text>
  <text x="119" y="159" text-anchor="middle" font-family="SF Mono,monospace" font-size="11" font-weight="700" fill="#047857">[1.00, 0, 0, 0]</text>
  <text x="119" y="178" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#065F46">FORCED WIN → CUTOFF!</text>

  <!-- Pruned Siblings -->
  <rect x="224" y="118" width="178" height="74" rx="9" fill="#FFF1F2" stroke="#FDA4AF" stroke-width="1.5"/>
  <text x="313" y="143" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="12" font-weight="700" fill="#475569">Buy T2-4 (14 VP)</text>
  <text x="313" y="168" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="12" font-weight="800" fill="#BE123C">PRUNED</text>

  <rect x="416" y="118" width="178" height="74" rx="9" fill="#FFF1F2" stroke="#FDA4AF" stroke-width="1.5"/>
  <text x="505" y="143" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="12" font-weight="700" fill="#475569">Reserve T3-2</text>
  <text x="505" y="168" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="12" font-weight="800" fill="#BE123C">PRUNED</text>

  <rect x="608" y="118" width="184" height="74" rx="9" fill="#FFF1F2" stroke="#FDA4AF" stroke-width="1.5"/>
  <text x="700" y="143" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="12" font-weight="700" fill="#475569">Take Gems</text>
  <text x="700" y="168" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="12" font-weight="800" fill="#BE123C">PRUNED</text>
</svg>
"""


# =============================================================================
# FIGURE 8: 224-Feature Seat-Rotated Input + SplendorGTONet 3-Head ResNet
# =============================================================================
def fig_neural_architecture() -> str:
    return """
<svg viewBox="0 0 820 262" xmlns="http://www.w3.org/2000/svg" class="diagram-svg">
  <defs>
    <marker id="arr-n" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <rect x="6" y="6" width="808" height="250" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.3"/>
  <text x="24" y="28" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#6D28D9" letter-spacing="0.6">SPLENDORGTONET (model.py ↔ nn_bridge.rs) · SEAT-ROTATED RESIDUAL MULTI-TASK NETWORK</text>

  <!-- Input 224 Feature Breakdown -->
  <rect x="20" y="44" width="178" height="196" rx="10" fill="#F0F9FF" stroke="#0284C7" stroke-width="1.6"/>
  <text x="109" y="64" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#0369A1">Input Tensor (224 floats)</text>
  <g font-family="SF Mono,Menlo,monospace" font-size="9.5" fill="#0F172A">
    <rect x="30" y="74" width="158" height="21" rx="4" fill="#E0F2FE"/><text x="37" y="88">16 · Global &amp; Bank</text>
    <rect x="30" y="99" width="158" height="21" rx="4" fill="#FEF3C7"/><text x="37" y="113">96 · 4×24 Rotated Seats</text>
    <rect x="30" y="124" width="158" height="21" rx="4" fill="#DCFCE7"/><text x="37" y="138">72 · 18×4 Board Slots</text>
    <rect x="30" y="149" width="158" height="21" rx="4" fill="#FCE7F3"/><text x="37" y="163">10 · 5×2 Nobles</text>
    <rect x="30" y="174" width="158" height="21" rx="4" fill="#EDE9FE"/><text x="37" y="188">24 · 3×8 City Tiles</text>
    <rect x="30" y="199" width="158" height="21" rx="4" fill="#FFE4E6"/><text x="37" y="213"> 6 · Race Score Metrics</text>
  </g>

  <!-- Input Linear -->
  <line x1="198" y1="142" x2="224" y2="142" stroke="#475569" stroke-width="1.8" marker-end="url(#arr-n)"/>
  <rect x="228" y="84" width="96" height="116" rx="9" fill="#FFFFFF" stroke="#6366F1" stroke-width="1.6"/>
  <text x="276" y="128" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#4338CA">Linear</text>
  <text x="276" y="145" text-anchor="middle" font-family="SF Mono,monospace" font-size="10" fill="#475569">224 → 256</text>
  <text x="276" y="162" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10.5" font-weight="600" fill="#6366F1">+ ReLU</text>

  <!-- ResBlock 1 -->
  <line x1="324" y1="142" x2="348" y2="142" stroke="#475569" stroke-width="1.8" marker-end="url(#arr-n)"/>
  <rect x="352" y="84" width="102" height="116" rx="9" fill="#F5F3FF" stroke="#7C3AED" stroke-width="1.6"/>
  <text x="403" y="122" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#6D28D9">ResBlock 1</text>
  <text x="403" y="140" text-anchor="middle" font-family="SF Mono,monospace" font-size="9.5" fill="#475569">256→256→256</text>
  <text x="403" y="158" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" font-weight="600" fill="#7C3AED">ReLU(x + F(x))</text>
  <path d="M 362 84 Q 403 58 444 84" fill="none" stroke="#7C3AED" stroke-width="1.4" stroke-dasharray="3 2" marker-end="url(#arr-n)"/>
  <text x="403" y="65" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9" fill="#6D28D9">skip</text>

  <!-- ResBlock 2 -->
  <line x1="454" y1="142" x2="478" y2="142" stroke="#475569" stroke-width="1.8" marker-end="url(#arr-n)"/>
  <rect x="482" y="84" width="102" height="116" rx="9" fill="#F5F3FF" stroke="#7C3AED" stroke-width="1.6"/>
  <text x="533" y="122" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#6D28D9">ResBlock 2</text>
  <text x="533" y="140" text-anchor="middle" font-family="SF Mono,monospace" font-size="9.5" fill="#475569">256→256→256</text>
  <text x="533" y="158" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" font-weight="600" fill="#7C3AED">ReLU(x + F(x))</text>
  <path d="M 492 84 Q 533 58 574 84" fill="none" stroke="#7C3AED" stroke-width="1.4" stroke-dasharray="3 2" marker-end="url(#arr-n)"/>
  <text x="533" y="65" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9" fill="#6D28D9">skip</text>

  <!-- 3 Heads -->
  <line x1="584" y1="115" x2="620" y2="75" stroke="#D97706" stroke-width="1.8" marker-end="url(#arr-n)"/>
  <line x1="584" y1="142" x2="620" y2="142" stroke="#059669" stroke-width="1.8" marker-end="url(#arr-n)"/>
  <line x1="584" y1="169" x2="620" y2="209" stroke="#BE123C" stroke-width="1.8" marker-end="url(#arr-n)"/>

  <rect x="624" y="44" width="176" height="58" rx="9" fill="#FFFBEB" stroke="#D97706" stroke-width="1.6"/>
  <text x="712" y="66" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#B45309">Policy Head (256)</text>
  <text x="712" y="82" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" fill="#78350F">Masked softmax over legal</text>
  <text x="712" y="94" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#92400E">Blended 70% NN + 30% heur</text>

  <rect x="624" y="113" width="176" height="58" rx="9" fill="#ECFDF5" stroke="#059669" stroke-width="1.6"/>
  <text x="712" y="135" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#065F46">4p Value Head (4)</text>
  <text x="712" y="151" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" fill="#047857">Seat-rotated → absolute [P1..P4]</text>
  <text x="712" y="163" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#065F46">Blended 75% NN + 25% heur</text>

  <rect x="624" y="182" width="176" height="58" rx="9" fill="#FFF1F2" stroke="#BE123C" stroke-width="1.6"/>
  <text x="712" y="204" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#BE123C">Deep CFR Regret (256)</text>
  <text x="712" y="220" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" fill="#9F1239">Counterfactual advantage r(s,a)</text>
  <text x="712" y="232" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#9F1239">ReLU(r) → RM+ alignment</text>
</svg>
"""


# =============================================================================
# FIGURE 0 (Chapter 1): Splendor Card Anatomy & The 4 Core Turn Actions
# =============================================================================
def fig_splendor_anatomy() -> str:
    c_card = img_uri("dev/85.jpg")
    return f"""
<svg viewBox="0 0 820 225" xmlns="http://www.w3.org/2000/svg" class="diagram-svg">
  <defs>
    <marker id="arr-an" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#D97706"/>
    </marker>
  </defs>
  <rect x="6" y="6" width="808" height="213" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.3"/>

  <!-- Left: Annotated Real Splendor Card -->
  <text x="24" y="28" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#B45309" letter-spacing="0.6">ANATOMY OF A SPLENDOR CARD</text>
  <image href="{c_card}" x="145" y="42" width="112" height="156" preserveAspectRatio="xMidYMid slice"/>
  <rect x="145" y="42" width="112" height="156" rx="7" fill="none" stroke="#D97706" stroke-width="2.2"/>

  <!-- Callout 1: VP -->
  <line x1="120" y1="62" x2="152" y2="62" stroke="#D97706" stroke-width="1.8" marker-end="url(#arr-an)"/>
  <text x="114" y="59" text-anchor="end" font-family="-apple-system,sans-serif" font-size="10.5" font-weight="800" fill="#0F172A">Prestige (5 VP)</text>
  <text x="114" y="72" text-anchor="end" font-family="-apple-system,sans-serif" font-size="9.5" fill="#475569">First to 15 VP wins</text>

  <!-- Callout 2: Cost -->
  <line x1="120" y1="164" x2="152" y2="164" stroke="#D97706" stroke-width="1.8" marker-end="url(#arr-an)"/>
  <text x="114" y="159" text-anchor="end" font-family="-apple-system,sans-serif" font-size="10.5" font-weight="800" fill="#0F172A">Token Cost</text>
  <text x="114" y="172" text-anchor="end" font-family="-apple-system,sans-serif" font-size="9.5" fill="#475569">3 White + 7 Black</text>
  <text x="114" y="184" text-anchor="end" font-family="-apple-system,sans-serif" font-size="9" fill="#047857">(discounted by bonuses!)</text>

  <!-- Callout 3: Permanent Bonus -->
  <line x1="288" y1="62" x2="250" y2="62" stroke="#D97706" stroke-width="1.8" marker-end="url(#arr-an)"/>
  <text x="294" y="59" font-family="-apple-system,sans-serif" font-size="10.5" font-weight="800" fill="#0F172A">Permanent Bonus</text>
  <text x="294" y="72" font-family="-apple-system,sans-serif" font-size="9.5" fill="#475569">+1 White discount</text>
  <text x="294" y="84" font-family="-apple-system,sans-serif" font-size="9" fill="#0369A1">forever + Noble/City req</text>

  <!-- Divider -->
  <line x1="422" y1="22" x2="422" y2="202" stroke="#CBD5E1" stroke-width="1.2" stroke-dasharray="4 3"/>

  <!-- Right: The 4 Legal Main Actions on Your Turn -->
  <text x="440" y="28" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#0369A1" letter-spacing="0.6">ON YOUR TURN, PICK EXACTLY ONE MAIN ACTION</text>

  <rect x="440" y="42" width="175" height="72" rx="8" fill="#FFFFFF" stroke="#0284C7" stroke-width="1.4"/>
  <text x="452" y="61" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#0369A1">1. Take 3 Different Gems</text>
  <text x="452" y="77" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">Pick 3 distinct colors from</text>
  <text x="452" y="90" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">the bank (max 10 in hand).</text>
  <text x="452" y="104" font-family="SF Mono,monospace" font-size="8.5" fill="#64748B">Action::TakeDistinct(mask)</text>

  <rect x="627" y="42" width="175" height="72" rx="8" fill="#FFFFFF" stroke="#0284C7" stroke-width="1.4"/>
  <text x="639" y="61" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#0369A1">2. Take 2 Same Color</text>
  <text x="639" y="77" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">Take 2 tokens of 1 color,</text>
  <text x="639" y="90" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">ONLY if bank has ≥ 4 left.</text>
  <text x="639" y="104" font-family="SF Mono,monospace" font-size="8.5" fill="#64748B">Action::TakeTwo(color)</text>

  <rect x="440" y="126" width="175" height="72" rx="8" fill="#FFFBEB" stroke="#D97706" stroke-width="1.4"/>
  <text x="452" y="145" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#B45309">3. Reserve Card + 1 Gold</text>
  <text x="452" y="161" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">Hold up to 3 cards (face-up</text>
  <text x="452" y="174" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">or blind deck) + 1 wild Gold.</text>
  <text x="452" y="188" font-family="SF Mono,monospace" font-size="8.5" fill="#92400E">ReserveVisible / ReserveDeck</text>

  <rect x="627" y="126" width="175" height="72" rx="8" fill="#ECFDF5" stroke="#059669" stroke-width="1.4"/>
  <text x="639" y="145" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#065F46">4. Buy a Card</text>
  <text x="639" y="161" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">Pay cost minus bonuses using</text>
  <text x="639" y="174" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">gems + Gold wilds. Gain VP!</text>
  <text x="639" y="188" font-family="SF Mono,monospace" font-size="8.5" fill="#047857">BuyVisible / BuyReserved</text>
</svg>
"""


# =============================================================================
# FIGURE 9: Closed Self-Play RL & Deep CFR Training Loop
# =============================================================================
def fig_selfplay_loop() -> str:
    return """
<svg viewBox="0 0 820 185" xmlns="http://www.w3.org/2000/svg" class="diagram-svg">
  <defs>
    <marker id="arr-lp" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#6D28D9"/>
    </marker>
  </defs>
  <rect x="6" y="6" width="808" height="173" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.3"/>
  <text x="24" y="28" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#6D28D9" letter-spacing="0.6">CLOSED ALPHAZERO + DEEP CFR IMPROVEMENT CYCLE (EVERY GENERATION GETS STRONGER)</text>

  <rect x="20" y="46" width="174" height="84" rx="10" fill="#FFFBEB" stroke="#D97706" stroke-width="1.6"/>
  <text x="107" y="67" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#B45309">1. Rust Self-Play</text>
  <text x="107" y="83" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">splendor-cli plays 4p games</text>
  <text x="107" y="96" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">across mixed expansions</text>
  <text x="107" y="112" text-anchor="middle" font-family="SF Mono,monospace" font-size="8.8" fill="#92400E">IS-MCTS + 4p DCFR</text>

  <line x1="194" y1="88" x2="218" y2="88" stroke="#6D28D9" stroke-width="2" marker-end="url(#arr-lp)"/>

  <rect x="222" y="46" width="174" height="84" rx="10" fill="#F0F9FF" stroke="#0284C7" stroke-width="1.6"/>
  <text x="309" y="67" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#0369A1">2. Replay Buffer</text>
  <text x="309" y="83" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">Saves (224 feats, GTO mix π,</text>
  <text x="309" y="96" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">regrets r, 4p winner z₄)</text>
  <text x="309" y="112" text-anchor="middle" font-family="SF Mono,monospace" font-size="8.8" fill="#0369A1">gen_001.jsonl … gen_N</text>

  <line x1="396" y1="88" x2="420" y2="88" stroke="#6D28D9" stroke-width="2" marker-end="url(#arr-lp)"/>

  <rect x="424" y="46" width="174" height="84" rx="10" fill="#F5F3FF" stroke="#7C3AED" stroke-width="1.6"/>
  <text x="511" y="67" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#6D28D9">3. PyTorch MPS GPU</text>
  <text x="511" y="83" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">AdamW updates 3-head ResNet</text>
  <text x="511" y="96" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">with linear gen weight w_g=g</text>
  <text x="511" y="112" text-anchor="middle" font-family="SF Mono,monospace" font-size="8.8" fill="#5B21B6">Self-Play + Deep CFR</text>

  <line x1="598" y1="88" x2="622" y2="88" stroke="#6D28D9" stroke-width="2" marker-end="url(#arr-lp)"/>

  <rect x="626" y="46" width="174" height="84" rx="10" fill="#ECFDF5" stroke="#059669" stroke-width="1.6"/>
  <text x="713" y="67" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#065F46">4. Zero-FFI Export</text>
  <text x="713" y="83" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">Dumps float32 weights to JSON;</text>
  <text x="713" y="96" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">Rust hot-loads immediately!</text>
  <text x="713" y="112" text-anchor="middle" font-family="SF Mono,monospace" font-size="8.8" fill="#047857">splendor_gto_latest.json</text>

  <!-- Feedback return loop arrow -->
  <path d="M 713 130 L 713 156 L 107 156 L 107 134" fill="none" stroke="#6D28D9" stroke-width="2" stroke-dasharray="5 3" marker-end="url(#arr-lp)"/>
  <rect x="275" y="145" width="270" height="20" rx="5" fill="#EDE9FE" stroke="#C4B5FD"/>
  <text x="410" y="159" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" font-weight="700" fill="#5B21B6">Stronger Net Guides Generation g + 1 Self-Play!</text>
</svg>
"""
