"""
Builds the clean, Base-Game-Only 4-Player Splendor GTO Solver PDF Handbook:
    docs/Splendor_4P_Base_GTO_Solver_Guide.pdf

100% focused on classic 4-player Base Splendor (90 cards across Tiers 1-3,
5 Nobles, 7 gems per color + 5 Gold, 15-VP race & fewest-cards tie-breaker) —
zero expansion clutter, every concept explained from scratch with 5 worked
numerical examples and a complete plain-English glossary.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from math_and_diagrams import (
    DOCS_DIR,
    fig_dcfr_convergence,
    fig_ismcts_tree,
    fig_maxn_pruning,
    fig_simplex_comparison,
    fig_splendor_anatomy,
    img_uri,
    tex_svg,
)

CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
HTML_OUT = DOCS_DIR / "Splendor_4P_Base_GTO_Solver_Guide.html"
PDF_OUT = DOCS_DIR / "Splendor_4P_Base_GTO_Solver_Guide.pdf"


def eq_block(latex: str, label: str = "", height_px: int = 48) -> str:
    svg = tex_svg(latex, color="#0F172A", height_px=height_px)
    lbl_html = f'<div class="eq-label">{label}</div>' if label else ""
    return f"""
    <div class="eq-box">
      <div class="eq-math">{svg}</div>
      {lbl_html}
    </div>
    """


# Base-only Determinization SVG (strictly Base Splendor decks T2/T3 & Base dev cards 0..89!)
def fig_base_determinization() -> str:
    c_pub1 = img_uri("dev/75.jpg")
    c_pub2 = img_uri("dev/78.jpg")
    c_pub3 = img_uri("dev/50.jpg")
    c_pub4 = img_uri("dev/53.jpg")
    c_b1 = img_uri("backs/tier3.jpg")
    c_b2 = img_uri("backs/tier2.jpg")
    w1a = img_uri("dev/86.jpg")
    w1b = img_uri("dev/62.jpg")
    w2a = img_uri("dev/88.jpg")
    w2b = img_uri("dev/57.jpg")
    w3a = img_uri("dev/81.jpg")
    w3b = img_uri("dev/68.jpg")

    return f"""
<svg viewBox="0 0 820 278" xmlns="http://www.w3.org/2000/svg" class="diagram-svg">
  <defs>
    <marker id="arr-by" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M 0 1 L 10 5 L 0 9 z" fill="#D97706"/></marker>
    <marker id="arr-bc" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M 0 1 L 10 5 L 0 9 z" fill="#0284C7"/></marker>
    <marker id="arr-bv" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M 0 1 L 10 5 L 0 9 z" fill="#7C3AED"/></marker>
  </defs>

  <rect x="10" y="14" width="215" height="250" rx="12" fill="#ECFDF5" stroke="#059669" stroke-width="1.6"/>
  <text x="117" y="36" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#065F46">PUBLIC 12-CARD MARKET</text>
  <image href="{c_pub1}" x="28" y="48" width="80" height="98" preserveAspectRatio="xMidYMid slice"/>
  <rect x="28" y="48" width="80" height="98" rx="4" fill="none" stroke="#059669" stroke-width="1.5"/>
  <image href="{c_pub2}" x="122" y="48" width="80" height="98" preserveAspectRatio="xMidYMid slice"/>
  <rect x="122" y="48" width="80" height="98" rx="4" fill="none" stroke="#059669" stroke-width="1.5"/>
  <image href="{c_pub3}" x="28" y="156" width="80" height="98" preserveAspectRatio="xMidYMid slice"/>
  <rect x="28" y="156" width="80" height="98" rx="4" fill="none" stroke="#059669" stroke-width="1.5"/>
  <image href="{c_pub4}" x="122" y="156" width="80" height="98" preserveAspectRatio="xMidYMid slice"/>
  <rect x="122" y="156" width="80" height="98" rx="4" fill="none" stroke="#059669" stroke-width="1.5"/>

  <circle cx="364" cy="136" r="96" fill="#F0F9FF" stroke="#0284C7" stroke-width="2.2" stroke-dasharray="7 5"/>
  <text x="364" y="72" text-anchor="middle" font-family="Georgia,serif" font-size="22" font-style="italic" font-weight="700" fill="#0369A1">Iₚ</text>
  <image href="{c_b1}" x="298" y="88" width="60" height="86" preserveAspectRatio="xMidYMid slice"/>
  <rect x="298" y="88" width="60" height="86" rx="4" fill="none" stroke="#0284C7" stroke-width="1.4"/>
  <image href="{c_b2}" x="370" y="88" width="60" height="86" preserveAspectRatio="xMidYMid slice"/>
  <rect x="370" y="88" width="60" height="86" rx="4" fill="none" stroke="#D97706" stroke-width="1.4"/>
  <text x="364" y="196" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10.5" font-weight="600" fill="#0369A1">Tier 1 / 2 / 3 Decks +</text>
  <text x="364" y="210" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10.5" font-weight="600" fill="#0369A1">Opponent Blind Reserves</text>
  <text x="364" y="254" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10.5" fill="#475569">Only unknown cards shuffled per tier</text>

  <path d="M 462 115 Q 505 70 538 56" fill="none" stroke="#D97706" stroke-width="2" marker-end="url(#arr-by)"/>
  <line x1="464" y1="136" x2="538" y2="136" stroke="#0284C7" stroke-width="2" marker-end="url(#arr-bc)"/>
  <path d="M 462 157 Q 505 204 538 220" fill="none" stroke="#7C3AED" stroke-width="2" marker-end="url(#arr-bv)"/>

  <rect x="546" y="16" width="262" height="74" rx="10" fill="#FFFBEB" stroke="#D97706" stroke-width="1.6"/>
  <text x="562" y="44" font-family="-apple-system,sans-serif" font-size="13" font-weight="800" fill="#B45309">World w₁</text>
  <text x="562" y="61" font-family="-apple-system,sans-serif" font-size="10.5" fill="#78350F">Consistent shuffle #1</text>
  <image href="{w1a}" x="692" y="23" width="48" height="60" preserveAspectRatio="xMidYMid slice"/>
  <rect x="692" y="23" width="48" height="60" rx="3" fill="none" stroke="#D97706"/>
  <image href="{w1b}" x="748" y="23" width="48" height="60" preserveAspectRatio="xMidYMid slice"/>
  <rect x="748" y="23" width="48" height="60" rx="3" fill="none" stroke="#D97706"/>

  <rect x="546" y="101" width="262" height="74" rx="10" fill="#F0F9FF" stroke="#0284C7" stroke-width="1.6"/>
  <text x="562" y="129" font-family="-apple-system,sans-serif" font-size="13" font-weight="800" fill="#0369A1">World w₂</text>
  <text x="562" y="146" font-family="-apple-system,sans-serif" font-size="10.5" fill="#0C4A6E">Consistent shuffle #2</text>
  <image href="{w2a}" x="692" y="108" width="48" height="60" preserveAspectRatio="xMidYMid slice"/>
  <rect x="692" y="108" width="48" height="60" rx="3" fill="none" stroke="#0284C7"/>
  <image href="{w2b}" x="748" y="108" width="48" height="60" preserveAspectRatio="xMidYMid slice"/>
  <rect x="748" y="108" width="48" height="60" rx="3" fill="none" stroke="#0284C7"/>

  <rect x="546" y="186" width="262" height="74" rx="10" fill="#F5F3FF" stroke="#7C3AED" stroke-width="1.6"/>
  <text x="562" y="214" font-family="-apple-system,sans-serif" font-size="13" font-weight="800" fill="#6D28D9">World w₃</text>
  <text x="562" y="231" font-family="-apple-system,sans-serif" font-size="10.5" fill="#4C1D95">Consistent shuffle #3</text>
  <image href="{w3a}" x="692" y="193" width="48" height="60" preserveAspectRatio="xMidYMid slice"/>
  <rect x="692" y="193" width="48" height="60" rx="3" fill="none" stroke="#7C3AED"/>
  <image href="{w3b}" x="748" y="193" width="48" height="60" preserveAspectRatio="xMidYMid slice"/>
  <rect x="748" y="193" width="48" height="60" rx="3" fill="none" stroke="#7C3AED"/>
</svg>
"""


# Base-only Neural Network & Self-Play Architecture SVG
def fig_base_neural() -> str:
    return """
