"""Conveyor pabrik: rangka, belt bergerak, roller, bahan kopi."""
from __future__ import annotations

import math

import cairo

from art import colors as C
from . import common as D
from . import coffee_materials as M


def draw_roller(ctx: cairo.Context, x: float, y: float, radius: float,
                angle: float, running: bool = False) -> None:
    """Roller conveyor berputar (angle) saat mesin jalan."""
    D.circle(ctx, x, y, radius, (0.47, 0.50, 0.52), 1.0, C.OUTLINE, 1.2)
    D.circle(ctx, x, y, radius * 0.72, (0.68, 0.71, 0.72))
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(angle)
    for i in range(3):
        a = i * math.tau / 3
        D.line(ctx, 0, 0, math.cos(a) * radius * 0.62,
               math.sin(a) * radius * 0.62, (0.30, 0.32, 0.33), 2.0)
    ctx.restore()
    D.circle(ctx, x, y, radius * 0.18, (0.34, 0.36, 0.37))


def draw_belt(ctx: cairo.Context, x: float, y: float, width: float,
              height: float = 16.0, offset: float = 0.0,
              running: bool = False) -> None:
    """Belt karet bergerak; garis belt digeser offset tiap frame."""
    # Rangka belt.
    D.rounded(ctx, x, y, width, height, height / 2)
    D.rgb(ctx, (0.22, 0.23, 0.22))
    ctx.fill_preserve()
    D.rgb(ctx, C.OUTLINE, 0.8)
    ctx.set_line_width(1.2)
    ctx.stroke()
    # Permukaan belt dan garis bergerak.
    ctx.save()
    D.rounded(ctx, x + 2, y + 3, width - 4, height - 6, (height - 6) / 2)
    ctx.clip()
    D.rect(ctx, x + 2, y + 3, width - 4, height - 6, (0.42, 0.43, 0.41))
    step = 12.0
    # [GRAFKOM] Transformasi 2D: pergeseran belt diulang tiap jarak garis;
    # sudut roller diturunkan dari offset / jari-jari agar selaras.
    shift = (offset % step) if running else 0.0
    for i in range(-1, int(width / step) + 2):
        px = x + 2 + i * step + shift
        D.rect(ctx, px, y + 2, 4, height - 4, (0.64, 0.65, 0.61), 0.85)
    ctx.restore()
    # Sisi logam.
    D.line(ctx, x + 4, y + 1, x + width - 4, y + 1, (0.68, 0.70, 0.69), 1.5)
    D.line(ctx, x + 4, y + height - 1, x + width - 4, y + height - 1,
           (0.30, 0.31, 0.30), 1.5)


def draw_conveyor(ctx: cairo.Context, x: float, y: float, width: float = 620,
                  offset: float = 0.0, running: bool = False,
                  height: float = 12.0) -> None:
    """Conveyor rendah (~0,4 m); x,y = kiri-atas belt, kaki sampai y+height."""
    belt_h = 6.0
    radius = 3.0
    for leg_x in range(24, int(width) - 8, 100):
        D.rect(ctx, x + leg_x, y + belt_h, 4, height - belt_h, C.PX_METAL_DARK)
    draw_belt(ctx, x, y, width, belt_h, offset, running)
    angle = offset / radius if running else 0.0
    draw_roller(ctx, x + radius, y + belt_h / 2, radius, angle, running)
    draw_roller(ctx, x + width - radius, y + belt_h / 2, radius, angle,
                running)


def draw_item(ctx: cairo.Context, x: float, y: float, stage: str,
              ripeness: float = 0.85, roast: float = 0.66,
              size: float = 5.0) -> None:
    """Satu bahan kopi di atas belt; juga ikon item di HUD (ui.py)."""
    M.draw_material(ctx, x, y, stage, ripeness, roast, size)
