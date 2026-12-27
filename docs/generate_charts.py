#!/usr/bin/env python3
"""Generate 7 high-DPI dark-editorial charts from real Hybrid GTO + 100k-game study data."""

import json
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

BASE_DIR = "/Users/mlyin/.gemini/antigravity/scratch/splendor-solver/docs"
DATA_PATH = os.path.join(BASE_DIR, "study_100k_results.json")
OUT_DIR = os.path.join(BASE_DIR, "charts")
os.makedirs(OUT_DIR, exist_ok=True)

with open(DATA_PATH, "r") as f:
    D = json.load(f)

# Brand Dark-Editorial Quant Palette (matches PPTX canvas seamlessly)
BG = "#0B101B"
PANEL = "#121A2D"
BORDER = "#24324D"
TEXT = "#F1F5F9"
MUTED = "#94A3B8"
GOLD = "#F4D03F"
CYAN = "#58C4DD"
GREEN = "#34D399"
CORAL = "#FB7185"
VIOLET = "#B189C6"
AMBER = "#F59E0B"
SLATE = "#475569"

plt.rcParams.update({
    "figure.facecolor": BG,
    "axes.facecolor": PANEL,
    "axes.edgecolor": BORDER,
    "axes.labelcolor": TEXT,
    "text.color": TEXT,
    "xtick.color": MUTED,
    "ytick.color": TEXT,
    "grid.color": "#1E293B",
    "grid.alpha": 0.7,
    "font.family": "DejaVu Sans",
    "axes.titleweight": "bold",
})


def style_ax(ax, grid_axis="x"):
    ax.set_facecolor(PANEL)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        ax.spines[sp].set_color(BORDER)
        ax.spines[sp].set_linewidth(1.0)
    if grid_axis:
        ax.grid(axis=grid_axis, linestyle="--", linewidth=0.7, alpha=0.55)
        ax.set_axisbelow(True)


# ============================================================================
# CHART 1: What P1 Always Does (and Never Does) in Real Hybrid GTO
# ============================================================================
def make_chart_01():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.7), dpi=300, gridspec_kw={"width_ratios": [1.15, 1.0]})
    fig.patch.set_facecolor(BG)

    # Left: P1 Turn 1 exact breakdown
    t1 = D["gto_selfplay"]["p1_turn1"]
    labels = [x["label"].replace(" (Board-Hot)", "\n(Board-Hot)").replace(" (Off-Color)", "\n(Off-Color)") for x in t1]
    vals = [x["pct"] for x in t1]
    colors = [GOLD, CYAN, AMBER, CORAL, CORAL, CORAL, SLATE]
    y = np.arange(len(labels))[::-1]

    style_ax(ax1, "x")
    bars = ax1.barh(y, vals, color=colors, height=0.62, edgecolor="none")
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=9.8, fontweight="bold")
    ax1.set_xlim(0, 108)
    ax1.set_xlabel("% of P1 Turn-1 Decisions (360 Pure GTO Games)", fontsize=9.5, color=MUTED)
    ax1.set_title("P1 Turn-1 Action Distribution (Hybrid GTO)", fontsize=12, color=TEXT, pad=10, loc="left")

    for bar, v in zip(bars, vals):
        txt = f"{v:.1f}%"
        ax1.text(v + 1.5, bar.get_y() + bar.get_height() / 2, txt,
                 va="center", ha="left", fontsize=9.8, fontweight="bold",
                 color=GOLD if v > 50 else (CORAL if v == 0 else TEXT))

    # Right: P1 Early Game (Rounds 1-5) action mix
    e = D["gto_selfplay"]["p1_early_r1_5"]
    elabels = [x["action"] for x in e]
    evals = [x["pct"] for x in e]
    ecolors = [GOLD, AMBER, GREEN, CYAN, VIOLET, "#60A5FA", CORAL]
    y2 = np.arange(len(elabels))[::-1]

    style_ax(ax2, "x")
    bars2 = ax2.barh(y2, evals, color=ecolors, height=0.62)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(elabels, fontsize=9.8, fontweight="bold")
    ax2.set_xlim(0, 74)
    ax2.set_xlabel("% of P1 Actions in Rounds 1–5", fontsize=9.5, color=MUTED)
    ax2.set_title("P1 Opening Script: Rounds 1–5 Tempo", fontsize=12, color=TEXT, pad=10, loc="left")

    for bar, v in zip(bars2, evals):
        ax2.text(v + 1.1, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%",
                 va="center", ha="left", fontsize=9.8, fontweight="bold", color=TEXT)

    # Callout annotation box cleanly in open middle-right space (bars are <=13% here)
    r_avg = D["gto_selfplay"]["p1_first_buy_avg_round"]
    t1_pct = D["gto_selfplay"]["p1_first_buy_t1_pct"]
    avg_c = D["gto_selfplay"]["p1_first_buy_avg_cost"]
    box_txt = f"P1 First Purchase:\n• Avg Round: {r_avg:.2f}\n• Tier 1: {t1_pct:.1f}% | Tier 2: {100-t1_pct:.1f}%\n• Avg Gem Cost: {avg_c:.2f}"
    ax2.text(0.97, 0.56, box_txt, transform=ax2.transAxes, fontsize=8.8, va="center", ha="right",
             color=TEXT, bbox=dict(boxstyle="round,pad=0.55", facecolor="#0B1325", edgecolor=GOLD, linewidth=1.1))

    plt.tight_layout(pad=1.6)
    fig.savefig(os.path.join(OUT_DIR, "chart_01_p1_opening.png"), dpi=300, facecolor=BG)
    plt.close(fig)


