"""Data sintetis hanya untuk tes, bukan parameter permainan produksi."""
import json
import io

import cairo
import pytest

from app import _letterbox, _to_hud, handle_click, render_frame, tooltip_at
from game import ui
from game.scene_manager import SceneManager
from game.session import Session
from game.data_loader import RegionMonth, load_config, load_records
from game.formulas import Config, climate_factor, drying_days, sale_value
from game.logic import Game
from game.ui import draw_ui


@pytest.fixture
def config():
    return Config(
        rain_range=(0, 100, 200, 400), temp_range=(10, 20, 30, 40),
        base_growth=0.5, care_bonus=0.2, dry_base_days=1,
        dry_rain_factor=1, grade_factors={"A": 1, "B": 0.7, "C": 0.4},
        roast_factors={"light": 1, "medium": 1.1, "dark": 0.9},
        water_cost=5, fertilizer_cost=10, starting_balance=100,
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
    game.plant(0, "Robusta")
    game.care(0, "water")
    with pytest.raises(ValueError, match="sudah disiram"):
        game.care(0, "water")
    game.advance_day()
    assert game.state.plots[0].growth == 0.6
    assert game.state.balance == 95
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


def test_region_changes_growth_and_unknown_region_rejected(config, records):
    wet = Game(records, config, "a", 1)
    drier = Game(records, config, "a", 2)
    wet.plant(0, "Robusta")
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
    draw_ui(ctx, game, selected_plot=0, show_data=True, tooltip="Petak kosong")
    game.state.finished = True
    draw_ui(ctx, game, show_data=True)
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

    def click(x, y):
        return handle_click(game, x, y, session.selected_plot, False,
                            manager, session)

    button = [ui.BTN_X + i * ui.BTN_STEP + 1 for i in range(3)]
    assert len(game.state.plots) == 5
    assert click(10, 20) == (0, False)               # chip petak 1
    assert outdoor.plot_next(0)[1] == "Petak 1: pilih bibit"
    click(button[1], 166)                            # ARABIKA
    assert game.state.plots[0].variety == "Arabika"
    assert outdoor.plot_next(0)[1] == "Siram (Rp 5)"
    click(button[0], 166)                            # SIRAM
    click(button[0], 166)                            # mati: sudah disiram
    assert game.state.balance == 95
    assert "sudah disiram" in session.message.lower()
    assert outdoor.plot_next(0)[1] == "Pupuk (Rp 10)"
    while game.state.plots[0].mature_day is None:
        game.advance_day()
    assert outdoor.plot_next(0)[0] == "wait"         # buah masih hijau
    assert ui.plot_word(game, 0) != "MATANG"
    while game.ripeness(0) < config.grade_red_at:
        game.advance_day()
    assert outdoor.plot_next(0)[0] == "harvest"
    assert ui.plot_word(game, 0) == "MATANG"
    click(button[0], 166)                            # PANEN
    batch = game.state.batches[0]
    assert batch.grades["A"] == 1

    assert ui.bar_buttons(game, "outdoor", None) == []   # proses hanya di pabrik
    manager.switch("factory")
    for label in ("SORTIR", "KUPAS", "CUCI"):
        assert ui.bar_buttons(game, "factory", None)[0][0] == label
        click(button[0], 166)
    assert batch.stage == "drying"
    click(button[0], 166)                            # ANGKAT mati: belum kering
    assert batch.stage == "drying" and "jemur sampai" in session.message.lower()
    while game.state.day < batch.ready_day:
        game.advance_day()
    click(button[0], 166)
    click(button[2], 166)                            # DARK
    assert (batch.stage, batch.roast) == ("roasted", "dark")
    manager.switch("outdoor")
    outdoor.trigger("stand", manager.player)
    assert not game.state.batches
    assert game.state.balance > config.starting_balance - 5
    assert render_frame(game, 0, True).startswith(b"\x89PNG")
    assert "Petak 1" in tooltip_at(game, 10, 20, manager)
