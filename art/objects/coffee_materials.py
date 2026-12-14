"""Material kopi: ceri, biji berkulit tanduk, green beans, sangrai, kemasan."""
from __future__ import annotations

import math

import cairo

from art import colors as C
from . import common as D


STAGE_MATERIAL = {
    "harvested": "cherry",
    "sorted": "cherry",
    "pulped": "parchment",
    "drying": "green",
    "dried": "green",
    "roasted": "roasted",
}


def draw_cherry(ctx: cairo.Context, x: float, y: float,
                ripeness: float = 0.85, size: float = 5.0) -> None:
    """Ceri kopi segar (merah/hijau sesuai ripeness).

    Tampil di conveyor & mesin sortir.
    """
    color = C.cherry_color(ripeness)
    D.ellipse(ctx, x, y, size, size * 1.12, color, 1.0, C.OUTLINE, 1.0)
    D.line(ctx, x, y - size * 1.1, x + size * 0.25, y - size * 1.7,
           (0.22, 0.30, 0.12), 1.1)
    D.line(ctx, x - size * 0.35, y - size * 0.25, x + size * 0.35,
           y - size * 0.15, C.darken(color, 0.32), 0.9)


def draw_parchment(ctx: cairo.Context, x: float, y: float,
                   size: float = 5.0) -> None:
    """Biji berkulit tanduk (parchment) setelah dikupas; stasiun pengolahan."""
    D.ellipse(ctx, x, y, size * 1.18, size, (0.83, 0.72, 0.48),
              1.0, C.OUTLINE, 1.0)
    D.line(ctx, x - size * 0.7, y, x + size * 0.7, y,
           (0.62, 0.50, 0.30), 0.9)


def draw_green_bean(ctx: cairo.Context, x: float, y: float,
                    size: float = 5.0) -> None:
    """Green bean kering siap sangrai; stasiun pengolahan & conveyor."""
    D.ellipse(ctx, x, y, size * 1.12, size * 0.82, C.BEAN_GREEN,
              1.0, C.OUTLINE, 1.0)
    D.line(ctx, x - size * 0.75, y + size * 0.12, x + size * 0.75,
           y + size * 0.12, C.darken(C.BEAN_GREEN, 0.35), 0.9)


def draw_roasted_bean(ctx: cairo.Context, x: float, y: float,
                      roast: float = 0.66, size: float = 5.0) -> None:
    """Biji sangrai; warna mengikuti tingkat roast (light..dark)."""
    # [GRAFKOM] Color blending: warna biji diinterpolasi dari hijau ke hitam
    # mengikuti nilai roast (0..1).
    color = C.bean_color(roast)
    D.ellipse(ctx, x, y, size * 1.12, size * 0.84, color, 1.0,
              C.OUTLINE, 1.0)
    D.line(ctx, x - size * 0.72, y + size * 0.14, x + size * 0.72,
           y + size * 0.14, C.darken(color, 0.36), 0.9)
    D.ellipse(ctx, x - size * 0.28, y - size * 0.20, size * 0.30,
              size * 0.18, C.lighten(color, 0.30), 0.55)


def draw_material(ctx: cairo.Context, x: float, y: float, stage: str,
                  ripeness: float = 0.85, roast: float = 0.66,
                  size: float = 5.0) -> None:
    """Pilih gambar bahan sesuai tahap batch (STAGE_MATERIAL).

    Dipakai FactoryScene & conveyor.
    """
    kind = STAGE_MATERIAL.get(stage, "cherry")
    if kind == "cherry":
        draw_cherry(ctx, x, y, ripeness, size)
    elif kind == "parchment":
        draw_parchment(ctx, x, y, size)
    elif kind == "green":
        draw_green_bean(ctx, x, y, size)
    else:
        draw_roasted_bean(ctx, x, y, roast, size)


def draw_package(ctx: cairo.Context, x: float, y: float, scale: float = 1.0,
                 roast: float = 0.66, label: str = "KOPI") -> None:
    """Kemasan kopi berdiri; x,y adalah sudut kiri-atas."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    D.poly(ctx, [(2, 4), (22, 0), (24, 38), (2, 42)], (0.91, 0.86, 0.72))
    D.rect(ctx, 3, 3, 19, 8, C.bean_color(roast))
    D.rect(ctx, 5, 16, 16, 14, (0.20, 0.14, 0.09))
    D.text(ctx, 13, 26, label, 5.0, C.UI_TEXT_LIGHT, True, "center")
    D.line(ctx, 4, 6, 21, 3, (0.55, 0.40, 0.24), 1.0)
    D.ellipse(ctx, 13, 37, 6, 2, C.bean_color(roast), 0.7)
    ctx.restore()


def draw_package_stack(ctx: cairo.Context, x: float, y: float,
                       count: int = 3, scale: float = 1.0) -> None:
    """Tumpukan kemasan maks 6. Belum dipakai scene (cadangan rak)."""
    for i in range(max(0, min(count, 6))):
        draw_package(ctx, x + (i % 3) * 13 * scale, y - (i // 3) * 24 * scale,
                     scale, 0.55 + (i % 3) * 0.18)
