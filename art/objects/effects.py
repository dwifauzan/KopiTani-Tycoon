"""Efek visual prosedural: uap, asap, panas, aliran udara, air, debu.

[GRAFKOM] Compositing dan alpha: partikel digambar berlapis dengan alpha yang
menurun seiring fase, sehingga asap/panas memudar tanpa mengubah state game.
"""
from __future__ import annotations

import math

import cairo

from art import colors as C
from . import common as D


def draw_smoke(ctx: cairo.Context, x: float, y: float, t: float,
               count: int = 8, scale: float = 1.0,
               color: tuple[float, float, float] = (0.72, 0.72, 0.70)) -> None:
    """Asap naik & memudar; cerobong pabrik (FactoryScene)."""
    ctx.save()
    for i in range(count):
        phase = (t * 0.42 + i / count) % 1.0
        px = x + math.sin(t * 1.3 + i * 1.7) * 9.0 * scale
        py = y - phase * 62.0 * scale
        radius = (2.2 + phase * 7.0) * scale
        alpha = (1.0 - phase) * 0.45
        D.circle(ctx, px, py, radius, color, alpha)
    ctx.restore()


def draw_steam(ctx: cairo.Context, x: float, y: float, t: float,
               count: int = 5, scale: float = 1.0) -> None:
    """Uap putih = asap lebih cepat. Belum dipakai scene langsung."""
    draw_smoke(ctx, x, y, t * 1.4, count, scale, (0.95, 0.95, 0.90))


def draw_heat(ctx: cairo.Context, x: float, y: float, t: float,
              width: float = 42.0, height: float = 32.0,
              count: int = 5) -> None:
    """Gelombang panas di atas mesin sangrai."""
    ctx.save()
    for i in range(count):
        phase = (t * 1.1 + i / count) % 1.0
        px = x - width / 2 + (i / max(count - 1, 1)) * width
        py = y - phase * height
        alpha = (1.0 - phase) * 0.45
        D.line(ctx, px, py, px + math.sin(t * 3 + i) * 4, py - 8,
               (0.92, 0.38, 0.16), 2.0, alpha)
    ctx.restore()


def draw_airflow(ctx: cairo.Context, x: float, y: float, t: float,
                 width: float = 90.0, height: float = 48.0,
                 count: int = 6) -> None:
    """Garis aliran udara pada pengering di stasiun pengolahan."""
    ctx.save()
    for i in range(count):
        phase = (t * 0.9 + i / count) % 1.0
        px = x + phase * width
        py = y + math.sin(phase * math.tau + i) * height * 0.35
        alpha = 0.20 + 0.35 * math.sin(phase * math.pi)
        D.dashed_line(ctx, px, py, px + 12, py, (0.70, 0.86, 0.92),
                      1.2, 3.0, 2.0, t * 12)
    ctx.restore()


def draw_water_wave(ctx: cairo.Context, x: float, y: float, width: float,
                    height: float, t: float) -> None:
    """Air bergelombang di bak fermentasi/cuci."""
    ctx.save()
    ctx.rectangle(x, y, width, height)
    ctx.clip()
    D.rect(ctx, x, y, width, height, (0.28, 0.62, 0.76), 0.50)
    for row in range(3):
        ctx.new_path()
        for i in range(0, int(width) + 4, 3):
            px = x + i
            py = y + 4 + row * 6 + math.sin(i * 0.35 + t * 3 + row) * 1.2
            (ctx.move_to if i == 0 else ctx.line_to)(px, py)
        D.rgb(ctx, (0.65, 0.88, 0.94), 0.55)
        ctx.set_line_width(1.0)
        ctx.stroke()
    ctx.restore()


def draw_sparkle(ctx: cairo.Context, x: float, y: float, t: float,
                 radius: float = 8.0, color: tuple[float, float, float] = C.UI_GOLD) -> None:
    """Kilau berdenyut. Belum dipakai scene (cadangan efek sukses)."""
    pulse = 0.5 + 0.5 * math.sin(t * 6.0)
    D.circle(ctx, x, y, radius * (0.55 + pulse * 0.45), color,
             0.20 + pulse * 0.45)
