"""Helper gambar bersama untuk aset Bagian B (gaya pixel art).

[GRAFKOM] Procedural modeling: seluruh bentuk dibangun dari blok, path, dan
warna Pycairo pada grid piksel ``P``, tanpa memuat gambar eksternal.

Semua fungsi hanya menggambar; tidak membaca Game State. Warna diambil dari
``art.colors`` agar palet tetap satu gaya dengan Bagian C.
"""
from __future__ import annotations

import math
from typing import Iterable, Sequence

import cairo

from art import colors as C
from art.pixel import P, block, font, snap

Color = C.Color


def rgb(ctx: cairo.Context, color: Color, alpha: float = 1.0) -> None:
    """Singkatan set_source warna; dipakai semua helper di file ini."""
    C.set_source(ctx, color, alpha)


def rounded(ctx: cairo.Context, x: float, y: float, w: float, h: float,
            r: float = 5.0) -> None:
    """Buat path persegi bersudut bulat (belum di-fill)."""
    r = max(0.0, min(r, w / 2.0, h / 2.0))
    ctx.new_path()
    if r <= 0:
        ctx.rectangle(x, y, w, h)
        return
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def box(ctx: cairo.Context, x: float, y: float, w: float, h: float,
        color: Color, r: float = 5.0, alpha: float = 1.0,
        stroke: Color | None = None, width: float = 1.0) -> None:
    """Blok pixel art (lihat ``pixel.block``); sudut terpotong bila r >= 3."""
    block(ctx, x, y, w, h, color, r >= 3, alpha, stroke or C.PX_OUTLINE)


def rect(ctx: cairo.Context, x: float, y: float, w: float, h: float,
         color: Color, alpha: float = 1.0) -> None:
    """Persegi penuh ter-snap ke grid piksel; blok dasar hampir semua aset."""
    ctx.save()
    ctx.rectangle(snap(x), snap(y), max(P, snap(w)), max(P, snap(h)))
    rgb(ctx, color, alpha)
    ctx.fill()
    ctx.restore()


def ellipse(ctx: cairo.Context, cx: float, cy: float, rx: float, ry: float,
            color: Color, alpha: float = 1.0,
            stroke: Color | None = None, width: float = 1.0) -> None:
    """Elips penuh + garis tepi opsional (ceri, biji, bayangan kaki)."""
    # Tanpa antialias pada grid 480x270, busur ini terasterisasi berpiksel.
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(max(rx, 0.001), max(ry, 0.001))
    ctx.arc(0, 0, 1, 0, math.tau)
    rgb(ctx, color, alpha)
    if stroke is not None:
        ctx.fill_preserve()
        rgb(ctx, C.PX_OUTLINE, min(1.0, alpha + 0.2))
        ctx.set_line_width(max(width, P) / max(rx, ry, 1))
        ctx.stroke()
    else:
        ctx.fill()
    ctx.restore()


def circle(ctx: cairo.Context, cx: float, cy: float, r: float,
           color: Color, alpha: float = 1.0,
           stroke: Color | None = None, width: float = 1.0) -> None:
    """Lingkaran = ellipse dengan rx == ry (roller, lampu, rune)."""
    ellipse(ctx, cx, cy, r, r, color, alpha, stroke, width)


def line(ctx: cairo.Context, x1: float, y1: float, x2: float, y2: float,
         color: Color, width: float = 1.0, alpha: float = 1.0) -> None:
    """Garis berpiksel (ujung kotak); tangkai ceri, rangka, ikon HUD."""
    ctx.save()
    rgb(ctx, color, alpha)
    ctx.set_line_width(max(P, snap(width)))
    ctx.set_line_cap(cairo.LINE_CAP_SQUARE)
    ctx.move_to(x1, y1)
    ctx.line_to(x2, y2)
    ctx.stroke()
    ctx.restore()


