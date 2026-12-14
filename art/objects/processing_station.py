"""Stasiun kupas dan pengeringan: pulping, fermentasi/cuci, pengering, hulling."""
from __future__ import annotations

import math

import cairo

from art import colors as C
from . import common as D
from . import coffee_materials as M
from .effects import draw_airflow, draw_water_wave
from art.pixel import font
from art.pixel.image import draw_png

LABEL = (0.90, 0.87, 0.76)


def _indicator(ctx: cairo.Context, x: float, y: float, active: bool,
               t: float = 0.0) -> None:
    """Lampu status mesin: hijau saat aktif, abu saat diam."""
    D.circle(ctx, x, y, 3.0, (0.31, 0.82, 0.37) if active
             else (0.48, 0.49, 0.46))


def _drum(ctx: cairo.Context, x: float, y: float, r: float,
          angle: float) -> None:
    """Drum berputar (pulper/huller) pada stasiun pengolahan."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(angle)
    D.circle(ctx, 0, 0, r, C.PX_METAL, 1.0, C.PX_OUTLINE, 1.0)
    for i in range(3):
        a = i * math.tau / 3
        D.line(ctx, 0, 0, math.cos(a) * (r - 2), math.sin(a) * (r - 2),
               C.PX_METAL_DARK, 2.0)
    ctx.restore()


def _hopper(ctx: cairo.Context, x: float, w: float) -> None:
    """Corong masuk bahan di atas mesin."""
    D.poly(ctx, [(x, 0), (x + w, 0), (x + w - 8, 22), (x + 8, 22)],
           C.PX_METAL, 1.0, C.PX_OUTLINE, 1.0)
    D.rect(ctx, x + 4, 2, w - 8, 4, C.PX_METAL_DARK)


def _processing_body(ctx: cairo.Context) -> None:
    """Sumber bake ``processing_station.png``: rangka & bak (statis)."""
    D.box(ctx, 0, 70, 384, 10, C.PX_METAL_DARK, 2)     
    _hopper(ctx, 14, 44)                                
    D.metal(ctx, 2, 22, 72, 48, 3)
    font.text(ctx, 38, 92, "Pulping", LABEL, 6, "center",
              shadow=C.PX_OUTLINE)
    D.metal(ctx, 84, 26, 92, 44, 3)                     
    D.box(ctx, 88, 30, 40, 36, C.PX_WOOD, 2)
    D.rect(ctx, 92, 34, 32, 28, (0.31, 0.22, 0.14))
    D.box(ctx, 132, 34, 40, 32, C.PX_METAL_LIGHT, 2)
    D.rect(ctx, 136, 38, 32, 24, (0.28, 0.38, 0.42))
    D.rect(ctx, 150, 14, 4, 20, C.PX_GLASS)            
    D.rect(ctx, 150, 14, 20, 4, C.PX_GLASS)
    font.text(ctx, 130, 92, "Fermentasi", LABEL, 6, "center",
              shadow=C.PX_OUTLINE)
    D.metal(ctx, 184, 8, 100, 62, 3)                   
    D.box(ctx, 190, 14, 70, 40, C.PX_METAL_LIGHT, 2)
    D.rect(ctx, 194, 18, 62, 32, (0.38, 0.50, 0.53))
    for row in range(3):
        D.rect(ctx, 196, 26 + row * 10, 58, 2, C.PX_WOOD)
    for i in range(3):
        D.rect(ctx, 266, 18 + i * 10, 12, 4, C.PX_METAL_DARK)
    font.text(ctx, 234, 92, "Pengeringan", LABEL, 6, "center",
              shadow=C.PX_OUTLINE)
    _hopper(ctx, 304, 48)                             
    D.metal(ctx, 292, 22, 88, 48, 3)
    D.box(ctx, 348, 50, 28, 16, (0.41, 0.48, 0.30), 2)   
    font.text(ctx, 336, 92, "Hulling", LABEL, 6, "center",
              shadow=C.PX_OUTLINE)


def draw_processing_station(ctx: cairo.Context, x: float, y: float,
                            pulper_angle: float = 0.0,
                            huller_angle: float = 0.0,
                            fan_angle: float = 0.0,
                            water_phase: float = 0.0,
                            beans_color: tuple[float, float, float] | None = None,
                            active: set[str] | None = None,
                            t: float = 0.0,
                            scale: float = 1.0) -> None:
    """Empat unit 384x80: badan PNG + bagian bergerak Cairo; x,y = kiri-atas."""
    active = active or set()
    beans_color = beans_color or C.BEAN_GREEN
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    draw_png(ctx, "processing_station", 0, 0)
    _drum(ctx, 38, 44, 13, pulper_angle)
    for i in range(3):
        M.draw_parchment(ctx, 24 + i * 6, 4, 2.0)
    _indicator(ctx, 10, 28, "pulping" in active)
    draw_water_wave(ctx, 92, 40, 32, 22, water_phase)
    draw_water_wave(ctx, 136, 44, 32, 18, water_phase + 0.7)
    _indicator(ctx, 170, 30, "washing" in active, t)
    for row in range(3):
        for i in range(6):
            D.rect(ctx, 198 + i * 10, 24 + row * 10, 4, 2, beans_color)
    _drum(ctx, 206, 62, 6, fan_angle)
    if "drying" in active:
        draw_airflow(ctx, 216, 58, t, 40, 10, 3)
    _indicator(ctx, 276, 50, "drying" in active, t)
    _drum(ctx, 328, 44, 12, huller_angle)
    for i in range(3):
        M.draw_green_bean(ctx, 354 + i * 7, 50, 2.0)
    _indicator(ctx, 298, 28, "hulling" in active, t)
    ctx.restore()
