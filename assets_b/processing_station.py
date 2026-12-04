"""Stasiun kupas dan pengeringan: pulping, fermentasi/cuci, pengering, hulling."""
from __future__ import annotations

import math

import cairo

from docs import colors as C
from . import common as D
from . import coffee_materials as M
from .effects import draw_airflow, draw_water_wave


def _indicator(ctx: cairo.Context, x: float, y: float, active: bool,
               t: float = 0.0) -> None:
    color = (0.31, 0.82, 0.37) if active else (0.48, 0.49, 0.46)
    D.circle(ctx, x, y, 3.0, color)
    if active:
        D.circle(ctx, x, y, 6.0, color, 0.20)


def draw_processing_station(ctx: cairo.Context, x: float, y: float,
                            pulper_angle: float = 0.0,
                            huller_angle: float = 0.0,
                            fan_angle: float = 0.0,
                            water_phase: float = 0.0,
                            beans_color: tuple[float, float, float] | None = None,
                            active: set[str] | None = None,
                            t: float = 0.0,
                            scale: float = 1.0) -> None:
    """Stasiun 360x215; x,y adalah sudut kiri-atas."""
    active = active or set()
    beans_color = beans_color or C.BEAN_GREEN

    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)

    # Alas dan bayangan.
    D.ellipse(ctx, 180, 202, 176, 9, C.SHADOW, 0.16)
    D.box(ctx, 0, 190, 360, 14, (0.42, 0.44, 0.42), 5)
    D.rect(ctx, 4, 192, 352, 3, (0.60, 0.62, 0.58), 0.7)

    # ------------------------------------------------ 1. Pulping unit (0-84)
    D.metal(ctx, 2, 40, 82, 150, 5)
    D.poly(ctx, [(16, 0), (70, 0), (62, 42), (24, 42)],
           (0.47, 0.50, 0.50), 1.0, C.OUTLINE, 1.1)
    D.poly(ctx, [(22, 5), (64, 5), (58, 36), (28, 36)],
           (0.29, 0.32, 0.32))
    for i in range(4):
        M.draw_parchment(ctx, 32 + (i % 3) * 11, 28 - (i // 3) * 8, 3.0)
    # Drum pulper.
    ctx.save()
    ctx.translate(42, 80)
    ctx.rotate(pulper_angle)
    D.circle(ctx, 0, 0, 24, (0.55, 0.57, 0.56), 1.0, C.OUTLINE, 1.3)
    D.circle(ctx, 0, 0, 19, (0.35, 0.38, 0.38))
    for i in range(6):
        a = i * math.tau / 6
        D.line(ctx, math.cos(a) * 7, math.sin(a) * 7,
               math.cos(a) * 17, math.sin(a) * 17,
               (0.72, 0.74, 0.70), 2.0)
    ctx.restore()
    D.circle(ctx, 42, 80, 5, (0.30, 0.32, 0.32))
    # Saluran pulp dan hasil.
    D.poly(ctx, [(24, 102), (38, 102), (30, 148), (14, 148)],
           (0.54, 0.39, 0.22), 1.0, C.OUTLINE, 1.0)
    D.poly(ctx, [(58, 102), (70, 102), (76, 148), (62, 148)],
           (0.46, 0.38, 0.24), 1.0, C.OUTLINE, 1.0)
    for i in range(3):
        M.draw_parchment(ctx, 22 + i * 3, 116 + i * 10, 2.8)
    D.box(ctx, 8, 152, 34, 30, (0.44, 0.32, 0.20), 3)
    D.box(ctx, 54, 152, 28, 30, (0.50, 0.38, 0.24), 3)
    _indicator(ctx, 12, 50, "pulping" in active)
    D.text(ctx, 42, 210, "PULPING", 6.2, (0.90, 0.87, 0.76), True, "center")

    # ------------------------------------ 2. Fermentasi dan pencucian (88-184)
    D.metal(ctx, 88, 54, 96, 136, 5)
    # Bak fermentasi.
    D.box(ctx, 92, 62, 42, 74, (0.55, 0.38, 0.24), 4)
    D.rect(ctx, 96, 66, 34, 58, (0.31, 0.22, 0.14))
    draw_water_wave(ctx, 96, 74, 34, 42, water_phase)
    D.line(ctx, 92, 72, 134, 72, (0.68, 0.50, 0.30), 2.0)
    for i in range(4):
        M.draw_parchment(ctx, 102 + (i % 2) * 12, 104 - (i // 2) * 9, 3.0)
    # Bak cuci.
    D.box(ctx, 138, 70, 42, 66, (0.50, 0.55, 0.55), 4)
    D.rect(ctx, 142, 74, 34, 50, (0.28, 0.38, 0.42))
    draw_water_wave(ctx, 142, 82, 34, 34, water_phase + 0.7)
    D.line(ctx, 134, 80, 142, 80, (0.55, 0.58, 0.56), 3.0)
    # Pipa air dan buang.
    D.line(ctx, 160, 58, 160, 70, (0.48, 0.58, 0.60), 4.0)
    D.line(ctx, 176, 104, 184, 104, (0.48, 0.58, 0.60), 4.0)
    D.line(ctx, 176, 128, 184, 134, (0.44, 0.44, 0.40), 3.0)
    D.box(ctx, 92, 150, 88, 32, (0.42, 0.30, 0.19), 3)
    D.text(ctx, 136, 170, "FERMENTASI", 5.5, (0.83, 0.78, 0.66),
           True, "center")
    _indicator(ctx, 176, 60, "washing" in active, t)
    D.text(ctx, 136, 210, "FERMENTASI & CUCI", 6.2,
           (0.90, 0.87, 0.76), True, "center")

    # ------------------------------------------------ 3. Pengeringan (188-286)
    D.metal(ctx, 188, 34, 98, 156, 5)
    D.box(ctx, 194, 42, 86, 92, (0.64, 0.68, 0.65), 4)
    D.rect(ctx, 200, 48, 74, 80, (0.38, 0.50, 0.53), 0.85)
    # Rak/tray.
    for row in range(3):
        ry = 60 + row * 20
        D.rect(ctx, 204, ry, 66, 4, (0.60, 0.48, 0.32))
        for i in range(5):
            D.ellipse(ctx, 210 + i * 13, ry - 3, 4.0, 2.6, beans_color,
                      0.95, C.OUTLINE, 0.7)
    # Kipas.
    ctx.save()
    ctx.translate(214, 148)
    ctx.rotate(fan_angle)
    D.circle(ctx, 0, 0, 13, (0.42, 0.45, 0.44), 1.0, C.OUTLINE, 1.1)
    for i in range(4):
        a = i * math.tau / 4
        D.poly(ctx, [(0, 0), (math.cos(a) * 11, math.sin(a) * 11),
                     (math.cos(a + 0.5) * 8, math.sin(a + 0.5) * 8)],
               (0.74, 0.77, 0.73))
    ctx.restore()
    D.circle(ctx, 214, 148, 3, (0.28, 0.30, 0.30))
    # Ventilasi dan aliran udara.
    for i in range(3):
        D.rect(ctx, 258, 58 + i * 14, 14, 4, (0.42, 0.44, 0.42))
    if "drying" in active:
        draw_airflow(ctx, 228, 150, t, 48, 24, 4)
        _indicator(ctx, 278, 44, True, t)
    else:
        _indicator(ctx, 278, 44, False)
    D.box(ctx, 194, 152, 86, 28, (0.45, 0.36, 0.24), 3)
    D.text(ctx, 237, 170, "PENGERING", 5.6, (0.83, 0.78, 0.66),
           True, "center")
    D.text(ctx, 237, 210, "PENGERINGAN", 6.2, (0.90, 0.87, 0.76),
           True, "center")

    # --------------------------------------------------- 4. Hulling (290-360)
    D.metal(ctx, 290, 42, 70, 148, 5)
    D.poly(ctx, [(300, 0), (350, 0), (344, 40), (306, 40)],
           (0.48, 0.51, 0.50), 1.0, C.OUTLINE, 1.1)
    D.poly(ctx, [(305, 5), (345, 5), (340, 34), (310, 34)],
           (0.30, 0.32, 0.32))
    ctx.save()
    ctx.translate(324, 80)
    ctx.rotate(huller_angle)
    D.circle(ctx, 0, 0, 20, (0.56, 0.58, 0.57), 1.0, C.OUTLINE, 1.2)
    D.circle(ctx, 0, 0, 15, (0.36, 0.39, 0.38))
    for i in range(5):
        a = i * math.tau / 5
        D.line(ctx, math.cos(a) * 5, math.sin(a) * 5,
               math.cos(a) * 14, math.sin(a) * 14,
               (0.72, 0.74, 0.70), 1.8)
    ctx.restore()
    D.circle(ctx, 324, 80, 4, (0.30, 0.32, 0.32))
    # Saluran kulit tanduk dan green beans.
    D.poly(ctx, [(304, 102), (316, 102), (306, 148), (292, 148)],
           (0.62, 0.52, 0.34), 1.0, C.OUTLINE, 0.9)
    D.poly(ctx, [(330, 102), (342, 102), (352, 148), (338, 148)],
           (0.40, 0.54, 0.30), 1.0, C.OUTLINE, 0.9)
    for i in range(3):
        M.draw_green_bean(ctx, 336 + i * 3, 114 + i * 10, 2.8)
    D.box(ctx, 294, 152, 28, 30, (0.53, 0.43, 0.28), 3)
    D.box(ctx, 330, 152, 26, 30, (0.41, 0.48, 0.30), 3)
    _indicator(ctx, 298, 52, "hulling" in active, t)
    D.text(ctx, 325, 210, "HULLING", 6.2, (0.90, 0.87, 0.76), True, "center")

    ctx.restore()
