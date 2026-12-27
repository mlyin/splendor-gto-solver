#!/usr/bin/env python3
"""Render 3 slow-motion 1080p annotated gameplay clips directly from a real
4-player Base Splendor Hybrid IS-MCTS + 4p DCFR + Exact Max^n game trace.
"""

import json
import os
import subprocess
import textwrap
from PIL import Image, ImageDraw, ImageFont

BASE = "/Users/mlyin/.gemini/antigravity/scratch/splendor-solver"
DOCS = os.path.join(BASE, "docs")
CARDS_DIR = os.path.join(BASE, "web/public/cards")
OUT_DIR = os.path.join(DOCS, "clips")
QA_DIR = "/Users/mlyin/.gemini/antigravity/brain/6f538171-7f6a-4d7d-b94c-cdecdccb5f7c/scratch/clip_qa"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(QA_DIR, exist_ok=True)

with open(os.path.join(DOCS, "gto_showcase_game.json"), "r") as f:
    GAME = json.load(f)

W, H = 1920, 1080
FPS = 24

# Fonts
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_REG = "/System/Library/Fonts/Supplemental/Arial.ttf"
_font_cache = {}
def F(size, bold=False):
    key = (size, bold)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
    return _font_cache[key]

# Colors
BG = (7, 11, 20)
PANEL = (15, 22, 38)
PANEL2 = (22, 32, 54)
BORDER = (44, 60, 92)
TEXT = (241, 245, 249)
MUTED = (148, 163, 184)
GOLD = (244, 208, 63)
CYAN = (88, 196, 221)
GREEN = (52, 211, 153)
CORAL = (251, 113, 133)
VIOLET = (177, 137, 198)
AMBER = (245, 158, 11)

SEAT_COLS = [
    (244, 208, 63),   # P1 Gold
    (88, 196, 221),   # P2 Cyan
    (52, 211, 153),   # P3 Emerald
    (244, 114, 182),  # P4 Pink
]

GEM_RGB = [
    (238, 242, 248),  # White
    (59, 130, 246),   # Blue
    (34, 197, 94),    # Green
    (239, 68, 68),    # Red
    (68, 64, 60),     # Black
    (234, 179, 8),    # Gold
]
GEM_TXT = [(15, 23, 42), (255, 255, 255), (255, 255, 255), (255, 255, 255), (255, 255, 255), (15, 23, 42)]
GEM_NAMES = ["white", "blue", "green", "red", "black", "gold"]

# Preload & cache resized card/noble/token images
_img_cache = {}
def load_card_img(rel_path, tw, th):
    key = (rel_path, tw, th)
    if key not in _img_cache:
        full = os.path.join(CARDS_DIR, rel_path)
        im = Image.open(full).convert("RGB")
        im = im.resize((tw, th), Image.Resampling.LANCZOS)
        _img_cache[key] = im
    return _img_cache[key]

def load_circle_token(name, size):
    key = ("tok", name, size)
    if key not in _img_cache:
        full = os.path.join(CARDS_DIR, f"tokens/{name}.jpg")
        im = Image.open(full).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((2, 2, size - 3, size - 3), fill=255)
        out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        out.paste(im, (0, 0), mask)
        _img_cache[key] = out
    return _img_cache[key]

def round_rect(draw, box, r, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)

def get_post_state(step_idx):
    steps = GAME["steps"]
    if step_idx + 1 < len(steps):
        nxt = steps[step_idx + 1]
        return {
            "bank_gems": nxt["bank_gems"],
            "bank_gold": nxt["bank_gold"],
            "deck_counts": nxt["deck_counts"],
            "nobles": nxt["nobles"],
            "board_cards": nxt["board_cards"],
            "players": nxt["players"],
            "equity": nxt["root_equity"],
            "is_final": False,
        }
    return {
        "bank_gems": GAME["final_bank_gems"],
        "bank_gold": GAME["final_bank_gold"],
        "deck_counts": GAME["final_deck_counts"],
        "nobles": GAME["final_nobles"],
        "board_cards": GAME["final_board_cards"],
        "players": GAME["final_players"],
        "equity": [round(x * 100.0, 1) for x in GAME["final_payoffs"]],
        "is_final": True,
    }

