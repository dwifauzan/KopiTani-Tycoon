"""Membuat preview 960x540 dari aset kebun (Bagian C).

Jalankan: python tools/demo_farm.py -> docs/images/preview_bagian_c.png
"""
import sys
from pathlib import Path

import cairo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from art.farm import *  # noqa: E402,F403

W, H = 960, 540
surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surface)
draw_background(ctx, W, H)
# Kebun dibuat memanjang seperti mockup; fungsi draw_garden_grid tersedia
# untuk susunan 3x3 yang dipakai pada logika permainan.
for i in range(9):
    x = 8 + i * 51
    y = 447
    stage = [3, 2, 3, 1, 3, 2, 3, 1, 3][i]
    draw_soil_plot(ctx, x, y, 47, 16, wet=(i == 2), fertilized=(i == 5))
    draw_coffee_tree(ctx, x + 23, y + 1, stage, ripeness=.95, scale=.88, seed=40+i)
# Semak pembatas kebun.
for x in (5, 465, 490, 600, 940):
    draw_shrub(ctx, x, 445, .8)
# Rumah petani di tengah-kiri.
draw_house(ctx, 514, 365, 1.0)
# Zona pabrik sengaja disisakan untuk Bagian B.
draw_zone_badge(ctx, 663, 281, 3, "PABRIK")
# Kios di sisi kanan.
draw_kiosk(ctx, 826, 344, 1.0)
draw_coffee_sack(ctx, 790, 405, .72, .8)
draw_coffee_sack(ctx, 813, 405, .72, .55)
# Petani dan petunjuk interaksi.
draw_farmer(ctx, 165, 446, .82, watering=True)
draw_tooltip(ctx, 121, 370)
# Label zona dan UI.
draw_zone_badge(ctx, 203, 320, 1, "KEBUN")
draw_zone_badge(ctx, 518, 352, 2, "RUMAH")
draw_zone_badge(ctx, 856, 316, 4, "JUAL")
draw_ui_demo(ctx, 0, "Juli", 14, "Jember")
surface.write_to_png(str(ROOT / "docs" / "images" / "preview_bagian_c.png"))
print("Preview tersimpan: docs/images/preview_bagian_c.png")
