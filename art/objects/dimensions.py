"""Aset prosedural dua dimensi tambahan: festival/pasar gelap dan boss.

Semua bentuk dibangun dari blok, elips, dan polygon Pycairo pada grid piksel
yang sama dengan scene lain. Fungsi di sini hanya menggambar; keputusan
permainan tetap berada di ``game.core.logic`` dan scene.
"""
from __future__ import annotations

import math

import cairo

from art.objects import common as D
from art import colors as C
from art.pixel import P


# --------------------------------------------------------------------- util
def _bands(ctx: cairo.Context, width: float, height: float,
           top: C.Color, bottom: C.Color, bands: int = 10) -> None:
    """Langit gradien berpita dari warna atas ke bawah."""
    ctx.save()
    step = height / bands
    for i in range(bands):
        color = C.lerp_color(top, bottom, i / max(1, bands - 1))
        D.rect(ctx, 0, i * step - 1, width, step + 3, color)
    ctx.restore()


def _stars(ctx: cairo.Context, width: float, height: float, t: float,
           seed: int = 0, count: int = 90) -> None:
    """Bintang berkelip deterministik untuk langit festival/boss."""
    ctx.save()
    for i in range(count):
        x = (i * 137 + seed * 43) % max(1.0, width)
        y = (i * 71 + seed * 29) % max(1.0, height - 80) + 8
        phase = 0.5 + 0.5 * math.sin(t * 1.8 + i * 1.7)
        size = 2 if i % 5 == 0 else 1
        D.rect(ctx, x, y, size * P, size * P,
               C.PX_CLOTH_WHITE, 0.25 + 0.7 * phase)
    ctx.restore()


def _glow(ctx: cairo.Context, x: float, y: float, radius: float,
          color: C.Color, alpha: float = 0.2) -> None:
    """Cahaya berpendar tiga lapis alpha (lentera, rune, api)."""
    for factor, fade in ((1.0, 0.35), (0.72, 0.45), (0.46, 0.6)):
        D.circle(ctx, x, y, radius * factor, color, alpha * fade)


