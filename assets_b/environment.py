"""Lingkungan Bagian B (pixel art): eksterior pabrik, interior rumah & pabrik.

Bagian statis dibangun sebagai ``pixel.Sprite`` lalu di-cache; latar interior
digambar sekali ke layer (``pixel.layer``) dan dipakai ulang tiap frame.
"""
from __future__ import annotations

import math
from functools import lru_cache

import cairo

from docs import colors as C
from pixel import P, Sprite, layer
from pixel.core import bricks, planks, texture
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


def draw_factory_exterior(ctx: cairo.Context, x: float, y: float,
                          scale: float = 1.0) -> None:
    """Bangunan pabrik bata 280x156; x,y adalah sudut kiri-atas."""
    _factory_sprite().draw(ctx, x - P, y - P)
    D.text(ctx, x + 140, y + 70, "PABRIK KOPI", 6, C.PX_GOLD, True, "center")


# ------------------------------------------------------------- interior rumah
@lru_cache(maxsize=8)
def _window_sprite(w: int, h: int) -> Sprite:
    s = Sprite(w + 6, h + 4)
    _window_px(s, 3, 1, w, h, C.PX_WOOD_DARK, view=True)
    s.rect(1, h + 1, w + 4, 2, C.PX_WOOD_LIGHT)
    # Tirai merah di kedua sisi.
    for side in (0, w + 3):
        for yy in range(1, h + 1):
            s.rect(side, yy, 3, 1, C.PX_CLOTH_RED if yy % 4 else
                   C.darken(C.PX_CLOTH_RED, 0.25))
    return s.outline()