# ============================================================================
# CHART 2: Phase Evolution + 4p DCFR Mixing Decay (40,072 Decisions)
# ============================================================================
def make_chart_02():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.7), dpi=300, gridspec_kw={"width_ratios": [1.35, 0.95]})
    fig.patch.set_facecolor(BG)

    phases = D["gto_selfplay"]["phase_profile"]
    pnames = [p["phase"] for p in phases]
    cats = ["Take 3", "Take 2", "Buy T1", "Buy T2", "Buy T3", "Reserve Vis"]
    ccols = [GOLD, AMBER, GREEN, CYAN, VIOLET, "#60A5FA"]

    x = np.arange(len(pnames))
    w = 0.125
    style_ax(ax1, "y")
    for ci, (cat, col) in enumerate(zip(cats, ccols)):
        vals = []
        for p in phases:
            m = {a["action"]: a["pct"] for a in p["mix"]}
            vals.append(m.get(cat, 0.0))
        offset = (ci - (len(cats) - 1) / 2) * w
        bars = ax1.bar(x + offset, vals, width=w * 0.92, label=cat, color=col)
        for b, v in zip(bars, vals):
            if v >= 3.0:
                ax1.text(b.get_x() + b.get_width() / 2, v + 0.8, f"{v:.0f}%",
                         ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=col)

    ax1.set_xticks(x)
    ax1.set_xticklabels(pnames, fontsize=10, fontweight="bold")
    ax1.set_ylim(0, 60)
    ax1.set_ylabel("% of GTO Main Actions", fontsize=9.5, color=MUTED)
    ax1.set_title("GTO Action Shift by Game Phase (40,072 Real Decisions)", fontsize=11.5, color=TEXT, pad=10, loc="left")
    ax1.legend(ncol=3, loc="upper right", frameon=True, facecolor="#0B1325", edgecolor=BORDER, fontsize=8.3)

    # Right: Pure vs Mixed DCFR Strategy Rate
    pure = [p["pure_pct"] for p in phases]
    mixed = [p["mixed_pct"] for p in phases]
    x2 = np.arange(len(pnames))
    w2 = 0.34
    style_ax(ax2, "y")
    b1 = ax2.bar(x2 - w2 / 2, mixed, width=w2, label="Mixed (2+ moves ≥10%)", color=CYAN)
    b2 = ax2.bar(x2 + w2 / 2, pure, width=w2, label="Pure (Top move ≥90%)", color=GOLD)
    for b, v in zip(b1, mixed):
        ax2.text(b.get_x() + b.get_width() / 2, v + 1.3, f"{v:.1f}%", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=CYAN)
    for b, v in zip(b2, pure):
        ax2.text(b.get_x() + b.get_width() / 2, v + 1.3, f"{v:.1f}%", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=GOLD)

    ax2.set_xticks(x2)
    ax2.set_xticklabels(["Early\n(R1–8)", "Mid\n(R9–16)", "Endgame\n(R17+)"], fontsize=9.8, fontweight="bold")
    ax2.set_ylim(0, 88)
    ax2.set_ylabel("% of Solved States", fontsize=9.5, color=MUTED)
    ax2.set_title("4p DCFR Mixing vs Pure Convergence", fontsize=11.5, color=TEXT, pad=10, loc="left")
    ax2.legend(loc="upper left", frameon=True, facecolor="#0B1325", edgecolor=BORDER, fontsize=8.2)

    gap = D["gto_selfplay"]["dcfr_metrics"]["mean_nash_gap_pct"]
    ex_n = int(D["gto_selfplay"]["dcfr_metrics"]["endgame_exact_calls"])
    ax2.text(0.97, 0.96, f"Mean ε-Nash Gap: {gap:.3f}%\nExact Maxⁿ Calls: {ex_n}",
             transform=ax2.transAxes, va="top", ha="right", fontsize=8.2, fontweight="bold", color=GREEN,
             bbox=dict(boxstyle="round,pad=0.4", facecolor="#0B1325", edgecolor=GREEN, linewidth=1.0))

    plt.tight_layout(pad=1.6)
    fig.savefig(os.path.join(OUT_DIR, "chart_02_phase_shift.png"), dpi=300, facecolor=BG)
    plt.close(fig)


