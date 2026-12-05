"""Tes Scene Graph, tiga scene, conveyor, animasi, dan Debug F9."""
import io
import struct

import cairo
import pytest

from app import apply_move, handle_click, render_frame, tooltip_at
from docs import colors
from game.data_loader import RegionMonth
from game.formulas import Config
from game.logic import Game
from game.scene_graph import Node
from game.scene_manager import SceneManager
from game.session import Session
from game.renderer import Renderer


@pytest.fixture
def config():
    return Config(
        rain_range=(0, 100, 200, 400), temp_range=(10, 20, 30, 40),
        base_growth=0.5, care_bonus=0.2, dry_base_days=1,
        dry_rain_factor=1, grade_factors={"A": 1, "B": 0.7, "C": 0.4},
        roast_factors={"light": 1, "medium": 1.1, "dark": 0.9},
        water_cost=5, fertilizer_cost=10, starting_balance=100,
        star_target=120, trees_per_ha=1000, ripen_days=2,
        grade_yellow_at=0.4, grade_red_at=0.8, season_days=30,
    )


@pytest.fixture
def records():
    source = {"climate": "DUMMY", "production": "DUMMY", "price": "DUMMY"}
    return {
        ("a", 1): RegionMonth("a", 1, 150, 25, 10000, 1, 10, source),
        ("a", 2): RegionMonth("a", 2, 300, 25, 10000, 1, 10, source),
    }


def make_game(records, config):
    return Game(records, config, "a", 1)


def test_node_parent_child_transform_and_hidden_child():
    parent = Node("parent", tx=10, ty=20)
    child = Node("child", tx=5, ty=5, bounds=(0, 0, 10, 10))
    sibling = Node("sibling", tx=-5, ty=0, bounds=(0, 0, 5, 5))
    parent.add(child)
    parent.add(sibling)
    assert child.world_position() == (15.0, 25.0)
    parent.tx += 10
    assert child.world_position() == (25.0, 25.0)
    assert sibling.world_position() == (15.0, 20.0)
    child.visible = False
    assert parent.hit_test(26, 26) is None
    assert parent.hit_test(16, 21) is sibling
    child.visible = True
    child.rotation = 1.0
    assert sibling.world_position() == (15.0, 20.0)
    assert child.world_position() == (25.0, 25.0)


def test_hit_test_skips_non_interactive_decorations():
    root = Node("root")
    player = Node("player", z=10, tx=50, ty=50, bounds=(-10, -10, 10, 10))
    plot = Node("plot", z=5, tx=50, ty=50, bounds=(-20, -20, 20, 20),
                interaction="plot:0")
    root.add(plot)
    root.add(player)
    assert root.hit_test(50, 50) is player
    assert root.hit_test_interactive(50, 50) is plot


