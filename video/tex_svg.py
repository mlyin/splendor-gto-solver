"""
Renders crisp Computer Modern LaTeX math strings into clean SVG vector paths via
matplotlib.mathtext, then loads them as native Manim SVGMobjects so `Write()`,
`Create()`, `Transform()`, and per-term color coding work identically to MathTex
with zero TeXLive / MacTeX installation required.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from manim import SVGMobject, VGroup, RIGHT, WHITE

CACHE_DIR = Path(__file__).resolve().parent / "cache" / "tex"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def _svg_pt_height(svg_path: Path) -> float:
    head = svg_path.read_text(errors="ignore")[:1200]
    m = re.search(r'height="([0-9.]+)pt"', head)
    if m:
        return float(m.group(1))
    return 24.0


def _render_latex_svg(expr: str) -> Path:
    key = hashlib.sha256(expr.encode("utf-8")).hexdigest()[:16]
    out = CACHE_DIR / f"eq_{key}.svg"
    if out.exists():
        return out

    plt.rcParams["mathtext.fontset"] = "cm"
    plt.rcParams["svg.fonttype"] = "path"

    fig = plt.figure(figsize=(8, 1.5), dpi=300)
    fig.patch.set_visible(False)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.patch.set_visible(False)
    ax.axis("off")
    text_str = expr if (expr.startswith("$") and expr.endswith("$")) else f"${expr}$"
    ax.text(
        0.5,
        0.5,
        text_str,
        fontsize=28,
        ha="center",
        va="center",
        color="white",
    )
    fig.savefig(
        out,
        format="svg",
        transparent=True,
        bbox_inches="tight",
        pad_inches=0.04,
    )
    plt.close(fig)

    # Belt-and-suspenders: strip any empty figure/axes background <g id="patch_..."> rectangles
    svg_txt = out.read_text(encoding="utf-8")
    svg_txt = re.sub(r'<g id="patch_\d+">.*?</g>', "", svg_txt, flags=re.DOTALL)
    out.write_text(svg_txt, encoding="utf-8")
    return out


def cm_tex(expr: str, color=WHITE, height: float = 0.52) -> SVGMobject:
    """Create a single Computer Modern LaTeX SVGMobject styled in 3Blue1Brown look."""
    svg_path = _render_latex_svg(expr)
    mob = SVGMobject(str(svg_path))
    mob.set_fill(color=color, opacity=1.0)
    mob.set_stroke(color=color, width=0.0, opacity=0.0)
    mob.scale_to_fit_height(height)
    return mob


def cm_tex_parts(
    parts: list[tuple[str, str]],
    height: float = 0.46,
    buff: float = 0.14,
    max_width: float = 11.6,
) -> VGroup:
    """
    Create a color-coded multi-part Computer Modern equation VGroup with balanced
    relative heights and guaranteed safe-width fitting.
    """
    group = VGroup()
    for expr, col in parts:
        stripped = expr.strip()
        if stripped == "-":
            m = cm_tex(expr, color=col, height=height)
            m.scale_to_fit_width(height * 0.50)
            group.add(m)
            continue
        if r"\frac" in stripped and r"\sum" in stripped:
            h = height * 2.25
        elif r"\sum" in stripped:
            h = height * 1.95
        elif r"\frac" in stripped:
            h = height * 1.65
        elif stripped in {"+", r"\times", r"\longrightarrow", r"\Longrightarrow"}:
            h = height * 0.58
        elif stripped in {"w", "x", "v", "u"}:
            h = height * 0.56
        elif stripped in {"= 1", ")", "]", r"),\quad"}:
            h = height * 0.78
        else:
            h = height
        m = cm_tex(expr, color=col, height=h)
        group.add(m)
    group.arrange(RIGHT, buff=buff)
    if group.width > max_width:
        group.scale_to_fit_width(max_width)
    return group
