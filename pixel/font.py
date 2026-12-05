"""Font bitmap 3x5 (huruf kapital) untuk teks dunia, HUD, dan debug.

Teks digambar di ruang device dengan ukuran piksel bulat, jadi selalu tajam
pada skala apa pun (world 0.5x, HUD 3x, debug 1x).
"""
from __future__ import annotations

import cairo

from docs import colors as C

_GLYPHS = {
    "A": ".#./#.#/###/#.#/#.#", "B": "##./#.#/##./#.#/##.",
    "C": ".##/#../#../#../.##", "D": "##./#.#/#.#/#.#/##.",
    "E": "###/#../##./#../###", "F": "###/#../##./#../#..",
    "G": ".##/#../#.#/#.#/.##", "H": "#.#/#.#/###/#.#/#.#",
    "I": "###/.#./.#./.#./###", "J": "..#/..#/..#/#.#/.#.",
    "K": "#.#/#.#/##./#.#/#.#", "L": "#../#../#../#../###",
    "M": "#.#/###/###/#.#/#.#", "N": "##./#.#/#.#/#.#/#.#",
    "O": ".#./#.#/#.#/#.#/.#.", "P": "##./#.#/##./#../#..",
    "Q": ".#./#.#/#.#/##./.##", "R": "##./#.#/##./#.#/#.#",
    "S": ".##/#../.#./..#/##.", "T": "###/.#./.#./.#./.#.",
    "U": "#.#/#.#/#.#/#.#/###", "V": "#.#/#.#/#.#/#.#/.#.",
    "W": "#.#/#.#/###/###/#.#", "X": "#.#/#.#/.#./#.#/#.#",
    "Y": "#.#/#.#/.#./.#./.#.", "Z": "###/..#/.#./#../###",
    "0": "###/#.#/#.#/#.#/###", "1": ".#./##./.#./.#./###",
    "2": "##./..#/.#./#../###", "3": "##./..#/.#./..#/##.",
    "4": "#.#/#.#/###/..#/..#", "5": "###/#../##./..#/##.",
    "6": ".##/#../###/#.#/###", "7": "###/..#/.#./.#./.#.",
    "8": "###/#.#/###/#.#/###", "9": "###/#.#/###/..#/##.",
    " ": ".../.../.../.../...", ".": ".../.../.../.../.#.",
    ",": ".../.../.../.#./#..", ":": ".../.#./.../.#./...",
    ";": ".../.#./.../.#./#..", "!": ".#./.#./.#./.../.#.",
    "?": "##./..#/.#./.../.#.", "-": ".../.../###/.../...",
    "+": ".../.#./###/.#./...", "/": "..#/..#/.#./#../#..",
    "(": ".#./#../#../#../.#.", ")": ".#./..#/..#/..#/.#.",
    "[": "##./#../#../#../##.", "]": ".##/..#/..#/..#/.##",
    "%": "#.#/..#/.#./#../#.#", "&": ".#./#.#/.#./#.#/.##",
    "'": ".#./.#./.../.../...", '"': "#.#/#.#/.../.../...",
    "=": ".../###/.../###/...", "<": "..#/.#./#../.#./..#",
    ">": "#../.#./..#/.#./#..", "_": ".../.../.../.../###",
    "#": "#.#/###/#.#/###/#.#", "*": ".../#.#/.#./#.#/...",
    "|": ".#./.#./.#./.#./.#.", "•": ".../.../.#./.../...",
}
_RUNS: dict[str, list[tuple[int, int, int]]] = {}
for _ch, _pattern in _GLYPHS.items():
    _runs = []
    for _y, _row in enumerate(_pattern.split("/")):
        _x = 0
        while _x < 3:
            if _row[_x] == "#":
                _start = _x
                while _x < 3 and _row[_x] == "#":
                    _x += 1
                _runs.append((_start, _y, _x - _start))
            else:
                _x += 1
    _RUNS[_ch] = _runs


def _device_px(ctx: cairo.Context, size: float, px: float | None) -> int:
    scale = abs(ctx.user_to_device_distance(1.0, 0.0)[0]) or 1.0
    if px is not None:
        return max(1, round(px * scale))
    return max(1, round(size * scale / 6.0))


def text_width(value: str, px: float = 1.0) -> float:
    """Lebar teks dalam satuan piksel font * px (advance 4, tanpa ekor)."""
    return max(0, len(str(value)) * 4 - 1) * px


def text(ctx: cairo.Context, x: float, y: float, value: object,
         color: C.Color = C.UI_TEXT, size: float = 6.0,
         align: str = "left", px: float | None = None,
         shadow: C.Color | None = None, alpha: float = 1.0) -> None:
    """Teks font bitmap. (x, y) = garis dasar seperti ``show_text`` Cairo.

    ``px`` = ukuran satu piksel font dalam unit user; bila kosong diturunkan
    dari ``size`` agar kompatibel dengan pemanggil lama.
    """
    s = str(value).upper()
    d = _device_px(ctx, size, px)
    width = max(0, len(s) * 4 - 1) * d
    dx, dy = ctx.user_to_device(x, y)
    if align == "center":
        dx -= width / 2.0
    elif align == "right":
        dx -= width
    ox, oy = round(dx), round(dy) - 5 * d
    ctx.save()
    ctx.identity_matrix()
    layers = ((shadow, d), (color, 0)) if shadow is not None else ((color, 0),)
    for col, off in layers:
        for i, ch in enumerate(s):
            for rx, ry, rw in _RUNS.get(ch, _RUNS["?"]):
                ctx.rectangle(ox + (i * 4 + rx) * d + off, oy + ry * d + off,
                              rw * d, d)
        C.set_source(ctx, col, alpha)
        ctx.fill()
    ctx.restore()