def draw_window(ctx: cairo.Context, x: float, y: float, w: float = 120,
                h: float = 100) -> None:
    _window_sprite(int(w // P), int(h // P)).draw(ctx, x - 4 * P, y - 2 * P)


@lru_cache(maxsize=8)
def _door_sprite(w: int, h: int, metal: bool) -> Sprite:
    s = Sprite(w + 4, h + 4)
    frame = C.PX_METAL_DARK if metal else C.PX_WOOD_DARK
    s.rect(0, 1, w + 4, h + 3, frame)
    if metal:
        s.rect(2, 3, w, h + 1, C.PX_METAL)
        for yy in range(6, h, 10):
            s.rect(3, 3 + yy, w - 2, 1, C.PX_METAL_DARK)
        s.rect(w // 2 + 2, 3, 1, h + 1, C.PX_METAL_DARK)
    else:
        planks(s, 2, 3, w, h + 1, C.PX_WOOD, C.PX_WOOD_LIGHT,
               C.PX_WOOD_DARK, ph=4, seed=12, vertical=True)
        for yy in (h // 4, h * 3 // 4):
            s.rect(2, 3 + yy, w, 1, C.PX_WOOD_DARK)
    s.rect(w - 3, h // 2 + 2, 2, 2, C.PX_GOLD)
    return s.outline()


def draw_door(ctx: cairo.Context, x: float, y: float, w: float = 75,
              h: float = 210, exit_sign: str = "KELUAR",
              metal: bool = False) -> None:
    _door_sprite(int(w // P), int(h // P), metal).draw(ctx, x - 3 * P,
                                                       y - 3 * P)
    sign_w = len(exit_sign) * 8 + 10
    D.box(ctx, x + w / 2 - sign_w / 2, y - 24, sign_w, 18,
          (0.20, 0.50, 0.26) if metal else C.PX_WALL_WOOD_DARK, 4)
    D.text(ctx, x + w / 2, y - 10, exit_sign, 6, C.UI_TEXT_LIGHT, True,
           "center")


@lru_cache(maxsize=4)
def _bed_sprite(w: int, h: int) -> Sprite:
    s = Sprite(w + 2, h + 2)
    o = 1
    # Kepala dan kaki ranjang.
    planks(s, o, o, 6, h - 2, C.PX_WOOD, C.PX_WOOD_LIGHT, C.PX_WOOD_DARK,
           ph=3, seed=1, vertical=True)
    s.rect(o, o, 6, 2, C.PX_WOOD_DARK)
    planks(s, o + w - 6, o + h // 3, 6, h - 2 - h // 3, C.PX_WOOD,
           C.PX_WOOD_LIGHT, C.PX_WOOD_DARK, ph=3, seed=2, vertical=True)
    # Rangka, kaki.
    s.rect(o + 6, o + h - 14, w - 12, 6, C.PX_WOOD)
    s.rect(o + 6, o + h - 14, w - 12, 1, C.PX_WOOD_LIGHT)
    s.rect(o + 6, o + h - 9, w - 12, 1, C.PX_WOOD_DARK)
    s.rect(o + 1, o + h - 4, 4, 4, C.PX_WOOD_DARK)
    s.rect(o + w - 5, o + h - 4, 4, 4, C.PX_WOOD_DARK)
    # Kasur, bantal, selimut kotak-kotak.
    s.rect(o + 6, o + h - 26, w - 12, 12, C.PX_CLOTH_WHITE)
    s.rect(o + 8, o + h - 31, 14, 7, C.PX_CLOTH_WHITE)
    s.rect(o + 8, o + h - 25, 14, 1, C.PX_CLOUD_SHADE)
    for yy in range(h - 28, h - 13):
        for xx in range(24, w - 6):
            check = ((xx - 24) // 4 + (yy // 4)) % 2
            s.set(o + xx, o + yy, C.PX_CLOTH_RED if check
                  else C.darken(C.PX_CLOTH_RED, 0.18))
    s.rect(o + 24, o + h - 28, w - 30, 1, C.lighten(C.PX_CLOTH_RED, 0.25))
    return s.outline()


def draw_bed(ctx: cairo.Context, x: float, y: float, w: float = 190,
             h: float = 100, scale: float = 1.0) -> None:
    _bed_sprite(int(w // P), int(h // P)).draw(ctx, x - P, y - P)
    D.text(ctx, x + 34, y + 30, "Z", 6, C.UI_TEXT_LIGHT, True, "center")


@lru_cache(maxsize=4)
def _tv_sprite(w: int, h: int) -> Sprite:
    s = Sprite(w + 2, h + 8)
    o = 1
    body_h = h - 10
    # Meja TV.
    s.rect(o + 4, o + body_h, w - 8, 12, C.PX_WOOD)
    s.rect(o + 4, o + body_h, w - 8, 1, C.PX_WOOD_LIGHT)
    s.rect(o + 6, o + body_h + 5, w - 12, 1, C.PX_WOOD_DARK)
    s.rect(o + 7, o + body_h + 12, 4, 6, C.PX_WOOD_DARK)
    s.rect(o + w - 11, o + body_h + 12, 4, 6, C.PX_WOOD_DARK)
    # Badan CRT + layar bergaris (scanline).
    s.rect(o, o, w, body_h, C.PX_METAL_DARK)
    s.rect(o + 1, o + 1, w - 2, 1, C.PX_METAL)
    s.rect(o + 3, o + 3, w - 14, body_h - 6, C.PX_OUTLINE)
    for yy in range(4, body_h - 4):
        s.rect(o + 4, o + yy, w - 16, 1, (0.30, 0.58, 0.62) if yy % 2
               else (0.36, 0.66, 0.70))
    s.rect(o + w - 9, o + 6, 5, 5, C.PX_METAL)
    s.rect(o + w - 8, o + 14, 3, 3, C.PX_CLOTH_RED)
    s.rect(o + w - 8, o + 19, 3, 3, C.PX_FOREST_LIGHT)
    for i in range(3):
        s.rect(o + w - 9, o + 25 + i * 3, 5, 1, C.PX_OUTLINE)
    return s.outline()


def draw_tv(ctx: cairo.Context, x: float, y: float, w: float = 130,
            h: float = 110, screen_text: str = "PRAKIRAAN",
            scale: float = 1.0) -> None:
    _tv_sprite(int(w // P), int(h // P)).draw(ctx, x - P, y - P)
    lines: list[str] = []
    for word in str(screen_text).upper().split():
        if lines and len(lines[-1]) + 1 + len(word) <= 12:
            lines[-1] += " " + word
        else:
            lines.append(word[:12])
    for i, line in enumerate(lines[:4]):
        D.text(ctx, x + (w - 20) / 2, y + 24 + i * 14, line, 6,
               (0.88, 0.98, 0.96), True, "center")


@lru_cache(maxsize=4)
def _table_sprite(w: int, h: int) -> Sprite:
    s = Sprite(w + 2, h + 2)
    o = 1
    # Meja.
    s.rect(o, o + 9, w - 16, 4, C.PX_WOOD)
    s.rect(o, o + 9, w - 16, 1, C.PX_WOOD_LIGHT)
    s.rect(o + 3, o + 13, 3, h - 13, C.PX_WOOD_DARK)
    s.rect(o + w - 24, o + 13, 3, h - 13, C.PX_WOOD_DARK)
    s.rect(o + 3, o + 22, w - 24, 1, C.PX_WOOD_DARK)
    # Kertas dan cangkir.
    s.rect(o + 6, o + 6, 14, 3, C.PX_CLOTH_WHITE)
    s.rows(o + 38, o + 4, ["wwww.", "wbbww", ".ww.."],
           {"w": C.PX_CLOTH_WHITE, "b": C.BEAN_MEDIUM})
    # Kursi.
    cx = w - 18
    s.rect(o + cx + 12, o + h - 40, 3, 40, C.PX_WOOD_DARK)
    s.rect(o + cx, o + h - 20, 15, 3, C.PX_WOOD)
    s.rect(o + cx, o + h - 20, 15, 1, C.PX_WOOD_LIGHT)
    s.rect(o + cx + 1, o + h - 17, 2, 17, C.PX_WOOD_DARK)
    s.rect(o + cx + 12, o + h - 32, 3, 2, C.PX_WOOD_LIGHT)
    return s.outline()


def draw_table_set(ctx: cairo.Context, x: float, y: float,
                   w: float = 150, h: float = 85, scale: float = 1.0) -> None:
    _table_sprite(int(w // P), int(h // P)).draw(ctx, x - P, y - P)


@lru_cache(maxsize=4)
def _plant_sprite(size: int) -> Sprite:
    s = Sprite(16 + size * 2, 24 + size * 2)
    cx = s.w // 2
    pot_y = s.h - 9
    s.rows(cx - 4, pot_y, ["ddddddddd", ".ppppppp.", ".ppppppp.",
                           "..ppppp..", "..ppppp..", "...ppp..."],
           {"d": C.PX_ROOF_DARK, "p": C.PX_ROOF_LIGHT})
    s.line(cx, pot_y - 1, cx, pot_y - 9 - size, C.PX_FOREST)
    for dx, dy, flip in ((-1, 4, -1), (1, 7, 1), (-1, 10, -1), (1, 12, 1)):
        y0 = pot_y - dy - size
        for i in range(4):
            s.set(cx + flip * (1 + i), y0 - (1 if i in (1, 2) else 0),
                  C.PX_GRASS)
            s.set(cx + flip * (1 + i), y0 + (0 if i in (1, 2) else -1),
                  C.PX_GRASS_LIGHT if i == 1 else C.PX_GRASS)
    return s.outline()


def draw_plant(ctx: cairo.Context, x: float, y: float,
               scale: float = 1.0) -> None:
    """Pot tanaman; x = tengah, y = bibir pot."""
    sprite = _plant_sprite(1 if scale > 1.1 else 0)
    sprite.draw(ctx, x - sprite.w, y - (sprite.h - 9) * P)


@lru_cache(maxsize=4)
def _rug_sprite(w: int, h: int) -> Sprite:
    s = Sprite(w, h)
    for yy in range(h):
        for xx in range(2, w - 2):
            edge = yy in (0, h - 1) or xx in (2, w - 3)
            inner = yy in (2, h - 3) or xx in (4, w - 5)
            if edge:
                color = C.PX_ROOF_DARK
            elif inner:
                color = C.PX_GOLD
            elif ((xx // 3) + (yy // 3)) % 2:
                color = C.PX_ROOF
            else:
                color = C.PX_ROOF_LIGHT
            s.set(xx, yy, color)
    for yy in range(0, h, 2):  # rumbai
        s.set(0, yy, C.PX_CLOTH_WHITE)
        s.set(w - 1, yy, C.PX_CLOTH_WHITE)
    return s


def draw_rug(ctx: cairo.Context, x: float, y: float, w: float = 240,
             h: float = 60, scale: float = 1.0) -> None:
    _rug_sprite(int(w // P), int(h // P)).draw(ctx, x, y)


def _torch(ctx: cairo.Context, x: float, y: float) -> None:
    s = Sprite(4, 8)
    s.rows(0, 0, [".ff.", "fccf", ".ff.", ".ww.", ".ww.", ".ww.", ".ww.",
                  ".ww."],
           {"f": C.PX_FLAME, "c": C.PX_FLAME_CORE, "w": C.PX_WOOD_DARK})
    s.draw(ctx, x - 2 * P, y)
    _glow(ctx, x, y + 2, 46, C.PX_FLAME_CORE, 0.07)


@lru_cache(maxsize=1)
def _house_room_sprite() -> Sprite:
    W, H = 480, 270
    s = Sprite(W, H)
    s.rect(0, 0, W, 24, C.PX_WALL_WOOD_DARK)
    # Dinding papan kayu (latar) + lis bawah.
    planks(s, 0, 24, W, 116, C.PX_WALL_WOOD, C.lighten(C.PX_WALL_WOOD, 0.08),
           C.PX_WALL_WOOD_DARK, ph=5, seed=21)
    s.rect(0, 139, W, 1, C.PX_WOOD_LIGHT)
    planks(s, 0, 140, W, 25, C.PX_WOOD_DARK, C.darken(C.PX_WOOD_DARK, -0.1),
           C.PX_WALL_WOOD_DARK, ph=6, seed=22, vertical=True)
    # Balok langit-langit dan tiang.
    planks(s, 0, 24, W, 6, C.PX_WOOD, C.PX_WOOD_LIGHT, C.PX_WOOD_DARK,
           ph=6, seed=23)
    s.rect(0, 30, W, 1, C.PX_OUTLINE)
    for px in (0, 120, 285, 474):
        s.rect(px, 31, 6, 134, C.PX_WOOD)
        s.rect(px, 31, 1, 134, C.PX_WOOD_LIGHT)
        s.rect(px + 5, 31, 1, 134, C.PX_WOOD_DARK)
    # Lantai papan.
    s.rect(0, 165, W, 2, C.PX_OUTLINE)
    planks(s, 0, 167, W, H - 167, C.PX_WOOD, C.PX_WOOD_LIGHT, C.PX_WOOD_DARK,
           ph=7, seed=24)
    return s


def _house_room(ctx: cairo.Context) -> None:
    _house_room_sprite().draw(ctx, 0, 0)
    draw_window(ctx, 300, 100, 120, 100)
    draw_door(ctx, 840, 190, 75, 210, "KELUAR")
    draw_rug(ctx, 380, 432, 260, 52)
    draw_plant(ctx, 270, 430, 1.2)
    draw_plant(ctx, 560, 436, 1.0)
    for tx in (246, 576):
        _torch(ctx, tx, 150)
    # Jam dinding.
    clock = Sprite(14, 14)
    clock.disc(7, 7, 6.5, C.PX_CLOTH_WHITE)
    clock.line(7, 7, 7, 3, C.PX_OUTLINE)
    clock.line(7, 7, 10, 8, C.PX_OUTLINE)
    clock.outline(C.PX_WOOD_DARK)
    clock.draw(ctx, 506, 131)
    # Keset depan pintu.
    D.rect(ctx, 820, 412, 112, 22, C.PX_BURLAP_DARK)
    for i in range(7):
        D.rect(ctx, 826 + i * 16, 416, 8, 14, C.PX_BURLAP)


def draw_house_interior(ctx: cairo.Context, width: float = 960,
                        height: float = 540,
                        tv_text: str = "PRAKIRAAN", scale: float = 1.0) -> None:
    """Latar interior rumah (dinding, lantai, jendela, pintu, dekorasi).

    Kasur, TV, dan meja digambar oleh node scene masing-masing.
    """
    layer(ctx, ("house-room", int(width), int(height)), int(width),
          int(height), _house_room)


# ----------------------------------------------------------- interior pabrik
def draw_receiving_area(ctx: cairo.Context, x: float, y: float,
                        w: float = 80, h: float = 120,
                        batch_count: int = 0) -> None:
    D.metal(ctx, x, y, w, h, 4)
    D.box(ctx, x + 6, y + h - 32, w - 12, 26, C.PX_WOOD, 4)
    for i in range(3):
        D.rect(ctx, x + 8, y + h - 26 + i * 8, w - 16, 2, C.PX_WOOD_DARK)
    D.box(ctx, x + 8, y + 10, w - 16, 20, C.PX_WALL_WOOD_DARK, 4)
    D.text(ctx, x + w / 2, y + 25, "TERIMA", 6, C.UI_TEXT_LIGHT, True,
           "center")
    D.arrow(ctx, x + w / 2, y + h - 46, 12, C.PX_GOLD, "down")
    if batch_count:
        D.box(ctx, x + w - 24, y + 42, 20, 18, C.PX_CLOTH_RED, 4)
        D.text(ctx, x + w - 14, y + 56, str(batch_count), 6,
               C.UI_TEXT_LIGHT, True, "center")


def draw_packaging_table(ctx: cairo.Context, x: float, y: float,
                         w: float = 84, h: float = 180,
                         packages: int = 0) -> None:
    D.box(ctx, x, y + 78, w, 14, C.PX_WOOD, 2)
    D.rect(ctx, x + 6, y + 92, 6, h - 92, C.PX_WOOD_DARK)
    D.rect(ctx, x + w - 12, y + 92, 6, h - 92, C.PX_WOOD_DARK)
    # Kardus berselotip dan gulungan selotip.
    D.box(ctx, x + 6, y + 30, 34, 48, C.PX_BURLAP, 2)
    D.rect(ctx, x + 20, y + 30, 6, 48, C.PX_BURLAP_DARK)
    D.box(ctx, x + 44, y + 50, 30, 28, C.lighten(C.PX_BURLAP, 0.1), 2)
    D.rect(ctx, x + 56, y + 50, 6, 28, C.PX_BURLAP_DARK)
    D.circle(ctx, x + 64, y + 74, 6, C.PX_METAL_DARK)
    D.circle(ctx, x + 64, y + 74, 2, C.PX_METAL_LIGHT)
    for i in range(min(packages, 4)):
        D.box(ctx, x + 6 + i * 18, y + 96, 14, 20,
              C.bean_color(0.35 + i * 0.2), 2)
    D.box(ctx, x + 10, y + 122, w - 20, 22, C.PX_WALL_WOOD_DARK, 4)
    D.text(ctx, x + w / 2, y + 138, "KEMAS", 6, C.UI_TEXT_LIGHT, True,
           "center")


def draw_storage_rack(ctx: cairo.Context, x: float, y: float,
                      w: float = 76, h: float = 240,
                      fill: int = 0) -> None:
    D.box(ctx, x, y, w, h, C.PX_WOOD_DARK, 2)
    D.rect(ctx, x + 4, y + 4, w - 8, h - 8, C.PX_WALL_WOOD_DARK)
    levels = 3
    for level in range(levels):
        ly = y + 18 + level * (h - 32) / levels
        D.rect(ctx, x + 4, ly + 46, w - 8, 6, C.PX_WOOD)
        D.rect(ctx, x + 4, ly + 46, w - 8, 2, C.PX_WOOD_LIGHT)
        for i in range(2):
            if fill > level * 2 + i:
                D.box(ctx, x + 8 + i * 32, ly + 14, 28, 32, C.PX_BURLAP, 2)
                D.rect(ctx, x + 10 + i * 32, ly + 16, 24, 6,
                       C.bean_color(0.5))
    D.box(ctx, x + 2, y - 18, w - 4, 20, C.PX_WALL_WOOD_DARK, 4)
    D.text(ctx, x + w / 2, y - 3, "GUDANG", 6, C.UI_TEXT_LIGHT, True,
           "center")


@lru_cache(maxsize=1)
def _factory_room_sprite() -> Sprite:
    W, H = 480, 270
    s = Sprite(W, H)
    s.rect(0, 0, W, 24, C.PX_WALL_STONE_DARK)
    # Dinding batu (latar) dan rangka baja atap.
    bricks(s, 0, 24, W, 141, C.PX_WALL_STONE, C.lighten(C.PX_WALL_STONE, 0.1),
           C.PX_WALL_STONE_DARK, bw=12, bh=6, seed=31)
    s.rect(0, 24, W, 6, C.PX_METAL_DARK)
    for x in range(0, W, 12):
        s.line(x, 29, x + 6, 24, C.PX_METAL)
        s.line(x + 6, 24, x + 12, 29, C.PX_METAL)
    s.rect(0, 30, W, 1, C.PX_OUTLINE)
    for px in (100, 240, 398):
        s.rect(px, 31, 5, 134, C.PX_METAL_DARK)
        s.rect(px + 1, 31, 1, 134, C.PX_METAL)
        for yy in range(36, 160, 14):
            s.set(px + 3, yy, C.PX_METAL_LIGHT)
    for wx in (60, 180, 300, 410):
        _window_px(s, wx, 31, 46, 21, C.PX_METAL_DARK)
    # Pipa horizontal dengan sambungan.
    s.rect(0, 60, W, 3, C.PX_METAL)
    s.rect(0, 60, W, 1, C.PX_METAL_LIGHT)
    for x in range(20, W, 64):
        s.rect(x, 59, 3, 5, C.PX_METAL_DARK)
    # Lantai beton berpetak + garis bahaya kuning-hitam.
    s.rect(0, 165, W, 2, C.PX_OUTLINE)
    texture(s, 0, 167, W, H - 167, C.PX_STONE, C.PX_STONE_LIGHT,
            C.PX_STONE_DARK, seed=33, density=0.08)
    for yy in range(167, H, 12):
        s.rect(0, yy, W, 1, C.PX_STONE_DARK)
    for row, yy in enumerate(range(167, H, 12)):
        for xx in range((row % 2) * 16, W, 32):
            s.rect(xx, yy, 1, 12, C.PX_STONE_DARK)
    for yy in range(234, 238):
        for xx in range(W):
            s.set(xx, yy, C.PX_GOLD if ((xx + yy) // 3) % 2 else C.PX_OUTLINE)
    return s


def _factory_room(ctx: cairo.Context) -> None:
    _factory_room_sprite().draw(ctx, 0, 0)
    for lx in (170, 420, 690):
        D.rect(ctx, lx - 1, 48, 2, 10, C.PX_OUTLINE)
        D.box(ctx, lx - 20, 56, 40, 10, C.PX_METAL_DARK, 2)
        D.rect(ctx, lx - 8, 66, 16, 4, C.PX_FLAME_CORE)
        _glow(ctx, lx, 74, 60, C.PX_FLAME_CORE, 0.06)
    draw_door(ctx, 16, 76, 60, 124, "KELUAR", metal=True)
    draw_receiving_area(ctx, 16, 250, 80, 120)
    draw_packaging_table(ctx, 772, 260, 84, 180)
    draw_storage_rack(ctx, 868, 200, 76, 240)
    for x, y, label in ((112, 132, "SORTIR"), (244, 132, "KUPAS & JEMUR"),
                        (640, 104, "SANGRAI")):
        width = len(label) * 8 + 12
        D.box(ctx, x, y, width, 20, C.PX_WALL_WOOD_DARK, 4)
        D.text(ctx, x + width / 2, y + 15, label, 6, C.PX_GOLD, True,
               "center")
    # Palet kayu dekorasi.
    D.box(ctx, 152, 462, 36, 8, C.PX_WOOD, 2)
    for i in range(3):
        D.rect(ctx, 156 + i * 12, 470, 4, 6, C.PX_WOOD_DARK)


def draw_factory_interior(ctx: cairo.Context, width: float = 960,
                          height: float = 540) -> None:
    layer(ctx, ("factory-room", int(width), int(height)), int(width),
          int(height), _factory_room)