<svg viewBox="0 0 820 252" xmlns="http://www.w3.org/2000/svg" class="diagram-svg">
  <defs>
    <marker id="arr-bn" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/></marker>
  </defs>
  <rect x="6" y="6" width="808" height="240" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.3"/>
  <text x="24" y="28" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#6D28D9" letter-spacing="0.6">BASE SPLENDOR NEURAL ARCHITECTURE · SEAT-ROTATED 3-HEAD RESNET</text>

  <rect x="20" y="44" width="182" height="186" rx="10" fill="#F0F9FF" stroke="#0284C7" stroke-width="1.6"/>
  <text x="111" y="64" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#0369A1">Seat-Rotated Board State</text>
  <g font-family="SF Mono,Menlo,monospace" font-size="9.5" fill="#0F172A">
    <rect x="30" y="76" width="162" height="24" rx="4" fill="#E0F2FE"/><text x="38" y="92">Gem Bank, Gold &amp; Decks</text>
    <rect x="30" y="106" width="162" height="24" rx="4" fill="#FEF3C7"/><text x="38" y="122">4 Rotated Seats (P0=You)</text>
    <rect x="30" y="136" width="162" height="24" rx="4" fill="#DCFCE7"/><text x="38" y="152">12 Face-Up Market Cards</text>
    <rect x="30" y="166" width="162" height="24" rx="4" fill="#FCE7F3"/><text x="38" y="182">5 Noble Bonus Distances</text>
    <rect x="30" y="196" width="162" height="24" rx="4" fill="#FFE4E6"/><text x="38" y="212">4-Player Race Context</text>
  </g>

  <line x1="202" y1="138" x2="228" y2="138" stroke="#475569" stroke-width="1.8" marker-end="url(#arr-bn)"/>
  <rect x="232" y="80" width="94" height="114" rx="9" fill="#FFFFFF" stroke="#6366F1" stroke-width="1.6"/>
  <text x="279" y="124" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#4338CA">Linear</text>
  <text x="279" y="141" text-anchor="middle" font-family="SF Mono,monospace" font-size="10" fill="#475569">224 → 256</text>
  <text x="279" y="158" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10.5" font-weight="600" fill="#6366F1">+ ReLU</text>

  <line x1="326" y1="138" x2="350" y2="138" stroke="#475569" stroke-width="1.8" marker-end="url(#arr-bn)"/>
  <rect x="354" y="80" width="100" height="114" rx="9" fill="#F5F3FF" stroke="#7C3AED" stroke-width="1.6"/>
  <text x="404" y="118" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#6D28D9">ResBlock 1</text>
  <text x="404" y="136" text-anchor="middle" font-family="SF Mono,monospace" font-size="9.5" fill="#475569">256→256→256</text>
  <text x="404" y="154" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" font-weight="600" fill="#7C3AED">ReLU(x + F(x))</text>
  <path d="M 364 80 Q 404 54 444 80" fill="none" stroke="#7C3AED" stroke-width="1.4" stroke-dasharray="3 2" marker-end="url(#arr-bn)"/>
  <text x="404" y="61" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9" fill="#6D28D9">skip</text>

  <line x1="454" y1="138" x2="478" y2="138" stroke="#475569" stroke-width="1.8" marker-end="url(#arr-bn)"/>
  <rect x="482" y="80" width="100" height="114" rx="9" fill="#F5F3FF" stroke="#7C3AED" stroke-width="1.6"/>
  <text x="532" y="118" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#6D28D9">ResBlock 2</text>
  <text x="532" y="136" text-anchor="middle" font-family="SF Mono,monospace" font-size="9.5" fill="#475569">256→256→256</text>
  <text x="532" y="154" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" font-weight="600" fill="#7C3AED">ReLU(x + F(x))</text>
  <path d="M 492 80 Q 532 54 572 80" fill="none" stroke="#7C3AED" stroke-width="1.4" stroke-dasharray="3 2" marker-end="url(#arr-bn)"/>
  <text x="532" y="61" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9" fill="#6D28D9">skip</text>

  <line x1="582" y1="112" x2="618" y2="73" stroke="#D97706" stroke-width="1.8" marker-end="url(#arr-bn)"/>
  <line x1="582" y1="138" x2="618" y2="138" stroke="#059669" stroke-width="1.8" marker-end="url(#arr-bn)"/>
  <line x1="582" y1="164" x2="618" y2="203" stroke="#BE123C" stroke-width="1.8" marker-end="url(#arr-bn)"/>

  <rect x="622" y="42" width="178" height="58" rx="9" fill="#FFFBEB" stroke="#D97706" stroke-width="1.6"/>
  <text x="711" y="64" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#B45309">Policy Head</text>
  <text x="711" y="80" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" fill="#78350F">Masked softmax over legal moves</text>
  <text x="711" y="92" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#92400E">Blended 70% NN + 30% prior</text>

  <rect x="622" y="109" width="178" height="58" rx="9" fill="#ECFDF5" stroke="#059669" stroke-width="1.6"/>
  <text x="711" y="131" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#065F46">4-Player Value Head</text>
  <text x="711" y="147" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" fill="#047857">Rotated → absolute [P1..P4] win %</text>
  <text x="711" y="159" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#065F46">Blended 75% NN + 25% eval.rs</text>

  <rect x="622" y="176" width="178" height="58" rx="9" fill="#FFF1F2" stroke="#BE123C" stroke-width="1.6"/>
  <text x="711" y="198" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#BE123C">Deep CFR Regret Head</text>
  <text x="711" y="214" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" fill="#9F1239">Predicts counterfactual advantage</text>
  <text x="711" y="226" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#9F1239">ReLU(r) → RM+ GTO alignment</text>
</svg>
"""


# Base-only Pipeline Diagram (zero expansion boxes, zero header overlap!)
def fig_base_pipeline() -> str:
    return """
<svg viewBox="0 0 820 222" xmlns="http://www.w3.org/2000/svg" class="diagram-svg">
  <defs>
    <marker id="arr-bp" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M 0 1 L 10 5 L 0 9 z" fill="#0284C7"/></marker>
    <marker id="arr-bg" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M 0 1 L 10 5 L 0 9 z" fill="#059669"/></marker>
  </defs>
  <rect x="6" y="6" width="808" height="210" rx="12" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.3"/>
  <text x="24" y="27" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#0369A1" letter-spacing="0.6">HOW ONE TURN IS SOLVED IN ~10 MILLISECONDS (CLASSIC 4-PLAYER BASE SPLENDOR)</text>

  <!-- Step 1: Board State -->
  <rect x="20" y="76" width="150" height="84" rx="10" fill="#FFFBEB" stroke="#D97706" stroke-width="1.6"/>
  <text x="95" y="98" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#B45309">1. Legal Moves</text>
  <text x="95" y="116" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">12 face-up cards, 5 Nobles,</text>
  <text x="95" y="130" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#334155">gem bank &amp; reserves</text>
  <text x="95" y="148" text-anchor="middle" font-family="SF Mono,monospace" font-size="9" fill="#92400E">~20–38 legal actions</text>

  <!-- Gate Check -->
  <line x1="170" y1="118" x2="196" y2="118" stroke="#0284C7" stroke-width="2" marker-end="url(#arr-bp)"/>
  <polygon points="246,74 296,118 246,162 196,118" fill="#FFFFFF" stroke="#0284C7" stroke-width="1.8"/>
  <text x="246" y="114" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" font-weight="800" fill="#0369A1">Anyone</text>
  <text x="246" y="128" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="10" font-weight="800" fill="#0369A1">≥ 13 VP?</text>

  <!-- Top path: YES -> Exact Max^n -->
  <path d="M 246 74 L 246 65 L 330 65" fill="none" stroke="#059669" stroke-width="1.8" marker-end="url(#arr-bg)"/>
  <text x="284" y="57" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" font-weight="800" fill="#047857">YES (Endgame)</text>
  <rect x="334" y="42" width="268" height="58" rx="9" fill="#ECFDF5" stroke="#059669" stroke-width="1.6"/>
  <text x="468" y="64" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11.5" font-weight="800" fill="#065F46">Exact / PIMC-Maxⁿ Endgame Solver</text>
  <text x="468" y="81" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#047857">Depth 4–5 · Shallow upper-bound pruning · Forced wins!</text>

  <!-- Bottom path: NO -> SO-ISMCTS -> 4p DCFR -->
  <path d="M 246 162 L 246 172 L 330 172" fill="none" stroke="#0284C7" stroke-width="1.8" marker-end="url(#arr-bp)"/>
  <text x="285" y="188" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" font-weight="800" fill="#0369A1">NO (Open/Mid)</text>

  <rect x="334" y="136" width="124" height="64" rx="9" fill="#EFF6FF" stroke="#3B82F6" stroke-width="1.6"/>
  <text x="396" y="157" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#1D4ED8">4-Thread ISMCTS</text>
  <text x="396" y="173" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.2" fill="#1E40AF">1,600 sims · PUCT</text>
  <text x="396" y="187" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.2" fill="#1E40AF">4-color win vectors</text>

  <line x1="458" y1="168" x2="478" y2="168" stroke="#0284C7" stroke-width="1.8" marker-end="url(#arr-bp)"/>

  <rect x="482" y="136" width="120" height="64" rx="9" fill="#FFF1F2" stroke="#F43F5E" stroke-width="1.6"/>
  <text x="542" y="157" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#BE123C">4p DCFR / RM+</text>
  <text x="542" y="173" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.2" fill="#9F1239">400 iters + QRE</text>
  <text x="542" y="187" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.2" fill="#9F1239">Mixed GTO freqs</text>

  <!-- Merge to Output -->
  <path d="M 602 71 L 626 71 L 626 118 L 642 118" fill="none" stroke="#059669" stroke-width="1.8" marker-end="url(#arr-bg)"/>
  <path d="M 602 168 L 626 168 L 626 118 L 642 118" fill="none" stroke="#0284C7" stroke-width="1.8" marker-end="url(#arr-bp)"/>

  <rect x="646" y="76" width="154" height="84" rx="10" fill="#0F172A"/>
  <text x="723" y="98" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="11" font-weight="800" fill="#F4D03F">GTO Coach Output</text>
  <text x="723" y="117" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#E2E8F0">• Mixed GTO % &amp; EV</text>
  <text x="723" y="132" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#E2E8F0">• 4p Equity &amp; ε-Nash</text>
  <text x="723" y="147" text-anchor="middle" font-family="-apple-system,sans-serif" font-size="9.5" fill="#E2E8F0">• Plain-English Why</text>
