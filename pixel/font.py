"""Font sans-serif untuk UI dan label, dengan ukuran stabil pada transformasi."""
from __future__ import annotations

import cairo

from docs import colors as C

_FONT_SCALE = 7.0
_METRICS = cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 1, 1))


def _device_px(ctx: cairo.Context, size: float, px: float | None) -> int:
    scale = abs(ctx.user_to_device_distance(1.0, 0.0)[0]) or 1.0
    if px is not None:
        return max(1, round(px * scale))
    return max(1, round(size * scale / 6.0))


def _select_font(ctx: cairo.Context, family: str, bold: bool,
                 size: float) -> None:
    weight = cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL
    ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL, weight)
    ctx.set_font_size(size)


def text_width(value: str, px: float = 1.0, bold: bool = True,
               family: str = "Sans") -> float:
    """Lebar teks dalam unit logis, untuk menjaga perataan label tetap tepat."""
    _select_font(_METRICS, family, bold, _FONT_SCALE * px)
    return _METRICS.text_extents(str(value)).x_advance


def text(ctx: cairo.Context, x: float, y: float, value: object,
         color: C.Color = C.UI_TEXT, size: float = 6.0,
         align: str = "left", px: float | None = None,
         shadow: C.Color | None = None, alpha: float = 1.0,
         bold: bool = True, family: str = "Sans") -> None:
    """Gambar teks sans-serif anti-alias; ``y`` adalah garis dasar teks."""
    scale_px = _device_px(ctx, size, px)
    font_size = _FONT_SCALE * scale_px
    s = str(value)
    dx, dy = ctx.user_to_device(x, y)

    ctx.save()
    ctx.identity_matrix()
    ctx.set_antialias(cairo.ANTIALIAS_GRAY)
    _select_font(ctx, family, bold, font_size)
    extents = ctx.text_extents(s)
    if align == "center":
        dx -= extents.x_advance / 2.0
    elif align == "right":
        dx -= extents.x_advance

    if shadow is not None:
        C.set_source(ctx, shadow, alpha)
        ctx.move_to(dx + scale_px, dy + scale_px)
        ctx.show_text(s)
    C.set_source(ctx, color, alpha)
    ctx.move_to(dx, dy)
    ctx.show_text(s)
    ctx.restore()
