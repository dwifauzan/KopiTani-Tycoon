"""Data sintetis hanya untuk tes, bukan parameter permainan produksi."""
import json
import io

import cairo
import pytest

from app import (_letterbox, _to_hud, handle_click, press_number, render_frame,
                 tooltip_at)
from game.hud import hotbar, sales, ui
from game.scenes.scene_manager import SceneManager
from game.core.session import Session
from game.core.data_loader import RegionMonth, load_config, load_records
from game.core.formulas import Config, climate_factor, drying_days, sale_value
from game.core.formulas import sale_value
from game.core.logic import Game
from game.hud.ui import draw_ui


@pytest.fixture
def config():
    return Config(
        rain_range=(0, 100, 200, 400), temp_range=(10, 20, 30, 40),
        base_growth=0.5, care_bonus=0.2, dry_base_days=1,
        dry_rain_factor=1, grade_factors={"A": 1, "B": 0.7, "C": 0.4},
        roast_factors={"light": 1, "medium": 1.1, "dark": 0.9},
        water_cost=0, fertilizer_cost=10, starting_balance=100,
        star_target=120, trees_per_ha=1000, ripen_days=2,
        grade_yellow_at=0.4, grade_red_at=0.8, season_days=10,
    )


@pytest.fixture
def records():
    source = {"climate": "DUMMY", "production": "DUMMY", "price": "DUMMY"}
    return {
        ("a", 1): RegionMonth("a", 1, 150, 25, 10000, 1, 10, source),
        ("a", 2): RegionMonth("a", 2, 300, 25, 10000, 1, 10, source),
    }


def test_data_loader_validates_columns_units_sources_and_duplicates(tmp_path):
    row = dict(region_id="a", month=1, rain_mm=150, temp_c=25,
               production_kg=10000, area_ha=1, price_idr_per_kg=10,
               sources={"climate": "DUMMY", "production": "DUMMY", "price": "DUMMY"})
    path = tmp_path / "data.json"
    for changes, message in [({"area_ha": 0}, "luas"),
                             ({"month": 13}, "bulan"),
                             ({"sources": {}}, "sumber")]:
        path.write_text(json.dumps([{**row, **changes}]))
        with pytest.raises(ValueError, match=message):
            load_records(path)
    path.write_text(json.dumps([row, row]))
    with pytest.raises(ValueError, match="duplikat"):
        load_records(path)
    path.write_text(json.dumps([row]))
    assert load_records(path)[("a", 1)].yield_kg_per_ha == 10000


def test_config_requires_sources_and_all_parameters(config, tmp_path):
    path = tmp_path / "config.json"
    values = {**vars(config), "sources": {"agronomy": "DUMMY", "postharvest": "DUMMY", "economy": "DUMMY"}}
    path.write_text(json.dumps(values))
    assert load_config(path).base_growth == config.base_growth
    del values["base_growth"]
    path.write_text(json.dumps(values))
    with pytest.raises(ValueError, match="parameter hilang"):
        load_config(path)


def test_formulas_are_bounded_and_grade_affects_sale(config):
    assert [climate_factor(v, config.rain_range) for v in (-1, 50, 150, 300, 500)] == [0, 0.5, 1, 0.5, 0]
    assert drying_days(300, config) > drying_days(0, config)
    assert sale_value(10, 10, {"A": 1}, "light", config) > sale_value(10, 10, {"C": 1}, "light", config)
    with pytest.raises(ValueError):
        sale_value(-1, 10, {"A": 1}, "light", config)


def test_one_season_care_harvest_process_sell_and_stars(config, records):
    game = Game(records, config, "a", 1)
    game.till(0)
    game.plant(0, "Robusta")
    game.care(0, "water")
    with pytest.raises(ValueError, match="sudah disiram"):
        game.care(0, "water")
    game.advance_day()
    assert game.state.plots[0].growth == 0.6
    assert game.state.balance == 100  # menyiram gratis
    game.advance_day()
    assert game.state.plots[0].stage == 4
    batch = game.harvest(0, [0, 0.5, 1])
    assert batch.grades == {"A": 1, "B": 1, "C": 1}
    with pytest.raises(ValueError, match="urutan"):
        game.process(batch, "roasted", "light")
    for step in ("sorted", "pulped", "drying"):
        game.process(batch, step)
    with pytest.raises(ValueError, match="belum selesai"):
        game.process(batch, "dried")
    for _ in range(2):
        game.advance_day()
    game.process(batch, "dried")
    game.process(batch, "roasted", "medium")
    assert game.sell(batch) > 0
    while not game.state.finished:
        game.advance_day()
    assert game.stars() == 2
    with pytest.raises(ValueError, match="berakhir"):
        game.plant(1, "Arabika")


