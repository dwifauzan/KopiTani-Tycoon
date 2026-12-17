"""Font sans-serif untuk UI dan label, dengan ukuran stabil pada transformasi.

Dunia dirender di grid kecil 480x270 lalu diperbesar; teks yang ikut
diperbesar jadi kabur. Selama ``defer()`` aktif, teks hanya dicatat lalu
``flush()`` menggambarnya tajam di kanvas besar, di atas dunia.
"""
from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

import cairo

from art import colors as C

_FONT_SCALE = 7.0
_METRICS = cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 1, 1))
_deferred: list[tuple] | None = None
# Cairo versi WebAssembly dibangun tanpa FreeType/fontconfig, jadi di browser
# huruf dirasterisasi pygame.font lalu ditempel sebagai mask Cairo.
# shortcut: web selalu memakai freesansbold (Monospace & non-bold ikut tebal),
# cukup untuk HUD; bundel TTF lain bila perlu.
WEB_TEXT = sys.platform == "emscripten"


@lru_cache(maxsize=None)
def _pg_font(px: int):
    import pygame
    pygame.font.init()
    # Path langsung (bukan None) agar ukuran = em piksel seperti Cairo.
    path = Path(pygame.__file__).parent / pygame.font.get_default_font()
    return pygame.font.Font(str(path), px)


@lru_cache(maxsize=1024)
def _pg_mask(value: str, px: int) -> tuple[cairo.ImageSurface, int]:
    """Teks -> (mask A8, ascent); di-cache karena label HUD jarang berubah."""
    import pygame
    font = _pg_font(px)
    surf = font.render(value, True, (255, 255, 255))
    w, h = surf.get_size()
    alpha = pygame.image.tobytes(surf, "RGBA")[3::4]
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_A8, w)
    data = bytearray(b"".join(alpha[y * w:(y + 1) * w].ljust(stride, b"\0")
                              for y in range(h)))
    mask = cairo.ImageSurface.create_for_data(data, cairo.FORMAT_A8, w, h,
                                              stride)
    return mask, font.get_ascent()


def _advance(ctx: cairo.Context, value: str, family: str, bold: bool,
             size: float) -> float:
    if WEB_TEXT:
        return _pg_font(max(1, round(size))).size(value)[0]
    _select_font(ctx, family, bold, size)
    return ctx.text_extents(value).x_advance


def _show(ctx: cairo.Context, x: float, y: float, value: str,
          size: float) -> None:
    """Gambar teks dengan garis dasar di y memakai sumber warna aktif."""
    if not WEB_TEXT:
        ctx.move_to(x, y)
        ctx.show_text(value)
    elif value:
        mask, ascent = _pg_mask(value, max(1, round(size)))
        ctx.mask_surface(mask, round(x), round(y) - ascent)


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
    return _advance(_METRICS, str(value), family, bold, _FONT_SCALE * px)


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
    advance = _advance(ctx, value, family, bold, font_px)
    if align == "center":
        dx -= advance / 2.0
    elif align == "right":
        dx -= advance
    if shadow is not None:
        off = max(1.0, font_px / _FONT_SCALE)
        C.set_source(ctx, shadow, alpha)
        _show(ctx, dx + off, dy + off, value, font_px)
    C.set_source(ctx, color, alpha)
    _show(ctx, dx, dy, value, font_px)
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