def render_title_frame(clip_num, clip_title, clip_sub, bullets):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 10), fill=GOLD)
    d.rectangle((110, 170, 122, 520), fill=GOLD)

    d.text((155, 175), f"HYBRID GTO SLOW-MOTION REPLAY  ·  CLIP {clip_num} OF 3", font=F(24, True), fill=CYAN)
    d.text((155, 228), clip_title, font=F(48, True), fill=TEXT)
    d.text((155, 304), clip_sub, font=F(28, False), fill=MUTED)

    round_rect(d, (155, 410, 1240, 810), 18, fill=PANEL, outline=BORDER, width=2)
    d.text((195, 442), "WHAT TO WATCH FOR IN THIS CLIP:", font=F(23, True), fill=GOLD)
    by = 498
    for b in bullets:
        d.ellipse((198, by + 11, 210, by + 23), fill=CYAN)
        wrapped = textwrap.wrap(b, width=62)
        for wl in wrapped:
            d.text((228, by), wl, font=F(25, False), fill=TEXT)
            by += 36
        by += 18

    # Showcase cards on right
    showcase = [
        ("dev/88.jpg", 1350, 185, 200, 280),
        ("dev/67.jpg", 1585, 185, 200, 280),
        ("dev/0.jpg", 1350, 500, 200, 280),
        ("nobles/0.jpg", 1585, 540, 200, 200),
    ]
    for rp, cx, cy, cw, ch in showcase:
        c_im = load_card_img(rp, cw, ch)
        im.paste(c_im, (cx, cy))
        d.rectangle((cx, cy, cx + cw, cy + ch), outline=GOLD, width=2)

    d.text((155, 960), "Real 4-Player Base Splendor Game (Seed 206)  ·  420 SO-ISMCTS Sims + 220 4p DCFR/RM+ + Exact Maxⁿ Endgame  ·  ~3.2s per move",
           font=F(21, False), fill=MUTED)
    return im

