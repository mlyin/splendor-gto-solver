#!/usr/bin/env python3
"""Render 5 complete dark-editorial 1080x1350 swipeable visual carousels
for the 4-Player Splendor Hybrid GTO Solver & 100,000-Game Study.

Strictly grounded in docs/study_100k_results.json, docs/gto_showcase_game.json,
and verified t3_reserve_probe / t3_breakdown Rust telemetry.
Uses real physical Splendor card scans (strict 5:7 portrait ratio for dev cards,
1:1 for nobles, circular masks for gem tokens) and Arial Bold / Arial fonts
(zero missing unicode glyphs).
"""

import io
import json
import math
import os
import textwrap
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont

BASE = "/Users/mlyin/.gemini/antigravity/scratch/splendor-solver"
DOCS = os.path.join(BASE, "docs")
CARDS = os.path.join(BASE, "web/public/cards")
OUT_ROOT = os.path.join(BASE, "overnight_pack/carousels")

with open(os.path.join(DOCS, "study_100k_results.json"), "r") as f:
    D = json.load(f)
with open(os.path.join(DOCS, "gto_showcase_game.json"), "r") as f:
    GAME = json.load(f)

W, H = 1080, 1350

# Dark-Editorial Quant Palette
BG = (11, 16, 27)        # #0B101B
BG_HEX = "#0B101B"
PANEL = (18, 26, 45)     # #121A2D
PANEL_HEX = "#121A2D"
PANEL2 = (23, 34, 58)    # #17223A
BORDER = (40, 56, 87)    # #283857
BORDER_HEX = "#283857"
TEXT = (241, 245, 249)   # #F1F5F9
TEXT_HEX = "#F1F5F9"
MUTED = (148, 163, 184)  # #94A3B8
MUTED_HEX = "#94A3B8"
GOLD = (244, 208, 63)    # #F4D03F
GOLD_HEX = "#F4D03F"
CYAN = (88, 196, 221)    # #58C4DD
CYAN_HEX = "#58C4DD"
GREEN = (52, 211, 153)   # #34D399
GREEN_HEX = "#34D399"
CORAL = (251, 113, 133)  # #FB7185
CORAL_HEX = "#FB7185"
VIOLET = (177, 137, 198) # #B189C6
VIOLET_HEX = "#B189C6"
AMBER = (245, 158, 11)   # #F59E0B
AMBER_HEX = "#F59E0B"
SLATE = (71, 85, 105)    # #475569
SLATE_HEX = "#475569"
BLUE = (96, 165, 250)    # #60A5FA
BLUE_HEX = "#60A5FA"
DARK = (7, 11, 20)

FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_REG = "/System/Library/Fonts/Supplemental/Arial.ttf"
_font_cache = {}

def F(size, bold=False):
    key = (size, bold)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
    return _font_cache[key]

plt.rcParams.update({
    "figure.facecolor": PANEL_HEX,
    "axes.facecolor": PANEL_HEX,
    "axes.edgecolor": BORDER_HEX,
    "axes.labelcolor": TEXT_HEX,
    "text.color": TEXT_HEX,
    "xtick.color": TEXT_HEX,
    "ytick.color": TEXT_HEX,
    "grid.color": "#1E293B",
    "grid.alpha": 0.75,
    "font.family": "Arial",
    "axes.titleweight": "bold",
})

# ============================================================================
# DRAWING PRIMITIVES & ASSET HELPERS
# ============================================================================

def new_canvas(accent=GOLD):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # Subtle top ambient glow strip
    d.rectangle((0, 0, W, 10), fill=accent)
    # Subtle corner grid accent lines
    d.line((60, 1252, W - 60, 1252), fill=BORDER, width=2)
    return im, d

def rrect(d, box, r=18, fill=PANEL, outline=BORDER, width=2):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)

def text_w(d, txt, font):
    bb = d.textbbox((0, 0), txt, font=font)
    return bb[2] - bb[0]

def text_h(d, txt, font):
    bb = d.textbbox((0, 0), txt, font=font)
    return bb[3] - bb[1]

