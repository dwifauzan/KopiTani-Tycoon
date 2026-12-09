"""Membuat preview tiga scene + Debug F9 untuk Bagian B.

Jalankan dari akar repository::

    python tools/preview.py

Hasil: ``docs/images/preview.png`` (1920x1710, enam panel 960x540).
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import cairo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from art.objects import common as D
from art import colors as C
from game.core.data_loader import load_config, load_records
from game.core.logic import Game
from game.hud.renderer import Renderer
from game.scenes.scene_manager import SceneManager
from game.core.session import Session


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "dummy"


def scene_png(renderer: Renderer, game: Game, manager: SceneManager,
              session: Session, name: str, debug: bool = False) -> bytes:
    manager.switch(name)
    return renderer.render(game, manager, False, "", debug, session)


def surface_from_png(data: bytes) -> cairo.ImageSurface:
    return cairo.ImageSurface.create_from_png(io.BytesIO(data))


def main() -> None:
    records = load_records(DATA / "regions.json")
    config = load_config(DATA / "config.json")
    game = Game(records, config, "contoh-a", 1)
    session = Session()
    manager = SceneManager(game, session)
    renderer = Renderer()

    # Isi kebun supaya preview menunjukkan beberapa tahap pertumbuhan.
    for index, days in ((0, 0), (1, 4), (2, 2), (3, 0)):
        game.till(index)
        game.plant(index, "Robusta" if index % 2 == 0 else "Arabika")
        for _ in range(days):
            game.advance_day()
    while game.ripeness(1) < game.config.grade_red_at:
        game.advance_day()
    game.care(2, "water")
    game.care(2, "fertilize")
    game.harvest(0)
    session.hotbar_slot = 4
    manager.player.teleport(160, 474)
    session.say("Petak 3 dipupuk. Tumbuh lebih cepat hari ini.", 4.0)

    outdoor = scene_png(renderer, game, manager, session, "outdoor")
    house = scene_png(renderer, game, manager, session, "house")

    manager.switch("factory")
    factory_scene = manager.scenes["factory"]
    factory_scene.trigger("sorting", manager.player)
    factory_scene.update_animations(0.9)
    factory = renderer.render(game, manager, False, "", False, session)
    debug = renderer.render(game, manager, False, "", True, session)

    # Dua dimensi di balik gerbang kiri/kanan.
    manager.switch("festival")
    manager.player.teleport(760, 474)
    festival = renderer.render(game, manager, False, "", False, session)
    manager.switch("boss")
    manager.player.teleport(650, 474)
    boss = renderer.render(game, manager, False, "", False, session)

    panels = [
        (surface_from_png(outdoor),
         "1. Outdoor - kebun 1x5, rumah, pabrik, stand"),
        (surface_from_png(house),
         "2. Interior rumah - tidur, TV, pintu keluar"),
        (surface_from_png(factory),
         "3. Interior pabrik - conveyor dan tiga kelompok mesin"),
        (surface_from_png(festival),
         "4. Dimensi festival - stan x1,25, panggung, pasar gelap x1,6"),
        (surface_from_png(boss),
         "5. Dimensi Sang Penguasa - kuis kopi, segel, hati"),
        (surface_from_png(debug),
         "6. Debug F9 - bounding box, pohon scene, FPS"),
    ]

    cell_w, cell_h, caption = 960, 540, 30
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32,
                                 cell_w * 2, (cell_h + caption) * 3)
    ctx = cairo.Context(surface)
    ctx.set_source_rgb(0.10, 0.08, 0.06)
    ctx.paint()
    for index, (source, label) in enumerate(panels):
        column, row = index % 2, index // 2
        x, y = column * cell_w, row * (cell_h + caption)
        D.rect(ctx, x, y, cell_w, caption, (0.14, 0.11, 0.08))
        D.text(ctx, x + 14, y + 21, label, 15, C.UI_GOLD, True)
        ctx.set_source_surface(source, x, y + caption)
        ctx.paint()
        D.rgb(ctx, C.UI_GOLD, 0.75)
        ctx.set_line_width(2.0)
        ctx.rectangle(x + 1, y + 1, cell_w - 2, cell_h + caption - 2)
        ctx.stroke()

    output = ROOT / "docs" / "images" / "preview.png"
    surface.write_to_png(output)
    print(f"Preview tersimpan: {output}")


if __name__ == "__main__":
    main()