def test_three_scenes_render_png_960x540(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    renderer = Renderer()
    for name in ("outdoor", "house", "factory"):
        manager.switch(name)
        png = renderer.render(game, manager, 0, False, "", False,
                              manager.session)
        assert png.startswith(b"\x89PNG")
        width, height = struct.unpack(">II", png[16:24])
        assert (width, height) == (960, 540)


def test_outdoor_nine_plots_click_and_house_door(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    # Klik pintu rumah -> pindah scene tanpa mengubah state.
    snapshot = (game.state.balance, game.state.day, len(game.state.plots))
    cam = manager.active.camera()  # klik = koordinat layar
    handle_click(game, (362 - cam) / 3, 442 / 3, None, False, manager,
                 manager.session)
    assert manager.active_name == "house"
    assert (game.state.balance, game.state.day, len(game.state.plots)) == snapshot


def test_house_sleep_tv_and_exit(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    manager.switch("house")
    day = game.state.day
    manager.player.teleport(102, 440)
    assert manager.interact()
    assert game.state.day == day + 1
    manager.interact()  # TV karena pemain masih di dekat kasur? paksa trigger
    manager.active.trigger("tv", manager.player)
    assert manager.session.tv_message
    manager.active.trigger("exit", manager.player)
    assert manager.active_name == "outdoor"
    assert manager.player.x == 362


def test_factory_process_animation_and_conveyor(config, records):
    game = make_game(records, config)
    for i in range(5):
        game.plant(i, "Robusta")
    for _ in range(3):
        game.advance_day()
    game.harvest(0)
    batch = game.state.batches[0]
    kg, grades = batch.kg, dict(batch.grades)

    manager = SceneManager(game, Session())
    manager.switch("factory")
    factory = manager.scenes["factory"]

    def run(seconds):
        for _ in range(int(seconds / 0.1)):
            manager.update(0.1, set())

    factory.trigger("sorting", manager.player)
    assert batch.stage == "sorted"
    run(4.2)
    assert factory.process_step is None
    assert factory.conveyor_offset > 0
    assert (batch.kg, batch.grades) == (kg, grades)

    factory.trigger("processing", manager.player)
    assert batch.stage == "pulped"
    assert "pulping" in factory.active_units
    run(4.2)

    factory.trigger("processing", manager.player)
    assert batch.stage == "drying"
    run(4.2)
    assert factory.drying
    while game.state.day < batch.ready_day:
        game.advance_day()
    manager.update(0.1, set())
    assert not factory.drying

    factory.trigger("processing", manager.player)
    assert batch.stage == "dried"
    run(3.2)

    factory.trigger("roasting", manager.player)  # hanya meminta pilihan
    assert batch.stage == "dried"
    factory.roast("dark")
    assert batch.stage == "roasted" and batch.roast == "dark"
    run(6.2)
    assert factory.process_step is None
    assert factory.roast_value == pytest.approx(1.0, abs=0.02)
    assert factory.roast_value != pytest.approx(0.33, abs=0.02)


def test_debug_overlay_and_move_do_not_change_game_state(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    session = manager.session
    renderer = Renderer()
    snapshot = (game.state.balance, game.state.day,
                [(p.variety, p.growth) for p in game.state.plots])
    session.debug = True
    renderer.render(game, manager, None, False, "", True, session)
    session.debug = False
    renderer.render(game, manager, None, False, "", False, session)
    assert (game.state.balance, game.state.day,
            [(p.variety, p.growth) for p in game.state.plots]) == snapshot

    apply_move(manager, {"key": "ArrowRight", "down": True})
    manager.update(0.5, session.keys)
    assert manager.player.x > 120
    apply_move(manager, {"key": "ArrowRight", "down": False})
    assert not session.keys


def test_scene_switch_ten_times_preserves_state(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    game.plant(0, "Arabika")
    game.advance_day()
    snapshot = (game.state.balance, game.state.day,
                [(p.variety, p.stage) for p in game.state.plots],
                list(game.state.batches))
    for i in range(10):
        manager.switch(("house", "factory", "outdoor")[i % 3])
    assert (game.state.balance, game.state.day,
            [(p.variety, p.stage) for p in game.state.plots],
            list(game.state.batches)) == snapshot


def test_hud_click_with_manager_still_plants(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    selected, show = handle_click(game, 10, 166, 0, False, manager,
                                  manager.session)
    assert selected == 0 and not show
    assert game.state.plots[0].variety == "Robusta"
    assert "Petak 1" in tooltip_at(game, 10, 20, manager)


def test_render_frame_compatibility(config, records):
    game = make_game(records, config)
    png = render_frame(game, None, False)
    assert png.startswith(b"\x89PNG")


def test_outdoor_garden_matches_prd_grid(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    outdoor = manager.scenes["outdoor"]
    plots = {node.name: node for node in outdoor.nodes()
             if node.name.startswith("Plot[")}
    assert len(plots) == 5
    # Layout 1x5: 5 petak satu baris Y sejajar dengan kuning/handle pintu (Y=442)
    assert plots["Plot[0]"].world_position() == (20.0, 442.0)
    assert plots["Plot[1]"].world_position() == (78.0, 442.0)
    assert plots["Plot[2]"].world_position() == (136.0, 442.0)
    assert plots["Plot[3]"].world_position() == (194.0, 442.0)
    assert plots["Plot[4]"].world_position() == (252.0, 442.0)


def test_factory_hierarchy_contains_machine_parts(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    manager.switch("factory")
    factory = manager.scenes["factory"]
    names = {node.name for node in factory.nodes()}
    required = {
        "ConveyorGroup", "Frame", "Legs", "InputArea", "OutputArea",
        "Belt", "LeftRoller", "RightRoller", "Items",
        "SortingMachine", "SieveAssembly", "Sieve", "CherriesOnSieve",
        "PeelingDryingStation", "PulpingUnit", "PulperDrum",
        "FermentWashUnit", "WaterSurface", "DryingUnit", "Fan", "AirFlow",
        "HullingUnit", "HullerDrum", "RoastingMachine", "RoastChamber",
        "Drum", "Beans", "HeatSource", "Chimney", "Smoke", "OutletDoor",
        "CoolingTray", "CoolingFan", "PackagingGroup", "Packages",
        "StorageGroup", "StoredProducts", "ReceivingArea",
    }
    assert required <= names
    assert factory.items_node.parent.name == "ConveyorGroup"
    assert factory.drum_node.parent.name == "DrumShaft"
    assert factory.beans_node.parent.name == "Drum"


def test_conveyor_moves_thirty_pixels_per_half_second(config, records):
    game = make_game(records, config)
    for i in range(5):
        game.plant(i, "Robusta")
    for _ in range(3):
        game.advance_day()
    game.harvest(0)
    manager = SceneManager(game, Session())
    manager.switch("factory")
    factory = manager.scenes["factory"]
    start_offset = factory.conveyor_offset
    start_item = factory.item_x
    factory.trigger("sorting", manager.player)
    manager.update(0.5, set())
    assert factory.conveyor_offset - start_offset == pytest.approx(30.0)
    assert factory.item_x - start_item == pytest.approx(10.0)
    assert factory.process_step == "sorted"


def test_factory_exit_zone_click_returns_outdoor(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    manager.switch("factory")
    handle_click(game, 46 / 3, 404 / 3, None, False, manager,
                 manager.session)
    assert manager.active_name == "outdoor"
    assert (manager.player.x, manager.player.y) == (627, 474)


def test_camera_follows_player_and_stops_at_world_edges(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    outdoor = manager.active
    x0, x1 = outdoor.world_x
    manager.player.teleport(700, 474)
    assert outdoor.camera() == 700 - 480          # terkunci ke pemain
    for _ in range(200):                           # jalan jauh ke kanan
        manager.update(0.1, {"right"})
    assert manager.player.x == x1 - 24             # berhenti di batas
    assert outdoor.camera() == x1 - 960            # kamera tidak lewat
    for _ in range(400):
        manager.update(0.1, {"left"})
    assert outdoor.camera() == x0
    # Culling: rumah (x 290..430) tidak digambar saat kamera di ujung kiri.
    drawn = []
    house = next(n for n in outdoor.root.children if n.name == "HouseGroup")
    house.draw_self = lambda ctx: drawn.append(1)
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 960, 540)
    outdoor.render(cairo.Context(surface))
    assert not drawn
    manager.player.teleport(360, 474)
    outdoor.render(cairo.Context(surface))
    assert drawn
