"""Font sans-serif untuk UI dan label, dengan ukuran stabil pada transformasi.

Dunia dirender di grid kecil 480x270 lalu diperbesar; teks yang ikut
diperbesar jadi kabur. Selama ``defer()`` aktif, teks hanya dicatat lalu
``flush()`` menggambarnya tajam di kanvas besar, di atas dunia.
"""
from __future__ import annotations

import cairo

from art import colors as C

_FONT_SCALE = 7.0
_METRICS = cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 1, 1))
_deferred: list[tuple] | None = None


def _device_px(ctx: cairo.Context, size: float, px: float | None) -> int:
    """Ukuran font dalam piksel layar nyata (memperhitungkan skala ctx)."""
    scale = abs(ctx.user_to_device_distance(1.0, 0.0)[0]) or 1.0
    if px is not None:
        return max(1, round(px * scale))
    return max(1, round(size * scale / 6.0))


def _select_font(ctx: cairo.Context, family: str, bold: bool,
                 size: float) -> None:
    """Pilih jenis, tebal, dan ukuran font pada ctx."""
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
    font_px = _FONT_SCALE * _device_px(ctx, size, px)
    dx, dy = ctx.user_to_device(x, y)
    draw_device(ctx, dx, dy, str(value), color, font_px, align, shadow,
                alpha, bold, family)


def text_px(ctx: cairo.Context, x: float, y: float, value: str,
            color: C.Color, font_px: float, align: str = "left",
            shadow: C.Color | None = None, alpha: float = 1.0,
            bold: bool = True, family: str = "Sans") -> None:
    """Seperti ``text`` tetapi ukuran font bebas (unit pengguna, tanpa
    pembulatan); dipakai label aset PNG yang diputar ulang."""
    scale = abs(ctx.user_to_device_distance(1.0, 0.0)[0]) or 1.0
    dx, dy = ctx.user_to_device(x, y)
    draw_device(ctx, dx, dy, value, color, font_px * scale, align, shadow,
                alpha, bold, family)


def draw_device(ctx: cairo.Context, dx: float, dy: float, value: str,
                color: C.Color, font_px: float, align: str = "left",
                shadow: C.Color | None = None, alpha: float = 1.0,
                bold: bool = True, family: str = "Sans") -> None:
    """Teks di koordinat perangkat; dicatat dulu bila ``defer()`` aktif."""
    entry = (dx, dy, value, color, font_px, align, shadow, alpha, bold,
             family)
    if _deferred is not None:
        _deferred.append(entry)
        return
    _paint(ctx, entry, 1.0)


def _paint(ctx: cairo.Context, entry: tuple, zoom: float,
           offset: tuple[float, float] = (0.0, 0.0)) -> None:
    """Gambar satu entri teks yang sudah dicatat defer() ke kanvas besar."""
    dx, dy, value, color, font_px, align, shadow, alpha, bold, family = entry
    dx, dy = dx * zoom + offset[0], dy * zoom + offset[1]
    font_px *= zoom
    ctx.save()
    ctx.identity_matrix()
    ctx.set_antialias(cairo.ANTIALIAS_GRAY)
    _select_font(ctx, family, bold, font_px)
    advance = ctx.text_extents(value).x_advance
    if align == "center":
        dx -= advance / 2.0
    elif align == "right":
        dx -= advance
    if shadow is not None:
        off = max(1.0, font_px / _FONT_SCALE)
        C.set_source(ctx, shadow, alpha)
        ctx.move_to(dx + off, dy + off)
        ctx.show_text(value)
    C.set_source(ctx, color, alpha)
    ctx.move_to(dx, dy)
    ctx.show_text(value)
    ctx.restore()


def defer() -> None:
    """Mulai mencatat teks (pass dunia beresolusi rendah)."""
    global _deferred
    _deferred = []


def flush(ctx: cairo.Context, zoom: float,
          offset: tuple[float, float] = (0.0, 0.0)) -> None:
    """[GRAFKOM] Gambar teks yang dicatat ``zoom`` kali lebih besar di
    kanvas penuh: posisi ikut dunia, hurufnya tetap tajam."""
    global _deferred
    entries, _deferred = _deferred or [], None
    for entry in entries:
        _paint(ctx, entry, zoom, offset)


def collect() -> list[tuple]:
    """Ambil teks yang dicatat tanpa menggambarnya (bake label PNG)."""
    global _deferred
    entries, _deferred = _deferred or [], None
    return entries


def cancel() -> None:
    """Buang antrean teks defer tanpa menggambar (saat render gagal)."""
    global _deferred
    _deferred = None
