"""Mesin sortir kopi: hopper, saringan bergetar, roller, dua bak."""
from __future__ import annotations

import math

import cairo

from art import colors as C
from . import common as D
from . import coffee_materials as M
from art.pixel.image import draw_png


def draw_sorting_machine(ctx: cairo.Context, x: float, y: float,
                         shake: float = 0.0, roller_angle: float = 0.0,
                         running: bool = False, t: float = 0.0,
                         grades: dict[str, int] | None = None,
                         scale: float = 1.0) -> None:
    """Mesin sortir 64x76 (~2,7 m dengan hopper); x,y = kiri-atas."""
    grades = grades or {"A": 1, "B": 1, "C": 1}
    reject_ratio = grades.get("C", 0) / max(1, sum(grades.values()))
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    draw_png(ctx, "sorting_machine", 0, 0)
    for i in range(3):
        M.draw_cherry(ctx, 26 + i * 6, 4, 0.7 + i * 0.1, 2.2)
    # Saringan bergetar.
    ctx.save()
    ctx.translate(shake * 0.5, 0)
    D.box(ctx, 6, 30, 44, 8, C.PX_METAL_DARK, 2)
    for i in range(5):
        D.rect(ctx, 10 + i * 8, 32, 2, 4, C.PX_METAL_LIGHT)
    if running:
        for i in range(4):
            phase = (t * 0.55 + i / 4) % 1.0
            M.draw_cherry(ctx, 10 + phase * 36, 28, 0.55 + i * 0.1, 2.0)
    ctx.restore()
    # Roller pemisah.
    ctx.save()
    ctx.translate(54, 42)
    ctx.rotate(roller_angle)
    D.circle(ctx, 0, 0, 6, C.PX_METAL, 1.0, C.PX_OUTLINE, 1.0)
    D.line(ctx, -5, 0, 5, 0, C.PX_METAL_DARK, 2.0)
    ctx.restore()
    D.circle(ctx, 10, 46, 3, (0.30, 0.78, 0.34) if running
             else (0.52, 0.52, 0.50))
    for i in range(3):
        M.draw_cherry(ctx, 10 + i * 6, 52, 0.86, 2.0)
    for i in range(max(1, int(1 + reject_ratio * 3))):
        M.draw_cherry(ctx, 42 + i * 6, 52, 0.36, 2.0)
    ctx.restore()


def _sorting_body(ctx: cairo.Context) -> None:
    """Sumber bake ``sorting_machine.png``: rangka, hopper, bak (statis)."""
    for fx in (6, 54):  # kaki
        D.rect(ctx, fx, 60, 4, 16, C.PX_METAL_DARK)
    D.metal(ctx, 2, 24, 60, 30, 3)
    D.poly(ctx, [(14, 0), (50, 0), (44, 24), (20, 24)], C.PX_METAL, 1.0,
           C.PX_OUTLINE, 1.0)
    D.rect(ctx, 18, 2, 28, 4, C.PX_METAL_DARK)
    D.box(ctx, 4, 52, 24, 12, C.PX_WOOD, 2)     # bak baik
    D.box(ctx, 36, 52, 24, 12, C.PX_WOOD_DARK, 2)  # bak reject
