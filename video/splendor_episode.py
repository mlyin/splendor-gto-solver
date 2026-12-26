"""
How a 4-Player Splendor GTO Solver Thinks
A 3Blue1Brown-style Manim episode with Computer Modern SVG-LaTeX equations,
stroke-by-stroke geometry, expressive Pi-Creatures, real Splendor cards,
and millisecond-synced neural voiceover across 6 seamless acts.

Render all 6 scenes at 1080p60:
    .venv/bin/manim -qh --fps 60 splendor_episode.py FullSplendorEpisode
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import numpy as np
from manim import (
    Axes,
    BLACK,
    Circle,
    Create,
    CurvedArrow,
    DashedVMobject,
    Dot,
    DOWN,
    FadeIn,
    FadeOut,
    FadeTransform,
    GrowArrow,
    GrowFromCenter,
    ImageMobject,
    Indicate,
    LaggedStart,
    LEFT,
    Line,
    NumberPlane,
    ORIGIN,
    Polygon,
    Rectangle,
    ReplacementTransform,
    RIGHT,
    RoundedRectangle,
    Scene,
    SurroundingRectangle,
    Text,
    Transform,
    UL,
    UP,
    UR,
    ValueTracker,
    VGroup,
    WHITE,
    Write,
    always_redraw,
    config,
    rate_functions,
)

from creatures import PiCreature, thought_bubble
from tex_svg import cm_tex, cm_tex_parts

# Signature 3Blue1Brown Palette
BG_COLOR = "#090C14"
B3_BLUE = "#58C4DD"
B3_BLUE_DARK = "#236B8E"
B3_YELLOW = "#F4D03F"
B3_GREEN = "#83C167"
B3_RED = "#FC6255"
B3_PURPLE = "#B189C6"
B3_PINK = "#F472B6"
B3_MUTED = "#94A3B8"
SEAT_COLS = [B3_YELLOW, B3_BLUE, B3_GREEN, B3_PINK]

ROOT_DIR = Path(__file__).resolve().parent
CARDS_DIR = ROOT_DIR.parent / "web" / "public" / "cards"
MANIFEST_PATH = ROOT_DIR / "audio" / "manifest.json"


def load_manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text())


def card_img(rel_path: str, height: float = 2.0, border_color: str = "#E2D5B8") -> VGroup:
    """Loads a real physical Splendor card image framed cleanly for Manim."""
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
    # Return Manim Group (ImageMobject isn't a VMobject)
    from manim import Group

    return Group(im, frame)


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


class FullSplendorEpisode(Scene):
    def construct(self):
        self.camera.background_color = BG_COLOR
        manifest = load_manifest()

        # Subtle persistent 3b1b chalkboard grid
        self.grid = make_faint_grid()
        self.add(self.grid)

        self.act1_simplex(manifest["scenes"]["s1"]["beats"])
        self.act2_hidden_worlds(manifest["scenes"]["s2"]["beats"])
        self.act3_ismcts(manifest["scenes"]["s3"]["beats"])
        self.act4_regret_gto(manifest["scenes"]["s4"]["beats"])
        self.act5_expansions_endgame(manifest["scenes"]["s5"]["beats"])
        self.act6_selfplay_outro(manifest["scenes"]["s6"]["beats"])

    # Helper to run animations cleanly timed against an audio clip
    def start_beat(self, beat: dict) -> float:
        self.add_sound(beat["wav"])
        return float(beat["duration"])

    def finish_beat(self, beat_dur: float, spent: float, extra_pause: float = 0.55) -> None:
        rem = beat_dur - spent + extra_pause
        if rem > 0.05:
            self.wait(rem)

    def section_banner(self, roman: str, title_str: str) -> VGroup:
        kicker = Text(roman, font="Helvetica", font_size=18, color=B3_BLUE, weight="BOLD")
        ttl = Text(title_str, font="Georgia", font_size=34, color=WHITE)
        hdr = VGroup(kicker, ttl).arrange(DOWN, buff=0.10, aligned_edge=LEFT)
        hdr.to_corner(UL, buff=0.45)
        return hdr

    # =========================================================================
    # ACT I: HOOK & THE 4-PLAYER PROBABILITY TETRAHEDRON
    # =========================================================================
    def act1_simplex(self, beats: list[dict]):
        # --- Beat 1.1: Hook with real Splendor cards + title ---
        d1 = self.start_beat(beats[0])
        title = Text("How a 4-Player Splendor GTO Solver Thinks", font="Georgia", font_size=38, color=WHITE)
        title.to_edge(UP, buff=0.55)
        underline = Line(title.get_left(), title.get_right(), color=B3_YELLOW, stroke_width=2.5).next_to(title, DOWN, buff=0.12)

        # Fan 4 real Splendor cards (Base T3, Orient Cascade, City, Noble) shifted slightly left for Pi-Creature breathing room
        c1 = card_img("dev/85.jpg", height=2.25, border_color=B3_YELLOW).shift(LEFT * 3.85 + DOWN * 0.20)
        c2 = card_img("dev/108.jpg", height=2.25, border_color=B3_RED).shift(LEFT * 1.80 + DOWN * 0.20)
        c3 = card_img("cities/0.jpg", height=1.60, border_color=B3_BLUE).shift(RIGHT * 0.85 + UP * 0.45)
        c4 = card_img("nobles/0.jpg", height=1.60, border_color=B3_GREEN).shift(RIGHT * 0.85 + DOWN * 1.28)

        exp_lbls = VGroup(
            Text("Base 4p", font="Helvetica", font_size=18, color=B3_YELLOW).next_to(c1, DOWN, buff=0.22),
            Text("The Orient", font="Helvetica", font_size=18, color=B3_RED).next_to(c2, DOWN, buff=0.22),
            Text("Cities • Trading Posts • Strongholds", font="Helvetica", font_size=18, color=B3_BLUE).next_to(c4, DOWN, buff=0.22),
        )

        pi = PiCreature(color=B3_BLUE, mood="thinking", look_at=UP + LEFT, scale_factor=0.68)
        pi.to_corner(DOWN + RIGHT, buff=0.55)
        bub = thought_bubble("What is GTO here?", pi, direction=UP + LEFT, color=B3_YELLOW)

        self.play(Write(title), Create(underline), run_time=1.3)
        self.play(
            LaggedStart(FadeIn(c1, shift=UP * 0.3), FadeIn(c2, shift=UP * 0.3), FadeIn(c3, shift=LEFT * 0.3), FadeIn(c4, shift=LEFT * 0.3), lag_ratio=0.18),
            run_time=1.8,
        )
        self.play(FadeIn(exp_lbls), FadeIn(pi, shift=UP * 0.25), FadeIn(bub), run_time=1.2)
        self.finish_beat(d1, 4.3, 0.45)

        # Clean transition to Beat 1.2
        self.play(FadeOut(c1, c2, c3, c4, exp_lbls, title, underline, bub), run_time=0.7)

        # --- Beat 1.2: 2-Player 1D Tug-of-War (Minimax) ---
        d2 = self.start_beat(beats[1])
        hdr = self.section_banner("PART I", "Why Minimax Breaks at Four Players")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.6)

        line_2p = Line(LEFT * 3.8, RIGHT * 3.8, color=B3_BLUE, stroke_width=4).shift(UP * 0.3)
        p1_dot = Dot(line_2p.get_left(), radius=0.14, color=B3_YELLOW)
        p2_dot = Dot(line_2p.get_right(), radius=0.14, color=B3_BLUE)
        p1_lbl = Text("P1 Wins (100%)", font="Helvetica", font_size=20, color=B3_YELLOW).next_to(p1_dot, DOWN, buff=0.25)
        p2_lbl = Text("P2 Wins (100%)", font="Helvetica", font_size=20, color=B3_BLUE).next_to(p2_dot, DOWN, buff=0.25)

        tug = ValueTracker(0.5)
        state_dot = always_redraw(
            lambda: Dot(line_2p.point_from_proportion(tug.get_value()), radius=0.15, color=WHITE)
        )
        tug_ring = always_redraw(
            lambda: Circle(radius=0.28, color=B3_YELLOW, stroke_width=2.2).move_to(state_dot.get_center())
        )
        eq_2p = cm_tex_parts(
            [(r"v_1", B3_YELLOW), (r"+", WHITE), (r"v_2", B3_BLUE), (r"= 1", WHITE)],
            height=0.52,
        ).move_to(DOWN * 1.45)
        sub_2p = Text("Zero-Sum 1D Tug-of-War  •  Unique Minimax Saddle Point", font="Helvetica", font_size=20, color=B3_MUTED).next_to(eq_2p, DOWN, buff=0.28)

        self.play(Create(line_2p), GrowFromCenter(p1_dot), GrowFromCenter(p2_dot), FadeIn(p1_lbl, p2_lbl), run_time=1.0)
        self.play(FadeIn(state_dot, tug_ring), Write(eq_2p), FadeIn(sub_2p), run_time=1.1)
        self.play(tug.animate.set_value(0.24), run_time=1.3, rate_func=rate_functions.smooth)
        self.play(tug.animate.set_value(0.76), run_time=1.4, rate_func=rate_functions.smooth)
        self.play(tug.animate.set_value(0.50), run_time=1.0, rate_func=rate_functions.smooth)
        self.finish_beat(d2, 6.4, 0.45)

        # --- Beat 1.3: Unfold into Rotating 3D 4-Player Tetrahedron Simplex ---
        d3 = self.start_beat(beats[2])
        self.play(FadeOut(p1_lbl, p2_lbl, state_dot, tug_ring, sub_2p), run_time=0.5)

        # Project a real rotating 3D tetrahedron onto 2D plane cleanly (super crisp in 2D Scene!)
        angle = ValueTracker(0.25)
        bary = [ValueTracker(0.32), ValueTracker(0.30), ValueTracker(0.21), ValueTracker(0.17)]
        center_tet = np.array([-0.55, -0.05, 0.0])
        scale_tet = 2.05

        raw_verts = [
            np.array([0.0, 1.05, 0.0]),         # P1 top
            np.array([-0.96, -0.48, 0.56]),     # P2
            np.array([0.96, -0.48, 0.56]),      # P3
            np.array([0.0, -0.48, -1.06]),      # P4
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
            edges_idx = [(0, 1), (0, 2), (0, 3), (1, 2), (2, 3), (3, 1)]
            grp = VGroup()
            for i, j in edges_idx:
                grp.add(Line(pts[i], pts[j], color=B3_BLUE, stroke_width=2.2, stroke_opacity=0.65))
            # Barycentric state point
            ws = [bt.get_value() for bt in bary]
            s = sum(ws)
            ws = [w / s for w in ws]
            sp = sum(ws[i] * pts[i] for i in range(4))
            for i in range(4):
                grp.add(Line(sp, pts[i], color=SEAT_COLS[i], stroke_width=1.4 + ws[i] * 3.5, stroke_opacity=0.3 + ws[i] * 0.65))
                grp.add(Dot(pts[i], radius=0.11, color=SEAT_COLS[i]))
                off = UP * 0.32 if i == 0 else DOWN * 0.34
                lbl = Text(f"P{i+1} {int(round(ws[i]*100))}%", font="Helvetica", font_size=18, color=SEAT_COLS[i], weight="BOLD")
                lbl.move_to(pts[i] + off)
                grp.add(lbl)
            grp.add(Circle(radius=0.22, color=WHITE, stroke_width=2.0, stroke_opacity=0.6).move_to(sp))
            grp.add(Dot(sp, radius=0.12, color=WHITE))
            return grp

        tet_mob = always_redraw(build_tet)

        eq_4p = cm_tex_parts(
            [
                (r"v_1", B3_YELLOW), (r"+", WHITE),
                (r"v_2", B3_BLUE), (r"+", WHITE),
                (r"v_3", B3_GREEN), (r"+", WHITE),
                (r"v_4", B3_PINK), (r"= 1", WHITE),
            ],
            height=0.50,
        ).to_edge(DOWN, buff=0.55)

        pi_conf = PiCreature(color=B3_BLUE, mood="confused", look_at=UP + LEFT, scale_factor=0.68).move_to(pi.get_center())
        king_note = Text("Blocking P2 can\nhand the win to P3!", font="Helvetica", font_size=18, color=B3_GREEN).move_to(RIGHT * 4.35 + UP * 0.55)

        tet_initial = build_tet()
        self.play(
            ReplacementTransform(VGroup(line_2p, p1_dot, p2_dot), tet_initial),
            ReplacementTransform(eq_2p, eq_4p),
            ReplacementTransform(pi, pi_conf),
            run_time=1.6,
        )
        self.remove(tet_initial)
        self.add(tet_mob)
        # Rotate smoothly while state drifts toward P2 then P1 blocks P2 -> spikes P3!
        self.play(
            angle.animate.set_value(1.75),
            bary[0].animate.set_value(0.24),
            bary[1].animate.set_value(0.46),
            bary[2].animate.set_value(0.18),
            bary[3].animate.set_value(0.12),
            run_time=3.2,
            rate_func=rate_functions.smooth,
        )
        self.play(
            FadeIn(king_note, shift=LEFT * 0.2),
            angle.animate.set_value(3.2),
            bary[0].animate.set_value(0.22),
            bary[1].animate.set_value(0.16),
            bary[2].animate.set_value(0.49),
            bary[3].animate.set_value(0.13),
            run_time=3.6,
            rate_func=rate_functions.smooth,
        )
        self.finish_beat(d3, 8.9, 0.55)
        self.play(FadeOut(hdr, tet_mob, eq_4p, pi_conf, king_note), run_time=0.7)

    # =========================================================================
    # ACT II: HIDDEN INFORMATION & PARALLEL DETERMINIZATION
    # =========================================================================
    def act2_hidden_worlds(self, beats: list[dict]):
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART II", "Information Sets & Parallel Worlds")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.55)

        # Left: Public Face-Up Market (Pinned)
        pub_box = RoundedRectangle(corner_radius=0.16, width=4.2, height=4.4, stroke_color=B3_GREEN, stroke_width=2.4, fill_color="#0D1921", fill_opacity=0.75).shift(LEFT * 4.1 + DOWN * 0.25)
        pub_lbl = Text("Public Market (Known)", font="Helvetica", font_size=18, color=B3_GREEN, weight="BOLD").next_to(pub_box.get_top(), DOWN, buff=0.18)

        sample_pub_ids = ["dev/75.jpg", "dev/78.jpg", "dev/50.jpg", "dev/53.jpg", "dev/0.jpg", "dev/3.jpg"]
        from manim import Group

        pub_cards = Group()
        for i, path in enumerate(sample_pub_ids):
            r, c = i // 2, i % 2
            cm = card_img(path, height=1.12, border_color=B3_GREEN)
            cm.move_to(pub_box.get_center() + np.array([(c - 0.5) * 1.45, (1 - r) * 1.25 - 0.2, 0]))
            pub_cards.add(cm)

        # Center: Pulsing Dashed Information Set Cloud I_p
        info_cloud = DashedVMobject(
            Circle(radius=1.55, stroke_color=B3_BLUE, stroke_width=2.8),
            num_dashes=26,
        ).shift(LEFT * 0.15 + DOWN * 0.25)
        info_fill = Circle(radius=1.53, fill_color=B3_BLUE, fill_opacity=0.10, stroke_width=0).move_to(info_cloud)
        info_tex = cm_tex(r"I_p", color=B3_BLUE, height=0.58).move_to(info_cloud.get_top() + DOWN * 0.45)

        deck_back = card_img("backs/tier3.jpg", height=1.2, border_color=B3_BLUE).move_to(info_cloud.get_center() + LEFT * 0.52 + DOWN * 0.25)
        blind_back = card_img("backs/orient3.jpg", height=1.2, border_color=B3_RED).move_to(info_cloud.get_center() + RIGHT * 0.52 + DOWN * 0.25)
        lock_lbl = Text("Shuffled Decks + Blind Reserves", font="Helvetica", font_size=15, color=B3_MUTED).next_to(info_cloud, DOWN, buff=0.18)

        self.play(Create(pub_box), FadeIn(pub_lbl), FadeIn(pub_cards), run_time=1.3)
        self.play(Create(info_cloud), FadeIn(info_fill), Write(info_tex), FadeIn(deck_back, blind_back, lock_lbl), run_time=1.5)
        self.finish_beat(d1, 3.35, 0.45)

        # --- Beat 2.2: Determinize into 3 Consistent Parallel Worlds ---
        d2 = self.start_beat(beats[1])
        worlds_grp = Group()
        arrows = VGroup()
        world_specs = [
            ("World w₁", "dev/86.jpg", "dev/115.jpg", B3_YELLOW, UP * 1.45),
            ("World w₂", "dev/88.jpg", "dev/110.jpg", B3_BLUE, DOWN * 0.25),
            ("World w₃", "dev/81.jpg", "dev/118.jpg", B3_PURPLE, DOWN * 1.95),
        ]
        for wname, c_a, c_b, col, yoff in world_specs:
            wbox = RoundedRectangle(corner_radius=0.14, width=4.0, height=1.42, stroke_color=col, stroke_width=2.2, fill_color="#111827", fill_opacity=0.88).move_to(RIGHT * 4.15 + yoff)
            wt = Text(wname, font="Helvetica", font_size=17, color=col, weight="BOLD").move_to(wbox.get_left() + RIGHT * 0.78 + UP * 0.35)
            ws = Text("Consistent\nShuffle", font="Helvetica", font_size=13, color=B3_MUTED).move_to(wbox.get_left() + RIGHT * 0.78 + DOWN * 0.22)
            ca = card_img(c_a, height=1.12, border_color=col).move_to(wbox.get_center() + RIGHT * 0.48)
            cb = card_img(c_b, height=1.12, border_color=col).move_to(wbox.get_center() + RIGHT * 1.42)
            arr = CurvedArrow(info_cloud.get_right(), wbox.get_left() + LEFT * 0.08, color=col, stroke_width=2.2, angle=-0.15 if yoff[1] > 0 else 0.15)
            arrows.add(arr)
            worlds_grp.add(Group(wbox, wt, ws, ca, cb))

        eq_det = cm_tex_parts(
            [(r"w", B3_YELLOW), (r"\sim P(\mathrm{World} \mid ", WHITE), (r"I_p", B3_BLUE), (r")", WHITE)],
            height=0.46,
        ).to_edge(DOWN, buff=0.32).shift(LEFT * 1.8)

        self.play(LaggedStart(*[Create(a) for a in arrows], lag_ratio=0.2), run_time=1.3)
        self.play(LaggedStart(*[FadeIn(w, shift=RIGHT * 0.25) for w in worlds_grp], lag_ratio=0.25), run_time=1.8)
        self.play(Write(eq_det), run_time=1.1)
        self.play(Indicate(info_tex, color=B3_YELLOW), Indicate(worlds_grp[0][0], color=B3_YELLOW), run_time=1.3)
        self.finish_beat(d2, 5.5, 0.55)
        self.play(FadeOut(hdr, pub_box, pub_lbl, pub_cards, info_cloud, info_fill, info_tex, deck_back, blind_back, lock_lbl, arrows, worlds_grp, eq_det), run_time=0.7)

    # =========================================================================
    # ACT III: MULTI-THREADED 4-COLOR SO-ISMCTS & PUCT
    # =========================================================================
    def act3_ismcts(self, beats: list[dict]):
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART III", "4-Color Information-Set MCTS")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        # Build clean 3-level 4-player search tree
        root_pos = np.array([0.0, 2.05, 0.0])
        l1_xs = [-4.2, -1.4, 1.4, 4.2]
        l1_labels = ["Buy T2-3", "Take W+R+Blk", "Reserve T3", "Take 2 Red"]
        l1_visits = [780, 460, 240, 120]

        root_c = Circle(radius=0.34, fill_color="#090C14", fill_opacity=1, stroke_color=B3_YELLOW, stroke_width=3.2).move_to(root_pos)
        root_t = Text("P1", font="Helvetica", font_size=20, color=B3_YELLOW, weight="BOLD").move_to(root_pos)
        root_grp = VGroup(root_c, root_t)

        edges_1 = VGroup()
        nodes_1 = VGroup()
        lbls_1 = VGroup()
        edges_2 = VGroup()
        leaves = VGroup()
        leaf_bars = VGroup()

        for i, x in enumerate(l1_xs):
            p1 = np.array([x, 0.25, 0.0])
            w_edge = 1.8 + (l1_visits[i] / 780.0) * 5.0
            e1 = Line(root_pos + DOWN * 0.34, p1 + UP * 0.28, color=B3_YELLOW if i == 0 else B3_BLUE, stroke_width=w_edge, stroke_opacity=0.45 + 0.55 * (l1_visits[i] / 780.0))
            edges_1.add(e1)
            nc = Circle(radius=0.28, fill_color="#090C14", fill_opacity=1, stroke_color=B3_BLUE, stroke_width=2.6).move_to(p1)
            nt = Text("P2", font="Helvetica", font_size=16, color=B3_BLUE, weight="BOLD").move_to(p1)
            nodes_1.add(VGroup(nc, nt))
            lb = Text(f"{l1_labels[i]}", font="Helvetica", font_size=15, color=WHITE).next_to(nc, UP, buff=0.14)
            lbls_1.add(lb)

            for j, dx in enumerate([-0.68, 0.68]):
                p2 = np.array([x + dx, -1.25, 0.0])
                edges_2.add(Line(p1 + DOWN * 0.28, p2 + UP * 0.16, color=B3_BLUE, stroke_width=1.6, stroke_opacity=0.45))
                leaves.add(Dot(p2, radius=0.11, color=B3_GREEN))
                # 4-color win equity mini stacked bar beneath each leaf
                vals = [0.42 - i * 0.06, 0.26 + j * 0.05, 0.18 + i * 0.02, 0.14]
                sv = sum(vals)
                vals = [v / sv for v in vals]
                bw = 1.05
                ox = p2[0] - bw / 2
                bar_g = VGroup()
                for pi_idx, v in enumerate(vals):
                    seg = Rectangle(width=bw * v, height=0.16, fill_color=SEAT_COLS[pi_idx], fill_opacity=0.95, stroke_width=0)
                    seg.move_to(np.array([ox + (bw * v) / 2, p2[1] - 0.30, 0]))
                    bar_g.add(seg)
                    ox += bw * v
                leaf_bars.add(bar_g)

        speed_badge = Text("4 Threads • 1,600 Sims ≈ 10 ms", font="Helvetica", font_size=18, color=B3_GREEN).to_corner(UR, buff=0.55)

        self.play(GrowFromCenter(root_grp), FadeIn(speed_badge), run_time=0.8)
        self.play(LaggedStart(*[Create(e) for e in edges_1], lag_ratio=0.12), FadeIn(nodes_1, lbls_1), run_time=1.3)
        self.play(Create(edges_2), FadeIn(leaves), FadeIn(leaf_bars), run_time=1.2)

        # Animate glowing selection pulse down + 4-color value backprop up!
        pulse = Dot(root_pos, radius=0.12, color=WHITE)
        self.add(pulse)
        self.play(pulse.animate.move_to(edges_1[0].get_end()), run_time=0.55)
        self.play(pulse.animate.move_to(edges_2[0].get_end()), run_time=0.45)
        self.play(pulse.animate.set_color(B3_YELLOW).move_to(root_pos), run_time=0.65)
        self.remove(pulse)
        self.finish_beat(d1, 5.45, 0.45)

        # --- Beat 3.2: Color-Coded Computer Modern PUCT Equation ---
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

        q_box = SurroundingRectangle(puct_eq[1], color=B3_YELLOW, buff=0.07, stroke_width=2.0)
        u_box = SurroundingRectangle(VGroup(puct_eq[3], puct_eq[4]), color=B3_BLUE, buff=0.07, stroke_width=2.0)

        bar_box = SurroundingRectangle(leaf_bars[0], color=B3_YELLOW, buff=0.06, stroke_width=2.5)
        self.play(Write(puct_eq), run_time=2.0)
        self.play(Create(q_box), Indicate(edges_1[0], color=B3_YELLOW), run_time=1.2)
        self.play(ReplacementTransform(q_box, u_box), Indicate(nodes_1[1], color=B3_BLUE), Indicate(nodes_1[2], color=B3_BLUE), run_time=1.4)
        self.play(ReplacementTransform(u_box, bar_box), run_time=0.9)
        self.play(FadeOut(bar_box), run_time=0.4)
        self.finish_beat(d2, 5.9, 0.55)
        self.play(FadeOut(hdr, speed_badge, root_grp, edges_1, nodes_1, lbls_1, edges_2, leaves, leaf_bars, puct_eq), run_time=0.7)

    # =========================================================================
    # ACT IV: 4-PLAYER DCFR / REGRET-MATCHING+ & MIXED GTO
    # =========================================================================
    def act4_regret_gto(self, beats: list[dict]):
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART IV", "Regret-Matching+ & Unexploitable Mixing")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        # Two near-tied Turn 1 moves + skeptical Pi Creature
        box1 = RoundedRectangle(corner_radius=0.14, width=4.1, height=1.25, stroke_color=B3_YELLOW, fill_color="#111827", fill_opacity=0.88).move_to(LEFT * 2.5 + UP * 0.7)
        t1 = VGroup(
            Text("Take White + Red + Black", font="Helvetica", font_size=19, color=B3_YELLOW, weight="BOLD"),
            Text("Win EV: 26.4%  •  Pure = 100%", font="Helvetica", font_size=16, color=B3_MUTED),
        ).arrange(DOWN, buff=0.14).move_to(box1)

        box2 = RoundedRectangle(corner_radius=0.14, width=4.1, height=1.25, stroke_color=B3_BLUE, fill_color="#111827", fill_opacity=0.88).move_to(RIGHT * 2.5 + UP * 0.7)
        t2 = VGroup(
            Text("Take Blue + Red + Black", font="Helvetica", font_size=19, color=B3_BLUE, weight="BOLD"),
            Text("Win EV: 26.2%  •  Pure = 0%", font="Helvetica", font_size=16, color=B3_MUTED),
        ).arrange(DOWN, buff=0.14).move_to(box2)

        vs_lbl = Text("ΔEV = 0.2%", font="Georgia", font_size=22, color=B3_RED).move_to(UP * 0.7)
        pi = PiCreature(color=B3_BLUE, mood="confused", look_at=UP, scale_factor=0.72).move_to(DOWN * 1.45 + LEFT * 2.8)
        bub = thought_bubble("If I ALWAYS take W+R+K,\nopponents will block my Red!", pi, direction=RIGHT, color=B3_RED)

        self.play(FadeIn(box1, t1, shift=RIGHT * 0.2), FadeIn(box2, t2, shift=LEFT * 0.2), Write(vs_lbl), run_time=1.4)
        self.play(FadeIn(pi, shift=UP * 0.2), FadeIn(bub), run_time=1.2)
        self.finish_beat(d1, 3.1, 0.45)

        self.play(FadeOut(box1, t1, box2, t2, vs_lbl, pi, bub), run_time=0.6)

        # --- Beat 4.2: Animated DCFR Convergence Plot + Regret-Matching+ Formula ---
        d2 = self.start_beat(beats[1])
        ax = Axes(
            x_range=[0, 400, 100],
            y_range=[0, 1.0, 0.25],
            x_length=6.6,
            y_length=3.55,
            axis_config={"color": B3_MUTED, "include_tip": False, "stroke_width": 2.0},
        ).move_to(LEFT * 1.7 + DOWN * 0.15)
        x_lbl = Text("DCFR Iterations (t)", font="Helvetica", font_size=16, color=B3_MUTED).next_to(ax.x_axis, DOWN, buff=0.22)
        y_lbl = Text("GTO Freq σ̄(a)", font="Helvetica", font_size=16, color=B3_MUTED).next_to(ax.y_axis, UP, buff=0.15)

        # Compute realistic DCFR convergence trajectories
        ts = np.linspace(1, 400, 120)
        c_best = 0.25 + 0.43 * (1 - np.exp(-ts / 55.0)) + 0.03 * np.sin(ts / 14.0) * np.exp(-ts / 90.0)
        c_alt1 = 0.25 - 0.11 * (1 - np.exp(-ts / 60.0)) - 0.025 * np.sin(ts / 14.0) * np.exp(-ts / 90.0)
        c_alt2 = 0.25 - 0.15 * (1 - np.exp(-ts / 52.0))
        c_weak = np.clip(1.0 - c_best - c_alt1 - c_alt2, 0.01, 0.3)

        def curve_from(arr, col, width=3.2):
            pts = [ax.c2p(ts[k], arr[k]) for k in range(len(ts))]
            g = VGroup()
            for k in range(len(pts) - 1):
                g.add(Line(pts[k], pts[k + 1], color=col, stroke_width=width))
            return g

        g1 = curve_from(c_best, B3_YELLOW, 3.6)
        g2 = curve_from(c_alt1, B3_BLUE, 2.8)
        g3 = curve_from(c_alt2, B3_GREEN, 2.4)
        g4 = curve_from(c_weak, B3_RED, 2.0)

        # Right-hand Equilibrium Summary Box
        eq_box = RoundedRectangle(corner_radius=0.14, width=3.8, height=3.25, stroke_color=B3_YELLOW, stroke_width=2.0, fill_color="#111827", fill_opacity=0.88).move_to(RIGHT * 4.2 + DOWN * 0.1)
        eq_title = Text("Converged GTO Mix", font="Helvetica", font_size=18, color=B3_YELLOW, weight="BOLD").next_to(eq_box.get_top(), DOWN, buff=0.22)
        rows = VGroup(
            Text("White + Red + Black   68.0%", font="Helvetica", font_size=15, color=B3_YELLOW),
            Text("Blue + Red + Black    14.0%", font="Helvetica", font_size=15, color=B3_BLUE),
            Text("White + Blue + Green  10.0%", font="Helvetica", font_size=15, color=B3_GREEN),
            Text("Reserve Tier 3-2       8.0%", font="Helvetica", font_size=15, color=B3_RED),
        ).arrange(DOWN, buff=0.22, aligned_edge=LEFT).next_to(eq_title, DOWN, buff=0.28)

        eps_val = ValueTracker(4.20)
        eps_mob = always_redraw(
            lambda: Text(f"ε-Nash Gap: {eps_val.get_value():.2f}%", font="Helvetica", font_size=18, color=B3_GREEN, weight="BOLD").next_to(eq_box.get_bottom(), UP, buff=0.25)
        )

        rm_left = cm_tex_parts(
            [
                (r"R^+(a)", B3_YELLOW),
                (r"\leftarrow \max(0,\; \gamma R^+(a) +", WHITE),
                (r"u(a) - u(\sigma)", B3_BLUE),
                (r")", WHITE),
            ],
            height=0.44,
            buff=0.09,
        )
        rm_right = cm_tex(r"\sigma(a) \propto R^+(a)", color=B3_GREEN, height=0.44)
        rm_eq = VGroup(rm_left, rm_right).arrange(RIGHT, buff=0.52).to_edge(DOWN, buff=0.34)
        if rm_eq.width > 11.6:
            rm_eq.scale_to_fit_width(11.6)

        self.play(Create(ax), FadeIn(x_lbl, y_lbl), Write(rm_eq), run_time=1.4)
        self.play(
            Create(g1), Create(g2), Create(g3), Create(g4),
            FadeIn(eq_box, eq_title, rows, eps_mob),
            eps_val.animate.set_value(0.11),
            run_time=3.8,
            rate_func=rate_functions.smooth,
        )
        self.play(Indicate(eps_mob, color=B3_YELLOW), run_time=1.0)
        self.finish_beat(d2, 6.2, 0.55)
        self.play(FadeOut(hdr, ax, x_lbl, y_lbl, g1, g2, g3, g4, eq_box, eq_title, rows, eps_mob, rm_eq), run_time=0.7)

    # =========================================================================
    # ACT V: TAMING ALL 4 EXPANSIONS (MICRO-PHASES) & EXACT MAX^N ENDGAME
    # =========================================================================
    def act5_expansions_endgame(self, beats: list[dict]):
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART V", "All 4 Expansions & Exact Maxⁿ Endgame")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        # Show combinatorial explosion in crimson
        exp_items = VGroup(
            Text("18 Buys", font="Helvetica", font_size=22, color=B3_YELLOW),
            cm_tex(r"\times", WHITE, 0.32),
            Text("6 Cascades", font="Helvetica", font_size=22, color=B3_RED),
            cm_tex(r"\times", WHITE, 0.32),
            Text("5 Satchels", font="Helvetica", font_size=22, color=B3_PURPLE),
            cm_tex(r"\times", WHITE, 0.32),
            Text("5 TP Gems", font="Helvetica", font_size=22, color=B3_GREEN),
            cm_tex(r"\times", WHITE, 0.32),
            Text("18 Strongholds", font="Helvetica", font_size=22, color=B3_BLUE),
        ).arrange(RIGHT, buff=0.18).move_to(UP * 0.75)

        boom = cm_tex(r"\approx 30,000\;\mathrm{compound\;actions / turn}", color=B3_RED, height=0.50).move_to(DOWN * 0.65)
        boom_box = SurroundingRectangle(boom, color=B3_RED, buff=0.18, stroke_width=2.5)

        self.play(LaggedStart(*[FadeIn(x, shift=UP * 0.2) for x in exp_items], lag_ratio=0.1), run_time=1.6)
        self.play(Write(boom), Create(boom_box), run_time=1.3)
        self.finish_beat(d1, 3.4, 0.4)

        # --- Beat 5.2: Morph Explosion into Clean Sequential Micro-Phases ---
        d2 = self.start_beat(beats[1])
        phases_txt = ["Main\nBuy", "Orient\nSatchel", "Free\nCascade", "TP Bonus\nGem", "Stronghold\nTower", "3/3\nConquest"]
        phase_nodes = VGroup()
        phase_arrows = VGroup()
        for i, pt in enumerate(phases_txt):
            col = SEAT_COLS[i % 4] if i < 4 else B3_YELLOW
            r = RoundedRectangle(corner_radius=0.12, width=1.65, height=1.15, stroke_color=col, stroke_width=2.5, fill_color="#111827", fill_opacity=0.92)
            t = Text(pt, font="Helvetica", font_size=16, color=WHITE, weight="BOLD")
            phase_nodes.add(VGroup(r, t))
        phase_nodes.arrange(RIGHT, buff=0.42).move_to(UP * 0.15)
        for i in range(len(phase_nodes) - 1):
            phase_arrows.add(
                Line(phase_nodes[i].get_right(), phase_nodes[i + 1].get_left(), color=B3_BLUE, stroke_width=2.6).add_tip(tip_length=0.15)
            )

        clean_stat = cm_tex_parts(
            [(r"30,000", B3_RED), (r"\longrightarrow", WHITE), (r"\sim 25\;\mathrm{branches / step}", B3_GREEN)],
            height=0.48,
        ).move_to(DOWN * 1.55)

        self.play(
            ReplacementTransform(exp_items, phase_nodes),
            Create(phase_arrows),
            ReplacementTransform(VGroup(boom, boom_box), clean_stat),
            run_time=1.6,
        )
        # Light up micro-phase sequence cleanly left to right
        for node in phase_nodes:
            self.play(Indicate(node, color=B3_YELLOW, scale_factor=1.08), run_time=0.45)
        self.finish_beat(d2, 4.3, 0.45)

        self.play(FadeOut(phase_nodes, phase_arrows, clean_stat), run_time=0.6)

        # --- Beat 5.3: Exact Max^n Shallow Upper-Bound Pruning ---
        d3 = self.start_beat(beats[2])
        root_p = np.array([0.0, 1.8, 0.0])
        root_m = VGroup(
            Circle(radius=0.38, fill_color="#090C14", fill_opacity=1, stroke_color=B3_YELLOW, stroke_width=3),
            Text("Maxⁿ", font="Georgia", font_size=19, color=B3_YELLOW, weight="BOLD"),
        ).move_to(root_p)

        br_specs = [
            (-4.2, "Buy T3-1 (15 VP)", "1.00 FORCED WIN!", B3_GREEN, True),
            (-1.4, "Buy T2-4 (14 VP)", "PRUNED", B3_RED, False),
            (1.4, "Reserve T3-2", "PRUNED", B3_RED, False),
            (4.2, "Take Gems", "PRUNED", B3_RED, False),
        ]
        br_edges = VGroup()
        br_cards = VGroup()
        pruned_marks = VGroup()

        for bx, act_txt, res_txt, col, is_win in br_specs:
            bp = np.array([bx, -0.35, 0.0])
            e = Line(root_p + DOWN * 0.38, bp + UP * 0.55, color=B3_BLUE, stroke_width=2.4)
            br_edges.add(e)
            box = RoundedRectangle(corner_radius=0.12, width=2.35, height=1.1, stroke_color=B3_BLUE, stroke_width=2.2, fill_color="#111827", fill_opacity=0.9).move_to(bp)
            at = Text(act_txt, font="Helvetica", font_size=15, color=WHITE, weight="BOLD").move_to(bp + UP * 0.22)
            rt = Text(res_txt, font="Helvetica", font_size=15, color=col, weight="BOLD").move_to(bp + DOWN * 0.22)
            br_cards.add(VGroup(box, at, rt))
            if not is_win:
                mid = e.get_center()
                slash1 = Line(mid + UL * 0.22, mid - UL * 0.22, color=B3_RED, stroke_width=4)
                slash2 = Line(mid + UR * 0.22, mid - UR * 0.22, color=B3_RED, stroke_width=4)
                pruned_marks.add(VGroup(slash1, slash2))

        eg_eq = cm_tex_parts(
            [(r"\sum_{i=1}^{4} u_i = 1", B3_BLUE), (r"\Longrightarrow", WHITE), (r"u_p(a) = 1.0\;\mathrm{prunes\;siblings}", B3_GREEN)],
            height=0.46,
        ).to_edge(DOWN, buff=0.42)

        self.play(
            GrowFromCenter(root_m),
            Create(br_edges),
            *[FadeIn(c[0], c[1]) for c in br_cards],
            Write(eg_eq),
            run_time=1.5,
        )
        # First branch hits 1.00 Forced Win -> lights green -> slashes remaining 3 branches in crimson!
        self.play(
            br_edges[0].animate.set_color(B3_GREEN).set_stroke(width=5.0),
            br_cards[0][0].animate.set_stroke(B3_GREEN, width=3.5),
            FadeIn(br_cards[0][2]),
            run_time=1.0,
        )
        self.play(
            *[br_edges[k].animate.set_color(B3_RED).set_stroke(opacity=0.35) for k in range(1, 4)],
            *[br_cards[k][0].animate.set_stroke(B3_RED, opacity=0.45) for k in range(1, 4)],
            *[FadeIn(br_cards[k][2]) for k in range(1, 4)],
            Create(pruned_marks),
            run_time=1.4,
        )
        self.finish_beat(d3, 4.5, 0.55)
        self.play(FadeOut(hdr, root_m, br_edges, br_cards, pruned_marks, eg_eq), run_time=0.7)

    # =========================================================================
    # ACT VI: RUST × PYTORCH SELF-PLAY NEURAL NETWORK & CLOSING
    # =========================================================================
    def act6_selfplay_outro(self, beats: list[dict]):
        d1 = self.start_beat(beats[0])
        hdr = self.section_banner("PART VI", "Closing the Loop: Rust × PyTorch Self-Play")
        self.play(FadeIn(hdr, shift=DOWN * 0.15), run_time=0.5)

        # Neural Architecture Diagram (224 -> 2x ResBlock(256) -> 3 Heads)
        col_xs = [-4.6, -2.0, 0.5]
        col_names = ["224 Board\nFeatures", "ResBlock 1\n(256)", "ResBlock 2\n(256)"]
        col_cols = [B3_BLUE, B3_PURPLE, B3_PURPLE]
        layer_dots = []
        layer_lbls = VGroup()

        for lx, lname, lcol in zip(col_xs, col_names, col_cols):
            dots = VGroup(*[Dot(np.array([lx, 1.35 - i * 0.54, 0]), radius=0.10, color=lcol) for i in range(6)])
            layer_dots.append(dots)
            layer_lbls.add(Text(lname, font="Helvetica", font_size=15, color=WHITE).next_to(dots, DOWN, buff=0.25))

        synapses = VGroup()
        for l in range(2):
            for da in layer_dots[l]:
                for db in layer_dots[l + 1]:
                    synapses.add(Line(da.get_center(), db.get_center(), color=B3_PURPLE, stroke_width=0.9, stroke_opacity=0.22))

        head_specs = [
            (1.35, "Policy Head (256)", B3_YELLOW),
            (0.0, "4p Value [P1..P4]", B3_GREEN),
            (-1.35, "Deep CFR Regrets", B3_RED),
        ]
        heads = VGroup()
        head_edges = VGroup()
        for hy, hname, hcol in head_specs:
            hb = RoundedRectangle(corner_radius=0.12, width=3.2, height=0.78, stroke_color=hcol, stroke_width=2.4, fill_color="#111827", fill_opacity=0.92).move_to(np.array([4.15, hy, 0]))
            ht = Text(hname, font="Helvetica", font_size=17, color=hcol, weight="BOLD").move_to(hb)
            heads.add(VGroup(hb, ht))
            for da in layer_dots[-1]:
                head_edges.add(Line(da.get_center(), hb.get_left(), color=hcol, stroke_width=1.0, stroke_opacity=0.25))

        loss_eq = cm_tex_parts(
            [
                (r"\mathcal{L} =", WHITE),
                (r"\mathrm{CE}(\pi, \hat{p})", B3_YELLOW),
                (r"+ 1.5\,\mathrm{KL}(z_4, \hat{v})", B3_GREEN),
                (r"+ 0.5\,\mathrm{L1}(r_{\mathrm{CFR}}, \hat{r})", B3_RED),
            ],
            height=0.46,
            buff=0.12,
        ).to_edge(DOWN, buff=0.40)

        self.play(
            LaggedStart(*[FadeIn(d) for d in layer_dots], lag_ratio=0.18),
            FadeIn(layer_lbls),
            Create(synapses),
            run_time=1.8,
        )
        self.play(Create(head_edges), LaggedStart(*[FadeIn(h, shift=RIGHT * 0.25) for h in heads], lag_ratio=0.18), run_time=1.5)
        self.play(Write(loss_eq), run_time=1.5)

        # Animate glowing forward pass packet traveling across the ResNet into all 3 heads!
        orbs = VGroup(*[Dot(layer_dots[0][i].get_center(), radius=0.09, color=B3_YELLOW) for i in [1, 3, 4]])
        self.add(orbs)
        self.play(*[orbs[k].animate.move_to(layer_dots[1][k + 1].get_center()) for k in range(3)], run_time=0.6)
        self.play(*[orbs[k].animate.move_to(layer_dots[2][k + 1].get_center()) for k in range(3)], run_time=0.6)
        self.play(*[orbs[k].animate.move_to(heads[k].get_left()) for k in range(3)], run_time=0.6)
        self.play(FadeOut(orbs), *[Indicate(h, scale_factor=1.05) for h in heads], run_time=0.9)
        self.finish_beat(d1, 8.0, 0.5)

        # --- Beat 6.2: Closing Title Card + Celebrating Pi Creature ---
        d2 = self.start_beat(beats[1])
        self.play(FadeOut(hdr, *layer_dots, layer_lbls, synapses, head_edges, heads, loss_eq), run_time=0.8)

        pillars = VGroup(
            Text("SO-ISMCTS", font="Helvetica", font_size=22, color=B3_BLUE, weight="BOLD"),
            Text("4p DCFR / RM+", font="Helvetica", font_size=22, color=B3_YELLOW, weight="BOLD"),
            Text("Exact Maxⁿ Endgame", font="Helvetica", font_size=22, color=B3_GREEN, weight="BOLD"),
            Text("PyTorch Self-Play", font="Helvetica", font_size=22, color=B3_PURPLE, weight="BOLD"),
        ).arrange(RIGHT, buff=0.55).shift(UP * 1.45)

        diamond = Polygon(UP * 0.55, RIGHT * 0.42, DOWN * 0.55, LEFT * 0.42, fill_color=B3_YELLOW, fill_opacity=0.9, stroke_color=WHITE, stroke_width=2.5).shift(UP * 0.05)
        end_title = Text("Splendor GTO Studio", font="Georgia", font_size=46, color=WHITE).next_to(diamond, DOWN, buff=0.35)
        end_sub = Text("4 Players • Base + Cities + Trading Posts + Orient + Strongholds", font="Helvetica", font_size=20, color=B3_MUTED).next_to(end_title, DOWN, buff=0.22)
        pi_win = PiCreature(color=B3_BLUE, mood="hooray", look_at=UP + LEFT, scale_factor=0.72).to_corner(DOWN + RIGHT, buff=0.6)

        self.play(LaggedStart(*[FadeIn(p, shift=DOWN * 0.2) for p in pillars], lag_ratio=0.16), run_time=1.3)
        self.play(
            ReplacementTransform(pillars, diamond),
            Write(end_title),
            FadeIn(end_sub, shift=UP * 0.15),
            FadeIn(pi_win, shift=UP * 0.25),
            run_time=1.8,
        )
        self.finish_beat(d2, 3.9, 1.4)
        self.play(FadeOut(diamond, end_title, end_sub, pi_win, self.grid), run_time=1.1)