# ============================================================================
# CHART 3: Anatomy of a GTO Winner vs Loser + Tier-1 Count Distribution
# ============================================================================
def make_chart_03():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.7), dpi=300, gridspec_kw={"width_ratios": [1.05, 1.15]})
    fig.patch.set_facecolor(BG)

    W = D["gto_selfplay"]["winners"]
    L = D["gto_selfplay"]["losers"]
    metrics = ["Tier-1\nCards", "Tier-2\nCards", "Tier-3\nCards", "Nobles\nClaimed", "Reserves\nUsed", "Max Single\nColor"]
    wvals = [W["avg_t1"], W["avg_t2"], W["avg_t3"], W["avg_nobles"], W["avg_reserves"], W["avg_maxcol"]]
    lvals = [L["avg_t1"], L["avg_t2"], L["avg_t3"], L["avg_nobles"], L["avg_reserves"], L["avg_maxcol"]]

    x = np.arange(len(metrics))
    bw = 0.35
    style_ax(ax1, "y")
    bars_w = ax1.bar(x - bw / 2, wvals, width=bw, label=f"GTO Winners (avg {W['avg_vp']:.1f} VP)", color=GOLD)
    bars_l = ax1.bar(x + bw / 2, lvals, width=bw, label=f"Non-Winners (avg {L['avg_vp']:.1f} VP)", color=SLATE)
    for b, v in zip(bars_w, wvals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.14, f"{v:.2f}", ha="center", va="bottom", fontsize=8.4, fontweight="bold", color=GOLD)
    for b, v in zip(bars_l, lvals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.14, f"{v:.2f}", ha="center", va="bottom", fontsize=8.1, color=MUTED)

    ax1.annotate("12× Noble Gap!", xy=(3 - bw / 2, 1.02), xytext=(2.85, 2.55),
                 arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.4),
                 fontsize=8.8, fontweight="bold", color=GREEN, ha="center")

    ax1.set_xticks(x)
    ax1.set_xticklabels(metrics, fontsize=8.8, fontweight="bold")
    ax1.set_ylim(0, 6.2)
    ax1.set_ylabel("Average Count per Game", fontsize=9.5, color=MUTED)
    ax1.set_title("Pure GTO Mirror Play: Winners vs Losers (1,440 Seats)", fontsize=11.3, color=TEXT, pad=10, loc="left")
    ax1.legend(loc="upper right", frameon=True, facecolor="#0B1325", edgecolor=BORDER, fontsize=8.5)

    # Right: Tier-1 distribution of GTO winners + conditional win rate
    t1c = D["gto_selfplay"]["t1_curve_gto"]
    xlbl = [r["label"] for r in t1c]
    share = [r["share_of_winners"] for r in t1c]
    wr = [r["win_rate"] for r in t1c]
    x2 = np.arange(len(xlbl))

    style_ax(ax2, "y")
    bar_cols = [CYAN if lbl in ("3", "4", "5", "6") else "#2C3E5E" for lbl in xlbl]
    bar_cols[5] = GOLD  # Highlight modal peak at 5 T1 cards!
    bars = ax2.bar(x2, share, color=bar_cols, width=0.62, label="% Share of All GTO Winners")
    for idx_b, (b, s) in enumerate(zip(bars, share)):
        if s >= 5.0:
            # Put label inside bar for bucket 7 where conditional win line crosses the bar top
            if idx_b == 7:
                ax2.text(b.get_x() + b.get_width() / 2, s - 1.6, f"{s:.1f}%", ha="center", va="top", fontsize=8.1, fontweight="bold", color=TEXT)
            else:
                ax2.text(b.get_x() + b.get_width() / 2, s + 0.45, f"{s:.1f}%", ha="center", va="bottom", fontsize=8.1, fontweight="bold", color=TEXT)

    ax2.set_xticks(x2)
    ax2.set_xticklabels(xlbl, fontsize=9.5, fontweight="bold")
    ax2.set_xlabel("Tier-1 Cards Bought by End of Game", fontsize=9.5, color=MUTED)
    ax2.set_ylabel("% Share of All GTO Winners (Bars)", fontsize=9.2, color=CYAN)
    ax2.set_ylim(0, 23)
    ax2.set_title("GTO Tier-1 Sweet Spot: Modal Peak at 5 T1s (57% in 3–6)", fontsize=11.3, color=TEXT, pad=10, loc="left")

    ax2r = ax2.twinx()
    ax2r.spines["top"].set_visible(False)
    ax2r.spines["right"].set_color(CORAL)
    ax2r.plot(x2, wr, color=CORAL, marker="o", linewidth=2.2, markersize=5.5, label="Conditional Win % (Line)")
    ax2r.axhline(25.0, color=MUTED, linestyle=":", linewidth=1.0, alpha=0.8)
    ax2r.set_ylabel("Conditional Win Rate % (Line)", fontsize=9.2, color=CORAL)
    ax2r.tick_params(axis="y", colors=CORAL)
    ax2r.set_ylim(0, 64)

    # Combined legend
    h1, l1 = ax2.get_legend_handles_labels()
    h2, l2 = ax2r.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1 + l2, loc="upper center", frameon=True, facecolor="#0B1325", edgecolor=BORDER, fontsize=8.0)

    plt.tight_layout(pad=1.6)
    fig.savefig(os.path.join(OUT_DIR, "chart_03_winners_vs_losers.png"), dpi=300, facecolor=BG)
    plt.close(fig)