def render_turn_frame(clip_label, step_obj, state_view, phase_tag, pulse_bright, recent_log):
    """Render one crisp 1920x1080 broadcast frame."""
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    p = int(step_obj["player"])
    p_col = SEAT_COLS[p]
    rnd = int(step_obj["round"])
    step_no = int(step_obj["step"]) + 1
    is_exec = (phase_tag == "EXECUTED")
    exact_flag = bool(step_obj["endgame_exact"])

    # ---- TOP BROADCAST HEADER (y=0..78) ----
    d.rectangle((0, 0, W, 76), fill=(11, 17, 30))
    d.line((0, 76, W, 76), fill=BORDER, width=2)
    d.rectangle((0, 0, W, 5), fill=p_col)

    d.text((34, 24), clip_label, font=F(22, True), fill=GOLD)

    # Center Active Turn Pill
    turn_txt = f"PLAYER {p+1}'S TURN   ·   ROUND {rnd}   ·   MOVE #{step_no}"
    round_rect(d, (620, 14, 1230, 62), 22, fill=PANEL2, outline=p_col, width=2)
    d.ellipse((644, 28, 664, 48), fill=p_col)
    d.text((678, 24), turn_txt, font=F(22, True), fill=TEXT)

    # Right Solver Badge
    if exact_flag:
        round_rect(d, (1330, 14, 1884, 62), 22, fill=(46, 24, 72), outline=VIOLET, width=2)
        d.text((1358, 24), "EXACT PIMC-MAXⁿ ENDGAME SOLVER", font=F(20, True), fill=VIOLET)
    else:
        round_rect(d, (1310, 14, 1884, 62), 22, fill=PANEL2, outline=CYAN, width=2)
        gap = step_obj["nash_gap_pct"]
        d.text((1334, 24), f"HYBRID GTO · 420 MCTS + 220 DCFR · ε={gap:.2f}%", font=F(19, True), fill=CYAN)

    # ---- LEFT TABLETOP PANEL (x=30..1185, y=92..1052) ----
    round_rect(d, (30, 92, 1185, 1052), 16, fill=PANEL, outline=BORDER, width=2)

    # Row 1: NOBLES + GEM BANK (y=104..216)
    d.text((52, 104), "NOBLE PATRONS (+3 VP)", font=F(14, True), fill=MUTED)
    nobles = state_view["nobles"]
    for idx, nid in enumerate(nobles[:5]):
        nx = 52 + idx * 100
        ny = 126
        nim = load_card_img(f"nobles/{int(nid)}.jpg", 88, 88)
        im.paste(nim, (nx, ny))
        d.rectangle((nx, ny, nx + 88, ny + 88), outline=GOLD, width=2)

    # Gem Bank (right side of Row 1: x=578..1165)
    d.text((585, 104), "GEM BANK", font=F(14, True), fill=MUTED)
    round_rect(d, (578, 126, 1165, 214), 14, fill=BG, outline=BORDER, width=1)

    bank_counts = [int(x) for x in state_view["bank_gems"]] + [int(state_view["bank_gold"])]
    ckind = step_obj["chosen_kind"]
    cmask = int(step_obj["chosen_mask"])
    ccol = int(step_obj["chosen_color"])
    for ci in range(6):
        tx = 600 + ci * 92
        ty = 136
        tok_im = load_circle_token(GEM_NAMES[ci], 68)
        im.paste(tok_im, (tx, ty), tok_im)

        # Highlight taken gems or taken Gold!
        hl = False
        hl_label = ""
        if ckind == "take3" and ci < 5 and (cmask & (1 << ci)) != 0:
            hl = True
            hl_label = "+1"
        elif ckind == "take2" and ci == ccol:
            hl = True
            hl_label = "+2"
        elif ckind in ("res_vis", "res_deck") and ci == 5 and int(step_obj["bank_gold"]) > 0:
            hl = True
            hl_label = "+1G"

        if hl:
            ring_col = GREEN if is_exec else (GOLD if pulse_bright else AMBER)
            ring_w = 5 if pulse_bright else 3
            d.ellipse((tx - 4, ty - 4, tx + 72, ty + 72), outline=ring_col, width=ring_w)
            round_rect(d, (tx + 14, ty - 16, tx + 54, ty + 4), 8, fill=ring_col)
            d.text((tx + 22, ty - 14), hl_label, font=F(14, True), fill=(10, 15, 28))

        # Stock count badge at bottom-right of chip
        d.ellipse((tx + 44, ty + 44, tx + 72, ty + 72), fill=(10, 15, 28), outline=TEXT, width=2)
        cnt_s = str(bank_counts[ci])
        d.text((tx + 53, ty + 48), cnt_s, font=F(16, True), fill=TEXT if bank_counts[ci] > 0 else CORAL)

    # Row 2–4: 3x4 MARKET CARDS (EXACT 5:7 RATIO: 118 x 165!)
    # Tier order top->bottom: T3 (tier_idx=2), T2 (tier_idx=1), T1 (tier_idx=0)
    card_w, card_h = 118, 165
    deck_names = ["backs/tier1.jpg", "backs/tier2.jpg", "backs/tier3.jpg"]
    tier_lbls = ["T1", "T2", "T3"]
    board_cards = state_view["board_cards"]
    deck_counts = [int(x) for x in state_view["deck_counts"]]
    cslot12 = int(step_obj["chosen_slot12"])

    for row_vis, tier_idx in enumerate([2, 1, 0]):
        ry = 232 + row_vis * 182
        # Deck back
        dx = 58
        bim = load_card_img(deck_names[tier_idx], card_w, card_h)
        im.paste(bim, (dx, ry))
        d.rectangle((dx, ry, dx + card_w, ry + card_h), outline=BORDER, width=2)
        round_rect(d, (dx + 8, ry + 8, dx + 46, ry + 32), 6, fill=(10, 15, 28))
        d.text((dx + 14, ry + 11), tier_lbls[tier_idx], font=F(15, True), fill=GOLD)
        round_rect(d, (dx + 74, ry + 8, dx + 110, ry + 32), 6, fill=(10, 15, 28))
        d.text((dx + 82, ry + 11), str(deck_counts[tier_idx]), font=F(15, True), fill=TEXT)

        # 4 face-up cards
        for col_i in range(4):
            s12 = tier_idx * 4 + col_i
            cx = 210 + col_i * 150
            cid = board_cards[s12]
            if cid is not None:
                cim = load_card_img(f"dev/{int(cid)}.jpg", card_w, card_h)
                im.paste(cim, (cx, ry))
                d.rectangle((cx, ry, cx + card_w, ry + card_h), outline=BORDER, width=2)
            else:
                round_rect(d, (cx, ry, cx + card_w, ry + card_h), 8, fill=BG, outline=BORDER, width=1)

            # Slot ID tag top-center
            slot_tag = f"T{tier_idx+1}-{col_i+1}"
            round_rect(d, (cx + 35, ry + 4, cx + 83, ry + 24), 5, fill=(10, 15, 28))
            d.text((cx + 42, ry + 6), slot_tag, font=F(13, True), fill=MUTED)

            # Highlight target card!
            if not is_exec and cslot12 == s12 and ckind in ("buy_vis", "res_vis"):
                hl_c = GREEN if ckind == "buy_vis" else GOLD
                rw = 6 if pulse_bright else 4
                round_rect(d, (cx - 5, ry - 5, cx + card_w + 5, ry + card_h + 5), 10, outline=hl_c, width=rw)
                badge_txt = "BUY CARD" if ckind == "buy_vis" else "RESERVE +G"
                round_rect(d, (cx + 4, ry + card_h - 32, cx + card_w - 4, ry + card_h - 4), 7, fill=hl_c)
                d.text((cx + 16, ry + card_h - 27), badge_txt, font=F(13, True), fill=(10, 15, 28))
            elif is_exec and cslot12 == s12 and ckind in ("buy_vis", "res_vis"):
                # Show subtle "NEW CARD DEALT" tag on the replaced slot!
                round_rect(d, (cx + 12, ry + card_h - 28, cx + card_w - 12, ry + card_h - 4), 6, fill=(14, 24, 44), outline=CYAN, width=1)
                d.text((cx + 22, ry + card_h - 24), "REPLACED", font=F(12, True), fill=CYAN)

    # Right column inside Tabletop (x=820..1165, y=232..760): RECENT MOVE LOG (so user tracks slowly!)
    round_rect(d, (824, 232, 1165, 762), 14, fill=BG, outline=BORDER, width=1)
    d.text((844, 246), "RECENT MOVES (SLOW REPLAY)", font=F(15, True), fill=CYAN)
    d.line((844, 272, 1145, 272), fill=BORDER, width=1)
    ly = 286
    for entry in recent_log[-8:]:
        ep, ernd, edesc, is_cur = entry
        ec = SEAT_COLS[ep]
        if is_cur:
            round_rect(d, (836, ly - 5, 1153, ly + 46), 8, fill=PANEL2, outline=ec, width=2)
        d.ellipse((846, ly + 6, 858, ly + 18), fill=ec)
        d.text((866, ly + 2), f"R{ernd} P{ep+1}", font=F(15, True), fill=ec)
        short_d = edesc if len(edesc) <= 27 else edesc[:26] + "…"
        d.text((936, ly + 2), short_d, font=F(14, is_cur), fill=TEXT if is_cur else MUTED)
        if is_cur:
            st_lbl = "EXECUTED" if is_exec else "EVALUATING..."
            d.text((866, ly + 23), st_lbl, font=F(13, True), fill=GREEN if is_exec else GOLD)
        ly += 56 if is_cur else 44

    # ---- BOTTOM ROW INSIDE TABLETOP: 4 PLAYER BOARDS (y=784..1034) ----
    players = state_view["players"]
    eqs = state_view["equity"]
    pw = 270
    for pi in range(4):
        px = 52 + pi * 282
        py = 784
        is_act = (pi == p)
        pc = SEAT_COLS[pi]
        round_rect(d, (px, py, px + pw, py + 248), 12,
                   fill=PANEL2 if is_act else BG,
                   outline=pc if is_act else BORDER,
                   width=3 if is_act else 1)
        d.rectangle((px + 1, py + 1, px + pw - 1, py + 6), fill=pc)

        pl = players[pi]
        pts = int(pl["points"])
        cards_cnt = int(pl["cards"])
        n_cnt = len(pl["nobles"])
        eq_val = eqs[pi]

        # Header line: P1 · 9 VP · 34.2%
        d.ellipse((px + 12, py + 18, px + 24, py + 30), fill=pc)
        d.text((px + 30, py + 14), f"P{pi+1}", font=F(19, True), fill=TEXT)
        d.text((px + 86, py + 13), f"{pts} VP", font=F(21, True), fill=GOLD)
        d.text((px + 174, py + 16), f"{eq_val:.1f}%", font=F(18, True), fill=pc)

        # Permanent Bonuses row
        d.text((px + 12, py + 46), "BON", font=F(12, True), fill=MUTED)
        for ci in range(5):
            bx = px + 56 + ci * 40
            by = py + 42
            bv = int(pl["bonuses"][ci])
            round_rect(d, (bx, by, bx + 32, by + 26), 5, fill=GEM_RGB[ci], outline=(255, 255, 255) if bv > 0 else BORDER, width=1)
            d.text((bx + 11, by + 4), str(bv), font=F(15, True), fill=GEM_TXT[ci])

        # Tokens row (5 colors + Gold)
        tot_tok = sum(int(x) for x in pl["gems"]) + int(pl["gold"])
        d.text((px + 12, py + 82), f"G{tot_tok}", font=F(12, True), fill=MUTED)
        toks = [int(x) for x in pl["gems"]] + [int(pl["gold"])]
        for ci in range(6):
            tx = px + 54 + ci * 34
            ty = py + 76
            tv = toks[ci]
            d.ellipse((tx, ty, tx + 28, ty + 28), fill=GEM_RGB[ci] if tv > 0 else (26, 35, 56),
                      outline=GEM_RGB[ci], width=2)
            d.text((tx + 9, ty + 5), str(tv), font=F(14, True), fill=GEM_TXT[ci] if tv > 0 else MUTED)

        # Stats line
        d.text((px + 12, py + 114), f"Bought: {cards_cnt}   ·   Nobles: {n_cnt}", font=F(14, False), fill=MUTED)

        # Reserved cards thumbnails (5:7 portrait: 54 x 76!)
        res_list = pl["reserved"]
        if res_list:
            d.text((px + 12, py + 138), "Reserved:", font=F(12, True), fill=MUTED)
            for ri, rcid in enumerate(res_list[:3]):
                rx = px + 14 + ri * 66
                ry = py + 156
                rim = load_card_img(f"dev/{int(rcid)}.jpg", 54, 76)
                im.paste(rim, (rx, ry))
                is_res_buy = (is_act and ckind == "buy_res" and int(step_obj["chosen_card_id"]) == int(rcid) and not is_exec)
                d.rectangle((rx, ry, rx + 54, ry + 76), outline=GREEN if is_res_buy else GOLD, width=3 if is_res_buy else 1)
        else:
            d.text((px + 12, py + 160), "No reserved cards", font=F(13, False), fill=(71, 85, 105))

    # ---- RIGHT HYBRID GTO COACH PANEL (x=1210..1890, y=92..1052) ----
    round_rect(d, (1210, 92, 1890, 1052), 16, fill=PANEL, outline=BORDER, width=2)

    # 1. ACTIVE MOVE DECISION BANNER (y=108..330)
    b_outline = GREEN if is_exec else p_col
    round_rect(d, (1232, 110, 1868, 324), 14, fill=PANEL2, outline=b_outline, width=3)
    status_pill = "MOVE EXECUTED" if is_exec else "HYBRID GTO CHOOSING..."
    round_rect(d, (1252, 126, 1540, 158), 10, fill=GREEN if is_exec else GOLD)
    d.text((1272, 132), status_pill, font=F(16, True), fill=(10, 15, 28))
    d.text((1565, 132), f"Player {p+1}  ·  Round {rnd}", font=F(17, True), fill=p_col)

    move_headline = step_obj["chosen_desc"]
    d.text((1252, 174), move_headline, font=F(26, True), fill=TEXT)

    # Plain-English Intuition Note
    note = step_obj["coach_note"]
    if ckind == "take3" and rnd == 1:
        note = "Turn-1 Board-Hot Take 3 (93.1% GTO rule): targets the 3 colors highest in visible T1/T2 + Noble demand."
    elif ckind == "res_vis" and "T3" in move_headline:
        note = "Surgical Tier-3 Reserve + wild Gold: locks a 4-VP finisher option while grabbing scarce Gold flexibility."
    elif ckind == "res_vis":
        note = "Surgical Tier-2 Reserve + Gold: protects a high-VP T2 anchor from 3 opponents while draining the 5-Gold bank."
    elif ckind == "buy_vis" and "T3" in move_headline:
        note = "Tier-3 Payoff Bomb: converts accumulated bonuses + gems into a massive 4-VP surge toward 15+ VP!"
    elif ckind == "buy_vis" and "T1" in move_headline and rnd >= 17:
        note = "Free/Cheap Endgame Tier-1: adds permanent discount or Noble alignment for near-zero tempo cost."
    elif ckind == "buy_res":
        note = "Cashes in Reserved Target: turns an earlier protected reserve directly into prestige points & engine bonus."

    ny = 222
    for wl in textwrap.wrap(note, width=54)[:3]:
        d.text((1252, ny), wl, font=F(18, False), fill=CYAN)
        ny += 26

    # 2. LIVE 4-PLAYER WIN EQUITY BAR (y=346..452)
    d.text((1234, 348), "LIVE 4-PLAYER WIN EQUITY (SIMPLEX SUM = 100%)", font=F(15, True), fill=MUTED)
    bx0, bx1, by0, by1 = 1234, 1866, 378, 418
    tot_w = bx1 - bx0
    cur_x = bx0
    sum_eq = max(0.1, sum(eqs))
    for pi in range(4):
        seg_w = int(tot_w * (eqs[pi] / sum_eq))
        if pi == 3:
            seg_w = bx1 - cur_x
        if seg_w > 0:
            d.rectangle((cur_x, by0, cur_x + seg_w, by1), fill=SEAT_COLS[pi])
            if seg_w >= 65:
                d.text((cur_x + 10, by0 + 10), f"P{pi+1} {eqs[pi]:.0f}%", font=F(16, True), fill=(10, 15, 28))
        cur_x += seg_w
    d.rectangle((bx0, by0, bx1, by1), outline=BORDER, width=2)
    eq_legend = f"P1: {eqs[0]:.1f}%    P2: {eqs[1]:.1f}%    P3: {eqs[2]:.1f}%    P4: {eqs[3]:.1f}%"
    d.text((1234, 426), eq_legend, font=F(16, True), fill=TEXT)

    # 3. LIVE 4P DCFR TOP-5 MIXED STRATEGY TABLE (y=468..838)
    d.text((1234, 472), "4P DCFR / RM+ TOP 5 EVALUATED DECISIONS", font=F(16, True), fill=GOLD)
    round_rect(d, (1232, 502, 1868, 838), 12, fill=BG, outline=BORDER, width=1)

    # Column headers
    d.text((1248, 514), "ACTION", font=F(14, True), fill=MUTED)
    d.text((1585, 514), "GTO %", font=F(14, True), fill=MUTED)
    d.text((1695, 514), "WIN EV", font=F(14, True), fill=MUTED)
    d.text((1788, 514), "ΔEV", font=F(14, True), fill=MUTED)
    d.line((1244, 538, 1856, 538), fill=BORDER, width=1)

    ty = 550
    for mi, mv in enumerate(step_obj["top_moves"][:5]):
        is_top = (mi == 0)
        if is_top:
            round_rect(d, (1242, ty - 6, 1858, ty + 46), 8, fill=PANEL2, outline=GOLD if not is_exec else GREEN, width=2)
        md = mv["desc"]
        if len(md) > 31:
            md = md[:30] + "…"
        d.text((1252, ty + 8), md, font=F(16, is_top), fill=TEXT if is_top else MUTED)

        # Freq bar + pct
        fp = float(mv["freq_pct"])
        bar_w = int(58 * min(1.0, fp / 100.0))
        d.rectangle((1562, ty + 14, 1620, ty + 24), fill=(30, 41, 59))
        if bar_w > 0:
            d.rectangle((1562, ty + 14, 1562 + bar_w, ty + 24), fill=GOLD if is_top else CYAN)
        d.text((1626, ty + 8), f"{fp:4.0f}%", font=F(15, True), fill=GOLD if is_top else TEXT)

        # EV & Delta EV
        evp = float(mv["ev_pct"])
        devp = float(mv["delta_ev_pct"])
        d.text((1696, ty + 8), f"{evp:4.1f}%", font=F(15, True), fill=GREEN if is_top else TEXT)
        dev_str = "0.0%" if abs(devp) < 0.05 else f"{devp:+.1f}%"
        d_col = GREEN if abs(devp) < 0.05 else (GOLD if devp > -1.0 else CORAL)
        d.text((1784, ty + 8), dev_str, font=F(15, True), fill=d_col)
        ty += 56

    # 4. BOTTOM LEGEND / PACE BAR (y=860..1034)
    round_rect(d, (1232, 860, 1868, 1032), 12, fill=BG, outline=BORDER, width=1)
    d.text((1252, 876), "HOW TO READ THIS REPLAY", font=F(15, True), fill=CYAN)
    tips = [
        "1. Gold/Green ring highlights the exact chips or card chosen BEFORE it moves.",
        "2. Top-5 table shows the real 4p DCFR equilibrium frequencies & Win EV.",
        "3. After 1.5s, the move executes and all 4 player boards + win equities update.",
    ]
    ky = 908
    for tip in tips:
        d.text((1252, ky), tip, font=F(16, False), fill=MUTED)
        ky += 36

    return im

