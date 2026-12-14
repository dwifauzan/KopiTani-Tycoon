"""Palet warna & fungsi color blending.

Aturan proyek: SEMUA warna hanya didefinisikan di file ini.
Warna = tuple RGB (0..1).
"""
from __future__ import annotations

from typing import Sequence

import cairo

Color = tuple[float, float, float]


def hex_to_rgb(code: str) -> Color:
    """'#RRGGBB' -> (r, g, b) 0..1."""
    code = code.lstrip("#")
    return tuple(int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


def clamp01(v: float) -> float:
    """Batasi angka ke 0..1 (dipakai fungsi warna di file ini)."""
    return max(0.0, min(1.0, v))


# ---------------------------------------------------------------- palet dasar
SKY_TOP = hex_to_rgb("#8EC9E8")
SKY_BOTTOM = hex_to_rgb("#E6F4EA")
GRASS = hex_to_rgb("#7DB05A")
GRASS_DARK = hex_to_rgb("#5C8F42")

SOIL_DRY = hex_to_rgb("#A47551")
SOIL_WET = hex_to_rgb("#4E3424")
SOIL_PEBBLE_LIGHT = hex_to_rgb("#C9A27A")
SOIL_PEBBLE_DARK = hex_to_rgb("#3B271B")
SOIL_CRACK = hex_to_rgb("#2E1D13")

TRUNK_LIGHT = hex_to_rgb("#9A7B55")
TRUNK_DARK = hex_to_rgb("#5E4630")

LEAF_HEALTHY = hex_to_rgb("#2F7D32")
LEAF_LIGHT = hex_to_rgb("#4FA64A")
LEAF_WEAK = hex_to_rgb("#A9B84A")      # daun pucat saat vigor rendah
LEAF_VEIN = hex_to_rgb("#1E5A22")

CHERRY_GREEN = hex_to_rgb("#6BA43A")
CHERRY_YELLOW = hex_to_rgb("#EDC531")
CHERRY_RED = hex_to_rgb("#C8161F")
CHERRY_CROWN = hex_to_rgb("#3A1410")
FLOWER_PETAL = hex_to_rgb("#FFFFFF")
FLOWER_CENTER = hex_to_rgb("#F2D544")

BEAN_GREEN = hex_to_rgb("#8C9E66")
BEAN_LIGHT = hex_to_rgb("#B38050")
BEAN_MEDIUM = hex_to_rgb("#734527")
BEAN_DARK = hex_to_rgb("#33190F")

SACK_BASE = hex_to_rgb("#D9BE8C")
SACK_SHADE = hex_to_rgb("#B79A66")
SACK_ROPE = hex_to_rgb("#7A5A2E")
SACK_WINDOW = hex_to_rgb("#F4EFE3")

OUTLINE = hex_to_rgb("#2B2118")
SHADOW = hex_to_rgb("#000000")

UI_PANEL = hex_to_rgb("#FFF8EC")
UI_PANEL_HEADER = hex_to_rgb("#5A3A22")
UI_TEXT = hex_to_rgb("#3A2A1C")
UI_TEXT_LIGHT = hex_to_rgb("#FFF8EC")
UI_MUTED = hex_to_rgb("#8A7560")
UI_ACCENT = hex_to_rgb("#C8161F")
UI_GOLD = hex_to_rgb("#E0A526")


# ------------------------------------------------------ palet pixel art
# Gaya pixel art 2D tampak samping (referensi: docs/reference-terraria/). Warna jenuh,
# bayangan bertingkat tanpa gradien halus, garis luar gelap.
PX_OUTLINE = hex_to_rgb("#1C130D")
PX_SKY = [hex_to_rgb(c) for c in
          ("#3D6FD6", "#4A7DDF", "#5A8DE7", "#6C9DEE", "#82B0F3", "#9CC4F6")]
PX_CLOUD = hex_to_rgb("#FFFFFF")
PX_CLOUD_SHADE = hex_to_rgb("#C8DBF3")
PX_SUN = hex_to_rgb("#FFE45C")
PX_SUN_CORE = hex_to_rgb("#FFF6B8")
PX_MOUNTAIN = hex_to_rgb("#7FA3D3")
PX_MOUNTAIN_LIGHT = hex_to_rgb("#A7C2E6")
PX_FOREST_FAR = hex_to_rgb("#3F8A86")
PX_FOREST_FAR_LIGHT = hex_to_rgb("#56A396")
PX_FOREST = hex_to_rgb("#2E7045")
PX_FOREST_LIGHT = hex_to_rgb("#3F8D52")
PX_GRASS = hex_to_rgb("#4DB33B")
PX_GRASS_LIGHT = hex_to_rgb("#7FD957")
PX_GRASS_DARK = hex_to_rgb("#2C7D2B")
PX_DIRT = hex_to_rgb("#8B5A3A")
PX_DIRT_LIGHT = hex_to_rgb("#A8714A")
PX_DIRT_DARK = hex_to_rgb("#653F28")
PX_DIRT_WET = hex_to_rgb("#4F3222")
PX_STONE = hex_to_rgb("#7E7F88")
PX_STONE_LIGHT = hex_to_rgb("#A3A4AD")
PX_STONE_DARK = hex_to_rgb("#595A63")
PX_WOOD = hex_to_rgb("#A2683B")
PX_WOOD_LIGHT = hex_to_rgb("#C48850")
PX_WOOD_DARK = hex_to_rgb("#73462A")
PX_WALL_WOOD = hex_to_rgb("#5C3C27")
PX_WALL_WOOD_DARK = hex_to_rgb("#44291A")
PX_WALL_STONE = hex_to_rgb("#4F5660")
PX_WALL_STONE_DARK = hex_to_rgb("#3C424B")
PX_ROOF = hex_to_rgb("#A63E2F")
PX_ROOF_LIGHT = hex_to_rgb("#CB5A44")
PX_ROOF_DARK = hex_to_rgb("#73271E")
PX_GLASS = hex_to_rgb("#8FD0EE")
PX_GLASS_LIGHT = hex_to_rgb("#DDF3FF")
PX_METAL = hex_to_rgb("#8C97A1")
PX_METAL_LIGHT = hex_to_rgb("#BBC5CC")
PX_METAL_DARK = hex_to_rgb("#5D6871")
PX_FLAME = hex_to_rgb("#FFB52E")
PX_FLAME_CORE = hex_to_rgb("#FFF1A6")
PX_GOLD = hex_to_rgb("#F2C230")
PX_CLOTH_WHITE = hex_to_rgb("#F2EEE4")
PX_CLOTH_RED = hex_to_rgb("#C23A31")
PX_BURLAP = hex_to_rgb("#C9A66E")
PX_BURLAP_DARK = hex_to_rgb("#9C7C4A")
# Karakter petani (desain orisinal: caping, kemeja biru, celana cokelat).
PX_SKIN = hex_to_rgb("#E9B48A")
PX_SKIN_DARK = hex_to_rgb("#C78D64")
PX_HAIR = hex_to_rgb("#3E2716")
PX_HAT = hex_to_rgb("#E5C66E")
PX_HAT_DARK = hex_to_rgb("#B8943F")
PX_SHIRT = hex_to_rgb("#3B7CD6")
PX_SHIRT_DARK = hex_to_rgb("#2A5AA3")
PX_PANTS = hex_to_rgb("#6E4B2E")
PX_PANTS_DARK = hex_to_rgb("#4F3420")
PX_BOOTS = hex_to_rgb("#3A2618")
PX_EYE = hex_to_rgb("#20160F")

# ------------------------------------------- dimensi festival & boss (ekstensi)
# Langit malam festival dibuat hangat oleh lentera, sedangkan dimensi boss
# memakai ungu-hitam dengan aksen magenta. Semua tetap di palet proyek.
PX_FEST_SKY_TOP = hex_to_rgb("#1B1738")
PX_FEST_SKY_HORIZON = hex_to_rgb("#4A3147")
PX_FEST_GROUND = hex_to_rgb("#2E3B2A")
PX_FEST_GROUND_LIGHT = hex_to_rgb("#3E5136")
PX_FEST_RED = hex_to_rgb("#D9543C")
PX_FEST_GOLD = hex_to_rgb("#F2B03D")
PX_FEST_TEAL = hex_to_rgb("#3FA7A0")
PX_FEST_CREAM = hex_to_rgb("#F2D9A6")
PX_LANTERN = hex_to_rgb("#FFD166")
PX_LANTERN_GLOW = hex_to_rgb("#FF9E3D")
PX_MARKET_CLOTH = hex_to_rgb("#2C2230")
PX_MARKET_CLOTH_LIGHT = hex_to_rgb("#4A3556")
PX_MARKET_GLOW = hex_to_rgb("#B44BD4")
PX_MARKET_EYE = hex_to_rgb("#FF5C8A")
PX_BOSS_SKY_TOP = hex_to_rgb("#120819")
PX_BOSS_SKY_HORIZON = hex_to_rgb("#3B1436")
PX_BOSS_GROUND = hex_to_rgb("#211226")
PX_BOSS_GROUND_LIGHT = hex_to_rgb("#392041")
PX_BOSS_ROCK = hex_to_rgb("#2A1B33")
PX_BOSS_ROCK_LIGHT = hex_to_rgb("#4A3356")
PX_BOSS_BODY = hex_to_rgb("#241224")
PX_BOSS_BODY_LIGHT = hex_to_rgb("#45223F")
PX_BOSS_GLOW = hex_to_rgb("#E0457B")
PX_BOSS_GLOW_LIGHT = hex_to_rgb("#FF9CC2")
PX_RUNE = hex_to_rgb("#68E0D0")
PX_RUNE_LIGHT = hex_to_rgb("#B6FFF4")
PX_RUNE_DIM = hex_to_rgb("#2C6B66")


# ----------------------------------------------------------- color blending
def lerp(a: float, b: float, t: float) -> float:
    """Interpolasi linear dua angka; dasar semua blending warna."""
    return a * (1.0 - t) + b * t   # tepat a saat t=0 dan tepat b saat t=1


def lerp_color(c1: Color, c2: Color, t: float) -> Color:
    """[GRAFKOM] Color blending: interpolasi linear dua warna RGB."""
    t = clamp01(t)
    return (lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t))