def wrap_lines(d, txt, font, max_w):
    """Exact pixel-width word wrapper so text NEVER overflows a container."""
    words = txt.split()
    lines = []
    cur = ""
    for w in words:
        test = w if not cur else f"{cur} {w}"
        if text_w(d, test, font) <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def draw_wrapped(d, x, y, max_w, txt, size=26, color=TEXT, bold=False, line_gap=10, align="left"):
    font = F(size, bold)
    lines = []
    for para in txt.split("\n"):
        if not para.strip():
            lines.append("")
        else:
            lines.extend(wrap_lines(d, para, font, max_w))
    cy = y
    line_h = size + line_gap
    for ln in lines:
        if ln:
            lw = text_w(d, ln, font)
            lx = x if align == "left" else (x + (max_w - lw) // 2 if align == "center" else x + max_w - lw)
            d.text((lx, cy), ln, font=font, fill=color)
        cy += line_h
    return cy

def draw_header(d, kicker, slide_idx, total_slides, accent=GOLD):
    # Kicker pill
    k_txt = kicker.upper()
    kf = F(20, True)
    kw = text_w(d, k_txt, kf) + 34
    rrect(d, (60, 38, 60 + kw, 78), r=14, fill=PANEL2, outline=accent, width=2)
    d.text((77, 47), k_txt, font=kf, fill=accent)

    # Slide counter right
    cnt_txt = f"{slide_idx:02d} / {total_slides:02d}"
    cf = F(22, True)
    cw = text_w(d, cnt_txt, cf)
    d.text((W - 60 - cw, 46), cnt_txt, font=cf, fill=MUTED)

def draw_title(d, title, subtitle=None, y=102, title_size=50, accent=GOLD):
    end_y = draw_wrapped(d, 60, y, W - 120, title, size=title_size, color=TEXT, bold=True, line_gap=10)
    if subtitle:
        end_y = draw_wrapped(d, 60, end_y + 8, W - 120, subtitle, size=25, color=MUTED, bold=False, line_gap=8)
    return end_y

def draw_footer(d, slide_idx, total_slides, accent=GOLD, brand="4-PLAYER SPLENDOR GTO STUDY", right_cta="SWIPE ->"):
    bf = F(19, True)
    d.text((60, 1276), brand, font=bf, fill=MUTED)

    # Center progress dots
    dot_r = 6
    dot_gap = 22
    total_w = (total_slides - 1) * dot_gap
    start_x = W // 2 - total_w // 2
    cy = 1288
    for i in range(1, total_slides + 1):
        cx = start_x + (i - 1) * dot_gap
        if i == slide_idx:
            d.rounded_rectangle((cx - 12, cy - 6, cx + 12, cy + 6), radius=6, fill=accent)
        else:
            d.ellipse((cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r), fill=BORDER)

    rf = F(20, True)
    rw = text_w(d, right_cta, rf)
    d.text((W - 60 - rw, 1275), right_cta, font=rf, fill=accent)

def draw_insight_box(d, y, h, title, body, accent=GOLD, title_size=26, body_size=24):
    rrect(d, (60, y, W - 60, y + h), r=20, fill=PANEL, outline=BORDER, width=2)
    d.rounded_rectangle((62, y + 2, 74, y + h - 2), radius=6, fill=accent)
    ty = draw_wrapped(d, 98, y + 22, W - 180, title, size=title_size, color=accent, bold=True, line_gap=6)
    draw_wrapped(d, 98, ty + 6, W - 180, body, size=body_size, color=TEXT, bold=False, line_gap=8)

def paste_card(im, d, rel_path, x, y, w, outline=GOLD, outline_w=3, ratio_5_7=True):
    """Paste a real card image preserving exact 5:7 (dev) or 1:1 (noble) ratio."""
    full = os.path.join(CARDS, rel_path)
    cim = Image.open(full).convert("RGB")
    if ratio_5_7:
        h = int(round(w * 7 / 5))
    else:
        h = int(round(w * cim.height / cim.width))
    cim = cim.resize((w, h), Image.Resampling.LANCZOS)
    # Soft drop shadow
    rrect(d, (x + 6, y + 8, x + w + 6, y + h + 8), r=12, fill=(4, 7, 14), outline=None)
    im.paste(cim, (x, y))
    if outline:
        d.rectangle((x, y, x + w, y + h), outline=outline, width=outline_w)
    return h

def paste_token(im, d, color_name, cx, cy, size=88, ring=None, ring_w=4):
    full = os.path.join(CARDS, f"tokens/{color_name}.jpg")
    tim = Image.open(full).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((2, 2, size - 3, size - 3), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(tim, (0, 0), mask)
    x0, y0 = cx - size // 2, cy - size // 2
    im.paste(out, (x0, y0), out)
    if ring:
        d.ellipse((x0 - 3, y0 - 3, x0 + size + 3, y0 + size + 3), outline=ring, width=ring_w)

def fig_to_pil(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=200, facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).convert("RGB")

def paste_mpl_panel(im, d, fig, x, y, w, h, border=BORDER):
    chart = fig_to_pil(fig).resize((w - 16, h - 16), Image.Resampling.LANCZOS)
    rrect(d, (x, y, x + w, y + h), r=20, fill=PANEL, outline=border, width=2)
    im.paste(chart, (x + 8, y + 8))

def style_mpl_ax(ax, grid_axis="x"):
    ax.set_facecolor(PANEL_HEX)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        ax.spines[sp].set_color(BORDER_HEX)
        ax.spines[sp].set_linewidth(1.3)
    if grid_axis:
        ax.grid(axis=grid_axis, linestyle="--", linewidth=0.9, alpha=0.55)
        ax.set_axisbelow(True)

def draw_kpi_row(d, y, h, items):
    """Draw 2 or 3 crisp KPI cards across x=60..1020."""
    n = len(items)
    gap = 22
    cw = (W - 120 - gap * (n - 1)) // n
    for i, (num, lbl, sub, col) in enumerate(items):
        x = 60 + i * (cw + gap)
        rrect(d, (x, y, x + cw, y + h), r=18, fill=PANEL, outline=BORDER, width=2)
        d.rectangle((x + 2, y + 2, x + cw - 2, y + 10), fill=col)
        nf = F(48 if n == 2 else 42, True)
        d.text((x + 24, y + 24), num, font=nf, fill=col)
        draw_wrapped(d, x + 24, y + (88 if n == 2 else 82), cw - 48, lbl, size=22, color=TEXT, bold=True, line_gap=4)
        if sub:
            draw_wrapped(d, x + 24, y + h - 58, cw - 48, sub, size=18, color=MUTED, bold=False, line_gap=4)

def save_slide(im, folder, filename):
    dpath = os.path.join(OUT_ROOT, folder)
    os.makedirs(dpath, exist_ok=True)
    out = os.path.join(dpath, filename)
    im.save(out, format="PNG", optimize=True)
    return out


# ============================================================================
# CAROUSEL 1: 6 Rules to Beat Everyone at 4-Player Splendor (40,072 GTO Turns)
# ============================================================================
def build_carousel_01():
    folder = "carousel_01_six_gto_rules"
    total = 8
    paths = []

    # Slide 1: Cover
    im, d = new_canvas(GOLD)
    draw_header(d, "4-Player Splendor GTO Playbook", 1, total, GOLD)
    d.rectangle((60, 118, 72, 376), fill=GOLD)
    draw_wrapped(d, 96, 116, 920, "6 Rules to Beat\nEveryone at\n4-Player Splendor", size=68, color=TEXT, bold=True, line_gap=10)
    draw_wrapped(d, 96, 392, 920, "Extracted from 40,072 real Hybrid IS-MCTS + RM+ solver turns & 100,000 simulated games.", size=27, color=MUTED, line_gap=10)

    # Real Splendor card showcase row (strict 5:7 + 1:1)
    rrect(d, (60, 510, W - 60, 910), r=24, fill=PANEL, outline=BORDER, width=2)
    paste_card(im, d, "dev/88.jpg", 108, 548, 200, outline=GOLD, outline_w=3)
    paste_card(im, d, "dev/67.jpg", 342, 548, 200, outline=CYAN, outline_w=3)
    paste_card(im, d, "dev/0.jpg", 576, 548, 200, outline=GREEN, outline_w=3)
    paste_card(im, d, "nobles/0.jpg", 808, 590, 174, outline=VIOLET, outline_w=3, ratio_5_7=False)
    # Token strip under cards
    for idx, tname in enumerate(["white", "blue", "green", "red", "black", "gold"]):
        paste_token(im, d, tname, 165 + idx * 150, 862, size=58, ring=GOLD if tname == "gold" else BORDER, ring_w=3)

    draw_kpi_row(d, 945, 265, [
        ("40,072", "Real GTO Turns", "360 pure 4p mirror games", GOLD),
        ("100,000", "Fast Strategy Games", "400k seats in 3.12s Rust", CYAN),
        ("44.0%", "Championship WR", "vs 25% parity (+24 pp vs 1-ply)", GREEN),
    ])
    draw_footer(d, 1, total, GOLD)
    paths.append(save_slide(im, folder, "slide_01_cover.png"))

    # Slide 2: Rule 1 — Open With 3 Board-Hot Gems
    im, d = new_canvas(GOLD)
    draw_header(d, "Rule 01 of 06  ·  Opening Script", 2, total, GOLD)
    draw_title(d, "Open With 3 Board-Hot Gems\n(93.1% of P1 Turns)",
               "Taking 2 gems instead of 3 gives up 33.3% immediate token intake.", y=102, title_size=48)

    t1 = D["gto_selfplay"]["p1_turn1"]
    fig, ax = plt.subplots(figsize=(9.2, 5.2))
    labels = ["Take 3\n(Board-Hot)", "Take 3\n(Off-Color)", "Take 2\nSame Color", "Reserve\nTier 2", "Reserve\nTier 1 / 3", "Blind\nReserve"]
    vals = [t1[0]["pct"], t1[1]["pct"], t1[2]["pct"], t1[4]["pct"], t1[3]["pct"] + t1[5]["pct"], t1[6]["pct"]]
    cols = [GOLD_HEX, CYAN_HEX, AMBER_HEX, CORAL_HEX, CORAL_HEX, SLATE_HEX]
    y_pos = np.arange(len(labels))[::-1]
    style_mpl_ax(ax, "x")
    bars = ax.barh(y_pos, [max(v, 0.35) for v in vals], color=cols, height=0.60)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=13.5, fontweight="bold")
    ax.set_xlim(0, 112)
    ax.set_xlabel("% of Player 1 Turn-1 Decisions (360 Pure GTO Games)", fontsize=12.5, color=MUTED_HEX)
    ax.set_title("Player 1 Turn-1 Action Distribution", fontsize=16, color=TEXT_HEX, loc="left", pad=12)
    for b, v in zip(bars, vals):
        ax.text(max(v, 0.35) + 1.8, b.get_y() + b.get_height() / 2, f"{v:.1f}%",
                va="center", ha="left", fontsize=14, fontweight="bold",
                color=GOLD_HEX if v > 50 else (CORAL_HEX if v == 0 else TEXT_HEX))
    plt.tight_layout(pad=1.2)
    paste_mpl_panel(im, d, fig, 60, 290, W - 120, 560, border=GOLD)

    draw_insight_box(d, 882, 336,
                     "THE RULE: SCAN T1/T2 COSTS + NOBLES FIRST",
                     "98.9% of P1 openings take 3 distinct gems (93.1% hitting at least 2 of the top-3 visible board-demand colors).\n\nP1's first purchase lands at avg Round 4.38 (61.1% Tier 1, 38.9% non-Tier-1 · avg 4.91 printed gems).",
                     accent=GOLD, title_size=26, body_size=24)
    draw_footer(d, 2, total, GOLD)
    paths.append(save_slide(im, folder, "slide_02_rule1_turn1.png"))

    # Slide 3: Rule 2 — Build ~5 Focused T1s, Pivot Hard to T2
    im, d = new_canvas(CYAN)
    draw_header(d, "Rule 02 of 06  ·  Engine Anatomy", 3, total, CYAN)
    draw_title(d, "Build ~5 Focused T1s,\nThen Pivot Hard to Tier 2",
               "Stack 1–2 core colors instead of spreading a weak rainbow engine.", y=102, title_size=48)

    # Visual Anatomy Panel with real cards
    rrect(d, (60, 290, W - 60, 610), r=20, fill=PANEL, outline=CYAN, width=2)
    d.text((92, 312), "AVERAGE PURE HYBRID WINNER TABLEAU (15.73 VP · ~27.8 ROUNDS)", font=F(21, True), fill=CYAN)
    cols_specs = [
        ("dev/14.jpg", "4.93", "Tier-1 Cards", "Cheap engine discounts", GREEN),
        ("dev/67.jpg", "5.13", "Tier-2 Cards", "Core VP + color backbone", CYAN),
        ("dev/88.jpg", "1.00", "Tier-3 Cards", "Endgame finisher burst", GOLD),
    ]
    for i, (cp, val, ttl, sub, col) in enumerate(cols_specs):
        bx = 92 + i * 308
        paste_card(im, d, cp, bx, 356, 130, outline=col, outline_w=3)
        d.text((bx + 148, 368), val, font=F(44, True), fill=col)
        draw_wrapped(d, bx + 148, 424, 145, ttl, size=21, color=TEXT, bold=True, line_gap=4)
        draw_wrapped(d, bx + 148, 478, 145, sub, size=17, color=MUTED, line_gap=4)

    draw_kpi_row(d, 636, 224, [
        ("3.82", "Avg Max Single Color", "Winners concentrate bonuses cleanly", GOLD),
        ("6.74%", "Rainbow Endgames", "Of all 1,440 seats (max color <= 2)", CORAL),
    ])
    draw_insight_box(d, 886, 332,
                     "WHY TIER 2 DRIVES 4-PLAYER SPLENDOR",
                     "Buy Tier-2 jumps from 8.3% (Early) to 19.4% (Mid) and 21.1% (Endgame). First Tier-2 lands at avg Round 8.2 vs first Tier-3 at Round 20.2.\n\nFocusing 3–4 bonuses in your primary color makes 2–3 VP Tier-2s cheap and unlocks natural Nobles.",
                     accent=CYAN, title_size=26, body_size=24)
    draw_footer(d, 3, total, CYAN)
    paths.append(save_slide(im, folder, "slide_03_rule2_focused_t1.png"))

    # Slide 4: Rule 3 — Surgical Gold Reserves Turns 2-16
    im, d = new_canvas(GREEN)
    draw_header(d, "Rule 03 of 06  ·  Gold Arbitrage", 4, total, GREEN)
    draw_title(d, "Reserve T2 Anchors + Gold\nAggressively on Turns 2–16",
               "Biggest gap vs humans: GTO winners reserve 4.96 times per game!", y=102, title_size=47)

    rrect(d, (60, 290, W - 60, 622), r=20, fill=PANEL, outline=GREEN, width=2)
    d.text((92, 312), "PRIME TURN 2–16 RESERVE TARGETS (+1 WILD GOLD)", font=F(21, True), fill=GOLD)
    for idx, cid in enumerate(["dev/67.jpg", "dev/68.jpg", "dev/58.jpg"]):
        paste_card(im, d, cid, 96 + idx * 204, 358, 166, outline=GOLD, outline_w=3)
    # Right side gold scarcity badge
    rrect(d, (720, 358, 988, 590), r=18, fill=PANEL2, outline=GOLD, width=2)
    paste_token(im, d, "gold", 854, 434, size=104, ring=GOLD, ring_w=4)
    draw_wrapped(d, 738, 498, 232, "ONLY 5 GOLD\nFOR 4 SEATS", size=24, color=GOLD, bold=True, align="center", line_gap=4)
    draw_wrapped(d, 738, 554, 232, "vs 7 of each gem", size=18, color=MUTED, align="center")

    draw_kpi_row(d, 646, 214, [
        ("22.9%", "Early Visible Reserves", "R1–8 turns (0.97% all-seat T1)", GREEN),
        ("0.40%", "At 0 Bank Gold", "0.402% of all main decisions", CORAL),
        ("3.21%", "At Deficit >= 6", "Visible far reserves (all turns)", AMBER),
    ])
    draw_insight_box(d, 886, 332,
                     "SURGICAL DISCIPLINE — NOT RANDOM HOARDING",
                     "With 3 rivals acting between every turn you take, leaving a 2–3 VP Tier-2 exposed begs to be sniped. Locking reachable targets while bank Gold > 0 simultaneously speeds up your buy and starves the table of wildcards.",
                     accent=GREEN, title_size=26, body_size=24)
    draw_footer(d, 4, total, GREEN)
    paths.append(save_slide(im, folder, "slide_04_rule3_gold_reserves.png"))

    # Slide 5: Rule 4 — Never Spite-Block Non-Leaders
    im, d = new_canvas(CORAL)
    draw_header(d, "Rule 04 of 06  ·  Kingmaking Trap", 5, total, CORAL)
    draw_title(d, "Never Spite-Block Early\n(4.27% Blocker Win Share)",
               "19,992 rotated games: 1 Aggressive Blocker vs 3 GTO-Eval bots.", y=102, title_size=48)

    km = D["kingmaking_study"]
    fig, ax = plt.subplots(figsize=(9.2, 5.2))
    style_mpl_ax(ax, "y")
    xl = ["Aggressive Blocker\n(Hate-Draft Archetype)", "4-Player\nParity Baseline", "Other 3 GTO-Eval\nSeats (Avg per Seat)"]
    yv = [km["blocker_win_rate"], 25.0, km["bystander_gto_win_rate"]]
    cs = [CORAL_HEX, SLATE_HEX, GREEN_HEX]
    bars = ax.bar(xl, yv, color=cs, width=0.52)
    ax.axhline(25.0, color=GOLD_HEX, linestyle="--", linewidth=1.8)
    for b, v, col in zip(bars, yv, [CORAL_HEX, GOLD_HEX, GREEN_HEX]):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.2, f"{v:.2f}%", ha="center", va="bottom",
                fontsize=18, fontweight="bold", color=col)
    ax.set_ylim(0, 41)
    ax.set_ylabel("Win Rate (%) Across 19,992 Games", fontsize=13, color=MUTED_HEX)
    ax.set_title("Kingmaking Paradox: Who Profits When You Hate-Draft?", fontsize=15.5, color=TEXT_HEX, loc="left", pad=12)
    ax.tick_params(axis="x", labelsize=12.5)
    plt.tight_layout(pad=1.2)
    paste_mpl_panel(im, d, fig, 60, 290, W - 120, 560, border=CORAL)

    draw_insight_box(d, 882, 336,
                     "ONLY BLOCK WHEN A RIVAL WINS NEXT TURN",
                     "In 19,992 rotated games, the Aggressive Blocker archetype dropped to 4.27% while the other 3 seats averaged 31.91% each (+6.91 pp above 25.0% parity).\n\nReserve to advance YOUR engine first; reserve defensively only in lethal endgame races.",
                     accent=CORAL, title_size=26, body_size=24)
    draw_footer(d, 5, total, CORAL)
    paths.append(save_slide(im, folder, "slide_05_rule4_never_spite_block.png"))

    # Slide 6: Rule 5 — The Noble Paradox
    im, d = new_canvas(VIOLET)
    draw_header(d, "Rule 05 of 06  ·  The Noble Paradox", 6, total, VIOLET)
    draw_title(d, "Never Force Nobles —\n52.8% of Wins Need Zero!",
               "Yet GTO winners still claim 12x more Nobles than non-winners.", y=102, title_size=48)

    W_g = D["gto_selfplay"]["winners"]
    L_g = D["gto_selfplay"]["losers"]

    # Top row: 3 real Noble tiles + big stats
    rrect(d, (60, 290, W - 60, 502), r=20, fill=PANEL, outline=VIOLET, width=2)
    for idx in range(3):
        paste_card(im, d, f"nobles/{idx}.jpg", 94 + idx * 172, 316, 152, outline=GOLD, outline_w=3, ratio_5_7=False)
    rrect(d, (626, 316, 988, 470), r=16, fill=PANEL2, outline=GOLD, width=2)
    d.text((654, 332), "~12x NOBLE RATIO", font=F(27, True), fill=GOLD)
    draw_wrapped(d, 654, 376, 310, f"Winners avg: {W_g['avg_nobles']:.2f} Nobles\nLosers avg:   {L_g['avg_nobles']:.2f} Nobles", size=23, color=TEXT, bold=True, line_gap=10)

    # Bar chart of 0 / 1 / 2+ Nobles among GTO winners
    fig, ax = plt.subplots(figsize=(9.2, 3.2))
    style_mpl_ax(ax, "y")
    nl = ["0 Nobles", "1 Noble", "2+ Nobles"]
    nv = [W_g["zero_noble_pct"], W_g["one_noble_pct"], W_g["two_plus_noble_pct"]]
    bars = ax.bar(nl, nv, color=[CYAN_HEX, GOLD_HEX, VIOLET_HEX], width=0.50)
    for b, v, col in zip(bars, nv, [CYAN_HEX, GOLD_HEX, VIOLET_HEX]):
        ax.text(b.get_x() + b.get_width() / 2, v + 2.0, f"{v:.1f}%", ha="center", va="bottom",
                fontsize=17, fontweight="bold", color=col)
    ax.set_ylim(0, 68)
    ax.set_ylabel("% of GTO Winners", fontsize=12.5, color=MUTED_HEX)
    ax.set_title("Share of Pure GTO Winners by Nobles Claimed (360 Games)", fontsize=14.5, color=TEXT_HEX, loc="left", pad=10)
    ax.tick_params(axis="x", labelsize=13.5)
    plt.tight_layout(pad=1.0)
    paste_mpl_panel(im, d, fig, 60, 524, W - 120, 336, border=BORDER)

    draw_insight_box(d, 886, 332,
                     "NOBLES ARE A DIVIDEND, NOT A MANDATE",
                     "Our dedicated Noble Hunter bot fell to 4.0% WR in the GTO Championship! Bending your engine around awkward colors destroys tempo.\n\nInstead, build a clean 1–2 color Tier-2 engine and collect aligned Nobles as a free +3 VP closer.",
                     accent=VIOLET, title_size=26, body_size=24)
    draw_footer(d, 6, total, VIOLET)
    paths.append(save_slide(im, folder, "slide_06_rule5_nobles.png"))

    # Slide 7: Rule 6 — Plan for 16+ VP & Respect the 10-Token Cap
    im, d = new_canvas(AMBER)
    draw_header(d, "Rule 06 of 06  ·  Endgame Math", 7, total, AMBER)
    draw_title(d, "Plan for 16+ VP —\n46.4% of Wins Exceed 15 VP",
               "Only 53.6% of mirror games finish with a winning score of 15 VP.", y=102, title_size=47)

    vp = D["gto_selfplay"]["winning_vp_pcts"]
    fig, ax = plt.subplots(figsize=(9.2, 4.9))
    style_mpl_ax(ax, "y")
    vl = ["15 VP", "16 VP", "17 VP", "18+ VP"]
    vv = [vp["15"], vp["16"], vp["17"], vp["18+"]]
    vc = [GOLD_HEX, CYAN_HEX, GREEN_HEX, VIOLET_HEX]
    bars = ax.bar(vl, vv, color=vc, width=0.54)
    for b, v, col in zip(bars, vv, vc):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.1f}%", ha="center", va="bottom",
                fontsize=17, fontweight="bold", color=col)
    ax.set_ylim(0, 66)
    ax.set_ylabel("% of Pure GTO Games", fontsize=13, color=MUTED_HEX)
    ax.set_title("Winning Final Score Distribution (360 Pure 4p GTO Games)", fontsize=15.5, color=TEXT_HEX, loc="left", pad=12)
    ax.tick_params(axis="x", labelsize=14)
    ax.text(0.97, 0.92, "46.4% of wins finish\nat 16, 17, or 18+ VP!", transform=ax.transAxes,
            ha="right", va="top", fontsize=14, fontweight="bold", color=AMBER_HEX,
            bbox=dict(boxstyle="round,pad=0.5", facecolor="#0B1325", edgecolor=AMBER_HEX, linewidth=1.6))
    plt.tight_layout(pad=1.2)
    paste_mpl_panel(im, d, fig, 60, 290, W - 120, 540, border=AMBER)

    draw_insight_box(d, 860, 358,
                     "TWO ENDGAME HABITS THAT WIN CLOSE GAMES",
                     "1. Count rival reserved cards + Gold before ending at 15 VP — nearly half (46.4%) of pure mirror games finish at 16–18+ VP.\n2. Stay under the 10-gem cap: nontrivial discards hit only 6.50% of turns. Card-count tie-breaks decide 1.4% (mirror) to 3.9% (100k) of games.",
                     accent=AMBER, title_size=26, body_size=23)
    draw_footer(d, 7, total, AMBER)
    paths.append(save_slide(im, folder, "slide_07_rule6_16vp_endgame.png"))

    # Slide 8: Summary Cheat Sheet + Live CTA
    im, d = new_canvas(GOLD)
    draw_header(d, "Cheat Sheet  ·  Save This Slide", 8, total, GOLD)
    draw_title(d, "The 6-Rule 4-Player\nSplendor GTO Playbook", y=102, title_size=48)

    rules_short = [
        ("01", "Turn 1: Take 3 Board-Hot Gems (93.1%)", "Never burn Turn 1 on Take-2 (0.8%) or Reserve (0.3%).", GOLD),
        ("02", "Build ~5 Focused T1s -> Pivot to T2", "Avg win: 4.93 T1 + 5.13 T2 + 1.00 T3 · 3.82 max color.", CYAN),
        ("03", "Reserve T2 + Gold (4.96/win)", "Empty-Gold reserves: 0.40%; far def >= 6: 3.21% of turns.", GREEN),
        ("04", "Avoid Early Hate-Drafting", "Aggressive Blocker fell to 4.27% (other 3 seats avg 31.9%).", CORAL),
        ("05", "Take Nobles Opportunistically", "52.8% of wins have 0 Nobles; don't warp your engine.", VIOLET),
        ("06", "Plan for 16+ VP & Stay <= 10 Gems", "46.4% of wins finish at 16–18+ VP; discards 6.50% of turns.", AMBER),
    ]
    ry = 250
    for num, rt, rb, col in rules_short:
        rrect(d, (60, ry, W - 60, ry + 118), r=16, fill=PANEL, outline=BORDER, width=2)
        rrect(d, (80, ry + 26, 152, ry + 92), r=12, fill=PANEL2, outline=col, width=2)
        d.text((97, ry + 41), num, font=F(30, True), fill=col)
        d.text((174, ry + 20), rt, font=F(26, True), fill=col)
        d.text((174, ry + 62), rb, font=F(21, False), fill=TEXT)
        ry += 132

    # Bottom CTA Banner
    rrect(d, (60, 1058, W - 60, 1226), r=20, fill=PANEL2, outline=GOLD, width=3)
    d.text((94, 1078), "TEST YOUR OWN MOVES IN THE LIVE BROWSER SOLVER", font=F(25, True), fill=GOLD)
    d.text((94, 1122), "matthewlandonyin.com/demos/splendor-gto/", font=F(28, True), fill=CYAN)
    d.text((94, 1168), "Open-Source Rust + PyTorch Repo:  github.com/mlyin/splendor-gto-solver", font=F(20, False), fill=MUTED)
    draw_footer(d, 8, total, GOLD, right_cta="SAVE & SHARE")
    paths.append(save_slide(im, folder, "slide_08_cta.png"))
    return paths