def poly(ctx: cairo.Context, points: Sequence[tuple[float, float]],
         color: Color, alpha: float = 1.0,
         stroke: Color | None = None, width: float = 1.0) -> None:
    """Poligon dari daftar titik (hopper, tenda, segel boss)."""
    if not points:
        return
    ctx.save()
    ctx.new_path()
    ctx.move_to(*points[0])
    for point in points[1:]:
        ctx.line_to(*point)
    ctx.close_path()
    rgb(ctx, color, alpha)
    if stroke is not None:
        ctx.fill_preserve()
        rgb(ctx, C.PX_OUTLINE, alpha)
        ctx.set_line_width(P)
        ctx.stroke()
    else:
        ctx.fill()
    ctx.restore()


def text(ctx: cairo.Context, x: float, y: float, value: str,
         size: float = 10.0, color: Color = C.UI_TEXT,
         bold: bool = True, align: str = "left",
         family: str = "Sans") -> None:
    """Gambar teks sans-serif anti-alias dengan ukuran sesuai skala scene."""
    font.text(ctx, x, y, value, color, size, align, bold=bold, family=family)


def metal(ctx: cairo.Context, x: float, y: float, w: float, h: float,
          r: float = 4.0, base: Color = C.PX_METAL,
          light: Color = C.PX_METAL_LIGHT,
          dark: Color = C.PX_METAL_DARK) -> None:
    """Panel logam berpiksel dengan paku keling di keempat sudut."""
    box(ctx, x, y, w, h, base, r)
    x, y, w, h = snap(x), snap(y), snap(w), snap(h)
    rect(ctx, x + P, y + P * 2, w - 2 * P, P, light, 0.7)
    for rx, ry in ((x + 2 * P, y + 3 * P), (x + w - 3 * P, y + 3 * P),
                   (x + 2 * P, y + h - 4 * P), (x + w - 3 * P, y + h - 4 * P)):
        rect(ctx, rx, ry, P, P, dark)
        rect(ctx, rx, ry - P, P, P, light)


def wood(ctx: cairo.Context, x: float, y: float, w: float, h: float,
         r: float = 3.0) -> None:
    """Papan kayu bergaris; latar panel menu, jual, dan HUD."""
    box(ctx, x, y, w, h, C.PX_WOOD, r)
    for i in range(1, max(1, int(h // 8))):
        rect(ctx, x + P, y + i * 8, w - 2 * P, P, C.PX_WOOD_DARK)


def leaf_cluster(ctx: cairo.Context, cx: float, cy: float, scale: float = 1.0,
                 color: Color = C.LEAF_HEALTHY) -> None:
    """Gumpal tiga daun. Belum dipakai scene (cadangan hiasan)."""
    for dx, dy, rx, ry in ((-5, 0, 8, 5), (4, -3, 9, 6), (0, 4, 8, 4)):
        ellipse(ctx, cx + dx * scale, cy + dy * scale,
                rx * scale, ry * scale, color)


def dashed_line(ctx: cairo.Context, x1: float, y1: float, x2: float, y2: float,
                color: Color, width: float = 1.0,
                dash: float = 5.0, gap: float = 4.0,
                phase: float = 0.0) -> None:
    """Garis putus-putus beranimasi (phase); aliran udara di efek."""
    ctx.save()
    rgb(ctx, color)
    ctx.set_line_width(width)
    ctx.set_dash([dash, gap], phase)
    ctx.move_to(x1, y1)
    ctx.line_to(x2, y2)
    ctx.stroke()
    ctx.restore()


def arrow(ctx: cairo.Context, x: float, y: float, size: float,
          color: Color, direction: str = "right") -> None:
    """Panah segitiga kiri/kanan; penunjuk arah di scene (base.py)."""
    ctx.save()
    ctx.translate(x, y)
    if direction == "left":
        ctx.rotate(math.pi)
    elif direction == "up":
        ctx.rotate(-math.pi / 2)
    elif direction == "down":
        ctx.rotate(math.pi / 2)
    poly(ctx, [(-size, -size * 0.62), (0, 0), (-size, size * 0.62)],
         color)
    ctx.restore()
