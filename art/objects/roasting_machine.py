"""Mesin sangrai dan baki pendingin kopi."""
from __future__ import annotations

import math

import cairo

from art import colors as C
from . import common as D
from .effects import draw_heat
from art.pixel.image import draw_png


def draw_roasting_machine(ctx: cairo.Context, x: float, y: float,
                          drum_angle: float = 0.0, roast: float = 0.0,
                          heat: float = 0.0, door_open: float = 0.0,
                          cooling_fan_angle: float = 0.0,
                          cooling: float = 0.0,
                          running: bool = False,
                          cooling_active: bool = False,
                          t: float = 0.0,
                          scale: float = 1.0) -> None:
    """Mesin sangrai 96x100 (~3,5 m dengan cerobong); x,y = kiri-atas."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    draw_png(ctx, "roasting_machine", 0, 0)
    # [GRAFKOM] Clipping: biji hanya tampak di jendela drum.
    ctx.save()
    D.circle(ctx, 34, 52, 16, (0.20, 0.16, 0.12))
    ctx.clip()
    ctx.translate(34, 52)
    ctx.rotate(drum_angle)
    for i in range(3):
        a = i * math.tau / 3
        D.line(ctx, 0, 0, math.cos(a) * 16, math.sin(a) * 16,
               (0.45, 0.43, 0.38), 2.0)
    for i in range(6):
        a = i * math.tau / 6
        r = 6 + (i % 2) * 5
        D.rect(ctx, math.cos(a) * r - 2, math.sin(a) * r - 2, 4, 4,
               C.bean_color(roast))
    ctx.restore()
    D.rect(ctx, 24, 42, 4, 2, C.PX_GLASS_LIGHT)
    needle = -2.4 + heat * 4.0
    D.line(ctx, 73, 48, 73 + math.cos(needle) * 5, 48 + math.sin(needle) * 5,
           C.PX_CLOTH_RED, 1.5)
    D.circle(ctx, 10, 36, 3, (0.31, 0.82, 0.37) if running
             else (0.52, 0.52, 0.50))
    # Sumber panas di bawah drum.
    D.rect(ctx, 14, 70, 40, 4, C.PX_FLAME if heat > 0 else C.PX_WOOD_DARK)
    if heat > 0:
        draw_heat(ctx, 34, 70, t, 30, 10, 3)
    # Pintu keluaran berputar terbuka.
    ctx.save()
    ctx.translate(52, 66)
    ctx.rotate(door_open * 1.1)
    D.box(ctx, 0, 0, 10, 6, C.PX_WOOD, 2)
    ctx.restore()
    if cooling > 0:
        for i in range(6):
            D.rect(ctx, 20 + i * 8, 78, 4, 4, C.bean_color(roast))
    ctx.save()
    ctx.translate(76, 81)
    ctx.rotate(cooling_fan_angle)
    D.line(ctx, -4, 0, 4, 0, C.PX_METAL_LIGHT, 2.0)
    D.line(ctx, 0, -4, 0, 4, C.PX_METAL_LIGHT, 2.0)
    ctx.restore()
    if cooling_active:
        D.circle(ctx, 76, 81, 8, (0.68, 0.86, 0.92), 0.25)
    ctx.restore()


def _roasting_body(ctx: cairo.Context) -> None:
    """Sumber bake ``roasting_machine.png``: badan, cerobong, baki (statis)."""
    D.box(ctx, 74, 0, 12, 36, C.PX_METAL_DARK, 2)        # cerobong
    D.rect(ctx, 72, 0, 16, 4, C.PX_METAL)
    D.poly(ctx, [(22, 10), (54, 10), (48, 30), (28, 30)], C.PX_METAL, 1.0,
           C.PX_OUTLINE, 1.0)                           # hopper
    D.rect(ctx, 26, 12, 24, 4, C.PX_METAL_DARK)
    for fx in (6, 84):                                   # kaki
        D.rect(ctx, fx, 84, 6, 16, C.PX_METAL_DARK)
    D.metal(ctx, 2, 30, 92, 46, 4)                       # badan
    D.circle(ctx, 34, 52, 19, C.PX_METAL_DARK, 1.0, C.PX_OUTLINE, 1.0)
    D.box(ctx, 62, 38, 22, 20, C.PX_METAL_DARK, 2)       # pengukur suhu
    D.circle(ctx, 73, 48, 7, C.PX_CLOTH_WHITE)
    D.box(ctx, 14, 76, 70, 10, C.PX_METAL, 2)            # baki pendingin
    D.rect(ctx, 18, 78, 50, 4, C.PX_METAL_DARK)