def gradient_color(stops: Sequence[tuple[float, Color]], t: float) -> Color:
    """[GRAFKOM] Color blending multi-stop. `stops` terurut menaik, posisi 0..1."""
    t = clamp01(t)
    if t <= stops[0][0]:
        return stops[0][1]
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        if t <= p1:
            span = p1 - p0
            return lerp_color(c0, c1, 0.0 if span == 0 else (t - p0) / span)
    return stops[-1][1]


def lighten(c: Color, amount: float) -> Color:
    """Warna lebih terang (campur putih). Dipakai untuk sorot/highlight sprite."""
    return lerp_color(c, (1.0, 1.0, 1.0), amount)


def darken(c: Color, amount: float) -> Color:
    """Warna lebih gelap (campur hitam). Dipakai untuk bayangan & garis luar."""
    return lerp_color(c, (0.0, 0.0, 0.0), amount)


CHERRY_STOPS = [(0.0, CHERRY_GREEN), (0.5, CHERRY_YELLOW), (1.0, CHERRY_RED)]
BEAN_STOPS = [(0.0, BEAN_GREEN), (0.33, BEAN_LIGHT), (0.66, BEAN_MEDIUM), (1.0, BEAN_DARK)]


def cherry_color(ripeness: float) -> Color:
    """Kematangan ceri 0..1: hijau -> kuning -> merah."""
    return gradient_color(CHERRY_STOPS, ripeness)


def bean_color(roast: float) -> Color:
    """Tingkat sangrai 0..1: biji hijau -> light -> medium -> dark."""
    return gradient_color(BEAN_STOPS, roast)


def leaf_color(vigor: float, shade: float = 0.0) -> Color:
    """Warna daun: pucat (vigor rendah) -> hijau sehat. `shade` 0..1 = variasi terang."""
    base = lerp_color(LEAF_WEAK, LEAF_HEALTHY, clamp01(vigor))
    return lerp_color(base, LEAF_LIGHT, clamp01(shade) * 0.6)


def set_source(ctx: cairo.Context, color: Color, alpha: float = 1.0) -> None:
    """Pasang warna RGB + alpha ke ctx Cairo sebelum fill/stroke."""
    ctx.set_source_rgba(color[0], color[1], color[2], alpha)
