"""Lingkungan Bagian B (pixel art): eksterior pabrik, interior rumah & pabrik.

Bagian statis dibangun sebagai ``pixel.Sprite`` lalu di-cache; latar interior
digambar sekali ke layer (``pixel.layer``) dan dipakai ulang tiap frame.
"""
from __future__ import annotations

import math
from functools import lru_cache

import cairo

from art import colors as C
from art.pixel import P, Sprite
from art.pixel.image import draw_png
from art.pixel.core import bricks, planks, texture
from . import common as D

BRICK = C.lerp_color(C.PX_ROOF, C.PX_STONE, 0.45)
BRICK_LIGHT = C.lighten(BRICK, 0.2)
BRICK_DARK = C.darken(BRICK, 0.35)


def _glow(ctx: cairo.Context, x: float, y: float, radius: float,
          color: C.Color = C.PX_FLAME_CORE, alpha: float = 0.10) -> None:
    """Cahaya lampu/obor: lingkaran bertingkat dengan alpha (compositing)."""
    for i in range(3):
        D.circle(ctx, x, y, radius * (1.0 - i * 0.28), color, alpha)


def _window_px(s: Sprite, x: int, y: int, w: int, h: int,
               frame: C.Color = C.PX_WOOD_DARK, view: bool = False) -> None:
    """Jendela berkaca pada sprite; view=True menampilkan bukit di luar."""
    s.rect(x, y, w, h, frame)
    s.rect(x + 1, y + 1, w - 2, h - 2, C.PX_GLASS)
    if view:  # pemandangan luar: bukit hijau di separuh bawah
        for xx in range(x + 1, x + w - 1):
            top = y + h // 2 + int(2 * math.sin(xx / 4.0))
            s.rect(xx, top, 1, y + h - 1 - top, C.PX_FOREST_LIGHT)
    for i in range(min(4, h - 3)):
        s.set(x + 2 + i, y + h - 3 - i, C.PX_GLASS_LIGHT)
        s.set(x + 3 + i, y + h - 3 - i, C.PX_GLASS_LIGHT)
    s.rect(x + w // 2, y + 1, 1, h - 2, frame)
    s.rect(x + 1, y + h // 2, w - 2, 1, frame)


# ------------------------------------------------------------------ eksterior
@lru_cache(maxsize=2)
def _factory_sprite() -> Sprite:
    """Sprite gedung pabrik tampak luar (bata, cerobong, atap)."""
    s = Sprite(142, 80)
    o = 1
    # Cerobong bata (di belakang atap).
    bricks(s, o + 108, o + 0, 10, 22, BRICK, BRICK_LIGHT, BRICK_DARK,
           bw=5, bh=2)
    s.rect(o + 107, o + 0, 12, 2, C.PX_METAL_DARK)
    # Dinding bata + fondasi batu.
    bricks(s, o + 2, o + 22, 136, 52, BRICK, BRICK_LIGHT, BRICK_DARK,
           bw=8, bh=3, seed=2)
    bricks(s, o + 0, o + 74, 140, 4, C.PX_STONE, C.PX_STONE_LIGHT,
           C.PX_STONE_DARK, bw=7, bh=2)
    s.rect(o + 0, o + 20, 140, 2, C.PX_WOOD_DARK)
    # Atap gergaji (sawtooth) seng + kaca skylight.
    for tooth in range(4):
        tx = o + tooth * 35
        for col in range(35):
            height = int(col * 14 / 34) + 1
            for row in range(height):
                y = o + 20 - row
                if col >= 33:
                    color = C.PX_GLASS if row % 3 else C.PX_GLASS_LIGHT
                elif col % 4 == 0:
                    color = C.PX_METAL_DARK
                elif row == height - 1:
                    color = C.PX_METAL_LIGHT
                else:
                    color = C.PX_METAL
                s.set(tx + col, y, color)
    # Jendela.
    for wx in (8, 25, 100, 117):
        _window_px(s, o + wx, o + 32, 14, 12, C.PX_WOOD_DARK)
        s.rect(o + wx - 1, o + 44, 16, 1, C.PX_STONE_LIGHT)
    # Papan nama.
    s.rect(o + 43, o + 26, 54, 12, C.PX_WOOD_DARK)
    s.rect(o + 44, o + 27, 52, 10, C.PX_WALL_WOOD)
    # Pintu gudang ganda dengan palang X.
    s.rect(o + 53, o + 45, 39, 33, C.PX_WOOD_DARK)
    planks(s, o + 55, o + 47, 35, 31, C.PX_WOOD, C.PX_WOOD_LIGHT,
           C.PX_WOOD_DARK, ph=3, seed=4, vertical=True)
    s.rect(o + 72, o + 47, 1, 31, C.PX_WOOD_DARK)
    for left in (55, 73):
        s.line(o + left, o + 47, o + left + 16, o + 77, C.PX_WOOD_DARK)
        s.line(o + left + 16, o + 47, o + left, o + 77, C.PX_WOOD_DARK)
    s.set(o + 70, o + 62, C.PX_GOLD)
    s.set(o + 75, o + 62, C.PX_GOLD)
    # Lampu dinding di kiri-kanan pintu.
    for lx in (48, 95):
        s.rect(o + lx, o + 47, 2, 3, C.PX_METAL_DARK)
        s.rect(o + lx, o + 45, 2, 2, C.PX_FLAME)
    return s.outline()


def _factory_exterior_art(ctx: cairo.Context) -> None:
    """Sumber bake ``factory_exterior.png``."""
    _factory_sprite().draw(ctx, -P, -P)
    D.text(ctx, 140, 70, "PABRIK KOPI", 6, C.PX_GOLD, True, "center")


def draw_factory_exterior(ctx: cairo.Context, x: float, y: float,
                          scale: float = 1.0) -> None:
    """Bangunan pabrik bata 280x156 (PNG); x,y adalah sudut kiri-atas."""
    draw_png(ctx, "factory_exterior", x, y)


# ------------------------------------------------------------- interior rumah
# Interior tampak samping: semua perabot berdiri di lantai FLOOR_Y, tempat
# kaki petani berjalan. Skala mengikuti tinggi petani (48 unit ~ 1,7 m,
# jadi 1 m ~ 28 unit): kasur ~1,2 m, meja ~0,75 m, pintu ~2,1 m.
FLOOR_Y = 440


@lru_cache(maxsize=8)
def _window_sprite(w: int, h: int) -> Sprite:
    """Sprite jendela bertirai merah untuk interior."""
    s = Sprite(w + 6, h + 4)
    _window_px(s, 3, 1, w, h, C.PX_WOOD_DARK, view=True)
    s.rect(1, h + 1, w + 4, 2, C.PX_WOOD_LIGHT)
    for side in (0, w + 3):  # tirai merah
        for yy in range(1, h + 1):
            s.rect(side, yy, 3, 1, C.PX_CLOTH_RED if yy % 4 else
                   C.darken(C.PX_CLOTH_RED, 0.25))
    return s.outline()


def draw_window(ctx: cairo.Context, x: float, y: float, w: float = 40,
                h: float = 36) -> None:
    """Gambar jendela interior di koordinat world."""
    _window_sprite(int(w // P), int(h // P)).draw(ctx, x - 4 * P, y - 2 * P)


@lru_cache(maxsize=8)
def _door_sprite(w: int, h: int, metal: bool) -> Sprite:
    """Sprite pintu kayu atau logam (pabrik)."""
    s = Sprite(w + 4, h + 4)
    frame = C.PX_METAL_DARK if metal else C.PX_WOOD_DARK
    s.rect(0, 1, w + 4, h + 3, frame)
    if metal:
        s.rect(2, 3, w, h + 1, C.PX_METAL)
        for yy in range(5, h, 8):
            s.rect(3, 3 + yy, w - 2, 1, C.PX_METAL_DARK)
        s.rect(w // 2 + 2, 3, 1, h + 1, C.PX_METAL_DARK)
    else:
        planks(s, 2, 3, w, h + 1, C.PX_WOOD, C.PX_WOOD_LIGHT,
               C.PX_WOOD_DARK, ph=3, seed=12, vertical=True)
        for yy in (h // 4, h * 3 // 4):
            s.rect(2, 3 + yy, w, 1, C.PX_WOOD_DARK)
    s.rect(w - 2, h // 2 + 2, 2, 2, C.PX_GOLD)
    return s.outline()


def draw_door(ctx: cairo.Context, x: float, y: float) -> None:
    """Pintu kayu rumah ~2,1 m (PNG); x,y = kiri-atas daun pintu."""
    draw_png(ctx, "door", x, y)


def _door_art(ctx: cairo.Context, x: float, y: float, w: float = 36,
              h: float = 60, exit_sign: str = "KELUAR",
              metal: bool = False) -> None:
    """Sumber pintu + papan nama (bake ``door.png`` & ruang pabrik)."""
    _door_sprite(int(w // P), int(h // P), metal).draw(ctx, x - 3 * P,
                                                       y - 3 * P)
    sign_w = len(exit_sign) * 8 + 10
    D.box(ctx, x + w / 2 - sign_w / 2, y - 26, sign_w, 18,
          (0.20, 0.50, 0.26) if metal else C.PX_WALL_WOOD_DARK, 4)
    D.text(ctx, x + w / 2, y - 12, exit_sign, 6, C.UI_TEXT_LIGHT, True,
           "center")


@lru_cache(maxsize=1)
def _bed_sprite() -> Sprite:
    """Sprite kasur rumah (di-bake ke PNG oleh tools/bake_png.py)."""
    s = Sprite(42, 18)
    o = 1
    s.rect(o, o, 3, 16, C.PX_WOOD)                        # kepala ranjang
    s.rect(o, o, 3, 1, C.PX_WOOD_LIGHT)
    s.rect(o + 37, o + 6, 3, 10, C.PX_WOOD)               # kaki ranjang
    s.rect(o + 37, o + 6, 3, 1, C.PX_WOOD_LIGHT)
    s.rect(o + 3, o + 7, 34, 4, C.PX_CLOTH_WHITE)         # kasur
    s.rect(o + 3, o + 10, 34, 1, C.PX_CLOUD_SHADE)
    s.rect(o + 4, o + 4, 7, 3, C.PX_CLOTH_WHITE)          # bantal
    s.rect(o + 4, o + 6, 7, 1, C.PX_CLOUD_SHADE)
    for yy in range(5, 10):                               # selimut kotak
        for xx in range(12, 37):
            check = (xx // 2 + yy // 2) % 2
            s.set(o + xx, o + yy, C.PX_CLOTH_RED if check
                  else C.darken(C.PX_CLOTH_RED, 0.2))
    s.rect(o + 12, o + 5, 25, 1, C.lighten(C.PX_CLOTH_RED, 0.3))
    s.rect(o + 3, o + 11, 34, 2, C.PX_WOOD)              
    s.rect(o + 3, o + 11, 34, 1, C.PX_WOOD_LIGHT)
    for lx in (4, 34):
        s.rect(o + lx, o + 13, 2, 3, C.PX_WOOD_DARK)
    return s.outline()


def draw_bed(ctx: cairo.Context, x: float, y: float, w: float = 80,
             h: float = 32, scale: float = 1.0) -> None:
    """Kasur ~1,2 m x 80 unit (PNG); x,y = kiri-atas, dasar di y+32."""
    draw_png(ctx, "bed", x, y)


@lru_cache(maxsize=1)
def _tv_sprite() -> Sprite:
    """Sprite TV tabung berantena (di-bake ke PNG)."""
    s = Sprite(26, 26)
    o = 1
    s.line(o + 8, o + 3, o + 5, o, C.PX_METAL_DARK)      
    s.line(o + 15, o + 3, o + 18, o, C.PX_METAL_DARK)
    s.rect(o + 2, o + 4, 20, 12, C.PX_METAL_DARK)        
    s.rect(o + 2, o + 4, 20, 1, C.PX_METAL)
    s.rect(o + 4, o + 6, 13, 8, C.PX_OUTLINE)
    for yy in range(7, 13):                              
        s.rect(o + 5, o + yy, 11, 1, (0.30, 0.58, 0.62) if yy % 2
               else (0.38, 0.68, 0.72))
    s.rect(o + 6, o + 8, 2, 2, C.PX_SUN)                 
    s.rect(o + 9, o + 10, 5, 2, C.PX_CLOUD)
    s.set(o + 19, o + 7, C.PX_METAL_LIGHT)
    s.set(o + 19, o + 10, C.PX_CLOTH_RED)
    s.rect(o, o + 16, 24, 8, C.PX_WOOD)                
    s.rect(o, o + 16, 24, 1, C.PX_WOOD_LIGHT)
    s.rect(o + 2, o + 20, 20, 1, C.PX_WOOD_DARK)
    s.set(o + 12, o + 18, C.PX_GOLD)
    return s.outline()


def draw_tv(ctx: cairo.Context, x: float, y: float, w: float = 48,
            h: float = 48, screen_text: str = "PRAKIRAAN",
            scale: float = 1.0) -> None:
    """TV di atas meja (PNG). Isi prakiraan tampil sebagai pesan."""
    draw_png(ctx, "tv", x, y)


@lru_cache(maxsize=1)
def _table_sprite() -> Sprite:
    """Sprite meja + kursi rumah (di-bake ke PNG)."""
    s = Sprite(32, 17)
    o = 1
    s.rect(o, o + 4, 20, 2, C.PX_WOOD)                    # daun meja
    s.rect(o, o + 4, 20, 1, C.PX_WOOD_LIGHT)
    s.rect(o + 1, o + 6, 18, 1, C.PX_WOOD_DARK)
    s.rect(o + 1, o + 6, 2, 9, C.PX_WOOD_DARK)
    s.rect(o + 17, o + 6, 2, 9, C.PX_WOOD_DARK)
    s.rect(o + 3, o + 3, 6, 1, C.PX_ROOF)                 # buku
    s.rect(o + 3, o + 2, 6, 1, C.PX_CLOTH_WHITE)
    s.rect(o + 13, o + 2, 3, 2, C.PX_CLOTH_WHITE)         # cangkir
    s.set(o + 14, o + 2, C.BEAN_MEDIUM)
    s.set(o + 16, o + 2, C.PX_CLOTH_WHITE)
    s.rect(o + 27, o, 2, 15, C.PX_WOOD_DARK)              # kursi
    s.rect(o + 27, o, 2, 1, C.PX_WOOD_LIGHT)
    s.rect(o + 22, o + 8, 7, 2, C.PX_WOOD)
    s.rect(o + 22, o + 8, 7, 1, C.PX_WOOD_LIGHT)
    s.rect(o + 22, o + 10, 2, 5, C.PX_WOOD_DARK)
    return s.outline()


def draw_table_set(ctx: cairo.Context, x: float, y: float,
                   w: float = 60, h: float = 30, scale: float = 1.0) -> None:
    """Meja ~0,75 m + kursi (PNG); x,y = kiri-atas, dasar di y+30."""
    draw_png(ctx, "table_set", x, y)


_PLANT_ROWS = ["....g.....", "...gGg....", ".gg.g.gg..", "gGg.g.gGg.",
               ".g..g..g..", "..ggg.gg..", "....g.....", "..dddddd..",
               "..pppppp..", "...pppp...", "...pppp..."]


@lru_cache(maxsize=1)
def _plant_sprite() -> Sprite:
    """Sprite tanaman pot hiasan interior."""
    s = Sprite(12, 13)
    s.rows(1, 1, _PLANT_ROWS, {"g": C.PX_GRASS, "G": C.PX_GRASS_LIGHT,
                               "d": C.PX_ROOF_DARK, "p": C.PX_ROOF_LIGHT})
    return s.outline()


def draw_plant(ctx: cairo.Context, x: float, y: float,
               scale: float = 1.0) -> None:
    """Tanaman pot ~0,8 m; x = tengah, y = lantai."""
    _plant_sprite().draw(ctx, x - 6 * P, y - 12 * P)


def draw_rug(ctx: cairo.Context, x: float, y: float, w: float = 70,
             h: float = 4, scale: float = 1.0) -> None:
    """Keset tipis di lantai (tampak samping)."""
    D.rect(ctx, x, y, w, 2, C.PX_ROOF_LIGHT)
    D.rect(ctx, x, y + 2, w, 2, C.PX_ROOF_DARK)
    for i in range(0, int(w), 8):
        D.rect(ctx, x + i + 2, y, 2, 2, C.PX_GOLD)


def _torch(ctx: cairo.Context, x: float, y: float) -> None:
    """Obor kecil menempel dinding loteng rumah."""
    s = Sprite(4, 8)
    s.rows(0, 0, [".ff.", "fccf", ".ff.", ".ww.", ".ww.", ".ww.", ".ww.",
                  ".ww."],
           {"f": C.PX_FLAME, "c": C.PX_FLAME_CORE, "w": C.PX_WOOD_DARK})
    s.draw(ctx, x - 2 * P, y)
    _glow(ctx, x, y + 2, 40, C.PX_FLAME_CORE, 0.07)


def _sky(s: Sprite, top: int, bottom: int) -> None:
    """Pita langit pada sprite (terlihat dari penampang rumah)."""
    for y in range(top, bottom):
        band = C.PX_SKY[min(len(C.PX_SKY) - 1, y * len(C.PX_SKY) // 200)]
        s.rect(0, y, s.w, 1, band)


@lru_cache(maxsize=1)
def _house_room_sprite() -> Sprite:
    """Penampang interior rumah: atap, loteng, dinding, lantai."""
    W, H, F = 480, 270, FLOOR_Y // P   # F = garis lantai (220)
    loft = 156                          # lantai loteng (world 312)
    s = Sprite(W, H)
    _sky(s, 0, loft)
    # Penampang atap pelana: genteng, kasau, dan loteng di bawahnya.
    for x in range(W):
        ry = int(30 + abs(x - 239.5) * 0.5)
        for y in range(ry, min(ry + 6, loft)):
            s.set(x, y, C.PX_ROOF_DARK if (y - ry) % 3 == 2 else
                  (C.PX_ROOF_LIGHT if (x + y) % 6 == 0 else C.PX_ROOF))
        for y in range(ry + 6, min(ry + 8, loft)):
            s.set(x, y, C.PX_WOOD_DARK)
        for y in range(ry + 8, loft):
            s.set(x, y, C.PX_WALL_WOOD_DARK if (x // 5) % 2 else
                  C.darken(C.PX_WALL_WOOD_DARK, 0.12))
    planks(s, 0, loft, W, 4, C.PX_WOOD, C.PX_WOOD_LIGHT, C.PX_WOOD_DARK,
           ph=4, seed=25)
    # Lantai dasar: dinding papan + lis bawah, tiang, tangga ke loteng.
    planks(s, 0, loft + 4, W, F - loft - 24, C.PX_WALL_WOOD,
           C.lighten(C.PX_WALL_WOOD, 0.08), C.PX_WALL_WOOD_DARK, ph=5,
           seed=21)
    s.rect(0, F - 21, W, 1, C.PX_WOOD_LIGHT)
    planks(s, 0, F - 20, W, 20, C.PX_WOOD_DARK,
           C.lighten(C.PX_WOOD_DARK, 0.1), C.PX_WALL_WOOD_DARK, ph=4,
           seed=22, vertical=True)
    for px in (0, 118, 236, 380, 476):
        s.rect(px, loft + 4, 4, F - loft - 4, C.PX_WOOD)
        s.rect(px, loft + 4, 1, F - loft - 4, C.PX_WOOD_LIGHT)
        s.rect(px + 3, loft + 4, 1, F - loft - 4, C.PX_WOOD_DARK)
    for rail in (352, 359):
        s.rect(rail, loft, 1, F - loft, C.PX_WOOD_DARK)
    for yy in range(loft + 3, F, 5):
        s.rect(353, yy, 6, 1, C.PX_WOOD)
    s.rect(0, F, W, 1, C.PX_OUTLINE)
    planks(s, 0, F + 1, W, H - F - 1, C.PX_WOOD, C.PX_WOOD_LIGHT,
           C.PX_WOOD_DARK, ph=6, seed=24)
    return s


def _crate(ctx: cairo.Context, x: float, y: float, size: float = 24) -> None:
    """Peti kayu bersilang di loteng rumah."""
    D.box(ctx, x, y, size, size, C.PX_WOOD, 2)
    D.line(ctx, x + 4, y + 4, x + size - 4, y + size - 4, C.PX_WOOD_DARK, 2)
    D.line(ctx, x + size - 4, y + 4, x + 4, y + size - 4, C.PX_WOOD_DARK, 2)


def _house_room(ctx: cairo.Context) -> None:
    """Isi lengkap ruang rumah (sprite + karung, peti, lentera); di-bake ke PNG."""
    from art.farm import draw_coffee_sack
    _house_room_sprite().draw(ctx, 0, 0)
    # Loteng: karung kopi, peti, lentera.
    for sx in (150, 172):
        draw_coffee_sack(ctx, sx, 276, 1.0, 0.9)
    _crate(ctx, 222, 288)
    _crate(ctx, 248, 296, 16)
    D.box(ctx, 560, 294, 34, 18, C.PX_WOOD, 4)
    D.rect(ctx, 574, 298, 6, 6, C.PX_GOLD)
    D.rect(ctx, 479, 150, 2, 40, C.PX_OUTLINE)
    D.box(ctx, 472, 190, 16, 16, C.PX_METAL_DARK, 2)
    D.rect(ctx, 476, 194, 8, 8, C.PX_FLAME_CORE)
    _glow(ctx, 480, 198, 44, C.PX_FLAME_CORE, 0.08)
    # Lantai dasar: jendela, rak, jam, obor, nakas, tanaman, keset.
    draw_window(ctx, 300, 348, 40, 36)
    draw_window(ctx, 784, 348, 40, 36)
    D.rect(ctx, 168, 372, 56, 4, C.PX_WOOD)
    for i, roast in enumerate((0.0, 0.4, 0.8)):
        D.box(ctx, 172 + i * 18, 356, 12, 16, C.PX_GLASS, 2)
        D.rect(ctx, 174 + i * 18, 362, 8, 8, C.bean_color(roast))
    clock = Sprite(12, 12)
    clock.disc(6, 6, 5.5, C.PX_CLOTH_WHITE)
    clock.line(6, 6, 6, 3, C.PX_OUTLINE)
    clock.line(6, 6, 8, 7, C.PX_OUTLINE)
    clock.outline(C.PX_WOOD_DARK)
    clock.draw(ctx, 528, 340)
    for tx in (264, 590):
        _torch(ctx, tx, 352)
    D.box(ctx, 146, 424, 18, 16, C.PX_WOOD, 2)
    D.rect(ctx, 152, 414, 4, 10, C.PX_CLOTH_WHITE)
    D.rect(ctx, 152, 410, 4, 4, C.PX_FLAME)
    draw_plant(ctx, 284, FLOOR_Y)
    draw_plant(ctx, 580, FLOOR_Y)
    draw_rug(ctx, 846, FLOOR_Y - 4, 56)


def draw_house_interior(ctx: cairo.Context, width: float = 960,
                        height: float = 540,
                        tv_text: str = "PRAKIRAAN", scale: float = 1.0) -> None:
    """Penampang rumah (PNG): loteng, ruang utama, lantai papan.

    Kasur, TV, meja, dan pintu digambar node scene masing-masing.
    """
    draw_png(ctx, "house_room", 0, 0)


# ----------------------------------------------------------- interior pabrik
def _receiving_body(ctx: cairo.Context, w: float = 44,
                    h: float = 30) -> None:
    """Sumber bake ``receiving_crate.png``."""
    D.box(ctx, 0, 0, w, h, C.PX_WOOD, 2)
    for i in range(1, 3):
        D.rect(ctx, 2, i * h / 3, w - 4, 2, C.PX_WOOD_DARK)


def draw_receiving_area(ctx: cairo.Context, x: float, y: float,
                        w: float = 44, h: float = 30,
                        batch_count: int = 0) -> None:
    """Peti penerimaan ceri (~1 m, PNG); x,y = kiri-atas, dasar di y+h."""
    draw_png(ctx, "receiving_crate", x, y)
    if batch_count:
        for i in range(8):  # gunungan ceri di atas peti
            cx = x + 8 + (i % 4) * 8 + (i // 4) * 4
            D.rect(ctx, cx, y - 4 - (i // 4) * 4, 6, 6,
                   C.cherry_color(0.7 + (i % 3) * 0.15))
        D.box(ctx, x + w - 12, y - 22, 18, 16, C.PX_CLOTH_RED, 4)
        D.text(ctx, x + w - 3, y - 9, str(batch_count), 6, C.UI_TEXT_LIGHT,
               True, "center")


def _packaging_table_body(ctx: cairo.Context, w: float = 70,
                          h: float = 26) -> None:
    """Sumber bake ``packaging_table.png``."""
    D.rect(ctx, 4, 6, 4, h - 6, C.PX_WOOD_DARK)
    D.rect(ctx, w - 8, 6, 4, h - 6, C.PX_WOOD_DARK)
    D.box(ctx, 0, 0, w, 8, C.PX_WOOD, 2)
    D.box(ctx, 4, -16, 20, 16, C.PX_BURLAP, 2)       # kardus
    D.rect(ctx, 12, -16, 4, 16, C.PX_BURLAP_DARK)
    D.circle(ctx, 32, -4, 4, C.PX_METAL_DARK)         # selotip


def draw_packaging_table(ctx: cairo.Context, x: float, y: float,
                         w: float = 70, h: float = 26,
                         packages: int = 0) -> None:
    """Meja kemas ~0,9 m (PNG); x,y = kiri-atas daun meja."""
    draw_png(ctx, "packaging_table", x, y)
    for i in range(min(packages, 4)):
        D.box(ctx, x + 40 + i * 8, y - 14, 8, 14,
              C.bean_color(0.35 + i * 0.2), 2)


def _storage_rack_body(ctx: cairo.Context, w: float = 70,
                       h: float = 64) -> None:
    """Sumber bake ``storage_rack.png``."""
    D.box(ctx, 0, 0, w, h, C.PX_WOOD_DARK, 2)
    D.rect(ctx, 4, 4, w - 8, h - 8, C.PX_WALL_WOOD_DARK)
    for level in range(3):
        D.rect(ctx, 2, 20 + level * 20, w - 4, 4, C.PX_WOOD)


def draw_storage_rack(ctx: cairo.Context, x: float, y: float,
                      w: float = 70, h: float = 64,
                      fill: int = 0) -> None:
    """Rak gudang ~2,2 m dengan 3 susun (PNG); x,y = kiri-atas."""
    draw_png(ctx, "storage_rack", x, y)
    for level in range(3):
        ly = y + 20 + level * 20
        for i in range(2):
            if fill > level * 2 + i:
                D.box(ctx, x + 8 + i * 28, ly - 14, 22, 14, C.PX_BURLAP, 2)
                D.rect(ctx, x + 12 + i * 28, ly - 10, 14, 4,
                       C.bean_color(0.5))


@lru_cache(maxsize=1)
def _factory_room_sprite() -> Sprite:
    """Penampang interior pabrik: atap gergaji, skylight, lantai."""
    W, H, F = 480, 270, FLOOR_Y // P
    s = Sprite(W, H)
    # Atap gergaji dari dalam: panel seng + skylight kaca (langit terlihat).
    for x in range(W):
        tooth = x % 60
        for y in range(0, 46):
            if tooth >= 52:
                band = C.PX_SKY[min(len(C.PX_SKY) - 1, y // 8)]
                s.set(x, y, band if (y - 20) % 9 else C.PX_METAL_DARK)
            else:
                s.set(x, y, C.PX_METAL_DARK if tooth % 6 else C.PX_METAL)
    # Rangka baja (truss).
    s.rect(0, 46, W, 2, C.PX_METAL_DARK)
    s.rect(0, 54, W, 2, C.PX_METAL_DARK)
    for x in range(0, W, 12):
        s.line(x, 53, x + 6, 48, C.PX_METAL)
        s.line(x + 6, 48, x + 12, 53, C.PX_METAL)
    s.rect(0, 56, W, 1, C.PX_OUTLINE)
    # Dinding batu, tiang baja, jendela tinggi, pipa.
    bricks(s, 0, 57, W, F - 57, C.PX_WALL_STONE,
           C.lighten(C.PX_WALL_STONE, 0.1), C.PX_WALL_STONE_DARK,
           bw=10, bh=5, seed=31)
    for px in (100, 240, 380):
        s.rect(px, 57, 4, F - 57, C.PX_METAL_DARK)
        s.rect(px + 1, 57, 1, F - 57, C.PX_METAL)
    for wx in (30, 140, 270, 400):
        _window_px(s, wx, 96, 40, 24, C.PX_METAL_DARK)
    s.rect(0, 130, W, 2, C.PX_METAL)
    s.rect(0, 130, W, 1, C.PX_METAL_LIGHT)
    for x in range(20, W, 64):
        s.rect(x, 129, 2, 4, C.PX_METAL_DARK)
    # Lantai beton + garis bahaya.
    s.rect(0, F, W, 1, C.PX_OUTLINE)
    texture(s, 0, F + 1, W, H - F - 1, C.PX_STONE, C.PX_STONE_LIGHT,
            C.PX_STONE_DARK, seed=33, density=0.08)
    for xx in range(0, W, 24):
        s.rect(xx, F + 1, 1, H - F - 1, C.PX_STONE_DARK)
    for yy in range(F + 10, F + 13):
        for xx in range(W):
            s.set(xx, yy, C.PX_GOLD if ((xx + yy) // 3) % 2 else C.PX_OUTLINE)
    return s


def _factory_room(ctx: cairo.Context) -> None:
    """Isi lengkap ruang pabrik (sprite + lampu gantung); di-bake ke PNG."""
    _factory_room_sprite().draw(ctx, 0, 0)
    for lx in (170, 420, 690):  # lampu gantung
        D.rect(ctx, lx - 1, 112, 2, 160, C.PX_OUTLINE)
        D.box(ctx, lx - 14, 270, 28, 8, C.PX_METAL_DARK, 2)
        D.rect(ctx, lx - 6, 278, 12, 2, C.PX_FLAME_CORE)
        _glow(ctx, lx, 286, 52, C.PX_FLAME_CORE, 0.06)
    _door_art(ctx, 12, 380, 36, 60, "KELUAR", metal=True)
    for cx, label in ((78, "TERIMA"), (142, "SORTIR"),
                      (370, "KUPAS & JEMUR"), (632, "SANGRAI"),
                      (760, "KEMAS"), (870, "GUDANG")):
        width = len(label) * 8 + 12
        D.box(ctx, cx - width / 2, 300, width, 20, C.PX_WALL_WOOD_DARK, 4)
        D.text(ctx, cx, 315, label, 6, C.PX_GOLD, True, "center")


def draw_factory_interior(ctx: cairo.Context, width: float = 960,
                          height: float = 540) -> None:
    """Aula pabrik (PNG): atap gergaji, rangka baja, dinding, lantai beton.

    Mesin, conveyor, meja kemas, rak, dan peti terima digambar node scene.
    """
    draw_png(ctx, "factory_room", 0, 0)
