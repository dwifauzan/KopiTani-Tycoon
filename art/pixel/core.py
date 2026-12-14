"""Inti pixel art: grid sprite logis, garis luar otomatis, dan layer statis.

[GRAFKOM] Procedural modeling + rasterisasi: objek dibangun sebagai grid
piksel logis (1 piksel = ``P`` unit world) lalu digambar sebagai persegi
Pycairo. Dunia dirender pada 480x270 tanpa antialias lalu diperbesar 2x
dengan filter nearest-neighbour, sehingga semua bentuk tampil berpiksel.
"""
from __future__ import annotations

import math
from typing import Callable

import cairo

from art import colors as C

P = 2  # unit world per piksel pixel art (world 960x540 -> grid 480x270)

Color = C.Color


def snap(value: float, step: float = P) -> float:
    """Bulatkan koordinat ke kelipatan P agar semua bentuk tepat di grid piksel."""
    return round(value / step) * step


class Sprite:
    """Grid piksel logis. Koordinat (x, y) dalam piksel, bukan unit world."""

    def __init__(self, width: int, height: int) -> None:
        self.w = int(width)
        self.h = int(height)
        self.px: dict[tuple[int, int], Color] = {}
        self._runs: list[tuple[int, int, int, Color]] | None = None

    # ---------------------------------------------------------- menggambar
    def set(self, x: int, y: int, color: Color) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[(int(x), int(y))] = color
            self._runs = None

    def get(self, x: int, y: int) -> Color | None:
        return self.px.get((x, y))

    def rect(self, x: int, y: int, w: int, h: int, color: Color) -> None:
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                self.set(xx, yy, color)

    def disc(self, cx: float, cy: float, r: float, color: Color) -> None:
        for yy in range(int(cy - r) - 1, int(cy + r) + 2):
            for xx in range(int(cx - r) - 1, int(cx + r) + 2):
                if (xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def line(self, x0: int, y0: int, x1: int, y1: int, color: Color) -> None:
        """Garis Bresenham 1 piksel."""
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def rows(self, x: int, y: int, rows: list[str],
             palette: dict[str, Color]) -> None:
        """Tempel peta karakter; '.' atau spasi = transparan."""
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch in palette:
                    self.set(x + dx, y + dy, palette[ch])

    def outline(self, color: Color = C.PX_OUTLINE) -> "Sprite":
        """Tambah garis luar 1 piksel di sekitar piksel terisi (4 tetangga)."""
        filled = set(self.px)
        for (x, y) in filled:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (nx, ny) not in filled:
                    self.set(nx, ny, color)
        return self

    def shade_edges(self, light: float = 0.22, dark: float = 0.28) -> "Sprite":
        """Sorot sisi atas dan bayangan sisi bawah tiap massa piksel."""
        filled = dict(self.px)
        for (x, y), color in filled.items():
            if (x, y - 1) not in filled:
                self.set(x, y, C.lighten(color, light))
            elif (x, y + 1) not in filled:
                self.set(x, y, C.darken(color, dark))
        return self

    # -------------------------------------------------------------- render
    def _build_runs(self) -> list[tuple[int, int, int, Color]]:
        runs: list[tuple[int, int, int, Color]] = []
        by_row: dict[int, list[tuple[int, Color]]] = {}
        for (x, y), color in self.px.items():
            by_row.setdefault(y, []).append((x, color))
        for y, cells in by_row.items():
            cells.sort(key=lambda item: item[0])
            start, prev, color = cells[0][0], cells[0][0], cells[0][1]
            for x, c in cells[1:]:
                if x == prev + 1 and c == color:
                    prev = x
                    continue
                runs.append((start, y, prev - start + 1, color))
                start, prev, color = x, x, c
            runs.append((start, y, prev - start + 1, color))
        return runs

    def draw(self, ctx: cairo.Context, x: float, y: float,
             px: float = P, alpha: float = 1.0) -> None:
        """Gambar sprite; (x, y) = sudut kiri-atas dalam unit world."""
        if self._runs is None:
            self._runs = self._build_runs()
        ctx.save()
        ctx.translate(x, y)
        by_color: dict[Color, list[tuple[int, int, int]]] = {}
        for rx, ry, rw, color in self._runs:
            by_color.setdefault(color, []).append((rx, ry, rw))
        for color, items in by_color.items():
            for rx, ry, rw in items:
                ctx.rectangle(rx * px, ry * px, rw * px, px)
            C.set_source(ctx, color, alpha)
            ctx.fill()
        ctx.restore()


def hash01(*values: int) -> float:
    """Noise deterministik 0..1 untuk tekstur prosedural."""
    h = 2166136261
    for v in values:
        h = ((h ^ (int(v) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 1274126177) & 0xFFFFFFFF
    return (h & 0xFFFF) / 65535.0


# --------------------------------------------------------------- tekstur
def texture(sprite: Sprite, x: int, y: int, w: int, h: int, base: Color,
            light: Color, dark: Color, seed: int = 0,
            density: float = 0.12) -> None:
    """Isi area dengan warna dasar dan bintik terang/gelap (tanah, batu)."""
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            n = hash01(xx, yy, seed)
            if n < density * 0.5:
                sprite.set(xx, yy, dark)
            elif n > 1.0 - density * 0.5:
                sprite.set(xx, yy, light)
            else:
                sprite.set(xx, yy, base)


def bricks(sprite: Sprite, x: int, y: int, w: int, h: int, base: Color,
           light: Color, dark: Color, bw: int = 8, bh: int = 4,
           seed: int = 0) -> None:
    """Dinding bata/batu bersusun selang-seling dengan nat gelap."""
    for yy in range(y, y + h):
        row = (yy - y) // bh
        offset = (bw // 2) if row % 2 else 0
        for xx in range(x, x + w):
            lx = (xx - x + offset) % bw
            ly = (yy - y) % bh
            if ly == bh - 1 or lx == bw - 1:
                sprite.set(xx, yy, dark)
            elif ly == 0:
                sprite.set(xx, yy, light)
            else:
                n = hash01(xx // bw, row, seed)
                sprite.set(xx, yy, C.darken(base, 0.08) if n < 0.3 else base)


def planks(sprite: Sprite, x: int, y: int, w: int, h: int, base: Color,
           light: Color, dark: Color, ph: int = 4, seed: int = 0,
           vertical: bool = False) -> None:
    """Papan kayu dengan garis sambungan dan serat acak."""
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            a, b = ((xx - x), (yy - y)) if vertical else ((yy - y), (xx - x))
            board = a // ph
            if a % ph == ph - 1:
                color = dark
            elif a % ph == 0:
                color = light
            else:
                joint = int(hash01(board, seed) * 23) + 9
                if (b + board * 7) % joint == 0:
                    color = dark
                elif hash01(xx, yy, seed) < 0.06:
                    color = C.darken(base, 0.12)
                else:
                    color = base
            sprite.set(xx, yy, color)


def block(ctx: cairo.Context, x: float, y: float, w: float, h: float,
          color: Color, notch: bool = True, alpha: float = 1.0,
          edge: Color = C.PX_OUTLINE) -> None:
    """Blok pixel art: isi rata, sorot atas, bayangan bawah, garis luar 1 px.

    ``notch`` memotong piksel sudut agar tampak membulat.
    """
    x, y = snap(x), snap(y)
    w, h = max(P * 2, snap(w)), max(P * 2, snap(h))
    ctx.save()
    C.set_source(ctx, color, alpha)
    ctx.rectangle(x + P, y + P, w - 2 * P, h - 2 * P)
    ctx.fill()
    if h >= P * 5:
        C.set_source(ctx, C.lighten(color, 0.22), alpha)
        ctx.rectangle(x + P, y + P, w - 2 * P, P)
        ctx.fill()
        C.set_source(ctx, C.darken(color, 0.25), alpha)
        ctx.rectangle(x + P, y + h - 2 * P, w - 2 * P, P)
        ctx.fill()
    C.set_source(ctx, edge, alpha)
    ctx.rectangle(x + P, y, w - 2 * P, P)
    ctx.rectangle(x + P, y + h - P, w - 2 * P, P)
    ctx.rectangle(x, y + P, P, h - 2 * P)
    ctx.rectangle(x + w - P, y + P, P, h - 2 * P)
    if not notch:
        for cx, cy in ((x, y), (x + w - P, y), (x, y + h - P),
                       (x + w - P, y + h - P)):
            ctx.rectangle(cx, cy, P, P)
    ctx.fill()
    ctx.restore()


# ------------------------------------------------------------ layer statis
_LAYERS: dict[object, cairo.ImageSurface] = {}


def layer(ctx: cairo.Context, key: object, width: int, height: int,
          draw: Callable[[cairo.Context], None]) -> None:
    """Gambar layer statis sekali ke surface kecil, lalu pakai ulang.

    Surface berukuran (width/P, height/P) dan ditempel dengan filter
    nearest-neighbour, sehingga hasilnya identik dengan menggambar langsung.
    """
    surface = _LAYERS.get(key)
    if surface is None:
        if len(_LAYERS) > 48:
            _LAYERS.clear()
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32,
                                     int(math.ceil(width / P)),
                                     int(math.ceil(height / P)))
        sub = cairo.Context(surface)
        sub.scale(1.0 / P, 1.0 / P)
        sub.set_antialias(cairo.ANTIALIAS_NONE)
        draw(sub)
        surface.flush()
        _LAYERS[key] = surface
    ctx.save()
    ctx.scale(P, P)
    ctx.set_source_surface(surface, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_NEAREST)
    ctx.paint()
    ctx.restore()
