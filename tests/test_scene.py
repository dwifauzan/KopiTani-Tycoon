"""Tes Scene Graph, tiga scene, conveyor, animasi, dan Debug F9."""
import io
import struct

import cairo
import pytest

from app import apply_move, handle_click, render_frame, tooltip_at
from game.hud import ui
from art import colors
from game.core.data_loader import RegionMonth
from game.core.formulas import Config
from game.core.logic import Game
from game.scenes.scene_graph import Node
from game.scenes.scene_manager import SceneManager
from game.core.session import Session
from game.hud.renderer import Renderer


@pytest.fixture
def config():
    return Config(
        rain_range=(0, 100, 200, 400), temp_range=(10, 20, 30, 40),
        base_growth=0.5, care_bonus=0.2, dry_base_days=1,
        dry_rain_factor=1, grade_factors={"A": 1, "B": 0.7, "C": 0.4},
        roast_factors={"light": 1, "medium": 1.1, "dark": 0.9},
        water_cost=0, fertilizer_cost=10, starting_balance=100,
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
        png = renderer.render(game, manager, False, "", False,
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
    handle_click(game, (362 - cam) / 3, 442 / 3, False, manager,
                 manager.session)
    assert manager.active_name == "house"
    assert (game.state.balance, game.state.day, len(game.state.plots)) == snapshot


def test_house_sleep_tv_and_exit(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    manager.switch("house")
    day = game.state.day
    manager.player.teleport(102, 440)
    assert manager.interact()                  # 06:00: belum bisa tidur
    assert game.state.day == day and "Belum mengantuk" in \
        manager.session.message
    manager.session.clock = 18 * 60            # senja: boleh tidur
    assert manager.interact()
    assert game.state.day == day + 1
    assert manager.session.clock == 6 * 60
    assert manager.interact()                  # bangun 06:00: tidak bisa spam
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
        game.till(i)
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
    renderer.render(game, manager, False, "", True, session)
    session.debug = False
    renderer.render(game, manager, False, "", False, session)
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
    game.till(0)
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


def test_hotbar_click_selects_item_and_tills(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    manager.player.teleport(44, 474)                  # di depan petak 1
    y = ui.HOTBAR_Y + 5
    assert not handle_click(game, ui.HOTBAR_X + 1, y, False, manager,
                            manager.session)
    assert manager.session.hotbar_slot == 0
    assert tooltip_at(game, ui.HOTBAR_X + 1, y, manager) == "Cangkul"
    manager.interact()
    assert game.state.plots[0].tilled and not game.state.plots[0].variety


def test_render_frame_compatibility(config, records):
    game = make_game(records, config)
    png = render_frame(game)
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
        game.till(i)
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
    handle_click(game, 46 / 3, 404 / 3, False, manager,
                 manager.session)
    assert manager.active_name == "outdoor"
    assert (manager.player.x, manager.player.y) == (627, 474)


def test_camera_follows_player_and_stops_at_world_edges(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    manager.session.warp_lock = 999.0  # uji kamera tanpa memicu gerbang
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


def test_clock_phases_pass_out_and_bed_reset(config, records):
    from game.core import clock
    assert [clock.phase(h * 60) for h in (6, 12, 16, 18, 20, 24, 25)] == [
        "PAGI", "SIANG", "SORE", "SENJA", "MALAM", "TENGAH MALAM",
        "TENGAH MALAM"]
    assert clock.hhmm(25 * 60 + 5) == "01:05"
    assert clock.night(12 * 60) == 0 and clock.night(23 * 60) == 1
    assert clock.sun(12 * 60) and not clock.sun(22 * 60)
    assert clock.moon(23 * 60) and not clock.moon(12 * 60)
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    manager.session.clock = clock.DAY_END - 1
    manager.update(1.0, set())                 # lewat 02:00 -> pingsan
    assert game.state.day == 2 and manager.active_name == "house"
    assert manager.session.clock == clock.DAY_START
    manager.session.clock = 20 * 60
    manager.active.trigger("bed", manager.player)
    assert game.state.day == 3 and manager.session.clock == clock.DAY_START
    manager.session.inventory_open = True      # tas terbuka: jam berhenti
    manager.update(5.0, set())
    assert manager.session.clock == clock.DAY_START


def test_festival_and_boss_dimensions_render_png(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    renderer = Renderer()
    for name in ("festival", "boss"):
        manager.switch(name)
        png = renderer.render(game, manager, False, "", False,
                              manager.session)
        assert png.startswith(b"\x89PNG")
        width, height = struct.unpack(">II", png[16:24])
        assert (width, height) == (960, 540)
        # Progres boss tidak boleh berubah hanya karena dirender.
        assert game.state.boss_stage == 0


def test_boss_seal_meter_and_inventory_panel_render(config, records):
    from game.core.state import Batch

    game = make_game(records, config)
    manager = SceneManager(game, Session())

    def render(scene: str) -> bytes:
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 320, 180)
        ui.draw_ui(cairo.Context(surface), game, manager.session, scene=scene)
        surface.flush()
        return bytes(surface.get_data())

    def meter(image: bytes) -> bytes:
        stride = 320 * 4
        return b"".join(image[y * stride + 132 * 4:y * stride + 253 * 4]
                        for y in range(3, 17))

    initial_state = (game.state.boss_stage, game.state.boss_progress,
                     game.state.boss_defeated, game.state.balance)
    outdoor = render("outdoor")
    boss = render("boss")
    assert meter(outdoor) != meter(boss)
    assert (game.state.boss_stage, game.state.boss_progress,
            game.state.boss_defeated, game.state.balance) == initial_state

    game.boss_input(game.boss_sequence()[0])
    progressed = render("boss")
    assert meter(progressed) != meter(boss)
    assert (game.state.boss_stage, game.state.boss_progress,
            game.state.boss_defeated, game.state.balance) == (
                1, 0, False, initial_state[3])  # kuis benar = segel pecah

    game.state.batches.extend(
        Batch(1.0, {"A": 1, "B": 0, "C": 0}) for _ in range(3))
    manager.session.inventory_open = True
    handle_click(game, ui.BAG_X + 5, ui.BAG_Y + 5, False, manager,
                 manager.session)
    assert manager.session.batch_index == 2
    inventory = render("outdoor")
    assert inventory != outdoor


def test_dimension_gates_warp_and_return(config, records):
    from game.scenes import gates
    game = make_game(records, config)
    manager = SceneManager(game, Session())

    manager.player.teleport(gates.WEST_GATE_X + 2, gates.WARP_Y)
    manager.update(0.05, {"left"})
    assert manager.active_name == "festival"
    manager.active.trigger("festival_return", manager.player)
    assert manager.active_name == "outdoor"
    assert manager.player.x == pytest.approx(gates.WEST_RETURN[0])

    manager.session.warp_lock = 0.0
    manager.player.teleport(gates.EAST_GATE_X - 2, gates.WARP_Y)
    manager.update(0.05, {"right"})
    assert manager.active_name == "boss"
    manager.active.trigger("boss_return", manager.player)
    assert manager.active_name == "outdoor"
    assert manager.player.x == pytest.approx(gates.EAST_RETURN[0])


def test_festival_stall_and_black_market_premium(config, records):
    from game.core.logic import (BLACK_MARKET_SALE_RATE, FESTIVAL_SALE_RATE)
    from game.core.state import PackagedCoffee
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    manager.switch("festival")
    festival = manager.active

    def package(kg: float) -> PackagedCoffee:
        item = PackagedCoffee(kg=kg, grades={"A": 1, "B": 0, "C": 0},
                              roast="medium", price=10_000.0)
        game.state.warehouse.append(item)
        return item

    from game.hud import sales
    session = manager.session
    for name, market, rate in (("festival_stall", "festival",
                                FESTIVAL_SALE_RATE),
                               ("black_market", "black_market",
                                BLACK_MARKET_SALE_RATE)):
        package(1.0)
        before = game.state.balance
        # F membuka menu jual yang sama dengan stand, bukan menjual langsung.
        assert festival.trigger(name, manager.player)
        assert session.sales_open and session.sales_market == market
        assert game.state.balance == before
        assert sales.sell_selected(game, session) == pytest.approx(
            10_000.0 * rate)
        assert not game.state.warehouse and not session.sales_open

    # Tanpa stok: menu tidak terbuka, saldo tetap, pesan ramah.
    before = game.state.balance
    assert festival.trigger("black_market", manager.player)
    assert game.state.balance == before and not session.sales_open
    assert "Gudang kosong" in session.message


def test_festival_coffee_tent_refills_hearts_and_stage_rotates(config,
                                                               records):
    from game.core.logic import COFFEE_CUP_IDR, MAX_HEARTS
    game = make_game(records, config)
    game.state.balance = 10_000.0
    manager = SceneManager(game, Session())
    manager.switch("festival")
    festival, session = manager.active, manager.session

    manager.player.teleport(festival.TENT_X, 474)
    assert manager.active.nearest(manager.player).name == "coffee_tent"
    assert manager.interact()                  # hati penuh: gratis, info saja
    assert game.state.balance == 10_000.0 and "penuh" in session.message
    game.state.hearts = 1
    assert manager.interact()
    assert game.state.hearts == MAX_HEARTS
    assert game.state.balance == 10_000.0 - COFFEE_CUP_IDR

    tips = set()
    for _ in range(3):
        festival.trigger("festival_stage", manager.player)
        tips.add(session.message)
    assert len(tips) == 3                      # tips bergiliran


def test_boss_quiz_and_order_puzzle_reward_once(config, records):
    from game.core.logic import BOSS_REWARD_IDR
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    manager.switch("boss")
    boss = manager.active

    # Kuis salah: soal berganti, segel tetap utuh, penjelasan ditampilkan.
    first = game.boss_challenge()
    boss.trigger(f"rune:{(first.answer[0] + 1) % 3}", manager.player)
    assert game.state.boss_stage == 0 and game.boss_challenge() != first
    assert first.explain in manager.session.message
    # Label brazier menyebut pilihan jawaban soal aktif.
    labels = [t.label for t in boss.interactions(manager.player)
              if t.name.startswith("rune:")]
    assert labels[0].endswith(game.boss_challenge().options[0])

    before = game.state.balance
    for _ in range(2):  # segel 1-2: kuis
        boss.trigger(f"rune:{game.boss_sequence()[0]}", manager.player)
    puzzle = game.boss_challenge()
    assert game.state.boss_stage == 2 and puzzle.kind == "urutan"
    # Teka-teki urutan: setengah benar lalu salah = mulai lagi, soal baru.
    boss.trigger(f"rune:{puzzle.answer[0]}", manager.player)
    assert game.state.boss_progress == 1
    boss.trigger(f"rune:{puzzle.answer[2]}", manager.player)
    assert game.state.boss_progress == 0 and game.boss_challenge() != puzzle
    for rune in game.boss_sequence():
        boss.trigger(f"rune:{rune}", manager.player)
    assert game.state.boss_defeated and game.boss_challenge() is None
    assert game.state.balance == pytest.approx(before + BOSS_REWARD_IDR)
    boss.trigger("rune:0", manager.player)  # hadiah tidak dua kali
    assert game.state.balance == pytest.approx(before + BOSS_REWARD_IDR)


def test_boss_quiz_content_is_well_formed():
    from game.core.boss_quiz import SEALS
    assert len(SEALS) == 3
    for stage, pool in enumerate(SEALS):
        assert len(pool) >= 2  # soal pengganti saat salah
        for c in pool:
            assert len(c.options) == 3 and c.explain
            if c.kind == "urutan":
                assert sorted(c.answer) == [0, 1, 2]
            else:
                assert c.kind == "kuis" and len(c.answer) == 1
                assert 0 <= c.answer[0] <= 2
            assert len(c.prompt) <= 81 and max(map(len, c.options)) <= 18
            assert len(c.explain) <= 80  # muat di toast 3 baris
    assert len({c.prompt for pool in SEALS for c in pool}) == sum(map(len, SEALS))


def test_save_roundtrip_and_menu_navigation(config, records, tmp_path):
    from game.hud import menu
    from game.core import save
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    game.till(0)
    game.plant(0, "Robusta")
    game.advance_day()
    manager.session.clock = 15 * 60
    manager.session.hotbar_slot = 3
    manager.session.hotbar_hidden = True
    game.state.boss_stage = 2
    game.state.boss_progress = 1
    manager.switch("house", (300.0, 440.0))
    path = tmp_path / "save.json"
    save.save(path, game, manager, "dummy")
    loaded, again = save.load(path, records, config, "dummy")
    assert loaded.state == game.state
    assert (loaded.state.boss_stage, loaded.state.boss_progress) == (2, 1)
    assert again.active_name == "house" and again.player.x == 300.0
    assert (again.session.clock, again.session.hotbar_slot) == (900.0, 3)
    assert again.session.hotbar_hidden
    with pytest.raises(ValueError, match="data"):
        save.load(path, records, config, "processed")
    path.write_text("{rusak")
    with pytest.raises(ValueError, match="rusak"):
        save.load(path, records, config, "dummy")
    with pytest.raises(ValueError, match="Belum ada"):
        save.load(tmp_path / "none.json", records, config, "dummy")
    # Tanpa simpanan, tombol LANJUTKAN tidak ditampilkan.
    assert [k for k, _ in menu.main_items(False)] == ["new", "quit"]
    assert [k for k, _ in menu.main_items(True)] == ["new", "continue", "quit"]
    assert menu.move(1, 1, menu.main_items(False)) == 0
    assert menu.item_at(*menu.button_rect(2)[:2]) == 2


def test_pause_menu_items():
    from game.hud import menu
    items = menu.PAUSE_ITEMS
    assert [k for k, _ in items] == ["resume", "menu"]
    assert menu.move(0, 1, items) == 1 and menu.move(1, 1, items) == 0
    assert menu.item_at(*menu.button_rect(1)[:2], items) == 1
    assert menu.item_at(*menu.button_rect(2)[:2], items) is None


def test_tutorial_walks_from_planting_to_selling(config, records):
    from game.hud import tutorial
    game = make_game(records, config)
    manager = SceneManager(game, Session(tutorial_step=0))
    session = manager.session

    def tick():
        manager.update(0.01, set())
        return session.tutorial_step

    assert tick() == 0
    game.till(0)
    assert tick() == 1
    game.plant(0, "Robusta")
    assert tick() == 2
    game.care(0, "water")
    assert tick() == 3                         # tunggu & panen
    while game.state.plots[0].mature_day is None or \
            game.ripeness(0) < config.grade_red_at:
        game.advance_day()
    batch = game.harvest(0)
    assert tick() == 4
    manager.switch("factory")
    assert tick() == 5
    for step in ("sorted", "pulped", "drying"):
        game.process(batch, step)
    assert tick() == 6
    while game.state.day < batch.ready_day:
        game.advance_day()
    game.process(batch, "dried")
    game.process(batch, "roasted", "medium")
    assert tick() == 7
    game.sell(batch)
    assert tick() == -1 and "tutorial selesai" in session.message.lower()
    assert len(tutorial.STEPS) == 8


def test_hud_png_sizes_match_layout():
    """PNG HUD boleh diedit manual, tapi ukurannya harus cocok dengan hit-test."""
    from art.pixel.image import load
    sizes = {"slot": (ui.SLOT, ui.SLOT),
             "slot_selected": (ui.SLOT + 4, ui.SLOT + 4),
             "inventory_panel": (ui.INV_W, ui.INV_H),
             "boss_bar": tuple(ui.BOSS_BAR[2:])}
    for name, size in sizes.items():
        surface = load(f"ui/{name}")
        assert (surface.get_width(), surface.get_height()) == size, name


def test_space_jump_rises_and_lands(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    player, ground = manager.player, manager.player.y

    assert player.jump()
    assert not player.jump()                      # tidak bisa lompat di udara
    manager.update(0.1, set())
    assert player.z > 0 and player.y == ground    # y tetap garis tanah
    assert manager.active.player_node.ty == pytest.approx(ground - player.z)
    for _ in range(20):
        manager.update(0.05, {"right"})           # tetap bisa bergerak di udara
    assert player.z == 0 and player.vz == 0
    assert player.jump()                          # mendarat: bisa lompat lagi


def test_wrong_answers_cost_hearts_and_knock_out_home(config, records):
    from game.scenes.boss_scene import HOME_FRONT
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    manager.switch("boss")
    boss = manager.active

    def wrong():
        boss.trigger(f"rune:{(game.boss_sequence()[0] + 1) % 3}",
                     manager.player)

    wrong()
    assert game.state.hearts == 2 and manager.session.hurt > 0
    wrong()
    assert game.state.hearts == 1 and manager.active_name == "boss"
    wrong()  # hati habis: pulang ke depan rumah, hati pulih
    assert manager.active_name == "outdoor"
    assert (manager.player.x, manager.player.y) == HOME_FRONT
    assert game.state.hearts == 3 and game.state.boss_stage == 0


def test_boss_gate_plays_skippable_intro_cutscene(config, records):
    from game.hud import cutscene
    from game.scenes import gates
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    renderer = Renderer()

    manager.player.teleport(gates.EAST_GATE_X - 2, gates.WARP_Y)
    manager.update(0.05, {"right"})
    session = manager.session
    assert manager.active_name == "boss"
    assert session.cutscene > cutscene.BOSS_INTRO - 0.1
    clock, x = session.clock, manager.player.x
    manager.update(1.5, {"right"})  # petani & jam beku selama cutscene
    assert (manager.player.x, session.clock) == (x, clock)
    assert renderer.render(game, manager, session=session)[:8] == \
        b"\x89PNG\r\n\x1a\n"
    manager.update(cutscene.BOSS_INTRO, set())
    assert session.cutscene == 0
    manager.update(0.1, {"right"})
    assert manager.player.x > x


def test_knockout_lies_down_then_speaks(config, records):
    from game.core.session import KNOCKOUT_LIE
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    manager.switch("boss")
    for _ in range(3):
        manager.active.trigger(
            f"rune:{(game.boss_sequence()[0] + 1) % 3}", manager.player)
    session, renderer = manager.session, Renderer()
    assert manager.active_name == "outdoor" and session.lying()
    x = manager.player.x
    manager.update(1.0, {"right"})            # terbaring: tidak bisa jalan
    assert manager.player.x == x
    lying = renderer.render(game, manager, session=session)
    manager.update(KNOCKOUT_LIE, set())       # bangun, gelembung bicara
    assert not session.lying() and session.knockout > 0
    assert renderer.render(game, manager, session=session) != lying
    manager.update(0.1, {"right"})
    assert manager.player.x > x


def test_tutorial_guide_points_to_next_action(config, records):
    game = make_game(records, config)
    manager = SceneManager(game, Session(tutorial_step=0))
    session = manager.session
    session.hotbar_slot = 3
    manager.update(0.01, set())
    assert session.guide.slot == 0 and "[1]" in session.guide.text
    session.hotbar_slot = 0                        # cangkul terpilih
    manager.update(0.01, set())
    assert session.guide.target == ("outdoor", "plot:0")
    manager.switch("house")                        # di rumah: keluar dulu
    manager.update(0.01, set())
    assert session.guide.target == ("house", "exit")
    renderer = Renderer()
    assert renderer.render(game, manager, session=session)[:4] == b"\x89PNG"
    session.tutorial_step = -1
    manager.update(0.01, set())
    assert session.guide is None


def _grown(game, config):
    """Petak 0 sampai ceri merah (hari panen pertama yang aman)."""
    game.till(0)
    game.plant(0, "Robusta")
    while game.state.plots[0].mature_day is None or \
            game.ripeness(0) < config.grade_red_at:
        game.advance_day()


def test_late_harvest_drops_grade_and_price(config, records):
    from game.core.logic import OVERRIPE_GRACE_DAYS
    on_time, late = make_game(records, config), make_game(records, config)
    for game in (on_time, late):
        _grown(game, config)
    for _ in range(OVERRIPE_GRACE_DAYS + config.ripen_days + 3):
        late.advance_day()
    assert on_time.overripe_days(0) == 0 and late.overripe_days(0) > 0
    from game.hud import hotbar
    assert "kelewat" in hotbar.plot_use(late, 0, None)[1]
    good, bad = on_time.harvest(0), late.harvest(0)
    assert good.grades["A"] == 1 and bad.grades["A"] == 0
    prices = []
    for game, batch in ((on_time, good), (late, bad)):
        for step in ("sorted", "pulped", "drying"):
            game.process(batch, step)
        while game.state.day < batch.ready_day:
            game.advance_day()
        game.process(batch, "dried")
        game.process(batch, "roasted", "medium")
        prices.append(game.package(batch).price)
    assert prices[0] > prices[1] > 0  # mutu menentukan harga


def test_market_demand_drops_per_sale_and_recovers(config, records):
    from game.core.logic import BLACK_MARKET_SALE_RATE
    from game.core.state import PackagedCoffee
    game = make_game(records, config)
    game.state.warehouse.extend(
        PackagedCoffee(1.0, {"A": 1, "B": 0, "C": 0}, "medium", 1000.0)
        for _ in range(3))
    first = game.sell_packaged(rate=BLACK_MARKET_SALE_RATE,
                               market="black_market")
    second = game.sell_packaged(rate=BLACK_MARKET_SALE_RATE,
                                market="black_market")
    assert first == round(1000 * BLACK_MARKET_SALE_RATE) and second < first
    assert game.market_rate("stand") == 1.0  # pembeli lain tidak terpengaruh
    game.advance_day()
    rate = game.market_rate("black_market")          # permintaan saja
    assert 0.7 * 0.7 < rate < 1.0                  # pulih pelan
    for _ in range(10):
        game.advance_day()
    assert game.market_rate("black_market") == 1.0


def test_fertilizer_adds_harvest_weight(config, records):
    plain, fed = make_game(records, config), make_game(records, config)
    for game in (plain, fed):
        game.till(0)
        game.plant(0, "Robusta")
    while plain.state.plots[0].mature_day is None:
        fed.care(0, "fertilize")
        for game in (plain, fed):
            game.advance_day()
    while plain.ripeness(0) < config.grade_red_at:
        for game in (plain, fed):
            game.advance_day()
    assert fed.harvest(0).kg > plain.harvest(0).kg


def test_shift_makes_farmer_run_faster(config, records):
    from game.scenes.base import RUN_SPEED
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    start = manager.player.x
    manager.update(0.2, {"right"})
    walked = manager.player.x - start
    apply_move(manager, {"key": "left shift", "down": True})
    apply_move(manager, {"key": "d", "down": True})
    start = manager.player.x
    manager.update(0.2, manager.session.keys)
    assert manager.player.running
    assert manager.player.x - start == pytest.approx(walked * RUN_SPEED)
    assert Renderer().render(game, manager,
                             session=manager.session)[:4] == b"\x89PNG"
    apply_move(manager, {"key": "left shift", "down": False})
    manager.update(0.2, manager.session.keys)
    assert not manager.player.running


def test_weather_follows_morning_news(config, records):
    from art.objects import weather
    assert weather.rain_strength("hujan", 7 * 60) == 1.0
    assert weather.rain_strength("hujan", 12 * 60) == 0.0
    assert weather.heat_strength("terik", 12 * 60) == 1.0
    assert weather.heat_strength("terik", 7 * 60) == 0.0
    assert weather.rain_strength("biasa", 7 * 60) == 0.0
    game = make_game(records, config)
    manager = SceneManager(game, Session())
    manager.switch("outdoor")
    frames = {}
    for event, minute in (("biasa", 8 * 60), ("hujan", 8 * 60)):
        game.state.event, manager.session.clock = event, minute
        frames[event] = bytes(Renderer().render_surface(
            game, manager, session=manager.session).get_data())
    assert frames["biasa"] != frames["hujan"]