# ============================================================================
# CHART 4: What Hybrid GTO NEVER / Almost Never Does (8 Empirical "Don'ts")
# ============================================================================
def make_chart_04():
    nd = D["gto_selfplay"]["never_does"]
    items = [
        ("Turn-1 Blind Deck Reserve (P1 & All Seats)", 0.00, "Never blindly burns Turn 1 on unknown card"),
        ("Turn-1 Reserve Tier 1 (All Seats)", 0.00, "Zero reason to lock cheap T1 on Turn 1"),
        ("Turn-1 Take 2 Same Color (All Seats)", nd["turn1_take2_pct"], "3 distinct gems (+50% tempo) dominates"),
        ("Reserve When Bank Gold = 0 (% of Turns)", nd["zero_gold_reserve_pct_of_turns"], "Almost never gives up free wild Gold"),
        ("Any Blind Deck Reserve (% of All Turns)", nd["blind_reserve_pct_of_turns"], "Only tiny endgame desperation outs"),
        ("Any Turn-1 Reserve T1–T3 (All Seats)", nd["turn1_reserve_pct"], "Waits until Turn 2+ to reserve T2 + Gold"),
        ("Reserve Far Card Deficit ≥ 6 (% of Turns)", nd["far_reserve_def6_pct_of_turns"], "Locks reachable T2s, not pipe-dream T3s"),
        ("Hit >10 Gem Cap & Discard (% of Turns)", nd["hand_cap_discard_pct_of_turns"], "Converts gems into buys before bleeding"),
        ("End Game Rainbow / Max Color ≤ 2 (% Seats)", nd["rainbow_endgame_pct"], "Stacks ~3.8 bonuses in lead color instead"),
    ]
    fig, ax = plt.subplots(figsize=(11.8, 4.9), dpi=300)
    fig.patch.set_facecolor(BG)
    style_ax(ax, "x")

    labels = [x[0] for x in items]
    vals = [x[1] for x in items]
    notes = [x[2] for x in items]
    y = np.arange(len(items))[::-1]
    cols = [CORAL if v < 1.0 else AMBER for v in vals]

    bars = ax.barh(y, [max(v, 0.08) for v in vals], color=cols, height=0.58)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9.8, fontweight="bold")
    ax.set_xlim(0, 16.0)
    ax.set_ylim(-0.65, 8.95)
    ax.set_xlabel("Observed Empirical Frequency in 360 Pure 4-Player Hybrid GTO Games (40,072 Real Decisions)", fontsize=9.5, color=MUTED)
    ax.set_title("What Hybrid IS-MCTS + 4p DCFR NEVER (or Almost Never) Does", fontsize=12.5, color=TEXT, pad=10, loc="left")

    for bar, v, note in zip(bars, vals, notes):
        ax.text(max(v, 0.08) + 0.25, bar.get_y() + bar.get_height() / 2,
                f"{v:.2f}%   —   {note}", va="center", ha="left", fontsize=9.1,
                fontweight="bold" if v < 1.0 else "normal",
                color=CORAL if v < 1.0 else TEXT)

    ax.axvline(1.0, color=CORAL, linestyle=":", linewidth=1.1, alpha=0.7)
    ax.text(1.15, 8.58, "< 1% Near-Zero Zone", fontsize=8.5, color=CORAL, fontweight="bold")

    plt.tight_layout(pad=1.5)
    fig.savefig(os.path.join(OUT_DIR, "chart_04_never_does.png"), dpi=300, facecolor=BG)
    plt.close(fig)