# ============================================================================
# CAROUSEL 2: 9 Things Our 4-Player GTO Solver NEVER Does
# ============================================================================
def build_carousel_02():
    folder = "carousel_02_what_gto_never_does"
    total = 8
    nd = D["gto_selfplay"]["never_does"]
    paths = []

    # Slide 1: Cover
    im, d = new_canvas(CORAL)
    draw_header(d, "Empirical Anti-Patterns", 1, total, CORAL)
    d.rectangle((60, 118, 72, 376), fill=CORAL)
    draw_wrapped(d, 96, 116, 920, "9 Things Our\n4-Player GTO Solver\nNEVER Does", size=66, color=TEXT, bold=True, line_gap=10)
    draw_wrapped(d, 96, 392, 920, "Audited across 40,072 real Hybrid IS-MCTS + RM+ decisions in classic 4-player Splendor.", size=27, color=MUTED, line_gap=10)

    rrect(d, (60, 514, W - 60, 898), r=24, fill=PANEL, outline=CORAL, width=2)
    pills = [
        ("0.00%", "Turn-1 Blind Reserve", CORAL),
        ("0.00%", "Turn-1 Reserve Tier 1", CORAL),
        ("0.21%", "Turn-1 Take 2 Same", CORAL),
        ("0.40%", "Reserve at 0 Gold", AMBER),
        ("0.51%", "Any Blind Reserve", AMBER),
        ("3.21%", "Far Reserve (Def >= 6)", GOLD),
    ]
    for idx, (val, lbl, col) in enumerate(pills):
        ci = idx % 2
        ri = idx // 2
        px = 92 + ci * 462
        py = 546 + ri * 112
        rrect(d, (px, py, px + 434, py + 92), r=16, fill=PANEL2, outline=col, width=2)
        d.text((px + 22, py + 24), val, font=F(34, True), fill=col)
        d.text((px + 152, py + 31), lbl, font=F(23, True), fill=TEXT)

    draw_insight_box(d, 932, 286,
                     "STOP DOING WHAT COSTS YOU EQUITY",
                     "Most players lose 4-player Splendor not from missing genius tactics, but from leaking tempo on low-EV habits the equilibrium solver eliminates to < 1%.",
                     accent=CORAL, title_size=26, body_size=24)
    draw_footer(d, 1, total, CORAL)
    paths.append(save_slide(im, folder, "slide_01_cover.png"))

    # Slide 2: #1, #2, #3 — Turn-1 Gimmicks
    im, d = new_canvas(CORAL)
    draw_header(d, "Don'ts #1, #2 & #3  ·  Turn-1 Traps", 2, total, CORAL)
    draw_title(d, "Never Burn Turn 1 on\nReserves or Take-2",
               "Across 1,440 Turn-1 seats, GTO grabs 3 distinct gems 98.8% of the time.", y=102, title_size=48)

    draw_kpi_row(d, 290, 232, [
        ("0.00%", "#1 Turn-1 Blind Reserve", "0 of 1,440 seats", CORAL),
        ("0.00%", "#2 Turn-1 Reserve T1", "0 of 1,440 seats", CORAL),
        ("0.21%", "#3 Turn-1 Take-2 Same", "Only 3 of 1,440 seats", AMBER),
    ])

    rrect(d, (60, 550, W - 60, 848), r=20, fill=PANEL, outline=BORDER, width=2)
    d.text((92, 574), "TEMPO MATH ON TURN 1: 3 GEMS VS 2 GEMS VS 1 GOLD", font=F(22, True), fill=GOLD)
    # Row 1: Take 3 (Winner)
    for i, c in enumerate(["white", "blue", "green"]):
        paste_token(im, d, c, 136 + i * 74, 668, size=62, ring=GREEN, ring_w=3)
    d.text((370, 646), "Take 3 Board-Hot  ->  92.0% all seats (93.1% P1)", font=F(24, True), fill=GREEN)
    d.text((370, 680), "+50% more tokens than Take-2 (3 vs 2); speeds R3–R4 buys.", font=F(20, False), fill=MUTED)
    # Row 2: Take 2
    for i in range(2):
        paste_token(im, d, "red", 136 + i * 74, 774, size=62, ring=CORAL, ring_w=3)
    d.text((370, 752), "Take 2 Same Color  ->  0.21% all seats", font=F(24, True), fill=CORAL)
    d.text((370, 786), "Telegraphs your target & forfeits 1 full gem of tempo.", font=F(20, False), fill=MUTED)

    draw_insight_box(d, 876, 342,
                     "WHY TURN-1 DISCIPLINE COMPOUNDS",
                     "In a 4-player game, 3 rivals are accumulating 3 gems every round. Giving up even 1 gem on Turn 1 delays your first card buy by a full turn — and slows every discounted purchase that follows.",
                     accent=CORAL, title_size=26, body_size=24)
    draw_footer(d, 2, total, CORAL)
    paths.append(save_slide(im, folder, "slide_02_turn1_gimmicks.png"))

    # Slide 3: #4 — Reserve When Bank Gold = 0
    im, d = new_canvas(AMBER)
    draw_header(d, "Don't #4  ·  0.40% of All Turns", 3, total, AMBER)
    draw_title(d, "Never Reserve When\nBank Gold Is Empty (0.40%)",
               "A reserve without Gold is usually half a turn thrown away.", y=102, title_size=48)

    rrect(d, (60, 294, W - 60, 692), r=22, fill=PANEL, outline=AMBER, width=2)
    # Left column: Bank Gold > 0
    rrect(d, (92, 330, 522, 654), r=18, fill=PANEL2, outline=GREEN, width=2)
    d.text((120, 354), "BANK GOLD > 0", font=F(26, True), fill=GREEN)
    paste_token(im, d, "gold", 200, 466, size=104, ring=GOLD, ring_w=4)
    paste_card(im, d, "dev/67.jpg", 316, 404, 126, outline=GREEN, outline_w=3)
    draw_wrapped(d, 120, 594, 380, "Card lock + wild Gold\n= ~97.7% of solver reserves", size=21, color=TEXT, bold=True, line_gap=4)

    # Right column: Bank Gold == 0
    rrect(d, (558, 330, 988, 654), r=18, fill=PANEL2, outline=CORAL, width=2)
    d.text((586, 354), "BANK GOLD = 0", font=F(26, True), fill=CORAL)
    d.text((640, 424), "0.40%", font=F(66, True), fill=CORAL)
    draw_wrapped(d, 586, 514, 380, "0.402% of all 40,072 turns!\nZero wildcard gain — rare\nendgame desperation plays.", size=21, color=MUTED, line_gap=6)

    draw_insight_box(d, 728, 490,
                     "THE HIDDEN ECONOMICS OF WILD GOLD",
                     "Hybrid GTO reserves 4.96 times per win largely because the wild Gold token refunds your tempo while denying wildcard flexibility to 3 opponents.\n\nReservations made while bank Gold = 0 were only 0.402% of all 40,072 main decisions. Unless preventing an immediate loss, take 3 gems or buy a card instead.",
                     accent=AMBER, title_size=26, body_size=24)
    draw_footer(d, 3, total, AMBER)
    paths.append(save_slide(im, folder, "slide_03_empty_gold_reserves.png"))

    # Slide 4: #5 — Blind Deck Reserves (0.51%)
    im, d = new_canvas(CORAL)
    draw_header(d, "Don't #5  ·  0.51% of All Turns", 4, total, CORAL)
    draw_title(d, "Almost Never Blind-Reserve\nFrom the Deck (0.51%)",
               "Hidden info isn't worth sacrificing a known board target.", y=102, title_size=48)

    rrect(d, (60, 294, W - 60, 676), r=22, fill=PANEL, outline=BORDER, width=2)
    d.text((92, 318), "BLIND DECK RESERVE RATE BY GAME PHASE (40,072 TURNS)", font=F(21, True), fill=CORAL)
    backs = [("backs/tier1.jpg", "Early R1–8", "0.05%", GREEN),
             ("backs/tier2.jpg", "Mid R9–16", "0.14%", AMBER),
             ("backs/tier3.jpg", "Endgame R17+", "1.07%", CORAL)]
    for i, (bp, ph, pct, col) in enumerate(backs):
        bx = 112 + i * 304
        paste_card(im, d, bp, bx + 28, 366, 152, outline=col, outline_w=3)
        draw_wrapped(d, bx, 590, 210, ph, size=22, color=MUTED, bold=True, align="center")
        draw_wrapped(d, bx, 622, 210, pct, size=34, color=col, bold=True, align="center")

    draw_insight_box(d, 712, 506,
                     "WHY FACE-UP RESERVES CRUSH BLIND RESERVES",
                     "Some humans blind-reserve Tier-3 decks hoping to 'hide' a 4–5 VP card. GTO rejects this 99.5% of the time (0.05% Early, 0.14% Mid, 0.51% overall).\n\nWhy? A blind draw can brick into off-color costs you'll never afford, clogging 1 of your 3 reserve slots. Reserving a visible T2/T3 lets you pick exact color synergy AND deny a real board card rivals want.",
                     accent=CORAL, title_size=26, body_size=24)
    draw_footer(d, 4, total, CORAL)
    paths.append(save_slide(im, folder, "slide_04_blind_reserves.png"))

    # Slide 5: #6 — Turn-1 Reserve (0.97%) vs Turn 2-5 Surge
    im, d = new_canvas(CYAN)
    draw_header(d, "Don't #6  ·  Timing Matters", 5, total, CYAN)
    draw_title(d, "Wait Until Turn 2+ to\nStart Reserving (0.97% on T1)",
               "Same move, totally different EV one turn later.", y=102, title_size=48)

    fig, ax = plt.subplots(figsize=(9.2, 5.2))
    style_mpl_ax(ax, "y")
    xl = ["P1 Turn 1\n(All Reserves)", "All Seats Turn 1\n(All Reserves)", "P1 Rounds 1–5\n(Reserve Visible)", "All Seats Early\nR1–8 (Res Vis)", "All Seats Mid\nR9–16 (Res Vis)"]
    yv = [0.28, nd["turn1_reserve_pct"], 24.17, 22.90, 19.18]
    cs = [CORAL_HEX, CORAL_HEX, GOLD_HEX, CYAN_HEX, GREEN_HEX]
    bars = ax.bar(xl, yv, color=cs, width=0.54)
    for b, v, col in zip(bars, yv, cs):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.8, f"{v:.1f}%", ha="center", va="bottom",
                fontsize=15.5, fontweight="bold", color=col)
    ax.set_ylim(0, 30)
    ax.set_ylabel("Reserve Action Frequency (%)", fontsize=13, color=MUTED_HEX)
    ax.set_title("The Turn-1 vs Turn-2 Reserve Flip (40,072 GTO Turns)", fontsize=15.5, color=TEXT_HEX, loc="left", pad=12)
    ax.tick_params(axis="x", labelsize=11)
    plt.tight_layout(pad=1.2)
    paste_mpl_panel(im, d, fig, 60, 290, W - 120, 560, border=CYAN)

    draw_insight_box(d, 882, 336,
                     "TAKE 3 ON TURN 1, THEN LOCK YOUR TARGET",
                     "On Turn 1, nobody threatens to buy a Tier-2 card yet — so grabbing 3 hot gems dominates (98.9% P1).\n\nAcross Early Game (R1–8), visible reserves jump from 0.97% on Turn 1 to 22.9% (and 24.2% for P1 across Rounds 1–5)!",
                     accent=CYAN, title_size=26, body_size=24)
    draw_footer(d, 5, total, CYAN)
    paths.append(save_slide(im, folder, "slide_05_turn1_any_reserve.png"))

    # Slide 6: #7 — Far Pipe-Dream Reserves (Deficit >= 6)
    im, d = new_canvas(GOLD)
    draw_header(d, "Don't #7  ·  3.21% of All Turns", 6, total, GOLD)
    draw_title(d, "Rarely Reserve Cards\n6+ Gems Away (3.21%)",
               "And when GTO does reserve a T3 early, 73.2% are never bought!", y=102, title_size=47)

    rrect(d, (60, 290, W - 60, 616), r=20, fill=PANEL, outline=GOLD, width=2)
    paste_card(im, d, "dev/89.jpg", 98, 334, 174, outline=CORAL, outline_w=3)
    draw_wrapped(d, 308, 334, 670, "THE T3 RESERVE CALL-OPTION DISCOVERY", size=25, color=GOLD, bold=True)
    draw_wrapped(d, 308, 382, 670, "Across our 360-game T3 Reserve Probe (1,218 seats with >=1 T3 reserve):\n- First T3 reserve avg gem deficit: 5.30\n- Actually bought later: ONLY 26.8% (326 / 1,218)\n- Never bought (Gold + denial option): 73.2%",
                 size=23, color=TEXT, line_gap=10)

    draw_kpi_row(d, 642, 218, [
        ("3.21%", "Deficit >= 6 Reserves", "Only 3.2% of all 40,072 GTO turns", AMBER),
        ("26.8%", "First T3 Buy-Through", "Don't tunnel-vision a reserved T3!", CYAN),
    ])
    draw_insight_box(d, 886, 332,
                     "RESERVE FOR NEAR-TERM EQUITY, NOT EGO",
                     "Beginners reserve a flashy 5-VP Tier-3 on Turn 3 and spend 10 awkward turns trying to pay 10 gems for it. GTO keeps far reserves to 3.21% — and even when it grabs a T3 for Gold/denial, it stays willing to walk away (73.2%) if faster T2 lines appear.",
                     accent=GOLD, title_size=26, body_size=24)
    draw_footer(d, 6, total, GOLD)
    paths.append(save_slide(im, folder, "slide_06_pipe_dream_reserves.png"))

    # Slide 7: #8 & #9 — 10-Gem Cap & Rainbow Engine
    im, d = new_canvas(VIOLET)
    draw_header(d, "Don'ts #8 & #9  ·  Efficiency Leaks", 7, total, VIOLET)
    draw_title(d, "Don't Bleed the 10-Gem Cap\nor Build a Rainbow Tableau",
               "Two silent leaks that hand opponents a full free turn.", y=102, title_size=48)

    rrect(d, (60, 294, W - 60, 566), r=20, fill=PANEL, outline=AMBER, width=2)
    d.text((94, 322), "#8  OVERFLOWING THE 10-TOKEN HAND CAP", font=F(26, True), fill=AMBER)
    d.text((94, 370), f"{nd['hand_cap_discard_pct_of_turns']:.2f}%", font=F(68, True), fill=AMBER)
    draw_wrapped(d, 356, 372, 620, "of all 40,072 main turns trigger a nontrivial discard.\nTaking 3 gems when you hold 9 nets only +1 gem — convert working capital into permanent cards before overflowing!",
                 size=24, color=TEXT, line_gap=8)

    rrect(d, (60, 594, W - 60, 866), r=20, fill=PANEL, outline=VIOLET, width=2)
    d.text((94, 622), "#9  FINISHING 'RAINBOW' (MAX SINGLE COLOR <= 2)", font=F(26, True), fill=VIOLET)
    d.text((94, 670), f"{nd['rainbow_endgame_pct']:.2f}%", font=F(68, True), fill=VIOLET)
    draw_wrapped(d, 356, 672, 620, "of all 1,440 mirror seats finish rainbow.\nIn our 100k study, max color <= 2 won 0.0%–0.44%, while 4+ in one color won 35.5%–45.2%! Mirror winners average 3.82 in their lead color.",
                 size=24, color=TEXT, line_gap=8)

    draw_insight_box(d, 896, 322,
                     "THE COMPOUNDING ENGINE RULE",
                     "A 1-1-1-1-1 rainbow spread barely discounts 5-gem and 6-gem Tier-2/3 spikes and misses every 4-color Noble. Stack 3–4 bonuses in 1–2 colors so high-VP cards drop to 2–3 tokens!",
                     accent=VIOLET, title_size=26, body_size=24)
    draw_footer(d, 7, total, VIOLET)
    paths.append(save_slide(im, folder, "slide_07_cap_and_rainbow.png"))

    # Slide 8: Full Ranked Chart of All 9 Don'ts + CTA
    im, d = new_canvas(CORAL)
    draw_header(d, "Complete Audit  ·  Save This Chart", 8, total, CORAL)
    draw_title(d, "All 9 Empirical GTO 'Don'ts'\nRanked (40,072 Turns)", y=102, title_size=46)

    items = [
        ("1. Turn-1 Blind Deck Reserve", 0.00),
        ("2. Turn-1 Reserve Tier 1", 0.00),
        ("3. Turn-1 Take 2 Same Color", nd["turn1_take2_pct"]),
        ("4. Reserve When Bank Gold = 0", nd["zero_gold_reserve_pct_of_turns"]),
        ("5. Any Blind Deck Reserve", nd["blind_reserve_pct_of_turns"]),
        ("6. Turn-1 Reserve (Any Tier)", nd["turn1_reserve_pct"]),
        ("7. Far Reserve (Deficit >= 6)", nd["far_reserve_def6_pct_of_turns"]),
        ("8. Overflow 10-Token Cap", nd["hand_cap_discard_pct_of_turns"]),
        ("9. Rainbow Endgame (Max <= 2)", nd["rainbow_endgame_pct"]),
    ]
    fig, ax = plt.subplots(figsize=(9.2, 6.2))
    style_mpl_ax(ax, "x")
    yl = [x[0] for x in items]
    xv = [x[1] for x in items]
    yp = np.arange(len(items))[::-1]
    cols = [CORAL_HEX if v < 1.0 else AMBER_HEX for v in xv]
    bars = ax.barh(yp, [max(v, 0.10) for v in xv], color=cols, height=0.62, zorder=3)
    ax.axvline(1.0, color=CORAL_HEX, linestyle=":", linewidth=1.6, alpha=0.55, zorder=1)
    ax.set_yticks(yp)
    ax.set_yticklabels(yl, fontsize=12.5, fontweight="bold")
    ax.set_xlim(0, 9.2)
    ax.set_xlabel("Observed Frequency (%) in Pure 4p Hybrid Mirror", fontsize=12, color=MUTED_HEX)
    for b, v in zip(bars, xv):
        ax.text(max(v, 0.10) + 0.18, b.get_y() + b.get_height() / 2, f"{v:.2f}%",
                va="center", ha="left", fontsize=13, fontweight="bold",
                color=CORAL_HEX if v < 1.0 else AMBER_HEX, zorder=5,
                bbox=dict(boxstyle="round,pad=0.14", facecolor=PANEL_HEX, edgecolor="none"))
    plt.tight_layout(pad=1.0)
    paste_mpl_panel(im, d, fig, 60, 236, W - 120, 760, border=CORAL)

    rrect(d, (60, 1024, W - 60, 1226), r=20, fill=PANEL2, outline=GOLD, width=3)
    d.text((94, 1046), "GRADE YOUR OWN MOVES WITH THE LIVE BROWSER SOLVER", font=F(24, True), fill=GOLD)
    d.text((94, 1090), "matthewlandonyin.com/demos/splendor-gto/", font=F(28, True), fill=CYAN)
    d.text((94, 1142), "Real-time Best / Good / Inaccuracy / Blunder Move Grader  ·  Zero Login", font=F(21, False), fill=TEXT)
    d.text((94, 1180), "github.com/mlyin/splendor-gto-solver", font=F(19, False), fill=MUTED)
    draw_footer(d, 8, total, CORAL, right_cta="SAVE & SHARE")
    paths.append(save_slide(im, folder, "slide_08_full_ranking_cta.png"))
    return paths


