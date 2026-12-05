"""Aset PNG pixel art: 1 piksel PNG = 1 piksel logis (P unit world).

Posisi tiap PNG relatif ke titik gambar fungsinya ada di
``assets/png/manifest.json`` ({nama: [x0, y0]} dalam unit world).
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import cairo

from .core import P

ROOT = Path(__file__).resolve().parents[1] / "assets" / "png"


@lru_cache(maxsize=1)
def manifest() -> dict[str, list[int]]:
    return json.loads((ROOT / "manifest.json").read_text())


@lru_cache(maxsize=None)
def load(name: str) -> cairo.ImageSurface:
    return cairo.ImageSurface.create_from_png(str(ROOT / f"{name}.png"))


def draw_png(ctx: cairo.Context, name: str, x: float, y: float) -> None:
    """Gambar aset PNG dengan (x, y) = titik acuan fungsi pemanggilnya."""
    x0, y0 = manifest()[name]
    surface = load(name)
    ctx.save()
    ctx.translate(x + x0, y + y0)
    ctx.scale(P, P)
    ctx.set_source_surface(surface, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_NEAREST)
    ctx.rectangle(0, 0, surface.get_width(), surface.get_height())
    ctx.fill()
    ctx.restore()
