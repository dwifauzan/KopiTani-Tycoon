"""Lingkungan Bagian B: eksterior pabrik, interior rumah, interior pabrik."""
from __future__ import annotations

import math

import cairo

from docs import colors as C
from . import common as D


# ------------------------------------------------------------------ eksterior
def draw_factory_exterior(ctx: cairo.Context, x: float, y: float,
                          scale: float = 1.0) -> None:
    """Bangunan pabrik 280x150; x,y adalah sudut kiri-atas."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)

    # Bayangan dan tanah.
    D.ellipse(ctx, 140, 146, 128, 13, C.SHADOW, 0.18)
    D.rect(ctx, -6, 138, 292, 12, (0.47, 0.40, 0.30), 0.55)

    # Badan bangunan.
    D.box(ctx, 0, 42, 280, 112, (0.91, 0.87, 0.76), 5)
    D.rect(ctx, 4, 46, 272, 10, (0.97, 0.94, 0.84), 0.75)

    # Atap bergerigi.
    D.poly(ctx, [(0, 44), (24, 18), (56, 44), (88, 18), (120, 44),
                 (152, 18), (184, 44), (216, 18), (248, 44), (280, 26),
                 (280, 48), (0, 48)], (0.46, 0.23, 0.16))
    D.line(ctx, 0, 47, 280, 47, (0.28, 0.13, 0.09), 2.0)

    # Cerobong asap.
    D.box(ctx, 214, 0, 26, 55, (0.60, 0.35, 0.25), 2)
    for i in range(3):
        D.rect(ctx, 213, 8 + i * 13, 28, 4, (0.48, 0.26, 0.18), 0.9)
    D.rect(ctx, 211, 0, 32, 6, (0.38, 0.24, 0.18))

    # Jendela.
    for wx in (18, 62, 106, 196, 240):
        D.box(ctx, wx, 66, 25, 23, (0.66, 0.85, 0.88), 2)
        D.line(ctx, wx + 12, 66, wx + 12, 89, (0.94, 0.97, 0.95), 1.5)
        D.line(ctx, wx, 77, wx + 25, 77, (0.94, 0.97, 0.95), 1.5)
        D.rect(ctx, wx, 89, 25, 2, (0.48, 0.40, 0.30), 0.8)

    # Papan nama.
    D.box(ctx, 86, 52, 108, 24, (0.28, 0.18, 0.11), 4)
    D.text(ctx, 140, 69, "PABRIK KOPI", 11, C.UI_GOLD, True, "center")

    # Pintu besar dan bingkai.
    D.box(ctx, 108, 92, 74, 58, (0.35, 0.24, 0.17), 3)
    D.rect(ctx, 113, 97, 64, 48, (0.49, 0.33, 0.21), 0.9)
    for i in range(3):
        D.line(ctx, 113, 105 + i * 13, 177, 105 + i * 13,
               (0.32, 0.21, 0.14), 1.1)
    D.circle(ctx, 170, 121, 2.2, C.UI_GOLD)
    D.rect(ctx, 104, 147, 82, 5, (0.40, 0.27, 0.18))

    # Pipa dan ventilasi.
    D.line(ctx, 4, 58, 280, 58, (0.52, 0.48, 0.42), 2.0)
    D.circle(ctx, 190, 58, 3, (0.62, 0.60, 0.55))

    # Petak kecil di dinding.
    D.rect(ctx, 20, 112, 34, 8, (0.70, 0.78, 0.72), 0.8)
    D.rect(ctx, 226, 112, 34, 8, (0.70, 0.78, 0.72), 0.8)
    ctx.restore()


# ------------------------------------------------------------- interior rumah
def draw_window(ctx: cairo.Context, x: float, y: float, w: float = 120,
                h: float = 100) -> None:
    D.box(ctx, x, y, w, h, (0.58, 0.46, 0.31), 5)
    D.rect(ctx, x + 6, y + 6, w - 12, h - 12, (0.62, 0.84, 0.93))
    D.rect(ctx, x + 6, y + h * 0.48, w - 12, h * 0.52,
           (0.49, 0.68, 0.42))
    # Awan dan matahari kecil.
    D.circle(ctx, x + w * 0.72, y + h * 0.25, 10, (1.0, 0.92, 0.57))
    D.ellipse(ctx, x + w * 0.30, y + h * 0.34, 18, 8, (1, 1, 1), 0.9)
    D.line(ctx, x + w / 2, y + 6, x + w / 2, y + h - 6,
           (0.40, 0.30, 0.20), 3)
    D.line(ctx, x + 6, y + h / 2, x + w - 6, y + h / 2,
           (0.40, 0.30, 0.20), 3)
    D.rect(ctx, x - 7, y - 10, w + 14, 8, (0.42, 0.26, 0.16), 0.9)
    # Tirai.
    D.poly(ctx, [(x - 4, y - 4), (x + 22, y - 4), (x + 14, y + h + 6),
                 (x - 8, y + h + 6)], (0.76, 0.22, 0.19), 0.92)
    D.poly(ctx, [(x + w + 4, y - 4), (x + w - 22, y - 4),
                 (x + w - 14, y + h + 6), (x + w + 8, y + h + 6)],
           (0.76, 0.22, 0.19), 0.92)


def draw_door(ctx: cairo.Context, x: float, y: float, w: float = 75,
              h: float = 210, exit_sign: str = "KELUAR") -> None:
    D.box(ctx, x - 7, y - 6, w + 14, h + 8, (0.48, 0.33, 0.20), 4)
    D.box(ctx, x, y, w, h, (0.43, 0.28, 0.17), 3)
    for row in range(3):
        D.rect(ctx, x + 8, y + 14 + row * (h / 3.2), w - 16,
               h / 3.8, (0.51, 0.35, 0.22), 0.95)
        D.line(ctx, x + 8, y + 14 + row * (h / 3.2), x + w - 8,
               y + 14 + row * (h / 3.2), (0.34, 0.21, 0.13), 1.0)
    D.circle(ctx, x + w - 13, y + h * 0.52, 3.0, C.UI_GOLD)
    D.box(ctx, x + 12, y + 8, w - 24, 20, (0.23, 0.18, 0.13), 3)
    D.text(ctx, x + w / 2, y + 22, exit_sign, 7, C.UI_TEXT_LIGHT,
           True, "center")


def draw_bed(ctx: cairo.Context, x: float, y: float, w: float = 190,
             h: float = 100, scale: float = 1.0) -> None:
    D.ellipse(ctx, x + w / 2, y + h - 2, w * 0.52 * scale, 9 * scale, C.SHADOW, 0.16 * scale)
    D.box(ctx, x, y + 12, w * scale, h * scale - 12 * scale, (0.50, 0.33, 0.20), 7 * scale)
    D.box(ctx, x + 6 * scale, y + 6 * scale, (w - 12) * scale, (34) * scale, (0.95, 0.91, 0.80), 8 * scale)
    D.ellipse(ctx, x + 32 * scale, y + 24 * scale, 23 * scale, 11 * scale, (1.0, 0.98, 0.92), 1.0,
              (0.80, 0.74, 0.62))
    D.rect(ctx, x + 8 * scale, y + 44 * scale, (w - 16) * scale, (h - 62) * scale, (0.66, 0.20, 0.17), 0.96 * scale)
    for i in range(4):
        D.line(ctx, x + 12 + i * 42 * scale, y + 46 * scale, x + 26 + i * 42 * scale, y + h * scale - 18 * scale,
               (0.78, 0.30, 0.24), 1.4 * scale)
    D.rect(ctx, x, y + h * scale - 18 * scale, w * scale, 18 * scale, (0.39, 0.25, 0.15))
    D.box(ctx, x + w * scale - 10 * scale, y + 4 * scale, 10 * scale, 28 * scale, (0.42, 0.27, 0.17), 3 * scale)
    D.text(ctx, x + w * scale - 34 * scale, y + 25 * scale, "Z", 10 * scale, C.UI_TEXT_LIGHT, True, "center")


def draw_tv(ctx: cairo.Context, x: float, y: float, w: float = 130,
            h: float = 110, screen_text: str = "PRAKIRAAN", scale: float = 1.0) -> None:
    # Meja TV.
    D.box(ctx, x + 8 * scale, y + h * scale - 24 * scale, (w - 16) * scale, 26 * scale, (0.46, 0.29, 0.17), 3 * scale)
    D.rect(ctx, x + 14 * scale, y + h * scale, 10 * scale, 12 * scale, (0.36, 0.22, 0.13))
    D.rect(ctx, x + w * scale - 24 * scale, y + h * scale, 10 * scale, 12 * scale, (0.36, 0.22, 0.13))
    # Badan TV.
    D.box(ctx, x * scale, y * scale, w * scale, (h - 20) * scale, (0.26, 0.25, 0.24), 8 * scale)
    D.box(ctx, x * scale + 8 * scale, y * scale + 8 * scale, (w - 16) * scale, (h - 42) * scale, (0.13, 0.18, 0.20), 5 * scale)
    D.rect(ctx, x * scale + 12 * scale, y * scale + 12 * scale, (w - 24) * scale, (h - 50) * scale, (0.39, 0.66, 0.72))
    # Layar bergaris.
    for i in range(4):
        D.rect(ctx, x * scale + 16 * scale, y * scale + 18 * scale + i * 11 * scale, (w - 32) * scale, 3 * scale,
               (0.72, 0.88, 0.90), 0.55 * scale)
    words = str(screen_text).upper().split()
    line1, line2 = "", ""
    for word in words:
        candidate = f"{line1} {word}".strip()
        if len(candidate) <= 18 and not line2:
            line1 = candidate
        else:
            line2 = f"{line2} {word}".strip()
    D.text(ctx, x * scale + w * scale / 2, y * scale + 43 * scale, line1[:18], 6.5 * scale, (0.16, 0.25, 0.25),
           True, "center")
    if line2:
        D.text(ctx, x * scale + w * scale / 2, y * scale + 54 * scale, line2[:18], 6.5 * scale, (0.16, 0.25, 0.25),
               True, "center")
    D.text(ctx, x * scale + w * scale / 2, y * scale + 66 * scale, "BESOK", 6 * scale, (0.16, 0.25, 0.25),
           True, "center")
    D.circle(ctx, x * scale + w * scale - 17 * scale, y * scale + h * scale - 32 * scale, 4 * scale, (0.72, 0.20, 0.16))
    D.circle(ctx, x * scale + w * scale - 30 * scale, y * scale + h * scale - 32 * scale, 4 * scale, (0.30, 0.60, 0.30))
    D.rect(ctx, x * scale + 14 * scale, y * scale + h * scale - 30 * scale, (w - 34) * scale, 3 * scale, (0.52, 0.51, 0.48))


def draw_table_set(ctx: cairo.Context, x: float, y: float,
                   w: float = 150, h: float = 85, scale: float = 1.0) -> None:
    D.ellipse(ctx, x + w * scale / 2, y * scale + h * scale - 2 * scale, w * scale * 0.48, 7 * scale, C.SHADOW, 0.16 * scale)
    # Meja.
    D.box(ctx, x * scale, y * scale + 18 * scale, w * scale, 12 * scale, (0.63, 0.42, 0.24), 3 * scale)
    D.rect(ctx, x * scale + 12 * scale, y * scale + 30 * scale, 9 * scale, (h * scale - 30 * scale), (0.44, 0.28, 0.16))
    D.rect(ctx, x * scale + w * scale - 22 * scale, y * scale + 30 * scale, 9 * scale, (h * scale - 30 * scale), (0.44, 0.28, 0.16))
    D.rect(ctx, x * scale + 14 * scale, y * scale + 6 * scale, 32 * scale, 12 * scale, (0.91, 0.88, 0.80), 0.9 * scale)
    D.circle(ctx, x * scale + 44 * scale, y * scale + 10 * scale, 4 * scale, (0.73, 0.20, 0.17))
    # Kursi.
    D.box(ctx, x * scale + w * scale - 46 * scale, y * scale + h * scale - 48 * scale, 38 * scale, 9 * scale, (0.54, 0.35, 0.20), 3 * scale)
    D.rect(ctx, x * scale + w * scale - 44 * scale, y * scale + h * scale - 40 * scale, 6 * scale, 40 * scale, (0.42, 0.26, 0.15))
    D.rect(ctx, x * scale + w * scale - 16 * scale, y * scale + h * scale - 40 * scale, 6 * scale, 40 * scale, (0.42, 0.26, 0.15))
    D.box(ctx, x * scale + w * scale - 48 * scale, y * scale + h * scale - 82 * scale, 8 * scale, 40 * scale, (0.50, 0.32, 0.18), 3 * scale)
    # Cangkir.
    D.circle(ctx, x * scale + 88 * scale, y * scale + 14 * scale, 5 * scale, (0.93, 0.89, 0.77))
    D.circle(ctx, x * scale + 88 * scale, y * scale + 13 * scale, 3.4 * scale, (0.35, 0.20, 0.11))


def draw_plant(ctx: cairo.Context, x: float, y: float,
               scale: float = 1.0) -> None:
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    D.poly(ctx, [(-8, 0), (8, 0), (6, 18), (-6, 18)], (0.66, 0.42, 0.24))
    D.line(ctx, 0, 0, 0, -20, (0.20, 0.42, 0.17), 2.5)
    D.ellipse(ctx, -6, -18, 9, 4, (0.24, 0.52, 0.22), 1.0, C.OUTLINE, 0.8)
    D.ellipse(ctx, 6, -23, 9, 4, (0.31, 0.62, 0.27), 1.0, C.OUTLINE, 0.8)
    ctx.restore()


def draw_rug(ctx: cairo.Context, x: float, y: float, w: float = 240,
             h: float = 60, scale: float = 1.0) -> None:
    D.ellipse(ctx, x + w / 2 * scale, y + h / 2 * scale, w / 2 * scale, h / 2 * scale,
              (0.62, 0.28, 0.22), 0.90)
    D.ellipse(ctx, x + w / 2 * scale, y + h / 2 * scale, w / 2 * scale - 8 * scale, h / 2 * scale - 7 * scale,
              (0.76, 0.45, 0.32), 0.90)
    D.ellipse(ctx, x + w / 2 * scale, y + h / 2 * scale, w / 2 * scale - 20 * scale, h / 2 * scale - 14 * scale,
              (0.88, 0.64, 0.42), 0.85)


def draw_house_interior(ctx: cairo.Context, width: float = 960,
                        height: float = 540,
                        tv_text: str = "PRAKIRAAN", scale: float = 1.0) -> None:
    # Dinding (dinding tetap full width, sedikit mengesuaikan tinggi)
    wall_h = 282 * scale
    D.rect(ctx, 0, 48 * scale, width * scale, wall_h, (0.85, 0.79, 0.66))
    for i in range(0, int(width), 48):
        D.rect(ctx, i * scale, 48 * scale, 2 * scale, wall_h, (0.79, 0.72, 0.58), 0.55)
    D.rect(ctx, 0, 296 * scale, width * scale, 36 * scale, (0.62, 0.46, 0.30))
    D.rect(ctx, 0, 292 * scale, width * scale, 4 * scale, (0.46, 0.32, 0.20))
    # Lantai papan.
    floor_h = (height - 330) * scale
    D.rect(ctx, 0, 330 * scale, width * scale, floor_h, (0.68, 0.50, 0.33))
    for i in range(0, int(width), 60):
        D.line(ctx, i * scale, 330 * scale, (i - 20) * scale, height * scale, (0.55, 0.38, 0.24), 1.2 * scale)
    for row in range(4):
        y = (350 + row * 48) * scale
        D.line(ctx, 0, y, width * scale, y, (0.55, 0.38, 0.24), 1.0, 0.6)
    # Lampu langit-langit.
    light_x = width / 2 * scale
    D.line(ctx, light_x, 0, light_x, 46 * scale, (0.30, 0.24, 0.18), 2 * scale)
    D.poly(ctx, [((width / 2 - 34) * scale, 46 * scale),
                 ((width / 2 + 34) * scale, 46 * scale),
                 ((width / 2 + 20) * scale, 64 * scale),
                 ((width / 2 - 20) * scale, 64 * scale)],
           (0.93, 0.78, 0.36))
    D.ellipse(ctx, width / 2 * scale, 70 * scale, 70 * scale, 18 * scale, (1.0, 0.94, 0.66), 0.18)

    # Dekorasi tetap.
    draw_window(ctx, 300 * scale, 100 * scale, 120 * scale, 100 * scale)
    draw_door(ctx, 840 * scale, 190 * scale, 75 * scale, 210 * scale, "KELUAR")
    draw_bed(ctx, 60 * scale, 320 * scale, 190 * scale, 100 * scale, scale=scale)
    draw_table_set(ctx, 400 * scale, 340 * scale, 150 * scale, 85 * scale, scale=scale)
    draw_tv(ctx, 620 * scale, 250 * scale, 130 * scale, 110 * scale, tv_text, scale=scale)
    draw_rug(ctx, 380 * scale, 432 * scale, 260 * scale, 52 * scale, scale=scale)
    draw_plant(ctx, 270 * scale, 430 * scale, 1.2 * scale)
    draw_plant(ctx, 560 * scale, 436 * scale, 1.0 * scale)
    # Jam dinding.
    D.circle(ctx, 520 * scale, 145 * scale, 20 * scale, (0.96, 0.92, 0.82), 1.0, C.OUTLINE, 1.5 * scale)
    D.line(ctx, 520 * scale, 145 * scale, 520 * scale, 132 * scale, (0.28, 0.22, 0.16), 2 * scale)
    D.line(ctx, 520 * scale, 145 * scale, 530 * scale, 150 * scale, (0.28, 0.22, 0.16), 1.5 * scale)
    # Karpet depan pintu.
    rug_x = 820 * scale
    rug_y = 412 * scale
    D.rect(ctx, rug_x, rug_y, 112 * scale, 24 * scale, (0.47, 0.30, 0.19), 0.9)
    for i in range(6):
        D.line(ctx, 828 + i * 16 * scale, 414 * scale, 828 + i * 16 * scale, 434 * scale,
               (0.76, 0.58, 0.34), 1.0 * scale)


# ----------------------------------------------------------- interior pabrik
def draw_receiving_area(ctx: cairo.Context, x: float, y: float,
                        w: float = 80, h: float = 120,
                        batch_count: int = 0) -> None:
    D.box(ctx, x, y, w, h, (0.55, 0.52, 0.46), 5)
    D.rect(ctx, x + 4, y + 4, w - 8, h - 8, (0.43, 0.41, 0.37), 0.7)
    D.rect(ctx, x + 6, y + h - 30, w - 12, 24, (0.34, 0.27, 0.18), 0.95)
    for i in range(3):
        D.line(ctx, x + 10, y + h - 26 + i * 7, x + w - 10,
               y + h - 26 + i * 7, (0.58, 0.43, 0.25), 1.2)
    D.box(ctx, x + 10, y + 12, w - 20, 24, (0.34, 0.22, 0.14), 3)
    D.text(ctx, x + w / 2, y + 28, "TERIMA", 7, C.UI_TEXT_LIGHT,
           True, "center")
    D.arrow(ctx, x + w / 2, y + h - 48, 12, C.UI_GOLD, "down")
    if batch_count:
        D.box(ctx, x + w - 22, y + 44, 18, 16, (0.72, 0.20, 0.16), 8)
        D.text(ctx, x + w - 13, y + 55, str(batch_count), 8,
               C.UI_TEXT_LIGHT, True, "center")


def draw_packaging_table(ctx: cairo.Context, x: float, y: float,
                         w: float = 84, h: float = 180,
                         packages: int = 0) -> None:
    D.box(ctx, x, y + 78, w, 16, (0.57, 0.38, 0.22), 3)
    D.rect(ctx, x + 6, y + 94, 8, h - 94, (0.42, 0.27, 0.16))
    D.rect(ctx, x + w - 14, y + 94, 8, h - 94, (0.42, 0.27, 0.16))
    # Kardus dan alat.
    D.box(ctx, x + 6, y + 30, 34, 42, (0.78, 0.62, 0.40), 3)
    D.line(ctx, x + 23, y + 30, x + 23, y + 72, (0.55, 0.40, 0.24), 1.4)
    D.box(ctx, x + 44, y + 48, 30, 26, (0.84, 0.70, 0.48), 3)
    D.circle(ctx, x + 62, y + 78, 8, (0.40, 0.40, 0.38))
    D.circle(ctx, x + 62, y + 78, 4, (0.72, 0.72, 0.66))
    # Kemasan jadi.
    for i in range(min(packages, 4)):
        D.rect(ctx, x + 6 + i * 18, y + 94, 13, 20,
               C.bean_color(0.35 + i * 0.2), 0.95)
    D.box(ctx, x + 10, y + 120, w - 20, 22, (0.28, 0.19, 0.12), 4)
    D.text(ctx, x + w / 2, y + 135, "KEMAS", 8, C.UI_TEXT_LIGHT,
           True, "center")


def draw_storage_rack(ctx: cairo.Context, x: float, y: float,
                      w: float = 76, h: float = 240,
                      fill: int = 0) -> None:
    D.box(ctx, x, y, w, h, (0.44, 0.30, 0.18), 4)
    D.rect(ctx, x + 4, y + 4, w - 8, h - 8, (0.34, 0.23, 0.14), 0.95)
    levels = 3
    for level in range(levels):
        ly = y + 18 + level * (h - 32) / levels
        D.rect(ctx, x + 4, ly + 46, w - 8, 5, (0.58, 0.40, 0.22))
        for i in range(2):
            if fill > level * 2 + i:
                D.box(ctx, x + 9 + i * 31, ly + 14, 26, 32,
                      (0.72, 0.56, 0.33), 3)
                D.rect(ctx, x + 9 + i * 31, ly + 14, 26, 7,
                       C.bean_color(0.5), 0.9)
    D.box(ctx, x + 6, y - 14, w - 12, 18, (0.30, 0.21, 0.13), 3)
    D.text(ctx, x + w / 2, y - 1, "GUDANG", 7, C.UI_TEXT_LIGHT,
           True, "center")


def draw_factory_interior(ctx: cairo.Context, width: float = 960,
                          height: float = 540) -> None:
    # Dinding pabrik.
    D.rect(ctx, 0, 48, width, 282, (0.76, 0.78, 0.74))
    for i in range(0, int(width), 80):
        D.rect(ctx, i, 48, 3, 282, (0.63, 0.66, 0.62), 0.7)
    for row in range(2):
        D.rect(ctx, 0, 96 + row * 90, width, 3, (0.63, 0.66, 0.62), 0.6)
    # Jendela atas.
    for wx in (120, 360, 600, 820):
        D.box(ctx, wx, 62, 92, 42, (0.65, 0.83, 0.88), 3)
        D.line(ctx, wx + 46, 62, wx + 46, 104, (0.92, 0.96, 0.94), 2)
        D.line(ctx, wx, 83, wx + 92, 83, (0.92, 0.96, 0.94), 2)
    # Pipa dan lampu.
    D.line(ctx, 0, 122, width, 122, (0.52, 0.54, 0.50), 4)
    for lx in (170, 420, 690):
        D.line(ctx, lx, 0, lx, 44, (0.30, 0.30, 0.28), 2)
        D.poly(ctx, [(lx - 32, 44), (lx + 32, 44), (lx + 22, 60),
                     (lx - 22, 60)], (0.93, 0.82, 0.45))
        D.ellipse(ctx, lx, 70, 60, 18, (1.0, 0.94, 0.64), 0.12)
    # Lantai beton.
    D.rect(ctx, 0, 330, width, height - 330, (0.58, 0.58, 0.54))
    for row in range(5):
        D.line(ctx, 0, 344 + row * 40, width, 344 + row * 40,
               (0.48, 0.48, 0.44), 1.0, 0.6)
    for col in range(0, int(width), 96):
        D.line(ctx, col, 330, col, height, (0.48, 0.48, 0.44), 1.0, 0.55)
    D.rect(ctx, 0, 330, width, 5, (0.36, 0.36, 0.33))
    # Jalur kuning.
    D.rect(ctx, 0, 470, width, 5, (0.86, 0.70, 0.18), 0.85)
    # Pintu keluar kiri.
    D.box(ctx, 16, 70, 60, 130, (0.40, 0.44, 0.42), 4)
    D.rect(ctx, 22, 76, 48, 118, (0.52, 0.56, 0.53), 0.9)
    D.line(ctx, 46, 76, 46, 194, (0.34, 0.38, 0.36), 1.5)
    D.box(ctx, 22, 58, 48, 16, (0.22, 0.46, 0.26), 3)
    D.text(ctx, 46, 70, "KELUAR", 7, C.UI_TEXT_LIGHT, True, "center")
    # Zona tetap.
    draw_receiving_area(ctx, 16, 250, 80, 120)
    draw_packaging_table(ctx, 772, 260, 84, 180)
    draw_storage_rack(ctx, 868, 200, 76, 240)
    # Papan penunjuk.
    for x, label in ((112, "SORTIR"), (244, "KUPAS & JEMUR"),
                     (620, "SANGRAI"), (772, "KEMAS"), (868, "GUDANG")):
        D.box(ctx, x, 136, len(label) * 6 + 12, 16,
              (0.32, 0.24, 0.16), 3)
        D.text(ctx, x + (len(label) * 6 + 12) / 2, 148, label, 6.5,
               C.UI_GOLD, True, "center")
    # Palet dan karung dekorasi.
    for i in range(3):
        D.rect(ctx, 160 + i * 8, 470, 5, 22, (0.46, 0.31, 0.18))
    D.box(ctx, 156, 462, 30, 10, (0.56, 0.39, 0.22), 2)