# ============================================================================
# CAROUSEL 3: The 4-Player Kingmaking Paradox Explained Visually
# ============================================================================
def build_carousel_03():
    folder = "carousel_03_kingmaking_paradox"
    total = 7
    km = D["kingmaking_study"]
    paths = []

    # Slide 1: Cover
    im, d = new_canvas(CORAL)
    draw_header(d, "Multiplayer Game Theory", 1, total, CORAL)
    d.rectangle((60, 118, 72, 376), fill=CORAL)
    draw_wrapped(d, 96, 116, 920, "The 4-Player\nKingmaking Paradox\nExplained Visually", size=66, color=TEXT, bold=True, line_gap=10)
    draw_wrapped(d, 96, 392, 920, "Why hate-drafting in 4-player Splendor crashes your win rate to 4.27% — and hands free wins to passive bystanders.", size=27, color=MUTED, line_gap=10)

    # Visual 4-seat equity leak ring
    rrect(d, (60, 514, W - 60, 910), r=24, fill=PANEL, outline=CORAL, width=2)
    seats = [
        ("P1", "BLOCKER", "4.27%", 250, 636, CORAL),
        ("P2", "TARGET", "HURT", 830, 636, AMBER),
        ("P3", "BYSTANDER", "31.91%", 250, 818, GREEN),
        ("P4", "BYSTANDER", "31.91%", 830, 818, GREEN),
    ]
    # Red clash arrow P1 <-> P2
    d.line((365, 636, 715, 636), fill=CORAL, width=6)
    d.text((438, 594), "SPITE BLOCK", font=F(24, True), fill=CORAL)
    d.text((422, 650), "BOTH LOSE TEMPO", font=F(20, True), fill=MUTED)
    # Green equity leak arrows downward to P3 & P4
    d.line((540, 686, 350, 770), fill=GREEN, width=5)
    d.line((540, 686, 730, 770), fill=GREEN, width=5)
    rrect(d, (416, 742, 664, 788), r=12, fill=BG, outline=GREEN, width=2)
    d.text((438, 753), "+6.9 pp AVG GAIN", font=F(22, True), fill=GREEN)

    for tag, role, stat, cx, cy, col in seats:
        rrect(d, (cx - 125, cy - 58, cx + 125, cy + 58), r=18, fill=PANEL2, outline=col, width=3)
        d.text((cx - 102, cy - 42), f"{tag} · {role}", font=F(19, True), fill=MUTED)
        d.text((cx - 102, cy - 6), stat, font=F(36, True), fill=col)

    draw_kpi_row(d, 944, 274, [
        ("19,992", "Rotated 4p Games", "1 Aggressive Blocker vs 3 GTO-Eval", GOLD),
        ("-20.7%", "Blocker EV Penalty", "4.27% vs 25.0% baseline parity", CORAL),
    ])
    draw_footer(d, 1, total, CORAL)
    paths.append(save_slide(im, folder, "slide_01_cover.png"))

    # Slide 2: The 2-Player Zero-Sum Illusion
    im, d = new_canvas(CYAN)
    draw_header(d, "Step 01  ·  Why Intuition Lies", 2, total, CYAN)
    draw_title(d, "In 2-Player Games,\nHurting Them = Helping You",
               "Zero-sum conservation: u1 + u2 = 100%.", y=102, title_size=48)

    rrect(d, (60, 290, W - 60, 824), r=22, fill=PANEL, outline=CYAN, width=2)
    d.text((96, 322), "2-PLAYER ZERO-SUM CONSERVATION LAW", font=F(24, True), fill=CYAN)

    # Bar 1: Before block (50/50)
    d.text((96, 388), "BEFORE DENIAL MOVE", font=F(21, True), fill=MUTED)
    rrect(d, (96, 424, 540, 504), r=10, fill=GOLD, outline=None)
    rrect(d, (540, 424, 984, 504), r=10, fill=SLATE, outline=None)
    d.text((240, 448), "YOU: 50%", font=F(28, True), fill=DARK)
    d.text((685, 448), "RIVAL: 50%", font=F(28, True), fill=TEXT)

    # Arrow down
    d.text((310, 536), "You deny Rival's key card (-12% Rival EV)", font=F(24, True), fill=GOLD)

    # Bar 2: After block (62/38)
    d.text((96, 606), "AFTER DENIAL MOVE (100% OF LOSS FLOWS TO YOU)", font=F(21, True), fill=GREEN)
    rrect(d, (96, 642, 646, 722), r=10, fill=GREEN, outline=None)
    rrect(d, (646, 642, 984, 722), r=10, fill=CORAL, outline=None)
    d.text((264, 666), "YOU: 62% (+12%)", font=F(28, True), fill=DARK)
    d.text((714, 666), "RIVAL: 38%", font=F(28, True), fill=DARK)

    d.text((96, 756), "Equation:   Delta(You)  =  -Delta(Opponent)", font=F(27, True), fill=CYAN)

    draw_insight_box(d, 858, 360,
                     "THE HABIT PLAYERS IMPORT BY MISTAKE",
                     "In 2-player Splendor (or Chess), spending a turn to hate-draft a rival's 3-VP card is often huge — because there is nowhere else for their lost win probability to go.\n\nAdd two more players to the table, and that conservation law shatters completely.",
                     accent=CYAN, title_size=26, body_size=24)
    draw_footer(d, 2, total, CYAN)
    paths.append(save_slide(im, folder, "slide_02_2p_illusion.png"))

    # Slide 3: 4-Player Equity Leakage
    im, d = new_canvas(AMBER)
    draw_header(d, "Step 02  ·  The 4-Player Reality", 3, total, AMBER)
    draw_title(d, "In 4-Player Games,\nSpite Leaks to Bystanders",
               "Sum stays 100%: p1 + p2 + p3 + p4 = 1.", y=102, title_size=48)

    rrect(d, (60, 290, W - 60, 824), r=22, fill=PANEL, outline=AMBER, width=2)
    d.text((96, 322), "4-PLAYER SIMPLEX EQUITY TRANSFER", font=F(24, True), fill=AMBER)

    # Before (25 / 25 / 25 / 25)
    d.text((96, 384), "BEFORE EARLY SPITE-BLOCK (EQUAL TABLE)", font=F(20, True), fill=MUTED)
    seg_w = 222
    s_cols = [GOLD, CYAN, GREEN, VIOLET]
    for i in range(4):
        sx = 96 + i * seg_w
        rrect(d, (sx, 418, sx + seg_w - 4, 496), r=8, fill=s_cols[i], outline=None)
        d.text((sx + 48, 443), f"P{i+1}: 25%", font=F(25, True), fill=DARK)

    d.text((178, 530), "P1 spends a turn reserving P2's card (off-plan for P1!)", font=F(24, True), fill=CORAL)

    # After (P1 drops to 16%, P2 drops to 18%, P3 & P4 jump to 33% each!)
    d.text((96, 598), "AFTER SPITE-BLOCK (BYSTANDERS COLLECT THE SURPLUS)", font=F(20, True), fill=CORAL)
    widths = [142, 160, 293, 293]
    lbls = ["P1: 16%", "P2: 18%", "P3: 33% (+8%)", "P4: 33% (+8%)"]
    cols_a = [CORAL, AMBER, GREEN, GREEN]
    cx = 96
    for w_s, lb, cl in zip(widths, lbls, cols_a):
        rrect(d, (cx, 634, cx + w_s - 4, 714), r=8, fill=cl, outline=None)
        d.text((cx + 14, 661), lb, font=F(22 if w_s < 200 else 25, True), fill=DARK)
        cx += w_s

    draw_wrapped(d, 96, 744, 888, "P1 paid 1 full turn of tempo AND got an awkward card. P3 and P4 paid ZERO turns and jumped ahead of both fighters.", size=22, color=TEXT, bold=True)

    draw_insight_box(d, 858, 360,
                     "THE MULTIPLAYER FREE-RIDER EFFECT",
                     "Every defensive turn that doesn't simultaneously advance YOUR own engine is a public good you paid for alone — while two bystanders collect the win equity for free.\n\nLet's see how brutal this gets over 19,992 real simulated games ->",
                     accent=AMBER, title_size=26, body_size=24)
    draw_footer(d, 3, total, AMBER)
    paths.append(save_slide(im, folder, "slide_03_4p_leakage.png"))

    # Slide 4: The 19,992-Game Empirical Proof
    im, d = new_canvas(CORAL)
    draw_header(d, "Step 03  ·  Empirical Proof", 4, total, CORAL)
    draw_title(d, "19,992-Game Test:\nBlocker Crashes to 4.27%",
               "1 Aggressive Hate-Drafter vs 3 GTO-Eval opponents (seat-rotated).", y=102, title_size=48)

    fig, ax = plt.subplots(figsize=(9.2, 5.4))
    style_mpl_ax(ax, "y")
    xl = ["Aggressive\nBlocker", "Other Seat A\n(GTO-Eval)", "Other Seat B\n(GTO-Eval)", "Other Seat C\n(GTO-Eval)"]
    yv = [km["blocker_win_rate"], km["bystander_gto_win_rate"], km["bystander_gto_win_rate"], km["bystander_gto_win_rate"]]
    cs = [CORAL_HEX, GREEN_HEX, GREEN_HEX, GREEN_HEX]
    bars = ax.bar(xl, yv, color=cs, width=0.52)
    ax.axhline(25.0, color=GOLD_HEX, linestyle="--", linewidth=2.0, label="25.0% 4-Player Parity")
    for b, v, c in zip(bars, yv, cs):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.1, f"{v:.2f}%", ha="center", va="bottom",
                fontsize=17, fontweight="bold", color=c)
    ax.set_ylim(0, 41)
    ax.set_ylabel("Win Share (%)", fontsize=13.5, color=MUTED_HEX)
    ax.set_title("19,992 Rotated 4p Games: Blocker vs Avg of Other 3 Seats", fontsize=14.8, color=TEXT_HEX, loc="left", pad=12)
    ax.legend(loc="upper left", facecolor="#0B1325", edgecolor=BORDER_HEX, fontsize=12.5)
    ax.tick_params(axis="x", labelsize=13)
    plt.tight_layout(pad=1.2)
    paste_mpl_panel(im, d, fig, 60, 290, W - 120, 560, border=CORAL)

    draw_insight_box(d, 882, 336,
                     "ALMOST 8x LOWER WIN SHARE THAN OTHER SEATS",
                     "31.91% / 4.27% = 7.47x ratio between the 3 non-blocking seats' average and the Aggressive Blocker archetype!\n\nEven across all 8 archetypes in our 100k study, Aggressive Blocker finished #5 (20.92% WR, 4.27 reserves/game, just 0.04 Nobles).",
                     accent=CORAL, title_size=26, body_size=24)
    draw_footer(d, 4, total, CORAL)
    paths.append(save_slide(im, folder, "slide_04_20k_experiment.png"))

    # Slide 5: The ONLY Time Blocking Is +EV
    im, d = new_canvas(GREEN)
    draw_header(d, "Step 04  ·  When Blocking Works", 5, total, GREEN)
    draw_title(d, "The Two Times GTO\nActually Blocks a Rival",
               "GTO reserves 4.96x/win — so what's the difference?", y=102, title_size=48)

    rrect(d, (60, 296, W - 60, 578), r=20, fill=PANEL, outline=GREEN, width=2)
    d.rectangle((62, 298, 76, 576), fill=GREEN)
    d.text((104, 320), "CASE 1: SELF-SERVING DUAL-PURPOSE RESERVES (R2–16)", font=F(25, True), fill=GREEN)
    draw_wrapped(d, 104, 368, 876, "You reserve a 2–3 VP Tier-2 card that YOU actually plan to buy (deficit <= 4) while grabbing 1 of the 5 scarce Gold wilds.\n\nBlocking rivals is a FREE bonus — never the sole justification. You gain tempo instead of losing it.",
                 size=24, color=TEXT, line_gap=8)

    rrect(d, (60, 608, W - 60, 890), r=20, fill=PANEL, outline=GOLD, width=2)
    d.rectangle((62, 610, 76, 888), fill=GOLD)
    d.text((104, 632), "CASE 2: LETHAL ENDGAME DENIAL (EXACT MAX^N)", font=F(25, True), fill=GOLD)
    draw_wrapped(d, 104, 680, 876, "A rival sits at 12–14 VP and will literally end the game on their next turn by buying an open card — AND YOU are next in line to win if the game survives 1 more round.\n\nIf you're in 4th place at 8 VP, stopping P1 just kingmakes P2!",
                 size=24, color=TEXT, line_gap=8)

    draw_insight_box(d, 922, 296,
                     "THE GOLDEN TEST",
                     "Ask one question before any defensive reserve: 'Does this increase MY win probability, or only lower THEIRS?' If it only lowers theirs, don't press the button.",
                     accent=GREEN, title_size=26, body_size=24)
    draw_footer(d, 5, total, GREEN)
    paths.append(save_slide(im, folder, "slide_05_when_blocking_works.png"))

    # Slide 6: Real Example from Showcase Game (Seed 206)
    im, d = new_canvas(GOLD)
    draw_header(d, "Step 05  ·  Real Game Trace (Seed 206)", 6, total, GOLD)
    draw_title(d, "Good Block in Action:\nSeed 206, Round 2, Move 8",
               "Player 4 flips from Take-3 to Reserve T2-2 + Gold at 78.9% GTO.", y=102, title_size=46)

    # Real card dev/58.jpg (Red 2VP T2-2 reserved by P4 on step 7!)
    rrect(d, (60, 290, W - 60, 690), r=22, fill=PANEL, outline=GOLD, width=2)
    paste_card(im, d, "dev/58.jpg", 98, 336, 204, outline=GOLD, outline_w=4)
    paste_token(im, d, "gold", 268, 594, size=82, ring=GOLD, ring_w=4)

    d.text((342, 332), "STEP 8 · P4'S TOP 4P DCFR MOVES", font=F(23, True), fill=GOLD)
    st7 = GAME["steps"][7]
    my = 380
    for idx, mv in enumerate(st7["top_moves"][:4]):
        is_top = idx == 0
        rrect(d, (342, my, 984, my + 62), r=12, fill=PANEL2 if is_top else BG, outline=GOLD if is_top else BORDER, width=2 if is_top else 1)
        d.text((360, my + 17), mv["desc"][:34], font=F(20, is_top), fill=GOLD if is_top else TEXT)
        stat_s = f"{mv['freq_pct']:.1f}%  |  EV {mv['ev_pct']:.1f}%"
        sw = text_w(d, stat_s, F(20, True))
        d.text((968 - sw, my + 17), stat_s, font=F(20, True), fill=GREEN if is_top else MUTED)
        my += 74

    draw_insight_box(d, 722, 496,
                     "WHY THIS RESERVE WON +0.7% EV OVER TAKE-3",
                     "Look at the board on Round 2: P1, P2, and P3 just drained Blue and Green in the bank down to 0!\n\nInstead of taking weak leftover gems, P4 reserves T2-2 (Red · 2 VP) + Gold:\n1. Secures a prime 2-VP anchor P1/P2/P3 all wanted.\n2. Grabs wild Gold when Blue/Green are empty.\n3. Cashes it in just 3 rounds later (Round 5, Move 20) — jumping P4's win equity from 21.9% to 34.4%!",
                     accent=GOLD, title_size=26, body_size=23)
    draw_footer(d, 6, total, GOLD)
    paths.append(save_slide(im, folder, "slide_06_seed206_example.png"))

    # Slide 7: Checklist + CTA
    im, d = new_canvas(CORAL)
    draw_header(d, "Table Checklist  ·  Save This Slide", 7, total, CORAL)
    draw_title(d, "3 Questions Before You\nEver Block in 4p Splendor", y=102, title_size=48)

    qs = [
        ("01", "Is there Gold left in the bank?", "At 0 Gold, GTO reserves on just 0.40% of turns. Never give up wild Gold unless preventing an immediate game loss.", GOLD),
        ("02", "Can I actually buy this card in <= 4 gems?", "Only 3.21% of GTO turns reserve at deficit >= 6. Blocking with an unbuyable card clogs your 3-slot hand.", CYAN),
        ("03", "Am I helping myself — or P3 and P4?", "Remember the 19,992-game law: spite-blocking drops you to 4.27% while lifting every passive bystander to 31.91%.", CORAL),
    ]
    qy = 280
    for num, qt, qb, col in qs:
        rrect(d, (60, qy, W - 60, qy + 216), r=20, fill=PANEL, outline=col, width=2)
        rrect(d, (88, qy + 26, 162, qy + 92), r=12, fill=PANEL2, outline=col, width=2)
        d.text((106, qy + 40), num, font=F(30, True), fill=col)
        d.text((186, qy + 38), qt, font=F(28, True), fill=col)
        draw_wrapped(d, 90, qy + 110, 896, qb, size=23, color=TEXT, line_gap=8)
        qy += 242

    rrect(d, (60, 1024, W - 60, 1226), r=20, fill=PANEL2, outline=GOLD, width=3)
    d.text((94, 1046), "WATCH LIVE 4-PLAYER EQUITY VECTORS SHIFT IN REAL TIME", font=F(24, True), fill=GOLD)
    d.text((94, 1092), "matthewlandonyin.com/demos/splendor-gto/", font=F(28, True), fill=CYAN)
    d.text((94, 1144), "See exactly how blocking P1 transfers equity to P3 & P4 on any board.", font=F(21, False), fill=TEXT)
    d.text((94, 1182), "Open-Source Rust Solver:  github.com/mlyin/splendor-gto-solver", font=F(19, False), fill=MUTED)
    draw_footer(d, 7, total, CORAL, right_cta="SAVE & SHARE")
    paths.append(save_slide(im, folder, "slide_07_takeaway_cta.png"))
    return paths