# ============================================================================
# CHART 5: Unintuitive 4-Player Discoveries (Kingmaking, Nobles, Seat Order)
# ============================================================================
def make_chart_05():
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(12.6, 4.4), dpi=300)
    fig.patch.set_facecolor(BG)

    # Panel A: Kingmaking Paradox (20k games)
    km = D["kingmaking_study"]
    style_ax(ax1, "y")
    k_lbls = ["Aggressive\nBlocker (1)", "Each GTO\nBystander (3)"]
    k_vals = [km["blocker_win_rate"], km["bystander_gto_win_rate"]]
    bars1 = ax1.bar(k_lbls, k_vals, color=[CORAL, GREEN], width=0.52)
    ax1.axhline(25.0, color=GOLD, linestyle="--", linewidth=1.2, label="25% 4p Parity")
    for b, v in zip(bars1, k_vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 1.0, f"{v:.2f}%", ha="center", va="bottom",
                 fontsize=10.5, fontweight="bold", color=CORAL if v < 20 else GREEN)
    ax1.set_ylim(0, 40)
    ax1.set_ylabel("Win Rate (%)", fontsize=9.2, color=MUTED)
    ax1.set_title("A. Kingmaking Paradox\n(20,000 Games: 1 Blocker vs 3 GTO)", fontsize=10.2, color=TEXT, pad=8)
    ax1.legend(loc="upper left", frameon=True, facecolor="#0B1325", edgecolor=BORDER, fontsize=8.0)

    # Panel B: Noble Myth vs Reality (Pure GTO Winners)
    W = D["gto_selfplay"]["winners"]
    style_ax(ax2, "y")
    n_lbls = ["0 Nobles", "1 Noble", "2+ Nobles"]
    n_vals = [W["zero_noble_pct"], W["one_noble_pct"], W["two_plus_noble_pct"]]
    bars2 = ax2.bar(n_lbls, n_vals, color=[CYAN, GOLD, VIOLET], width=0.54)
    for b, v in zip(bars2, n_vals):
        ax2.text(b.get_x() + b.get_width() / 2, v + 1.3, f"{v:.1f}%", ha="center", va="bottom",
                 fontsize=10.2, fontweight="bold", color=TEXT)
    ax2.set_ylim(0, 64)
    ax2.set_ylabel("% Share of All GTO Winners", fontsize=9.2, color=MUTED)
    ax2.set_title("B. The Noble Paradox\n(52.8% of GTO Wins Need 0 Nobles!)", fontsize=10.2, color=TEXT, pad=8)

    # Panel C: Seat Order (100k Heuristic vs Pure GTO Self-Play)
    s100 = D["seat_order_100k"]
    sgto = D["gto_selfplay"]["seat_order"]
    seats = ["P1", "P2", "P3", "P4"]
    v100 = [s["win_rate"] for s in s100]
    vgto = [s["win_rate"] for s in sgto]
    x = np.arange(4)
    bw = 0.34
    style_ax(ax3, "y")
    b_a = ax3.bar(x - bw / 2, v100, width=bw, label="100k Games (±0.1%)", color=AMBER)
    b_b = ax3.bar(x + bw / 2, vgto, width=bw, label="360 GTO (±2.2%)", color=CYAN)
    ax3.axhline(25.0, color=GOLD, linestyle="--", linewidth=1.1)
    for b, v in zip(b_a, v100):
        ax3.text(b.get_x() + b.get_width() / 2, v + 0.5, f"{v:.1f}", ha="center", va="bottom", fontsize=8.0, color=AMBER, fontweight="bold")
    for b, v in zip(b_b, vgto):
        ax3.text(b.get_x() + b.get_width() / 2, v + 0.5, f"{v:.1f}", ha="center", va="bottom", fontsize=8.0, color=CYAN, fontweight="bold")
    ax3.set_xticks(x)
    ax3.set_xticklabels(seats, fontsize=9.8, fontweight="bold")
    ax3.set_ylim(18, 32)
    ax3.set_ylabel("Seat Win Rate (%)", fontsize=9.2, color=MUTED)
    ax3.set_title("C. Seat Order: P1 Edge vs Last-Turn\nResponse in Pure GTO Mirror", fontsize=10.2, color=TEXT, pad=8)
    ax3.legend(loc="upper right", frameon=True, facecolor="#0B1325", edgecolor=BORDER, fontsize=7.8)

    plt.tight_layout(pad=1.5)
    fig.savefig(os.path.join(OUT_DIR, "chart_05_unintuitive_4p.png"), dpi=300, facecolor=BG)
    plt.close(fig)