def render_outro_frame():
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 10), fill=GREEN)

    win_p = int(GAME["winner"]) + 1
    d.text((150, 150), "FINAL RESULT  ·  PURE 4-PLAYER HYBRID GTO GAME (SEED 206)", font=F(26, True), fill=CYAN)
    d.text((150, 206), f"PLAYER {win_p} WINS AT 15 VP WITH A +3 VP NOBLE FINISH!", font=F(56, True), fill=GOLD)
    d.text((150, 290), f"Game completed in {int(GAME['total_rounds'])} rounds (100 moves)  ·  Exact PIMC-Maxⁿ Endgame verified final round",
           font=F(26, False), fill=MUTED)

    f_players = GAME["final_players"]
    for pi in range(4):
        px = 150 + pi * 415
        py = 390
        pl = f_players[pi]
        is_w = (pi == int(GAME["winner"]))
        pc = SEAT_COLS[pi]
        round_rect(d, (px, py, px + 385, py + 430), 16,
                   fill=PANEL2 if is_w else PANEL, outline=GOLD if is_w else BORDER, width=4 if is_w else 2)
        d.rectangle((px + 2, py + 2, px + 383, py + 10), fill=pc)
        tag = "WINNER" if is_w else f"SEAT #{pi+1}"
        d.text((px + 24, py + 30), f"PLAYER {pi+1}  ·  {tag}", font=F(24, True), fill=GOLD if is_w else pc)
        d.text((px + 24, py + 82), f"{int(pl['points'])} VP", font=F(54, True), fill=TEXT)
        d.text((px + 24, py + 164), f"Cards Bought: {int(pl['cards'])}", font=F(24, False), fill=TEXT)
        d.text((px + 24, py + 206), f"Nobles Claimed: {len(pl['nobles'])}", font=F(24, True), fill=GREEN if len(pl["nobles"]) > 0 else MUTED)
        d.text((px + 24, py + 248), f"Bonuses: W{int(pl['bonuses'][0])} U{int(pl['bonuses'][1])} G{int(pl['bonuses'][2])} R{int(pl['bonuses'][3])} K{int(pl['bonuses'][4])}",
               font=F(21, False), fill=CYAN)
        d.text((px + 24, py + 294), f"Reserved Left: {len(pl['reserved'])}", font=F(21, False), fill=MUTED)

    d.text((150, 920), "Watch or step through any turn interactively at https://matthewlandonyin.com/demos/splendor-gto/",
           font=F(24, True), fill=CYAN)
    return im