# ============================================================================
# CAROUSEL 4: The "5 T1 Engine" Myth vs What GTO Actually Buys
# ============================================================================
def build_carousel_04():
    folder = "carousel_04_five_t1_myth"
    total = 8
    paths = []

    # Slide 1: Cover
    im, d = new_canvas(CYAN)
    draw_header(d, "100,000-Game Strategy Showdown", 1, total, CYAN)
    d.rectangle((60, 118, 72, 376), fill=CYAN)
    draw_wrapped(d, 96, 116, 920, "The '5 T1 Engine'\nMyth vs What GTO\nActually Buys", size=66, color=TEXT, bold=True, line_gap=10)
    draw_wrapped(d, 96, 392, 920, "We tested 8 classic human strategies over 100,000 games — then dropped our full Hybrid GTO solver into the Top-3 Championship.", size=26, color=MUTED, line_gap=10)

    rrect(d, (60, 514, W - 60, 902), r=24, fill=PANEL, outline=CYAN, width=2)
    d.text((96, 540), "THE QUESTION EVERY SPLENDOR PLAYER ARGUES ABOUT", font=F(22, True), fill=GOLD)
    paste_card(im, d, "dev/0.jpg", 104, 594, 178, outline=GREEN, outline_w=3)
    d.text((314, 676), "vs", font=F(44, True), fill=MUTED)
    paste_card(im, d, "dev/67.jpg", 396, 594, 178, outline=CYAN, outline_w=3)
    d.text((606, 676), "vs", font=F(44, True), fill=MUTED)
    paste_card(im, d, "dev/88.jpg", 688, 594, 178, outline=GOLD, outline_w=3)
    d.text((130, 856), "8+ T1 Engine?", font=F(21, True), fill=GREEN)
    d.text((422, 856), "5 T1 -> T2?", font=F(21, True), fill=CYAN)
    d.text((702, 856), "Big-Money T3?", font=F(21, True), fill=GOLD)

    draw_kpi_row(d, 938, 278, [
        ("18.57%", "Rigid '5–6 T1' Bot", "Finished #6 of 8 in 100k games", CORAL),
        ("4.93 T1", "True GTO Winner Avg", "Wait — WHY the contradiction?!", GOLD),
    ])
    draw_footer(d, 1, total, CYAN)
    paths.append(save_slide(im, folder, "slide_01_cover.png"))

    # Slide 2: The 100k Leaderboard Shock
    im, d = new_canvas(GOLD)
    draw_header(d, "Part 01  ·  100,000 Fast Games", 2, total, GOLD)
    draw_title(d, "Without Multi-Turn Search,\n8+ T1 Hoarding Crushes All",
               "100,000 rotated 4p games (400,000 seats in 3.12s zero-dep Rust).", y=102, title_size=46)

    lb = D["leaderboard"]
    fig, ax = plt.subplots(figsize=(9.2, 5.8))
    style_mpl_ax(ax, "x")
    names = [f"#{r['rank']} {r['short_name']}" for r in lb]
    wrs = [r["win_rate"] for r in lb]
    yp = np.arange(len(lb))[::-1]
    cols = [GOLD_HEX, CYAN_HEX, GREEN_HEX, BLUE_HEX, AMBER_HEX, CORAL_HEX, CORAL_HEX, SLATE_HEX]
    bars = ax.barh(yp, wrs, color=cols, height=0.62, zorder=3)
    ax.axvline(25.0, color=GOLD_HEX, linestyle="--", linewidth=1.6, alpha=0.50, zorder=1)
    ax.set_yticks(yp)
    ax.set_yticklabels(names, fontsize=12.5, fontweight="bold")
    ax.set_xlim(0, 72)
    ax.set_xlabel("Win Share (%) Across 100,000 4-Player Games", fontsize=12, color=MUTED_HEX)
    for b, w, r in zip(bars, wrs, lb):
        ax.text(w + 1.1, b.get_y() + b.get_height() / 2, f"{w:.1f}%  (T1: {r['avg_t1']:.1f})",
                va="center", ha="left", fontsize=12, fontweight="bold", color=TEXT_HEX, zorder=5,
                bbox=dict(boxstyle="round,pad=0.14", facecolor=PANEL_HEX, edgecolor="none"))
    plt.tight_layout(pad=1.0)
    paste_mpl_panel(im, d, fig, 60, 286, W - 120, 620, border=GOLD)

    draw_insight_box(d, 932, 286,
                     "THE 1-PLY HORIZON ILLUSION",
                     "At 1-ply depth (no search), Over-Builder 8+ T1 (52.2%) and GTO Eval 1-Ply (51.5%, buying 10.9 T1s!) dominate while Big-Money Rush starves at 0.64%. But is 10 T1s actually optimal?",
                     accent=GOLD, title_size=26, body_size=23)
    draw_footer(d, 2, total, GOLD)
    paths.append(save_slide(im, folder, "slide_02_100k_leaderboard.png"))

    # Slide 3: Why Big-Money & Rigid 5-6 T1 Failed in 100k
    im, d = new_canvas(CORAL)
    draw_header(d, "Part 02  ·  Why Naive Bots Stall", 3, total, CORAL)
    draw_title(d, "Why Saving for T2/T3 Fails\nWithout Lookahead Search",
               "Three opponents drain the 7-gem bank and snipe exposed targets.", y=102, title_size=46)

    rrect(d, (60, 294, W - 60, 880), r=22, fill=PANEL, outline=CORAL, width=2)
    cards_comp = [
        ("Big-Money T2/T3 Rush", "0.64% WR · Elo 815", "Avg 0.79 T1, 2.63 T2, 0.03 T3, 5.05 VP. Skips cheap discounts, gets bank-choked, never reaches 15 VP.", CORAL),
        ("2-Color Specialist", "4.85% WR · Elo 1174", "Avg 3.55 T1, 3.36 T2, 7.30 VP. Rigid color lock ignores open board deals when 3 rivals drain those 2 colors.", AMBER),
        ("5–6 T1 -> T2/T3 Script", "18.57% WR · Elo 1434", "Avg 5.56 T1, 4.73 T2, 0.51 reserves. Leaves high-VP Tier-2s exposed without surgical Gold reserves!", CYAN),
        ("Over-Build 8+ T1", "52.15% WR · Elo 1706", "Avg 9.46 T1, 4.15 T2, 1.04 Nobles. Beats myopic 1-ply bots via raw discount volume — until REAL search arrives!", GOLD),
    ]
    cy = 324
    for ttl, stat, desc, col in cards_comp:
        rrect(d, (92, cy, W - 92, cy + 122), r=16, fill=PANEL2, outline=col, width=2)
        d.text((116, cy + 16), ttl, font=F(25, True), fill=col)
        sw = text_w(d, stat, F(22, True))
        d.text((W - 116 - sw, cy + 18), stat, font=F(22, True), fill=TEXT)
        draw_wrapped(d, 116, cy + 54, 840, desc, size=20, color=MUTED, line_gap=5)
        cy += 136

    draw_insight_box(d, 906, 312,
                     "NOW ADD MULTI-TURN EQUILIBRIUM SEARCH...",
                     "What happens if we take #2 GTO Eval (1-Ply) — keeping the EXACT SAME evaluation function — and add 400-sim SO-ISMCTS + 200-iter 4p DCFR + Exact Max^n? Swipe ->",
                     accent=CORAL, title_size=26, body_size=24)
    draw_footer(d, 3, total, CORAL)
    paths.append(save_slide(im, folder, "slide_03_why_naive_fails.png"))

    # Slide 4: The Championship Flip (44.0% vs 32% vs 20% vs 4%)
    im, d = new_canvas(GOLD)
    draw_header(d, "Part 03  ·  The Championship Proof", 4, total, GOLD)
    draw_title(d, "Hybrid GTO Flips the Script:\n44.0% vs Top 3 Archetypes",
               "100-game Championship (+24 pp over 1-ply eval; ~5 pp SE).", y=102, title_size=46)

    ch = D["gto_championship"]
    fig, ax = plt.subplots(figsize=(9.2, 5.4))
    style_mpl_ax(ax, "y")
    xl = ["Hybrid GTO\n(IS-MCTS + DCFR\n+ Max^n)", "Over-Build\n8+ T1\n(#1 in 100k)", "GTO Eval\n1-Ply\n(Same Eval!)", "Noble\nHunter\n(#3 in 100k)"]
    yv = [ch["gto_win_rate"]] + [o["win_rate"] for o in ch["opponents"]]
    cs = [GOLD_HEX, CYAN_HEX, GREEN_HEX, VIOLET_HEX]
    bars = ax.bar(xl, yv, color=cs, width=0.52)
    ax.axhline(25.0, color=CORAL_HEX, linestyle="--", linewidth=1.8, label="25.0% 4-Player Parity")
    for b, v, c in zip(bars, yv, cs):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.2, f"{v:.1f}%", ha="center", va="bottom",
                fontsize=18, fontweight="bold", color=c)
    ax.set_ylim(0, 54)
    ax.set_ylabel("Win Rate (%) Over 100 Rotated Games", fontsize=13, color=MUTED_HEX)
    ax.set_title("Championship Pod: Identical Eval + Multi-Turn Search", fontsize=15.5, color=TEXT_HEX, loc="left", pad=12)
    ax.legend(loc="upper right", facecolor="#0B1325", edgecolor=BORDER_HEX, fontsize=12)
    ax.tick_params(axis="x", labelsize=12)
    plt.tight_layout(pad=1.2)
    paste_mpl_panel(im, d, fig, 60, 290, W - 120, 560, border=GOLD)

    draw_insight_box(d, 882, 336,
                     "SEARCH CHANGES THE META (WITH HONEST CAVEATS)",
                     "Hybrid hit 44.0% vs 32.0% Over-Build, 20.0% 1-ply eval, and 4.0% Noble Hunter (N=100, ~5 pp SE, fixed opponent seat order).\n\nSeparately, in our 360-game pure Hybrid mirror, winners averaged just 4.93 T1 + 5.13 T2 + 4.96 reserves (vs 10.91 T1 for 1-ply eval in 100k)!",
                     accent=GOLD, title_size=26, body_size=24)
    draw_footer(d, 4, total, GOLD)
    paths.append(save_slide(im, folder, "slide_04_championship_flip.png"))

    # Slide 5: True GTO Winner vs Loser Build Anatomy
    im, d = new_canvas(GREEN)
    draw_header(d, "Part 04  ·  Winner Anatomy", 5, total, GREEN)
    draw_title(d, "What Pure GTO Winners\nActually Buy (360 Games)",
               "Winners average 11.05 cards: ~5 T1 + 5 T2 + 1 T3.", y=102, title_size=48)

    W_g = D["gto_selfplay"]["winners"]
    L_g = D["gto_selfplay"]["losers"]
    fig, ax = plt.subplots(figsize=(9.2, 5.2))
    style_mpl_ax(ax, "y")
    ml = ["Tier-1\nCards", "Tier-2\nCards", "Tier-3\nCards", "Nobles", "Reserves\nUsed", "Max Color\nStack"]
    wv = [W_g["avg_t1"], W_g["avg_t2"], W_g["avg_t3"], W_g["avg_nobles"], W_g["avg_reserves"], W_g["avg_maxcol"]]
    lv = [L_g["avg_t1"], L_g["avg_t2"], L_g["avg_t3"], L_g["avg_nobles"], L_g["avg_reserves"], L_g["avg_maxcol"]]
    x = np.arange(len(ml))
    bw = 0.36
    b1 = ax.bar(x - bw / 2, wv, width=bw, label=f"GTO Winners ({W_g['avg_vp']:.1f} VP)", color=GOLD_HEX)
    b2 = ax.bar(x + bw / 2, lv, width=bw, label=f"Non-Winners ({L_g['avg_vp']:.1f} VP)", color=SLATE_HEX)
    for b, v in zip(b1, wv):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.14, f"{v:.2f}", ha="center", va="bottom", fontsize=11.5, fontweight="bold", color=GOLD_HEX)
    for b, v in zip(b2, lv):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.14, f"{v:.2f}", ha="center", va="bottom", fontsize=11, color=MUTED_HEX)
    ax.set_xticks(x)
    ax.set_xticklabels(ml, fontsize=12, fontweight="bold")
    ax.set_ylim(0, 6.75)
    ax.set_ylabel("Avg Count per Seat", fontsize=12.5, color=MUTED_HEX)
    ax.set_title("Pure 4p Hybrid Mirror: Winners vs Non-Winners (1,440 Seats)", fontsize=14.5, color=TEXT_HEX, loc="left", pad=12)
    ax.legend(loc="upper center", ncol=2, facecolor="#0B1325", edgecolor=BORDER_HEX, fontsize=11.5)
    plt.tight_layout(pad=1.1)
    paste_mpl_panel(im, d, fig, 60, 290, W - 120, 540, border=GREEN)

    draw_kpi_row(d, 856, 174, [
        ("R 7.4", "Avg First T1 Buy", "Often after T2 reserve", GREEN),
        ("R 8.2", "Avg First T2 Buy", "Almost same round as T1!", CYAN),
        ("R 20.2", "Avg First T3 Buy", "Pure endgame closer", GOLD),
    ])
    draw_insight_box(d, 1054, 166,
                     "THE REAL TIMELINE (CONDITIONAL ON BUYING EACH TIER)",
                     "Notice how early Tier-2 enters (Round 8.2 vs T1 Round 7.4)! 38.9% of P1's very first buys are already non-Tier-1 cards.",
                     accent=GREEN, title_size=24, body_size=21)
    draw_footer(d, 5, total, GREEN)
    paths.append(save_slide(im, folder, "slide_05_true_gto_anatomy.png"))

    # Slide 6: The Plot Twist — Modal Peak at 5 T1s AND U-Shaped Win Curve
    im, d = new_canvas(CYAN)
    draw_header(d, "Part 05  ·  Plot Twist #1", 6, total, CYAN)
    draw_title(d, "Modal Peak at 5 T1s —\nWith a U-Shaped Win Curve!",
               "57.2% of GTO wins finish with 3–6 T1s, yet extremes win huge.", y=102, title_size=46)

    t1c = D["gto_selfplay"]["t1_curve_gto"]
    xl = [r["label"] for r in t1c]
    sh = [r["share_of_winners"] for r in t1c]
    wr = [r["win_rate"] for r in t1c]
    x = np.arange(len(xl))

    fig, ax = plt.subplots(figsize=(9.2, 5.4))
    style_mpl_ax(ax, "y")
    bcols = [CYAN_HEX if l in ("3", "4", "5", "6") else "#2C3E5E" for l in xl]
    bcols[5] = GOLD_HEX
    bars = ax.bar(x, sh, color=bcols, width=0.62, label="% Share of All GTO Winners (Bars)")
    for i, (b, s) in enumerate(zip(bars, sh)):
        if s >= 5.0:
            if i == 7:
                ax.text(b.get_x() + b.get_width() / 2, s - 1.4, f"{s:.0f}%", ha="center", va="top", fontsize=11.5, fontweight="bold", color=TEXT_HEX)
            else:
                ax.text(b.get_x() + b.get_width() / 2, s + 0.5, f"{s:.0f}%", ha="center", va="bottom", fontsize=11.5, fontweight="bold", color=TEXT_HEX)
    ax.set_xticks(x)
    ax.set_xticklabels(xl, fontsize=13, fontweight="bold")
    ax.set_xlabel("Final Tier-1 Cards Bought", fontsize=12.5, color=MUTED_HEX)
    ax.set_ylabel("% Share of All Winners", fontsize=12.5, color=CYAN_HEX)
    ax.set_ylim(0, 23)
    ax.set_title("Share of Winners (Bars) vs Conditional Win % (Coral Line)", fontsize=14.5, color=TEXT_HEX, loc="left", pad=12)

    axr = ax.twinx()
    axr.spines["top"].set_visible(False)
    axr.spines["right"].set_color(CORAL_HEX)
    axr.plot(x, wr, color=CORAL_HEX, marker="o", linewidth=2.8, markersize=7, label="Conditional Win Rate % (Line)")
    axr.axhline(25.0, color=MUTED_HEX, linestyle=":", linewidth=1.2)
    axr.set_ylabel("Conditional Win Rate (%)", fontsize=12.5, color=CORAL_HEX)
    axr.tick_params(axis="y", colors=CORAL_HEX, labelsize=12)
    axr.set_ylim(0, 64)
    axr.annotate("47.1% WR\n(0 T1!)", xy=(0, 47.1), xytext=(1.1, 55),
                 arrowprops=dict(arrowstyle="->", color=CORAL_HEX, lw=1.6), fontsize=11.5, fontweight="bold", color=CORAL_HEX)
    axr.annotate("53.4% WR\n(9+ T1!)", xy=(9, 53.4), xytext=(7.2, 57),
                 arrowprops=dict(arrowstyle="->", color=CORAL_HEX, lw=1.6), fontsize=11.5, fontweight="bold", color=CORAL_HEX)

    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = axr.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper center", facecolor="#0B1325", edgecolor=BORDER_HEX, fontsize=10.5)
    plt.tight_layout(pad=1.1)
    paste_mpl_panel(im, d, fig, 60, 290, W - 120, 560, border=CYAN)

    draw_insight_box(d, 882, 336,
                     "MODAL CENTER AT 5 T1s — OBSERVATIONAL U-CURVE",
                     "Classic '5 T1s' hits the exact modal peak (17.2% of winner share; 57.2% land in 3–6 T1s). Observationally, conditional win share is U-shaped (0 T1: 47.1%, n=17; 9+ T1: 53.4%, n=59) — reflecting board adaptation, not a fixed quota.",
                     accent=CYAN, title_size=26, body_size=23)
    draw_footer(d, 6, total, CYAN)
    paths.append(save_slide(im, folder, "slide_06_u_shaped_curve.png"))

    # Slide 7: Plot Twist #2 — Half of All GTO Tier-1 Buys Happen in the Endgame!
    im, d = new_canvas(VIOLET)
    draw_header(d, "Part 06  ·  Plot Twist #2", 7, total, VIOLET)
    draw_title(d, "Half of All GTO Tier-1 Buys\nHappen in the Endgame!",
               "You don't front-load 5 T1s and stop — you sprinkle free T1s late.", y=102, title_size=46)

    # Exact numbers from study_100k_results.json phase_profile:
    # Early 1516 (23.2%), Mid 1600 (24.5%), Endgame R17+ 3412 (52.3%)
    fig, ax = plt.subplots(figsize=(9.2, 5.2))
    style_mpl_ax(ax, "y")
    pl = ["Early Game\n(Rounds 1–8)", "Midgame\n(Rounds 9–16)", "Endgame\n(Rounds 17+)"]
    t1_sh = [23.2, 24.5, 52.3]
    t2_sh = [14.1, 33.0, 52.9]
    x = np.arange(3)
    bw = 0.35
    b1 = ax.bar(x - bw / 2, t1_sh, width=bw, label="Share of All GTO Tier-1 Buys", color=GREEN_HEX)
    b2 = ax.bar(x + bw / 2, t2_sh, width=bw, label="Share of All GTO Tier-2 Buys", color=CYAN_HEX)
    for b, v in zip(b1, t1_sh):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.3, f"{v:.1f}%", ha="center", va="bottom", fontsize=15, fontweight="bold", color=GREEN_HEX)
    for b, v in zip(b2, t2_sh):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.3, f"{v:.1f}%", ha="center", va="bottom", fontsize=15, fontweight="bold", color=CYAN_HEX)
    ax.set_xticks(x)
    ax.set_xticklabels(pl, fontsize=13.5, fontweight="bold")
    ax.set_ylim(0, 64)
    ax.set_ylabel("% of Total Buys in That Tier", fontsize=13, color=MUTED_HEX)
    ax.set_title("When Hybrid GTO Actually Buys Tier-1 & Tier-2 Cards (40,072 Turns)", fontsize=14.2, color=TEXT_HEX, loc="left", pad=12)
    ax.legend(loc="upper left", facecolor="#0B1325", edgecolor=BORDER_HEX, fontsize=12)
    plt.tight_layout(pad=1.2)
    paste_mpl_panel(im, d, fig, 60, 290, W - 120, 548, border=VIOLET)

    draw_insight_box(d, 870, 348,
                     "WHY LATE TIER-1 BUYS HAPPEN (AND AN HONEST CAVEAT)",
                     "52.3% of GTO's Tier-1 purchases happen at Round 17+ (50.2% in our T3 probe sample)! Once you own 4–6 bonuses, cheap T1 cards drop to 0–1 gems — grabbing 1-VP closers or finishing a +3 VP Noble.\n\n(Bonus transparency: our eval.rs late-game bonus weight of 1.80 also makes free 0-VP T1s slightly sticky late — something we're tuning in v2!)",
                     accent=VIOLET, title_size=25, body_size=22)
    draw_footer(d, 7, total, VIOLET)
    paths.append(save_slide(im, folder, "slide_07_endgame_t1_surprise.png"))

    # Slide 8: Playbook Takeaway + CTA
    im, d = new_canvas(CYAN)
    draw_header(d, "The Verdict  ·  Save This Slide", 8, total, CYAN)
    draw_title(d, "Flexibility Beats Quotas:\nHow to Draft T1 vs T2", y=102, title_size=48)

    pts = [
        ("MYTH:", "Always buy 5–6 T1s before touching Tier 2.", CORAL),
        ("REALITY:", "38.9% of P1's very first buys are non-Tier-1 — and conditional first T2 purchase lands at avg Round 8.2.", GREEN),
        ("SWEET SPOT:", "Most wins finish around ~5 T1 + 5 T2 + 1 T3, with 3–4 bonuses concentrated in 1–2 primary colors.", GOLD),
        ("ADAPT:", "On cheap Noble boards, ride 8–9+ T1s (53.4% WR). On rich T2+Gold boards, skip T1s ruthlessly (47.1% WR at 0 T1).", CYAN),
    ]
    py = 266
    for tag, txt, col in pts:
        rrect(d, (60, py, W - 60, py + 168), r=18, fill=PANEL, outline=col, width=2)
        d.rectangle((62, py + 2, 76, py + 166), fill=col)
        d.text((100, py + 22), tag, font=F(25, True), fill=col)
        draw_wrapped(d, 100, py + 62, 880, txt, size=24, color=TEXT, line_gap=8)
        py += 186

    rrect(d, (60, 1024, W - 60, 1226), r=20, fill=PANEL2, outline=GOLD, width=3)
    d.text((94, 1046), "TEST T1 VS T2 PIVOTS LIVE IN YOUR BROWSER", font=F(25, True), fill=GOLD)
    d.text((94, 1092), "matthewlandonyin.com/demos/splendor-gto/", font=F(28, True), fill=CYAN)
    d.text((94, 1144), "Full 100,000-game study JSON & Rust source:  github.com/mlyin/splendor-gto-solver", font=F(20, False), fill=MUTED)
    draw_footer(d, 8, total, CYAN, right_cta="SAVE & SHARE")
    paths.append(save_slide(im, folder, "slide_08_takeaway_cta.png"))
    return paths


