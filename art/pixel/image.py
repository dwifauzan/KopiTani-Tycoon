"""Aset PNG pixel art: 1 piksel PNG = 1 piksel logis (P unit world).

Posisi tiap PNG relatif ke titik gambar fungsinya ada di
``assets/png/manifest.json`` ({nama: [x0, y0]} dalam unit world).
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import cairo

from . import font
from .core import P

ROOT = Path(__file__).resolve().parents[2] / "assets" / "png"


@lru_cache(maxsize=1)
def manifest() -> dict[str, list[int]]:
    """Baca assets/png/manifest.json: titik pangkal tiap PNG."""
    return json.loads((ROOT / "manifest.json").read_text())


@lru_cache(maxsize=1)
def labels() -> dict[str, list[list]]:
    """Teks papan nama aset PNG, digambar live agar tajam (lihat bake_png)."""
    path = ROOT / "labels.json"
    return json.loads(path.read_text()) if path.exists() else {}


@lru_cache(maxsize=None)
def load(name: str) -> cairo.ImageSurface:
    """Muat satu PNG hasil bake dari assets/png/ sebagai surface Cairo."""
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
    for lx, ly, value, color, size, align, shadow, alpha, bold, family in (
            labels().get(name, ())):
        font.text_px(ctx, lx, ly, value, tuple(color), size, align,
                     tuple(shadow) if shadow else None, alpha, bold, family)
    ctx.restore()
