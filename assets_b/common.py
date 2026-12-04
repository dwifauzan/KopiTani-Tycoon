"""Helper gambar bersama untuk aset Bagian B.

[GRAFKOM] Procedural modeling: seluruh bentuk dibangun dari path, elips,
kurva, dan warna Pycairo, tanpa memuat gambar eksternal.

Semua fungsi hanya menggambar; tidak membaca Game State. Warna diambil dari
``docs.colors`` agar palet tetap satu gaya dengan Bagian C.
"""
from __future__ import annotations

import math
from typing import Iterable, Sequence

import cairo

from docs import colors as C

Color = C.Color


def rgb(ctx: cairo.Context, color: Color, alpha: float = 1.0) -> None:
    C.set_source(ctx, color, alpha)


def rounded(ctx: cairo.Context, x: float, y: float, w: float, h: float,
            r: float = 5.0) -> None:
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
    ctx.save()
    rounded(ctx, x, y, w, h, r)
    rgb(ctx, color, alpha)
    ctx.fill_preserve()
    rgb(ctx, stroke or C.OUTLINE, 0.85)
    ctx.set_line_width(width)
    ctx.stroke()
    ctx.restore()


def rect(ctx: cairo.Context, x: float, y: float, w: float, h: float,
         color: Color, alpha: float = 1.0) -> None:
    ctx.save()
    ctx.rectangle(x, y, w, h)
    rgb(ctx, color, alpha)
    ctx.fill()
    ctx.restore()


def ellipse(ctx: cairo.Context, cx: float, cy: float, rx: float, ry: float,
            color: Color, alpha: float = 1.0,
            stroke: Color | None = None, width: float = 1.0) -> None:
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(max(rx, 0.001), max(ry, 0.001))
    ctx.arc(0, 0, 1, 0, math.tau)
    rgb(ctx, color, alpha)
    if stroke is not None:
        ctx.fill_preserve()
        rgb(ctx, stroke, 0.8)
        ctx.set_line_width(width / max(rx, ry, 1))
        ctx.stroke()
    else:
        ctx.fill()
    ctx.restore()


def circle(ctx: cairo.Context, cx: float, cy: float, r: float,
           color: Color, alpha: float = 1.0,
           stroke: Color | None = None, width: float = 1.0) -> None:
    ellipse(ctx, cx, cy, r, r, color, alpha, stroke, width)


def line(ctx: cairo.Context, x1: float, y1: float, x2: float, y2: float,
         color: Color, width: float = 1.0, alpha: float = 1.0) -> None:
    ctx.save()
    rgb(ctx, color, alpha)
    ctx.set_line_width(width)
    ctx.move_to(x1, y1)
    ctx.line_to(x2, y2)
    ctx.stroke()
    ctx.restore()


def poly(ctx: cairo.Context, points: Sequence[tuple[float, float]],
         color: Color, alpha: float = 1.0,
         stroke: Color | None = None, width: float = 1.0) -> None:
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
        rgb(ctx, stroke, 0.85)
        ctx.set_line_width(width)
        ctx.stroke()
    else:
        ctx.fill()
    ctx.restore()


def text(ctx: cairo.Context, x: float, y: float, value: str,
         size: float = 10.0, color: Color = C.UI_TEXT,
         bold: bool = True, align: str = "left",
         family: str = "Sans") -> None:
    ctx.save()
    ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    width = ctx.text_extents(str(value)).width
    if align == "center":
        x -= width / 2.0
    elif align == "right":
        x -= width
    rgb(ctx, color)
    ctx.move_to(x, y)
    ctx.show_text(str(value))
    ctx.restore()


def metal(ctx: cairo.Context, x: float, y: float, w: float, h: float,
          r: float = 4.0, base: Color = (0.55, 0.58, 0.60),
          light: Color = (0.76, 0.79, 0.80),
          dark: Color = (0.34, 0.37, 0.39)) -> None:
    """Badan logam sederhana dengan dua lapis sorot dan garis luar."""
    box(ctx, x, y, w, h, base, r)
    rect(ctx, x + 2, y + 2, max(0, w - 4), max(0, h * 0.20), light, 0.55)
    rect(ctx, x + 2, y + h - 4, max(0, w - 4), 2, dark, 0.55)


def wood(ctx: cairo.Context, x: float, y: float, w: float, h: float,
         r: float = 3.0) -> None:
    box(ctx, x, y, w, h, (0.55, 0.35, 0.19), r)
    for i in range(1, max(1, int(h // 6))):
        line(ctx, x + 2, y + i * 6, x + w - 2, y + i * 6,
             (0.42, 0.26, 0.14), 0.6, 0.5)


def leaf_cluster(ctx: cairo.Context, cx: float, cy: float, scale: float = 1.0,
                 color: Color = C.LEAF_HEALTHY) -> None:
    for dx, dy, rx, ry in ((-5, 0, 8, 5), (4, -3, 9, 6), (0, 4, 8, 4)):
        ellipse(ctx, cx + dx * scale, cy + dy * scale,
                rx * scale, ry * scale, color)


def dashed_line(ctx: cairo.Context, x1: float, y1: float, x2: float, y2: float,
                color: Color, width: float = 1.0,
                dash: float = 5.0, gap: float = 4.0,
                phase: float = 0.0) -> None:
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
