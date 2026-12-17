import io

import cairo

from app import render_frame
from art import colors as C
from game.core.data_loader import RegionMonth
from game.core.formulas import Config
from game.core.logic import Game
from art.pixel import P, Sprite, text


def _pixel(surface, x, y):
    data = surface.get_data()
    i = y * surface.get_stride() + x * 4
    return bytes(data[i:i + 4])


def test_sprite_outline_and_draw_scale():
    s = Sprite(4, 4)
    s.set(1, 1, C.PX_GRASS)
    s.outline()
    assert s.get(0, 1) == C.PX_OUTLINE and s.get(1, 0) == C.PX_OUTLINE
    assert s.get(0, 0) is None  # outline 4-tetangga, sudut tetap kosong
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8)
    ctx = cairo.Context(surface)
    ctx.set_antialias(cairo.ANTIALIAS_NONE)
    s.draw(ctx, 0, 0)
    surface.flush()
    # Satu piksel logis = blok P x P warna sama.
    assert P == 2
    assert _pixel(surface, 2, 2) == _pixel(surface, 3, 3) != _pixel(surface, 0, 0)


def test_font_is_antialiased_and_readable():
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 40, 24)
    ctx = cairo.Context(surface)
    text(ctx, 2, 20, "KOPI", (1, 1, 1), px=2)
    surface.flush()
    alphas = {surface.get_data()[i + 3]
              for i in range(0, surface.get_stride() * surface.get_height(), 4)}
    assert 0 in alphas and 255 in alphas
    assert any(0 < alpha < 255 for alpha in alphas)
    assert sum(alpha > 0 for alpha in alphas) > 40


def test_web_text_path_matches_cairo_layout(monkeypatch):
    # Versi web (Cairo tanpa FreeType) menggambar teks lewat pygame.font.
    from art.pixel import font
    from art.pixel import text_width
    desktop = text_width("PABRIK KOPI", 2)
    monkeypatch.setattr(font, "WEB_TEXT", True)
    assert abs(text_width("PABRIK KOPI", 2) - desktop) < desktop * 0.25
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 40, 24)
    ctx = cairo.Context(surface)
    text(ctx, 2, 20, "KOPI", (1, 1, 1), px=2, shadow=(0, 0, 0))
    text(ctx, 2, 20, "", (1, 1, 1), px=2)  # string kosong aman
    surface.flush()
    data = surface.get_data()
    alphas = [data[i + 3] for i in range(0, len(data), 4)]
    assert sum(a > 0 for a in alphas) > 40
    assert any(0 < a < 255 for a in alphas)  # tetap anti-alias


def test_world_is_rendered_on_2x2_pixel_grid(monkeypatch):
    # Teks dunia sengaja lapisan tajam resolusi penuh; yang diuji seni dunianya.
    from art.pixel import font
    monkeypatch.setattr(font, "flush", lambda *a, **k: font.cancel())
    config = Config(
        rain_range=(0, 100, 200, 400), temp_range=(10, 20, 30, 40),
        base_growth=0.5, care_bonus=0.2, dry_base_days=1,
        dry_rain_factor=1, grade_factors={"A": 1, "B": 0.7, "C": 0.4},
        roast_factors={"light": 1, "medium": 1.1, "dark": 0.9},
        water_cost=0, fertilizer_cost=10, starting_balance=100,
        star_target=120, trees_per_ha=1000, ripen_days=2,
        grade_yellow_at=0.4, grade_red_at=0.8, season_days=30)
    source = {"climate": "DUMMY", "production": "DUMMY", "price": "DUMMY"}
    game = Game({("a", 1): RegionMonth("a", 1, 150, 25, 10000, 1, 10,
                                       source)}, config, "a", 1)
    surface = cairo.ImageSurface.create_from_png(
        io.BytesIO(render_frame(game)))
    for y in range(200, 450, 2):  # di atas nampan hotbar (HUD y 152)
        for x in range(0, 960, 2):
            a = _pixel(surface, x, y)
            assert a == _pixel(surface, x + 1, y) == _pixel(surface, x, y + 1)


def test_png_assets_match_manifest():
    from art.pixel.image import ROOT, load, manifest
    from tools.bake_png import ASSETS
    assert set(manifest()) == set(ASSETS)
    assert {p.stem for p in ROOT.glob("*.png")} == set(ASSETS)
    for name, (x0, y0) in manifest().items():
        assert x0 % P == 0 and y0 % P == 0  # tetap di grid piksel
        assert load(name).get_width() > 0