</svg>
"""


def build_html() -> str:
    # Strictly Base Splendor physical cards & tokens (ZERO expansion cards!)
    c_t3 = img_uri("dev/85.jpg")
    c_t2 = img_uri("dev/53.jpg")
    c_t1 = img_uri("dev/0.jpg")
    c_noble = img_uri("nobles/0.jpg")
    tok_imgs = {k: img_uri(f"tokens/{k}.jpg") for k in ["white", "blue", "green", "red", "black", "gold"]}

    eq_simplex = eq_block(
        r"\Delta^3 = \left\{\, (v_1, v_2, v_3, v_4) \in \mathbb{R}_{\geq 0}^4 \;\mid\; \sum_{i=1}^{4} v_i = 1 \,\right\}",
        "Eq. (2.1) — The 4-Player Win-Probability Simplex (all 4 win shares are non-negative and sum to 100%)",
        height_px=54,
    )
    eq_nash = eq_block(
        r"\forall\, p \in \{1,2,3,4\},\quad \max_{a \in A_p(I_p)} u_p(a, \sigma_{-p}) - u_p(\sigma_p, \sigma_{-p}) \leq \varepsilon",
        "Eq. (2.2) — 4-Player ε-Nash Equilibrium (no player can gain more than ε win rate by switching moves alone)",
        height_px=46,
    )
    eq_det = eq_block(
        r"w \;\sim\; P(\mathrm{World} \mid I_p), \qquad \mathcal{O}_p(w) = \mathcal{O}_p(s_{\mathrm{true}})",
        "Eq. (3.1) — Consistent Determinization (each sampled world w matches everything player p can legally observe)",
        height_px=42,
    )
    eq_softmax = eq_block(
        r"v_p(s) = \frac{\exp(S_p / T)}{\sum_{j=1}^{4} \exp(S_j / T)}, \qquad T = 3.5\;\mathrm{(final\;rd)}\;\;\mathrm{or}\;\;\mathrm{clamp}(9.5 - 0.35\,\max_j \mathrm{VP}_j,\; 4.2,\; 9.5)",
        "Eq. (4.1) — Adaptive-Temperature Softmax converting raw strategic scores into 4 win probabilities",
        height_px=54,
    )
    eq_puct = eq_block(
        r"a^* = \arg\max_{a \in A(w)} \left[\, Q_p(s,a) \;+\; c_{\mathrm{puct}} \cdot P(s,a) \cdot \alpha_{\mathrm{avail}}(s,a) \cdot \frac{\sqrt{N_{\mathrm{avail}}(s) + 1}}{1 + N(s,a)} \,\right]",
        "Eq. (5.1) — 4-Color SO-ISMCTS PUCT Rule (balances proven win rate Q_p against prior-weighted curiosity)",
        height_px=58,
    )
    eq_leaf = eq_block(
        r"v_{\mathrm{leaf}} = (1 - w_{\mathrm{roll}}) \cdot v_{\mathrm{static}} \;+\; w_{\mathrm{roll}} \cdot v_{\mathrm{rollout}}, \qquad v_{\mathrm{static}} = 0.75\,v_{\mathrm{NN}} + 0.25\,v_{\mathrm{heur}}",
        "Eq. (5.2) — Hybrid Leaf Evaluation (static score blended with policy-guided rollout)",
        height_px=42,
    )
    eq_dcfr = eq_block(
        r"R_t^+(a) = \max\!\left(0,\; \frac{t^{1.5}}{t^{1.5}+1}\, R_{t-1}^+(a) + u_p(a, \sigma_{-p}^t) - u_p(\sigma^t)\right), \quad \sigma_p^{t+1}(a) = \frac{R_t^+(a)}{\sum_{b} R_t^+(b)}",
        "Eq. (6.1) — Discounted Regret-Matching+ Update (DCFR α=1.5, β=0, γ=2.0)",
        height_px=56,
    )
    eq_qre = eq_block(
        r"q(a) \propto \mathbf{1}[\Delta\mathrm{EV}(a) \leq 0.025]\cdot \exp\!\left(-\frac{\Delta\mathrm{EV}(a)}{\tau}\right), \quad \sigma_{\mathrm{GTO}}(a) = 0.55\,\bar{\sigma}_{\mathrm{DCFR}}(a) + 0.45\,q(a)",
        "Eq. (6.2) — Quantal-Regularized Equilibrium Blending (τ = 0.0055, moves losing > 2.5% EV pruned to 0%)",
        height_px=54,
    )
    eq_maxn = eq_block(
        r"\mathrm{Max}^n(s) = \arg\max_{a \in A(s)}^{\;\mathrm{coord}\;p} \;\mathrm{Max}^n(T(s,a)), \qquad \sum_{i=1}^{4} u_i = 1 \;\Longrightarrow\; u_p(a) \geq B \;\mathrm{prunes\;siblings}",
        "Eq. (7.1) — Multi-Player Maxⁿ Recurrence & Shallow Upper-Bound Pruning Cutoff",
        height_px=54,
    )
    eq_resblock = eq_block(
        r"h = \mathrm{ReLU}(W_1 x + b_1), \qquad y = \mathrm{ReLU}\!\left(x + W_2 h + b_2\right), \qquad \mathrm{ReLU}(z) = \max(0, z)",
        "Eq. (8.1) — One Residual Block (identical math in PyTorch training and pure-Rust inference)",
        height_px=44,
    )
    eq_loss_rl = eq_block(
        r"\mathcal{L}_{\mathrm{RL}} = \tilde{w}_g \left[\,-\sum_{a} \pi_a \log \hat{p}_a \;+\; 1.5\left(-\sum_{i=1}^{4} z_i \log \hat{v}_i\right) \;+\; 0.5\,\mathrm{SmoothL1}(r_{\mathrm{CFR}}, \hat{r})\,\right]",
        "Eq. (8.2) — Self-Play Multi-Task Residual Network Loss (Policy CE + 1.5·Value CE + 0.5·Regret SmoothL1)",
        height_px=56,
    )
    eq_loss_dcfr = eq_block(
        r"\mathcal{L}_{\mathrm{DCFR}} = \tilde{w}_g \left[\,2.0\,\mathrm{SmoothL1}(r, \hat{r}) \;+\; 1.5\,\mathrm{MSE}\!\left(\frac{\mathrm{ReLU}(\hat{r})}{\sum \mathrm{ReLU}(\hat{r})},\; \pi\right) \;+\; \mathrm{CE}(\pi, \hat{p}) \;+\; \mathrm{CE}(z_4, \hat{v})\,\right]",
        "Eq. (8.3) — Deep CFR Regret & RM+ Strategy Alignment Loss",
        height_px=56,
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>How the 4-Player Base Splendor GTO Solver Works — Complete Guide</title>
<style>
  @page {{
    size: letter;
    margin: 0.66in 0.68in 0.70in 0.68in;
    @top-left {{
      content: "4-PLAYER BASE SPLENDOR GTO SOLVER · COMPLETE EXPLAINER";
      font-family: -apple-system, Helvetica, Arial, sans-serif;
      font-size: 7.4pt;
      font-weight: 700;
      letter-spacing: 0.75pt;
      color: #64748B;
    }}
    @top-right {{
      content: "CLASSIC 4P BASE GAME · ZERO EXPANSION CLUTTER";
      font-family: -apple-system, Helvetica, Arial, sans-serif;
      font-size: 7.3pt;
      font-weight: 600;
      letter-spacing: 0.5pt;
      color: #94A3B8;
    }}
    @bottom-left {{
      content: "Splendor GTO Studio — Rust SO-ISMCTS × 4p DCFR/RM+ × Exact Maxⁿ × PyTorch RL";
      font-family: -apple-system, Helvetica, Arial, sans-serif;
      font-size: 7.4pt;
      color: #94A3B8;
    }}
    @bottom-right {{
      content: "Page " counter(page) " of " counter(pages);
      font-family: -apple-system, Helvetica, Arial, sans-serif;
      font-size: 8pt;
      font-weight: 700;
      color: #334155;
    }}
  }}
  @page :first {{
    margin: 0.54in 0.64in 0.54in 0.64in;
    @top-left {{ content: none; }}
    @top-right {{ content: none; }}
    @bottom-left {{ content: none; }}
    @bottom-right {{ content: none; }}
  }}

  * {{ box-sizing: border-box; }}
  body {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 10pt;
    line-height: 1.52;
    color: #0F172A;
    margin: 0;
    padding: 0;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}

  .cover {{
    page-break-after: always;
    display: flex;
    flex-direction: column;
    min-height: 9.75in;
  }}
  .cover-top {{
    border-top: 5px solid #0F172A;
    padding-top: 15px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 8.3pt;
    font-weight: 800;
    letter-spacing: 1.3pt;
    color: #0369A1;
    text-transform: uppercase;
  }}
  .cover-hero {{ margin-top: 20px; }}
  .cover-title {{
    font-family: Georgia, serif;
    font-size: 28.5pt;
    font-weight: 700;
    line-height: 1.12;
    color: #0F172A;
    margin: 0 0 11px 0;
    letter-spacing: -0.35pt;
    border: none;
    padding: 0;
  }}
  .cover-title span {{ color: #B45309; }}
  .cover-sub {{
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 10.9pt;
    line-height: 1.48;
    color: #475569;
    margin: 0 0 18px 0;
  }}
  .card-strip {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 15px;
    background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
    padding: 18px 20px;
    border-radius: 12px;
    border: 1px solid #334155;
    margin-bottom: 18px;
  }}
  .card-strip img.dev {{
    height: 116px;
    border-radius: 6px;
    border: 2px solid #F4D03F;
    box-shadow: 0 6px 18px rgba(0,0,0,0.45);
  }}
  .card-strip img.t2 {{
    height: 116px;
    border-radius: 6px;
    border: 2px solid #38BDF8;
    box-shadow: 0 6px 18px rgba(0,0,0,0.45);
  }}
  .card-strip img.t1 {{
    height: 116px;
    border-radius: 6px;
    border: 2px solid #34D399;
    box-shadow: 0 6px 18px rgba(0,0,0,0.45);
  }}
  .card-strip img.noble {{
    height: 98px;
    border-radius: 6px;
    border: 2px solid #F4D03F;
    box-shadow: 0 6px 18px rgba(0,0,0,0.45);
  }}
  .token-row {{
    display: flex;
    flex-direction: column;
    gap: 6px;
    align-items: center;
  }}
  .token-row img {{
    width: 24px;
    height: 24px;
    border-radius: 50%;
    border: 1.5px solid rgba(255,255,255,0.65);
  }}

  .metric-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 9px;
    margin-bottom: 18px;
  }}
  .metric {{
    background: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-top: 3px solid #0284C7;
    border-radius: 8px;
    padding: 9px 10px;
    font-family: -apple-system, Helvetica, sans-serif;
  }}
  .metric.gold {{ border-top-color: #D97706; }}
  .metric.green {{ border-top-color: #059669; }}
  .metric.purple {{ border-top-color: #7C3AED; }}
  .metric-val {{
    font-size: 13.5pt;
    font-weight: 800;
    color: #0F172A;
    line-height: 1.15;
  }}
  .metric-lbl {{
    font-size: 7.9pt;
    color: #475569;
    margin-top: 3px;
    line-height: 1.25;
  }}

  .toc-box {{
    background: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
    padding: 14px 17px;
    margin-top: auto;
  }}
  .toc-title {{
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 8.8pt;
    font-weight: 800;
    letter-spacing: 1pt;
    color: #0369A1;
    text-transform: uppercase;
    margin-bottom: 10px;
    border-bottom: 1px solid #E2E8F0;
    padding-bottom: 5px;
  }}
  .toc-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6.5px 18px;
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 8.5pt;
  }}
  .toc-item {{
    display: flex;
    gap: 7px;
    align-items: baseline;
    color: #1E293B;
  }}
  .toc-num {{
    font-weight: 800;
    color: #B45309;
    min-width: 22px;
    font-family: "SF Mono", Menlo, monospace;
    font-size: 8pt;
  }}
  .toc-desc {{
    color: #64748B;
    font-size: 7.6pt;
    display: block;
    margin-top: 1px;
  }}
  .promise-bar {{
    margin-top: 10px;
    padding-top: 8px;
    border-top: 1px dashed #CBD5E1;
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 8.2pt;
    color: #334155;
  }}

  .chapter-block {{ margin-top: 20px; padding-top: 2px; }}
  .chap-kicker {{
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 8.2pt;
    font-weight: 800;
    letter-spacing: 1.1pt;
    text-transform: uppercase;
    color: #0369A1;
    margin-bottom: 2px;
    page-break-after: avoid;
    break-after: avoid;
  }}
  h1 {{
    font-family: Georgia, serif;
    font-size: 17.5pt;
    font-weight: 700;
    color: #0F172A;
    margin: 0 0 9px 0;
    padding-bottom: 5px;
    border-bottom: 2px solid #D97706;
    line-height: 1.2;
    page-break-after: avoid;
    break-after: avoid;
  }}
  h2 {{
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 11.2pt;
    font-weight: 800;
    color: #0F172A;
    margin: 13px 0 5px 0;
    page-break-after: avoid;
    break-after: avoid;
  }}
  h3 {{
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 9.8pt;
    font-weight: 700;
    color: #0369A1;
    margin: 10px 0 3.5px 0;
    page-break-after: avoid;
    break-after: avoid;
  }}
  p {{ margin: 0 0 7.5px 0; }}
  ul, ol {{ margin: 3px 0 8px 0; padding-left: 19px; }}
  li {{ margin-bottom: 3.5px; }}
  code {{
    font-family: "SF Mono", Menlo, Monaco, monospace;
    font-size: 8.3pt;
    background: #F1F5F9;
    color: #0F172A;
    padding: 1px 4px;
    border-radius: 3px;
    border: 0.5px solid #CBD5E1;
  }}

  .eq-box {{
    background: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-left: 4px solid #0284C7;
    border-radius: 8px;
    padding: 9px 13px 7px 13px;
    margin: 8px 0 10px 0;
    text-align: center;
    break-inside: avoid;
  }}
  .eq-math {{
    display: flex;
    justify-content: center;
    align-items: center;
    overflow: hidden;
  }}
  .eq-label {{
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 7.8pt;
    font-weight: 600;
    color: #64748B;
    margin-top: 4px;
  }}

  .figure {{ margin: 9px 0 11px 0; break-inside: avoid; }}
  .diagram-svg {{ width: 100%; height: auto; display: block; }}
  .fig-cap {{
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 8.1pt;
    color: #475569;
    margin-top: 4px;
    line-height: 1.34;
  }}
  .fig-cap strong {{ color: #0F172A; }}

  .callout {{
    border-radius: 8px;
    padding: 9px 12px;
    margin: 8px 0 10px 0;
    font-size: 9.4pt;
    break-inside: avoid;
  }}
  .callout.intuition {{ background: #FFFBEB; border: 1px solid #FDE68A; border-left: 4px solid #D97706; }}
  .callout.insight {{ background: #ECFDF5; border: 1px solid #A7F3D0; border-left: 4px solid #059669; }}
  .callout.warning {{ background: #FFF1F2; border: 1px solid #FECDD3; border-left: 4px solid #BE123C; }}
  .callout.tech {{ background: #F0F9FF; border: 1px solid #BAE6FD; border-left: 4px solid #0284C7; }}
  .callout.worked {{
    background: #FFFFFF;
    border: 1.4px solid #7C3AED;
    border-left: 5px solid #6D28D9;
    box-shadow: 0 2px 6px rgba(109, 40, 217, 0.06);
  }}
  .callout-title {{
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 8.5pt;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.5pt;
    margin-bottom: 4px;
    color: #0F172A;
  }}
  .callout.worked .callout-title {{ color: #6D28D9; }}

  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 7px 0 10px 0;
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 8.3pt;
    break-inside: avoid;
  }}
  table.allow-break {{ break-inside: auto; }}
  table.allow-break tr {{ break-inside: avoid; }}
  th {{
    background: #0F172A;
    color: #FFFFFF;
    text-align: left;
    padding: 5.5px 7px;
    font-weight: 700;
    font-size: 8pt;
    letter-spacing: 0.2pt;
  }}
  td {{
    padding: 5px 7px;
    border-bottom: 1px solid #E2E8F0;
    vertical-align: top;
    line-height: 1.33;
  }}
  tr:nth-child(even) td {{ background: #F8FAFC; }}
  .num {{ font-family: "SF Mono", Menlo, monospace; font-weight: 600; white-space: nowrap; }}

  .two-col {{
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: 10px;
    break-inside: avoid;
  }}
  .badge {{
    display: inline-block;
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 7.3pt;
    font-weight: 700;
    padding: 1.5px 6px;
    border-radius: 99px;
    background: #E0F2FE;
    color: #0369A1;
  }}
  .badge.gold {{ background: #FEF3C7; color: #B45309; }}
  .badge.red {{ background: #FFE4E6; color: #BE123C; }}
  .badge.green {{ background: #DCFCE7; color: #047857; }}
  .step-pill {{
    display: inline-block;
    font-family: -apple-system, sans-serif;
    font-size: 7.5pt;
    font-weight: 800;
    padding: 1px 6px;
    border-radius: 4px;
    background: #6D28D9;
    color: #FFFFFF;
    margin-right: 4px;
  }}
</style>
</head>
<body>

<!-- ======================================================================= -->
<!-- COVER PAGE                                                              -->
<!-- ======================================================================= -->
<section class="cover">
  <div class="cover-top">
    <span>Base Game Technical Explainer &amp; Walkthrough</span>
    <span>Classic 4-Player Splendor · GTO Studio</span>
  </div>

  <div class="cover-hero">
    <h1 class="cover-title">
      How the <span>4-Player Base Splendor</span> GTO Solver Works
    </h1>
    <p class="cover-sub">
      A focused, crystal-clear explanation of how our solver finds Game Theory Optimal (GTO) moves in
      <strong>classic 4-player Base Splendor</strong> — covering the exact 90-card rules, 4-player game theory,
      hidden-deck Information-Set MCTS, Discounted Regret-Matching+, Exact Maxⁿ endgames, and the PyTorch
      self-play neural network with <strong>5 step-by-step worked numerical examples</strong>.
    </p>
  </div>

  <div class="card-strip">
    <div class="token-row">
      <img src="{tok_imgs['white']}" alt="White" />
      <img src="{tok_imgs['blue']}" alt="Blue" />
      <img src="{tok_imgs['green']}" alt="Green" />
    </div>
    <img class="dev" src="{c_t3}" alt="Base Tier 3" />
    <img class="t2" src="{c_t2}" alt="Base Tier 2" />
    <img class="t1" src="{c_t1}" alt="Base Tier 1" />
    <img class="noble" src="{c_noble}" alt="Base Noble" />
    <div class="token-row">
      <img src="{tok_imgs['red']}" alt="Red" />
      <img src="{tok_imgs['black']}" alt="Black" />
      <img src="{tok_imgs['gold']}" alt="Gold" />
    </div>
  </div>

  <div class="metric-grid">
    <div class="metric gold">
      <div class="metric-val">90 Cards · 10 Nobles</div>
      <div class="metric-lbl">Pure classic 4-player Base Splendor (40 T1, 30 T2, 20 T3, 15 VP race)</div>
    </div>
    <div class="metric">
      <div class="metric-val">~10 ms / Turn</div>
      <div class="metric-lbl">4-thread SO-ISMCTS (1,600 sims) + 400-iter 4p DCFR/RM+ in pure Rust</div>
    </div>
    <div class="metric green">
      <div class="metric-val">5 Worked Traces</div>
      <div class="metric-lbl">Every formula calculated step-by-step with real Base Splendor numbers</div>
    </div>
    <div class="metric purple">
      <div class="metric-val">3-Head ResNet</div>
      <div class="metric-lbl">Seat-rotated PyTorch network predicting Policy, 4p Value &amp; Regrets</div>
    </div>
  </div>

  <div class="toc-box">
    <div class="toc-title">Inside This Base-Game Guide (9 Focused Chapters · Zero Expansion Clutter)</div>
    <div class="toc-grid">
      <div class="toc-item"><span class="toc-num">01</span><div><strong>Classic 4-Player Base Splendor Rules</strong><span class="toc-desc">Card anatomy, 4 turn actions, 10-token cap, all 10 Nobles &amp; pipeline</span></div></div>
      <div class="toc-item"><span class="toc-num">02</span><div><strong>Why 4-Player Breaks Classical Minimax</strong><span class="toc-desc">1D tug-of-war vs 3D simplex Δ³, kingmaking &amp; mixed ε-Nash GTO</span></div></div>
      <div class="toc-item"><span class="toc-num">03</span><div><strong>Hidden Decks &amp; Information Sets</strong><span class="toc-desc">Public 12-card market vs blind reserves, determinization &amp; fusion</span></div></div>
      <div class="toc-item"><span class="toc-num">04</span><div><strong>Evaluating Any Base Board (eval.rs)</strong><span class="toc-desc">The Gem-Hoarding fix, Softmax explained + Worked Example #1</span></div></div>
      <div class="toc-item"><span class="toc-num">05</span><div><strong>4-Color Multi-Threaded SO-ISMCTS</strong><span class="toc-desc">PUCT unpacked symbol-by-symbol + Worked 4-Sim Example #2</span></div></div>
      <div class="toc-item"><span class="toc-num">06</span><div><strong>4p Subgame DCFR, RM+ &amp; QRE Mixing</strong><span class="toc-desc">Counterfactual regret intuition + Worked 4-Iter Example #3</span></div></div>
      <div class="toc-item"><span class="toc-num">07</span><div><strong>Exact &amp; PIMC-Maxⁿ Endgame Solver</strong><span class="toc-desc">≥13 VP trigger, shallow pruning proof + Worked Proof Example #4</span></div></div>
      <div class="toc-item"><span class="toc-num">08</span><div><strong>PyTorch Neural Net &amp; Self-Play Loop</strong><span class="toc-desc">ReLU/ResBlock from zero, losses, Zero-FFI + Worked Pass #5</span></div></div>
      <div class="toc-item" style="grid-column:span 2;"><span class="toc-num">09</span><div><strong>Base Splendor Strategy Insights, ML Coach &amp; Plain-English Glossary</strong><span class="toc-desc">How to read GTO Freq / EV / ΔEV / Move Grader + A-to-Z symbol dictionary</span></div></div>
    </div>
    <div class="promise-bar">
      <strong>Focused edition:</strong> This guide covers <em>only</em> classic 4-player Base Splendor so you can understand the entire game-theoretic solver cleanly from start to finish without any expansion mechanics getting in the way.
    </div>
  </div>
</section>

<!-- ======================================================================= -->
<!-- CHAPTER 1: BASE SPLENDOR RULES & SOLVER PIPELINE                        -->
<!-- ======================================================================= -->
<section class="chapter-block" style="margin-top:0;">
  <div class="chap-kicker">Chapter 01 · The Base Game &amp; High-Level Pipeline</div>
  <h1>Classic 4-Player Splendor &amp; How One Turn Is Solved</h1>

  <p>
    In classic 4-player Splendor, four players race to reach <strong>15 Prestige Points (VP)</strong> by collecting gem tokens, buying development cards that grant permanent gem discounts, and attracting high-value Noble patrons.
  </p>

  <div class="figure">
    {fig_splendor_anatomy()}
    <div class="fig-cap">
      <strong>Figure 1.1 — Anatomy of a Base Splendor Card &amp; the Four Legal Main Actions.</strong>
      Every card you buy stays in your tableau forever, permanently discounting future cards of its gem color by 1 and counting toward Noble visits.
    </div>
  </div>

  <h2>Exact 4-Player Base Table Setup</h2>
  <ul>
    <li><strong>Gem Bank:</strong> <strong>7 tokens</strong> of each of the 5 colors — <strong>White</strong> (Diamond), <strong>Blue</strong> (Sapphire), <strong>Green</strong> (Emerald), <strong>Red</strong> (Ruby), <strong>Black</strong> (Onyx) — plus <strong>5 Gold wild tokens</strong>.</li>
    <li><strong>12-Card Market (90 Cards Total):</strong> 4 face-up cards in each of 3 rows — <strong>Tier 1</strong> (40 cards, 0–1 VP cheap engine builders), <strong>Tier 2</strong> (30 cards, 1–3 VP midgame bridges), and <strong>Tier 3</strong> (20 cards, 3–5 VP finishers). Every bought or reserved slot immediately refills from its deck.</li>
    <li><strong>10-Token Hand Cap:</strong> If you end your turn holding more than 10 tokens (gems + Gold), you discard down to 10 (the solver optimizes <em>which</em> gem to discard!).</li>
    <li><strong>Reserving (Max 3 Cards):</strong> Pulls a face-up card (public) or top deck card (hidden from opponents) into your hand and gives <strong>+1 Gold wild</strong> if any remain in the bank.</li>
    <li><strong>5 Noble Patrons (+3 VP Each):</strong> Dealt from the 10-Noble pool below. At the end of your turn, if your <em>permanent card bonuses</em> meet a Noble's requirement, it visits automatically for +3 VP (max 1 per turn).</li>
    <li><strong>End of Game &amp; Tie-Breaker:</strong> Reaching <strong>≥ 15 VP</strong> triggers the <strong>Final Round</strong> (ending after Seat 4 so everyone takes equal turns). Highest VP wins; ties break by <strong>fewest purchased cards</strong>; exact ties split win equity (<code>0.5 / 0.5</code>).</li>
  </ul>

  <table>
    <thead>
      <tr>
        <th>Noble</th><th>VP</th><th>Required Permanent Bonuses</th>
        <th>Noble</th><th>VP</th><th>Required Permanent Bonuses</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><strong>Noble #1</strong></td><td class="num">+3</td><td>4 White + 4 Blue</td><td><strong>Noble #6</strong></td><td class="num">+3</td><td>3 White + 3 Blue + 3 Black</td></tr>
      <tr><td><strong>Noble #2</strong></td><td class="num">+3</td><td>4 Blue + 4 Green</td><td><strong>Noble #7</strong></td><td class="num">+3</td><td>3 White + 3 Blue + 3 Green</td></tr>
      <tr><td><strong>Noble #3</strong></td><td class="num">+3</td><td>4 Green + 4 Red</td><td><strong>Noble #8</strong></td><td class="num">+3</td><td>3 Blue + 3 Green + 3 Red</td></tr>
      <tr><td><strong>Noble #4</strong></td><td class="num">+3</td><td>4 Red + 4 Black</td><td><strong>Noble #9</strong></td><td class="num">+3</td><td>3 Green + 3 Red + 3 Black</td></tr>
      <tr><td><strong>Noble #5</strong></td><td class="num">+3</td><td>4 White + 4 Black</td><td><strong>Noble #10</strong></td><td class="num">+3</td><td>3 White + 3 Red + 3 Black</td></tr>
    </tbody>
  </table>

  <h2>The Big Picture: How Our Solver Thinks in ~10 Milliseconds</h2>
  <div class="figure">
    {fig_base_pipeline()}
    <div class="fig-cap">
      <strong>Figure 1.2 — Complete Base Splendor Solver Pipeline.</strong>
      In the opening and midgame, 4-thread SO-ISMCTS explores 1,600 determinized futures, then 4-player DCFR/RM+ refines the top moves into unexploitable mixed GTO frequencies. Once anyone reaches 13+ VP (or the Final Round), an Exact Maxⁿ Endgame Solver automatically takes over.
    </div>
  </div>
</section>

<!-- ======================================================================= -->
<!-- CHAPTER 2: WHY 4-PLAYER BREAKS MINIMAX                                  -->
<!-- ======================================================================= -->
<section class="chapter-block">
  <div class="chap-kicker">Chapter 02 · 4-Player Game Theory From Scratch</div>
  <h1>Why 4-Player Splendor Breaks Classical Minimax</h1>

  <p>
    In a <strong>2-player game</strong> like chess or heads-up poker, every +10% win probability you gain is <em>literally</em> −10% for your opponent (<code>v₁ + v₂ = 1</code>).
    Every board position sits on a simple 1-dimensional tug-of-war line. Hurting your opponent is mathematically identical to helping yourself, so classic 2-player engines use <strong>Minimax</strong>.
  </p>
  <p>
    With <strong>4 players</strong>, every board position has <strong>four</strong> win probabilities <code>(v₁, v₂, v₃, v₄)</code> that are non-negative and sum to 100%. Geometrically, that space is no longer a line — it is a 3D pyramid called the <strong>probability simplex</strong> <code>Δ³</code>:
  </p>

  {eq_simplex}

  <div class="figure">
    {fig_simplex_comparison()}
    <div class="fig-cap">
      <strong>Figure 2.1 — The Kingmaking Paradox.</strong>
      In 2-player games (left), pushing against P2 always pulls the state toward P1. Inside the 4-player tetrahedron (right), spending a turn to hate-draft P2's card knocks P2 from 46% down to 16% — yet P1's own win chance actually <em>drops</em> (24% → 22%) while P3 surges to 49%!
    </div>
  </div>

  <h2>What "Mixed GTO" &amp; ε-Nash Equilibrium Mean in Plain English</h2>
  <p>
    Think of <strong>Rock-Paper-Scissors</strong>. Always throwing Rock is predictable and exploitable; throwing ⅓ each is unexploitable.
    Base Splendor has the exact same dynamic on Turn 1: taking <em>White + Red + Black</em> might yield 26.6% win rate while taking <em>Blue + Red + Black</em> yields 26.1%. Always taking one combo lets sharp opponents predict your targets and starve those gems.
    A <strong>4-player ε-Nash Equilibrium (GTO)</strong> assigns a probability mix <code>σ = (σ₁, σ₂, σ₃, σ₄)</code> to all four seats so that <em>no player can gain more than a tiny sliver <code>ε</code> (e.g. 0.1%) by switching to any other move</em>:
  </p>

  {eq_nash}

  <div class="callout intuition">
    <div class="callout-title">Unpacking Every Symbol in Eq. (2.2)</div>
    <ul style="margin-bottom:0;">
      <li><code>∀ p ∈ {{1,2,3,4}}</code>: "for every single player 1, 2, 3, and 4 at the table."</li>
      <li><code>A_p(I_p)</code>: all legal moves available to player <code>p</code> given what they can legally see (<code>I_p</code>).</li>
      <li><code>u_p(a, σ_-p)</code>: player <code>p</code>'s win probability if they switch to move <code>a</code> while the other 3 seats keep playing their equilibrium strategies <code>σ_-p</code>.</li>
      <li><strong>Bottom line:</strong> When one move clearly dominates (like buying a 4-VP card), GTO plays it <strong>100% pure</strong>. When two lines are nearly tied, GTO <strong>mixes across them</strong> so nobody can exploit you!</li>
    </ul>
  </div>
</section>

<!-- ======================================================================= -->
<!-- CHAPTER 3: HIDDEN INFORMATION & DETERMINIZATION                         -->
<!-- ======================================================================= -->
<section class="chapter-block">
  <div class="chap-kicker">Chapter 03 · Hidden Cards Without Cheating</div>
  <h1>Information Sets, Determinization &amp; Strategy Fusion</h1>

  <p>
    Even though the 12 market cards, 5 Nobles, bank tokens, and purchased tableaus are completely visible, Base Splendor still has <strong>hidden information</strong>:
    (1) the shuffled order of cards remaining in the Tier 1, Tier 2, and Tier 3 decks, and
    (2) any <strong>blind top-deck reserved cards</strong> held face-down by opponents.
    All hidden deals that look <em>identical</em> to active player <code>p</code> form one <strong>Information Set</strong> <code>I_p</code>.
  </p>

  {eq_det}

  <div class="figure">
    {fig_base_determinization()}
    <div class="fig-cap">
      <strong>Figure 3.1 — Card-Conserving Determinization (<code>determinize_for_player</code>).</strong>
      All 12 face-up market cards, your own hand, and opponents' face-up reserves stay locked. Before each simulation, Rust pools ONLY the unknown cards of each tier (remaining deck + opponents' blind reserves from that tier), Fisher-Yates shuffles them, and deals consistent parallel worlds <code>w₁, w₂, w₃</code>.
    </div>
  </div>

  <div class="two-col">
    <div class="callout warning">
      <div class="callout-title">Why Naive Determinization Fails ("Strategy Fusion")</div>
      <p style="margin-bottom:0;">
        If you solve World <code>w₁</code> (where P2's hidden reserve is a 5-VP bomb) and World <code>w₂</code> (where it's a 0-VP card) in <em>separate</em> trees, the solver cheats by assuming you can block in <code>w₁</code> and ignore in <code>w₂</code> — even though you can't see inside P2's hand!
      </p>
    </div>
    <div class="callout insight">
      <div class="callout-title">How SO-ISMCTS Solves It</div>
      <p style="margin-bottom:0;">
        <strong>Single-Observer Information-Set MCTS</strong> grows <strong>one shared tree</strong> across all 400 shuffled worlds inside a worker thread. Every decision node represents an <em>information set</em>, forcing one unified move that wins most often across all consistent hidden deals.
      </p>
    </div>
  </div>
</section>

<!-- ======================================================================= -->
<!-- CHAPTER 4: BOARD EVALUATION ECONOMICS (EVAL.RS)                         -->
<!-- ======================================================================= -->
<section class="chapter-block">
  <div class="chap-kicker">Chapter 04 · Scoring Any Base Board (eval.rs)</div>
  <h1>Board Evaluation Economics &amp; Softmax Explained</h1>

  <p>
    During midgame search (say Round 11, long before anyone hits 15 VP), the solver needs an ultra-fast way to score any board into four win probabilities <code>[v₁, v₂, v₃, v₄]</code>. It first computes a raw strength score <code>S_p</code> for each seat using calibrated Base Splendor economics:
  </p>

  <div class="callout warning">
    <div class="callout-title">Real Engineering Story: The "Gem-Hoarding Trap" (0% → 83.3% Arena Win Rate)</div>
    <p style="margin-bottom:0;">
      Our first prototype valued each gem token at <code>0.62</code> plus a generous "readiness" bonus. Spending 4 gems (<code>2.48</code> value) to buy a 0-VP Tier 1 card actually <em>lowered</em> the score — so the early bot hoarded 10 gems and lost every match!
      Enforcing Splendor's core economic law — <strong>permanent bonuses (<code>2.65</code> early) and VP (<code>4.4+</code>) strictly outweigh temporary gems (<code>0.34</code>, tapering to <code>0.18</code> above 6)</strong> — immediately lifted the solver to an <strong>83.3% 4-player Arena win rate</strong> (vs 25% 4p parity).
    </p>
  </div>

  <table>
    <thead>
      <tr>
        <th style="width:24%;">Base Splendor Factor</th>
        <th style="width:33%;">Exact Formula in <code>eval.rs</code></th>
        <th style="width:43%;">Why It Wins Base Splendor</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><strong>Prestige Points (VP)</strong></td><td class="num">4.4·VP + 0.9·(VP−9)² [VP≥10]<br/>+ 42 + 5·(VP−15) [VP≥15]</td><td>Dominates all temporary resources; quadratic surge past 10 VP triggers the endgame sprint to 15.</td></tr>
      <tr><td><strong>Permanent Bonuses</strong></td><td class="num">w_eng = 2.65 − 0.85·(rd/22)<br/>× eff_b × (0.85 + 0.12·demand)</td><td>High early (<code>2.65</code>), tapering late (<code>1.80</code>). Diminishes past 5 of one color (<code>0.45×</code>); boosted for colors needed by live Nobles &amp; Tier 2/3 cards.</td></tr>
      <tr><td><strong>Gems &amp; Gold Wilds</strong></td><td class="num">≤6 gems: 0.34/gem; &gt;6: 0.18<br/>Gold wild: 0.58</td><td>Working capital only — buying a card immediately upgrades temporary <code>0.34</code> gems into permanent <code>2.2+</code> discounts + VP!</td></tr>
      <tr><td><strong>Readiness &amp; Reserves</strong></td><td class="num">Ready: max(0.35·VP + 0.25)<br/>Res (def≤3): 0.30·VP/(1+0.5·def)</td><td>Small tie-breaker for being 0–3 tokens from a target buy (always smaller than actually buying it).</td></tr>
      <tr><td><strong>Noble Proximity</strong></td><td class="num">max((4 − dist) · 1.35) [dist ≤ 3]</td><td>Rewards assembling bonus sets within 1–3 cards of claiming a free +3 VP Noble patron.</td></tr>
      <tr><td><strong>Tie-Breaker &amp; Tempo</strong></td><td class="num">−0.12·cards [VP≥10]<br/>+0.95 active (+2.2 final rd)</td><td>Models the fewest-cards tie-breaker and the advantage of acting next or having a final-round turn left.</td></tr>
    </tbody>
  </table>

  <h2>Converting Raw Scores to Win % via Adaptive Softmax</h2>
  <p>
    <strong>Softmax</strong> turns any four scores <code>[S₁, S₂, S₃, S₄]</code> into clean probabilities summing to 100%: subtract <code>S_max</code>, divide by temperature <code>T</code>, exponentiate with <code>e^x</code>, and divide by the sum. Early in the game (<code>T = 9.5</code>), small leads stay gentle near 25% each; near 15 VP or in the Final Round (<code>T = 3.5</code>), even a small lead becomes decisive!
  </p>

  {eq_softmax}

  <div class="callout worked">
    <div class="callout-title">Worked Example #1 — Scoring a Real Round-11 Base Splendor Board</div>
    <p style="margin-bottom:5px;">
      On <strong>Round 11</strong> (<code>w_eng = 2.65 − 0.85×(11/22) = 2.225</code>, average demand <code>1.0</code>), it is <strong>P1's turn</strong>. P2 leads on the scoreboard with 9 VP vs P1's 8 VP — watch how the solver sees who is <em>truly</em> ahead:
    </p>
    <table style="margin:4px 0 6px 0;">
      <thead>
        <tr><th>Seat (Board State)</th><th>VP</th><th>Bonuses</th><th>Gems/Gold</th><th>Ready+Noble+Tempo</th><th>Raw S</th><th>exp((S−Smax)/6.35)</th><th>Win %</th></tr>
      </thead>
      <tbody>
        <tr><td><strong>P1 (Active):</strong> 8 VP, 6 bon, 5g+1G, 1 away Noble</td><td class="num">35.20</td><td class="num">13.35</td><td class="num">2.28</td><td class="num">0.95+4.05+0.95</td><td class="num">56.78</td><td class="num">e⁰ = 1.0000</td><td class="num" style="color:#047857;">39.4%</td></tr>
        <tr><td><strong>P2 (VP Lead):</strong> 9 VP, 5 bon, 4g, 2 away Noble</td><td class="num">39.60</td><td class="num">11.12</td><td class="num">1.36</td><td class="num">1.30+2.70+0.00</td><td class="num">56.09</td><td class="num">e⁻⁰·¹¹ = 0.8963</td><td class="num">35.3%</td></tr>
        <tr><td><strong>P3 (Engine):</strong> 7 VP, 7 bon, 5g+1G, 1 away Noble</td><td class="num">30.80</td><td class="num">15.58</td><td class="num">2.28</td><td class="num">0.60+4.05+0.00</td><td class="num">53.31</td><td class="num">e⁻⁰·⁵⁵ = 0.5785</td><td class="num">22.8%</td></tr>
        <tr><td><strong>P4 (Hoarder):</strong> 6 VP, 4 bon, 7g, 3 away Noble</td><td class="num">26.40</td><td class="num">8.90</td><td class="num">2.22</td><td class="num">0.25+1.35+0.00</td><td class="num">39.12</td><td class="num">e⁻²·⁷⁸ = 0.0620</td><td class="num" style="color:#BE123C;">2.4%</td></tr>
      </tbody>
    </table>
    <p style="margin-bottom:0;font-size:8.7pt;">
      <strong>Result:</strong> With <code>max_VP = 9</code>, <code>T = 9.5 − 0.35×9 = 6.35</code> and sum of exponentials = <code>2.5368</code>. Dividing yields <code>[39.4%, 35.3%, 22.8%, 2.4%]</code>. Despite trailing 8–9 in VP, <strong>P1 is actually the favorite</strong> thanks to a stronger bonus engine, active turn tempo, and being 1 card away from a +3 VP Noble!
    </p>
  </div>
</section>

<!-- ======================================================================= -->
<!-- CHAPTER 5: 4-COLOR SO-ISMCTS                                            -->
<!-- ======================================================================= -->
<section class="chapter-block">
  <div class="chap-kicker">Chapter 05 · Parallel Search Tree (is_mcts.rs)</div>
  <h1>Multi-Threaded 4-Color SO-ISMCTS Explained</h1>

  <p>
    To look many turns ahead, our Rust engine spawns <strong>4 parallel worker threads</strong> (<code>std::thread::scope</code>), running <strong>400 simulations per thread (1,600 total)</strong> in ~10 ms. Think of it as imagining 1,600 fast 4-player practice futures in your head — drilling deeply into promising moves while still checking surprising alternatives.
  </p>

  <div class="figure">
    {fig_ismcts_tree()}
    <div class="fig-cap">
      <strong>Figure 5.1 — 4-Color Vector SO-ISMCTS.</strong>
      Every edge tracks a full 4-player win total <code>[W₁, W₂, W₃, W₄]</code>. At P1's node, selection maximizes yellow (P1); at P2's node, blue (P2); at P3's node, green; at P4's node, pink.
    </div>
  </div>

  <h2>The PUCT Selection Formula — Every Symbol Unpacked</h2>
  {eq_puct}
  <ul>
    <li><code>arg max</code>: pick whichever legal action <code>a</code> produces the highest score inside the brackets.</li>
    <li><code>Q_p(s,a)</code> (<strong>Exploitation</strong>): empirical average win probability <em>specifically for active player <code>p</code></em> on edge <code>(s,a)</code> (starts at <code>0.25</code> before first visit).</li>
    <li><code>c_puct = 1.45</code>: global curiosity weight; <code>P(s,a)</code> is the initial move prior (from <code>heuristic_action_priors</code>, or a <code>70% Neural + 30% Heuristic</code> blend when a neural model is active).</li>
    <li><code>α_avail = clamp(√avail / √(N_avail + 1), 0.4, 1.0)</code>: gently damps moves that only become legal in rare deck flips so they don't distort exploration.</li>
    <li><code>√(N_avail + 1) / (1 + N(s,a))</code>: unvisited moves (<code>N = 0</code>) get a large curiosity boost; as a move is tested repeatedly, <code>1 + N</code> shrinks curiosity so proven win rate <code>Q_p</code> dominates.</li>
  </ul>

  <div class="callout worked">
    <div class="callout-title">Worked Example #2 — Tracing 4 Live SO-ISMCTS Simulations by Hand</div>
    <p style="margin-bottom:4px;">
      At P1's root, 3 legal moves have priors: <strong>A: Buy T2-3</strong> (<code>P=0.52</code>), <strong>B: Take W+R+K</strong> (<code>P=0.30</code>), and <strong>C: Reserve T3</strong> (<code>P=0.18</code>), with <code>c_puct = 1.45</code> and <code>α_avail = 1.0</code>:
    </p>
    <table style="margin:4px 0 5px 0;">
      <thead>
        <tr><th>Sim</th><th>√(N+1)</th><th>Move A (Buy T2-3)</th><th>Move B (Take W+R+K)</th><th>Move C (Reserve T3)</th><th>Chosen &amp; Backpropagated [P1..P4]</th></tr>
      </thead>
      <tbody>
        <tr><td class="num">1</td><td class="num">1.000</td><td class="num" style="color:#047857;">0.250+0.754 = 1.004 ★</td><td class="num">0.250+0.435 = 0.685</td><td class="num">0.250+0.261 = 0.511</td><td>Pick <strong>A</strong> → returns <code>[0.44, 0.24, 0.20, 0.12]</code></td></tr>
        <tr><td class="num">2</td><td class="num">1.414</td><td class="num" style="color:#047857;">0.440+0.533 = 0.973 ★</td><td class="num">0.250+0.615 = 0.865</td><td class="num">0.250+0.369 = 0.619</td><td>Pick <strong>A</strong> → returns <code>[0.31, 0.32, 0.23, 0.14]</code> (Q_A→0.375)</td></tr>
        <tr><td class="num">3</td><td class="num">1.732</td><td class="num">0.375+0.435 = 0.810</td><td class="num" style="color:#047857;">0.250+0.753 = 1.003 ★</td><td class="num">0.250+0.452 = 0.702</td><td>Pick <strong>B</strong>! (A's bonus shrank) → <code>[0.26, 0.34, 0.25, 0.15]</code></td></tr>
        <tr><td class="num">4</td><td class="num">2.000</td><td class="num" style="color:#047857;">0.375+0.503 = 0.878 ★</td><td class="num">0.260+0.435 = 0.695</td><td class="num">0.250+0.522 = 0.772</td><td>Pick <strong>A</strong> again → <code>[0.48, 0.22, 0.18, 0.12]</code> (Q_A→0.410)</td></tr>
      </tbody>
    </table>
    <p style="margin-bottom:0;font-size:8.6pt;">
      At every newly expanded leaf, the engine blends static evaluation with a fast <strong>policy-guided rollout</strong> (sampling moves proportional to sharpened priors <code>p²</code> for <code>14</code> plies heuristic / <code>8</code> plies neural), then backpropagates the 4-color win vector all the way back to the root!
    </p>
  </div>
  {eq_leaf}
</section>

<!-- ======================================================================= -->
<!-- CHAPTER 6: 4P SUBGAME DCFR / RM+ & QRE MIXING                           -->
<!-- ======================================================================= -->
<section class="chapter-block">
  <div class="chap-kicker">Chapter 06 · Unexploitable GTO Mixing (cfr.rs)</div>
  <h1>4-Player DCFR, Regret-Matching+ &amp; QRE Blending</h1>

  <p>
    Tree search alone puts nearly 100% of visits on whichever single move looks 0.3% better. To compute true <strong>mixed GTO frequencies</strong>, <code>refine_with_4p_cfr()</code> builds a compact 3-ply counterplay subgame over the top <code>K ≤ 8</code> IS-MCTS moves (expanding Opponent +1's top 3 replies and Opponent +2's top 2 replies; leaves blend <strong>65%</strong> deep IS-MCTS Q-anchor + <strong>35%</strong> immediate counterplay score) and runs <strong>400 iterations of Discounted Regret-Matching+ (DCFR)</strong>.
  </p>

  <h2>Plain-English Regret-Matching+ &amp; QRE</h2>
  <p>
    After each simulated iteration, every seat checks: <em>"How much extra win % would Move <code>a</code> have earned compared to my current mix <code>σᵗ</code>?"</em> That difference is <strong>instantaneous regret</strong>.
    <strong>Regret-Matching+</strong> floors cumulative regrets at zero (<code>max(0, ·)</code>) and plays each move in proportion to its positive regret.
    <strong>DCFR(1.5, 0, 2.0)</strong> applies gentle discounting <code>t^1.5/(t^1.5+1)</code> and quadratic strategy averaging <code>(t/(t+1))²</code>, then blends <strong>55% DCFR + 45% QRE</strong> (<code>τ = 0.0055</code>, strictly zeroing any move losing &gt; <code>2.5%</code> EV):
  </p>

  {eq_dcfr}

  <div class="figure">
    {fig_dcfr_convergence()}
    <div class="fig-cap">
      <strong>Figure 6.1 — 4-Player DCFR Convergence &amp; QRE Regularization.</strong>
      Over 400 iterations, cumulative regrets crush inferior moves to 0% while balancing close opening lines.
    </div>
  </div>

  {eq_qre}

  <div class="callout worked">
    <div class="callout-title">Worked Example #3 — Tracing 4 DCFR Iterations + Final QRE GTO Mix</div>
    <p style="margin-bottom:4px;">
      On Turn 1 of Base Splendor, suppose 3 candidate moves have counterplay-adjusted win EVs: <strong>Take W+R+K</strong> (<code>26.6%</code>), <strong>Take U+R+K</strong> (<code>26.1%</code>, only 0.5% behind), and <strong>Reserve T3</strong> (<code>23.8%</code>, 2.8% behind):
    </p>
    <table style="margin:4px 0 5px 0;">
      <thead>
        <tr><th>Iter</th><th>Current Mix σᵗ</th><th>u(σᵗ)</th><th>Inst. Regrets</th><th>Discounted R⁺ (floor 0)</th><th>Quad-Weighted Avg σ̄</th></tr>
      </thead>
      <tbody>
        <tr><td class="num">t=1</td><td class="num">[33.3, 33.3, 33.3]%</td><td class="num">25.50%</td><td class="num">[+1.10, +0.60, −1.70]%</td><td class="num">[1.10, 0.60, 0.00]%</td><td class="num">[33.3, 33.3, 33.3]%</td></tr>
        <tr><td class="num">t=2</td><td class="num">[64.7, 35.3,  0.0]%</td><td class="num">26.42%</td><td class="num">[+0.18, −0.32, −2.62]%</td><td class="num">[0.99, 0.12, 0.00]%</td><td class="num">[53.4, 34.6, 12.0]%</td></tr>
        <tr><td class="num">t=3</td><td class="num">[89.2, 10.8,  0.0]%</td><td class="num">26.55%</td><td class="num">[+0.05, −0.45, −2.75]%</td><td class="num">[0.88, 0.00, 0.00]%</td><td class="num">[69.4, 23.9,  6.6]%</td></tr>
        <tr><td class="num">t=4</td><td class="num">[100.,  0.0,  0.0]%</td><td class="num">26.60%</td><td class="num">[+0.00, −0.50, −2.80]%</td><td class="num">[0.79, 0.00, 0.00]%</td><td class="num">[79.7, 15.9,  4.4]%</td></tr>
      </tbody>
    </table>
    <p style="margin-bottom:0;font-size:8.6pt;">
      <strong>After 400 iters + QRE:</strong> DCFR converges to <code>[99.9%, 0.1%, 0%]</code>; QRE assigns <code>e⁰ = 1.000</code> to W+R+K, <code>e⁻⁰·⁰⁰⁵/⁰·⁰⁰⁵⁵ = 0.403</code> to U+R+K, and <code>0</code> to Reserve T3 (gap <code>2.8% &gt; 2.5%</code>) → <code>q = [71.3%, 28.7%, 0%]</code>. Blending <code>55%/45%</code> gives final GTO frequencies <strong><code>87.0% / 13.0% / 0.0%</code></strong> with root EV <code>26.53%</code> and an <strong>ε-Nash Gap of just <code>0.07%</code></strong>!
    </p>
  </div>
</section>

<!-- ======================================================================= -->
<!-- CHAPTER 7: EXACT & PIMC-MAX^N ENDGAME SOLVER                            -->
<!-- ======================================================================= -->
<section class="chapter-block">
  <div class="chap-kicker">Chapter 07 · Exact 15-VP Endgame Solving (endgame.rs)</div>
  <h1>Exact &amp; PIMC-Maxⁿ Endgame Solver</h1>

  <p>
    The instant any player reaches <strong>≥ 13 VP</strong> (or the <strong>Final Round</strong> begins), statistical sampling can miss a sharp forced win or a Noble tie-breaker flip. The solver automatically switches to a deterministic <strong>Multi-Player Maxⁿ Endgame Solver</strong> (depth 4 pre-final round; depth 5 in the final round).
  </p>

  <p>
    In <strong>Maxⁿ</strong>, every node returns a 4-tuple of win probabilities <code>[u₁, u₂, u₃, u₄]</code>, and active player <code>p</code> picks the branch maximizing coordinate <code>u_p</code>. Because all four non-negative payoffs sum to <code>1.0</code>, we gain <strong>exact shallow upper-bound pruning</strong>: if player <code>p</code> has already secured <code>b</code>, all opponents combined cannot exceed <code>1 − b</code>, and finding a guaranteed win (<code>1.00</code>) prunes every remaining sibling immediately!
  </p>

  {eq_maxn}

  <div class="figure">
    {fig_maxn_pruning()}
    <div class="fig-cap">
      <strong>Figure 7.1 — Exact Maxⁿ Shallow Upper-Bound Pruning.</strong>
      Moves are ordered strongest-first by heuristic priors so winning buys land first, slashing 75%–90% of the remaining endgame tree immediately. Solved states cache in a transposition table keyed by <code>(infoset_hash, depth)</code>.
    </div>
  </div>

  <div class="callout worked">
    <div class="callout-title">Worked Example #4 — Final-Round Exact Maxⁿ Forced-Win Proof</div>
    <p style="margin-bottom:4px;">
      It is the <strong>Final Round</strong> with zero blind reserves remaining (<code>100% Exact!</code>). P2 just hit 15 VP (with 9 cards). P1 acts at <strong>12 VP (7 cards)</strong>, followed by P3 (11 VP) and P4 (10 VP):
    </p>
    <p style="margin-bottom:3px;"><span class="step-pill">Branch 1</span> P1 tries <code>Buy T3-1 (+3 VP)</code> → reaches <strong>15 VP with 8 cards</strong> (beating P2's 9-card tie-breaker!). P3's best reply reaches 14 VP; P4's best reply reaches 13 VP. Terminal leaf returns <code>[1.00, 0.00, 0.00, 0.00]</code>!</p>
    <p style="margin-bottom:0;"><span class="step-pill">Cutoff!</span> Back at P1's root, <code>best_val[P1] = 1.00 ≥ 0.9999</code> → <strong>immediate loop break!</strong> Maxⁿ never searches <code>Buy T2-4</code>, <code>Reserve</code>, or <code>Take Gems</code>, immediately tagging <code>Buy T3-1</code> as <strong><code>Forced Win (100% GTO)</code></strong>. (If hidden blind reserves exist, it averages Exact Maxⁿ across 4–6 consistent determinizations: <code>PIMC-Maxⁿ</code>.)</p>
  </div>
</section>

<!-- ======================================================================= -->
<!-- CHAPTER 8: PYTORCH NEURAL NETWORK & SELF-PLAY RL                        -->
<!-- ======================================================================= -->
<section class="chapter-block">
  <div class="chap-kicker">Chapter 08 · Machine Learning Brain (model.py &amp; nn_bridge.rs)</div>
  <h1>The PyTorch Neural Network, Self-Play RL &amp; Deep CFR</h1>

  <p>
    Beyond hand-tuned heuristics, our solver can also load a <strong>PyTorch Residual Neural Network</strong> trained via AlphaZero-style self-play on Apple Silicon MPS. At its core, a neural network is simply a chain of weighted averages (<code>Wx + b</code>) and "zero-out-negatives" filters (<code>ReLU(z) = max(0, z)</code>) whose weights are adjusted by calculus until its predictions match real Splendor games.
  </p>

  {eq_resblock}

  <div class="callout worked">
    <div class="callout-title">Worked Example #5 — One Tiny 2-Neuron ResBlock Forward Pass</div>
    <p style="margin-bottom:0;">
      Suppose a mini hidden state is <code>x = [1.2, 0.4]</code>.
      <strong>Step 1 (fc1 + ReLU):</strong> First linear layer computes <code>W₁x + b₁ = [0.60, −0.80]</code>; ReLU zeroes the negative entry → <code>h = [0.60, 0.00]</code>.
      <strong>Step 2 (fc2):</strong> Second layer outputs an adjustment <code>out = [−0.20, +0.50]</code>.
      <strong>Step 3 (Skip Add + ReLU):</strong> Add the original <code>x</code> back! <code>x + out = [1.00, 0.90]</code> → <code>y = [1.00, 0.90]</code>!
      Our real network runs this exact math at width <strong>256</strong> across <strong>2 ResBlocks</strong> in under 0.2 ms directly in pure Rust!
    </p>
  </div>

  <div class="figure">
    {fig_base_neural()}
    <div class="fig-cap">
      <strong>Figure 8.1 — Base Splendor 3-Head Residual Network.</strong>
      Rotating the 4 player feature blocks so relative seat <code>0</code> is ALWAYS the active player multiplies training efficiency by 4× because one shared brain plays all four seats identically!
    </div>
  </div>

  <h2>How Self-Play RL &amp; Deep CFR Train the Network</h2>
  <p>
    In each self-play generation, compiled Rust plays full 4-player games using SO-ISMCTS + DCFR, recording every board's <strong>(seat-rotated features, GTO mixed strategy <code>π</code>, CFR regrets <code>r</code>, and 4-player game outcome <code>z₄</code>)</strong>.
    PyTorch trains all three heads simultaneously using <strong>Cross-Entropy</strong> (minimized when predicted probabilities match GTO targets) and <strong>Smooth-L1</strong> (smooth regression on regrets), with linear generation weights <code>w_g = g</code> so newer stronger generations carry higher weight:
  </p>

  {eq_loss_rl}

  <p>
    A second pass (<code>train_deep_cfr.py</code>) sharpens the Regret Head so applying Regret-Matching+ (<code>ReLU(r̂) / Σ ReLU(r̂)</code>) directly reproduces the converged 4-player GTO strategy:
  </p>

  {eq_loss_dcfr}

  <p>
    Weights export to compact JSON snapshots (<code>splendor_gto_latest.json</code> and <code>splendor_deep_cfr.json</code>) that Rust's <code>nn_bridge.rs</code> hot-loads directly into memory with <strong>zero Python runtime overhead</strong>, blending <strong>70% neural policy + 30% heuristic prior</strong> in PUCT and <strong>75% neural value + 25% heuristic</strong> at leaves.
  </p>
</section>

<!-- ======================================================================= -->
<!-- CHAPTER 9: BASE SPLENDOR STRATEGY, ML COACH & GLOSSARY                  -->
<!-- ======================================================================= -->
<section class="chapter-block">
  <div class="chap-kicker">Chapter 09 · Practical Playbook &amp; Zero-Jargon Glossary</div>
  <h1>Base 4-Player Strategy Takeaways, ML Coach &amp; Glossary</h1>

  <div class="two-col">
    <div class="callout insight">
      <div class="callout-title">4 Key Base Splendor Lessons From the Solver</div>
      <ol style="margin-bottom:0;padding-left:16px;font-size:8.9pt;">
        <li><strong>Convert gems early:</strong> Permanent bonuses dominate raw gems — don't sit on 8–10 tokens waiting for a dream card while rivals buy cheap discounts.</li>
        <li><strong>Pivot to VP around 9–10 points:</strong> Once you have 5–7 bonuses, 0-VP Tier 1 cards become tempo traps; sprint for 3–5 VP Tier 2/3 cards and Nobles.</li>
        <li><strong>Beware 4-player kingmaking:</strong> Only hate-draft a leader's Tier 3 card if it boosts <em>your</em> win equity — not just Seat 3's!</li>
        <li><strong>Mind the tie-breaker:</strong> At 15–15, fewer purchased cards wins, so one 4-VP Tier 3 beats two 2-VP Tier 2s.</li>
      </ol>
    </div>
    <div class="callout tech">
      <div class="callout-title">Reading the ML Coach &amp; Move Grader</div>
      <ul style="margin-bottom:0;padding-left:16px;font-size:8.9pt;">
        <li><strong>GTO Freq:</strong> 100% = clear pure play; 70%/30% = mix to stay unexploitable.</li>
        <li><strong>EV &amp; ΔEV:</strong> Expected win % and exact win % lost vs. the #1 move.</li>
        <li><strong>ε-Nash Gap:</strong> Near <code>0.0%–0.2%</code> proves tight 4p equilibrium convergence.</li>
        <li><strong>Move Grader:</strong>
          <span class="badge green">Best ≤0.5%</span>
          <span class="badge">Good ≤1.5%</span>
          <span class="badge gold">Inacc. ≤3.5%</span>
          <span class="badge red">Blunder &gt;3.5%</span>
        </li>
      </ul>
    </div>
  </div>

  <h2>Plain-English Glossary of Every Math Symbol &amp; Term</h2>
  <table class="allow-break">
    <thead>
      <tr><th style="width:22%;">Symbol / Term</th><th style="width:78%;">Plain-English Meaning</th></tr>
    </thead>
    <tbody>
      <tr><td><strong>Δ³ (4p Simplex)</strong></td><td>The 3D tetrahedron of all valid 4-player win probability vectors <code>(v₁, v₂, v₃, v₄)</code> summing to 100%.</td></tr>
      <tr><td><strong>GTO / ε-Nash</strong></td><td>Game Theory Optimal: a strategy profile where no player can gain more than <code>ε</code> win % by deviating alone.</td></tr>
      <tr><td><strong>EV &amp; ΔEV</strong></td><td><strong>Expected Value</strong> = expected win %. <strong>ΔEV</strong> = win % lost vs. the #1 optimal move (<code>0.0%</code> = perfect).</td></tr>
      <tr><td><strong>σ / σ̄ (Sigma)</strong></td><td>A mixed probability distribution over legal moves; <code>σ̄</code> is the converged average DCFR strategy.</td></tr>
      <tr><td><strong>I_p &amp; Determinization</strong></td><td><code>I_p</code> = everything player <code>p</code> can legally see. Determinization (<code>w</code>) shuffles only unknown decks &amp; blind reserves consistently.</td></tr>
      <tr><td><strong>SO-ISMCTS &amp; PUCT</strong></td><td>Single-Observer Information-Set MCTS sharing one tree across hidden worlds, selecting moves via Exploitation (<code>Q_p</code>) + Curiosity (<code>PUCT</code>).</td></tr>
      <tr><td><strong>arg max</strong></td><td>"Argument of the maximum": return the <em>move itself</em> that achieves the highest score.</td></tr>
      <tr><td><strong>DCFR / RM+ / QRE</strong></td><td>Discounted Counterfactual Regret Minimization + zero-floor Regret-Matching+ + smooth Quantal Regularization (<code>τ = 0.0055</code>) producing mixed GTO frequencies.</td></tr>
      <tr><td><strong>Maxⁿ &amp; TT</strong></td><td>Multiplayer generalization of Minimax backing up 4-tuples with shallow pruning (<code>Σ u_i = 1</code>), cached in a Transposition Table (<code>TT</code>).</td></tr>
      <tr><td><strong>Softmax / Logits</strong></td><td>Converts raw unconstrained scores (<em>logits</em>) via <code>e^(x/T) / Σ e^(x/T)</code> into clean probabilities summing to 100%.</td></tr>
      <tr><td><strong>ReLU &amp; ResBlock</strong></td><td><code>ReLU(z) = max(0, z)</code> adds nonlinearity; a <code>ResBlock</code> adds a skip highway <code>ReLU(x + F(x))</code> for clean gradient flow.</td></tr>
      <tr><td><strong>Cross-Entropy / Smooth-L1</strong></td><td>Training losses aligning predicted policy/value probabilities (CE) and CFR regrets (Smooth-L1) with self-play GTO targets.</td></tr>
    </tbody>
  </table>
</section>

</body>
</html>
"""


def main() -> None:
    html = build_html()
    HTML_OUT.write_text(html, encoding="utf-8")
    print(f"Wrote Base-Game HTML -> {HTML_OUT} ({len(html)/1024:.1f} KB)")

    cmd = [
        CHROME_BIN,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--run-all-compositor-stages-before-draw",
        "--virtual-time-budget=3000",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_OUT}",
        HTML_OUT.as_uri(),
    ]
    subprocess.run(cmd, check=True)
    if not PDF_OUT.exists():
        raise RuntimeError(f"Expected PDF not created at {PDF_OUT}")
    print(f"Compiled Base-Game PDF -> {PDF_OUT} ({PDF_OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
