"""
How a 4-Player Base Splendor GTO Solver Thinks — Every Basic Explained
A dedicated, patient, zero-expansion-clutter 3Blue1Brown-style Manim episode
(~6 minutes, 1080p 60fps) walking through classic 4-player Base Splendor from
first principles: rules, 4p simplex & kingmaking, hidden decks & Information Sets,
board evaluation & Softmax, 4-color SO-ISMCTS & PUCT, 4p DCFR/RM+ GTO mixing,
exact 15-VP Max^n endgame pruning, and PyTorch self-play residual networks.

Render at 1080p60:
    .venv/bin/manim -qh --fps 60 --disable_caching splendor_base_episode.py BaseSplendorEpisode
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import numpy as np
from manim import (
    Axes,
    Circle,
    Create,
    CurvedArrow,
    DashedVMobject,
    Dot,
    DOWN,
    FadeIn,
    FadeOut,
    Group,
    GrowFromCenter,
    ImageMobject,
    Indicate,
    LaggedStart,
    LEFT,
    Line,
    NumberPlane,
    Polygon,
    Rectangle,
    ReplacementTransform,
    RIGHT,
    RoundedRectangle,
    Scene,
    SurroundingRectangle,
    Text,
    UL,
    UP,
    UR,
    ValueTracker,
    VGroup,
    WHITE,
    Write,
    always_redraw,
    rate_functions,
)

from creatures import PiCreature, thought_bubble
from tex_svg import cm_tex, cm_tex_parts

# Signature 3Blue1Brown Palette
BG_COLOR = "#090C14"
B3_BLUE = "#58C4DD"
B3_YELLOW = "#F4D03F"
B3_GREEN = "#83C167"
B3_RED = "#FC6255"
B3_PURPLE = "#B189C6"
B3_PINK = "#F472B6"
B3_MUTED = "#94A3B8"
SEAT_COLS = [B3_YELLOW, B3_BLUE, B3_GREEN, B3_PINK]

ROOT_DIR = Path(__file__).resolve().parent
CARDS_DIR = ROOT_DIR.parent / "web" / "public" / "cards"
MANIFEST_PATH = ROOT_DIR / "audio_base" / "manifest.json"


def load_manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text())


def card_img(rel_path: str, height: float = 2.0, border_color: str = "#E2D5B8") -> Group:
    im = ImageMobject(str(CARDS_DIR / rel_path))
    im.scale_to_fit_height(height)
    frame = RoundedRectangle(
        corner_radius=0.09,
        width=im.width + 0.04,
        height=im.height + 0.04,
        stroke_color=border_color,
        stroke_width=2.2,
        fill_opacity=0.0,
    )
    frame.move_to(im.get_center())
    return Group(im, frame)


def token_img(name: str, height: float = 0.72, border_color: str = WHITE) -> Group:
    im = ImageMobject(str(CARDS_DIR / "tokens" / f"{name}.jpg"))
    im.scale_to_fit_height(height)
    ring = Circle(radius=im.height / 2 + 0.02, stroke_color=border_color, stroke_width=2.0, fill_opacity=0.0)
    ring.move_to(im.get_center())
    return Group(im, ring)


def make_faint_grid() -> NumberPlane:
    return NumberPlane(
        x_range=[-8, 8, 1],
        y_range=[-5, 5, 1],
        background_line_style={
            "stroke_color": B3_BLUE,
            "stroke_width": 0.8,
            "stroke_opacity": 0.08,
        },
        axis_config={"stroke_opacity": 0.0},
    )


class BaseSplendorEpisode(Scene):
    def construct(self):
        self.camera.background_color = BG_COLOR
        manifest = load_manifest()

        self.grid = make_faint_grid()
        self.add(self.grid)

        acts = [
            ("0", "Part 0 · Base 4p Rules", self.act0_base_rules, manifest["scenes"]["s0"]["beats"]),
            ("1", "Part I · 4p Simplex & Kingmaking", self.act1_simplex, manifest["scenes"]["s1"]["beats"]),
            ("2", "Part II · Hidden Decks & Info Sets", self.act2_hidden_worlds, manifest["scenes"]["s2"]["beats"]),
            ("3", "Part III · Eval, Hoarding & Softmax", self.act3_eval_softmax, manifest["scenes"]["s3"]["beats"]),
            ("4", "Part IV · 4-Color IS-MCTS & PUCT", self.act4_ismcts_puct, manifest["scenes"]["s4"]["beats"]),
            ("5", "Part V · DCFR / RM+ GTO Mixing", self.act5_regret_gto, manifest["scenes"]["s5"]["beats"]),
            ("6", "Part VI · Exact 15-VP Maxⁿ Endgames", self.act6_exact_endgame, manifest["scenes"]["s6"]["beats"]),
            ("7", "Part VII · PyTorch ResNet & Loop", self.act7_neural_outro, manifest["scenes"]["s7"]["beats"]),
        ]
        chapter_marks = []
        for idx, title, fn, bts in acts:
            t0 = round(float(self.renderer.time), 2)
            print(f"[CHAPTER] {idx} @ {t0:.2f}s — {title}", flush=True)
            chapter_marks.append({"id": idx, "time": t0, "title": title})
            fn(bts)
        total_t = round(float(self.renderer.time), 2)
        print(f"[CHAPTER] END @ {total_t:.2f}s", flush=True)
        (ROOT_DIR / "audio_base" / "chapters.json").write_text(
            json.dumps({"total": total_t, "chapters": chapter_marks}, indent=2)
        )

    def start_beat(self, beat: dict) -> float:
        self.add_sound(beat["wav"])
        return float(beat["duration"])

    def finish_beat(self, beat_dur: float, spent: float, extra_pause: float = 0.50) -> None:
        rem = beat_dur - spent + extra_pause
        if rem > 0.05:
            self.wait(rem)

    def section_banner(self, kicker_str: str, title_str: str) -> VGroup:
        kicker = Text(kicker_str, font="Helvetica", font_size=18, color=B3_BLUE, weight="BOLD")
        ttl = Text(title_str, font="Georgia", font_size=33, color=WHITE)
        hdr = VGroup(kicker, ttl).arrange(DOWN, buff=0.10, aligned_edge=LEFT)
        hdr.to_corner(UL, buff=0.45)
        return hdr

    # =========================================================================
    # ACT 0: WELCOME & CLASSIC 4-PLAYER BASE SPLENDOR BASICS
    # =========================================================================
    def act0_base_rules(self, beats: list[dict]):
        # --- Beat 0.1: Title & Hook (Base cards only!) ---
        d1 = self.start_beat(beats[0])
        title = Text("How a 4-Player Base Splendor GTO Solver Thinks", font="Georgia", font_size=36, color=WHITE)
        title.to_edge(UP, buff=0.52)
        underline = Line(title.get_left(), title.get_right(), color=B3_YELLOW, stroke_width=2.5).next_to(title, DOWN, buff=0.12)

        c1 = card_img("dev/0.jpg", height=2.15, border_color=B3_GREEN).shift(LEFT * 4.65 + UP * 0.20)
        c2 = card_img("dev/53.jpg", height=2.15, border_color=B3_BLUE).shift(LEFT * 2.65 + UP * 0.20)
        c3 = card_img("dev/85.jpg", height=2.15, border_color=B3_YELLOW).shift(LEFT * 0.65 + UP * 0.20)
        c4 = card_img("nobles/0.jpg", height=1.68, border_color=B3_PINK).shift(RIGHT * 1.35 + UP * 0.20)

        lbls = VGroup(
            Text("Tier 1 (40)", font="Helvetica", font_size=16, color=B3_GREEN).next_to(c1, DOWN, buff=0.22),
            Text("Tier 2 (30)", font="Helvetica", font_size=16, color=B3_BLUE).next_to(c2, DOWN, buff=0.22),
            Text("Tier 3 (20)", font="Helvetica", font_size=16, color=B3_YELLOW).next_to(c3, DOWN, buff=0.22),
            Text("5 Nobles (+3 VP)", font="Helvetica", font_size=16, color=B3_PINK).next_to(c4, DOWN, buff=0.22),
        )

        pi = PiCreature(color=B3_BLUE, mood="thinking", look_at=UP + LEFT, scale_factor=0.68)
        pi.to_corner(DOWN + RIGHT, buff=0.52)
        bub = thought_bubble("How does GTO\nwork here?", pi, direction=UP + LEFT, color=B3_YELLOW)

        self.play(Write(title), Create(underline), run_time=1.4)
        self.play(
            LaggedStart(FadeIn(c1, shift=UP * 0.25), FadeIn(c2, shift=UP * 0.25), FadeIn(c3, shift=UP * 0.25), FadeIn(c4, shift=UP * 0.25), lag_ratio=0.15),
            run_time=1.6,
        )
        self.play(FadeIn(lbls), FadeIn(pi, shift=UP * 0.2), FadeIn(bub), run_time=1.2)
        self.finish_beat(d1, 4.2, 0.45)

        self.play(FadeOut(title, underline, c1, c2, c3, c4, lbls, bub), run_time=0.65)

        # --- Beat 0.2: Bank & 12-Card Market Anatomy ---
        d2 = self.start_beat(beats[1])
        hdr = self.section_banner("PART 0 · THE BASICS", "Classic 4-Player Base Splendor")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        # Top bank strip: 6 real tokens with counts (7,7,7,7,7,5)
        tok_specs = [("white", "×7", WHITE), ("blue", "×7", B3_BLUE), ("green", "×7", B3_GREEN), ("red", "×7", B3_RED), ("black", "×7", B3_MUTED), ("gold", "×5 Wild", B3_YELLOW)]
        tok_row = Group()
        for i, (tname, cnt_s, col) in enumerate(tok_specs):
            tk = token_img(tname, height=0.72, border_color=col)
            lb = Text(cnt_s, font="Helvetica", font_size=15, color=col, weight="BOLD").next_to(tk, DOWN, buff=0.12)
            g = Group(tk, lb).move_to(np.array([-4.5 + i * 1.48, 1.55, 0]))
            tok_row.add(g)

        # Compact 3x4 market board schematic on left + annotated T3 card on right
        market_box = RoundedRectangle(corner_radius=0.14, width=6.1, height=3.15, stroke_color=B3_BLUE, stroke_width=2.0, fill_color="#0D1524", fill_opacity=0.85).move_to(LEFT * 2.5 + DOWN * 1.1)
        mkt_title = Text("12 Face-Up Cards (3 Tiers × 4 Columns)", font="Helvetica", font_size=16, color=B3_BLUE, weight="BOLD").next_to(market_box.get_top(), DOWN, buff=0.16)
        tier_cols = [B3_YELLOW, B3_BLUE, B3_GREEN]
        tier_names = ["Tier 3 (3–5 VP)", "Tier 2 (1–3 VP)", "Tier 1 (0–1 VP)"]
        mini_grid = VGroup()
        for r in range(3):
            y = market_box.get_top()[1] - 0.85 - r * 0.82
            tl = Text(tier_names[r], font="Helvetica", font_size=14, color=tier_cols[r], weight="BOLD").move_to(np.array([market_box.get_left()[0] + 1.05, y, 0]))
            mini_grid.add(tl)
            for c in range(4):
                rect = RoundedRectangle(corner_radius=0.06, width=0.68, height=0.64, stroke_color=tier_cols[r], stroke_width=1.8, fill_color="#162135", fill_opacity=0.9)
                rect.move_to(np.array([market_box.get_left()[0] + 2.55 + c * 0.92, y, 0]))
                mini_grid.add(rect)

        sample_c = card_img("dev/85.jpg", height=2.6, border_color=B3_YELLOW).move_to(RIGHT * 2.8 + DOWN * 0.95)
        vp_tag = Text("5 VP (Race to 15!)", font="Helvetica", font_size=15, color=B3_YELLOW, weight="BOLD").next_to(sample_c, UP, buff=0.16)
        bon_tag = Text("+1 Permanent Discount", font="Helvetica", font_size=14, color=B3_GREEN, weight="BOLD").next_to(sample_c, DOWN, buff=0.16)

        self.play(LaggedStart(*[FadeIn(t, shift=DOWN * 0.15) for t in tok_row], lag_ratio=0.1), run_time=1.3)
        self.play(Create(market_box), FadeIn(mkt_title), FadeIn(mini_grid), run_time=1.3)
        self.play(FadeIn(sample_c, shift=LEFT * 0.2), FadeIn(vp_tag, bon_tag), run_time=1.1)
        self.finish_beat(d2, 4.2, 0.45)

        self.play(FadeOut(tok_row, market_box, mkt_title, mini_grid, sample_c, vp_tag, bon_tag), run_time=0.6)

        # --- Beat 0.3: The 4 Legal Turn Actions & 15-VP Win Rule ---
        d3 = self.start_beat(beats[2])
        act_specs = [
            ("1. Take 3 Different Gems", "Pick 3 distinct colors from bank\n(Max 10 tokens in hand)", B3_BLUE, LEFT * 3.1 + UP * 0.85),
            ("2. Take 2 Same Color", "Take 2 of one color\n(Only if ≥ 4 remain in bank)", B3_BLUE, RIGHT * 1.9 + UP * 0.85),
            ("3. Reserve Card + 1 Gold", "Hold up to 3 cards (face-up\nor blind top-deck) + 1 wild Gold", B3_YELLOW, LEFT * 3.1 + DOWN * 0.85),
            ("4. Buy a Development Card", "Pay cost minus permanent bonuses\nGain VP + forever discount!", B3_GREEN, RIGHT * 1.9 + DOWN * 0.85),
        ]
        act_boxes = VGroup()
        for ttl_s, desc_s, col, pos in act_specs:
            bx = RoundedRectangle(corner_radius=0.14, width=4.55, height=1.35, stroke_color=col, stroke_width=2.2, fill_color="#111827", fill_opacity=0.92).move_to(pos)
            t = Text(ttl_s, font="Helvetica", font_size=18, color=col, weight="BOLD").move_to(bx.get_top() + DOWN * 0.34)
            d = Text(desc_s, font="Helvetica", font_size=14, color=WHITE).move_to(bx.get_bottom() + UP * 0.44)
            act_boxes.add(VGroup(bx, t, d))

        win_bar = RoundedRectangle(corner_radius=0.12, width=9.55, height=0.68, stroke_color=B3_YELLOW, stroke_width=2.0, fill_color="#1A1508", fill_opacity=0.92).move_to(LEFT * 0.6 + DOWN * 2.55)
        win_txt = Text("First to 15 VP triggers Final Round  •  +3 VP Nobles  •  Fewest Cards Wins Ties", font="Helvetica", font_size=16, color=B3_YELLOW, weight="BOLD").move_to(win_bar)

        self.play(LaggedStart(*[FadeIn(b, shift=UP * 0.2) for b in act_boxes], lag_ratio=0.22), run_time=2.4)
        self.play(FadeIn(win_bar), Write(win_txt), run_time=1.3)
        for b in act_boxes:
            self.play(Indicate(b[0], color=B3_YELLOW, scale_factor=1.03), run_time=0.45)
        self.finish_beat(d3, 5.5, 0.5)
        self.play(FadeOut(hdr, act_boxes, win_bar, win_txt), run_time=0.65)
        self.pi_persistent = pi  # keep PiCreature on screen smoothly into Act I!

    # =========================================================================
    # ACT I: WHY 2-PLAYER MINIMAX BREAKS AT FOUR PLAYERS + MIXED GTO
    # =========================================================================
    def act1_simplex(self, beats: list[dict]):
        pi = self.pi_persistent
        # --- Beat 1.1: 2-Player 1D Tug-of-War ---
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART I · GAME THEORY", "Why Minimax Breaks at Four Players")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        line_2p = Line(LEFT * 3.8, RIGHT * 3.8, color=B3_BLUE, stroke_width=4).shift(UP * 0.35)
        p1_dot = Dot(line_2p.get_left(), radius=0.14, color=B3_YELLOW)
        p2_dot = Dot(line_2p.get_right(), radius=0.14, color=B3_BLUE)
        p1_lbl = Text("P1 Wins (100%)", font="Helvetica", font_size=19, color=B3_YELLOW).next_to(p1_dot, DOWN, buff=0.25)
        p2_lbl = Text("P2 Wins (100%)", font="Helvetica", font_size=19, color=B3_BLUE).next_to(p2_dot, DOWN, buff=0.25)

        tug = ValueTracker(0.5)
        state_dot = always_redraw(lambda: Dot(line_2p.point_from_proportion(tug.get_value()), radius=0.15, color=WHITE))
        tug_ring = always_redraw(lambda: Circle(radius=0.28, color=B3_YELLOW, stroke_width=2.2).move_to(state_dot.get_center()))

        eq_2p = cm_tex_parts([(r"v_1", B3_YELLOW), (r"+", WHITE), (r"v_2", B3_BLUE), (r"= 1", WHITE)], height=0.50).move_to(DOWN * 1.45)
        sub_2p = Text("2-Player Zero-Sum Tug-of-War  •  Hurting Opponent = Helping Yourself", font="Helvetica", font_size=18, color=B3_MUTED).next_to(eq_2p, DOWN, buff=0.28)

        self.play(Create(line_2p), GrowFromCenter(p1_dot), GrowFromCenter(p2_dot), FadeIn(p1_lbl, p2_lbl), run_time=1.0)
        self.play(FadeIn(state_dot, tug_ring), Write(eq_2p), FadeIn(sub_2p), run_time=1.1)
        self.play(tug.animate.set_value(0.26), run_time=1.2, rate_func=rate_functions.smooth)
        self.play(tug.animate.set_value(0.74), run_time=1.3, rate_func=rate_functions.smooth)
        self.play(tug.animate.set_value(0.50), run_time=0.9, rate_func=rate_functions.smooth)
        self.finish_beat(d1, 6.0, 0.45)

        # --- Beat 1.2: Unfold into Rotating 3D Tetrahedron Simplex ---
        d2 = self.start_beat(beats[1])
        self.play(FadeOut(p1_lbl, p2_lbl, state_dot, tug_ring, sub_2p), run_time=0.45)

        angle = ValueTracker(0.25)
        bary = [ValueTracker(0.25), ValueTracker(0.25), ValueTracker(0.25), ValueTracker(0.25)]
        center_tet = np.array([-0.65, 0.0, 0.0])
        scale_tet = 2.02
        raw_verts = [
            np.array([0.0, 1.05, 0.0]),
            np.array([-0.96, -0.48, 0.56]),
            np.array([0.96, -0.48, 0.56]),
            np.array([0.0, -0.48, -1.06]),
        ]

        def proj_verts(ang: float):
            ax = 0.28
            out = []
            for v in raw_verts:
                x1 = v[0] * math.cos(ang) - v[2] * math.sin(ang)
                z1 = v[0] * math.sin(ang) + v[2] * math.cos(ang)
                y2 = v[1] * math.cos(ax) - z1 * math.sin(ax)
                z2 = v[1] * math.sin(ax) + z1 * math.cos(ax)
                p = 3.5 / (3.5 - z2 * 0.45)
                out.append(center_tet + np.array([x1 * scale_tet * p, y2 * scale_tet * p, 0.0]))
            return out

        def build_tet():
            pts = proj_verts(angle.get_value())
            grp = VGroup()
            for i, j in [(0, 1), (0, 2), (0, 3), (1, 2), (2, 3), (3, 1)]:
                grp.add(Line(pts[i], pts[j], color=B3_BLUE, stroke_width=2.2, stroke_opacity=0.65))
            ws = [bt.get_value() for bt in bary]
            s = sum(ws)
            ws = [w / s for w in ws]
            sp = sum(ws[i] * pts[i] for i in range(4))
            for i in range(4):
                grp.add(Line(sp, pts[i], color=SEAT_COLS[i], stroke_width=1.4 + ws[i] * 3.6, stroke_opacity=0.3 + ws[i] * 0.65))
                grp.add(Dot(pts[i], radius=0.11, color=SEAT_COLS[i]))
                off = UP * 0.32 if i == 0 else DOWN * 0.34
                lbl = Text(f"P{i+1} {int(round(ws[i]*100))}%", font="Helvetica", font_size=18, color=SEAT_COLS[i], weight="BOLD").move_to(pts[i] + off)
                grp.add(lbl)
            grp.add(Circle(radius=0.22, color=WHITE, stroke_width=2.0, stroke_opacity=0.6).move_to(sp))
            grp.add(Dot(sp, radius=0.12, color=WHITE))
            return grp

        tet_mob = always_redraw(build_tet)
        eq_4p = cm_tex_parts(
            [(r"v_1", B3_YELLOW), (r"+", WHITE), (r"v_2", B3_BLUE), (r"+", WHITE), (r"v_3", B3_GREEN), (r"+", WHITE), (r"v_4", B3_PINK), (r"= 1", WHITE)],
            height=0.50,
        ).to_edge(DOWN, buff=0.45)

        tet_init = build_tet()
        self.play(ReplacementTransform(VGroup(line_2p, p1_dot, p2_dot), tet_init), ReplacementTransform(eq_2p, eq_4p), run_time=1.5)
        self.remove(tet_init)
        self.add(tet_mob)
        self.play(angle.animate.set_value(1.55), run_time=3.5, rate_func=rate_functions.smooth)
        self.finish_beat(d2, 5.45, 0.45)

        # --- Beat 1.3: The Kingmaking Paradox ---
        d3 = self.start_beat(beats[2])
        pi_conf = PiCreature(color=B3_BLUE, mood="confused", look_at=UP + LEFT, scale_factor=0.68).move_to(pi.get_center())
        king_box = RoundedRectangle(corner_radius=0.12, width=3.85, height=1.65, stroke_color=B3_GREEN, stroke_width=2.0, fill_color="#0D1916", fill_opacity=0.92).move_to(RIGHT * 4.2 + UP * 0.7)
        king_txt = VGroup(
            Text("Kingmaking Paradox", font="Helvetica", font_size=17, color=B3_GREEN, weight="BOLD"),
            Text("P1 spends a turn blocking P2:\n• P2 drops 46% → 16%\n• P1 dips 24% → 22%\n• P3 surges to 49%!", font="Helvetica", font_size=14, color=WHITE),
        ).arrange(DOWN, buff=0.14, aligned_edge=LEFT).move_to(king_box)

        # First drift to P2 leading (46%)
        self.play(
            ReplacementTransform(pi, pi_conf),
            angle.animate.set_value(2.3),
            bary[0].animate.set_value(0.24),
            bary[1].animate.set_value(0.46),
            bary[2].animate.set_value(0.18),
            bary[3].animate.set_value(0.12),
            run_time=2.6,
            rate_func=rate_functions.smooth,
        )
        # Then P1 blocks P2 -> P3 rockets to 49%!
        self.play(
            FadeIn(king_box, king_txt, shift=LEFT * 0.2),
            angle.animate.set_value(3.35),
            bary[0].animate.set_value(0.22),
            bary[1].animate.set_value(0.16),
            bary[2].animate.set_value(0.49),
            bary[3].animate.set_value(0.13),
            run_time=3.2,
            rate_func=rate_functions.smooth,
        )
        self.finish_beat(d3, 5.8, 0.45)

        # --- Beat 1.4: Rock-Paper-Scissors & ε-Nash Equilibrium ---
        d4 = self.start_beat(beats[3])
        self.play(FadeOut(tet_mob, eq_4p, king_box, king_txt), run_time=0.6)

        rps_card = RoundedRectangle(corner_radius=0.14, width=9.6, height=1.55, stroke_color=B3_YELLOW, stroke_width=2.0, fill_color="#111827", fill_opacity=0.92).move_to(UP * 0.85 + LEFT * 0.5)
        rps_t = VGroup(
            Text("What Does GTO Mean at a 4-Player Table?", font="Georgia", font_size=22, color=B3_YELLOW),
            Text("Just like Rock-Paper-Scissors, being predictable lets 3 opponents choke your colors.\nAn ε-Nash Equilibrium mixes close moves so NO seat can gain > ε by switching alone.", font="Helvetica", font_size=16, color=WHITE),
        ).arrange(DOWN, buff=0.18).move_to(rps_card)

        nash_eq = cm_tex_parts(
            [
                (r"\max_a u_p(a, \sigma_{-p})", B3_YELLOW),
                (r"-", WHITE),
                (r"u_p(\sigma_p, \sigma_{-p})", B3_BLUE),
                (r"\leq \varepsilon", B3_GREEN),
            ],
            height=0.52,
            buff=0.14,
        ).move_to(DOWN * 1.15 + LEFT * 0.5)
        nash_sub = Text("ε ≈ 0.0% – 0.1%  ⇒  Virtually Unexploitable 4-Player Mix", font="Helvetica", font_size=17, color=B3_GREEN, weight="BOLD").next_to(nash_eq, DOWN, buff=0.32)

        self.play(FadeIn(rps_card, rps_t, shift=UP * 0.2), run_time=1.3)
        self.play(Write(nash_eq), FadeIn(nash_sub), run_time=1.8)
        self.finish_beat(d4, 3.7, 0.5)
        self.play(FadeOut(hdr, rps_card, rps_t, nash_eq, nash_sub, pi_conf), run_time=0.65)

    # =========================================================================
    # ACT II: HIDDEN DECKS, INFORMATION SETS & DETERMINIZATION (BASE ONLY!)
    # =========================================================================
    def act2_hidden_worlds(self, beats: list[dict]):
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART II · IMPERFECT INFORMATION", "Hidden Decks & Information Sets")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        pub_box = RoundedRectangle(corner_radius=0.16, width=4.2, height=4.35, stroke_color=B3_GREEN, stroke_width=2.4, fill_color="#0D1921", fill_opacity=0.78).shift(LEFT * 4.15 + DOWN * 0.2)
        pub_lbl = Text("12-Card Public Market", font="Helvetica", font_size=18, color=B3_GREEN, weight="BOLD").next_to(pub_box.get_top(), DOWN, buff=0.18)

        # Strictly Base cards (0..89)!
        pub_cards = Group()
        for i, path in enumerate(["dev/75.jpg", "dev/78.jpg", "dev/50.jpg", "dev/53.jpg", "dev/0.jpg", "dev/3.jpg"]):
            r, c = i // 2, i % 2
            cm = card_img(path, height=1.10, border_color=B3_GREEN)
            cm.move_to(pub_box.get_center() + np.array([(c - 0.5) * 1.45, (1 - r) * 1.24 - 0.2, 0]))
            pub_cards.add(cm)

        info_cloud = DashedVMobject(Circle(radius=1.55, stroke_color=B3_BLUE, stroke_width=2.8), num_dashes=26).shift(LEFT * 0.15 + DOWN * 0.2)
        info_fill = Circle(radius=1.53, fill_color=B3_BLUE, fill_opacity=0.10, stroke_width=0).move_to(info_cloud)
        info_tex = cm_tex(r"I_p", color=B3_BLUE, height=0.56).move_to(info_cloud.get_top() + DOWN * 0.44)

        # Strictly Base deck backs (Tier 3 & Tier 2 — zero Orient!)
        deck_t3 = card_img("backs/tier3.jpg", height=1.18, border_color=B3_BLUE).move_to(info_cloud.get_center() + LEFT * 0.52 + DOWN * 0.24)
        deck_t2 = card_img("backs/tier2.jpg", height=1.18, border_color=B3_YELLOW).move_to(info_cloud.get_center() + RIGHT * 0.52 + DOWN * 0.24)
        lock_lbl = Text("Tier 1 / 2 / 3 Decks + Blind Reserves", font="Helvetica", font_size=14, color=B3_MUTED).next_to(info_cloud, DOWN, buff=0.18)

        self.play(Create(pub_box), FadeIn(pub_lbl), FadeIn(pub_cards), run_time=1.3)
        self.play(Create(info_cloud), FadeIn(info_fill), Write(info_tex), FadeIn(deck_t3, deck_t2, lock_lbl), run_time=1.4)
        self.finish_beat(d1, 3.2, 0.45)

        # --- Beat 2.2: Determinize into 3 Consistent Base Parallel Worlds ---
        d2 = self.start_beat(beats[1])
        worlds_grp = Group()
        arrows = VGroup()
        # Strictly Base cards (0..89)!
        world_specs = [
            ("World w₁", "dev/86.jpg", "dev/62.jpg", B3_YELLOW, UP * 1.48),
            ("World w₂", "dev/88.jpg", "dev/57.jpg", B3_BLUE, DOWN * 0.20),
            ("World w₃", "dev/81.jpg", "dev/68.jpg", B3_PURPLE, DOWN * 1.88),
        ]
        for wname, c_a, c_b, col, yoff in world_specs:
            wbox = RoundedRectangle(corner_radius=0.14, width=4.0, height=1.40, stroke_color=col, stroke_width=2.2, fill_color="#111827", fill_opacity=0.88).move_to(RIGHT * 4.15 + yoff)
            wt = Text(wname, font="Helvetica", font_size=17, color=col, weight="BOLD").move_to(wbox.get_left() + RIGHT * 0.78 + UP * 0.34)
            ws = Text("Consistent\nBase Shuffle", font="Helvetica", font_size=13, color=B3_MUTED).move_to(wbox.get_left() + RIGHT * 0.78 + DOWN * 0.22)
            ca = card_img(c_a, height=1.10, border_color=col).move_to(wbox.get_center() + RIGHT * 0.48)
            cb = card_img(c_b, height=1.10, border_color=col).move_to(wbox.get_center() + RIGHT * 1.42)
            arr = CurvedArrow(info_cloud.get_right(), wbox.get_left() + LEFT * 0.08, color=col, stroke_width=2.2, angle=-0.15 if yoff[1] > 0 else 0.15)
            arrows.add(arr)
            worlds_grp.add(Group(wbox, wt, ws, ca, cb))

        eq_det = cm_tex_parts(
            [(r"w", B3_YELLOW), (r"\sim P(\mathrm{World} \mid ", WHITE), (r"I_p", B3_BLUE), (r")", WHITE)],
            height=0.45,
        ).to_edge(DOWN, buff=0.34).shift(LEFT * 2.15)
        sf_tag = Text("One Shared Tree → Zero Strategy Fusion", font="Helvetica", font_size=16, color=B3_GREEN, weight="BOLD").to_edge(DOWN, buff=0.40).shift(RIGHT * 2.8)

        self.play(LaggedStart(*[Create(a) for a in arrows], lag_ratio=0.2), run_time=1.3)
        self.play(LaggedStart(*[FadeIn(w, shift=RIGHT * 0.25) for w in worlds_grp], lag_ratio=0.22), run_time=1.7)
        self.play(Write(eq_det), FadeIn(sf_tag), run_time=1.2)
        self.play(Indicate(info_tex, color=B3_YELLOW), Indicate(worlds_grp[0][0], color=B3_YELLOW), run_time=1.2)
        self.finish_beat(d2, 5.4, 0.5)
        self.play(FadeOut(hdr, pub_box, pub_lbl, pub_cards, info_cloud, info_fill, info_tex, deck_t3, deck_t2, lock_lbl, arrows, worlds_grp, eq_det, sf_tag), run_time=0.65)

    # =========================================================================
    # ACT III: BOARD EVALUATION, THE GEM-HOARDING TRAP & SOFTMAX!
    # =========================================================================
    def act3_eval_softmax(self, beats: list[dict]):
        # --- Beat 3.1: The Hilarious Gem-Hoarding Trap ---
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART III · BOARD ECONOMICS", "Scoring a Midgame Board & Softmax")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        trap_box = RoundedRectangle(corner_radius=0.14, width=9.6, height=2.55, stroke_color=B3_RED, stroke_width=2.4, fill_color="#1D0E14", fill_opacity=0.92).move_to(UP * 0.25 + LEFT * 0.6)
        trap_title = Text("Bug #1: The Gem-Hoarding Trap (0% Arena Win Rate!)", font="Helvetica", font_size=21, color=B3_RED, weight="BOLD").next_to(trap_box.get_top(), DOWN, buff=0.24)
        trap_body = Text(
            "Old evaluator priced raw gems at 0.62 each.\nSpending 4 gems (2.48) to buy a 0-VP discount card LOWERED the score!\nResult: the bot hoarded 10 gems, refused to buy cards, and went 0–12.",
            font="Helvetica", font_size=16, color=WHITE, line_spacing=1.35,
        ).next_to(trap_title, DOWN, buff=0.26)

        pi_shock = PiCreature(color=B3_BLUE, mood="confused", look_at=UP + LEFT, scale_factor=0.68).to_corner(DOWN + RIGHT, buff=0.55)
        self.play(FadeIn(trap_box, trap_title, trap_body, shift=UP * 0.2), FadeIn(pi_shock), run_time=1.6)
        self.finish_beat(d1, 2.1, 0.45)

        # --- Beat 3.2: True Splendor Economics -> 0% to 83.3% ---
        d2 = self.start_beat(beats[1])
        self.play(FadeOut(trap_box, trap_title, trap_body), run_time=0.5)

        econ_specs = [
            ("Prestige Points (VP)", "4.4+  (quadratic sprint ≥ 10 VP)", 3.7, B3_YELLOW),
            ("Permanent Bonus Card", "2.65 early → 1.80 late", 2.4, B3_GREEN),
            ("Noble Proximity (1–3 away)", "up to +4.05", 3.0, B3_PINK),
            ("Temporary Gem Token", "0.34  (drops to 0.18 past 6!)", 0.65, B3_BLUE),
        ]
        bars = VGroup()
        for i, (name, val_s, bw, col) in enumerate(econ_specs):
            y = 1.45 - i * 0.92
            nm = Text(name, font="Helvetica", font_size=17, color=WHITE, weight="BOLD").move_to(np.array([-5.95, y, 0]), aligned_edge=LEFT)
            bar = Rectangle(width=bw, height=0.38, fill_color=col, fill_opacity=0.9, stroke_width=0).move_to(np.array([-2.15 + bw / 2, y, 0]))
            vl = Text(val_s, font="Helvetica", font_size=15, color=col, weight="BOLD").next_to(bar, RIGHT, buff=0.18)
            bars.add(VGroup(nm, bar, vl))

        win_jump = RoundedRectangle(corner_radius=0.12, width=7.2, height=0.78, stroke_color=B3_GREEN, stroke_width=2.4, fill_color="#0D1F17", fill_opacity=0.95).to_edge(DOWN, buff=0.55).shift(LEFT * 0.8)
        win_jump_t = Text("4-Player Arena Win Rate:  0%  →  83.3%  (vs 25% parity)", font="Helvetica", font_size=19, color=B3_GREEN, weight="BOLD").move_to(win_jump)
        pi_happy = PiCreature(color=B3_BLUE, mood="hooray", look_at=UP + LEFT, scale_factor=0.68).move_to(pi_shock.get_center())

        self.play(LaggedStart(*[FadeIn(b, shift=RIGHT * 0.25) for b in bars], lag_ratio=0.18), run_time=1.9)
        self.play(FadeIn(win_jump), Write(win_jump_t), ReplacementTransform(pi_shock, pi_happy), run_time=1.4)
        self.finish_beat(d2, 3.8, 0.45)

        # --- Beat 3.3: Softmax & Worked Round-11 Example ---
        d3 = self.start_beat(beats[2])
        self.play(FadeOut(bars, win_jump, win_jump_t, pi_happy), run_time=0.55)

        sm_eq = cm_tex_parts(
            [(r"v_p =", WHITE), (r"\frac{e^{S_p / T}}{\sum_{j=1}^{4} e^{S_j / T}}", B3_BLUE), (r",\quad T = 6.35", B3_YELLOW)],
            height=0.52,
            buff=0.14,
        ).move_to(UP * 1.50)

        # 4-Player Round 11 Worked Example Bars (P1 8VP = 39.4%, P2 9VP = 35.3%, P3 7VP = 22.8%, P4 6VP = 2.4%)
        ex_rows = [
            ("P1 (8 VP · 6 Bon · Active)", "S = 56.8", 0.394, B3_YELLOW),
            ("P2 (9 VP · 5 Bon)", "S = 56.1", 0.353, B3_BLUE),
            ("P3 (7 VP · 7 Bon)", "S = 53.3", 0.228, B3_GREEN),
            ("P4 (6 VP · 4 Bon · 7 Gems)", "S = 39.1", 0.024, B3_PINK),
        ]
        ex_grp = VGroup()
        for i, (label, s_txt, prob, col) in enumerate(ex_rows):
            y = 0.20 - i * 0.78
            lb = Text(label, font="Helvetica", font_size=16, color=WHITE, weight="BOLD").move_to(np.array([-5.6, y, 0]), aligned_edge=LEFT)
            st = Text(s_txt, font="Helvetica", font_size=15, color=B3_MUTED).move_to(np.array([-1.25, y, 0]), aligned_edge=LEFT)
            bw = max(0.25, prob * 8.2)
            bar = Rectangle(width=bw, height=0.38, fill_color=col, fill_opacity=0.92, stroke_width=0).move_to(np.array([0.45 + bw / 2, y, 0]))
            pt = Text(f"{prob*100:.1f}%", font="Helvetica", font_size=17, color=col, weight="BOLD").next_to(bar, RIGHT, buff=0.18)
            ex_grp.add(VGroup(lb, st, bar, pt))

        ex_note = Text("P1 trails 8–9 on the scoreboard, yet leads in true win equity (39.4% vs 35.3%)!", font="Helvetica", font_size=16, color=B3_YELLOW).to_edge(DOWN, buff=0.38)

        self.play(Write(sm_eq), run_time=1.4)
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in ex_grp], lag_ratio=0.18), run_time=2.0)
        self.play(FadeIn(ex_note), Indicate(ex_grp[0][2], color=B3_YELLOW, scale_factor=1.06), run_time=1.2)
        self.finish_beat(d3, 5.15, 0.5)
        self.play(FadeOut(hdr, sm_eq, ex_grp, ex_note), run_time=0.65)

    # =========================================================================
    # ACT IV: 4-COLOR SO-ISMCTS & PUCT EXPLAINED STEP-BY-STEP
    # =========================================================================
    def act4_ismcts_puct(self, beats: list[dict]):
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART IV · TREE SEARCH", "4-Color Information-Set MCTS")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        root_pos = np.array([0.0, 2.02, 0.0])
        l1_xs = [-4.2, -1.4, 1.4, 4.2]
        l1_labels = ["Buy T2-3", "Take W+R+K", "Reserve T3", "Take 2 Red"]
        l1_visits = [780, 460, 240, 120]

        root_grp = VGroup(
            Circle(radius=0.34, fill_color=BG_COLOR, fill_opacity=1, stroke_color=B3_YELLOW, stroke_width=3.2).move_to(root_pos),
            Text("P1", font="Helvetica", font_size=20, color=B3_YELLOW, weight="BOLD").move_to(root_pos),
        )
        edges_1, nodes_1, lbls_1, edges_2, leaves, leaf_bars = VGroup(), VGroup(), VGroup(), VGroup(), VGroup(), VGroup()
        for i, x in enumerate(l1_xs):
            p1 = np.array([x, 0.25, 0.0])
            w_edge = 1.8 + (l1_visits[i] / 780.0) * 5.0
            edges_1.add(Line(root_pos + DOWN * 0.34, p1 + UP * 0.28, color=B3_YELLOW if i == 0 else B3_BLUE, stroke_width=w_edge, stroke_opacity=0.45 + 0.55 * (l1_visits[i] / 780.0)))
            nc = Circle(radius=0.28, fill_color=BG_COLOR, fill_opacity=1, stroke_color=B3_BLUE, stroke_width=2.6).move_to(p1)
            nodes_1.add(VGroup(nc, Text("P2", font="Helvetica", font_size=16, color=B3_BLUE, weight="BOLD").move_to(p1)))
            lbls_1.add(Text(l1_labels[i], font="Helvetica", font_size=15, color=WHITE).next_to(nc, UP, buff=0.14))

            for j, dx in enumerate([-0.68, 0.68]):
                p2 = np.array([x + dx, -1.22, 0.0])
                edges_2.add(Line(p1 + DOWN * 0.28, p2 + UP * 0.16, color=B3_BLUE, stroke_width=1.6, stroke_opacity=0.45))
                leaves.add(Dot(p2, radius=0.11, color=B3_GREEN))
                vals = [0.42 - i * 0.06, 0.26 + j * 0.05, 0.18 + i * 0.02, 0.14]
                sv = sum(vals)
                vals = [v / sv for v in vals]
                bw = 1.05
                ox = p2[0] - bw / 2
                bar_g = VGroup()
                for pi_idx, v in enumerate(vals):
                    bar_g.add(Rectangle(width=bw * v, height=0.16, fill_color=SEAT_COLS[pi_idx], fill_opacity=0.95, stroke_width=0).move_to(np.array([ox + (bw * v) / 2, p2[1] - 0.30, 0])))
                    ox += bw * v
                leaf_bars.add(bar_g)

        speed_badge = Text("4 Threads • 1,600 Sims ≈ 10 ms", font="Helvetica", font_size=18, color=B3_GREEN).to_corner(UR, buff=0.52)

        self.play(GrowFromCenter(root_grp), FadeIn(speed_badge), run_time=0.8)
        self.play(LaggedStart(*[Create(e) for e in edges_1], lag_ratio=0.12), FadeIn(nodes_1, lbls_1), run_time=1.3)
        self.play(Create(edges_2), FadeIn(leaves), FadeIn(leaf_bars), run_time=1.2)
        self.finish_beat(d1, 3.8, 0.45)

        # --- Beat 4.2: Unpacking PUCT Symbol-by-Symbol ---
        d2 = self.start_beat(beats[1])
        puct_eq = cm_tex_parts(
            [
                (r"a^* = \arg\max_a [", WHITE),
                (r"Q_p(s,a)", B3_YELLOW),
                (r"+", WHITE),
                (r"c \cdot P(s,a)", B3_BLUE),
                (r"\frac{\sqrt{N_{\mathrm{avail}}}}{1 + N(s,a)}", B3_GREEN),
                (r"]", WHITE),
            ],
            height=0.52,
            buff=0.14,
        ).to_edge(DOWN, buff=0.36)

        q_box = SurroundingRectangle(puct_eq[1], color=B3_YELLOW, buff=0.07, stroke_width=2.2)
        u_box = SurroundingRectangle(VGroup(puct_eq[3], puct_eq[4]), color=B3_BLUE, buff=0.07, stroke_width=2.2)
        q_lbl = Text("Exploitation (Seat p's win rate)", font="Helvetica", font_size=15, color=B3_YELLOW, weight="BOLD").next_to(q_box, UP, buff=0.12)
        u_lbl = Text("Curiosity (Shrinks as visits N grow)", font="Helvetica", font_size=15, color=B3_BLUE, weight="BOLD").next_to(u_box, UP, buff=0.12)

        self.play(Write(puct_eq), run_time=2.0)
        self.play(Create(q_box), FadeIn(q_lbl), run_time=1.1)
        self.wait(2.0)
        self.play(ReplacementTransform(q_box, u_box), FadeOut(q_lbl), FadeIn(u_lbl), run_time=1.3)
        self.finish_beat(d2, 6.4, 0.45)

        # --- Beat 4.3: Live Multi-Branch Simulation Pulse & 4-Color Backprop ---
        d3 = self.start_beat(beats[2])
        self.play(FadeOut(u_box, u_lbl), run_time=0.4)

        pulse = Dot(root_pos, radius=0.12, color=B3_YELLOW)
        bar_box = SurroundingRectangle(leaf_bars[0], color=B3_YELLOW, buff=0.06, stroke_width=2.4)
        self.add(pulse)
        # Sim 1: down Buy T2-3 -> highlight 4-color leaf bar -> backprop up
        self.play(pulse.animate.move_to(edges_1[0].get_end()), run_time=0.55)
        self.play(pulse.animate.move_to(edges_2[0].get_end()), run_time=0.45)
        self.play(Create(bar_box), run_time=0.45)
        self.play(pulse.animate.set_color(B3_GREEN).move_to(root_pos), FadeOut(bar_box), run_time=0.65)
        # Sim 3: curiosity switches to Take W+R+K!
        bar_box2 = SurroundingRectangle(leaf_bars[2], color=B3_BLUE, buff=0.06, stroke_width=2.4)
        self.play(pulse.animate.set_color(B3_BLUE).move_to(edges_1[1].get_end()), run_time=0.55)
        self.play(pulse.animate.move_to(edges_2[2].get_end()), run_time=0.45)
        self.play(Create(bar_box2), run_time=0.45)
        self.play(pulse.animate.set_color(WHITE).move_to(root_pos), FadeOut(bar_box2), run_time=0.65)
        self.remove(pulse)
        self.finish_beat(d3, 4.6, 0.5)
        self.play(FadeOut(hdr, speed_badge, root_grp, edges_1, nodes_1, lbls_1, edges_2, leaves, leaf_bars, puct_eq), run_time=0.65)

    # =========================================================================
    # ACT V: REGRET-MATCHING+, DCFR & UNEXPLOITABLE MIXING
    # =========================================================================
    def act5_regret_gto(self, beats: list[dict]):
        # --- Beat 5.1: Turn-1 Near Tie ---
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART V · EQUILIBRIUM MIXING", "Regret-Matching+ & GTO Frequencies")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        box1 = RoundedRectangle(corner_radius=0.14, width=4.05, height=1.28, stroke_color=B3_YELLOW, fill_color="#111827", fill_opacity=0.9).move_to(LEFT * 3.15 + UP * 0.72)
        t1 = VGroup(
            Text("Take White + Red + Black", font="Helvetica", font_size=17, color=B3_YELLOW, weight="BOLD"),
            Text("Win EV: 26.6%  •  Pure = 100%", font="Helvetica", font_size=14, color=B3_MUTED),
        ).arrange(DOWN, buff=0.14).move_to(box1)

        box2 = RoundedRectangle(corner_radius=0.14, width=4.05, height=1.28, stroke_color=B3_BLUE, fill_color="#111827", fill_opacity=0.9).move_to(RIGHT * 3.15 + UP * 0.72)
        t2 = VGroup(
            Text("Take Blue + Red + Black", font="Helvetica", font_size=17, color=B3_BLUE, weight="BOLD"),
            Text("Win EV: 26.1%  •  Pure = 0%", font="Helvetica", font_size=14, color=B3_MUTED),
        ).arrange(DOWN, buff=0.14).move_to(box2)

        vs_lbl = Text("ΔEV = 0.5%", font="Georgia", font_size=20, color=B3_RED).move_to(UP * 0.72)
        pi = PiCreature(color=B3_BLUE, mood="confused", look_at=UP, scale_factor=0.70).move_to(DOWN * 1.45 + LEFT * 2.8)
        bub = thought_bubble("If I ALWAYS play W+R+K,\nopponents will block my Red!", pi, direction=RIGHT, color=B3_RED)

        self.play(FadeIn(box1, t1, shift=RIGHT * 0.2), FadeIn(box2, t2, shift=LEFT * 0.2), Write(vs_lbl), run_time=1.3)
        self.play(FadeIn(pi, shift=UP * 0.2), FadeIn(bub), run_time=1.1)
        self.finish_beat(d1, 2.9, 0.45)

        self.play(FadeOut(box1, t1, box2, t2, vs_lbl, pi, bub), run_time=0.55)

        # --- Beat 5.2: DCFR / RM+ Convergence Curves & Spaced Formula ---
        d2 = self.start_beat(beats[1])
        ax = Axes(
            x_range=[0, 400, 100],
            y_range=[0, 1.0, 0.25],
            x_length=6.4,
            y_length=3.45,
            axis_config={"color": B3_MUTED, "include_tip": False, "stroke_width": 2.0},
        ).move_to(LEFT * 1.8 + DOWN * 0.12)
        x_lbl = Text("DCFR Iterations (t)", font="Helvetica", font_size=15, color=B3_MUTED).next_to(ax.x_axis, DOWN, buff=0.20)
        y_lbl = Text("GTO Freq σ̄(a)", font="Helvetica", font_size=15, color=B3_MUTED).next_to(ax.y_axis, UP, buff=0.14)

        ts = np.linspace(1, 400, 120)
        c_best = 0.33 + 0.54 * (1 - np.exp(-ts / 50.0)) + 0.025 * np.sin(ts / 14.0) * np.exp(-ts / 80.0)
        c_alt = 0.33 - 0.20 * (1 - np.exp(-ts / 55.0)) - 0.02 * np.sin(ts / 14.0) * np.exp(-ts / 80.0)
        c_bad = np.clip(1.0 - c_best - c_alt, 0.0, 0.34)

        def curve_from(arr, col, width=3.2):
            pts = [ax.c2p(ts[k], arr[k]) for k in range(len(ts))]
            return VGroup(*[Line(pts[k], pts[k + 1], color=col, stroke_width=width) for k in range(len(pts) - 1)])

        g1 = curve_from(c_best, B3_YELLOW, 3.6)
        g2 = curve_from(c_alt, B3_BLUE, 2.8)
        g3 = curve_from(c_bad, B3_RED, 2.2)

        rm_left = cm_tex_parts(
            [(r"R^+(a)", B3_YELLOW), (r"\leftarrow \max(0,\; \gamma R^+(a) +", WHITE), (r"u(a) - u(\sigma)", B3_BLUE), (r")", WHITE)],
            height=0.44,
            buff=0.09,
        )
        rm_right = cm_tex(r"\sigma(a) \propto R^+(a)", color=B3_GREEN, height=0.44)
        rm_eq = VGroup(rm_left, rm_right).arrange(RIGHT, buff=0.52).to_edge(DOWN, buff=0.34)
        if rm_eq.width > 11.6:
            rm_eq.scale_to_fit_width(11.6)

        self.play(Create(ax), FadeIn(x_lbl, y_lbl), Write(rm_eq), run_time=1.6)
        self.play(Create(g1), Create(g2), Create(g3), run_time=3.6, rate_func=rate_functions.smooth)
        self.finish_beat(d2, 5.2, 0.45)

        # --- Beat 5.3: QRE Pruning & Final Converged GTO Mix (87% / 13% / 0%, ε=0.07%) ---
        d3 = self.start_beat(beats[2])
        eq_box = RoundedRectangle(corner_radius=0.14, width=3.95, height=3.30, stroke_color=B3_YELLOW, stroke_width=2.0, fill_color="#111827", fill_opacity=0.90).move_to(RIGHT * 4.15 + DOWN * 0.08)
        eq_title = Text("Converged GTO Mix", font="Helvetica", font_size=18, color=B3_YELLOW, weight="BOLD").next_to(eq_box.get_top(), DOWN, buff=0.22)
        rows = VGroup(
            Text("White + Red + Black   87.0%", font="Helvetica", font_size=15, color=B3_YELLOW),
            Text("Blue + Red + Black    13.0%", font="Helvetica", font_size=15, color=B3_BLUE),
            Text("Reserve Tier 3         0.0%", font="Helvetica", font_size=15, color=B3_RED),
            Text("(>2.5% EV loss pruned!)", font="Helvetica", font_size=13, color=B3_MUTED),
        ).arrange(DOWN, buff=0.22, aligned_edge=LEFT).next_to(eq_title, DOWN, buff=0.26)

        eps_val = ValueTracker(3.50)
        eps_mob = always_redraw(
            lambda: Text(f"ε-Nash Gap: {eps_val.get_value():.2f}%", font="Helvetica", font_size=18, color=B3_GREEN, weight="BOLD").next_to(eq_box.get_bottom(), UP, buff=0.24)
        )

        self.play(FadeIn(eq_box, eq_title, rows, eps_mob), eps_val.animate.set_value(0.07), run_time=2.6, rate_func=rate_functions.smooth)
        self.play(Indicate(eps_mob, color=B3_YELLOW), run_time=1.0)
        self.finish_beat(d3, 3.6, 0.5)
        self.play(FadeOut(hdr, ax, x_lbl, y_lbl, g1, g2, g3, eq_box, eq_title, rows, eps_mob, rm_eq), run_time=0.65)

    # =========================================================================
    # ACT VI: EXACT 15-VP MAX^N ENDGAME PRUNING
    # =========================================================================
    def act6_exact_endgame(self, beats: list[dict]):
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART VI · EXACT ENDGAMES", "15-VP Maxⁿ & Shallow Pruning")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        trig_badge = Text("Engages at ≥ 13 VP or Final Round", font="Helvetica", font_size=17, color=B3_YELLOW).to_corner(UR, buff=0.52)
        root_p = np.array([0.0, 1.75, 0.0])
        root_m = VGroup(
            Circle(radius=0.38, fill_color=BG_COLOR, fill_opacity=1, stroke_color=B3_YELLOW, stroke_width=3),
            Text("Maxⁿ", font="Georgia", font_size=19, color=B3_YELLOW, weight="BOLD"),
        ).move_to(root_p)

        br_specs = [
            (-4.2, "Buy T3-1 (15 VP, 8c)", "1.00 FORCED WIN!", B3_GREEN, True),
            (-1.4, "Buy T2-4 (14 VP)", "PRUNED", B3_RED, False),
            (1.4, "Reserve T3-2", "PRUNED", B3_RED, False),
            (4.2, "Take Gems", "PRUNED", B3_RED, False),
        ]
        br_edges, br_cards, pruned_marks = VGroup(), VGroup(), VGroup()
        for bx, act_txt, res_txt, col, is_win in br_specs:
            bp = np.array([bx, -0.35, 0.0])
            e = Line(root_p + DOWN * 0.38, bp + UP * 0.55, color=B3_BLUE, stroke_width=2.4)
            br_edges.add(e)
            box = RoundedRectangle(corner_radius=0.12, width=2.42, height=1.12, stroke_color=B3_BLUE, stroke_width=2.2, fill_color="#111827", fill_opacity=0.92).move_to(bp)
            at = Text(act_txt, font="Helvetica", font_size=14, color=WHITE, weight="BOLD").move_to(bp + UP * 0.22)
            rt = Text(res_txt, font="Helvetica", font_size=14, color=col, weight="BOLD").move_to(bp + DOWN * 0.22)
            br_cards.add(VGroup(box, at, rt))
            if not is_win:
                mid = e.get_center()
                pruned_marks.add(VGroup(Line(mid + UL * 0.22, mid - UL * 0.22, color=B3_RED, stroke_width=4), Line(mid + UR * 0.22, mid - UR * 0.22, color=B3_RED, stroke_width=4)))

        eg_eq = cm_tex_parts(
            [(r"\sum_{i=1}^{4} u_i = 1", B3_BLUE), (r"\Longrightarrow", WHITE), (r"u_p(a) = 1.0\;\mathrm{prunes\;siblings}", B3_GREEN)],
            height=0.46,
        ).to_edge(DOWN, buff=0.42)

        self.play(GrowFromCenter(root_m), FadeIn(trig_badge), Create(br_edges), *[FadeIn(c[0], c[1]) for c in br_cards], Write(eg_eq), run_time=1.8)
        self.finish_beat(d1, 2.3, 0.45)

        # --- Beat 6.2: Forced Win Illuminates Green & Slashes Siblings ---
        d2 = self.start_beat(beats[1])
        self.play(
            br_edges[0].animate.set_color(B3_GREEN).set_stroke(width=5.2),
            br_cards[0][0].animate.set_stroke(B3_GREEN, width=3.5),
            FadeIn(br_cards[0][2]),
            run_time=1.1,
        )
        self.play(
            *[br_edges[k].animate.set_color(B3_RED).set_stroke(opacity=0.35) for k in range(1, 4)],
            *[br_cards[k][0].animate.set_stroke(B3_RED, opacity=0.45) for k in range(1, 4)],
            *[FadeIn(br_cards[k][2]) for k in range(1, 4)],
            Create(pruned_marks),
            run_time=1.4,
        )
        self.finish_beat(d2, 2.5, 0.5)
        self.play(FadeOut(hdr, trig_badge, root_m, br_edges, br_cards, pruned_marks, eg_eq), run_time=0.65)

    # =========================================================================
    # ACT VII: PYTORCH NEURAL NET FROM ZERO, SELF-PLAY & CLOSING
    # =========================================================================
    def act7_neural_outro(self, beats: list[dict]):
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART VII · NEURAL SELF-PLAY", "PyTorch Residual Net & Closing the Loop")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        col_xs = [-4.6, -2.0, 0.5]
        col_names = ["Seat-Rotated\nBase Board", "ResBlock 1\nReLU(x+F(x))", "ResBlock 2\nReLU(x+F(x))"]
        col_cols = [B3_BLUE, B3_PURPLE, B3_PURPLE]
        layer_dots, layer_lbls = [], VGroup()
        for lx, lname, lcol in zip(col_xs, col_names, col_cols):
            dots = VGroup(*[Dot(np.array([lx, 1.35 - i * 0.54, 0]), radius=0.10, color=lcol) for i in range(6)])
            layer_dots.append(dots)
            layer_lbls.add(Text(lname, font="Helvetica", font_size=14, color=WHITE).next_to(dots, DOWN, buff=0.25))

        synapses = VGroup()
        for l in range(2):
            for da in layer_dots[l]:
                for db in layer_dots[l + 1]:
                    synapses.add(Line(da.get_center(), db.get_center(), color=B3_PURPLE, stroke_width=0.9, stroke_opacity=0.22))

        res_eq = cm_tex_parts(
            [(r"y = \mathrm{ReLU}(", WHITE), (r"x", B3_BLUE), (r"+", WHITE), (r"F(x)", B3_PURPLE), (r")", WHITE)],
            height=0.46,
        ).to_edge(DOWN, buff=0.42)

        self.play(LaggedStart(*[FadeIn(d) for d in layer_dots], lag_ratio=0.18), FadeIn(layer_lbls), Create(synapses), Write(res_eq), run_time=2.2)
        self.finish_beat(d1, 2.7, 0.45)

        # --- Beat 7.2: 3 Heads + Multi-Task Loss + Forward Pass ---
        d2 = self.start_beat(beats[1])
        head_specs = [(1.35, "Policy Head (Legal Moves)", B3_YELLOW), (0.0, "4p Value [P1..P4]", B3_GREEN), (-1.35, "Deep CFR Regrets", B3_RED)]
        heads, head_edges = VGroup(), VGroup()
        for hy, hname, hcol in head_specs:
            hb = RoundedRectangle(corner_radius=0.12, width=3.35, height=0.78, stroke_color=hcol, stroke_width=2.4, fill_color="#111827", fill_opacity=0.92).move_to(np.array([4.15, hy, 0]))
            heads.add(VGroup(hb, Text(hname, font="Helvetica", font_size=16, color=hcol, weight="BOLD").move_to(hb)))
            for da in layer_dots[-1]:
                head_edges.add(Line(da.get_center(), hb.get_left(), color=hcol, stroke_width=1.0, stroke_opacity=0.25))

        loss_eq = cm_tex_parts(
            [
                (r"\mathcal{L} =", WHITE),
                (r"\mathrm{CE}(\pi, \hat{p})", B3_YELLOW),
                (r"+ 1.5\,\mathrm{CE}(z_4, \hat{v})", B3_GREEN),
                (r"+ 0.5\,\mathrm{L1}(r_{\mathrm{CFR}}, \hat{r})", B3_RED),
            ],
            height=0.45,
            buff=0.11,
        ).to_edge(DOWN, buff=0.40)
        rot_badge = Text("Seat-Rotated (4× Efficiency) • Zero-FFI JSON", font="Helvetica", font_size=15, color=B3_BLUE).to_corner(UR, buff=0.52)

        self.play(Create(head_edges), LaggedStart(*[FadeIn(h, shift=RIGHT * 0.25) for h in heads], lag_ratio=0.18), ReplacementTransform(res_eq, loss_eq), FadeIn(rot_badge), run_time=1.8)

        orbs = VGroup(*[Dot(layer_dots[0][i].get_center(), radius=0.09, color=B3_YELLOW) for i in [1, 3, 4]])
        self.add(orbs)
        self.play(*[orbs[k].animate.move_to(layer_dots[1][k + 1].get_center()) for k in range(3)], run_time=0.6)
        self.play(*[orbs[k].animate.move_to(layer_dots[2][k + 1].get_center()) for k in range(3)], run_time=0.6)
        self.play(*[orbs[k].animate.move_to(heads[k].get_left()) for k in range(3)], run_time=0.6)
        self.play(FadeOut(orbs), *[Indicate(h, scale_factor=1.05) for h in heads], run_time=0.9)
        self.finish_beat(d2, 4.5, 0.5)

        # --- Beat 7.3: Closing Title Card ---
        d3 = self.start_beat(beats[2])
        self.play(FadeOut(hdr, rot_badge, *layer_dots, layer_lbls, synapses, head_edges, heads, loss_eq), run_time=0.75)

        pillars = VGroup(
            Text("Information Sets", font="Helvetica", font_size=20, color=B3_BLUE, weight="BOLD"),
            Text("4-Color IS-MCTS", font="Helvetica", font_size=20, color=B3_YELLOW, weight="BOLD"),
            Text("4p DCFR Mixing", font="Helvetica", font_size=20, color=B3_RED, weight="BOLD"),
            Text("Exact Maxⁿ", font="Helvetica", font_size=20, color=B3_GREEN, weight="BOLD"),
            Text("Neural Self-Play", font="Helvetica", font_size=20, color=B3_PURPLE, weight="BOLD"),
        ).arrange(RIGHT, buff=0.40).shift(UP * 1.45)
        if pillars.width > 12.4:
            pillars.scale_to_fit_width(12.4)

        diamond = Polygon(UP * 0.55, RIGHT * 0.42, DOWN * 0.55, LEFT * 0.42, fill_color=B3_YELLOW, fill_opacity=0.92, stroke_color=WHITE, stroke_width=2.5).shift(UP * 0.08)
        end_title = Text("4-Player Base Splendor GTO Solver", font="Georgia", font_size=42, color=WHITE).next_to(diamond, DOWN, buff=0.35)
        end_sub = Text("Classic 90 Cards • 10 Nobles • 15-VP Race • Real-Time Equilibrium Coach", font="Helvetica", font_size=19, color=B3_MUTED).next_to(end_title, DOWN, buff=0.22)
        pi_win = PiCreature(color=B3_BLUE, mood="hooray", look_at=UP + LEFT, scale_factor=0.72).to_corner(DOWN + RIGHT, buff=0.6)

        self.play(LaggedStart(*[FadeIn(p, shift=DOWN * 0.2) for p in pillars], lag_ratio=0.14), run_time=1.3)
        self.play(ReplacementTransform(pillars, diamond), Write(end_title), FadeIn(end_sub, shift=UP * 0.15), FadeIn(pi_win, shift=UP * 0.25), run_time=1.8)
        self.finish_beat(d3, 3.85, 1.4)
        self.play(FadeOut(diamond, end_title, end_sub, pi_win, self.grid), run_time=1.1)
