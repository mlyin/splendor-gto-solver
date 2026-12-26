"""
Expressive 3Blue1Brown-inspired Pi-Creature vector avatar for Manim scenes.
Supports gaze direction and emotional expressions ('plain', 'confused', 'thinking', 'hooray').
"""

from __future__ import annotations

import numpy as np
from manim import (
    Arc,
    Circle,
    DOWN,
    LEFT,
    Line,
    RIGHT,
    RoundedRectangle,
    Text,
    UP,
    VGroup,
    WHITE,
    BLACK,
    ORIGIN,
)
from tex_svg import cm_tex


class PiCreature(VGroup):
    def __init__(
        self,
        color: str = "#3B82F6",
        mood: str = "plain",
        look_at=RIGHT + UP * 0.3,
        scale_factor: float = 0.72,
    ):
        super().__init__()
        self.body_color = color

        # Stylized Computer Modern π body
        body = cm_tex(r"\pi", color=color, height=1.85)
        body.set_stroke(color="#1E3A8A", width=1.8, opacity=0.7)

        # Two expressive eyes positioned on the π crossbar
        eye_y = body.get_top()[1] - 0.36
        eye_l_pos = np.array([-0.24, eye_y, 0.0])
        eye_r_pos = np.array([0.24, eye_y, 0.0])

        white_l = Circle(radius=0.17, color=WHITE, fill_opacity=1.0, stroke_color="#0F172A", stroke_width=2.0).move_to(eye_l_pos)
        white_r = Circle(radius=0.17, color=WHITE, fill_opacity=1.0, stroke_color="#0F172A", stroke_width=2.0).move_to(eye_r_pos)

        # Normalize look direction for pupils
        d = np.array(look_at, dtype=float)
        norm = np.linalg.norm(d[:2])
        offset = (d[:2] / norm) * 0.065 if norm > 1e-6 else np.array([0.04, 0.02])
        offset3 = np.array([offset[0], offset[1], 0.0])

        pupil_l = Circle(radius=0.075, color=BLACK, fill_opacity=1.0, stroke_width=0).move_to(eye_l_pos + offset3)
        pupil_r = Circle(radius=0.075, color=BLACK, fill_opacity=1.0, stroke_width=0).move_to(eye_r_pos + offset3)
        glint_l = Circle(radius=0.024, color=WHITE, fill_opacity=1.0, stroke_width=0).move_to(eye_l_pos + offset3 + np.array([0.025, 0.025, 0]))
        glint_r = Circle(radius=0.024, color=WHITE, fill_opacity=1.0, stroke_width=0).move_to(eye_r_pos + offset3 + np.array([0.025, 0.025, 0]))

        # Eyebrows / eyelids by mood
        brows = VGroup()
        if mood == "confused":
            b1 = Line(eye_l_pos + np.array([-0.18, 0.18, 0]), eye_l_pos + np.array([0.14, 0.27, 0]), color=WHITE, stroke_width=3)
            b2 = Line(eye_r_pos + np.array([-0.14, 0.28, 0]), eye_r_pos + np.array([0.18, 0.14, 0]), color=WHITE, stroke_width=3)
            brows.add(b1, b2)
        elif mood == "thinking":
            b1 = Line(eye_l_pos + np.array([-0.16, 0.22, 0]), eye_l_pos + np.array([0.16, 0.20, 0]), color=WHITE, stroke_width=3)
            b2 = Line(eye_r_pos + np.array([-0.16, 0.24, 0]), eye_r_pos + np.array([0.16, 0.28, 0]), color=WHITE, stroke_width=3)
            brows.add(b1, b2)
        elif mood == "hooray":
            b1 = Arc(radius=0.16, start_angle=0.25 * np.pi, angle=0.5 * np.pi, color="#F4D03F", stroke_width=3).move_to(eye_l_pos + UP * 0.24)
            b2 = Arc(radius=0.16, start_angle=0.25 * np.pi, angle=0.5 * np.pi, color="#F4D03F", stroke_width=3).move_to(eye_r_pos + UP * 0.24)
            brows.add(b1, b2)

        # Mouth
        mouth_y = eye_y - 0.34
        if mood == "hooray":
            mouth = Arc(radius=0.18, start_angle=np.pi * 1.12, angle=np.pi * 0.76, color=WHITE, stroke_width=3.2).move_to([0, mouth_y + 0.05, 0])
        elif mood == "confused":
            mouth = Arc(radius=0.15, start_angle=np.pi * 0.15, angle=np.pi * 0.7, color=WHITE, stroke_width=2.8).move_to([0, mouth_y - 0.04, 0])
        elif mood == "thinking":
            mouth = Line([-0.12, mouth_y, 0], [0.12, mouth_y + 0.04, 0], color=WHITE, stroke_width=2.8)
        else:
            mouth = Arc(radius=0.16, start_angle=np.pi * 1.15, angle=np.pi * 0.7, color=WHITE, stroke_width=2.8).move_to([0, mouth_y + 0.04, 0])

        self.add(body, white_l, white_r, pupil_l, pupil_r, glint_l, glint_r, brows, mouth)
        self.scale(scale_factor)


def thought_bubble(text: str, anchor_mob, direction=UP + RIGHT, color="#58C4DD") -> VGroup:
    """Clean minimal 3b1b thought/question bubble anchored near a PiCreature."""
    lbl = Text(text, font="Helvetica", font_size=20, color=WHITE)
    box = RoundedRectangle(
        corner_radius=0.18,
        width=lbl.width + 0.44,
        height=lbl.height + 0.28,
        fill_color="#0F172A",
        fill_opacity=0.92,
        stroke_color=color,
        stroke_width=2.0,
    )
    lbl.move_to(box.get_center())
    bub = VGroup(box, lbl)
    bub.next_to(anchor_mob, direction, buff=0.22)
    d1 = Circle(radius=0.05, fill_color="#0F172A", fill_opacity=0.95, stroke_color=color, stroke_width=1.5)
    d2 = Circle(radius=0.032, fill_color="#0F172A", fill_opacity=0.95, stroke_color=color, stroke_width=1.5)
    v = bub.get_corner(DOWN + LEFT) - anchor_mob.get_top()
    d1.move_to(anchor_mob.get_top() + v * 0.62)
    d2.move_to(anchor_mob.get_top() + v * 0.34)
    return VGroup(d2, d1, bub)
