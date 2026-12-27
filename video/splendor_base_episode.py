"""
How a 4-Player Base Splendor GTO Solver Thinks — Every Basic Explained (v2)
A crystal-clear, intuition-first 3Blue1Brown-style Manim episode (1080p 60fps)
covering ONLY classic 4-player Base Splendor from first principles.

Every unit ("eval points"), formula (VP sprint, early->late bonus cards, Noble
proximity, gem cap), benchmark (1-vs-3 Greedy Checklist Bot Arena), Softmax
odds-doubling calculation, and mathematical symbol is explicitly defined in
plain English before it is used.

Render at 1080p60:
    .venv/bin/manim -qh --fps 60 --disable_caching splendor_base_episode.py BaseSplendorEpisode
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import numpy as np
from manim import (
    Arrow,
    Axes,
    Circle,
    Create,
    CurvedArrow,
    DashedLine,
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
MANIFEST_PATH = ROOT_DIR / "audio_base_v2" / "manifest.json"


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
            ("3", "Part III · Eval Points, Arena & Softmax", self.act3_eval_softmax, manifest["scenes"]["s3"]["beats"]),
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
        (ROOT_DIR / "audio_base_v2" / "chapters.json").write_text(
            json.dumps({"total": total_t, "chapters": chapter_marks}, indent=2)
        )

    def start_beat(self, beat: dict) -> float:
        self.add_sound(beat["wav"])
        return float(beat["duration"])

    def finish_beat(self, beat_dur: float, spent: float, extra_pause: float = 0.55) -> None:
        rem = beat_dur - spent + extra_pause
        if rem > 0.05:
            self.wait(rem)

    def section_banner(self, kicker_str: str, title_str: str) -> VGroup:
        kicker = Text(kicker_str, font="Helvetica", font_size=18, color=B3_BLUE, weight="BOLD")
        ttl = Text(title_str, font="Georgia", font_size=32, color=WHITE)
        hdr = VGroup(kicker, ttl).arrange(DOWN, buff=0.09, aligned_edge=LEFT)
        hdr.to_corner(UL, buff=0.42)
        return hdr

    # =========================================================================
    # ACT 0: WELCOME & CLASSIC 4-PLAYER BASE SPLENDOR BASICS
    # =========================================================================
    def act0_base_rules(self, beats: list[dict]):
        # --- Beat 0.1: Title & Hook ---
        d1 = self.start_beat(beats[0])
        title = Text("How a 4-Player Base Splendor GTO Solver Thinks", font="Georgia", font_size=36, color=WHITE)
        title.to_edge(UP, buff=0.50)
        underline = Line(title.get_left(), title.get_right(), color=B3_YELLOW, stroke_width=2.5).next_to(title, DOWN, buff=0.12)

        c1 = card_img("dev/0.jpg", height=2.15, border_color=B3_GREEN).shift(LEFT * 4.65 + UP * 0.22)
        c2 = card_img("dev/53.jpg", height=2.15, border_color=B3_BLUE).shift(LEFT * 2.65 + UP * 0.22)
        c3 = card_img("dev/85.jpg", height=2.15, border_color=B3_YELLOW).shift(LEFT * 0.65 + UP * 0.22)
        c4 = card_img("nobles/0.jpg", height=1.68, border_color=B3_PINK).shift(RIGHT * 1.35 + UP * 0.22)

        lbls = VGroup(
            Text("Tier 1 (40)", font="Helvetica", font_size=16, color=B3_GREEN).next_to(c1, DOWN, buff=0.22),
            Text("Tier 2 (30)", font="Helvetica", font_size=16, color=B3_BLUE).next_to(c2, DOWN, buff=0.22),
            Text("Tier 3 (20)", font="Helvetica", font_size=16, color=B3_YELLOW).next_to(c3, DOWN, buff=0.22),
            Text("5 Nobles (+3 VP)", font="Helvetica", font_size=16, color=B3_PINK).next_to(c4, DOWN, buff=0.22),
        )

        pi = PiCreature(color=B3_BLUE, mood="thinking", look_at=UP + LEFT, scale_factor=0.66)
        pi.to_corner(DOWN + RIGHT, buff=0.50)
        bub = thought_bubble("Every concept\nfrom scratch!", pi, direction=UP + LEFT, color=B3_YELLOW)

        self.play(Write(title), Create(underline), run_time=1.4)
        self.play(
            LaggedStart(FadeIn(c1, shift=UP * 0.25), FadeIn(c2, shift=UP * 0.25), FadeIn(c3, shift=UP * 0.25), FadeIn(c4, shift=UP * 0.25), lag_ratio=0.15),
            run_time=1.6,
        )
        self.play(FadeIn(lbls), FadeIn(pi, shift=UP * 0.2), FadeIn(bub), run_time=1.2)
        self.finish_beat(d1, 4.2, 0.50)
        self.play(FadeOut(title, underline, c1, c2, c3, c4, lbls, bub), run_time=0.6)

        # --- Beat 0.2: Bank & 12-Card Market Anatomy ---
        d2 = self.start_beat(beats[1])
        hdr = self.section_banner("PART 0 · THE BASICS", "Classic 4-Player Base Splendor")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        tok_specs = [("white", "×7", WHITE), ("blue", "×7", B3_BLUE), ("green", "×7", B3_GREEN), ("red", "×7", B3_RED), ("black", "×7", B3_MUTED), ("gold", "×5 Wild", B3_YELLOW)]
        tok_row = Group()
        for i, (tname, cnt_s, col) in enumerate(tok_specs):
            tk = token_img(tname, height=0.72, border_color=col)
            lb = Text(cnt_s, font="Helvetica", font_size=15, color=col, weight="BOLD").next_to(tk, DOWN, buff=0.12)
            g = Group(tk, lb).move_to(np.array([-4.5 + i * 1.48, 1.55, 0]))
            tok_row.add(g)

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

        sample_c = card_img("dev/85.jpg", height=2.55, border_color=B3_YELLOW).move_to(RIGHT * 2.8 + DOWN * 0.95)
        vp_tag = Text("5 VP (Race to 15!)", font="Helvetica", font_size=15, color=B3_YELLOW, weight="BOLD").next_to(sample_c, UP, buff=0.16)
        bon_tag = Text("+1 Permanent Discount", font="Helvetica", font_size=14, color=B3_GREEN, weight="BOLD").next_to(sample_c, DOWN, buff=0.16)

        self.play(LaggedStart(*[FadeIn(t, shift=DOWN * 0.15) for t in tok_row], lag_ratio=0.1), run_time=1.3)
        self.play(Create(market_box), FadeIn(mkt_title), FadeIn(mini_grid), run_time=1.3)
        self.play(FadeIn(sample_c, shift=LEFT * 0.2), FadeIn(vp_tag, bon_tag), run_time=1.1)
        self.finish_beat(d2, 4.2, 0.50)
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
        self.finish_beat(d3, 5.5, 0.55)
        self.play(FadeOut(hdr, act_boxes, win_bar, win_txt), run_time=0.65)
        self.pi_persistent = pi

    # =========================================================================
    # ACT I: WHY 2-PLAYER MINIMAX BREAKS AT FOUR PLAYERS + LABELED GTO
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
        sub_2p = Text("2-Player Zero-Sum Tug-of-War  •  Hurting Opponent = Helping Yourself", font="Helvetica", font_size=17, color=B3_MUTED).next_to(eq_2p, DOWN, buff=0.28)

        self.play(Create(line_2p), GrowFromCenter(p1_dot), GrowFromCenter(p2_dot), FadeIn(p1_lbl, p2_lbl), run_time=1.0)
        self.play(FadeIn(state_dot, tug_ring), Write(eq_2p), FadeIn(sub_2p), run_time=1.1)
        self.play(tug.animate.set_value(0.26), run_time=1.2, rate_func=rate_functions.smooth)
        self.play(tug.animate.set_value(0.74), run_time=1.3, rate_func=rate_functions.smooth)
        self.play(tug.animate.set_value(0.50), run_time=0.9, rate_func=rate_functions.smooth)
        self.finish_beat(d1, 6.0, 0.50)

        # --- Beat 1.2: 3D Tetrahedron Simplex ---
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
        self.finish_beat(d2, 5.45, 0.50)

        # --- Beat 1.3: The Kingmaking Paradox ---
        d3 = self.start_beat(beats[2])
        pi_conf = PiCreature(color=B3_BLUE, mood="confused", look_at=UP + LEFT, scale_factor=0.66).move_to(pi.get_center())
        king_box = RoundedRectangle(corner_radius=0.12, width=3.95, height=1.70, stroke_color=B3_GREEN, stroke_width=2.0, fill_color="#0D1916", fill_opacity=0.92).move_to(RIGHT * 4.2 + UP * 0.7)
        king_txt = VGroup(
            Text("Kingmaking Paradox", font="Helvetica", font_size=17, color=B3_GREEN, weight="BOLD"),
            Text("P1 spends a turn blocking P2:\n• P2 drops 46% → 16%\n• P1 dips 24% → 22%\n• P3 surges to 49%!", font="Helvetica", font_size=14, color=WHITE),
        ).arrange(DOWN, buff=0.14, aligned_edge=LEFT).move_to(king_box)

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
        self.finish_beat(d3, 5.8, 0.50)

        # --- Beat 1.4: Rock-Paper-Scissors & Fully Labeled ε-Nash Equation ---
        d4 = self.start_beat(beats[3])
        self.play(FadeOut(tet_mob, eq_4p, king_box, king_txt), run_time=0.55)

        rps_card = RoundedRectangle(corner_radius=0.14, width=9.8, height=1.50, stroke_color=B3_YELLOW, stroke_width=2.0, fill_color="#111827", fill_opacity=0.92).move_to(UP * 1.15 + LEFT * 0.4)
        rps_t = VGroup(
            Text("What Does GTO Mean at a 4-Player Table?", font="Georgia", font_size=22, color=B3_YELLOW),
            Text("Just like Rock-Paper-Scissors, playing predictably lets 3 opponents choke your colors.\nAn ε-Nash Equilibrium mixes close moves so NO seat can gain > ε by switching alone.", font="Helvetica", font_size=15, color=WHITE),
        ).arrange(DOWN, buff=0.16).move_to(rps_card)

        nash_eq = cm_tex_parts(
            [
                (r"\max_a u_p(a, \sigma_{-p})", B3_YELLOW),
                (r"-", WHITE),
                (r"u_p(\sigma_p, \sigma_{-p})", B3_BLUE),
                (r"\leq \varepsilon", B3_GREEN),
            ],
            height=0.50,
            buff=0.14,
        ).move_to(DOWN * 0.65 + LEFT * 0.4)

        leg_box = RoundedRectangle(corner_radius=0.10, width=9.8, height=1.18, stroke_color=B3_BLUE, stroke_width=1.6, fill_color="#0D1524", fill_opacity=0.90).move_to(DOWN * 2.25 + LEFT * 0.4)
        leg_txt = VGroup(
            Text("Symbol Key:", font="Helvetica", font_size=14, color=B3_BLUE, weight="BOLD"),
            Text("u(p) = seat p's win chance    •    σ(p) = your mixed strategy    •    σ(−p) = the other 3 seats", font="Helvetica", font_size=14, color=WHITE),
            Text("ε = max extra win % any seat could gain by switching alone  (our solver hits ε < 0.1%)", font="Helvetica", font_size=14, color=B3_GREEN),
        ).arrange(DOWN, buff=0.12, aligned_edge=LEFT).move_to(leg_box)

        self.play(FadeIn(rps_card, rps_t, shift=UP * 0.2), run_time=1.3)
        self.play(Write(nash_eq), run_time=1.6)
        self.play(FadeIn(leg_box, leg_txt, shift=UP * 0.15), run_time=1.2)
        self.finish_beat(d4, 4.65, 0.55)
        self.play(FadeOut(hdr, rps_card, rps_t, nash_eq, leg_box, leg_txt, pi_conf), run_time=0.65)

    # =========================================================================
    # ACT II: HIDDEN DECKS, INFORMATION SETS & DETERMINIZATION (BASE ONLY!)
    # =========================================================================
    def act2_hidden_worlds(self, beats: list[dict]):
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART II · IMPERFECT INFORMATION", "Hidden Decks & Information Sets")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        pub_box = RoundedRectangle(corner_radius=0.16, width=4.2, height=4.35, stroke_color=B3_GREEN, stroke_width=2.4, fill_color="#0D1921", fill_opacity=0.78).shift(LEFT * 4.15 + DOWN * 0.2)
        pub_lbl = Text("12-Card Public Market", font="Helvetica", font_size=18, color=B3_GREEN, weight="BOLD").next_to(pub_box.get_top(), DOWN, buff=0.18)

        pub_cards = Group()
        for i, path in enumerate(["dev/75.jpg", "dev/78.jpg", "dev/50.jpg", "dev/53.jpg", "dev/0.jpg", "dev/3.jpg"]):
            r, c = i // 2, i % 2
            cm = card_img(path, height=1.10, border_color=B3_GREEN)
            cm.move_to(pub_box.get_center() + np.array([(c - 0.5) * 1.45, (1 - r) * 1.24 - 0.2, 0]))
            pub_cards.add(cm)

        info_cloud = DashedVMobject(Circle(radius=1.55, stroke_color=B3_BLUE, stroke_width=2.8), num_dashes=26).shift(LEFT * 0.15 + DOWN * 0.2)
        info_fill = Circle(radius=1.53, fill_color=B3_BLUE, fill_opacity=0.10, stroke_width=0).move_to(info_cloud)
        info_tex = cm_tex(r"I_p", color=B3_BLUE, height=0.56).move_to(info_cloud.get_top() + DOWN * 0.44)

        deck_t3 = card_img("backs/tier3.jpg", height=1.18, border_color=B3_BLUE).move_to(info_cloud.get_center() + LEFT * 0.52 + DOWN * 0.24)
        deck_t2 = card_img("backs/tier2.jpg", height=1.18, border_color=B3_YELLOW).move_to(info_cloud.get_center() + RIGHT * 0.52 + DOWN * 0.24)
        lock_lbl = Text("All hidden shuffles that\nlook identical to you", font="Helvetica", font_size=14, color=B3_MUTED).next_to(info_cloud, DOWN, buff=0.18)

        self.play(Create(pub_box), FadeIn(pub_lbl), FadeIn(pub_cards), run_time=1.3)
        self.play(Create(info_cloud), FadeIn(info_fill), Write(info_tex), FadeIn(deck_t3, deck_t2, lock_lbl), run_time=1.4)
        self.finish_beat(d1, 3.2, 0.50)

        # --- Beat 2.2: Determinize into 3 Consistent Base Parallel Worlds ---
        d2 = self.start_beat(beats[1])
        worlds_grp = Group()
        arrows = VGroup()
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
        ).to_edge(DOWN, buff=0.34).shift(LEFT * 2.25)
        sf_tag = Text("One Shared Tree → Works Across ALL Plausible Shuffles", font="Helvetica", font_size=15, color=B3_GREEN, weight="BOLD").to_edge(DOWN, buff=0.40).shift(RIGHT * 2.55)

        self.play(LaggedStart(*[Create(a) for a in arrows], lag_ratio=0.2), run_time=1.3)
        self.play(LaggedStart(*[FadeIn(w, shift=RIGHT * 0.25) for w in worlds_grp], lag_ratio=0.22), run_time=1.7)
        self.play(Write(eq_det), FadeIn(sf_tag), run_time=1.2)
        self.play(Indicate(info_tex, color=B3_YELLOW), Indicate(worlds_grp[0][0], color=B3_YELLOW), run_time=1.2)
        self.finish_beat(d2, 5.4, 0.55)
        self.play(FadeOut(hdr, pub_box, pub_lbl, pub_cards, info_cloud, info_fill, info_tex, deck_t3, deck_t2, lock_lbl, arrows, worlds_grp, eq_det, sf_tag), run_time=0.65)

    # =========================================================================
    # ACT III: EVAL POINTS (UNITS), EXACT WEIGHTS, 1v3 ARENA & SOFTMAX!
    # =========================================================================
    def act3_eval_softmax(self, beats: list[dict]):
        hdr = self.section_banner("PART III · BOARD EVALUATION", "Eval Points, Arena Testing & Softmax")

        # --- Beat 3.1: Defining "Eval Points" (Chess Analogy) + Gem-Hoarding Bug ---
        d1 = self.start_beat(beats[0])
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        left_box = RoundedRectangle(corner_radius=0.14, width=5.75, height=3.65, stroke_color=B3_BLUE, stroke_width=2.2, fill_color="#0D1626", fill_opacity=0.92).move_to(LEFT * 3.15 + DOWN * 0.15)
        left_content = VGroup(
            Text("What Is an \"Eval Point\" (S)?", font="Georgia", font_size=21, color=B3_BLUE),
            Text("Just like Chess piece values:\n  Pawn = 1   •   Knight = 3   •   Queen = 9", font="Helvetica", font_size=15, color=B3_YELLOW, line_spacing=1.3),
            Text("• NOT a win percentage!", font="Helvetica", font_size=16, color=WHITE, weight="BOLD"),
            Text("• One shared strength ruler so we can\n  add VP, permanent cards, Nobles, and\n  temporary gems on a single scale.", font="Helvetica", font_size=14, color=B3_MUTED, line_spacing=1.28),
        ).arrange(DOWN, buff=0.22, aligned_edge=LEFT).move_to(left_box)

        right_box = RoundedRectangle(corner_radius=0.14, width=5.75, height=3.65, stroke_color=B3_RED, stroke_width=2.2, fill_color="#1D0E14", fill_opacity=0.92).move_to(RIGHT * 3.15 + DOWN * 0.15)
        right_content = VGroup(
            Text("Bug #1: The Gem-Hoarding Trap", font="Georgia", font_size=21, color=B3_RED),
            Text("Old prototype priced 1 gem = 0.62 eval pts.", font="Helvetica", font_size=15, color=WHITE),
            Text("Spending 4 gems (−2.48 eval pts) to buy\na 0-VP discount card LOWERED S(p)!", font="Helvetica", font_size=15, color=B3_YELLOW, line_spacing=1.3),
            Text("Result: the bot hoarded 10 gem chips,\nrefused to buy cards, and lost 0–12.", font="Helvetica", font_size=14, color=B3_MUTED, line_spacing=1.28),
        ).arrange(DOWN, buff=0.22, aligned_edge=LEFT).move_to(right_box)

        self.play(FadeIn(left_box, left_content, shift=UP * 0.2), run_time=1.8)
        w1 = max(2.0, d1 * 0.52 - 2.3)
        self.wait(w1)
        self.play(FadeIn(right_box, right_content, shift=UP * 0.2), run_time=1.8)
        self.finish_beat(d1, 2.3 + w1 + 1.8, 0.55)
        self.play(FadeOut(left_box, left_content, right_box, right_content), run_time=0.55)

        # --- Beat 3.2: Every Exact Formula & Weight Explicitly Defined ---
        d2 = self.start_beat(beats[1])
        unit_banner = Text("Units: Internal Eval Points S(p) — Every Term & Formula Defined", font="Helvetica", font_size=16, color=B3_YELLOW, weight="BOLD").move_to(UP * 2.15)

        formula_rows = [
            ("1. Victory Points (VP)", "4.4 × VP   +   0.9 × (VP − 9)²  [if VP ≥ 10]", "Squared late-game sprint: 13→14 VP almost ends the game!", B3_YELLOW),
            ("2. Permanent Discount Card", "2.65 − 0.85 × (round / 22)", "Worth 2.65 early (20 turns of savings) → fades to 1.80 late", B3_GREEN),
            ("3. Closest Noble (1–3 away)", "(4 − missing bonus cards) × 1.35", "3 away: +1.35   •   2 away: +2.70   •   1 away: +4.05 max", B3_PINK),
            ("4. Temporary Gem Chip", "0.34 each (chips 1–6)   →   0.18 (chips 7–10)", "Diminishing returns near 10-cap → spend gems on cards!", B3_BLUE),
        ]
        row_cards = VGroup()
        for i, (ttl, form_s, why_s, col) in enumerate(formula_rows):
            y = 1.15 - i * 1.16
            bg = RoundedRectangle(corner_radius=0.10, width=12.4, height=0.98, stroke_color=col, stroke_width=2.0, fill_color="#111827", fill_opacity=0.92).move_to(np.array([0.0, y, 0.0]))
            t_lbl = Text(ttl, font="Helvetica", font_size=16, color=col, weight="BOLD").move_to(bg.get_left() + RIGHT * 0.22 + UP * 0.20, aligned_edge=LEFT)
            f_lbl = Text(form_s, font="Helvetica", font_size=16, color=WHITE, weight="BOLD").move_to(bg.get_left() + RIGHT * 4.55 + UP * 0.20, aligned_edge=LEFT)
            w_lbl = Text(why_s, font="Helvetica", font_size=13.5, color=B3_MUTED).move_to(bg.get_left() + RIGHT * 0.22 + DOWN * 0.22, aligned_edge=LEFT)
            row_cards.add(VGroup(bg, t_lbl, f_lbl, w_lbl))

        self.play(FadeIn(unit_banner), run_time=0.6)
        self.play(FadeIn(row_cards[0], shift=RIGHT * 0.25), run_time=1.0)
        g1 = max(2.0, d2 * 0.27 - 1.6)
        self.wait(g1)
        self.play(FadeIn(row_cards[1], shift=RIGHT * 0.25), run_time=1.0)
        g2 = max(2.0, d2 * 0.23 - 1.0)
        self.wait(g2)
        self.play(FadeIn(row_cards[2], shift=RIGHT * 0.25), run_time=1.0)
        g3 = max(2.0, d2 * 0.24 - 1.0)
        self.wait(g3)
        self.play(FadeIn(row_cards[3], shift=RIGHT * 0.25), run_time=1.0)
        self.finish_beat(d2, 4.6 + g1 + g2 + g3, 0.55)
        self.play(FadeOut(unit_banner, row_cards), run_time=0.55)

        # --- Beat 3.3: Defining the 1-vs-3 Arena Benchmark & Greedy Bot ---
        d3 = self.start_beat(beats[2])
        # Left side: 4-seat Arena Table diagram + Greedy Bot definition
        tbl_box = RoundedRectangle(corner_radius=0.14, width=6.1, height=4.45, stroke_color=B3_BLUE, stroke_width=2.0, fill_color="#0D1524", fill_opacity=0.90).move_to(LEFT * 3.15 + DOWN * 0.25)
        tbl_title = Text("How We Measure Win Rate: 12-Game 4p Arena", font="Helvetica", font_size=16, color=B3_BLUE, weight="BOLD").next_to(tbl_box.get_top(), DOWN, buff=0.20)

        # 4 seats around a mini tabletop circle
        tbl_center = tbl_box.get_center() + UP * 0.72
        table_ring = Circle(radius=0.58, stroke_color=B3_MUTED, stroke_width=1.8, fill_color="#162135", fill_opacity=0.8).move_to(tbl_center)
        tbl_mid_t = Text("12 Games\nRotates\nP1 → P4", font="Helvetica", font_size=10.5, color=WHITE).move_to(tbl_center)

        seat_specs = [
            (UP * 0.86, "Hybrid Solver", B3_YELLOW),
            (RIGHT * 1.56, "Greedy Bot", B3_MUTED),
            (DOWN * 0.86, "Greedy Bot", B3_MUTED),
            (LEFT * 1.56, "Greedy Bot", B3_MUTED),
        ]
        seats_g = VGroup(table_ring, tbl_mid_t)
        for off, slbl, scol in seat_specs:
            pill = RoundedRectangle(corner_radius=0.10, width=1.60, height=0.38, stroke_color=scol, stroke_width=2.0, fill_color="#111827", fill_opacity=0.95).move_to(tbl_center + off)
            st = Text(slbl, font="Helvetica", font_size=12.5, color=scol, weight="BOLD").move_to(pill)
            seats_g.add(pill, st)

        greedy_def = RoundedRectangle(corner_radius=0.10, width=5.65, height=1.52, stroke_color=B3_MUTED, stroke_width=1.5, fill_color="#111827", fill_opacity=0.92).move_to(tbl_box.get_bottom() + UP * 0.90)
        greedy_txt = VGroup(
            Text("What Is the \"Greedy Checklist Bot\"?", font="Helvetica", font_size=13.5, color=WHITE, weight="BOLD"),
            Text("• Zero look-ahead (no tree search).\n• Scores every legal move with a 1-turn checklist:\n  Buy VP cards → Take needed gems → Block 2+ VP cards.\n• Blindly picks the single highest-scoring move.", font="Helvetica", font_size=11.8, color=B3_MUTED, line_spacing=1.22),
        ).arrange(DOWN, buff=0.10, aligned_edge=LEFT).move_to(greedy_def)

        # Right side: Clean 12-game Win Rate Comparison Bar Chart with 25% Parity Line
        res_box = RoundedRectangle(corner_radius=0.14, width=5.9, height=4.45, stroke_color=B3_GREEN, stroke_width=2.0, fill_color="#0D1814", fill_opacity=0.90).move_to(RIGHT * 3.25 + DOWN * 0.25)
        res_title = Text("Arena Results (vs. 3 Greedy Bots)", font="Helvetica", font_size=16, color=B3_GREEN, weight="BOLD").next_to(res_box.get_top(), DOWN, buff=0.20)

        chart_base_y = res_box.get_bottom()[1] + 0.92
        chart_h = 2.55  # 100% = 2.55 units
        bx_left = res_box.get_left()[0] + 0.55
        bx_right = res_box.get_right()[0] - 0.55

        parity_y = chart_base_y + 0.25 * chart_h
        parity_line = DashedLine(np.array([bx_left, parity_y, 0]), np.array([bx_right, parity_y, 0]), color=B3_YELLOW, stroke_width=2.2)
        parity_lbl = Text("25% Equal Parity (1 in 4)", font="Helvetica", font_size=13, color=B3_YELLOW, weight="BOLD").move_to(np.array([bx_left + 0.05, parity_y + 0.24, 0]), aligned_edge=LEFT)

        bar_v1 = Rectangle(width=1.45, height=0.08, fill_color=B3_RED, fill_opacity=0.95, stroke_width=0).move_to(np.array([bx_left + 1.15, chart_base_y + 0.04, 0]))
        v1_val = Text("0 / 12 (0.0%)", font="Helvetica", font_size=14, color=B3_RED, weight="BOLD").next_to(bar_v1, UP, buff=0.10)
        v1_cap = Text("Buggy v1\n(Gem Hoarder)", font="Helvetica", font_size=13, color=WHITE).next_to(bar_v1, DOWN, buff=0.14)

        h_v2 = 0.833 * chart_h
        bar_v2 = Rectangle(width=1.45, height=h_v2, fill_color=B3_GREEN, fill_opacity=0.95, stroke_width=0).move_to(np.array([bx_right - 1.15, chart_base_y + h_v2 / 2, 0]))
        v2_val = Text("10 / 12 (83.3%)", font="Helvetica", font_size=15, color=B3_GREEN, weight="BOLD").next_to(bar_v2, UP, buff=0.10)
        v2_cap = Text("Fixed Eval\n(3.3× Parity!)", font="Helvetica", font_size=13, color=B3_GREEN, weight="BOLD").next_to(bar_v2, DOWN, buff=0.14)
        base_line = Line(np.array([bx_left, chart_base_y, 0]), np.array([bx_right, chart_base_y, 0]), color=B3_MUTED, stroke_width=1.8)

        self.play(FadeIn(tbl_box, tbl_title, seats_g), run_time=1.6)
        wa = max(1.5, d3 * 0.22 - 1.6)
        self.wait(wa)
        self.play(FadeIn(greedy_def, greedy_txt, shift=UP * 0.15), run_time=1.5)
        wb = max(2.0, d3 * 0.36 - 1.5)
        self.wait(wb)
        self.play(FadeIn(res_box, res_title, base_line, parity_line, parity_lbl), run_time=1.4)
        wc = max(1.5, d3 * 0.18 - 1.4)
        self.wait(wc)
        self.play(FadeIn(bar_v1, v1_val, v1_cap), run_time=0.9)
        wd = max(1.5, d3 * 0.10 - 0.9)
        self.wait(wd)
        self.play(FadeIn(bar_v2, v2_val, v2_cap, shift=UP * 0.25), run_time=1.4)
        self.finish_beat(d3, 6.8 + wa + wb + wc + wd, 0.55)
        self.play(FadeOut(tbl_box, tbl_title, seats_g, greedy_def, greedy_txt, res_box, res_title, base_line, parity_line, parity_lbl, bar_v1, v1_val, v1_cap, bar_v2, v2_val, v2_cap), run_time=0.55)

        # --- Beat 3.4: Why Eval Points ≠ Win % — Concrete Softmax Doubling Example! ---
        d4 = self.start_beat(beats[3])
        sm_eq = cm_tex_parts(
            [(r"v_p =", WHITE), (r"\frac{e^{S_p / T}}{\sum_{j=1}^{4} e^{S_j / T}}", B3_BLUE), (r",\quad T = 6.35", B3_YELLOW)],
            height=0.46,
            buff=0.14,
        ).move_to(UP * 1.72)
        not_pct = Text("Eval Points ≠ Win %  —  +4.4 Eval Points DOUBLES Your Relative Odds!", font="Helvetica", font_size=16, color=B3_YELLOW, weight="BOLD").next_to(sm_eq, DOWN, buff=0.16)

        # Left Panel: All 4 Tied (50 each -> 25% each)
        bef_box = RoundedRectangle(corner_radius=0.12, width=3.85, height=2.95, stroke_color=B3_MUTED, stroke_width=1.8, fill_color="#0E1524", fill_opacity=0.90).move_to(LEFT * 4.25 + DOWN * 1.05)
        bef_ttl = Text("Before: All 4 Tied (S = 50)", font="Helvetica", font_size=15, color=WHITE, weight="BOLD").next_to(bef_box.get_top(), DOWN, buff=0.18)
        bef_rows = VGroup()
        for i in range(4):
            y = bef_box.get_top()[1] - 0.85 - i * 0.54
            plb = Text(f"P{i+1}", font="Helvetica", font_size=14, color=SEAT_COLS[i], weight="BOLD").move_to(np.array([bef_box.get_left()[0] + 0.42, y, 0]))
            bar = Rectangle(width=1.55, height=0.28, fill_color=SEAT_COLS[i], fill_opacity=0.9, stroke_width=0).move_to(np.array([bef_box.get_left()[0] + 1.55, y, 0]))
            pct = Text("25%", font="Helvetica", font_size=14, color=WHITE, weight="BOLD").next_to(bar, RIGHT, buff=0.14)
            bef_rows.add(VGroup(plb, bar, pct))

        # Center Panel: Exact Exponential Odds Math
        mid_box = RoundedRectangle(corner_radius=0.12, width=3.70, height=2.40, stroke_color=B3_YELLOW, stroke_width=2.0, fill_color="#18150A", fill_opacity=0.92).move_to(DOWN * 1.05)
        mid_t1 = Text("P1 Scores +1 VP", font="Helvetica", font_size=17, color=B3_YELLOW, weight="BOLD").next_to(mid_box.get_top(), DOWN, buff=0.20)
        mid_t2 = Text("S(1): 50.0 → 54.4  (+4.4)", font="Helvetica", font_size=14, color=WHITE).next_to(mid_t1, DOWN, buff=0.18)
        mid_eq = cm_tex(r"e^{4.4 / 6.35} \approx 2.0\times", color=B3_GREEN, height=0.40).next_to(mid_t2, DOWN, buff=0.20)
        mid_t3 = Text("Weights: [1,1,1,1] → [2,1,1,1]", font="Helvetica", font_size=13.5, color=B3_BLUE, weight="BOLD").next_to(mid_eq, DOWN, buff=0.20)
        arr_l = Arrow(bef_box.get_right(), mid_box.get_left(), buff=0.08, color=B3_YELLOW, stroke_width=3)
        arr_r = Arrow(mid_box.get_right(), RIGHT * 2.32 + DOWN * 1.05, buff=0.08, color=B3_GREEN, stroke_width=3)

        # Right Panel: After (P1 = 40%, P2-P4 = 20% each!)
        aft_box = RoundedRectangle(corner_radius=0.12, width=4.00, height=2.95, stroke_color=B3_GREEN, stroke_width=2.0, fill_color="#0D1916", fill_opacity=0.90).move_to(RIGHT * 4.30 + DOWN * 1.05)
        aft_ttl = Text("After: P1 Doubles Odds!", font="Helvetica", font_size=15, color=B3_GREEN, weight="BOLD").next_to(aft_box.get_top(), DOWN, buff=0.18)
        aft_probs = [(0.40, "40% (+15%)"), (0.20, "20%"), (0.20, "20%"), (0.20, "20%")]
        aft_rows = VGroup()
        for i, (pr, pstr) in enumerate(aft_probs):
            y = aft_box.get_top()[1] - 0.85 - i * 0.54
            plb = Text(f"P{i+1}", font="Helvetica", font_size=14, color=SEAT_COLS[i], weight="BOLD").move_to(np.array([aft_box.get_left()[0] + 0.38, y, 0]))
            bw = pr * 4.2
            bar = Rectangle(width=bw, height=0.28, fill_color=SEAT_COLS[i], fill_opacity=0.95, stroke_width=0).move_to(np.array([aft_box.get_left()[0] + 0.72 + bw / 2, y, 0]))
            pct = Text(pstr, font="Helvetica", font_size=13.5, color=B3_YELLOW if i == 0 else WHITE, weight="BOLD").next_to(bar, RIGHT, buff=0.12)
            aft_rows.add(VGroup(plb, bar, pct))

        self.play(Write(sm_eq), FadeIn(not_pct), run_time=1.8)
        s1w = max(2.0, d4 * 0.34 - 1.8)
        self.wait(s1w)
        self.play(FadeIn(bef_box, bef_ttl, bef_rows, shift=RIGHT * 0.2), run_time=1.4)
        s2w = max(1.5, d4 * 0.18 - 1.4)
        self.wait(s2w)
        self.play(Create(arr_l), FadeIn(mid_box, mid_t1, mid_t2), Write(mid_eq), FadeIn(mid_t3), run_time=2.2)
        s3w = max(1.5, d4 * 0.24 - 2.2)
        self.wait(s3w)
        self.play(Create(arr_r), FadeIn(aft_box, aft_ttl, aft_rows, shift=LEFT * 0.2), run_time=1.4)
        self.play(Indicate(aft_rows[0][1], color=B3_YELLOW, scale_factor=1.06), run_time=0.9)
        self.finish_beat(d4, 7.7 + s1w + s2w + s3w, 0.55)
        self.play(FadeOut(not_pct, bef_box, bef_ttl, bef_rows, arr_l, mid_box, mid_t1, mid_t2, mid_eq, mid_t3, arr_r, aft_box, aft_ttl, aft_rows), run_time=0.55)

        # --- Beat 3.5: Real Round-11 Midgame Board Check ---
        d5 = self.start_beat(beats[4])
        r11_sub = Text("Real Round-11 Board Example (Using the Exact Softmax Ruler Above)", font="Helvetica", font_size=16, color=B3_BLUE, weight="BOLD").next_to(sm_eq, DOWN, buff=0.18)

        ex_rows = [
            ("P1 (8 VP · 6 Bon · Active)", "S = 56.8", 0.394, B3_YELLOW),
            ("P2 (9 VP · 5 Bon)", "S = 56.1", 0.353, B3_BLUE),
            ("P3 (7 VP · 7 Bon)", "S = 53.3", 0.228, B3_GREEN),
            ("P4 (6 VP · 4 Bon · 7 Gems)", "S = 39.1", 0.024, B3_PINK),
        ]
        ex_grp = VGroup()
        for i, (label, s_txt, prob, col) in enumerate(ex_rows):
            y = 0.05 - i * 0.76
            lb = Text(label, font="Helvetica", font_size=16, color=WHITE, weight="BOLD").move_to(np.array([-5.8, y, 0]), aligned_edge=LEFT)
            st = Text(s_txt, font="Helvetica", font_size=15, color=B3_MUTED).move_to(np.array([-1.25, y, 0]), aligned_edge=LEFT)
            bw = max(0.25, prob * 8.2)
            bar = Rectangle(width=bw, height=0.38, fill_color=col, fill_opacity=0.92, stroke_width=0).move_to(np.array([0.45 + bw / 2, y, 0]))
            pt = Text(f"{prob*100:.1f}%", font="Helvetica", font_size=17, color=col, weight="BOLD").next_to(bar, RIGHT, buff=0.18)
            ex_grp.add(VGroup(lb, st, bar, pt))

        ex_note = Text("P1 trails 8–9 on the scoreboard, yet leads in true win equity (39.4% vs 35.3%)!", font="Helvetica", font_size=16, color=B3_YELLOW).to_edge(DOWN, buff=0.35)

        self.play(FadeIn(r11_sub), LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in ex_grp], lag_ratio=0.18), run_time=2.2)
        self.play(FadeIn(ex_note), Indicate(ex_grp[0][2], color=B3_YELLOW, scale_factor=1.06), run_time=1.3)
        self.finish_beat(d5, 3.5, 0.55)
        self.play(FadeOut(hdr, sm_eq, r11_sub, ex_grp, ex_note), run_time=0.65)

    # =========================================================================
    # ACT IV: 4-COLOR SO-ISMCTS & FULLY LABELED PUCT
    # =========================================================================
    def act4_ismcts_puct(self, beats: list[dict]):
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART IV · TREE SEARCH", "4-Color Information-Set MCTS")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        root_pos = np.array([0.0, 2.08, 0.0])
        l1_xs = [-4.2, -1.4, 1.4, 4.2]
        l1_labels = ["Buy T2-3", "Take W+R+K", "Reserve T3", "Take 2 Red"]
        l1_visits = [780, 460, 240, 120]

        root_grp = VGroup(
            Circle(radius=0.33, fill_color=BG_COLOR, fill_opacity=1, stroke_color=B3_YELLOW, stroke_width=3.2).move_to(root_pos),
            Text("P1", font="Helvetica", font_size=20, color=B3_YELLOW, weight="BOLD").move_to(root_pos),
        )
        edges_1, nodes_1, lbls_1, edges_2, leaves, leaf_bars = VGroup(), VGroup(), VGroup(), VGroup(), VGroup(), VGroup()
        for i, x in enumerate(l1_xs):
            p1 = np.array([x, 0.42, 0.0])
            w_edge = 1.8 + (l1_visits[i] / 780.0) * 5.0
            edges_1.add(Line(root_pos + DOWN * 0.33, p1 + UP * 0.27, color=B3_YELLOW if i == 0 else B3_BLUE, stroke_width=w_edge, stroke_opacity=0.45 + 0.55 * (l1_visits[i] / 780.0)))
            nc = Circle(radius=0.27, fill_color=BG_COLOR, fill_opacity=1, stroke_color=B3_BLUE, stroke_width=2.6).move_to(p1)
            nodes_1.add(VGroup(nc, Text("P2", font="Helvetica", font_size=16, color=B3_BLUE, weight="BOLD").move_to(p1)))
            lbls_1.add(Text(l1_labels[i], font="Helvetica", font_size=15, color=WHITE).next_to(nc, UP, buff=0.13))

            for j, dx in enumerate([-0.68, 0.68]):
                p2 = np.array([x + dx, -0.95, 0.0])
                edges_2.add(Line(p1 + DOWN * 0.27, p2 + UP * 0.14, color=B3_BLUE, stroke_width=1.6, stroke_opacity=0.45))
                leaves.add(Dot(p2, radius=0.10, color=B3_GREEN))
                vals = [0.42 - i * 0.06, 0.26 + j * 0.05, 0.18 + i * 0.02, 0.14]
                sv = sum(vals)
                vals = [v / sv for v in vals]
                bw = 1.05
                ox = p2[0] - bw / 2
                bar_g = VGroup()
                for pi_idx, v in enumerate(vals):
                    bar_g.add(Rectangle(width=bw * v, height=0.16, fill_color=SEAT_COLS[pi_idx], fill_opacity=0.95, stroke_width=0).move_to(np.array([ox + (bw * v) / 2, p2[1] - 0.28, 0])))
                    ox += bw * v
                leaf_bars.add(bar_g)

        speed_badge = Text("4 Threads • 1,600 Sims ≈ 10 ms", font="Helvetica", font_size=17, color=B3_GREEN).to_corner(UR, buff=0.48)

        self.play(GrowFromCenter(root_grp), FadeIn(speed_badge), run_time=0.8)
        self.play(LaggedStart(*[Create(e) for e in edges_1], lag_ratio=0.12), FadeIn(nodes_1, lbls_1), run_time=1.3)
        self.play(Create(edges_2), FadeIn(leaves), FadeIn(leaf_bars), run_time=1.2)
        self.finish_beat(d1, 3.8, 0.50)

        # --- Beat 4.2: Unpacking Every PUCT Symbol Clearly ---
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
            height=0.46,
            buff=0.13,
        ).move_to(DOWN * 2.48)

        puct_key = Text(
            "Q(p) = avg win rate for seat p   •   P = 1-turn checklist hint   •   N = times tested   •   c = curiosity dial",
            font="Helvetica",
            font_size=14,
            color=B3_MUTED,
        ).to_edge(DOWN, buff=0.24)

        q_box = SurroundingRectangle(puct_eq[1], color=B3_YELLOW, buff=0.07, stroke_width=2.2)
        u_box = SurroundingRectangle(VGroup(puct_eq[3], puct_eq[4]), color=B3_BLUE, buff=0.07, stroke_width=2.2)
        q_lbl = Text("Proven Strength (Seat p)", font="Helvetica", font_size=14, color=B3_YELLOW, weight="BOLD").next_to(q_box, UP, buff=0.10)
        u_lbl = Text("Curiosity (Shrinks as N grows)", font="Helvetica", font_size=14, color=B3_BLUE, weight="BOLD").next_to(u_box, UP, buff=0.10)

        self.play(Write(puct_eq), FadeIn(puct_key), run_time=2.0)
        self.play(Create(q_box), FadeIn(q_lbl), run_time=1.1)
        self.wait(3.2)
        self.play(ReplacementTransform(q_box, u_box), FadeOut(q_lbl), FadeIn(u_lbl), run_time=1.3)
        self.finish_beat(d2, 7.6, 0.50)

        # --- Beat 4.3: Live Multi-Branch Simulation Pulse ---
        d3 = self.start_beat(beats[2])
        self.play(FadeOut(u_box, u_lbl), run_time=0.4)

        pulse = Dot(root_pos, radius=0.12, color=B3_YELLOW)
        bar_box = SurroundingRectangle(leaf_bars[0], color=B3_YELLOW, buff=0.06, stroke_width=2.4)
        self.add(pulse)
        self.play(pulse.animate.move_to(edges_1[0].get_end()), run_time=0.55)
        self.play(pulse.animate.move_to(edges_2[0].get_end()), run_time=0.45)
        self.play(Create(bar_box), run_time=0.45)
        self.play(pulse.animate.set_color(B3_GREEN).move_to(root_pos), FadeOut(bar_box), run_time=0.65)

        bar_box2 = SurroundingRectangle(leaf_bars[2], color=B3_BLUE, buff=0.06, stroke_width=2.4)
        self.play(pulse.animate.set_color(B3_BLUE).move_to(edges_1[1].get_end()), run_time=0.55)
        self.play(pulse.animate.move_to(edges_2[2].get_end()), run_time=0.45)
        self.play(Create(bar_box2), run_time=0.45)
        self.play(pulse.animate.set_color(WHITE).move_to(root_pos), FadeOut(bar_box2), run_time=0.65)
        self.remove(pulse)
        self.finish_beat(d3, 4.6, 0.55)
        self.play(FadeOut(hdr, speed_badge, root_grp, edges_1, nodes_1, lbls_1, edges_2, leaves, leaf_bars, puct_eq, puct_key), run_time=0.65)

    # =========================================================================
    # ACT V: REGRET-MATCHING+, DCFR & UNEXPLOITABLE MIXING
    # =========================================================================
    def act5_regret_gto(self, beats: list[dict]):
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
        pi = PiCreature(color=B3_BLUE, mood="confused", look_at=UP, scale_factor=0.68).move_to(DOWN * 1.45 + LEFT * 2.8)
        bub = thought_bubble("If I ALWAYS play W+R+K,\nopponents will block my Red!", pi, direction=RIGHT, color=B3_RED)

        self.play(FadeIn(box1, t1, shift=RIGHT * 0.2), FadeIn(box2, t2, shift=LEFT * 0.2), Write(vs_lbl), run_time=1.3)
        self.play(FadeIn(pi, shift=UP * 0.2), FadeIn(bub), run_time=1.1)
        self.finish_beat(d1, 2.9, 0.50)
        self.play(FadeOut(box1, t1, box2, t2, vs_lbl, pi, bub), run_time=0.55)

        # --- Beat 5.2: DCFR / RM+ Convergence Curves + Plain-English Key ---
        d2 = self.start_beat(beats[1])
        ax = Axes(
            x_range=[0, 400, 100],
            y_range=[0, 1.0, 0.25],
            x_length=6.4,
            y_length=3.15,
            axis_config={"color": B3_MUTED, "include_tip": False, "stroke_width": 2.0},
        ).move_to(LEFT * 1.85 + UP * 0.10)
        x_lbl = Text("DCFR Iterations (t)", font="Helvetica", font_size=14, color=B3_MUTED).next_to(ax.x_axis, DOWN, buff=0.16)
        y_lbl = Text("GTO Freq σ̄(a)", font="Helvetica", font_size=14, color=B3_MUTED).next_to(ax.y_axis, UP, buff=0.12)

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
            height=0.40,
            buff=0.09,
        )
        rm_right = cm_tex(r"\sigma(a) \propto R^+(a)", color=B3_GREEN, height=0.40)
        rm_eq = VGroup(rm_left, rm_right).arrange(RIGHT, buff=0.48).move_to(DOWN * 2.52)
        if rm_eq.width > 11.6:
            rm_eq.scale_to_fit_width(11.6)
        rm_key = Text(
            "Regret u(a) − u(σ) = extra win % if you picked move a   •   γ fades old rounds   •   negative regret floored at 0",
            font="Helvetica",
            font_size=13.5,
            color=B3_MUTED,
        ).to_edge(DOWN, buff=0.24)

        self.play(Create(ax), FadeIn(x_lbl, y_lbl), Write(rm_eq), FadeIn(rm_key), run_time=1.8)
        self.play(Create(g1), Create(g2), Create(g3), run_time=3.6, rate_func=rate_functions.smooth)
        self.finish_beat(d2, 5.4, 0.50)

        # --- Beat 5.3: Blunder Pruning & Converged Mix ---
        d3 = self.start_beat(beats[2])
        eq_box = RoundedRectangle(corner_radius=0.14, width=3.95, height=3.15, stroke_color=B3_YELLOW, stroke_width=2.0, fill_color="#111827", fill_opacity=0.90).move_to(RIGHT * 4.15 + UP * 0.10)
        eq_title = Text("Converged GTO Mix", font="Helvetica", font_size=18, color=B3_YELLOW, weight="BOLD").next_to(eq_box.get_top(), DOWN, buff=0.22)
        rows = VGroup(
            Text("White + Red + Black   87.0%", font="Helvetica", font_size=15, color=B3_YELLOW),
            Text("Blue + Red + Black    13.0%", font="Helvetica", font_size=15, color=B3_BLUE),
            Text("Reserve Tier 3         0.0%", font="Helvetica", font_size=15, color=B3_RED),
            Text("(>2.5% EV loss pruned!)", font="Helvetica", font_size=13, color=B3_MUTED),
        ).arrange(DOWN, buff=0.20, aligned_edge=LEFT).next_to(eq_title, DOWN, buff=0.24)

        eps_val = ValueTracker(3.50)
        eps_mob = always_redraw(
            lambda: Text(f"ε-Nash Gap: {eps_val.get_value():.2f}%", font="Helvetica", font_size=17, color=B3_GREEN, weight="BOLD").next_to(eq_box.get_bottom(), UP, buff=0.22)
        )

        self.play(FadeIn(eq_box, eq_title, rows, eps_mob), eps_val.animate.set_value(0.07), run_time=2.6, rate_func=rate_functions.smooth)
        self.play(Indicate(eps_mob, color=B3_YELLOW), run_time=1.0)
        self.finish_beat(d3, 3.6, 0.55)
        self.play(FadeOut(hdr, ax, x_lbl, y_lbl, g1, g2, g3, eq_box, eq_title, rows, eps_mob, rm_eq, rm_key), run_time=0.65)

    # =========================================================================
    # ACT VI: EXACT 15-VP MAX^N ENDGAME PRUNING
    # =========================================================================
    def act6_exact_endgame(self, beats: list[dict]):
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART VI · EXACT ENDGAMES", "15-VP Maxⁿ & Shallow Pruning")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        trig_badge = Text("Engages at ≥ 13 VP or Final Round", font="Helvetica", font_size=17, color=B3_YELLOW).to_corner(UR, buff=0.48)
        root_p = np.array([0.0, 1.78, 0.0])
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
            bp = np.array([bx, -0.25, 0.0])
            e = Line(root_p + DOWN * 0.38, bp + UP * 0.55, color=B3_BLUE, stroke_width=2.4)
            br_edges.add(e)
            box = RoundedRectangle(corner_radius=0.12, width=2.42, height=1.10, stroke_color=B3_BLUE, stroke_width=2.2, fill_color="#111827", fill_opacity=0.92).move_to(bp)
            at = Text(act_txt, font="Helvetica", font_size=14, color=WHITE, weight="BOLD").move_to(bp + UP * 0.22)
            rt = Text(res_txt, font="Helvetica", font_size=14, color=col, weight="BOLD").move_to(bp + DOWN * 0.22)
            br_cards.add(VGroup(box, at, rt))
            if not is_win:
                mid = e.get_center()
                pruned_marks.add(VGroup(Line(mid + UL * 0.22, mid - UL * 0.22, color=B3_RED, stroke_width=4), Line(mid + UR * 0.22, mid - UR * 0.22, color=B3_RED, stroke_width=4)))

        eg_eq = cm_tex_parts(
            [(r"\sum_{i=1}^{4} u_i = 1", B3_BLUE), (r"\Longrightarrow", WHITE), (r"u_p(a) = 1.0\;\mathrm{prunes\;siblings}", B3_GREEN)],
            height=0.44,
        ).move_to(DOWN * 2.38)
        eg_key = Text("Maxⁿ = exact move-by-move search where each of n = 4 players maximizes their own win", font="Helvetica", font_size=14, color=B3_MUTED).to_edge(DOWN, buff=0.24)

        self.play(GrowFromCenter(root_m), FadeIn(trig_badge), Create(br_edges), *[FadeIn(c[0], c[1]) for c in br_cards], Write(eg_eq), FadeIn(eg_key), run_time=1.8)
        self.finish_beat(d1, 2.3, 0.50)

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
        self.finish_beat(d2, 2.5, 0.55)
        self.play(FadeOut(hdr, trig_badge, root_m, br_edges, br_cards, pruned_marks, eg_eq, eg_key), run_time=0.65)

    # =========================================================================
    # ACT VII: PYTORCH NEURAL NET FROM ZERO, SELF-PLAY & CLOSING
    # =========================================================================
    def act7_neural_outro(self, beats: list[dict]):
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART VII · NEURAL SELF-PLAY", "PyTorch Residual Net & Closing the Loop")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        col_xs = [-4.6, -2.0, 0.5]
        col_names = ["Seat-Rotated\nBase Board", "ResBlock 1\nReLU(x + F(x))", "ResBlock 2\nReLU(x + F(x))"]
        col_cols = [B3_BLUE, B3_PURPLE, B3_PURPLE]
        layer_dots, layer_lbls = [], VGroup()
        for lx, lname, lcol in zip(col_xs, col_names, col_cols):
            dots = VGroup(*[Dot(np.array([lx, 1.40 - i * 0.50, 0]), radius=0.10, color=lcol) for i in range(6)])
            layer_dots.append(dots)
            layer_lbls.add(Text(lname, font="Helvetica", font_size=14, color=WHITE).next_to(dots, DOWN, buff=0.22))

        synapses = VGroup()
        for l in range(2):
            for da in layer_dots[l]:
                for db in layer_dots[l + 1]:
                    synapses.add(Line(da.get_center(), db.get_center(), color=B3_PURPLE, stroke_width=0.9, stroke_opacity=0.22))

        res_eq = cm_tex_parts(
            [(r"y = \mathrm{ReLU}(", WHITE), (r"x", B3_BLUE), (r"+", WHITE), (r"F(x)", B3_PURPLE), (r")", WHITE)],
            height=0.44,
        ).move_to(DOWN * 2.48)
        res_key = Text("ReLU(z) = max(0, z) clamps negatives to 0   •   Skip (+ x) keeps deep layers easy to train", font="Helvetica", font_size=14, color=B3_MUTED).to_edge(DOWN, buff=0.24)

        self.play(LaggedStart(*[FadeIn(d) for d in layer_dots], lag_ratio=0.18), FadeIn(layer_lbls), Create(synapses), Write(res_eq), FadeIn(res_key), run_time=2.2)
        self.finish_beat(d1, 2.7, 0.50)

        # --- Beat 7.2: 3 Heads + Multi-Task Loss + Forward Pass ---
        d2 = self.start_beat(beats[1])
        head_specs = [(1.35, "1. Legal Move Probs", B3_YELLOW), (0.05, "2. 4p Win Chances [P1..P4]", B3_GREEN), (-1.25, "3. Expected Regrets", B3_RED)]
        heads, head_edges = VGroup(), VGroup()
        for hy, hname, hcol in head_specs:
            hb = RoundedRectangle(corner_radius=0.12, width=3.65, height=0.78, stroke_color=hcol, stroke_width=2.4, fill_color="#111827", fill_opacity=0.92).move_to(np.array([4.15, hy, 0]))
            heads.add(VGroup(hb, Text(hname, font="Helvetica", font_size=15, color=hcol, weight="BOLD").move_to(hb)))
            for da in layer_dots[-1]:
                head_edges.add(Line(da.get_center(), hb.get_left(), color=hcol, stroke_width=1.0, stroke_opacity=0.25))

        loss_eq = cm_tex_parts(
            [
                (r"\mathcal{L} =", WHITE),
                (r"\mathrm{CE}(\pi, \hat{p})", B3_YELLOW),
                (r"+ 1.5\,\mathrm{CE}(z_4, \hat{v})", B3_GREEN),
                (r"+ 0.5\,\mathrm{L1}(r_{\mathrm{CFR}}, \hat{r})", B3_RED),
            ],
            height=0.43,
            buff=0.11,
        ).move_to(DOWN * 2.48)
        loss_key = Text("Seat 0 is always the active player (4× data efficiency)   •   Exported as pure JSON into Rust", font="Helvetica", font_size=14, color=B3_BLUE).to_edge(DOWN, buff=0.24)
        rot_badge = Text("Seat-Rotated (4× Efficiency) • Zero-FFI JSON", font="Helvetica", font_size=15, color=B3_BLUE).to_corner(UR, buff=0.48)

        self.play(Create(head_edges), LaggedStart(*[FadeIn(h, shift=RIGHT * 0.25) for h in heads], lag_ratio=0.18), ReplacementTransform(res_eq, loss_eq), ReplacementTransform(res_key, loss_key), FadeIn(rot_badge), run_time=1.8)

        orbs = VGroup(*[Dot(layer_dots[0][i].get_center(), radius=0.09, color=B3_YELLOW) for i in [1, 3, 4]])
        self.add(orbs)
        self.play(*[orbs[k].animate.move_to(layer_dots[1][k + 1].get_center()) for k in range(3)], run_time=0.6)
        self.play(*[orbs[k].animate.move_to(layer_dots[2][k + 1].get_center()) for k in range(3)], run_time=0.6)
        self.play(*[orbs[k].animate.move_to(heads[k].get_left()) for k in range(3)], run_time=0.6)
        self.play(FadeOut(orbs), *[Indicate(h, scale_factor=1.05) for h in heads], run_time=0.9)
        self.finish_beat(d2, 4.5, 0.55)

        # --- Beat 7.3: Closing Title Card ---
        d3 = self.start_beat(beats[2])
        self.play(FadeOut(hdr, rot_badge, *layer_dots, layer_lbls, synapses, head_edges, heads, loss_eq, loss_key), run_time=0.75)

        pillars = VGroup(
            Text("Information Sets", font="Helvetica", font_size=19, color=B3_BLUE, weight="BOLD"),
            Text("Eval + Softmax", font="Helvetica", font_size=19, color=B3_YELLOW, weight="BOLD"),
            Text("4-Color IS-MCTS", font="Helvetica", font_size=19, color=B3_GREEN, weight="BOLD"),
            Text("DCFR Mixing", font="Helvetica", font_size=19, color=B3_RED, weight="BOLD"),
            Text("Exact Maxⁿ + NN", font="Helvetica", font_size=19, color=B3_PURPLE, weight="BOLD"),
        ).arrange(RIGHT, buff=0.35).shift(UP * 1.45)
        if pillars.width > 12.4:
            pillars.scale_to_fit_width(12.4)

        diamond = Polygon(UP * 0.55, RIGHT * 0.42, DOWN * 0.55, LEFT * 0.42, fill_color=B3_YELLOW, fill_opacity=0.92, stroke_color=WHITE, stroke_width=2.5).shift(UP * 0.08)
        end_title = Text("4-Player Base Splendor GTO Solver", font="Georgia", font_size=42, color=WHITE).next_to(diamond, DOWN, buff=0.35)
        end_sub = Text("Classic 90 Cards • 10 Nobles • 15-VP Race • Real-Time Equilibrium Coach", font="Helvetica", font_size=19, color=B3_MUTED).next_to(end_title, DOWN, buff=0.22)
        pi_win = PiCreature(color=B3_BLUE, mood="hooray", look_at=UP + LEFT, scale_factor=0.70).to_corner(DOWN + RIGHT, buff=0.58)

        self.play(LaggedStart(*[FadeIn(p, shift=DOWN * 0.2) for p in pillars], lag_ratio=0.14), run_time=1.3)
        self.play(ReplacementTransform(pillars, diamond), Write(end_title), FadeIn(end_sub, shift=UP * 0.15), FadeIn(pi_win, shift=UP * 0.25), run_time=1.8)
        self.finish_beat(d3, 3.85, 1.5)
        self.play(FadeOut(diamond, end_title, end_sub, pi_win, self.grid), run_time=1.1)
