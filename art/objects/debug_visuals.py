"""Gambar bantu Debug Mode F9: bounding box dan panel informasi."""
from __future__ import annotations

import cairo

from art import colors as C
from . import common as D


def draw_bounding_box(ctx: cairo.Context,
                      corners: tuple[tuple[float, float], ...],
                      color: tuple[float, float, float],
                      label: str = "") -> None:
    """Kotak batas node + label saat Debug F9 (renderer.py)."""
    if not corners:
        return
    ctx.save()
    ctx.new_path()
    ctx.move_to(*corners[0])
    for point in corners[1:]:
        ctx.line_to(*point)
    ctx.close_path()
    D.rgb(ctx, color, 0.85)
    ctx.set_line_width(1.0)
    ctx.stroke()
    if label:
        x = min(point[0] for point in corners)
        y = min(point[1] for point in corners)
        D.text(ctx, x + 2, y - 2, label, 6.0, color, True)
    ctx.restore()


def draw_debug_panel(ctx: cairo.Context, x: float, y: float,
                     width: float, height: float,
                     lines: list[str], title: str = "DEBUG",
                     line_height: float = 11.0,
                     size: float = 8.0) -> None:
    """Panel teks Debug F9: FPS, pohon scene, posisi (renderer.py)."""
    ctx.save()
    D.rounded(ctx, x, y, width, height, 8)
    D.rgb(ctx, (0.08, 0.09, 0.09), 0.88)
    ctx.fill_preserve()
    D.rgb(ctx, C.UI_GOLD, 0.9)
    ctx.set_line_width(1.2)
    ctx.stroke()
    D.text(ctx, x + 10, y + 16, title, size + 2, C.UI_GOLD, True,
           family="Monospace")
    for index, line in enumerate(lines):
        D.text(ctx, x + 10, y + 30 + index * line_height, line, size,
               (0.95, 0.94, 0.86), False, family="Monospace")
    ctx.restore()
