"""Cover itch.io 630x500 dari scene kebun asli.

Jalankan dari akar repository::

    python tools/cover.py

Hasil: ``docs/images/itch_cover.png``.
"""
from __future__ import annotations

import sys
from pathlib import Path

import cairo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from art.pixel.font import text_px
from tools.preview import DATA, surface_from_png
from game.core.data_loader import load_config, load_records
from game.core.logic import Game
from game.core.session import Session
from game.hud import renderer
from game.scenes.scene_manager import SceneManager

OUT = Path(__file__).resolve().parents[1] / "docs" / "images" / "itch_cover.png"
W, H = 630, 500
CROP_X = 150  # potong 680x540 dari frame 960x540 (rasio itch 1,26)


def main() -> None:
    game = Game(load_records(DATA / "regions.json"),
                load_config(DATA / "config.json"), "contoh-a", 1)
    for index in range(5):
        game.till(index)
        game.plant(index, "Robusta" if index % 2 == 0 else "Arabika")
        game.advance_day()
    while game.ripeness(0) < game.config.grade_red_at:
        game.advance_day()
    session = Session(clock=17 * 60 + 40, hotbar_hidden=True,
                      tutorial_hidden=True, help_visible=False)
    manager = SceneManager(game, session)
    manager.switch("outdoor")
    manager.player.teleport(250, 474)
    renderer.draw_ui = lambda *args, **kwargs: None  # cover tanpa HUD
    manager.active.nearest = lambda player: None     # tanpa label [F]
    frame = surface_from_png(renderer.Renderer().render(
        game, manager, False, "", False, session))

    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(out)
    ctx.scale(W / 680, H / 540)
    ctx.set_source_surface(frame, -CROP_X, 0)
    ctx.get_source().set_filter(cairo.FILTER_NEAREST)
    ctx.paint()
    ctx.identity_matrix()

    # Pita judul gelap di atas agar terbaca di atas langit.
    band = cairo.LinearGradient(0, 0, 0, 150)
    band.add_color_stop_rgba(0, 0.08, 0.04, 0.02, 0.85)
    band.add_color_stop_rgba(1, 0.08, 0.04, 0.02, 0.0)
    ctx.rectangle(0, 0, W, 150)
    ctx.set_source(band)
    ctx.fill()
    shadow = (0.15, 0.07, 0.02)
    text_px(ctx, W / 2, 64, "KOPITANI", (1.0, 0.84, 0.42), 58,
            align="center", shadow=shadow)
    text_px(ctx, W / 2, 104, "TYCOON", (0.95, 0.36, 0.22), 36,
            align="center", shadow=shadow)
    text_px(ctx, W / 2, 134, "Tanam, olah, sangrai, jual kopimu",
            (1, 1, 1), 16, align="center", shadow=shadow, bold=False)
    out.write_to_png(str(OUT))
    print(OUT)


if __name__ == "__main__":
    main()