def test_roasted_batch_must_be_packaged_before_stand_sale(config, records):
    game = Game(records, config, "a", 1)
    game.till(0)
    game.plant(0, "Robusta")
    while game.state.plots[0].mature_day is None:
        game.advance_day()
    batch = game.harvest(0, [1.0])
    for step in ("sorted", "pulped", "drying"):
        game.process(batch, step)
    while game.state.day < batch.ready_day:
        game.advance_day()
    game.process(batch, "dried")
    game.process(batch, "roasted", "medium")

    manager = SceneManager(game, Session())
    outdoor = manager.scenes["outdoor"]
    before = game.state.balance
    outdoor.trigger("stand", manager.player)
    assert game.state.balance == before and not game.state.warehouse
    assert "kemas" in manager.session.message.lower()

    item = game.package(batch)
    assert not game.state.batches and game.state.warehouse == [item]
    assert item.price == round(sale_value(
        item.kg, game.data.price_idr_per_kg, item.grades, item.roast,
        game.config))
    outdoor.trigger("stand", manager.player)
    assert manager.session.sales_open and game.state.warehouse == [item]
    assert sales.sell_selected(game, manager.session) == item.price
    assert not game.state.warehouse and not manager.session.sales_open
    assert game.state.balance == before + item.price
    assert game.state.sold_kg == item.kg


def test_stand_menu_lets_player_choose_which_package_to_sell(config, records):
    from game.core.state import Batch

    game = Game(records, config, "a", 1)
    game.state.batches.extend([
        Batch(kg=1.0, grades={"A": 1, "B": 0, "C": 0}, stage="roasted",
              roast="light"),
        Batch(kg=2.0, grades={"A": 0, "B": 1, "C": 0}, stage="roasted",
              roast="dark"),
    ])
    for batch in list(game.state.batches):
        game.package(batch)

    manager = SceneManager(game, Session())
    session = manager.session
    manager.player.teleport(876, 474)  # tepat di depan stand
    assert manager.interact()          # Spasi membuka menu
    assert session.sales_open and session.sales_index == 0

    # Menu membekukan jam dan pergerakan petani.
    clock_before, x_before = session.clock, manager.player.x
    manager.update(1.0, {"right"})
    assert session.clock == clock_before and manager.player.x == x_before
    assert render_frame(game, False, "", manager, False,
                        session).startswith(b"\x89PNG")

    # Klik baris kedua memilih kemasan kedua, bukan menjual yang pertama.
    handle_click(game, sales.LIST_X + 4,
                 sales.LIST_Y + sales.ROW_STEP + 4, False, manager, session)
    assert session.sales_index == 1
    assert "jual" in tooltip_at(game, sales.SELL_BTN[0] + 2,
                                sales.SELL_BTN[1] + 2, manager).lower()
    chosen = game.state.warehouse[1]
    before = game.state.balance
    assert sales.sell_selected(game, session) == chosen.price
    assert game.state.balance == before + chosen.price
    assert chosen not in game.state.warehouse
    assert len(game.state.warehouse) == 1 and session.sales_open
    sales.close(session)
    assert not session.sales_open


def test_region_changes_growth_and_unknown_region_rejected(config, records):
    wet = Game(records, config, "a", 1)
    drier = Game(records, config, "a", 2)
    wet.till(0)
    wet.plant(0, "Robusta")
    drier.till(0)
    drier.plant(0, "Robusta")
    wet.advance_day()
    drier.advance_day()
    assert wet.state.plots[0].growth > drier.state.plots[0].growth
    with pytest.raises(ValueError, match="tidak tersedia"):
        wet.select_region("missing", 1)


def test_ui_renders_data_dummy_label_and_end_screen(config, records):
    game = Game(records, config, "a", 1)
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 320, 180)
    ctx = cairo.Context(surface)
    draw_ui(ctx, game, Session(), show_data=True, tooltip="Petak kosong")
    game.state.finished = True
    draw_ui(ctx, game, Session(), show_data=True)
    output = io.BytesIO()
    surface.write_to_png(output)
    assert output.getvalue().startswith(b"\x89PNG")