# ============================================================================
# CHART 6: 100,000-Game General Strategy Leaderboard (1-Ply Horizon)
# ============================================================================
def make_chart_06():
    lb = D["leaderboard"]
    fig, ax = plt.subplots(figsize=(11.8, 4.9), dpi=300)
    fig.patch.set_facecolor(BG)
    style_ax(ax, "x")

    names = [f"#{r['rank']}  {r['name']}" for r in lb]
    wrs = [r["win_rate"] for r in lb]
    elos = [int(r["elo"]) for r in lb]
    cards = [f"T1:{r['avg_t1']:.1f}  T2:{r['avg_t2']:.1f}  T3:{r['avg_t3']:.1f}  Nob:{r['avg_nobles']:.2f}" for r in lb]
    y = np.arange(len(lb))[::-1]

    cols = []
    for r in lb:
        if "GTO Eval" in r["name"]:
            cols.append(CYAN)
        elif r["win_rate"] >= 45:
            cols.append(GOLD)
        elif r["win_rate"] >= 25:
            cols.append(GREEN)
        elif r["win_rate"] >= 15:
            cols.append("#60A5FA")
        else:
            cols.append(CORAL)

    bars = ax.barh(y, wrs, color=cols, height=0.60)
    ax.axvline(25.0, color=GOLD, linestyle="--", linewidth=1.3, alpha=0.85)
    ax.text(25.6, 7.38, "25.0% 4-Player Parity", fontsize=8.8, fontweight="bold", color=GOLD)

    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=9.6, fontweight="bold")
    ax.set_xlim(0, 98)
    ax.set_ylim(-0.65, 7.85)
    ax.set_xlabel("Win Rate (%) Across 100,000 Seat-Rotated 4-Player Base Games (400,000 Seats · 3.12s Rust)", fontsize=9.5, color=MUTED)
    ax.set_title("100,000-Game Fast Strategy Ranking (1-Ply Heuristics Before Multi-Turn Search)", fontsize=12.0, color=TEXT, pad=10, loc="left")

    for bar, wr, elo, cd in zip(bars, wrs, elos, cards):
        ax.text(wr + 1.1, bar.get_y() + bar.get_height() / 2,
                f"{wr:5.2f}% (Elo {elo})  ·  {cd}",
                va="center", ha="left", fontsize=8.6, fontweight="bold", color=TEXT)

    plt.tight_layout(pad=1.5)
    fig.savefig(os.path.join(OUT_DIR, "chart_06_leaderboard_100k.png"), dpi=300, facecolor=BG)
    plt.close(fig)


