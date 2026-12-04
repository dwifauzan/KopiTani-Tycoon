"""Mesin sangrai dan pendinginan kopi."""
from __future__ import annotations

import math

import cairo

from docs import colors as C
from . import common as D
from .effects import draw_heat, draw_smoke


def draw_roasting_machine(ctx: cairo.Context, x: float, y: float,
                          drum_angle: float = 0.0, roast: float = 0.0,
                          heat: float = 0.0, door_open: float = 0.0,
                          cooling_fan_angle: float = 0.0,
                          cooling: float = 0.0,
                          running: bool = False,
                          cooling_active: bool = False,
                          t: float = 0.0,
                          scale: float = 1.0) -> None:
    """Mesin sangrai 140x235; x,y adalah sudut kiri-atas."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)

    D.ellipse(ctx, 68, 228, 64, 8, C.SHADOW, 0.18)
    # Kaki.
    for fx in (14, 102):
        D.rect(ctx, fx, 178, 9, 44, (0.36, 0.38, 0.38))
        D.rect(ctx, fx - 4, 218, 18, 6, (0.48, 0.50, 0.48))
    # Badan.
    D.metal(ctx, 2, 46, 130, 148, 8)
    D.rect(ctx, 8, 52, 118, 12, (0.76, 0.78, 0.76), 0.65)
    # Hopper.
    D.poly(ctx, [(28, 0), (82, 0), (74, 48), (36, 48)],
           (0.46, 0.49, 0.49), 1.0, C.OUTLINE, 1.2)
    D.poly(ctx, [(34, 5), (76, 5), (70, 42), (40, 42)],
           (0.28, 0.31, 0.31))
    for i in range(4):
        D.line(ctx, 38 + i * 10, 8, 42 + i * 9, 42,
               (0.60, 0.62, 0.61), 1.0, 0.45)
    # Cerobong.
    D.box(ctx, 100, 0, 20, 62, (0.42, 0.44, 0.44), 3)
    D.rect(ctx, 96, 0, 28, 7, (0.30, 0.32, 0.32))
    D.rect(ctx, 102, 10, 16, 4, (0.64, 0.66, 0.64), 0.8)
    if heat > 0:
        draw_smoke(ctx, 110, 2, t, 6, 0.55,
                   (0.78, 0.76, 0.70))

    # [GRAFKOM] Clipping dan masking: biji hanya tampak di jendela drum.
    # Jendela dan drum sangrai.
    D.circle(ctx, 58, 112, 40, (0.27, 0.29, 0.29), 1.0, C.OUTLINE, 2.0)
    D.circle(ctx, 58, 112, 35, (0.56, 0.42, 0.26), 1.0)
    ctx.save()
    D.circle(ctx, 58, 112, 33, (0.20, 0.16, 0.12))
    ctx.clip()
    # Drum berputar.
    ctx.translate(58, 112)
    ctx.rotate(drum_angle)
    for i in range(3):
        a = i * math.tau / 3
        D.line(ctx, 0, 0, math.cos(a) * 34, math.sin(a) * 34,
               (0.45, 0.43, 0.38), 4.0)
    for i in range(7):
        a = i * math.tau / 7
        radius = 12 + (i % 3) * 7
        D.ellipse(ctx, math.cos(a) * radius, math.sin(a) * radius,
                  5.2, 3.8, C.bean_color(roast), 1.0, C.OUTLINE, 0.7)
    ctx.restore()
    # Kaca dan kilau.
    D.circle(ctx, 58, 112, 38, (0.85, 0.92, 0.92), 0.08)
    D.line(ctx, 30, 92, 46, 84, (0.95, 0.95, 0.90), 2.0, 0.45)
    # Gagang jendela.
    D.line(ctx, 92, 112, 104, 112, (0.38, 0.40, 0.40), 4.0)
    D.circle(ctx, 104, 112, 4, (0.62, 0.64, 0.62))

    # Indikator suhu ilustratif.
    D.box(ctx, 94, 62, 26, 34, (0.25, 0.27, 0.27), 4)
    D.circle(ctx, 107, 78, 10, (0.84, 0.78, 0.60))
    needle = -2.4 + heat * 4.0
    D.line(ctx, 107, 78, 107 + math.cos(needle) * 7,
           78 + math.sin(needle) * 7, (0.72, 0.16, 0.12), 1.6)
    D.circle(ctx, 107, 78, 1.5, (0.30, 0.28, 0.24))

    # Sumber panas.
    if heat > 0:
        draw_heat(ctx, 58, 160, t, 54, 30, 5)
        D.rect(ctx, 26, 160, 64, 7, (0.82, 0.32, 0.14), 0.55)
    else:
        D.rect(ctx, 26, 160, 64, 7, (0.40, 0.31, 0.23), 0.9)

    # Pintu keluaran.
    ctx.save()
    ctx.translate(24, 182)
    ctx.rotate(-door_open * 1.15)
    D.box(ctx, 0, 0, 46, 16, (0.52, 0.40, 0.25), 3)
    D.circle(ctx, 39, 8, 2.5, C.UI_GOLD)
    ctx.restore()
    D.rect(ctx, 20, 196, 54, 4, (0.34, 0.36, 0.35))

    # Baki pendinginan.
    D.box(ctx, 8, 202, 122, 22, (0.48, 0.50, 0.49), 4)
    D.rect(ctx, 12, 205, 114, 10, (0.30, 0.32, 0.32))
    if cooling > 0:
        for i in range(8):
            D.ellipse(ctx, 20 + (i % 4) * 27, 208 + (i // 4) * 5,
                      4.6, 3.2, C.bean_color(roast), 1.0,
                      C.OUTLINE, 0.6)
    # Kipas pendingin.
    ctx.save()
    ctx.translate(120, 212)
    ctx.rotate(cooling_fan_angle)
    D.circle(ctx, 0, 0, 9, (0.40, 0.43, 0.42), 1.0, C.OUTLINE, 1.0)
    for i in range(4):
        a = i * math.tau / 4
        D.poly(ctx, [(0, 0), (math.cos(a) * 8, math.sin(a) * 8),
                     (math.cos(a + 0.6) * 6, math.sin(a + 0.6) * 6)],
               (0.76, 0.78, 0.74))
    ctx.restore()
    if cooling_active:
        D.circle(ctx, 120, 212, 13, (0.68, 0.86, 0.92), 0.18)

    # Label.
    D.text(ctx, 68, 234, "SANGRAI & PENDINGIN", 6.0,
           (0.91, 0.88, 0.78), True, "center")
    if running:
        D.circle(ctx, 12, 54, 3.2, (0.31, 0.82, 0.37))
        D.circle(ctx, 12, 54, 6.0, (0.31, 0.82, 0.37), 0.20)

    ctx.restore()
