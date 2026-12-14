"""Area pengemasan dan penyimpanan produk jadi."""
from __future__ import annotations

import cairo

from art import colors as C
from . import common as D
from . import coffee_materials as M
from .environment import draw_packaging_table, draw_storage_rack


def draw_packaging_area(ctx: cairo.Context, x: float, y: float,
                        packages: int = 0, active: bool = False,
                        scale: float = 1.0) -> None:
    """Meja kemas + tumpukan kemasan; area kemas di FactoryScene."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    draw_packaging_table(ctx, 0, 0, 70, 26, packages)
    if active:
        D.text(ctx, 35, -22, "SIAP", 6, (0.31, 0.82, 0.37), True, "center")
    ctx.restore()


def draw_storage(ctx: cairo.Context, x: float, y: float, fill: int = 0,
                 scale: float = 1.0) -> None:
    """Rak gudang produk jadi; isinya mengikuti jumlah kemasan (FactoryScene)."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    draw_storage_rack(ctx, 0, 0, 70, 64, fill)
    ctx.restore()