# ============================================================================
# CHART 7: Hybrid GTO Championship (IS-MCTS + 4p DCFR + Max^n) + Winning VP
# ============================================================================
def make_chart_07():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.6), dpi=300, gridspec_kw={"width_ratios": [1.25, 0.95]})
    fig.patch.set_facecolor(BG)

    ch = D["gto_championship"]
    c_names = ["Hybrid GTO Solver\n(IS-MCTS + 4p DCFR\n+ Exact Maxⁿ)"] + [o["name"].replace(" (", "\n(") for o in ch["opponents"]]
    c_vals = [ch["gto_win_rate"]] + [o["win_rate"] for o in ch["opponents"]]
    c_cols = [GOLD, CYAN, GREEN, VIOLET]

    style_ax(ax1, "y")
    bars1 = ax1.bar(c_names, c_vals, color=c_cols, width=0.55)
    ax1.axhline(25.0, color=CORAL, linestyle="--", linewidth=1.2, label="25.0% 4-Player Parity")
    for b, v, col in zip(bars1, c_vals, c_cols):
        ax1.text(b.get_x() + b.get_width() / 2, v + 1.1, f"{v:.1f}%", ha="center", va="bottom",
                 fontsize=11, fontweight="bold", color=col)
    ax1.set_ylim(0, 54)
    ax1.set_ylabel("Win Rate (%) Over 100 Rotated 4p Games", fontsize=9.5, color=MUTED)
    ax1.set_title("Hybrid GTO Championship vs Top 3 100k Archetypes", fontsize=11.5, color=TEXT, pad=10, loc="left")
    ax1.legend(loc="upper right", frameon=True, facecolor="#0B1325", edgecolor=BORDER, fontsize=8.5)
    ax1.annotate("+24.0% over its own\n1-Ply Eval backbone!", xy=(0, 44.0), xytext=(1.65, 43.0),
                 arrowprops=dict(arrowstyle="->", color=GOLD, lw=1.4),
                 fontsize=8.8, fontweight="bold", color=GOLD, ha="center",
                 bbox=dict(boxstyle="round,pad=0.35", facecolor="#0B1325", edgecolor=GOLD))

    # Right: Winning VP distribution in Pure GTO Self-Play
    vp = D["gto_selfplay"]["winning_vp_pcts"]
    v_lbls = ["15 VP", "16 VP", "17 VP", "18+ VP"]
    v_vals = [vp["15"], vp["16"], vp["17"], vp["18+"]]
    v_cols = [GOLD, CYAN, GREEN, VIOLET]

    style_ax(ax2, "y")
    bars2 = ax2.bar(v_lbls, v_vals, color=v_cols, width=0.55)
    for b, v in zip(bars2, v_vals):
        ax2.text(b.get_x() + b.get_width() / 2, v + 1.2, f"{v:.1f}%", ha="center", va="bottom",
                 fontsize=10.2, fontweight="bold", color=TEXT)
    ax2.set_ylim(0, 64)
    ax2.set_ylabel("% of Pure GTO Games", fontsize=9.5, color=MUTED)
    ax2.set_title("Winning Prestige Score (Pure GTO Mirror)", fontsize=11.5, color=TEXT, pad=10, loc="left")

    tb = D["gto_selfplay"]["tiebreak_pct"]
    rnd = D["gto_selfplay"]["avg_winning_round"]
    ax2.text(0.96, 0.94,
             f"Avg Winning Round: {rnd:.1f}\n15 VP wins: {vp['15']:.1f}%\n16+ VP overtake: {100 - vp['15']:.1f}%\nCard Tie-Break: {tb:.1f}% (100k: {D['tiebreak_100k_pct']:.1f}%)",
             transform=ax2.transAxes, va="top", ha="right", fontsize=8.4, color=TEXT,
             bbox=dict(boxstyle="round,pad=0.45", facecolor="#0B1325", edgecolor=BORDER))

    plt.tight_layout(pad=1.6)
    fig.savefig(os.path.join(OUT_DIR, "chart_07_gto_championship.png"), dpi=300, facecolor=BG)
    plt.close(fig)


if __name__ == "__main__":
    make_chart_01()
    make_chart_02()
    make_chart_03()
    make_chart_04()
    make_chart_05()
    make_chart_06()
    make_chart_07()
    print("Generated all 7 high-DPI charts in", OUT_DIR)