def encode_clip(out_path, clip_num, clip_label, title, subtitle, bullets, start_step, end_step, include_outro=False, qa_name=None):
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        out_path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 1. Title Card (2.5 seconds)
    t_im = render_title_frame(clip_num, title, subtitle, bullets)
    if qa_name and clip_num == 1:
        t_im.save(os.path.join(QA_DIR, "qa_title.png"))
    t_bytes = t_im.tobytes()
    for _ in range(int(2.5 * FPS)):
        proc.stdin.write(t_bytes)

    # Build initial recent log context from 3 moves before start_step
    steps = GAME["steps"]
    log_hist = []
    for k in range(max(0, start_step - 3), start_step):
        s_prev = steps[k]
        log_hist.append((int(s_prev["player"]), int(s_prev["round"]), s_prev["chosen_desc"], False))

    saved_qa = False
    for si in range(start_step, end_step + 1):
        s_obj = steps[si]
        pre_state = {
            "bank_gems": s_obj["bank_gems"],
            "bank_gold": s_obj["bank_gold"],
            "deck_counts": s_obj["deck_counts"],
            "nobles": s_obj["nobles"],
            "board_cards": s_obj["board_cards"],
            "players": s_obj["players"],
            "equity": s_obj["root_equity"],
        }
        post_state = get_post_state(si)

        cur_log = [(ep, er, ed, False) for (ep, er, ed, _) in log_hist] + [
            (int(s_obj["player"]), int(s_obj["round"]), s_obj["chosen_desc"], True)
        ]

        # Beat 1 (1.5s = 36 frames): Evaluating + pulsing ring (2 alternating frames, 6 frames each)
        f_bright = render_turn_frame(clip_label, s_obj, pre_state, "EVAL", True, cur_log)
        f_dim = render_turn_frame(clip_label, s_obj, pre_state, "EVAL", False, cur_log)
        if qa_name and not saved_qa and (si == start_step + 7 or si == start_step + 6 or si == end_step - 1):
            f_bright.save(os.path.join(QA_DIR, f"{qa_name}_eval.png"))
            saved_qa = True
        b_bright = f_bright.tobytes()
        b_dim = f_dim.tobytes()
        for cycle in range(3):
            for _ in range(6):
                proc.stdin.write(b_bright)
            for _ in range(6):
                proc.stdin.write(b_dim)

        # Beat 2 (1.7s = 40 frames): Executed + updated board!
        f_exec = render_turn_frame(clip_label, s_obj, post_state, "EXECUTED", True, cur_log)
        if qa_name and si == end_step:
            f_exec.save(os.path.join(QA_DIR, f"{qa_name}_exec.png"))
        b_exec = f_exec.tobytes()
        for _ in range(40):
            proc.stdin.write(b_exec)

        log_hist.append((int(s_obj["player"]), int(s_obj["round"]), s_obj["chosen_desc"], False))

    if include_outro:
        o_im = render_outro_frame()
        o_im.save(os.path.join(QA_DIR, "qa_outro.png"))
        o_bytes = o_im.tobytes()
        for _ in range(int(3.5 * FPS)):
            proc.stdin.write(o_bytes)

    proc.stdin.close()
    rc = proc.wait()
    assert rc == 0, f"ffmpeg failed with rc={rc}"
    sz = os.path.getsize(out_path) / (1024 * 1024)
    dur_s = (2.5 + (end_step - start_step + 1) * (76 / FPS) + (3.5 if include_outro else 0.0))
    print(f"Rendered {os.path.basename(out_path)}  ({dur_s:.1f}s, {sz:.2f} MB)")


