"""Server: aksi game Bagian A + render Scene Graph Bagian B via WebSocket."""
from __future__ import annotations

import json
import sys
import time
from math import isfinite
from pathlib import Path

from flask import Flask, jsonify, send_from_directory
from flask_sock import Sock

from game.data_loader import load_config, load_records
from game.formulas import Config
from game.logic import Game
from game.renderer import Renderer
from game.scene_manager import SceneManager
from game.session import Session

_RENDERER = Renderer()


def render_frame(game: Game, selected_plot: int | None, show_data: bool,
                 tooltip: str = "", manager: SceneManager | None = None,
                 debug: bool = False,
                 session: Session | None = None) -> bytes:
    if manager is None:
        session = session or Session()
        manager = SceneManager(game, session)
    return _RENDERER.render(game, manager, selected_plot, show_data,
                            tooltip, debug, session)


def _plot_index(x: float) -> int | None:
    if 8 <= x < 278:
        offset = x - 8
        index = int(offset // 30)
        if offset % 30 <= 25 and 0 <= index < 9:
            return index
    return None


def _valid_click(x, y) -> None:
    if (any(isinstance(v, bool) or not isinstance(v, (int, float))
            or not isfinite(v) for v in (x, y))
            or not 0 <= x < 320 or not 0 <= y < 180):
        raise ValueError("koordinat klik harus dalam kanvas 320x180")


def handle_click(game: Game, x: float, y: float,
                 selected_plot: int | None, show_data: bool,
                 manager: SceneManager | None = None,
                 session: Session | None = None) -> tuple[int | None, bool]:
    _valid_click(x, y)

    # Toggle panel data di bar atas.
    if 277 <= x and y < 16:
        return selected_plot, not show_data

    # Pemilih 9 petak (baris atas) dan jalur lama untuk tes/kompatibilitas.
    if 16 <= y < 32 or (manager is None and 128 <= y < 152):
        index = _plot_index(x)
        if index is not None:
            if manager is not None and manager.session is not None:
                manager.session.selected_plot = index
            return index, show_data

    # Bar aksi bawah (tetap kompatibel dengan tata letak lama 320x180).
    if y >= 158:
        if x >= 278 and not game.state.finished:
            game.advance_day()
            if manager is not None:
                manager.session.fade_out(0.35)
                manager.session.say(
                    f"Hari {game.state.day}.", 2.0)
            return selected_plot, show_data
        if selected_plot is not None and x < 114 and not game.state.finished:
            plot = game.state.plots[selected_plot]
            action = int((x - 5) // 37)
            if x < 5 or (x - 5) % 37 >= 34:
                return selected_plot, show_data
            if not plot.variety and action in (0, 1):
                game.plant(selected_plot, ("Robusta", "Arabika")[action])
            elif plot.variety and action == 0:
                game.care(selected_plot, "water")
            elif plot.variety and action == 1:
                game.care(selected_plot, "fertilize")
            elif plot.variety and action == 2:
                game.harvest(selected_plot)
            return selected_plot, show_data
        if game.state.batches and 124 <= x < 238 and not game.state.finished:
            batch = game.state.batches[0]
            if (x - 124) % 38 >= 35:
                return selected_plot, show_data
            if batch.stage == "roasted":
                if x < 159:
                    game.sell(batch)
            elif batch.stage == "dried":
                choice = int((x - 124) // 38)
                if choice < 3:
                    game.process(batch, "roasted",
                                 ("light", "medium", "dark")[choice])
                    if manager is not None:
                        manager.notify_process("roasted")
            elif x < 159:
                next_step = {"harvested": "sorted", "sorted": "pulped",
                             "pulped": "drying", "drying": "dried"}[batch.stage]
                game.process(batch, next_step)
                if manager is not None:
                    manager.notify_process(next_step)
            return selected_plot, show_data
        return selected_plot, show_data

    # Klik dunia (koordinat 320x180 dikali 3).
    if manager is not None:
        manager.click(x * 3, y * 3)
        if manager.session is not None:
            selected_plot = manager.session.selected_plot
    return selected_plot, show_data


def tooltip_at(game: Game, x: float, y: float,
               manager: SceneManager | None = None) -> str:
    _valid_click(x, y)
    if 277 <= x and y < 16:
        return "Klik untuk lihat data dan sumber"
    if 16 <= y < 32 or (manager is None and 128 <= y < 152):
        index = _plot_index(x)
        if index is not None:
            plot = game.state.plots[index]
            return (f"Petak {index + 1}: {plot.variety or 'kosong'}, "
                    f"tahap {plot.stage}")
    if y >= 158:
        if x >= 278:
            return "Majukan satu hari permainan"
        if game.state.batches and 124 <= x < 238:
            return "Aksi batch hasil panen"
        if x < 114:
            return "Aksi petak terpilih"
        return ""
    if manager is not None:
        return manager.hover(x * 3, y * 3)
    return ""


_KEY_MAP = {
    "arrowleft": "left", "a": "left", "left": "left",
    "arrowright": "right", "d": "right", "right": "right",
    "arrowup": "up", "w": "up", "up": "up",
    "arrowdown": "down", "s": "down", "down": "down",
}


def apply_move(manager: SceneManager, command: dict) -> None:
    session = manager.session
    if "key" in command:
        key = str(command["key"]).lower()
        direction = _KEY_MAP.get(key)
        if direction is None:
            return
        if command.get("down", True):
            session.keys.add(direction)
        else:
            session.keys.discard(direction)
        return
    if "keys" in command and isinstance(command["keys"], list):
        session.keys = {_KEY_MAP[str(k).lower()] for k in command["keys"]
                        if str(k).lower() in _KEY_MAP}
        return
    dx = float(command.get("dx", 0))
    dy = float(command.get("dy", 0))
    scene = manager.active
    x0, y0, x1, y1 = scene.walk_bounds
    manager.player.x = max(x0, min(x1, manager.player.x + dx * 18))
    manager.player.y = max(y0, min(y1, manager.player.y + dy * 18))
    if dx:
        manager.player.facing = 1 if dx > 0 else -1
    scene.sync_player(manager.player)


def _state_payload(game: Game, manager: SceneManager) -> dict:
    batch = game.state.batches[0] if game.state.batches else None
    return {
        "type": "state",
        "balance": game.state.balance,
        "day": game.state.day,
        "finished": game.state.finished,
        "batches": len(game.state.batches),
        "batch_stage": batch.stage if batch else None,
        **manager.state(),
    }


def create_app(records, config: Config) -> Flask:
    app = Flask(__name__, static_folder="static")
    sock = Sock(app)

    @app.get("/")
    def index():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/options")
    def options():
        return jsonify([{"region_id": region, "month": month}
                        for region, month in sorted(records)])

    @sock.route("/ws")
    def websocket(ws):
        game = None
        manager: SceneManager | None = None
        selected_plot = None
        show_data = False
        tooltip = ""
        last_tick = time.monotonic()

        while message := ws.receive():
            try:
                command = json.loads(message)
                if not isinstance(command, dict):
                    raise ValueError("perintah harus objek JSON")
                kind = command.get("type")
                if kind == "start":
                    game = Game(records, config, command["region_id"],
                                command["month"])
                    manager = SceneManager(game, Session())
                    selected_plot, show_data = None, False
                    tooltip = ""
                    last_tick = time.monotonic()
                elif game is None or manager is None:
                    raise ValueError("mulai permainan dulu")
                elif kind == "click":
                    selected_plot, show_data = handle_click(
                        game, command["x"], command["y"], selected_plot,
                        show_data, manager, manager.session)
                    tooltip = ""
                elif kind == "hover":
                    tooltip = tooltip_at(game, command["x"], command["y"],
                                         manager)
                elif kind == "move":
                    apply_move(manager, command)
                elif kind == "interact":
                    manager.interact()
                elif kind == "toggle_debug":
                    manager.session.debug = not manager.session.debug
                elif kind == "tick":
                    now = time.monotonic()
                    dt = max(0.0, min(0.25, now - last_tick))
                    last_tick = now
                    manager.update(dt, manager.session.keys)
                else:
                    raise ValueError("perintah tidak dikenal")
                ws.send(json.dumps(_state_payload(game, manager)))
                # Hover dan move cukup memperbarui state; frame berikutnya
                # dikirim oleh tick agar satu frame tidak menumpuk.
                if kind in ("start", "click", "interact", "toggle_debug",
                            "tick"):
                    ws.send(render_frame(
                        game, selected_plot, show_data, tooltip,
                        manager, manager.session.debug, manager.session))
            except (ValueError, KeyError, TypeError, IndexError,
                    json.JSONDecodeError) as exc:
                ws.send(json.dumps({"type": "error", "message": str(exc)}))
    return app


if __name__ == "__main__":
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != "--dummy"):
        raise SystemExit("Penggunaan: python app.py [--dummy]")
    mode = "dummy" if "--dummy" in sys.argv else "processed"
    root = Path(__file__).resolve().parent / "data" / mode
    app = create_app(load_records(root / "regions.json"),
                     load_config(root / "config.json"))
    app.run(debug=False)
