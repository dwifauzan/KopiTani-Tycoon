"""Bake aset HUD (slot hotbar, panel inventaris, bingkai bar boss) ke
assets/png/ui/. Gaya mengikuti referensi docs/reference-terraria/ (slot bulat biru tua,
slot terpilih emas, bar boss berbingkai logam), tetapi gambarnya orisinal.

1 piksel PNG = 1 unit HUD (kanvas 320x180). PNG boleh diedit manual sesudahnya.

    python tools/bake_ui_png.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cairo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from game.hud import ui  # noqa: E402
from art.pixel.image import ROOT  # noqa: E402

OUT = ROOT / "ui"

OUTLINE = (0.05, 0.05, 0.12, 1.0)
SLOT_FILL = (0.20, 0.25, 0.52, 0.80)
SLOT_LIGHT = (0.33, 0.40, 0.70, 0.85)
SLOT_DARK = (0.13, 0.16, 0.36, 0.85)
GOLD = (0.98, 0.80, 0.26, 1.0)
GOLD_LIGHT = (1.0, 0.94, 0.58, 1.0)
GOLD_DARK = (0.78, 0.50, 0.12, 1.0)
IRON = (0.42, 0.42, 0.55, 1.0)
IRON_LIGHT = (0.70, 0.70, 0.82, 1.0)
IRON_DARK = (0.20, 0.20, 0.30, 1.0)
ROAST = (0.36, 0.20, 0.12, 1.0)
ROAST_LIGHT = (0.58, 0.36, 0.20, 1.0)
ORB = (0.16, 0.07, 0.18, 1.0)


def _px(ctx: cairo.Context, x: int, y: int, w: int, h: int, rgba) -> None:
    ctx.set_source_rgba(*rgba)
    ctx.rectangle(x, y, w, h)
    ctx.fill()


def _round(ctx: cairo.Context, x: int, y: int, w: int, h: int, rgba) -> None:
    """Kotak bersudut tumpul 2 piksel."""
    _px(ctx, x + 2, y, w - 4, h, rgba)
    _px(ctx, x, y + 2, w, h - 4, rgba)
    _px(ctx, x + 1, y + 1, w - 2, h - 2, rgba)


def _bevel(ctx: cairo.Context, x: int, y: int, w: int, h: int,
           fill, light, dark) -> None:
    """Bingkai gelap + isi dengan sorot kiri-atas dan bayang kanan-bawah."""
    ctx.set_operator(cairo.OPERATOR_SOURCE)  # isi transparan menimpa outline
    _round(ctx, x, y, w, h, OUTLINE)
    _round(ctx, x + 1, y + 1, w - 2, h - 2, fill)
    ctx.set_operator(cairo.OPERATOR_OVER)
    _px(ctx, x + 3, y + 1, w - 6, 1, light)
    _px(ctx, x + 1, y + 3, 1, h - 6, light)
    _px(ctx, x + 3, y + h - 2, w - 6, 1, dark)
    _px(ctx, x + w - 2, y + 3, 1, h - 6, dark)


def slot(ctx: cairo.Context) -> None:
    s = ui.SLOT
    _bevel(ctx, 0, 0, s, s, SLOT_FILL, SLOT_LIGHT, SLOT_DARK)
    # pola halus di pojok agar slot kosong tidak terlihat datar
    for i in range(3):
        _px(ctx, s - 5 + i, s - 3 - i, 1, 1, SLOT_LIGHT[:3] + (0.25,))


def slot_selected(ctx: cairo.Context) -> None:
    s = ui.SLOT + 4
    _bevel(ctx, 0, 0, s, s, GOLD, GOLD_LIGHT, GOLD_DARK)
    _px(ctx, 3, 3, 2, 1, (1, 1, 1, 0.9))  # kilau
    _px(ctx, 3, 4, 1, 1, (1, 1, 1, 0.9))


PLUM = (0.27, 0.18, 0.33, 0.97)
PLUM_LIGHT = (0.40, 0.28, 0.46, 0.97)
BURLAP = (0.80, 0.66, 0.42, 1.0)
BURLAP_DARK = (0.55, 0.42, 0.25, 1.0)
GLOW = (0.88, 0.27, 0.48, 1.0)


def _bag_icon(ctx: cairo.Context, x: int, y: int) -> None:
    """Karung goni 9x10 berikat tali untuk judul tas."""
    _px(ctx, x + 3, y, 3, 2, BURLAP_DARK)          # leher karung
    _px(ctx, x + 2, y + 2, 5, 1, GOLD_DARK)        # tali
    _round(ctx, x, y + 3, 9, 7, OUTLINE)
    _round(ctx, x + 1, y + 3, 7, 6, BURLAP)
    _px(ctx, x + 2, y + 4, 1, 3, (1, 0.9, 0.7, 1))  # sorot
    _px(ctx, x + 4, y + 6, 2, 2, ROAST)             # cap biji kopi


def inventory_panel(ctx: cairo.Context) -> None:
    w, h = ui.INV_W, ui.INV_H
    body = (0.09, 0.11, 0.26, 0.88)
    ctx.set_operator(cairo.OPERATOR_SOURCE)
    _round(ctx, 0, 0, w, h, OUTLINE)
    _round(ctx, 1, 1, w - 2, h - 2, GOLD_DARK)      # bingkai emas
    _round(ctx, 2, 2, w - 4, h - 4, body)
    ctx.set_operator(cairo.OPERATOR_OVER)
    _px(ctx, 3, h - 3, w - 6, 1, SLOT_DARK)
    # pita judul dua nada + garis emas ganda
    _px(ctx, 2, 2, w - 4, 12, PLUM)
    _px(ctx, 2, 2, w - 4, 2, PLUM_LIGHT)
    _px(ctx, 2, 14, w - 4, 1, GOLD)
    _px(ctx, 2, 15, w - 4, 1, GOLD_DARK)
    _bag_icon(ctx, 5, 3)
    # siku emas di sudut bawah
    for x, dx in ((4, 1), (w - 5, -1)):
        _px(ctx, min(x, x + 3 * dx), h - 5, 4, 1, GOLD)
        _px(ctx, x, h - 8, 1, 4, GOLD)
    # garis putus-putus pemisah footer
    for x in range(8, w - 8, 3):
        _px(ctx, x, h - 14, 2, 1, (0.60, 0.48, 0.20, 0.7))


def boss_bar(ctx: cairo.Context) -> None:
    w = ui.BOSS_BAR[2]
    fx, fy, fw, fh = ui.BOSS_FILL
    # duri di batas segel (atas) dan wajik lambang tengah
    for i in (1, 2):
        sx = fx + fw * i // 3
        _px(ctx, sx, fy - 5, 1, 2, OUTLINE)
        _px(ctx, sx - 1, fy - 4, 3, 1, IRON_LIGHT)
    # badan bar: besi bertepi gelap, lubang isi transparan
    _px(ctx, fx - 3, fy - 3, fw + 6, fh + 6, OUTLINE)
    _px(ctx, fx - 2, fy - 2, fw + 4, fh + 4, IRON)
    _px(ctx, fx - 2, fy - 2, fw + 4, 1, IRON_LIGHT)
    _px(ctx, fx - 2, fy + fh + 1, fw + 4, 1, IRON_DARK)
    for x in range(fx, fx + fw, 6):  # paku keling di bingkai
        _px(ctx, x + 2, fy - 2, 1, 1, IRON_DARK)
    _px(ctx, fx - 1, fy - 1, fw + 2, fh + 2, OUTLINE)
    ctx.set_operator(cairo.OPERATOR_CLEAR)
    ctx.rectangle(fx, fy, fw, fh)
    ctx.fill()
    ctx.set_operator(cairo.OPERATOR_OVER)
    cx = fx + fw // 2
    for i in range(4):
        _px(ctx, cx - 3 + i, fy - 7 + i, 7 - 2 * i, 1, OUTLINE)
    for i in range(3):
        _px(ctx, cx - 2 + i, fy - 6 + i, 5 - 2 * i, 1,
            GOLD if i else GOLD_LIGHT)
    # dudukan permata segel di bawah tiap segmen (permata digambar ui.py)
    for i in range(3):
        gx = fx + fw * (2 * i + 1) // 6
        _px(ctx, gx - 3, fy + fh + 2, 7, 4, OUTLINE)
        _px(ctx, gx - 2, fy + fh + 2, 5, 3, IRON)
        _px(ctx, gx - 1, fy + fh + 2, 3, 2, OUTLINE)
    # ujung kanan: mata tombak
    tip = fx + fw + 3
    for i in range(w - tip):
        _px(ctx, tip + i, fy - 2 + i, 1, max(1, fh + 4 - 2 * i), OUTLINE)
        if fh + 2 - 2 * i > 0:
            _px(ctx, tip + i, fy - 1 + i, 1, fh + 2 - 2 * i, IRON)
            _px(ctx, tip + i, fy - 1 + i, 1, 1, IRON_LIGHT)
    # lambang kiri: bola segel Sang Penguasa, biji kopi bermahkota
    r, cy = 11, 12
    ctx.set_antialias(cairo.ANTIALIAS_NONE)
    for k in range(8):  # sinar duri ungu di belakang bola
        a = k * math.pi / 4 + math.pi / 8
        ctx.set_source_rgba(*OUTLINE)
        ctx.arc(r + math.cos(a) * (r - 1), cy + math.sin(a) * (r - 1),
                2, 0, 2 * math.pi)
        ctx.fill()
    for radius, color in ((r - 1, OUTLINE), (r - 2, GOLD_DARK),
                          (r - 3, GOLD), (r - 4, OUTLINE), (r - 5, ORB)):
        ctx.set_source_rgba(*color)
        ctx.arc(r, cy, radius, 0, 2 * math.pi)
        ctx.fill()
    _px(ctx, 5, 6, 2, 1, GOLD_LIGHT)            # kilau cincin
    _round(ctx, 8, 10, 7, 8, OUTLINE)            # biji kopi
    _round(ctx, 9, 10, 5, 7, ROAST)
    _px(ctx, 11, 11, 1, 5, OUTLINE)             # alur biji
    _px(ctx, 10, 11, 1, 2, ROAST_LIGHT)
    for x in (8, 11, 14):                        # mahkota tiga taring
        _px(ctx, x, 6, 1, 2, GOLD)
    _px(ctx, 8, 8, 7, 2, GOLD)
    _px(ctx, 11, 8, 1, 1, GLOW)                  # permata mahkota


_HEART = (".OOO.OOO.",
          "OHHROHRRO",
          "OHRRRRRRO",
          "ORRRRRRRO",
          ".ORRRRRO.",
          "..ORRRO..",
          "...ORO...",
          "....O....")


def _heart(ctx: cairo.Context, fill, light) -> None:
    palette = {"O": OUTLINE, "R": fill, "H": light}
    for y, row in enumerate(_HEART):
        for x, ch in enumerate(row):
            if ch in palette:
                _px(ctx, x, y, 1, 1, palette[ch])


def heart_full(ctx: cairo.Context) -> None:
    _heart(ctx, (0.86, 0.22, 0.30, 1.0), (1.0, 0.70, 0.72, 1.0))


def heart_empty(ctx: cairo.Context) -> None:
    _heart(ctx, (0.20, 0.13, 0.22, 0.85), (0.30, 0.22, 0.34, 0.85))


ASSETS = {
    "heart_full": (heart_full, (9, 8)),
    "heart_empty": (heart_empty, (9, 8)),
    "slot": (slot, (ui.SLOT, ui.SLOT)),
    "slot_selected": (slot_selected, (ui.SLOT + 4, ui.SLOT + 4)),
    "inventory_panel": (inventory_panel, (ui.INV_W, ui.INV_H)),
    "boss_bar": (boss_bar, ui.BOSS_BAR[2:]),
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (draw, (w, h)) in ASSETS.items():
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        ctx = cairo.Context(surface)
        ctx.set_antialias(cairo.ANTIALIAS_NONE)
        draw(ctx)
        surface.write_to_png(str(OUT / f"{name}.png"))
        print(f"tulis ui/{name}.png {w}x{h}")


if __name__ == "__main__":
    main()