# ============================================================================
# CAROUSEL 5: Why Chess AI Breaks at 4-Player Board Games
# ============================================================================
def build_carousel_05():
    folder = "carousel_05_minimax_vs_4p_simplex"
    total = 8
    paths = []

    def draw_tetrahedron(d, cx, cy, scale=215, hide_p3_label=False):
        """Draw a crisp 3Blue1Brown-style 3D wireframe tetrahedron (3D simplex Delta^3)."""
        v1 = (cx - int(scale * 0.08), cy - int(scale * 0.92))    # P1 Top (Gold)
        v2 = (cx - int(scale * 1.12), cy + int(scale * 0.58))    # P2 Bottom-Left (Cyan)
        v3 = (cx + int(scale * 0.68), cy + int(scale * 0.72))    # P3 Bottom-Right (Green)
        v4 = (cx + int(scale * 1.12), cy - int(scale * 0.16))    # P4 Right-Back (Violet)

        # Back edges
        for a, b in [(v2, v4), (v1, v4), (v3, v4)]:
            d.line((a, b), fill=BORDER, width=3)
        # Front edges
        for a, b, col in [(v1, v2, CYAN), (v1, v3, GREEN), (v2, v3, GOLD)]:
            d.line((a, b), fill=col, width=4)

        # Center parity point [25, 25, 25, 25]
        mid = (int((v1[0] + v2[0] + v3[0] + v4[0]) / 4), int((v1[1] + v2[1] + v3[1] + v4[1]) / 4))
        d.ellipse((mid[0] - 11, mid[1] - 11, mid[0] + 11, mid[1] + 11), fill=TEXT, outline=GOLD, width=3)
        # Clean pill to the left of center so zero overlap with any vertex!
        rrect(d, (mid[0] - 254, mid[1] - 62, mid[0] - 26, mid[1] - 20), r=10, fill=BG, outline=GOLD, width=2)
        d.line((mid[0] - 26, mid[1] - 32, mid[0] - 10, mid[1] - 6), fill=GOLD, width=2)
        d.text((mid[0] - 242, mid[1] - 53), "Parity [25,25,25,25]", font=F(19, True), fill=TEXT)

        # Vertices + Labels
        verts = [
            (v1, "P1 = 100%", GOLD, 22, -16),
            (v2, "P2 = 100%", CYAN, -58, 22),
            (v3, "P3 = 100%", GREEN, 22, -12),
            (v4, "P4 = 100%", VIOLET, -58, -42),
        ]
        for idx_v, ((vx, vy), lbl, col, ox, oy) in enumerate(verts):
            d.ellipse((vx - 14, vy - 14, vx + 14, vy + 14), fill=col, outline=DARK, width=3)
            if hide_p3_label and idx_v == 2:
                d.text((vx - 145, vy + 22), lbl, font=F(21, True), fill=col)
            else:
                d.text((vx + ox, vy + oy), lbl, font=F(21, True), fill=col)
        return v1, v2, v3, v4, mid

    # Slide 1: Cover
    im, d = new_canvas(CYAN)
    draw_header(d, "Systems & Game Theory Deep Dive", 1, total, CYAN)
    d.rectangle((60, 118, 72, 376), fill=CYAN)
    draw_wrapped(d, 96, 116, 920, "Why Chess AI Breaks\nat 4-Player\nBoard Games", size=66, color=TEXT, bold=True, line_gap=10)
    draw_wrapped(d, 96, 392, 920, "From 1D Minimax to the 3D Probability Simplex Δ³: building a 4-player Splendor solver in zero-dependency Rust.", size=26, color=MUTED, line_gap=10)

    rrect(d, (60, 514, W - 60, 960), r=24, fill=PANEL, outline=CYAN, width=2)
    d.text((92, 536), "3D PROBABILITY SIMPLEX Δ³   ·   p1 + p2 + p3 + p4 = 1", font=F(21, True), fill=GOLD)
    draw_tetrahedron(d, W // 2 - 20, 764, scale=176)

    draw_kpi_row(d, 992, 224, [
        ("10,319 LOC", "Zero-Dep Rust", "0 external crates", GOLD),
        ("32,051/s", "4p Games / Sec", "100k games in 3.12s", CYAN),
        ("0.090 pp", "Root Action Gap", "Non-exact solver turns", GREEN),
    ])
    draw_footer(d, 1, total, CYAN)
    paths.append(save_slide(im, folder, "slide_01_cover.png"))

    # Slide 2: 2-Player Games Live on a 1D Line
    im, d = new_canvas(GOLD)
    draw_header(d, "Geometry 01  ·  2-Player Zero-Sum", 2, total, GOLD)
    draw_title(d, "Chess & Go Live on a\n1-Dimensional Line",
               "One scalar score V tells you everything: u1 + u2 = 1.", y=102, title_size=48)

    rrect(d, (60, 290, W - 60, 816), r=22, fill=PANEL, outline=GOLD, width=2)
    d.text((96, 326), "1D MINIMAX TUG-OF-WAR", font=F(24, True), fill=GOLD)

    # Number line
    ly = 520
    d.line((130, ly, 950, ly), fill=BORDER, width=8)
    d.line((130, ly, 650, ly), fill=GOLD, width=8)
    d.line((650, ly, 950, ly), fill=CYAN, width=8)
    d.ellipse((116, ly - 14, 144, ly + 14), fill=GOLD)
    d.ellipse((936, ly - 14, 964, ly + 14), fill=CYAN)
    d.ellipse((634, ly - 16, 666, ly + 16), fill=TEXT, outline=GREEN, width=4)

    d.text((96, 444), "P1 Wins (1, 0)", font=F(24, True), fill=GOLD)
    d.text((776, 444), "P2 Wins (0, 1)", font=F(24, True), fill=CYAN)
    d.text((540, 558), "State: [63%, 37%]", font=F(25, True), fill=GREEN)

    # Arrows showing opposite directions
    rrect(d, (96, 626, 512, 784), r=16, fill=PANEL2, outline=GOLD, width=2)
    d.text((120, 646), "P1 MAXIMIZES  (+V)", font=F(24, True), fill=GOLD)
    draw_wrapped(d, 120, 686, 370, "Pushes point left. Every -1% for P2 is strictly +1% for P1.", size=21, color=TEXT, line_gap=7)

    rrect(d, (568, 626, 984, 784), r=16, fill=PANEL2, outline=CYAN, width=2)
    d.text((592, 646), "P2 MINIMIZES  (-V)", font=F(24, True), fill=CYAN)
    draw_wrapped(d, 592, 686, 370, "Pushes point right. Alpha-Beta prunes cleanly on opposing goals.", size=21, color=TEXT, line_gap=7)

    draw_insight_box(d, 850, 368,
                     "WHY STOCKFISH / ALPHAZERO WORK SO WELL IN 2P",
                     "Because the payoff vector [p1, p2] has only 1 degree of freedom, maximizing p1 is mathematically identical to minimizing p2. That single symmetry unlocks Minimax, Alpha-Beta pruning, and unique Nash values.",
                     accent=GOLD, title_size=26, body_size=24)
    draw_footer(d, 2, total, GOLD)
    paths.append(save_slide(im, folder, "slide_02_2p_line.png"))

    # Slide 3: 4-Player Games Live Inside a 3D Probability Simplex Delta^3
    im, d = new_canvas(CYAN)
    draw_header(d, "Geometry 02  ·  3D Probability Simplex Δ³", 3, total, CYAN)
    draw_title(d, "4-Player Games Live on a\n3D Tetrahedron Simplex Δ³",
               "Payoffs are 4-vectors [p1, p2, p3, p4] with 3 degrees of freedom!", y=102, title_size=46)

    rrect(d, (60, 290, W - 60, 824), r=22, fill=PANEL, outline=CYAN, width=2)
    v1, v2, v3, v4, mid = draw_tetrahedron(d, W // 2 - 20, 526, scale=188, hide_p3_label=True)

    # Draw a red drift arrow from center toward P3/P4 edge!
    drift = (mid[0] + 104, mid[1] + 52)
    d.line((mid, drift), fill=CORAL, width=6)
    d.ellipse((drift[0] - 10, drift[1] - 10, drift[0] + 10, drift[1] + 10), fill=CORAL, outline=TEXT, width=2)
    rrect(d, (546, 712, 988, 800), r=14, fill=PANEL2, outline=CORAL, width=2)
    draw_wrapped(d, 566, 725, 404, "P1 spite-blocks P2 -> equity drifts toward the P3–P4 edge!", size=20, color=CORAL, bold=True, line_gap=5)

    draw_insight_box(d, 858, 360,
                     "MINIMAX HAS NO MEANING IN 3D SPACE",
                     "In a tetrahedron, pulling AWAY from P2's corner does NOT automatically pull toward P1's corner — you can easily push the state toward the P3–P4 edge!\n\nEvery node in our search tree must propagate a full 4-float equity vector [p1, p2, p3, p4], never a single scalar.",
                     accent=CYAN, title_size=26, body_size=24)
    draw_footer(d, 3, total, CYAN)
    paths.append(save_slide(im, folder, "slide_03_4p_simplex.png"))

    # Slide 4: Why Paranoid Search Also Fails
    im, d = new_canvas(CORAL)
    draw_header(d, "Pitfall  ·  Paranoid Search vs Self-Interest", 4, total, CORAL)
    draw_title(d, "Why 'Paranoid Search'\nAlso Fails in Splendor",
               "Assuming a 3-vs-1 coalition is just as wrong as ignoring rivals.", y=102, title_size=48)

    rrect(d, (60, 294, W - 60, 568), r=20, fill=PANEL, outline=CORAL, width=2)
    d.text((94, 322), "PARANOID ASSUMPTION:  u_opp = -u_me", font=F(26, True), fill=CORAL)
    draw_wrapped(d, 94, 372, 892, "Paranoid search pretends P2, P3, and P4 form a suicide pact solely to stop YOU — sacrificing their own VP tempo to hate-draft every card you touch.\n\nResult: pathologically timid play that avoids strong multi-turn Tier-2 plans.",
                 size=24, color=TEXT, line_gap=8)

    rrect(d, (60, 596, W - 60, 870), r=20, fill=PANEL, outline=GREEN, width=2)
    d.text((94, 624), "MULTIPLAYER EQUILIBRIUM:  EACH SEAT MAXIMIZES u_i", font=F(26, True), fill=GREEN)
    draw_wrapped(d, 94, 674, 892, "Real opponents are self-interested! As our 19,992-game Kingmaking test proved, any player who acts like a 2-player blocker collapses to 4.27% WR while passive rivals hit 31.91%.\n\nVector-valued search models rational rivals trying to WIN, not just stop you.",
                 size=24, color=TEXT, line_gap=8)

    draw_insight_box(d, 900, 318,
                     "THE TECHNICAL CAVEAT WE RESPECT",
                     "Multiplayer constant-sum games may admit multiple Nash equilibria with different payoffs. Our hybrid solver makes no global Nash or CCE guarantee — it targets strong empirical play in real time.",
                     accent=CORAL, title_size=25, body_size=23)
    draw_footer(d, 4, total, CORAL)
    paths.append(save_slide(im, folder, "slide_04_why_paranoid_fails.png"))

    # Slide 5: The 4-Stage Equilibrium Pipeline
    im, d = new_canvas(GOLD)
    draw_header(d, "Architecture  ·  How We Solved It", 5, total, GOLD)
    draw_title(d, "Our 4-Stage Multiplayer\nHybrid GTO Pipeline", y=102, title_size=48)

    stages = [
        ("DISPATCH", "Selective PIMC-Max^n Endgame (endgame.rs)", "Checked FIRST at >=13 VP, final round, or City proximity. Uses selective branching, TT caching & shallow sum(u_i)=1 cutoffs.", VIOLET),
        ("STAGE 1", "4-Vector SO-ISMCTS (is_mcts.rs)", "All other turns: scoped worker trees determinize decks & hidden reserves, propagating [p1, p2, p3, p4] via availability-damped PUCT.", CYAN),
        ("STAGE 2", "Calibrated 4p Value Backbone (eval.rs)", "Enforces Splendor economics: permanent bonuses (2.65 early -> 1.80 late) & VP (4.4+, quadratic >=10) outweigh temporary gems (0.34).", GREEN),
        ("STAGE 3", "Local RM+ & Truncated Logit Refiner (cfr.rs)", "Runs DCFR-inspired positive-regret RM+ over top 8 MCTS moves (2 opponent plies), blended 55/45 with truncated logit (tau=0.0055).", GOLD),
    ]
    sy = 250
    for idx, (tag, st, sb, col) in enumerate(stages):
        rrect(d, (60, sy, W - 60, sy + 206), r=18, fill=PANEL, outline=col, width=2)
        d.rectangle((62, sy + 2, 76, sy + 204), fill=col)
        rrect(d, (100, sy + 20, 240, sy + 58), r=10, fill=PANEL2, outline=col, width=2)
        d.text((118, sy + 28), tag, font=F(20, True), fill=col)
        d.text((258, sy + 24), st, font=F(25, True), fill=TEXT)
        draw_wrapped(d, 100, sy + 76, 884, sb, size=22, color=MUTED, line_gap=7)
        if idx < 3:
            d.text((W // 2 - 10, sy + 207), "v", font=F(22, True), fill=GOLD)
        sy += 238

    draw_footer(d, 5, total, GOLD)
    paths.append(save_slide(im, folder, "slide_05_four_stage_engine.png"))

    # Slide 6: Phase Mixing Decay (Exact Consistent Denominator = All Phase Decisions)
    im, d = new_canvas(GREEN)
    draw_header(d, "Telemetry  ·  40,072 Main Decisions", 6, total, GREEN)
    draw_title(d, "Solver Mixes Early, Then\nSharpens in Endgames",
               "Mean root action gap: 0.090 pp across recorded non-exact reports.", y=102, title_size=46)

    ph = D["gto_selfplay"]["phase_profile"]
    fig, ax = plt.subplots(figsize=(9.2, 5.4))
    style_mpl_ax(ax, "y")
    xl = ["Early Game\n(R1–8 · 11.5k)", "Midgame\n(R9–16 · 11.5k)", "Endgame\n(R17+ · 17.0k)"]
    mx = [p["mixed_pct"] for p in ph]
    non_mx = [round(100.0 - m, 2) for m in mx]
    x = np.arange(3)
    bw = 0.35
    b1 = ax.bar(x - bw / 2, mx, width=bw, label="Mixed Spots (>=2 moves >=10% weight)", color=CYAN_HEX)
    b2 = ax.bar(x + bw / 2, non_mx, width=bw, label="Single-Lead / Unmixed Spots (Complement)", color=GOLD_HEX)
    for b, v in zip(b1, mx):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.1f}%", ha="center", va="bottom", fontsize=15.5, fontweight="bold", color=CYAN_HEX)
    for b, v in zip(b2, non_mx):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.1f}%", ha="center", va="bottom", fontsize=15.5, fontweight="bold", color=GOLD_HEX)
    ax.set_xticks(x)
    ax.set_xticklabels(xl, fontsize=12.8, fontweight="bold")
    ax.set_ylim(0, 92)
    ax.set_ylabel("% of All Phase Main Decisions", fontsize=13, color=MUTED_HEX)
    ax.set_title("Strategy Mixing Rate by Game Phase (Consistent Denominator)", fontsize=14.8, color=TEXT_HEX, loc="left", pad=12)
    ax.legend(loc="upper left", facecolor="#0B1325", edgecolor=BORDER_HEX, fontsize=11.5)
    plt.tight_layout(pad=1.2)
    paste_mpl_panel(im, d, fig, 60, 290, W - 120, 560, border=GREEN)

    draw_insight_box(d, 882, 336,
                     "WHY MIXING DECAYS ACROSS THE GAME",
                     "In Rounds 1–8, open gem takes and reserves often tie closely in EV, so 40.0% of decisions split >=10% weight across 2+ actions.\n\nBy Midgame (28.4%) and Endgame (25.4%), winning VP races narrow sharply onto clear best lines.",
                     accent=GREEN, title_size=26, body_size=24)
    draw_footer(d, 6, total, GREEN)
    paths.append(save_slide(im, folder, "slide_06_dcfr_mixing_curve.png"))

    # Slide 7: How Exact Max^n Prunes Without Alpha-Beta
    im, d = new_canvas(VIOLET)
    draw_header(d, "Endgame Search  ·  Exact Max^n", 7, total, VIOLET)
    draw_title(d, "How 4-Player Max^n Prunes\nWithout Alpha-Beta",
               "Non-negative payoffs summing to 1.0 give shallow upper-bound cutoffs.", y=102, title_size=46)

    rrect(d, (60, 290, W - 60, 838), r=22, fill=PANEL, outline=VIOLET, width=2)
    d.text((96, 320), "SHALLOW UPPER-BOUND PRUNING ON THE 3D SIMPLEX Δ³", font=F(23, True), fill=VIOLET)

    # Root node
    rrect(d, (350, 376, 730, 456), r=16, fill=PANEL2, outline=GOLD, width=3)
    d.text((386, 398), "ROOT (P1)  ·  sum(u_i) = 1.0", font=F(24, True), fill=GOLD)

    # Branch lines
    d.line((450, 456, 280, 536), fill=GREEN, width=4)
    d.line((630, 456, 800, 536), fill=CORAL, width=4)

    # Left child (evaluated: parent P1 incumbent b = 0.65)
    rrect(d, (96, 526, 512, 718), r=16, fill=PANEL2, outline=GREEN, width=3)
    d.text((120, 548), "BRANCH A: P1 INCUMBENT b", font=F(21, True), fill=GREEN)
    d.text((120, 586), "Result: [0.65, 0.20, 0.10, 0.05]", font=F(21, True), fill=TEXT)
    draw_wrapped(d, 120, 628, 372, "P1 already guarantees b = 0.65. Any child must beat 0.65 to matter.", size=20, color=GREEN, line_gap=6)

    # Right child (distinct player q finds u_q >= 1 - b => u_p <= b!)
    rrect(d, (568, 526, 984, 718), r=16, fill=PANEL2, outline=CORAL, width=3)
    d.text((592, 548), "BRANCH B: SHALLOW CUTOFF", font=F(21, True), fill=CORAL)
    d.text((592, 586), "If child q finds u_q >= 1 - b:", font=F(21, True), fill=TEXT)
    draw_wrapped(d, 592, 628, 372, "Then u_p <= 1 - u_q <= b (<= 0.65). Branch B cannot beat A -> stop!", size=20, color=CORAL, line_gap=6)

    # Stats bar inside panel
    rrect(d, (96, 744, 984, 810), r=14, fill=BG, outline=BORDER, width=2)
    d.text((118, 762), "360 Mirror Games:  228 Flagged Exact Calls · 4 Flagged Forced Wins", font=F(21, True), fill=CYAN)

    draw_insight_box(d, 868, 350,
                     "WHY SELECTIVE MAX^N HELPS IN SPLENDOR ENDGAMES",
                     "46.4% of pure mirror games finish with a winning score of 16–18+ VP (and 1.4%–3.9% hit fewest-cards tie-breakers).\n\nDepth- and budget-limited PIMC-Max^n resolves sharp final-round races directly instead of relying on noisy rollouts.",
                     accent=VIOLET, title_size=26, body_size=24)
    draw_footer(d, 7, total, VIOLET)
    paths.append(save_slide(im, folder, "slide_07_exact_maxn_pruning.png"))

    # Slide 8: Open Source Zero-Dep Rust + Browser Demo CTA
    im, d = new_canvas(CYAN)
    draw_header(d, "Open-Source Release  ·  Try It Live", 8, total, CYAN)
    draw_title(d, "Zero-Dependency Rust +\nLive Browser GTO Studio", y=102, title_size=48)

    specs = [
        ("ZERO EXTERNAL CRATES IN CARGO.TOML", "10,319 tracked LOC pure Rust std: custom Xoshiro256++ PRNG, JSON parser, HTTP/1.1 server, SO-ISMCTS, local RM+, PIMC-Max^n & NN bridge.", GOLD),
        ("12-VARIANT TURNPHASE STATE MACHINE", "Supports Base Splendor + all 4 Cities of Splendor expansions simultaneously (Cities, Trading Posts, Orient, Strongholds).", GREEN),
        ("MEASURED BENCHMARKS", "100,000 Base games in 3.12s (32,051 games/sec · ~3.61M turns/sec) · Base opening median 13 ms (1,600 sims, 4 threads) · 44.0% Championship WR.", CYAN),
    ]
    sy = 266
    for st, sb, col in specs:
        rrect(d, (60, sy, W - 60, sy + 216), r=18, fill=PANEL, outline=col, width=2)
        d.rectangle((62, sy + 2, 76, sy + 214), fill=col)
        d.text((100, sy + 26), st, font=F(25, True), fill=col)
        draw_wrapped(d, 100, sy + 72, 884, sb, size=24, color=TEXT, line_gap=8)
        sy += 242

    rrect(d, (60, 1004, W - 60, 1226), r=20, fill=PANEL2, outline=GOLD, width=3)
    d.text((94, 1028), "PLAY THE ZERO-BACKEND BROWSER SOLVER LIVE", font=F(26, True), fill=GOLD)
    d.text((94, 1076), "matthewlandonyin.com/demos/splendor-gto/", font=F(29, True), fill=CYAN)
    d.text((94, 1130), "Source Code + 100k Study + PyTorch MPS ResNet:", font=F(21, False), fill=TEXT)
    d.text((94, 1168), "github.com/mlyin/splendor-gto-solver", font=F(24, True), fill=GREEN)
    draw_footer(d, 8, total, CYAN, right_cta="SAVE & SHARE")
    paths.append(save_slide(im, folder, "slide_08_open_source_cta.png"))
    return paths


def main():
    all_paths = []
    for fn in [build_carousel_01, build_carousel_02, build_carousel_03, build_carousel_04, build_carousel_05]:
        res = fn()
        all_paths.extend(res)
        print(f"Rendered {len(res)} slides -> {os.path.dirname(res[0])}")
    print(f"TOTAL RENDERED CAROUSEL PNGs: {len(all_paths)}")


if __name__ == "__main__":
    main()
