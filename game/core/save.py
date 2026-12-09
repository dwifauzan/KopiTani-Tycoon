"""Simpan & lanjutkan permainan (JSON). Ditulis atomik agar tidak rusak."""
from __future__ import annotations

import dataclasses
import json
import os
from pathlib import Path

from game.core.logic import Game
from game.scenes.scene_manager import SceneManager
from game.core.session import Session
from game.core.state import Batch, GameState, PackagedCoffee, Plot

VERSION = 1
DEFAULT_PATH = Path.home() / ".kopitani_tycoon" / "save.json"


def save(path: Path, game: Game, manager: SceneManager, data_name: str) -> None:
    session = manager.session
    raw = {
        "version": VERSION, "data": data_name,
        "state": dataclasses.asdict(game.state),
        "session": {"clock": session.clock, "hotbar_slot": session.hotbar_slot,
                    "hotbar_hidden": session.hotbar_hidden,
                    "batch_index": session.batch_index,
                    "tutorial_step": session.tutorial_step},
        "scene": manager.active_name, "player_x": manager.player.x,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(raw, indent=1), encoding="utf-8")
    os.replace(tmp, path)  # ganti sekaligus: tidak ada save setengah jadi


def load(path: Path, records, config,
         data_name: str) -> tuple[Game, SceneManager]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError("Belum ada simpanan.") from None
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Simpanan rusak: {exc}") from exc
    try:
        if raw["version"] != VERSION:
            raise ValueError("versi simpanan tidak dikenal")
        if raw["data"] != data_name:
            raise ValueError(f"simpanan memakai data {raw['data']}")
        state = dict(raw["state"])
        plots = [Plot(**p) for p in state.pop("plots")]
        batches = [Batch(**b) for b in state.pop("batches")]
        warehouse = [PackagedCoffee(**w) for w in state.pop("warehouse", [])]
        game = Game(records, config, state["region_id"], state["month"])
        if len(plots) != len(game.state.plots):
            raise ValueError("jumlah petak tidak cocok")
        game.state = GameState(**state, plots=plots, batches=batches,
                               warehouse=warehouse)
        values = raw["session"]
        session = Session(clock=float(values["clock"]),
                          hotbar_slot=int(values["hotbar_slot"]),
                          hotbar_hidden=bool(values.get("hotbar_hidden",
                                                        False)),
                          batch_index=int(values["batch_index"]),
                          tutorial_step=int(values.get("tutorial_step", -1)))
        manager = SceneManager(game, session)
        scene = raw["scene"]
        if scene not in manager.scenes:
            raise ValueError(f"scene tidak dikenal: {scene}")
        manager.switch(scene, (float(raw["player_x"]),
                               manager.scenes[scene].spawn[1]))
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Simpanan tidak bisa dipakai: {exc}") from exc
    session.say(f"Permainan dilanjutkan. Hari {game.state.day}.", 4.0)
    return game, manager