if __name__ == "__main__":
    # Clip 1: Opening Script (Steps 0..15 = Rounds 1-4, 16 moves, ~53s)
    encode_clip(
        os.path.join(OUT_DIR, "Clip1_HybridGTO_Opening_R1_to_R4.mp4"),
        1,
        "CLIP 1/3 · OPENING SCRIPT (ROUNDS 1–4)",
        "Opening Script: Turn-1 Gems to First Buys",
        "Rounds 1–4  ·  16 Slow-Motion Moves (~3.2s each)",
        [
            "Round 1: All 4 Hybrid GTO seats open with 3 board-hot gems (zero Turn-1 reserves, zero Take-2).",
            "Round 2–4: Surgical Tier-2 Reserves + scarce wild Gold start immediately once gems are in hand.",
            "Round 3–4: P1 buys a cheap T1 discount while P3 jumps straight into a Tier-2 as its first purchase!",
        ],
        start_step=0, end_step=15, include_outro=False, qa_name="clip1",
    )

    # Clip 2: Midgame Engine & First T3 Reserve (Steps 56..63 = Rounds 15-16, 8 moves, ~28s)
    encode_clip(
        os.path.join(OUT_DIR, "Clip2_HybridGTO_Midgame_T3_Reserve.mp4"),
        2,
        "CLIP 2/3 · MIDGAME ENGINE & T3 RESERVE",
        "Midgame Pivot & First Tier-3 Reserve",
        "Rounds 15–16  ·  8 Slow-Motion Moves (~3.2s each)",
        [
            "Watch how Hybrid GTO balances Tier-2 engine buys while staying under the 10-token hand cap.",
            "Move #61 (Round 16): P1 executes the game's first Tier-3 Reserve (T3-1 Black · 4 VP + wild Gold).",
            "Notice how 4p DCFR mixes close midgame decisions while tracking all 4 win equities live.",
        ],
        start_step=56, end_step=63, include_outro=False, qa_name="clip2",
    )

    # Clip 3: Endgame Sprint, T3 Bomb, Free T1s & Noble Victory (Steps 86..99 = Rounds 22-25, 14 moves, ~50s)
    encode_clip(
        os.path.join(OUT_DIR, "Clip3_HybridGTO_Endgame_Noble_Win.mp4"),
        3,
        "CLIP 3/3 · ENDGAME SPRINT & EXACT MAXⁿ WIN",
        "Endgame: T3 Bomb, Free T1s & +3 VP Noble Win",
        "Rounds 22–25  ·  14 Slow-Motion Moves + Final Standings",
        [
            "Round 22: Players sweep up free/cheap late-game Tier-1 cards to line up discounts & Noble triggers.",
            "Round 23–24: P1 detonates a 4-VP Tier-3 bomb (6 → 10 VP) and cashes a reserved T2 to lead at 12 VP!",
            "Round 25: P3 buys T2-1 (2 VP) + triggers a +3 VP Noble (10 → 15 VP) — Exact Maxⁿ confirms the win!",
        ],
        start_step=86, end_step=99, include_outro=True, qa_name="clip3",
    )
    print("All 3 slow-motion Hybrid GTO clips rendered cleanly!")