def test_hotbar_can_be_hidden_and_restored(config, records):
    game = Game(records, config, "a", 1)
    manager = SceneManager(game, Session())
    session = manager.session
    x, y = ui.HOTBAR_TOGGLE[0] + 2, ui.HOTBAR_TOGGLE[1] + 2

    assert not session.hotbar_hidden
    assert "sembunyikan" in tooltip_at(game, x, y, manager).lower()
    handle_click(game, x, y, False, manager, session)
    assert session.hotbar_hidden
    assert "tampilkan" in tooltip_at(game, x, y, manager).lower()

    # Klik di posisi slot tidak memilih apa pun saat toolbar disembunyikan.
    slot_x = ui.HOTBAR_X + 2 * ui.SLOT_STEP + 5
    session.hotbar_slot = 0
    handle_click(game, slot_x, ui.HOTBAR_Y + 5, False, manager, session)
    assert session.hotbar_slot == 0

    handle_click(game, x, y, False, manager, session)
    assert not session.hotbar_hidden
    handle_click(game, slot_x, ui.HOTBAR_Y + 5, False, manager, session)
    assert session.hotbar_slot == 2

    # HUD tetap bisa digambar pada kedua keadaan.
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 320, 180)
    ctx = cairo.Context(surface)
    draw_ui(ctx, game, session)
    session.hotbar_hidden = True
    draw_ui(ctx, game, session)
    output = io.BytesIO()
    surface.write_to_png(output)
    assert output.getvalue().startswith(b"\x89PNG")


def test_window_mouse_mapping_and_canvas_actions(config, records):
    # Jendela 1920x1200 -> area 16:9 1920x1080 dengan pita hitam 60 px.
    box = _letterbox(1920, 1200)
    assert box == (0, 60, 1920, 1080)
    assert _to_hud((0, 60), box) == (0, 0)
    assert _to_hud((1919, 1139), box) == pytest.approx((319.83, 179.83), 0.01)
    assert _to_hud((10, 30), box) is None
    game = Game(records, config, "a", 1)
    manager = SceneManager(game, Session())
    session, outdoor = manager.session, manager.scenes["outdoor"]
    slot = [ui.HOTBAR_X + i * ui.SLOT_STEP + 5 for i in range(7)]
    hy = ui.HOTBAR_Y + 5

    def click(x, y):
        return handle_click(game, x, y, False, manager, session)

    def use(number):                                  # tombol angka + Spasi
        press_number(game, manager, number)
        manager.interact()

    manager.player.teleport(44, 474)                  # di depan petak 1
    assert hotbar.bag(game)[:5] == list(hotbar.TOOLS)
    click(slot[2], hy)                                # bibit Arabika
    assert session.hotbar_slot == 2
    assert outdoor.plot_next(0)[1] == "Cangkul dulu [1]"
    manager.interact()
    assert not game.state.plots[0].variety
    assert "cangkul dulu" in session.message.lower()
    use(1)                                            # cangkul
    assert game.state.plots[0].tilled
    use(3)                                            # tanam Arabika
    assert game.state.plots[0].variety == "Arabika"
    press_number(game, manager, 2)
    assert outdoor.plot_next(0)[1] == "Siram (gratis)"
    manager.interact()
    manager.interact()                                # sudah disiram
    assert game.state.balance == 100                  # menyiram gratis
    assert "sudah disiram" in session.message.lower()
    press_number(game, manager, 5)
    assert outdoor.plot_next(0)[1] == "Pupuk (Rp 10)"
    while game.state.plots[0].mature_day is None:
        game.advance_day()
    assert outdoor.plot_next(0)[0] == "wait"          # buah masih hijau
    while game.ripeness(0) < config.grade_red_at:
        game.advance_day()
    assert outdoor.plot_next(0)[0] == "harvest"       # panen dengan tangan
    manager.interact()
    batch = game.state.batches[0]
    assert batch.grades["A"] == 1
    assert game.state.plots[0].tilled and not game.state.plots[0].variety
    assert hotbar.bag(game)[5] == "batch:0"           # hasil panen di slot 6
    click(slot[5], hy)
    assert "kopi panen" in tooltip_at(game, slot[5], hy, manager).lower()
    click(*ui.BAG_BTN[:2])                            # tas terbuka
    assert session.inventory_open

    assert ui.bar_buttons(game, "outdoor") == []      # proses hanya di pabrik
    manager.switch("factory")
    assert ui.bar_buttons(game, "factory")[0][0] == "SORTIR"
    click(ui._button_x(1, 0) + 2, ui.BTN_Y + 2)       # klik tombol mesin
    for label in ("KUPAS", "CUCI"):
        assert ui.bar_buttons(game, "factory")[0][0] == label
        press_number(game, manager, 1)
    assert batch.stage == "drying"
    press_number(game, manager, 1)                    # ANGKAT mati
    assert batch.stage == "drying" and "jemur sampai" in session.message.lower()
    while game.state.day < batch.ready_day:
        game.advance_day()
    press_number(game, manager, 1)
    press_number(game, manager, 3)                    # DARK
    assert (batch.stage, batch.roast) == ("roasted", "dark")
    press_number(game, manager, 1)                    # KEMAS
    assert not game.state.batches and len(game.state.warehouse) == 1
    manager.switch("outdoor")
    outdoor.trigger("stand", manager.player)
    assert session.sales_open and len(game.state.warehouse) == 1
    assert sales.sell_selected(game, session) is not None
    assert not game.state.warehouse
    assert game.state.balance > config.starting_balance - 5
    assert render_frame(game, True).startswith(b"\x89PNG")


