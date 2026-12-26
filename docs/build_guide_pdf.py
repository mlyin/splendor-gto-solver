"""
Builds the complete, from-first-principles, explain-everything PDF book:
    docs/Splendor_4P_GTO_Solver_Complete_Guide.pdf

Assumes zero prior game theory or ML background while still presenting every exact
equation, Rust engine constant, expansion card table, 6 worked numerical examples,
and a complete plain-English symbol & terminology glossary.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from math_and_diagrams import (
    DOCS_DIR,
    fig_dcfr_convergence,
    fig_determinization,
    fig_ismcts_tree,
    fig_maxn_pruning,
    fig_microphase_pipeline,
    fig_neural_architecture,
    fig_selfplay_loop,
    fig_simplex_comparison,
    fig_splendor_anatomy,
    fig_system_architecture,
    img_uri,
    tex_svg,
)

CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
HTML_OUT = DOCS_DIR / "Splendor_4P_GTO_Solver_Complete_Guide.html"
PDF_OUT = DOCS_DIR / "Splendor_4P_GTO_Solver_Complete_Guide.pdf"


def eq_block(latex: str, label: str = "", height_px: int = 48) -> str:
    svg = tex_svg(latex, color="#0F172A", height_px=height_px)
    lbl_html = f'<div class="eq-label">{label}</div>' if label else ""
    return f"""
    <div class="eq-box">
      <div class="eq-math">{svg}</div>
      {lbl_html}
    </div>
    """


def build_html() -> str:
    # Real physical card & token scans
    c_base_t3 = img_uri("dev/85.jpg")
    c_orient = img_uri("dev/108.jpg")
    c_city = img_uri("cities/0.jpg")
    c_noble = img_uri("nobles/0.jpg")
    c_orient_dg = img_uri("dev/95.jpg")
    c_orient_sac = img_uri("dev/110.jpg")
    tp_imgs = [img_uri(f"tp/{i}.png") for i in range(5)]
    tok_imgs = {
        k: img_uri(f"tokens/{k}.jpg")
        for k in ["white", "blue", "green", "red", "black", "gold"]
    }

    # Computer Modern vector LaTeX equations (100% matplotlib.mathtext compliant)
    eq_simplex = eq_block(
        r"\Delta^3 = \left\{\, (v_1, v_2, v_3, v_4) \in \mathbb{R}_{\geq 0}^4 \;\mid\; \sum_{i=1}^{4} v_i = 1 \,\right\}",
        "Eq. (3.1) — The 4-Player Win-Probability Simplex (all 4 win shares are non-negative and sum to 100%)",
        height_px=54,
    )
    eq_nash = eq_block(
        r"\forall\, p \in \{1,2,3,4\},\quad \max_{a \in A_p(I_p)} u_p(a, \sigma_{-p}) - u_p(\sigma_p, \sigma_{-p}) \leq \varepsilon",
        "Eq. (3.2) — 4-Player ε-Nash Equilibrium Condition (no player can gain more than ε by switching moves alone)",
        height_px=46,
    )
    eq_det = eq_block(
        r"w \;\sim\; P(\mathrm{World} \mid I_p), \qquad \mathcal{O}_p(w) = \mathcal{O}_p(s_{\mathrm{true}})",
        "Eq. (4.1) — Consistent Determinization (every sampled world w matches everything player p can legally see)",
        height_px=42,
    )
    eq_softmax = eq_block(
        r"v_p(s) = \frac{\exp(S_p / T)}{\sum_{j=1}^{4} \exp(S_j / T)}, \qquad T = 3.5\;\mathrm{(final\;rd)}\;\;\mathrm{or}\;\;\mathrm{clamp}(9.5 - 0.35\,\max_j \mathrm{VP}_j,\; 4.2,\; 9.5)",
        "Eq. (5.1) — Adaptive-Temperature Softmax converting raw strategic strength scores into 4 win probabilities",
        height_px=54,
    )
    eq_puct = eq_block(
        r"a^* = \arg\max_{a \in A(w)} \left[\, Q_p(s,a) \;+\; c_{\mathrm{puct}} \cdot P(s,a) \cdot \alpha_{\mathrm{avail}}(s,a) \cdot \frac{\sqrt{N_{\mathrm{avail}}(s) + 1}}{1 + N(s,a)} \,\right]",
        "Eq. (6.1) — 4-Color SO-ISMCTS PUCT Formula (balances proven win rate Q_p against curiosity bonus)",
        height_px=58,
    )
    eq_leaf = eq_block(
        r"v_{\mathrm{leaf}} = (1 - w_{\mathrm{roll}}) \cdot v_{\mathrm{static}} \;+\; w_{\mathrm{roll}} \cdot v_{\mathrm{rollout}}, \qquad v_{\mathrm{static}} = 0.75\,v_{\mathrm{NN}} + 0.25\,v_{\mathrm{heur}}",
        "Eq. (6.2) — Hybrid Leaf Evaluation (blending fast static evaluation with tactical policy-guided rollouts)",
        height_px=42,
    )
    eq_dcfr = eq_block(
        r"R_t^+(a) = \max\!\left(0,\; \frac{t^{1.5}}{t^{1.5}+1}\, R_{t-1}^+(a) + u_p(a, \sigma_{-p}^t) - u_p(\sigma^t)\right), \quad \sigma_p^{t+1}(a) = \frac{R_t^+(a)}{\sum_{b} R_t^+(b)}",
        "Eq. (7.1) — Discounted Regret-Matching+ Update (DCFR α=1.5, β=0, γ=2.0)",
        height_px=56,
    )
    eq_qre = eq_block(
        r"q(a) \propto \mathbf{1}[\Delta\mathrm{EV}(a) \leq 0.025]\cdot \exp\!\left(-\frac{\Delta\mathrm{EV}(a)}{\tau}\right), \quad \sigma_{\mathrm{GTO}}(a) = 0.55\,\bar{\sigma}_{\mathrm{DCFR}}(a) + 0.45\,q(a)",
        "Eq. (7.2) — Quantal-Regularized Equilibrium Blending (τ = 0.0055, dominated lines > 2.5% EV loss zeroed)",
        height_px=54,
    )
    eq_maxn = eq_block(
        r"\mathrm{Max}^n(s) = \arg\max_{a \in A(s)}^{\;\mathrm{coord}\;p} \;\mathrm{Max}^n(T(s,a)), \qquad \sum_{i=1}^{4} u_i = 1 \;\Longrightarrow\; u_p(a) \geq B \;\mathrm{prunes\;siblings}",
        "Eq. (8.1) — Multi-Player Maxⁿ Recurrence & Shallow Upper-Bound Pruning Cutoff",
        height_px=54,
    )
    eq_resblock = eq_block(
        r"h = \mathrm{ReLU}(W_1 x + b_1), \qquad y = \mathrm{ReLU}\!\left(x + W_2 h + b_2\right), \qquad \mathrm{ReLU}(z) = \max(0, z)",
        "Eq. (9.1) — Exact Mathematics of One Residual Block (used identically in PyTorch & Rust)",
        height_px=44,
    )
    eq_loss_rl = eq_block(
        r"\mathcal{L}_{\mathrm{RL}} = \tilde{w}_g \left[\,-\sum_{a} \pi_a \log \hat{p}_a \;+\; 1.5\left(-\sum_{i=1}^{4} z_i \log \hat{v}_i\right) \;+\; 0.5\,\mathrm{SmoothL1}(r_{\mathrm{CFR}}, \hat{r})\,\right]",
        "Eq. (9.2) — Self-Play Multi-Task Loss (Policy Cross-Entropy + 1.5·Value Cross-Entropy + 0.5·Regret SmoothL1)",
        height_px=56,
    )
    eq_loss_dcfr = eq_block(
        r"\mathcal{L}_{\mathrm{DCFR}} = \tilde{w}_g \left[\,2.0\,\mathrm{SmoothL1}(r, \hat{r}) \;+\; 1.5\,\mathrm{MSE}\!\left(\frac{\mathrm{ReLU}(\hat{r})}{\sum \mathrm{ReLU}(\hat{r})},\; \pi\right) \;+\; \mathrm{CE}(\pi, \hat{p}) \;+\; \mathrm{CE}(z_4, \hat{v})\,\right]",
        "Eq. (9.3) — Deep CFR Regret & RM+ Strategy Alignment Refiner (train_deep_cfr.py)",
        height_px=56,
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>The Complete Guide to How the 4-Player Splendor GTO Solver Works</title>
<style>
  @page {{
    size: letter;
    margin: 0.66in 0.68in 0.70in 0.68in;
    @top-left {{
      content: "4-PLAYER SPLENDOR GTO SOLVER · COMPLETE FROM-SCRATCH GUIDE";
      font-family: -apple-system, Helvetica, Arial, sans-serif;
      font-size: 7.3pt;
      font-weight: 700;
      letter-spacing: 0.75pt;
      color: #64748B;
    }}
    @top-right {{
      content: "RULES · GAME THEORY · RUST SEARCH · PYTORCH RL · WORKED EXAMPLES";
      font-family: -apple-system, Helvetica, Arial, sans-serif;
      font-size: 7.2pt;
      font-weight: 600;
      letter-spacing: 0.5pt;
      color: #94A3B8;
    }}
    @bottom-left {{
      content: "Splendor GTO Studio — Complete Technical & Intuitive Handbook";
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
    margin: 0.52in 0.64in 0.52in 0.64in;
    @top-left {{ content: none; }}
    @top-right {{ content: none; }}
    @bottom-left {{ content: none; }}
    @bottom-right {{ content: none; }}
  }}

  * {{ box-sizing: border-box; }}
  body {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 9.9pt;
    line-height: 1.50;
    color: #0F172A;
    margin: 0;
    padding: 0;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}

  /* Cover Page */
  .cover {{
    page-break-after: always;
    display: flex;
    flex-direction: column;
    min-height: 9.8in;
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
  .cover-hero {{ margin-top: 18px; }}
  .cover-title {{
    font-family: Georgia, serif;
    font-size: 27.5pt;
    font-weight: 700;
    line-height: 1.12;
    color: #0F172A;
    margin: 0 0 10px 0;
    letter-spacing: -0.35pt;
    border: none;
    padding: 0;
  }}
  .cover-title span {{ color: #B45309; }}
  .cover-sub {{
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 10.6pt;
    line-height: 1.46;
    color: #475569;
    margin: 0 0 16px 0;
  }}
  .card-strip {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 13px;
    background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
    padding: 15px 18px;
    border-radius: 12px;
    border: 1px solid #334155;
    margin-bottom: 15px;
  }}
  .card-strip img.dev {{
    height: 108px;
    border-radius: 6px;
    border: 2px solid #F4D03F;
    box-shadow: 0 6px 18px rgba(0,0,0,0.45);
  }}
  .card-strip img.orient {{
    height: 108px;
    border-radius: 6px;
    border: 2px solid #FB7185;
    box-shadow: 0 6px 18px rgba(0,0,0,0.45);
  }}
  .card-strip img.city {{
    height: 86px;
    border-radius: 6px;
    border: 2px solid #38BDF8;
    box-shadow: 0 6px 18px rgba(0,0,0,0.45);
  }}
  .card-strip img.noble {{
    height: 90px;
    border-radius: 6px;
    border: 2px solid #34D399;
    box-shadow: 0 6px 18px rgba(0,0,0,0.45);
  }}
  .token-row {{
    display: flex;
    flex-direction: column;
    gap: 5px;
    align-items: center;
  }}
  .token-row img {{
    width: 22px;
    height: 22px;
    border-radius: 50%;
    border: 1.5px solid rgba(255,255,255,0.6);
  }}

  .metric-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 9px;
    margin-bottom: 15px;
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
    font-size: 7.8pt;
    color: #475569;
    margin-top: 3px;
    line-height: 1.25;
  }}

  .toc-box {{
    background: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
    padding: 13px 16px;
    margin-top: auto;
  }}
  .toc-title {{
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 8.8pt;
    font-weight: 800;
    letter-spacing: 1pt;
    color: #0369A1;
    text-transform: uppercase;
    margin-bottom: 9px;
    border-bottom: 1px solid #E2E8F0;
    padding-bottom: 5px;
  }}
  .toc-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 5.5px 18px;
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 8.4pt;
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
    font-size: 7.5pt;
    display: block;
    margin-top: 1px;
  }}
  .promise-bar {{
    margin-top: 10px;
    padding-top: 8px;
    border-top: 1px dashed #CBD5E1;
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 8.1pt;
    color: #334155;
  }}

  /* Part Divider Banner */
  .part-banner {{
    background: linear-gradient(90deg, #0F172A 0%, #1E293B 100%);
    color: #FFFFFF;
    border-radius: 9px;
    padding: 9px 14px;
    margin: 20px 0 12px 0;
    font-family: -apple-system, Helvetica, sans-serif;
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    page-break-after: avoid;
    break-after: avoid;
  }}
  .part-tag {{
    font-size: 8.2pt;
    font-weight: 800;
    letter-spacing: 1.2pt;
    color: #F4D03F;
    text-transform: uppercase;
  }}
  .part-name {{
    font-size: 11.2pt;
    font-weight: 700;
    color: #FFFFFF;
  }}

  /* Chapter & Section Typography */
  .chapter-block {{
    margin-top: 18px;
    padding-top: 2px;
  }}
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
  pre {{
    font-family: "SF Mono", Menlo, Monaco, monospace;
    font-size: 7.9pt;
    line-height: 1.40;
    background: #0F172A;
    color: #E2E8F0;
    padding: 9px 12px;
    border-radius: 8px;
    white-space: pre-wrap;
    margin: 7px 0 10px 0;
    break-inside: avoid;
  }}

  /* Equation Boxes */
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

  /* Figures */
  .figure {{
    margin: 9px 0 11px 0;
    break-inside: avoid;
  }}
  .diagram-svg {{
    width: 100%;
    height: auto;
    display: block;
  }}
  .fig-cap {{
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 8.1pt;
    color: #475569;
    margin-top: 4px;
    line-height: 1.34;
  }}
  .fig-cap strong {{ color: #0F172A; }}

  /* Callouts & Worked Examples */
  .callout {{
    border-radius: 8px;
    padding: 9px 12px;
    margin: 8px 0 10px 0;
    font-size: 9.3pt;
    break-inside: avoid;
  }}
  .callout.intuition {{
    background: #FFFBEB;
    border: 1px solid #FDE68A;
    border-left: 4px solid #D97706;
  }}
  .callout.insight {{
    background: #ECFDF5;
    border: 1px solid #A7F3D0;
    border-left: 4px solid #059669;
  }}
  .callout.warning {{
    background: #FFF1F2;
    border: 1px solid #FECDD3;
    border-left: 4px solid #BE123C;
  }}
  .callout.tech {{
    background: #F0F9FF;
    border: 1px solid #BAE6FD;
    border-left: 4px solid #0284C7;
  }}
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
  .callout.worked .callout-title {{
    color: #6D28D9;
  }}

  /* Tables */
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 7px 0 10px 0;
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 8.2pt;
    break-inside: avoid;
  }}
  table.allow-break {{
    break-inside: auto;
  }}
  table.allow-break tr {{
    break-inside: avoid;
  }}
  th {{
    background: #0F172A;
    color: #FFFFFF;
    text-align: left;
    padding: 5.5px 7px;
    font-weight: 700;
    font-size: 7.9pt;
    letter-spacing: 0.2pt;
  }}
  td {{
    padding: 4.8px 7px;
    border-bottom: 1px solid #E2E8F0;
    vertical-align: top;
    line-height: 1.32;
  }}
  tr:nth-child(even) td {{
    background: #F8FAFC;
  }}
  .num {{
    font-family: "SF Mono", Menlo, monospace;
    font-weight: 600;
    white-space: nowrap;
  }}

  /* Grid Helpers */
  .exp-grid {{
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: 9px;
    margin: 7px 0 10px 0;
  }}
  .exp-card {{
    background: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 9px;
    padding: 9px 11px;
    font-size: 8.6pt;
    min-width: 0;
    break-inside: avoid;
  }}
  .exp-head {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    flex-wrap: wrap;
    margin-bottom: 5px;
    font-family: -apple-system, Helvetica, sans-serif;
  }}
  .exp-name {{
    font-weight: 800;
    font-size: 9.6pt;
    color: #0F172A;
  }}
  .badge {{
    display: inline-block;
    font-family: -apple-system, Helvetica, sans-serif;
    font-size: 7.2pt;
    font-weight: 700;
    padding: 1.5px 6px;
    border-radius: 99px;
    background: #E0F2FE;
    color: #0369A1;
  }}
  .badge.gold {{ background: #FEF3C7; color: #B45309; }}
  .badge.red {{ background: #FFE4E6; color: #BE123C; }}
  .badge.green {{ background: #DCFCE7; color: #047857; }}
  .badge.purple {{ background: #EDE9FE; color: #6D28D9; }}
  .mini-imgs {{
    display: flex;
    gap: 7px;
    margin-top: 6px;
    align-items: center;
  }}
  .mini-imgs img {{
    height: 46px;
    width: auto;
    border-radius: 4px;
    border: 1px solid #94A3B8;
    flex-shrink: 0;
  }}
  .tp-strip {{
    display: flex;
    gap: 4px;
    margin-top: 6px;
    flex-wrap: wrap;
  }}
  .tp-strip img {{
    height: 23px;
    width: auto;
    border-radius: 3px;
    border: 1px solid #CBD5E1;
    background: #0F172A;
  }}
  .two-col {{
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: 10px;
    break-inside: avoid;
  }}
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
    <span>Complete From-Scratch Technical Book &amp; Walkthrough</span>
    <span>2nd Edition · Splendor GTO Studio</span>
  </div>

  <div class="cover-hero">
    <h1 class="cover-title">
      Everything About How the <span>4-Player Splendor</span> GTO Solver Works
    </h1>
    <p class="cover-sub">
      A complete, zero-jargon-left-unexplained handbook covering the full rules of Base Splendor &amp; all four
      <em>Cities of Splendor</em> expansions, 4-player game theory, Information-Set MCTS, Discounted Regret-Matching+,
      Exact Maxⁿ endgames, PyTorch neural networks, and <strong>6 step-by-step worked numerical examples</strong>.
    </p>
  </div>

  <div class="card-strip">
    <div class="token-row">
      <img src="{tok_imgs['white']}" alt="White" />
      <img src="{tok_imgs['blue']}" alt="Blue" />
      <img src="{tok_imgs['green']}" alt="Green" />
      <img src="{tok_imgs['red']}" alt="Red" />
    </div>
    <img class="dev" src="{c_base_t3}" alt="Base Tier 3" />
    <img class="orient" src="{c_orient}" alt="Orient Cascade" />
    <img class="city" src="{c_city}" alt="City Tile" />
    <img class="noble" src="{c_noble}" alt="Noble Tile" />
    <div class="token-row">
      <img src="{tok_imgs['black']}" alt="Black" />
      <img src="{tok_imgs['gold']}" alt="Gold" />
      <img src="{tp_imgs[0]}" alt="TP" style="border-radius:4px;" />
      <img src="{tp_imgs[2]}" alt="TP" style="border-radius:4px;" />
    </div>
  </div>

  <div class="metric-grid">
    <div class="metric gold">
      <div class="metric-val">120 Cards</div>
      <div class="metric-lbl">90 Base + 30 Orient, 10 Nobles, 14 City faces, 5 Trading Posts &amp; Strongholds</div>
    </div>
    <div class="metric">
      <div class="metric-val">6 Worked Traces</div>
      <div class="metric-lbl">Every single algorithm traced step-by-step with real verified numbers</div>
    </div>
    <div class="metric green">
      <div class="metric-val">83.3% Win</div>
      <div class="metric-lbl">4-player Arena win rate across all expansions (~10–14 ms/turn in Rust)</div>
    </div>
    <div class="metric purple">
      <div class="metric-val">224 → 3 Heads</div>
      <div class="metric-lbl">PyTorch MPS ResNet (Policy 256, 4p Value, Deep CFR Regrets) + Zero-FFI</div>
    </div>
  </div>

  <div class="toc-box">
    <div class="toc-title">Complete Table of Contents (5 Parts · 11 Chapters · Full Glossary)</div>
    <div class="toc-grid">
      <div class="toc-item"><span class="toc-num">01</span><div><strong>Base 4-Player Splendor Rules</strong><span class="toc-desc">Card anatomy, 4 turn actions, 10-token cap, all 10 Nobles &amp; tie-breakers</span></div></div>
      <div class="toc-item"><span class="toc-num">02</span><div><strong>All 4 Expansions &amp; Micro-Phases</strong><span class="toc-desc">All 14 Cities, 5 TPs, 30 Orient cards, Strongholds + Worked Example #1</span></div></div>
      <div class="toc-item"><span class="toc-num">03</span><div><strong>Why 4-Player Breaks Minimax</strong><span class="toc-desc">Simplex Δ³, kingmaking, mixed GTO intuition &amp; ε-Nash equilibrium</span></div></div>
      <div class="toc-item"><span class="toc-num">04</span><div><strong>Information Sets &amp; Determinization</strong><span class="toc-desc">Public vs hidden cards, Fisher-Yates shuffling &amp; strategy fusion</span></div></div>
      <div class="toc-item"><span class="toc-num">05</span><div><strong>Board Evaluation Economics</strong><span class="toc-desc">The 0%→83.3% breakthrough, Softmax explained + Worked Example #2</span></div></div>
      <div class="toc-item"><span class="toc-num">06</span><div><strong>4-Color Multi-Threaded SO-ISMCTS</strong><span class="toc-desc">PUCT unpacked symbol-by-symbol + Worked 4-Sim Example #3</span></div></div>
      <div class="toc-item"><span class="toc-num">07</span><div><strong>4p DCFR, RM+ &amp; QRE Mixing</strong><span class="toc-desc">Counterfactual regret intuition + Worked 4-Iter Example #4</span></div></div>
      <div class="toc-item"><span class="toc-num">08</span><div><strong>Exact &amp; PIMC-Maxⁿ Endgames</strong><span class="toc-desc">Shallow pruning proof, TT hashing + Worked Endgame Example #5</span></div></div>
      <div class="toc-item"><span class="toc-num">09</span><div><strong>PyTorch Neural Net &amp; Self-Play</strong><span class="toc-desc">ReLU/ResNet from scratch, 224 feats, losses + Worked Pass #6</span></div></div>
      <div class="toc-item"><span class="toc-num">10</span><div><strong>Studio Architecture, Coach &amp; CLI</strong><span class="toc-desc">Server timeline replay, Move Grader, 3 Coach Brains &amp; commands</span></div></div>
      <div class="toc-item" style="grid-column:span 2;"><span class="toc-num">11</span><div><strong>Plain-English Glossary of Every Math Symbol &amp; Technical Term</strong><span class="toc-desc">Every Greek letter, formula symbol, and AI acronym translated into everyday English</span></div></div>
    </div>
    <div class="promise-bar">
      <strong>How to read this book:</strong> Every chapter starts with plain-English intuition before introducing any equation.
      Purple boxes (<strong>Worked Examples #1–#6</strong>) walk through real numbers calculated directly from our Rust solver so you can verify every single step yourself.
    </div>
  </div>
</section>

<!-- ======================================================================= -->
<!-- PART I: THE GAME FROM SCRATCH                                           -->
<!-- ======================================================================= -->
<div class="part-banner" style="margin-top:0;">
  <span class="part-tag">Part I · The Game Rules</span>
  <span class="part-name">Complete Rules of 4-Player Splendor &amp; All Four Expansions</span>
</div>

<section class="chapter-block" style="margin-top:6px;">
  <div class="chap-kicker">Chapter 01 · Base Splendor Mechanics</div>
  <h1>How 4-Player Splendor Works From Scratch</h1>

  <p>
    Before diving into game theory and AI, it helps to see the exact board state and rules our Rust engine models.
    In 4-player Splendor, four Renaissance gem merchants race to build a self-discounting economic engine and reach
    <strong>15 Prestige Points (VP)</strong>.
  </p>

  <div class="figure">
    {fig_splendor_anatomy()}
    <div class="fig-cap">
      <strong>Figure 1.1 — Anatomy of a Splendor Card &amp; the Four Legal Main Actions.</strong>
      Every purchased card stays face-up in your tableau forever, permanently reducing future costs of its gem color by 1 — turning early cheap cards into an economic snowball that buys 4-VP and 5-VP Tier 3 cards cheaply later.
    </div>
  </div>

  <h2>Exact 4-Player Table Setup &amp; Core Rules</h2>
  <ul>
    <li><strong>Gem Bank:</strong> <strong>7 tokens</strong> of each of the 5 gem colors — <strong>White</strong> (Diamond, index <code>0</code>), <strong>Blue</strong> (Sapphire, <code>1</code>), <strong>Green</strong> (Emerald, <code>2</code>), <strong>Red</strong> (Ruby, <code>3</code>), and <strong>Black</strong> (Onyx, <code>4</code>) — plus <strong>5 Gold wild tokens</strong> (<code>5</code>), which substitute for any color when buying a card.</li>
    <li><strong>Three Face-Up Market Tiers:</strong> 4 face-up cards per row drawn from 3 decks: <strong>Tier 1</strong> (40 cards, cheap 0–1 VP engine builders), <strong>Tier 2</strong> (30 cards, 1–3 VP mid-game bridges), and <strong>Tier 3</strong> (20 cards, 3–5 VP finishers). Total base deck = <strong>90 cards</strong>. Whenever a card is bought or reserved, the deck immediately refills that slot face up.</li>
    <li><strong>The 10-Token Hand Cap:</strong> At the end of your turn, if you hold more than <strong>10 tokens</strong> (gems + Gold combined), you must discard tokens down to 10. (Our engine models each discard as a separate <code>DiscardToken</code> step so the solver optimizes <em>which</em> gem to throw away!)</li>
    <li><strong>Reserving Cards (Max 3 in Hand):</strong> Reserving pulls a card off the market (or blindly off the top of a deck) into your private 3-slot hand and gives you <strong>+1 Gold wild</strong> (if any remain in the bank). Face-up reserves are public (<code>is_public = true</code>); top-deck reserves are hidden from opponents (<code>is_public = false</code>).</li>
    <li><strong>Noble Patrons (+3 VP Free Visit):</strong> In a 4-player base game, <strong>5 Nobles</strong> are dealt face-up from the 10-Noble pool. At the end of your turn, if your <em>permanent card bonuses</em> (not temporary tokens!) meet a Noble's requirements, that Noble visits you automatically for <strong>+3 VP</strong> (maximum 1 Noble per turn; if ≥2 qualify simultaneously, you choose which one).</li>
    <li><strong>End of Game &amp; Tie-Breaker:</strong> The instant any player reaches <strong>≥ 15 VP</strong>, the <strong>Final Round</strong> triggers so every seat finishes the same number of turns (ending after Seat 4). Highest VP wins; ties are broken by <strong>fewest purchased development cards</strong>; if still tied, players split the win (<code>0.5 / 0.5</code>).</li>
  </ul>

  <h3>Exact Table of All 10 Base Noble Tiles (<code>engine/src/data.rs</code>)</h3>
  <table>
    <thead>
      <tr>
        <th>Noble ID</th><th>VP</th><th>Bonus Requirements [White, Blue, Green, Red, Black]</th>
        <th>Noble ID</th><th>VP</th><th>Bonus Requirements [White, Blue, Green, Red, Black]</th>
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
</section>

<section class="chapter-block">
  <div class="chap-kicker">Chapter 02 · Cities of Splendor Expansions</div>
  <h1>All Four Expansions &amp; the 12-State Micro-Phase Machine</h1>

  <p>
    Our solver supports all four modules of the official <em>Cities of Splendor</em> expansion — toggleable individually or <strong>all four combined at once</strong>. Each module dramatically changes optimal strategy:
  </p>

  <div class="exp-grid">
    <div class="exp-card">
      <div class="exp-head">
        <span class="exp-name">1. Cities</span>
        <span class="badge">14 Faces · 7 Double-Sided Pairs</span>
      </div>
      <p style="margin-bottom:4px;">
        <strong>Replaces Nobles and the 15-VP finish line.</strong> Three City tiles are dealt face-up (never showing both sides of the same physical <code>tile_pair</code>). Claiming a City requires hitting both its <code>points_req</code> AND its exact bonus pattern — triggering the final round. Only City holders can win (ties broken by highest VP, then fewest cards).
      </p>
      <div class="mini-imgs">
        <img src="{c_city}" alt="City tile" />
        <span style="font-size:7.8pt;color:#475569;font-family:-apple-system,sans-serif;">Forces sharp bonus planning — 16 VP with the wrong colors loses to 11 VP holding Florence!</span>
      </div>
    </div>

    <div class="exp-card">
      <div class="exp-head">
        <span class="exp-name">2. Trading Posts</span>
        <span class="badge gold">5 Coats-of-Arms Powers</span>
      </div>
      <p style="margin-bottom:3px;">
        Auto-unlocks permanent snowball powers at end of turn once your bonuses qualify:
      </p>
      <ul style="margin:0 0 4px 0;padding-left:14px;font-size:8pt;">
        <li><strong>TP #0 (3R + 1W):</strong> +1 free non-gold gem after every buy</li>
        <li><strong>TP #1 (2W):</strong> Take-2 also grants +1 gem of another color</li>
        <li><strong>TP #2 (3U + 1K):</strong> Each Gold token pays for <strong>2 gems</strong>!</li>
        <li><strong>TP #3 (5G + Noble / 10 VP w/ Cities):</strong> Instant <strong>+5 VP</strong></li>
        <li><strong>TP #4 (3K):</strong> <strong>+1 VP</strong> per Coat of Arms unlocked</li>
      </ul>
      <div class="tp-strip">
        <img src="{tp_imgs[0]}" /><img src="{tp_imgs[1]}" /><img src="{tp_imgs[2]}" /><img src="{tp_imgs[3]}" /><img src="{tp_imgs[4]}" />
      </div>
    </div>

    <div class="exp-card">
      <div class="exp-head">
        <span class="exp-name">3. The Orient</span>
        <span class="badge red">30 Cards · 7 Special Powers</span>
      </div>
      <p style="margin-bottom:4px;">
        Adds 2 extra red-backed market columns per tier (18 board slots total):
        <strong>O1 (10 cards):</strong> 5 Satchels (wild bonus attached to an owned color) + 5 Double-Gold vouchers (worth 2 wilds in one buy).
        <strong>O2 (10 cards):</strong> 5 Double-Bonus cards (+2 same color), 3 Reserve-a-Noble (+1 VP), 2 Satchel+Free T1 Cascade.
        <strong>O3 (10 cards):</strong> 5 Discard-2-Bonuses (+3 VP, zero gems!) + 5 Free T2 Cascades.
      </p>
      <div class="mini-imgs">
        <img src="{c_orient_dg}" alt="Double Gold" />
        <img src="{c_orient}" alt="Cascade" />
        <img src="{c_orient_sac}" alt="Discard 2" />
      </div>
    </div>

    <div class="exp-card">
      <div class="exp-head">
        <span class="exp-name">4. Strongholds</span>
        <span class="badge purple">3 Towers / Player · Conquest</span>
      </div>
      <p style="margin-bottom:4px;">
        Each seat starts with 3 Stronghold towers. After <em>every</em> purchase, you must either:
        <strong>(a)</strong> place a tower on an empty or your own card (blocking opponents from buying or reserving it!),
        <strong>(b)</strong> relocate one of your towers to another card, or
        <strong>(c)</strong> remove 1 opponent tower. Stacking your <strong>3rd tower</strong> on one card unlocks an immediate <strong>Conquest bonus purchase</strong> of that card on the very same turn!
      </p>
    </div>
  </div>

  <h3>Complete Catalog of All 14 Official City Tile Faces (7 Double-Sided Pairs)</h3>
  <table>
    <thead>
      <tr>
        <th>Pair</th><th>Side A Face (VP + Bonuses)</th><th>Side B Face (VP + Bonuses)</th>
        <th>Pair</th><th>Side A Face (VP + Bonuses)</th><th>Side B Face (VP + Bonuses)</th>
      </tr>
    </thead>
    <tbody>
      <tr><td class="num">0</td><td><strong>Bruges A:</strong> 13 VP · 4R + 3K</td><td><strong>Bruges B:</strong> 17 VP · any</td><td class="num">4</td><td><strong>Venice A:</strong> 13 VP · 3U + 4G</td><td><strong>Venice B:</strong> 14 VP · 2W 1U 1G 2R 2K</td></tr>
      <tr><td class="num">1</td><td><strong>Lyon A:</strong> 13 VP · 3W + 4U</td><td><strong>Lyon B:</strong> 16 VP · 1 of each</td><td class="num">5</td><td><strong>Florence A:</strong> 11 VP · 3W 3U 3R 3K</td><td><strong>Florence B:</strong> 12 VP · 6 of any 1 color</td></tr>
      <tr><td class="num">2</td><td><strong>Lisbon A:</strong> 13 VP · 3G + 4K</td><td><strong>Lisbon B:</strong> 15 VP · 5 of any 1</td><td class="num">6</td><td><strong>Pisa A:</strong> 11 VP · 3W 3G 3R 3K</td><td><strong>Pisa B:</strong> 13 VP · 2 of all 5 colors</td></tr>
      <tr><td class="num">3</td><td><strong>Seville A:</strong> 13 VP · 4W + 3R</td><td><strong>Seville B:</strong> 14 VP · 4G + 4 other</td><td colspan="3" style="color:#475569;font-style:italic;">Color codes: W=White, U=Blue, G=Green, R=Red, K=Black.</td></tr>
    </tbody>
  </table>

  <div class="callout tech">
    <div class="callout-title">Subtle Rules Precision Inside <code>engine/src/rules.rs</code></div>
    <ul style="margin-bottom:0;">
      <li><strong>Turn-Start Trading Post Snapshot (<code>tp_mask_at_turn_start</code>):</strong> If you unlock <em>Gold Worth Two</em> on the same turn you buy a card, you cannot retroactively apply it to that purchase — the engine snapshots unlocked Trading Posts at the start of every turn.</li>
      <li><strong>Optimal Mixed Payment Planner (<code>compute_payment</code>):</strong> When you own both Orient <em>Double-Gold</em> vouchers (2 wilds of any split) AND Trading Post <em>Gold Worth Two</em> (each Gold covers 2 of the <em>same</em> color), Rust greedily assigns Double-Gold wilds to <strong>odd shortfalls first</strong> so physical Gold tokens cover the remaining even shortfalls with zero waste — and suppresses redundant voucher options that don't actually save a physical Gold!</li>
      <li><strong>Satchel Prerequisite:</strong> A plain Orient Satchel requires owning at least 1 permanent bonus to pair under; <em>Satchel+Cascade1</em> is also legal with 0 bonuses if a Tier 1 card exists on the board to cascade first!</li>
    </ul>
  </div>

  <h2>How Sequential Micro-Phases Shrink 30,000 Actions to ~25 Branches</h2>
  <p>
    With all four expansions enabled, a single purchase can trigger a cascade of follow-up decisions. Representing an entire turn as one giant compound move creates <code>18 × 6 × 5 × 5 × 18 ≈ 30,000</code> actions — impossible for real-time tree search or a 256-output neural policy head.
    Instead, our engine splits every turn into an exact <strong>12-state finite automaton</strong> (<code>TurnPhase</code>). The same player simply keeps acting for a few consecutive micro-decisions until the turn ends:
  </p>

  <div class="figure">
    {fig_microphase_pipeline()}
    <div class="fig-cap">
      <strong>Figure 2.1 — Sequential Micro-Phase Decomposition.</strong>
      Breaking compound expansion turns into ordered micro-steps converts a multiplicative explosion (<code>30,000</code>) into a small additive chain (~<code>3–25</code> branches per step).
    </div>
  </div>

  <div class="callout worked">
    <div class="callout-title">Worked Example #1 — Tracing One All-Expansions Turn Through 6 Micro-Phases</div>
    <p style="margin-bottom:5px;">
      Suppose Player 1 already owns TP #0 (<em>Extra Gem on Buy</em>), 2 Stronghold towers sitting on Tier 3 slot <code>T3-1</code> (a 4-VP card they can afford), and buys Orient <code>O2-2</code> (<em>Satchel + Free Tier 1 Cascade</em>):
    </p>
    <p style="margin-bottom:3px;"><span class="step-pill">Step 1 · MainAction</span> P1 plays <code>BuyVisible(slot=11)</code> (25 legal actions). Engine deducts gems and sees <code>OrientPower::SatchelCascade1</code>.</p>
    <p style="margin-bottom:3px;"><span class="step-pill">Step 2 · OrientPairSatchel</span> Engine keeps <code>current_player = P1</code>; P1 chooses which owned color receives the Satchel (e.g., <code>PairSatchel(Red)</code>, 3–5 options).</p>
    <p style="margin-bottom:3px;"><span class="step-pill">Step 3 · OrientCascade</span> Engine transitions to free Tier 1 cascade; P1 grabs <code>CascadeTake(T1-4)</code> (+1 VP, +1 Black bonus, 6 options).</p>
    <p style="margin-bottom:3px;"><span class="step-pill">Step 4 · TpBonusGemOnBuy</span> Because P1 held TP #0 at turn start, P1 picks <code>TakeBonusGem(Black)</code> (6 options).</p>
    <p style="margin-bottom:3px;"><span class="step-pill">Step 5 · StrongholdAction</span> P1 places their 3rd tower on <code>T3-1</code> (<code>PlaceStronghold(12)</code>, ~15 options). Now <code>T3-1</code> has 3/3 P1 towers and P1 can afford it!</p>
    <p style="margin-bottom:0;"><span class="step-pill">Step 6 · StrongholdConquest</span> P1 executes <code>ConquestBuy(12)</code> (2 options: Buy or Skip), scoring +4 VP, returning all 3 towers to supply, checking Nobles/Cities/10-token cap, and finally advancing to Player 2!</p>
  </div>

  <table>
    <thead>
      <tr>
        <th style="width:23%;">TurnPhase State</th>
        <th style="width:23%;">Legal Actions</th>
        <th style="width:54%;">When It Fires &amp; Where It Transitions</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><code>MainAction</code></td><td>Take / Reserve / Buy / Pass</td><td>Normal turn start (~20–45 moves).</td></tr>
      <tr><td><code>TpBonusGemOnTake2</code></td><td><code>TakeBonusGem</code> / Skip</td><td>After <code>TakeTwo(c)</code> with TP #1 (excludes color <code>c</code>).</td></tr>
      <tr><td><code>OrientPairSatchel</code></td><td><code>PairSatchel(0..5)</code></td><td>Pairs wild Satchel under an owned bonus color; chains to Cascade if <code>SatchelCascade1</code>.</td></tr>
      <tr><td><code>OrientCascade</code></td><td><code>CascadeTake(slot)</code></td><td>Takes any face-up Tier 1 or Tier 2 card for free (can chain into another Satchel!).</td></tr>
      <tr><td><code>OrientReserveNoble</code></td><td><code>ReserveNoble(idx)</code></td><td>Locks 1 face-up Noble into your private reserve.</td></tr>
      <tr><td><code>TpBonusGemOnBuy</code></td><td><code>TakeBonusGem</code> / Skip</td><td>After buying with TP #0 (3R 1W); chains to <code>StrongholdAction</code> if Strongholds is ON.</td></tr>
      <tr><td><code>StrongholdAction</code></td><td>Place / Move / Remove / Pass</td><td>Mandatory post-buy tower move; hitting 3 towers on an affordable card opens Conquest.</td></tr>
      <tr><td><code>StrongholdConquest</code></td><td><code>ConquestBuy</code> / Skip</td><td>Executes immediate bonus buy of the 3-tower card, returning all 3 towers to supply.</td></tr>
      <tr><td><code>DiscardGem</code></td><td><code>DiscardToken(0..6)</code></td><td>Loops 1 token at a time whenever total tokens &gt; 10.</td></tr>
      <tr><td><code>ChooseNoble</code> / <code>ChooseCity</code></td><td><code>ClaimNoble</code> / <code>ClaimCity</code></td><td>Only entered when ≥2 Nobles or ≥2 Cities qualify at once (single matches auto-claim).</td></tr>
      <tr><td><code>GameOver</code></td><td>None (Terminal)</td><td>Computes exact 4-player win payoffs (splitting ties cleanly).</td></tr>
    </tbody>
  </table>
</section>

<!-- ======================================================================= -->
<!-- PART II: GAME THEORY & HIDDEN INFORMATION                               -->
<!-- ======================================================================= -->
<div class="part-banner">
  <span class="part-tag">Part II · Mathematical Foundations</span>
  <span class="part-name">Why 4-Player Games Break Minimax &amp; How Hidden Cards Work</span>
</div>

<section class="chapter-block" style="margin-top:6px;">
  <div class="chap-kicker">Chapter 03 · 4-Player Game Theory From First Principles</div>
  <h1>From a 1D Tug-of-War to the 4-Player Simplex &amp; GTO</h1>

  <p>
    Imagine playing <strong>2-player chess</strong>. If your chance of winning goes up from 50% to 60%, your opponent's chance <em>must</em> drop from 50% to 40%.
    Because the two probabilities always add to 100% (<code>v₁ + v₂ = 1</code>), every board lives on a single <strong>1-dimensional line segment</strong>.
    Anything that hurts your opponent automatically helps you by the exact same amount. That is why classic 2-player engines use <strong>Minimax</strong>: assume you maximize your score and your opponent minimizes it.
  </p>
  <p>
    Now invite two more friends to play <strong>4-player Splendor</strong>. Every board state now has <strong>four</strong> win probabilities <code>(v₁, v₂, v₃, v₄)</code> that must be non-negative and sum to 100%. Geometrically, that set of points is no longer a line — it is a solid 3-dimensional pyramid called the <strong>probability simplex</strong> <code>Δ³</code>:
  </p>

  {eq_simplex}

  <div class="figure">
    {fig_simplex_comparison()}
    <div class="fig-cap">
      <strong>Figure 3.1 — The Kingmaking Paradox in 4-Player Splendor.</strong>
      In 2-player games (left), hurting P2 always moves the white dot toward P1. Inside the 4-player tetrahedron (right), when P1 wastes a turn hate-drafting P2's card, P2 plunges from 46% to 16% — but P1 actually loses equity (24% → 22%) while P3 rockets to 49%!
    </div>
  </div>

  <h2>What "Mixed GTO" &amp; ε-Nash Equilibrium Mean in Plain English</h2>
  <p>
    Think about <strong>Rock-Paper-Scissors</strong>. If you always throw Rock (a <em>pure strategy</em>), your friend will throw Paper and beat you 100% of the time. The only unexploitable strategy is a <strong>mixed strategy</strong>: throw Rock ⅓, Paper ⅓, Scissors ⅓.
    Splendor has the exact same phenomenon on close turns! Suppose on Turn 1, taking <em>White + Red + Black</em> has 26.6% win probability and taking <em>Blue + Red + Black</em> has 26.1%. If you always lock into the first line, sharp opponents learn your pattern and drain Red/Black against you.
  </p>
  <p>
    A <strong>4-player ε-Nash Equilibrium</strong> (what we call <strong>GTO</strong>) is a set of four strategies <code>σ = (σ₁, σ₂, σ₃, σ₄)</code> such that <em>no player can improve their win probability by more than a tiny sliver <code>ε</code> (e.g., 0.1%) by switching to any other move</em>, assuming the other three seats play their equilibrium strategies:
  </p>

  {eq_nash}

  <div class="callout intuition">
    <div class="callout-title">Unpacking Every Symbol in Eq. (3.2)</div>
    <ul style="margin-bottom:0;">
      <li><code>∀ p ∈ {{1,2,3,4}}</code> means "for every single player 1, 2, 3, and 4 at the table."</li>
      <li><code>A_p(I_p)</code> is the set of all legal actions available to player <code>p</code> given what they can see (<code>I_p</code>).</li>
      <li><code>u_p(a, σ_-p)</code> is player <code>p</code>'s expected win rate if they play pure move <code>a</code> while the other three players play their equilibrium mixes <code>σ_-p</code>.</li>
      <li><code>u_p(σ_p, σ_-p)</code> is player <code>p</code>'s win rate when following their own recommended GTO mix <code>σ_p</code>.</li>
      <li><strong>Bottom line:</strong> If the best possible deviation gains ≤ <code>0.1%</code> (<code>ε = 0.001</code>), nobody has any incentive to deviate — your strategy is virtually unexploitable!</li>
    </ul>
  </div>
</section>

<section class="chapter-block">
  <div class="chap-kicker">Chapter 04 · Imperfect Information</div>
  <h1>Information Sets, Determinization &amp; Strategy Fusion</h1>

  <p>
    Even though Splendor's market is face up, <strong>two critical things are hidden</strong>: (1) the order of cards left inside the 6 draw decks, and (2) any <strong>blind-reserved cards</strong> opponents drew straight off the top of a deck.
    All hidden deck/hand configurations that look <em>100% identical</em> to active player <code>p</code> form one <strong>Information Set</strong>, denoted <code>I_p</code>.
  </p>

  {eq_det}

  <div class="figure">
    {fig_determinization()}
    <div class="fig-cap">
      <strong>Figure 4.1 — Consistent Parallel Worlds (<code>determinize_for_player</code>).</strong>
      Face-up market cards, your own hand, and opponents' face-up reserves stay locked. Before every simulation, Rust pools ONLY the unknown cards of each deck tier (remaining deck + opponents' blind reserves from that same tier), Fisher-Yates shuffles them, and redeals parallel worlds <code>w₁, w₂, w₃</code> without duplicating or leaking a single card.
    </div>
  </div>

  <div class="two-col">
    <div class="callout warning">
      <div class="callout-title">The Bug of Naive Determinization: "Strategy Fusion"</div>
      <p style="margin-bottom:0;">
        Suppose you build <em>separate</em> search trees for World <code>w₁</code> (where Opponent 2's blind reserve is a 5-VP card) and World <code>w₂</code> (where it's a 0-VP card). Inside <code>w₁</code>, the tree assumes you know it's a 5-VP card and block; inside <code>w₂</code>, it assumes you know it's junk and ignore it. In reality, you can't see inside Opponent 2's hand! Assuming you can act differently in two worlds you cannot tell apart is called <strong>strategy fusion</strong>.
      </p>
    </div>
    <div class="callout insight">
      <div class="callout-title">How SO-ISMCTS Fixes It</div>
      <p style="margin-bottom:0;">
        <strong>Single-Observer Information-Set MCTS</strong> shares <strong>one single search tree</strong> across all 400 shuffled worlds inside a thread. Every decision node belongs to an <em>information set</em>, not a specific hidden deal. That forces the solver to pick one unified move that performs best <em>on average across all consistent hidden worlds</em> — completely curing root-level strategy fusion!
      </p>
    </div>
  </div>
</section>

<!-- ======================================================================= -->
<!-- PART III: INSIDE THE RUST SOLVER (WITH WORKED ARITHMETIC!)              -->
<!-- ======================================================================= -->
<div class="part-banner">
  <span class="part-tag">Part III · Inside the Rust Engine</span>
  <span class="part-name">Evaluation Economics, SO-ISMCTS, 4p DCFR &amp; Exact Maxⁿ (Worked Math!)</span>
</div>

<section class="chapter-block" style="margin-top:6px;">
  <div class="chap-kicker">Chapter 05 · Scoring Any Board State (eval.rs)</div>
  <h1>Board Evaluation Economics &amp; Softmax Explained</h1>

  <p>
    When a tree search reaches a mid-game position (say Round 11, long before anyone hits 15 VP), it needs a fast estimate:
    <em>"Right now, what are the 4 players' win probabilities <code>[v₁, v₂, v₃, v₄]</code>?"</em>
    In pure Rust mode (and as a 25% stabilizing anchor alongside the neural network), <code>engine/src/eval.rs</code> computes a raw strategic strength score <code>S_p</code> for each player, then converts those four numbers into win probabilities summing to 100%.
  </p>

  <div class="callout warning">
    <div class="callout-title">Real Engineering Lesson: The "Gem-Hoarding Trap" (0% → 83.3% Arena Win Rate)</div>
    <p style="margin-bottom:0;">
      Our very first prototype valued each raw gem token at <code>0.62</code> plus a large "card readiness" bonus whenever you could afford a card.
      The unintended disaster: spending 4 gems (<code>4 × 0.62 = 2.48</code>) to buy a 0-VP Tier 1 card <em>dropped</em> the player's heuristic score! So the early bot refused to buy cards, hoarded 10 gems, and went <strong>0–12</strong> in Arena matches.
      Once we enforced Splendor's true economic law — <strong>permanent bonuses (<code>2.65</code> early) and VP (<code>4.4+</code>) strictly outweigh temporary working-capital gems (<code>0.34</code>, dropping to <code>0.18</code> above 6 tokens)</strong> — our 4-player Arena win rate exploded from <strong>0% to 83.3% (10/12 wins across every expansion)</strong>!
    </p>
  </div>

  <table>
    <thead>
      <tr>
        <th style="width:23%;">Component</th>
        <th style="width:33%;">Exact Formula in <code>eval.rs</code></th>
        <th style="width:44%;">Plain-English Strategic Meaning</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><strong>Prestige Points (VP)</strong></td><td class="num">4.4·VP + 0.9·(VP−9)² [VP≥10]<br/>+ 42 + 5·(VP−15) [VP≥15]</td><td>Points dominate everything; quadratic boost past 10 VP triggers the endgame sprint.</td></tr>
      <tr><td><strong>Cities Objective</strong></td><td class="num">Claimed: 55 + 4.5·VP<br/>Else: 3.6·VP + 1.1·max(0, 34−dist)</td><td><code>dist = 1.4·pts_gap + 2.2·bonus_gap</code> pulls engine building toward the closest City.</td></tr>
      <tr><td><strong>Permanent Bonuses</strong></td><td class="num">w_eng = 2.65 − 0.85·(rd/22)<br/>× eff_b × (0.85 + 0.12·demand)</td><td>Worth <code>2.65</code> early, tapering to <code>1.80</code> late. Bonuses past 5 of one color taper at <code>0.45×</code>; scaled by live Noble/City/board color demand.</td></tr>
      <tr><td><strong>Gems &amp; Wilds</strong></td><td class="num">≤6 gems: 0.34; &gt;6: 0.18<br/>Gold: 0.58 (1.15 w/ TP #2)<br/>DoubleGold voucher: 1.35</td><td>Working capital only — buying cards converts temporary <code>0.34</code> gems into permanent <code>2.2+</code> bonuses + VP!</td></tr>
      <tr><td><strong>Readiness &amp; Reserves</strong></td><td class="num">Ready: max(0.35·VP + 0.25)<br/>Res(def≤3): 0.30·VP/(1+0.5·def)</td><td>Small tie-breaker for being 0–3 tokens away from buying a target card.</td></tr>
      <tr><td><strong>Noble Proximity</strong></td><td class="num">max((4 − dist)·1.35·res_mult)</td><td>Rewards being 1–3 bonuses from a +3 VP Noble (<code>1.35×</code> higher if privately Orient-reserved).</td></tr>
      <tr><td><strong>TP &amp; Strongholds</strong></td><td class="num">TP #0: +4.2·(1.2−0.5p), #1: +3.5<br/>SH 3-stack: +4.5 + 0.9·VP</td><td>Values early Trading Post snowballing and threatening a 3/3 Strongholds Conquest.</td></tr>
      <tr><td><strong>Tie-Breaker &amp; Tempo</strong></td><td class="num">−0.12·cards (VP≥10)<br/>+0.95 active (+2.2 final rd)</td><td>Favors fewer cards for tie-breakers and values acting sooner / holding last-turn advantage.</td></tr>
    </tbody>
  </table>

  <h2>What Is "Softmax" (And Why Use Adaptive Temperature <code>T</code>)?</h2>
  <p>
    Raw strength scores like <code>[56.78, 56.09, 53.31, 39.12]</code> don't add up to 100%.
    <strong>Softmax</strong> turns any list of numbers into clean positive probabilities summing to 100% in three tiny steps:
    (1) subtract the largest score <code>S_max</code> (prevents huge exponents), (2) divide by a "temperature" <code>T</code> and raise <code>e ≈ 2.718</code> to that power, and (3) divide each result by their sum.
    A <strong>high temperature</strong> (<code>T = 9.5</code> early in the game) keeps probabilities gentle near 25% because early leads are fragile; a <strong>low temperature</strong> (<code>T = 3.5</code> in the final round) makes a small score edge decisively favor the leader!
  </p>

  {eq_softmax}

  <div class="callout worked">
    <div class="callout-title">Worked Example #2 — Scoring a Real Round-11 Board Step-by-Step</div>
    <p style="margin-bottom:5px;">
      Suppose it is <strong>Round 11</strong> (<code>prog = 11/22 = 0.50 ⇒ w_eng = 2.65 − 0.425 = 2.225</code>, average demand multiplier <code>1.0</code>), Standard 15-VP Splendor, and it is <strong>Player 1's turn</strong>. Notice P2 has more visible VP (9 vs 8) — who is actually winning?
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
      <strong>Takeaway:</strong> Because <code>max_VP = 9</code>, temperature is <code>T = 9.5 − 0.35×9 = 6.35</code>. Sum of exponentials = <code>2.5368</code>. Dividing gives <code>[39.4%, 35.3%, 22.8%, 2.4%]</code>. Even though P2 leads on the scoreboard (9 VP), the solver correctly sees that <strong>P1 (39.4%)</strong> is actually slightly ahead thanks to stronger bonuses, active turn tempo, and being 1 card from a +3 VP Noble!
    </p>
  </div>
</section>

<section class="chapter-block">
  <div class="chap-kicker">Chapter 06 · Parallel Tree Search (is_mcts.rs)</div>
  <h1>4-Color Multi-Threaded SO-ISMCTS Explained</h1>

  <p>
    A static board score only looks at <em>right now</em> — it cannot see a clever 3-turn tactical sequence.
    <strong>Monte Carlo Tree Search (MCTS)</strong> works like a human grandmaster imagining <strong>1,600 fast practice games</strong> in their head:
    spend lots of simulations investigating promising moves, but keep peeking at unexplored moves in case a hidden gem lurks there!
  </p>

  <div class="figure">
    {fig_ismcts_tree()}
    <div class="fig-cap">
      <strong>Figure 6.1 — 4-Color Vector SO-ISMCTS (4 Threads × 400 Simulations ≈ 10 ms).</strong>
      Every edge stores a 4-number vector <code>[W₁, W₂, W₃, W₄]</code>. At P1's node, PUCT maximizes yellow (P1's win share); at P2's node, PUCT maximizes blue (P2's win share); and so on around the table.
    </div>
  </div>

  <h2>The PUCT Selection Formula — Unpacked Symbol-by-Symbol</h2>
  <p>
    At each step down the tree, the active player <code>p</code> picks the legal move <code>a*</code> maximizing <strong>Exploitation + Curiosity</strong>:
  </p>

  {eq_puct}

  <ul>
    <li><code>arg max</code> ("argument that maximizes"): simply means <em>"pick whichever legal move <code>a</code> produces the highest total score inside the brackets."</em></li>
    <li><code>Q_p(s,a)</code> (<strong>Exploitation</strong>): the average win rate <em>for active seat <code>p</code></em> across all past visits to edge <code>(s,a)</code> (defaults to <code>0.25</code> before first visit).</li>
    <li><code>c_puct = 1.45</code>: the global curiosity knob (higher explores more broadly; lower drills deeper on the leader).</li>
    <li><code>P(s,a)</code> (<strong>Policy Prior</strong>): an initial instinct probability (sum = 1) from <code>heuristic_action_priors</code>, or a <code>70% Neural + 30% Heuristic</code> blend when a PyTorch model is loaded.</li>
    <li><code>α_avail(s,a) = clamp(√avail / √(N_avail + 1), 0.4, 1.0)</code>: <strong>SO-ISMCTS availability damping</strong> so moves that only appear in rare shuffled worlds don't steal exploration from always-legal moves.</li>
    <li><code>√(N_avail + 1) / (1 + N(s,a))</code>: as total visits at the node grow, unvisited moves (<code>N = 0</code>) get a bigger bonus; once a move gets visited many times, its denominator <code>1 + N</code> shrinks its curiosity bonus so proven win rate <code>Q_p</code> takes over!</li>
  </ul>

  <div class="callout worked">
    <div class="callout-title">Worked Example #3 — Tracing 4 Live SO-ISMCTS Simulations With Exact Arithmetic</div>
    <p style="margin-bottom:4px;">
      At P1's root node, suppose 3 always-legal moves have priors: <strong>A: Buy T2-3</strong> (<code>P=0.52</code>), <strong>B: Take W+R+K</strong> (<code>P=0.30</code>), and <strong>C: Reserve T3</strong> (<code>P=0.18</code>). With <code>c_puct = 1.45</code> and <code>α_avail = 1.0</code>, watch how PUCT balances exploitation and exploration across 4 simulations:
    </p>
    <table style="margin:4px 0 5px 0;">
      <thead>
        <tr><th>Sim</th><th>√(N+1)</th><th>Move A (Buy T2-3)</th><th>Move B (Take W+R+K)</th><th>Move C (Reserve T3)</th><th>Chosen &amp; Backpropagated [P1..P4]</th></tr>
      </thead>
      <tbody>
        <tr><td class="num">1</td><td class="num">1.000</td><td class="num" style="color:#047857;">0.250+0.754 = 1.004 ★</td><td class="num">0.250+0.435 = 0.685</td><td class="num">0.250+0.261 = 0.511</td><td>Pick <strong>A</strong> → leaf returns <code>[0.44, 0.24, 0.20, 0.12]</code></td></tr>
        <tr><td class="num">2</td><td class="num">1.414</td><td class="num" style="color:#047857;">0.440+0.533 = 0.973 ★</td><td class="num">0.250+0.615 = 0.865</td><td class="num">0.250+0.369 = 0.619</td><td>Pick <strong>A</strong> → returns <code>[0.31, 0.32, 0.23, 0.14]</code> (Q_A→0.375)</td></tr>
        <tr><td class="num">3</td><td class="num">1.732</td><td class="num">0.375+0.435 = 0.810</td><td class="num" style="color:#047857;">0.250+0.753 = 1.003 ★</td><td class="num">0.250+0.452 = 0.702</td><td>Pick <strong>B</strong>! (A's bonus shrank) → <code>[0.26, 0.34, 0.25, 0.15]</code></td></tr>
        <tr><td class="num">4</td><td class="num">2.000</td><td class="num" style="color:#047857;">0.375+0.503 = 0.878 ★</td><td class="num">0.260+0.435 = 0.695</td><td class="num">0.250+0.522 = 0.772</td><td>Pick <strong>A</strong> again (B looked weak) → <code>[0.48, 0.22, 0.18, 0.12]</code></td></tr>
      </tbody>
    </table>
    <p style="margin-bottom:0;font-size:8.6pt;">
      <strong>Notice the magic:</strong> Sim 1 trusts the prior and tests A. Sim 2 confirms A after a strong 44% return. By Sim 3, A's <code>1/(1+N)</code> denominator drops its curiosity bonus enough that PUCT automatically checks B. When B only returns 26%, Sim 4 snaps right back to A (now <code>Q_A = 0.410</code> across 3 visits) — while C's curiosity climbs toward <code>0.772</code> so it will get checked next!
    </p>
  </div>

  <h2>Hybrid Leaf Evaluation &amp; 4-Thread Parallel Aggregation</h2>
  <p>
    When a simulation expands a brand-new leaf node, the engine blends a fast static evaluation with a <strong>policy-guided rollout</strong> (sampling moves proportional to sharpened priors <code>p²</code> for <code>14</code> plies heuristic / <code>8</code> plies neural) so sharp 2-turn combos are caught cleanly:
  </p>
  {eq_leaf}
  <p>
    Using Rust's <code>std::thread::scope</code>, <strong>4 parallel worker threads</strong> each grow an independent 400-simulation tree with distinct Fibonacci-hashed seeds (<code>0x9E3779B97F4A7C15</code>), then merge root visit counts and visit-weighted 4-player Q-vectors into one unified result — zero lock contention!
  </p>
</section>

<section class="chapter-block">
  <div class="chap-kicker">Chapter 07 · Equilibrium Mixing (cfr.rs)</div>
  <h1>4-Player Subgame DCFR, Regret-Matching+ &amp; QRE Mixing</h1>

  <p>
    Tree search alone puts nearly 100% of its visits on whichever single move looks 0.3% better. To transform raw tree search into an <strong>unexploitable mixed GTO strategy</strong>, <code>refine_with_4p_cfr()</code> builds a compact 3-ply counterplay subgame around the top <code>K ≤ 8</code> candidate moves (expanding Opponent +1's top 3 responses and Opponent +2's top 2 responses, with leaves blending <strong>65%</strong> deep IS-MCTS Q-anchor + <strong>35%</strong> immediate counter-response evaluation) and runs <strong>400 iterations of Discounted Regret-Matching+ (DCFR)</strong>.
  </p>

  <h2>What Is "Regret-Matching+" in Plain English?</h2>
  <p>
    Suppose you played a mix of moves today and averaged a <code>25.5%</code> win rate. Looking back, Move A would have won <code>26.6%</code> (so you have <code>+1.1%</code> <strong>positive regret</strong> for not playing Move A more!), while Move C would have won only <code>23.8%</code> (<code>−1.7%</code> regret — you're glad you didn't play it!).
    <strong>Regret-Matching+</strong> follows two beautifully simple rules:
    (1) floor negative cumulative regrets at <strong>zero</strong> (<code>max(0, ·)</code>) so a bad start never traps a move forever, and
    (2) on the next iteration, play every move <strong>in direct proportion to its positive cumulative regret</strong>!
    <strong>DCFR(1.5, 0, 2.0)</strong> (Brown &amp; Sandholm, 2019) adds gentle discounting <code>t^1.5 / (t^1.5 + 1)</code> on old regrets and quadratic recency weights <code>(t / (t+1))²</code> on the average strategy so convergence happens in just 400 fast iterations (~2 ms!):
  </p>

  {eq_dcfr}

  <div class="figure">
    {fig_dcfr_convergence()}
    <div class="fig-cap">
      <strong>Figure 7.1 — 4-Player DCFR Convergence &amp; Quantal Regularization.</strong>
      Cumulative regrets rapidly crush dominated lines to 0% while splitting weight across genuinely close equilibrium moves.
    </div>
  </div>

  <h2>Quantal-Regularized Equilibrium (QRE) Blending</h2>
  <p>
    On genuinely near-tied spots (e.g., two gem takes separated by just 0.5% win equity), pure finite-iteration DCFR can over-concentrate onto one winner. Blending <strong>55% DCFR + 45% QRE</strong> (a soft exponential with temperature <code>τ = 0.0055</code> that strictly zeroes out any move losing more than <code>2.5%</code> EV) yields clean, GTO Wizard–calibrated mixed frequencies:
  </p>

  {eq_qre}

  <div class="callout worked">
    <div class="callout-title">Worked Example #4 — Hand-Computing 4 DCFR Iterations + Final QRE GTO Mix</div>
    <p style="margin-bottom:4px;">
      Consider 3 Turn-1 moves with counterplay-adjusted win EVs: <strong>Take W+R+K</strong> (<code>26.6%</code>), <strong>Take U+R+K</strong> (<code>26.1%</code>, only 0.5% behind!), and <strong>Reserve T3</strong> (<code>23.8%</code>, 2.8% behind). Watch DCFR/RM+ and QRE work step by step:
    </p>
    <table style="margin:4px 0 5px 0;">
      <thead>
        <tr><th>Iter t</th><th>Current Mix σᵗ</th><th>u(σᵗ)</th><th>Inst. Regrets</th><th>Discounted R⁺ (floor 0)</th><th>Quad-Weighted Avg σ̄</th></tr>
      </thead>
      <tbody>
        <tr><td class="num">t=1</td><td class="num">[33.3, 33.3, 33.3]%</td><td class="num">25.50%</td><td class="num">[+1.10, +0.60, −1.70]%</td><td class="num">[1.10, 0.60, 0.00]%</td><td class="num">[33.3, 33.3, 33.3]%</td></tr>
        <tr><td class="num">t=2</td><td class="num">[64.7, 35.3,  0.0]%</td><td class="num">26.42%</td><td class="num">[+0.18, −0.32, −2.62]%</td><td class="num">[0.99, 0.12, 0.00]%</td><td class="num">[53.4, 34.6, 12.0]%</td></tr>
        <tr><td class="num">t=3</td><td class="num">[89.2, 10.8,  0.0]%</td><td class="num">26.55%</td><td class="num">[+0.05, −0.45, −2.75]%</td><td class="num">[0.88, 0.00, 0.00]%</td><td class="num">[69.4, 23.9,  6.6]%</td></tr>
        <tr><td class="num">t=4</td><td class="num">[100.,  0.0,  0.0]%</td><td class="num">26.60%</td><td class="num">[+0.00, −0.50, −2.80]%</td><td class="num">[0.79, 0.00, 0.00]%</td><td class="num">[79.7, 15.9,  4.4]%</td></tr>
      </tbody>
    </table>
    <p style="margin-bottom:0;font-size:8.6pt;">
      <strong>Final GTO Blend after t = 400:</strong>
      DCFR average converges to <code>[99.9%, 0.1%, 0.0%]</code>.
      For QRE (<code>τ = 0.0055</code>): Move A has gap <code>0% ⇒ e⁰ = 1.000</code>; Move B has gap <code>0.5% ⇒ e⁻⁰·⁰⁰⁵/⁰·⁰⁰⁵⁵ = 0.403</code>; Move C has gap <code>2.8% &gt; 2.5% ⇒ 0.000</code> (pruned!).
      Normalizing gives <code>q = [71.3%, 28.7%, 0.0%]</code>. Blending <code>0.55·DCFR + 0.45·QRE</code> outputs final GTO frequencies <strong><code>Take W+R+K: 87.0%</code></strong>, <strong><code>Take U+R+K: 13.0%</code></strong>, <strong><code>Reserve T3: 0.0%</code></strong> — with root EV <code>26.53%</code> and an ultra-tight <strong>ε-Nash gap of just <code>0.07%</code></strong>!
    </p>
  </div>
</section>

<section class="chapter-block">
  <div class="chap-kicker">Chapter 08 · Exact Endgame Solving (endgame.rs)</div>
  <h1>Exact &amp; PIMC-Maxⁿ Endgame Solver</h1>

  <p>
    Once the finish line is within 1–2 turns (<strong>final round</strong>, anyone at <strong>≥ 13 VP</strong>, or anyone within <strong>3 VP and 1 bonus of a City</strong>), sampling approximations aren't good enough — one missed forced win costs the entire game!
    Our dispatcher switches automatically to a deterministic <strong>Multi-Player Maxⁿ Solver</strong>.
  </p>

  <h2>How Maxⁿ Works &amp; Why Constant-Sum Payoffs Enable Instant Pruning</h2>
  <p>
    In <strong>Maxⁿ</strong> (Luckhardt &amp; Irani, 1986), every leaf returns a 4-tuple of win probabilities <code>[u₁, u₂, u₃, u₄]</code>. Walking back up the tree, whichever seat <code>p</code> moves at a node picks the child maximizing coordinate <code>u_p</code> and passes that child's <em>entire 4-tuple</em> upward.
    Normally multiplayer trees cannot prune branches — <strong>except when payoffs are non-negative and sum to 1.0!</strong>
    If player <code>p</code> has already found a branch giving them <code>b = 0.80</code>, then all three opponents combined cannot possibly score more than <code>1 − 0.80 = 0.20</code>. Even better: the instant any move proves a <strong>guaranteed win (<code>u_p = 1.00</code>)</strong>, no sibling can beat <code>1.00</code>, so <em>every remaining sibling subtree is pruned immediately</em>!
  </p>

  {eq_maxn}

  <div class="figure">
    {fig_maxn_pruning()}
    <div class="fig-cap">
      <strong>Figure 8.1 — Shallow Upper-Bound Pruning in Action.</strong>
      Ordering moves strongest-first via heuristic priors makes winning buys land first, slashing 75%–90% of the endgame tree instantly!
    </div>
  </div>

  <div class="callout worked">
    <div class="callout-title">Worked Example #5 — Tracing a Final-Round Exact Maxⁿ Proof</div>
    <p style="margin-bottom:4px;">
      It is the <strong>Final Round</strong>, zero hidden reserves remain (<code>num_dets = 1 ⇒ 100% Exact!</code>). P2 just hit 15 VP (with 9 purchased cards). It is P1's turn at <strong>12 VP (7 cards)</strong>, with P3 (11 VP) and P4 (10 VP) left to act:
    </p>
    <p style="margin-bottom:3px;"><span class="step-pill">Branch 1</span> P1 tries <code>Buy T3-1 (+3 VP)</code> → P1 reaches <strong>15 VP with 8 cards</strong> (beating P2's 9-card tie-breaker!). P3's best legal reply maxes at 14 VP; P4's best reply maxes at 13 VP. Terminal leaf returns <code>[1.00, 0.00, 0.00, 0.00]</code>!</p>
    <p style="margin-bottom:3px;"><span class="step-pill">Cutoff!</span> Back at P1's root, <code>best_val[P1] = 1.00 ≥ 0.9999</code> → <strong>immediate loop break!</strong> Maxⁿ never wastes a microsecond searching <code>Buy T2-4</code>, <code>Reserve</code>, or <code>Take Gems</code>.</p>
    <p style="margin-bottom:0;"><span class="step-pill">Result</span> Report tags <code>Buy T3-1</code> as <strong><code>Forced Win</code></strong> (100% GTO, 100.0% EV) — and if a Stronghold or Noble micro-phase occurs inside P1's turn, <code>endgame.rs</code> keeps <code>next_depth = depth</code> so multi-step turns never suffer horizon cutoffs! All solved subtrees are memoized in a transposition table keyed by <code>(infoset_hash, depth)</code> up to 120,000 entries.</p>
  </div>
</section>

<!-- ======================================================================= -->
<!-- PART IV: THE MACHINE LEARNING BRAIN FROM SCRATCH                        -->
<!-- ======================================================================= -->
<div class="part-banner">
  <span class="part-tag">Part IV · Machine Learning &amp; Neural Self-Play</span>
  <span class="part-name">PyTorch Residual Network, Self-Play RL &amp; Deep CFR From Scratch</span>
</div>

<section class="chapter-block" style="margin-top:6px;">
  <div class="chap-kicker">Chapter 09 · Neural Networks Unpacked (model.py &amp; nn_bridge.rs)</div>
  <h1>How the Neural Network Thinks, Learns &amp; Runs in Pure Rust</h1>

  <p>
    If you've never built a neural network before, strip away the hype: a neural network is simply a <strong>giant chain of weighted averages and "if-negative-make-zero" filters</strong> whose weights are nudged by calculus until its predictions match real Splendor games.
  </p>

  <h2>1. Every Building Block of <code>SplendorGTONet</code> Explained Simply</h2>
  <ul>
    <li><strong>Linear Layer (<code>Wx + b</code>):</strong> Takes an input list of numbers <code>x</code>, multiplies each by a learned importance weight <code>W</code>, sums them up, and adds a baseline bias <code>b</code>. Our first layer transforms the <code>224</code> board numbers into <code>256</code> hidden pattern detectors (e.g., <em>"is Seat 2 threatening a Ruby Noble?"</em>).</li>
    <li><strong>ReLU (<code>max(0, z)</code>):</strong> "Rectified Linear Unit." Literally replaces negative numbers with <code>0</code> and leaves positive numbers untouched! Without this simple bend, stacking 100 linear layers would mathematically collapse into 1 boring linear formula.</li>
    <li><strong>Residual Skip Connection (<code>ReLU(x + F(x))</code>):</strong> Instead of forcing each layer to re-memorize the entire board from scratch, a <strong>ResBlock</strong> adds its original input <code>x</code> directly onto its computed adjustment <code>F(x)</code>. That highway ("skip connection") lets gradients flow smoothly during training without vanishing!</li>
    <li><strong>Logits → Softmax:</strong> The network outputs raw unconstrained scores called <strong>logits</strong> (which can be negative or large); Softmax turns them into clean probabilities summing to 100%, masking illegal moves to zero probability first!</li>
  </ul>

  {eq_resblock}

  <div class="callout worked">
    <div class="callout-title">Worked Example #6 — Watching One Tiny 2-Neuron ResBlock Forward Pass</div>
    <p style="margin-bottom:0;">
      Suppose a mini hidden state is <code>x = [1.2, 0.4]</code>.
      <strong>Step 1 (fc1 + ReLU):</strong> First linear layer computes <code>W₁x + b₁ = [0.60, −0.80]</code>. ReLU zeroes the negative entry → <code>h = [0.60, 0.00]</code>.
      <strong>Step 2 (fc2):</strong> Second linear layer turns <code>h</code> into an adjustment <code>out = [−0.20, +0.50]</code>.
      <strong>Step 3 (Skip Add + ReLU):</strong> Add the original <code>x</code> back! <code>x + out = [1.2 − 0.20, 0.4 + 0.50] = [1.00, 0.90]</code>. Both are positive, so ReLU outputs <code>y = [1.00, 0.90]</code>!
      Our real <code>SplendorGTONet</code> performs this exact arithmetic at width <strong>256</strong> across <strong>2 ResBlocks</strong> in less than 0.2 milliseconds in pure Rust!
    </p>
  </div>

  <div class="figure">
    {fig_neural_architecture()}
    <div class="fig-cap">
      <strong>Figure 9.1 — <code>SplendorGTONet</code> Architecture &amp; 224-Float Seat-Rotated Input.</strong>
      Rotating player slots so relative seat <code>0</code> is ALWAYS the active player multiplies training data efficiency by 4× because one shared brain plays Seats 1, 2, 3, and 4 identically!
    </div>
  </div>

  <h2>2. Exact Breakdown of All 224 Input Features &amp; 256 Policy Outputs</h2>
  <table>
    <thead>
      <tr>
        <th style="width:13%;">Indices</th><th style="width:8%;">Size</th><th style="width:24%;">Feature Block</th><th style="width:55%;">Exact Normalized Inputs (<code>encode_features</code> in <code>eval.rs</code>)</th>
      </tr>
    </thead>
    <tbody>
      <tr><td class="num">0..16</td><td class="num">16</td><td>Global &amp; Bank</td><td>4 expansion flags (Cities, TP, Orient, SH), 5 bank gems (/7), bank gold (/5), round (/30), final_round flag, seat index (/3), 3 base deck counts (/40, /30, /20).</td></tr>
      <tr><td class="num">16..112</td><td class="num">96</td><td>4 Rotated Seats (4×24)</td><td>Per relative seat: 5 gems (/7), gold (/5), 5 bonuses (/6), VP (/15), cards (/15), double-golds (/3), reserve count (/3), best visible/own reserve VP (/5), min reserve deficit (/10), 5 Trading Post bits, unplaced strongholds (/3), claimed City bit.</td></tr>
      <tr><td class="num">112..184</td><td class="num">72</td><td>18 Board Slots (18×4)</td><td>Per slot (Base T1–T3 + Orient O1–O3): present bit, VP (/5), active token deficit (/10), signed Stronghold stack (+cnt/3 own, −cnt/3 opponent).</td></tr>
      <tr><td class="num">184..194</td><td class="num">10</td><td>5 Nobles (5×2)</td><td>Per slot: present bit, active player's bonus distance (/10).</td></tr>
      <tr><td class="num">194..218</td><td class="num">24</td><td>3 Cities (3×8)</td><td>Per slot: present bit, <code>points_req</code> (/17), 5 fixed bonus reqs (/6), <code>any_same_color</code> (/6).</td></tr>
      <tr><td class="num">218..224</td><td class="num">6</td><td>Race Context</td><td>Active gap to leader (/20), active total tokens (/10), all 4 rotated raw scores (/40).</td></tr>
    </tbody>
  </table>

  <p>
    Every legal action across all 4 expansions maps cleanly into the <strong>256-slot Policy &amp; Regret Head</strong> (<code>Action::policy_index</code>):
    <code>0..32</code> TakeDistinct (5-bit mask), <code>32..37</code> TakeTwo, <code>37..55</code> ReserveVisible, <code>55..61</code> ReserveDeck, <code>61..97</code> BuyVisible (×2 DoubleGold flag), <code>97..103</code> BuyReserved, <code>103..109</code> TP Bonus Gem, <code>109..114</code> PairSatchel, <code>114..132</code> CascadeTake, <code>132..137</code> ReserveNoble, <code>137..173</code> Place/Remove Stronghold, <code>173..228</code> Move/Pass Stronghold, <code>228..247</code> ConquestBuy/Skip, and <code>247..256</code> Discard / Claim Noble / Claim City / Pass.
  </p>

  <h2>3. How Self-Play RL &amp; Deep CFR Train the Weights (AlphaZero Style)</h2>
  <div class="figure">
    {fig_selfplay_loop()}
    <div class="fig-cap">
      <strong>Figure 9.2 — Closed Self-Play Improvement Cycle on Apple Silicon MPS.</strong>
      Rust plays full 4-player games across randomized expansion mixes, saving <code>(224 features, GTO mix π, CFR regrets r, 4-player outcome z₄)</code>. PyTorch updates weights via AdamW (<code>lr = 1.5e-3</code>) with linear recency weighting <code>w_g = g</code> so newer stronger generations dominate.
    </div>
  </div>

  <ul>
    <li><strong>What Cross-Entropy Loss (<code>−Σ π log p̂</code>) means:</strong> If the solver's true GTO target says <em>"Buy T2-3 80% of the time"</em> and the neural net only predicted <code>10%</code>, <code>−log(0.10)</code> is a huge penalty; when the net predicts <code>80%</code>, the penalty reaches its minimum!</li>
    <li><strong>What Smooth-L1 Loss means:</strong> Measures how far predicted regrets <code>r̂</code> are from true CFR regrets <code>r</code> — quadratic for tiny errors (smooth tuning) and linear for big outliers (prevents exploding gradients).</li>
  </ul>

  {eq_loss_rl}

  <p>
    After Self-Play RL finishes, <code>train_deep_cfr.py</code> runs a <strong>Deep CFR Advantage Refinement</strong> stage that explicitly forces the Regret Head's positive Regret-Matching+ distribution <code>ReLU(r̂) / Σ ReLU(r̂)</code> to align directly with the converged GTO mix <code>π</code>:
  </p>

  {eq_loss_dcfr}

  <p>
    Finally, <code>export_weights.py</code> exports every layer's exact <code>float32</code> matrices into a ~4.2 MB JSON file (<code>splendor_gto_latest.json</code> / <code>splendor_deep_cfr.json</code>). Rust's <code>nn_bridge.rs</code> loads that JSON directly into RAM with <strong>zero Python/C++ FFI overhead</strong>, blending <strong>70% neural policy + 30% heuristic</strong> in PUCT and <strong>75% neural value + 25% heuristic</strong> at leaves!
  </p>
</section>

<!-- ======================================================================= -->
<!-- PART V: STUDIO ARCHITECTURE, PRACTICAL GUIDE & COMPLETE GLOSSARY        -->
<!-- ======================================================================= -->
<div class="part-banner">
  <span class="part-tag">Part V · Studio Engineering &amp; Reference</span>
  <span class="part-name">End-to-End Architecture, Reading the ML Coach &amp; Complete Glossary</span>
</div>

<section class="chapter-block" style="margin-top:6px;">
  <div class="chap-kicker">Chapter 10 · Engineering, UI &amp; CLI Cookbook</div>
  <h1>Inside Splendor GTO Studio: Server, Replay, Coach &amp; Commands</h1>

  <div class="figure">
    {fig_system_architecture()}
    <div class="fig-cap">
      <strong>Figure 10.1 — Full 3-Tier Runtime Architecture.</strong>
      The zero-dependency Rust HTTP/1.1 server serves the React UI, all 165 real card scans, range-streamed video/PDF assets, and sub-15ms JSON solver endpoints on <code>http://127.0.0.1:8787</code>.
    </div>
  </div>

  <h2>The Three Hot-Swappable Coach Brains (<code>POST /api/model/select</code>)</h2>
  <table>
    <thead>
      <tr><th style="width:23%;">Dropdown Selection</th><th style="width:26%;">Model File Loaded</th><th style="width:51%;">Behavior &amp; Best Use Case</th></tr>
    </thead>
    <tbody>
      <tr><td><strong>Hybrid GTO (Rust)</strong></td><td><code>None</code> (Pure <code>eval.rs</code>)</td><td>Fastest (~10 ms), <strong>83.3% Arena win rate</strong> across all expansions, pure calibrated Splendor economics + SO-ISMCTS + DCFR + Maxⁿ.</td></tr>
      <tr><td><strong>PyTorch Self-Play RL</strong></td><td><code>splendor_gto_latest.json</code></td><td>Multi-generation AlphaZero-style ResNet trained on MPS; 70% NN policy + 75% NN value blended with Rust search.</td></tr>
      <tr><td><strong>PyTorch Deep CFR Net</strong></td><td><code>splendor_deep_cfr.json</code></td><td>Regret-aligned checkpoint whose advantage head is explicitly trained to reproduce converged 4-player RM+ mixed strategies.</td></tr>
    </tbody>
  </table>

  <h2>How Key Studio Features Work Under the Hood</h2>
  <ul>
    <li><strong>Plain-English ML Coach (<code>build_coach_explanation</code> in <code>hybrid.rs</code>):</strong> Inspects the winning action — simulates which visible/reserved card's deficit drops most, detects opponent blocking (deficit ≤ 2), peeks 1 step ahead for Noble/City/Trading Post/Final-Round triggers, compares EV gap against Move #2, and paints glowing gold rings &amp; frequency badges straight onto the board cards and chips.</li>
    <li><strong>Live Move Grader:</strong> Compares your manual click against the pre-move equilibrium report using exact <strong>ΔEV win-rate loss</strong>:
      <span class="badge green">Best (0.0%–0.5%)</span>
      <span class="badge">Good (0.5%–1.5%)</span>
      <span class="badge gold">Inaccuracy (1.5%–3.5%)</span>
      <span class="badge red">Blunder (&gt;3.5% EV lost)</span>.
    </li>
    <li><strong>Non-Destructive Time-Travel Replay (<code>/api/game/seek</code>):</strong> Every state transition appends a full snapshot plus acquisition ledger length into <code>session.timeline</code>. Scrubbing with <code>⏮ ◀◀ ◀ [slider] ▶ ▶▶ ⏭</code> or <code>←</code>/<code>→</code> arrow keys moves <code>session.cursor</code> without erasing future history; making a new move from an earlier turn cleanly forks a new timeline branch!</li>
    <li><strong>Zero-Bounce Auto-Play &amp; VP/Card Inspector:</strong> Fixed-height turn ribbons (<code>42px</code>), fixed coach/grade slots, and scrollable <code>256px</code> player cards keep <strong>0 px vertical layout shift</strong> during rapid 4p GTO Auto-Play, while clicking <code>VP &amp; Cards ↗</code> inspects every player's VP breakdown, overlapped card stacks, and round-by-round purchase history.</li>
  </ul>

  <h2>Complete Terminal Cookbook (<code>/Users/mlyin/.gemini/antigravity/scratch/splendor-solver</code>)</h2>
<pre># 1. Verify all 7 Rust rules &amp; solver correctness unit tests
cd engine &amp;&amp; cargo test --release

# 2. Run 4-player Hybrid GTO Arena benchmark across all 4 expansions simultaneously
./target/release/splendor-cli arena --games 12 --sims 400 --expansions all

# 3. Train new PyTorch Self-Play RL generations on Apple Silicon MPS GPU
cd ../training &amp;&amp; .venv/bin/python train_selfplay.py \\
    --generations 4 --games-per-gen 12 --sims 200 --epochs 8 --expansions mixed

# 4. Run Deep CFR Advantage &amp; RM+ Strategy Alignment Refiner
.venv/bin/python train_deep_cfr.py \\
    --data-dir models/data --ckpt models/splendor_gto_latest.pt \\
    --out models/splendor_deep_cfr.json --epochs 12

# 5. Launch the Splendor GTO Studio server
cd ../engine &amp;&amp; ./target/release/splendor-server --port 8787 --web-dist ../web/dist</pre>
</section>

<section class="chapter-block">
  <div class="chap-kicker">Chapter 11 · Zero-Jargon Dictionary</div>
  <h1>Plain-English Glossary of Every Math Symbol &amp; Technical Term</h1>

  <table class="allow-break">
    <thead>
      <tr><th style="width:22%;">Symbol / Term</th><th style="width:78%;">Plain-English Meaning</th></tr>
    </thead>
    <tbody>
      <tr><td><strong>Δ³ (4p Simplex)</strong></td><td>The 3D tetrahedron of all valid 4-player win probability vectors <code>(v₁, v₂, v₃, v₄)</code> where each is ≥ 0 and they sum to 100%.</td></tr>
      <tr><td><strong>GTO / ε-Nash</strong></td><td>Game Theory Optimal: a mixed strategy where no player can gain more than a tiny sliver <code>ε</code> (e.g. 0.1%) by deviating unilaterally.</td></tr>
      <tr><td><strong>EV &amp; ΔEV</strong></td><td><strong>Expected Value</strong> = your expected % chance to win the 4-player game. <strong>ΔEV</strong> = how much win % a move loses compared to the #1 best move (0.0% = optimal).</td></tr>
      <tr><td><strong>σ / σ̄ (Sigma)</strong></td><td>A probability distribution ("mix") over your legal actions. <code>σ̄</code> with a bar means the <em>converged average strategy</em> across DCFR iterations.</td></tr>
      <tr><td><strong>I_p (Info Set)</strong></td><td>Everything player <code>p</code> can legally observe — all possible hidden deck/hand shuffles that look identical to player <code>p</code>.</td></tr>
      <tr><td><strong>Determinization (w)</strong></td><td>One randomly shuffled, card-conserving "parallel universe" drawn from <code>I_p</code> by shuffling only unknown decks and opponent blind reserves.</td></tr>
      <tr><td><strong>Strategy Fusion</strong></td><td>A bug where naive solvers assume you can pick different moves in hidden worlds you can't actually tell apart; cured by SO-ISMCTS.</td></tr>
      <tr><td><strong>SO-ISMCTS</strong></td><td>Single-Observer Information-Set Monte Carlo Tree Search — shares one infoset tree across determinized worlds with availability damping.</td></tr>
      <tr><td><strong>arg max</strong></td><td>"Argument of the maximum": return the <em>move itself</em> that achieves the highest score, not the score number.</td></tr>
      <tr><td><strong>PUCT</strong></td><td>Predictor + Upper Confidence Bound for Trees — formula combining empirical win rate <code>Q_p</code> with a prior-weighted curiosity bonus.</td></tr>
      <tr><td><strong>PV (Principal Var.)</strong></td><td>The single most-visited sequence of future moves down the search tree (the solver's predicted main line).</td></tr>
      <tr><td><strong>CFR / DCFR / RM+</strong></td><td>Counterfactual Regret Minimization (with Discounting &amp; zero-floor Regret-Matching+) — iteratively turns regrets into unexploitable mixed GTO frequencies.</td></tr>
      <tr><td><strong>QRE (τ)</strong></td><td>Quantal-Regularized Equilibrium — smooth exponential weighting with temperature <code>τ = 0.0055</code> that preserves clean mixing on close spots while zeroing blunders.</td></tr>
      <tr><td><strong>Maxⁿ</strong></td><td>Multiplayer generalization of Minimax: backs up 4-element win vectors where each seat maximizes its own coordinate.</td></tr>
      <tr><td><strong>Transposition Table</strong></td><td>Fast RAM cache keyed by <code>(infoset_hash, depth)</code> so identical board states reached via different move orders aren't re-solved twice.</td></tr>
      <tr><td><strong>Softmax / Logits</strong></td><td>Converts raw unconstrained scores (<em>logits</em>) via <code>e^(x/T) / Σ e^(x/T)</code> into clean probabilities summing to 100%.</td></tr>
      <tr><td><strong>ReLU &amp; ResBlock</strong></td><td><code>ReLU(z) = max(0, z)</code> adds nonlinearity; a <code>ResBlock</code> adds a skip shortcut <code>ReLU(x + F(x))</code> so deep networks train smoothly.</td></tr>
      <tr><td><strong>Cross-Entropy (CE)</strong></td><td>Standard probability training loss (<code>−Σ target · log(pred)</code>); minimized when the network's predicted probabilities match the GTO target distribution.</td></tr>
      <tr><td><strong>Smooth-L1 Loss</strong></td><td>Regression loss used on the Deep CFR regret head — smooth like squared error near 0, robust like absolute error on large outliers.</td></tr>
      <tr><td><strong>MPS / Zero-FFI</strong></td><td><strong>MPS</strong> = Apple Silicon Metal GPU acceleration in PyTorch. <strong>Zero-FFI</strong> = pure Rust executes exported JSON weights directly with zero Python runtime needed.</td></tr>
    </tbody>
  </table>
</section>

</body>
</html>
"""


def main() -> None:
    html = build_html()
    HTML_OUT.write_text(html, encoding="utf-8")
    print(f"Wrote HTML handbook -> {HTML_OUT} ({len(html)/1024:.1f} KB)")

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
    print(f"Compiled PDF -> {PDF_OUT} ({PDF_OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
