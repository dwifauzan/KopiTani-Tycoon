"""Area pengemasan dan penyimpanan produk jadi."""
from __future__ import annotations

import cairo

from docs import colors as C
from . import common as D
from . import coffee_materials as M
from .environment import draw_packaging_table, draw_storage_rack


def draw_packaging_area(ctx: cairo.Context, x: float, y: float,
                        packages: int = 0, active: bool = False,
                        scale: float = 1.0) -> None:
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    draw_packaging_table(ctx, 0, 0, 84, 180, packages)
    if active:
        D.circle(ctx, 42, 18, 10, (0.31, 0.82, 0.37), 0.18)
        D.text(ctx, 42, 14, "SIAP", 5.5, (0.31, 0.82, 0.37),
               True, "center")
    ctx.restore()


def draw_storage(ctx: cairo.Context, x: float, y: float, fill: int = 0,
                 scale: float = 1.0) -> None:
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    draw_storage_rack(ctx, 0, 0, 76, 240, fill)
    for i in range(min(fill, 4)):
        M.draw_package(ctx, 10 + (i % 2) * 28, 34 + (i // 2) * 52,
                       0.85, 0.45 + i * 0.12)
    ctx.restore()