def test_real_processed_data_is_playable():
    """Data asli Lumajang: tanpa label DUMMY, satu musim memberi untung."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "data" / "processed"
    records = load_records(root / "regions.json")
    config = load_config(root / "config.json")
    region, month = sorted(records)[0]
    game = Game(records, config, region, month)
    assert not any("DUMMY" in s.upper() for s in game.data.sources.values())
    for i in range(len(game.state.plots)):
        game.till(i)
        game.plant(i, "Robusta")
    sold = 0
    while not game.state.finished:
        for i, plot in enumerate(game.state.plots):
            if plot.mature_day is not None and game.ripeness(i) >= config.grade_red_at:
                batch = game.harvest(i)
                for step in ("sorted", "pulped", "drying"):
                    game.process(batch, step)
                game.state.plots[i].variety = "Robusta"
        for batch in list(game.state.batches):
            if batch.stage == "drying" and game.state.day >= batch.ready_day:
                game.process(batch, "dried")
                game.process(batch, "roasted", "medium")
                sold += game.sell(batch)
        game.advance_day()
    assert sold > 0 and game.state.balance > config.starting_balance


def test_daily_events_are_deterministic_and_apply(config, records):
    from game.core import daily
    from game.core.state import PackagedCoffee
    game = Game(records, config, "a", 1)
    region, month = game.state.region_id, game.state.month
    assert daily.roll_event(region, month, 1) == "biasa"   # awal tenang
    events = {daily.roll_event(region, month, d) for d in range(3, 60)}
    assert events == set(daily.EVENTS)
    assert daily.roll_event(region, month, 9) == daily.roll_event(
        region, month, 9)

    # Hujan: pohon tertanam langsung tersiram.
    game.till(0)
    game.plant(0, "Robusta")
    game.state.day = next(d for d in range(3, 60)
                          if daily.roll_event(region, month, d) == "hujan")
    game._new_day()
    assert game.state.event == "hujan" and game.state.plots[0].watered

    # Harga naik: semua pembeli x1,2.
    game.state.event = "harga"
    item = PackagedCoffee(1.0, {"A": 1, "B": 0, "C": 0}, "medium", 10_000.0)
    game.state.warehouse.append(item)
    assert game.sell_packaged(item) == 12_000


def test_buyer_order_pays_bonus_once_and_expires(config, records):
    from game.core import daily
    from game.core.state import PackagedCoffee
    game = Game(records, config, "a", 1)
    game.advance_day()
    assert not game.state.order          # belum pernah mengemas: tanpa pesanan
    wanted = PackagedCoffee(1.0, {"A": 2, "B": 0, "C": 0}, "dark", 10_000.0)
    game.state.warehouse.append(wanted)
    game.advance_day()
    order = game.state.order
    assert order and order["due"] == game.state.day + daily.ORDER_DAYS
    game.state.event = "biasa"
    wrong = PackagedCoffee(1.0, {"A": 0, "B": 1, "C": 0},
                           "light" if order["roast"] != "light" else "dark",
                           10_000.0)
    game.state.warehouse.append(wrong)
    assert game.sell_packaged(wrong, market="x") == 10_000  # tidak cocok
    wanted.roast = order["roast"]
    assert game.sell_packaged(wanted) == 15_000           # +50% sekali
    assert game.state.orders_done == 1 and not game.state.order

    game.state.order = {"customer": "X", "why": "", "roast": "dark",
                        "grade_a": False, "due": game.state.day}
    game.advance_day()
    assert game.state.order.get("customer") != "X"        # basi -> diganti