def _ground(ctx: cairo.Context, width: float, ground_y: float,
            base: C.Color, light: C.Color, seed: int = 0) -> None:
    """Tanah datar + tekstur untuk dua dimensi."""
    ctx.save()
    D.rect(ctx, 0, ground_y, width, 540 - ground_y + 2, base)
    D.rect(ctx, 0, ground_y - 4, width, 5, light)
    for i in range(int(width // 24)):
        x = (i * 29 + seed * 17) % width
        y = ground_y + 8 + (i * 13) % max(4, int(540 - ground_y - 12))
        D.rect(ctx, x, y, 4, 2, C.PX_OUTLINE, 0.18)
    ctx.restore()


# ----------------------------------------------------------------- festival
def draw_festival_backdrop(ctx: cairo.Context, width: float, ground_y: float,
                           t: float) -> None:
    """Latar FestivalScene: langit malam, bulan, bukit."""
    _bands(ctx, width, ground_y, C.PX_FEST_SKY_TOP,
           C.PX_FEST_SKY_HORIZON, 10)
    _stars(ctx, width, ground_y, t, seed=3, count=110)
    # Bulan festival besar dan hangat.
    _glow(ctx, width * 0.78, 66, 28, C.PX_LANTERN, 0.22)
    D.circle(ctx, width * 0.78, 66, 19, (0.98, 0.92, 0.74), 0.96,
             C.PX_OUTLINE, 2)
    D.circle(ctx, width * 0.78 - 5, 60, 4, (0.92, 0.85, 0.66), 0.55)
    D.circle(ctx, width * 0.78 + 6, 74, 3, (0.92, 0.85, 0.66), 0.45)
    # Siluet tenda di kejauhan.
    for i, x in enumerate(range(-80, int(width) + 160, 150)):
        h = 28 + (i * 11) % 18
        D.poly(ctx, [(x, ground_y - 18), (x + 54, ground_y - 18 - h),
                     (x + 108, ground_y - 18)],
               C.darken(C.PX_FEST_SKY_HORIZON, 0.18), 0.85)
    _ground(ctx, width, ground_y, C.PX_FEST_GROUND, C.PX_FEST_GROUND_LIGHT,
            seed=2)
    # Rumput dan batu kecil di garis tanah.
    for i in range(int(width // 34)):
        x = (i * 34 + 9) % width
        D.rect(ctx, x, ground_y - 8, 2, 5, C.PX_GRASS_DARK)
        D.rect(ctx, x + 2, ground_y - 6, 2, 3, C.PX_GRASS)


def draw_lantern_line(ctx: cairo.Context, x0: float, x1: float, y: float,
                      t: float, spacing: float = 62.0) -> None:
    """Tali lentera bergoyang di atas area festival."""
    ctx.save()
    points = [x0 + i * spacing for i in range(int((x1 - x0) // spacing) + 1)]
    ctx.new_path()
    for a, b in zip(points, points[1:]):
        ctx.move_to(a, y)
        ctx.curve_to(a + spacing * 0.32, y + 13, b - spacing * 0.32, y + 13,
                     b, y)
    C.set_source(ctx, C.PX_WOOD_DARK, 0.9)
    ctx.set_line_width(1.4)
    ctx.stroke()
    for i, x in enumerate(points):
        sway = 2.0 * math.sin(t * 1.4 + i * 0.8)
        ly = y + 10 + sway
        D.rect(ctx, x - 1, ly - 5, 2, 5, C.PX_WOOD_DARK)
        _glow(ctx, x, ly + 4, 9, C.PX_LANTERN_GLOW, 0.24)
        D.rect(ctx, x - 3, ly, 6, 7, C.PX_LANTERN)
        D.rect(ctx, x - 2, ly + 1, 4, 2, C.PX_FLAME_CORE)
        D.rect(ctx, x - 1, ly + 7, 2, 2, C.PX_WOOD_DARK)
    ctx.restore()


def draw_festival_tent(ctx: cairo.Context, x: float, y: float,
                       cloth: C.Color, stripe: C.Color, label: str,
                       t: float) -> None:
    """Tenda festival; x = tengah, y = garis tanah."""
    ctx.save()
    D.ellipse(ctx, x, y, 54, 6, C.SHADOW, 0.25)
    # Tiang.
    D.rect(ctx, x - 45, y - 86, 4, 86, C.PX_WOOD_DARK)
    D.rect(ctx, x + 41, y - 86, 4, 86, C.PX_WOOD_DARK)
    # Kanopi segitiga dengan garis-garis; clipping membuat pola rapi.
    ctx.new_path()
    ctx.move_to(x, y - 124)
    ctx.line_to(x - 58, y - 84)
    ctx.line_to(x + 58, y - 84)
    ctx.close_path()
    C.set_source(ctx, cloth)
    ctx.fill_preserve()
    ctx.clip()
    for i in range(10):
        D.rect(ctx, x - 58 + i * 12, y - 126, 12, 44,
               cloth if i % 2 == 0 else stripe)
    ctx.restore()
    # Garis luar kanopi.
    ctx.save()
    ctx.new_path()
    ctx.move_to(x, y - 124)
    ctx.line_to(x - 58, y - 84)
    ctx.line_to(x + 58, y - 84)
    ctx.close_path()
    C.set_source(ctx, C.PX_OUTLINE)
    ctx.set_line_width(1.5)
    ctx.stroke()
    ctx.restore()
    # Rumbai kanopi.
    for i in range(10):
        cx = x - 54 + i * 12
        D.rect(ctx, cx, y - 84, 8, 5, C.PX_FEST_CREAM if i % 2 else stripe)
    # Meja depan dan papan nama.
    D.box(ctx, x - 48, y - 44, 96, 44, C.PX_WOOD, 4)
    D.rect(ctx, x - 48, y - 44, 96, 4, C.PX_WOOD_LIGHT)
    D.box(ctx, x - 40, y - 62, 80, 16, C.PX_WOOD_DARK, 3)
    D.text(ctx, x, y - 51, label, 6, C.PX_CLOTH_WHITE, True, "center")
    # Toples dan cangkir di meja.
    for i in range(4):
        gx = x - 30 + i * 18
        D.rect(ctx, gx, y - 54, 8, 10, C.PX_GLASS, 0.85)
        D.rect(ctx, gx + 1, y - 51, 6, 5, C.bean_color(0.2 + i * 0.25))
    for i in range(2):
        cx = x - 38 + i * 54
        D.rect(ctx, cx, y - 52, 9, 7, C.PX_CLOTH_WHITE)
        D.rect(ctx, cx + 2, y - 51, 5, 2, C.BEAN_MEDIUM)
        D.rect(ctx, cx + 9, y - 49, 2, 3, C.PX_CLOTH_WHITE)
    # Lentera di tiang.
    for side in (-47, 47):
        lx = x + side
        sway = math.sin(t * 1.6 + side) * 1.5
        _glow(ctx, lx, y - 76 + sway, 8, C.PX_LANTERN_GLOW, 0.22)
        D.rect(ctx, lx - 2, y - 74 + sway, 4, 6, C.PX_LANTERN)


def draw_black_market(ctx: cairo.Context, x: float, y: float,
                      t: float) -> None:
    """Tenda pasar gelap dengan penjual berkerudung dan barang selundupan."""
    ctx.save()
    D.ellipse(ctx, x, y, 66, 7, C.SHADOW, 0.35)
    # Tenda miring, kain ungu gelap.
    ctx.new_path()
    ctx.move_to(x - 10, y - 132)
    ctx.line_to(x - 70, y - 78)
    ctx.line_to(x + 70, y - 78)
    ctx.close_path()
    C.set_source(ctx, C.PX_MARKET_CLOTH)
    ctx.fill_preserve()
    ctx.clip()
    for i in range(11):
        D.rect(ctx, x - 72 + i * 13, y - 134, 7, 60,
               C.PX_MARKET_CLOTH_LIGHT if i % 3 == 0
               else C.PX_MARKET_CLOTH)
    ctx.restore()
    ctx.save()
    ctx.new_path()
    ctx.move_to(x - 10, y - 132)
    ctx.line_to(x - 70, y - 78)
    ctx.line_to(x + 70, y - 78)
    ctx.close_path()
    C.set_source(ctx, C.PX_OUTLINE)
    ctx.set_line_width(1.6)
    ctx.stroke()
    ctx.restore()
    for side in (-64, 64):
        D.rect(ctx, x + side, y - 80, 4, 80, C.PX_WOOD_DARK)
    # Meja dan peti.
    D.box(ctx, x - 58, y - 42, 116, 42, C.PX_WOOD_DARK, 4)
    D.rect(ctx, x - 58, y - 42, 116, 4, C.PX_MARKET_CLOTH_LIGHT)
    for i, bx in enumerate((x - 52, x + 30)):
        D.box(ctx, bx, y - 22, 24, 20, C.PX_WOOD, 3)
        D.rect(ctx, bx + 2, y - 19, 20, 2, C.PX_WOOD_LIGHT)
    # Penjual berkerudung: hanya mata yang menyala.
    cx, cy = x, y - 64
    D.poly(ctx, [(cx - 22, y - 42), (cx - 14, cy - 10), (cx, cy - 22),
                 (cx + 14, cy - 10), (cx + 22, y - 42)],
           C.PX_MARKET_CLOTH_LIGHT)
    D.circle(ctx, cx, cy - 8, 15, C.PX_MARKET_CLOTH)
    D.circle(ctx, cx, cy - 8, 12, C.PX_OUTLINE, 0.55)
    for ex in (-5, 5):
        _glow(ctx, cx + ex, cy - 10, 5, C.PX_MARKET_EYE, 0.35)
        D.rect(ctx, cx + ex - 2, cy - 11, 4, 3, C.PX_MARKET_EYE)
    # Barang gantung: botol dan jimat.
    for i in range(5):
        gx = x - 54 + i * 27
        sway = 2.5 * math.sin(t * 1.2 + i)
        D.rect(ctx, gx, y - 76, 1, 12, C.PX_WOOD_DARK)
        col = (C.PX_MARKET_GLOW if i % 2 else C.PX_FEST_GOLD)
        D.rect(ctx, gx - 3, y - 64 + sway, 7, 8, col, 0.8)
        D.rect(ctx, gx - 1, y - 66 + sway, 3, 2, C.PX_CLOTH_WHITE, 0.8)
    # Papan nama digantung di atas puncak agar tidak menutupi label interaksi.
    D.rect(ctx, x - 11, y - 150, 2, 19, C.PX_WOOD_DARK)
    D.box(ctx, x - 62, y - 167, 104, 17, C.PX_MARKET_CLOTH, 3)
    D.text(ctx, x - 10, y - 155, "PASAR GELAP", 6, C.PX_MARKET_GLOW, True,
           "center")
    _glow(ctx, x, y - 48, 46, C.PX_MARKET_GLOW, 0.10)


def draw_festival_stage(ctx: cairo.Context, x: float, y: float,
                        t: float) -> None:
    """Panggung kecil dengan lampu sorot dan pemusik bayangan."""
    ctx.save()
    D.ellipse(ctx, x, y, 92, 8, C.SHADOW, 0.3)
    D.box(ctx, x - 88, y - 26, 176, 26, C.PX_WOOD_DARK, 4)
    D.rect(ctx, x - 88, y - 26, 176, 4, C.PX_WOOD_LIGHT)
    # Tirai belakang.
    D.rect(ctx, x - 78, y - 104, 156, 80, C.PX_MARKET_CLOTH)
    for i in range(7):
        D.rect(ctx, x - 78 + i * 24, y - 104, 12, 80,
               C.PX_FEST_RED if i % 2 == 0 else C.PX_MARKET_CLOTH_LIGHT)
    D.rect(ctx, x - 84, y - 110, 168, 8, C.PX_FEST_GOLD)
    # Lampu sorot.
    for side in (-1, 1):
        ctx.new_path()
        ctx.move_to(x + side * 70, y - 108)
        ctx.line_to(x + side * 24, y - 28)
        ctx.line_to(x + side * 52, y - 28)
        ctx.close_path()
        C.set_source(ctx, C.PX_LANTERN, 0.08)
        ctx.fill()
    # Pemusik: dua siluet dengan kepala dan alat musik.
    for i, dx in enumerate((-22, 24)):
        bob = math.sin(t * 3 + i * 2) * 2
        px = x + dx
        D.circle(ctx, px, y - 78 + bob, 8, C.PX_SKIN_DARK)
        D.rect(ctx, px - 7, y - 70 + bob, 14, 28, C.PX_MARKET_CLOTH_LIGHT)
        D.rect(ctx, px - 7, y - 42 + bob, 14, 16, C.PX_MARKET_CLOTH)
        if i == 0:  # gitar kopi
            D.poly(ctx, [(px + 8, y - 62), (px + 30, y - 72),
                         (px + 32, y - 66), (px + 11, y - 55)],
                   C.PX_WOOD_LIGHT)
        else:  # cangkir di tangan
            D.rect(ctx, px + 10, y - 60, 8, 7, C.PX_CLOTH_WHITE)
            D.rect(ctx, px + 12, y - 58, 4, 2, C.BEAN_MEDIUM)
    # Nada musik melayang.
    for i in range(4):
        nx = x - 50 + i * 34 + math.sin(t * 2 + i) * 4
        ny = y - 116 - ((t * 18 + i * 13) % 34)
        D.rect(ctx, nx, ny, 3, 5, C.PX_FEST_GOLD, 0.8)
        D.rect(ctx, nx + 3, ny, 3, 2, C.PX_FEST_GOLD, 0.8)
    ctx.restore()


def draw_festival_crowd(ctx: cairo.Context, x: float, ground_y: float,
                        t: float, seed: int = 0, count: int = 5) -> None:
    """Kerumunan penonton bergoyang di depan panggung festival."""
    palette = (C.PX_SHIRT, C.PX_FEST_RED, C.PX_FEST_TEAL, C.PX_FEST_GOLD,
               C.PX_MARKET_CLOTH_LIGHT, C.PX_SHIRT_DARK)
    for i in range(count):
        px = x + (i - count / 2) * 14 + 5 * math.sin(t * 0.7 + i + seed)
        bob = abs(math.sin(t * 2.4 + i * 1.3 + seed)) * 2
        D.ellipse(ctx, px, ground_y, 7, 2, C.SHADOW, 0.25)
        D.rect(ctx, px - 4, ground_y - 24 + bob, 8, 20, palette[(i + seed) %
                                                                 len(palette)])
        D.circle(ctx, px, ground_y - 28 + bob, 4, C.PX_SKIN_DARK)
        D.rect(ctx, px - 5, ground_y - 33 + bob, 10, 3, C.PX_HAT_DARK)


# --------------------------------------------------------------------- gate
def draw_dimension_gate(ctx: cairo.Context, x: float, ground_y: float,
                        label: str, color: C.Color, t: float) -> None:
    """Gerbang batu dengan pusaran energi; dipakai di kebun dan dimensi."""
    ctx.save()
    D.ellipse(ctx, x, ground_y, 42, 6, C.SHADOW, 0.3)
    # Pilar dan ambang.
    D.box(ctx, x - 38, ground_y - 76, 13, 76, C.PX_STONE_DARK, 4)
    D.box(ctx, x + 25, ground_y - 76, 13, 76, C.PX_STONE_DARK, 4)
    D.box(ctx, x - 43, ground_y - 88, 86, 15, C.PX_STONE, 4)
    D.rect(ctx, x - 35, ground_y - 74, 4, 66, C.PX_STONE_LIGHT, 0.6)
    # Pusaran energi: elips berlapis + partikel berputar.
    for i in range(5):
        rx = 22 + i * 2.4
        ry = 32 + i * 2.0
        D.ellipse(ctx, x, ground_y - 42, rx, ry, color, 0.07 + i * 0.025)
    for i in range(11):
        angle = t * 1.5 + i * math.tau / 11
        px = x + math.cos(angle) * (14 + (i % 4) * 5)
        py = ground_y - 42 + math.sin(angle * 1.4) * (24 + (i % 3) * 4)
        D.rect(ctx, px, py, 3, 3, C.PX_FLAME_CORE, 0.55)
    # Rune kecil di pilar.
    for side in (-31, 31):
        draw_rune(ctx, x + side, ground_y - 52, 1, color, 3.5, 0.9)
    # Papan nama.
    D.box(ctx, x - 46, ground_y - 116, 92, 20, C.PX_WOOD_DARK, 3)
    D.text(ctx, x, ground_y - 102, label, 6, C.PX_CLOTH_WHITE, True,
           "center")
    _glow(ctx, x, ground_y - 46, 40, color, 0.10)
    ctx.restore()


# --------------------------------------------------------------------- boss
def draw_boss_backdrop(ctx: cairo.Context, width: float, ground_y: float,
                       t: float) -> None:
    """Latar BossScene: langit merah, gerhana, batu."""
    _bands(ctx, width, ground_y, C.PX_BOSS_SKY_TOP,
           C.PX_BOSS_SKY_HORIZON, 10)
    _stars(ctx, width, ground_y, t, seed=11, count=120)
    # Gerhana merah di belakang boss.
    ex, ey = width * 0.53, 92
    _glow(ctx, ex, ey, 62, C.PX_BOSS_GLOW, 0.18)
    D.circle(ctx, ex, ey, 38, C.PX_BOSS_GLOW, 0.72)
    D.circle(ctx, ex, ey, 29, (0.07, 0.03, 0.09), 1.0, C.PX_OUTLINE, 2)
    D.circle(ctx, ex, ey, 34, C.PX_BOSS_GLOW_LIGHT, 0.22)
    # Batu mengambang.
    for i in range(10):
        bx = (i * 127 + 60) % width
        by = 90 + (i * 61) % 190
        drift = math.sin(t * 0.7 + i) * 5
        w = 14 + (i % 4) * 8
        D.poly(ctx, [(bx - w, by + drift), (bx - w * 0.3, by - 8 + drift),
                     (bx + w, by + 2 + drift), (bx + w * 0.2, by + 9 + drift)],
               C.PX_BOSS_ROCK, 0.9, C.PX_OUTLINE, 1.0)
    _ground(ctx, width, ground_y, C.PX_BOSS_GROUND,
            C.PX_BOSS_GROUND_LIGHT, seed=5)
    # Retakan magma di lantai arena.
    for i in range(9):
        x = 30 + i * (width - 60) / 8
        D.line(ctx, x, ground_y + 6, x + 12, ground_y + 24,
               C.PX_BOSS_GLOW, 1.2, 0.35)
        D.line(ctx, x + 12, ground_y + 24, x + 5, ground_y + 40,
               C.PX_BOSS_GLOW, 1.0, 0.22)


def draw_boss_entity(ctx: cairo.Context, x: float, ground_y: float,
                     t: float, stage: int, defeated: bool) -> None:
    """Sang Penguasa: biji kopi raksasa beraura dengan mata menyala."""
    ctx.save()
    bob = 8.0 if defeated else math.sin(t * 1.25) * 7.0
    cy = ground_y - 132 + bob
    body = (0.22, 0.20, 0.22) if defeated else C.PX_BOSS_BODY
    light = (0.30, 0.28, 0.30) if defeated else C.PX_BOSS_BODY_LIGHT
    glow = C.PX_BOSS_GLOW if not defeated else C.PX_STONE
    # Aura.
    if not defeated:
        for radius, alpha in ((104, 0.035), (84, 0.055), (66, 0.075)):
            D.circle(ctx, x, cy, radius, C.PX_BOSS_GLOW, alpha)
    # Tentakel di belakang tubuh.
    for i, dx in enumerate((-52, -28, 28, 52)):
        sway = math.sin(t * 1.8 + i) * 7
        D.poly(ctx, [(x + dx - 8, cy + 46),
                     (x + dx + sway, cy + 92),
                     (x + dx + 16 + sway, cy + 118),
                     (x + dx + 20 + sway, cy + 88),
                     (x + dx + 8, cy + 46)],
               C.darken(body, 0.15), 0.95, C.PX_OUTLINE, 1.2)
    # Tubuh biji kopi.
    D.ellipse(ctx, x, cy, 72, 90, body, 1.0, C.PX_OUTLINE, 2.0)
    D.ellipse(ctx, x - 17, cy - 20, 34, 52, light, 0.45)
    # Belahan biji.
    ctx.save()
    ctx.new_path()
    ctx.move_to(x + 2, cy - 74)
    ctx.curve_to(x + 18, cy - 34, x + 6, cy + 24, x + 16, cy + 76)
    C.set_source(ctx, C.PX_OUTLINE, 0.8)
    ctx.set_line_width(2.0)
    ctx.stroke()
    ctx.restore()
    # Tanduk.
    for side in (-1, 1):
        D.poly(ctx, [(x + side * 44, cy - 62), (x + side * 62, cy - 108),
                     (x + side * 26, cy - 78)],
               C.PX_BOSS_ROCK_LIGHT, 1.0, C.PX_OUTLINE, 1.2)
    # Mata.
    if defeated:
        for ex in (-24, 24):
            D.line(ctx, x + ex - 9, cy - 18, x + ex + 9, cy - 18,
                   C.PX_OUTLINE, 2.0)
    else:
        for i, ex in enumerate((-24, 24)):
            _glow(ctx, x + ex, cy - 16, 15, glow, 0.30)
            D.ellipse(ctx, x + ex, cy - 16, 12, 8, glow)
            D.ellipse(ctx, x + ex, cy - 16, 4, 7, C.PX_OUTLINE)
            D.rect(ctx, x + ex - 1, cy - 21, 2, 2, C.PX_FLAME_CORE)
        # Mulut bergerigi.
        D.poly(ctx, [(x - 26, cy + 28), (x - 13, cy + 38),
                     (x, cy + 30), (x + 13, cy + 38),
                     (x + 26, cy + 28), (x + 16, cy + 46),
                     (x - 16, cy + 46)],
               C.PX_OUTLINE, 0.9)
        for i in range(4):
            tx = x - 18 + i * 12
            D.poly(ctx, [(tx, cy + 31), (tx + 4, cy + 39), (tx + 8, cy + 31)],
                   C.PX_CLOTH_WHITE, 0.9)
    # Retakan menyala sesuai tahap.
    for i in range(min(3, stage + (0 if defeated else 1))):
        sx = x - 44 + i * 34
        D.line(ctx, sx, cy - 44 + i * 9, sx + 9, cy - 26 + i * 9,
               glow, 1.4, 0.85)
        D.line(ctx, sx + 9, cy - 26 + i * 9, sx + 3, cy - 12 + i * 9,
               glow, 1.0, 0.65)
    # Rantai yang menggantung.
    for side in (-58, 58):
        for i in range(5):
            D.rect(ctx, x + side + math.sin(t + i) * 2, cy - 118 + i * 11,
                   4, 7, C.PX_METAL_DARK, 0.75)
    ctx.restore()


def draw_rune(ctx: cairo.Context, x: float, y: float, index: int,
              color: C.Color, size: float = 6.0,
              alpha: float = 1.0) -> None:
    """Rune bercahaya per tahap proses (sortir, kupas, ...) untuk kuis boss."""
    ctx.save()
    _glow(ctx, x, y, size * 2.3, color, 0.10 * alpha)
    if index == 0:  # segitiga: sortir
        D.poly(ctx, [(x, y - size), (x - size, y + size * 0.8),
                     (x + size, y + size * 0.8)], color, alpha)
    elif index == 1:  # lingkaran: kupas
        D.circle(ctx, x, y, size * 0.9, color, alpha)
        D.circle(ctx, x, y, size * 0.42, C.PX_BOSS_GROUND, 0.8 * alpha)
    else:  # belah ketupat: sangrai
        D.poly(ctx, [(x, y - size), (x + size, y), (x, y + size),
                     (x - size, y)], color, alpha)
        D.poly(ctx, [(x, y - size * 0.4), (x + size * 0.4, y),
                     (x, y + size * 0.4), (x - size * 0.4, y)],
               C.PX_BOSS_GROUND, 0.8 * alpha)
    ctx.restore()


def draw_brazier(ctx: cairo.Context, x: float, ground_y: float, index: int,
                 lit: bool, t: float) -> None:
    """Tungku batu di BossScene; menyala saat jawaban benar."""
    ctx.save()
    D.ellipse(ctx, x, ground_y, 18, 4, C.SHADOW, 0.35)
    D.box(ctx, x - 14, ground_y - 36, 28, 36, C.PX_BOSS_ROCK, 4)
    D.box(ctx, x - 19, ground_y - 45, 38, 11, C.PX_STONE_DARK, 4)
    D.poly(ctx, [(x - 16, ground_y - 54), (x + 16, ground_y - 54),
                 (x + 11, ground_y - 43), (x - 11, ground_y - 43)],
           C.PX_METAL_DARK, 1.0, C.PX_OUTLINE, 1.2)
    draw_rune(ctx, x, ground_y - 24, index,
              C.PX_RUNE_LIGHT if lit else C.PX_RUNE_DIM, 4.5,
              1.0 if lit else 0.75)
    if lit:
        flicker = 2.0 * math.sin(t * 9 + index)
        _glow(ctx, x, ground_y - 66, 22, C.PX_RUNE, 0.30)
        D.poly(ctx, [(x - 10, ground_y - 50), (x - 3, ground_y - 76 - flicker),
                     (x, ground_y - 62), (x + 5, ground_y - 82 + flicker),
                     (x + 10, ground_y - 50)],
               C.PX_RUNE, 0.9)
        D.poly(ctx, [(x - 5, ground_y - 52), (x, ground_y - 68),
                     (x + 5, ground_y - 52)],
               C.PX_RUNE_LIGHT, 0.95)
    else:
        for i in range(3):
            D.rect(ctx, x - 4 + i * 4, ground_y - 56 - i * 3, 2, 2,
                   C.PX_STONE_LIGHT, 0.5)
    ctx.restore()


def draw_rune_track(ctx: cairo.Context, x: float, y: float,
                    sequence: tuple[int, ...], progress: int,
                    reveal: bool, t: float, defeated: bool) -> None:
    """Ramalan urutan rune di atas boss; disembunyikan bila belum dibaca."""
    ctx.save()
    if not sequence:
        D.text(ctx, x, y, "SANG PENGUASA TUMBANG", 8, C.PX_RUNE_LIGHT, True,
               "center")
        ctx.restore()
        return
    spacing = 21.0
    start = x - (len(sequence) - 1) * spacing / 2
    width = len(sequence) * spacing + 16
    D.rect(ctx, x - width / 2, y - 15, width, 28, C.PX_BOSS_GROUND, 0.78)
    for i, rune in enumerate(sequence):
        rx = start + i * spacing
        bob = math.sin(t * 2 + i) * 1.5
        if reveal or defeated:
            draw_rune(ctx, rx, y + bob, rune,
                      C.PX_RUNE_LIGHT if i >= progress else C.PX_RUNE_DIM,
                      5.5, 1.0 if i >= progress else 0.55)
        else:
            D.text(ctx, rx, y + 5, "?", 9, C.PX_RUNE_DIM, True, "center")
        if i < progress:
            D.rect(ctx, rx - 3, y + 10, 6, 2, C.PX_RUNE_LIGHT, 0.9)
    D.text(ctx, x, y - 18, "RAMALAN" if reveal else "JAWABAN",
           6, C.PX_RUNE_DIM, True, "center")
    ctx.restore()


def draw_seals(ctx: cairo.Context, x: float, y: float, stage: int,
               t: float) -> None:
    """Tiga segel di sekitar boss; satu pecah setiap urutan selesai."""
    for i in range(3):
        bx = x - 82 + i * 82
        by = y + math.sin(t * 1.3 + i * 1.7) * 5
        broken = i < stage
        color = C.PX_RUNE_DIM if broken else C.PX_RUNE
        size = 7 if not broken else 5
        draw_rune(ctx, bx, by, (i + 1) % 3, color, size,
                  0.35 if broken else 0.95)
        if broken:
            D.line(ctx, bx - 8, by - 8, bx + 8, by + 8, C.PX_BOSS_GLOW,
                   1.2, 0.45)
            D.line(ctx, bx + 8, by - 8, bx - 8, by + 8, C.PX_BOSS_GLOW,
                   1.2, 0.45)
