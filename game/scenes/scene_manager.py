"""Scene Manager Bagian B: scene aktif, perpindahan, dan update animasi."""
from __future__ import annotations

from typing import Optional

from game.core import clock
from game.hud import tutorial
from game.scenes.base import PlayerState
from game.scenes.boss_scene import BossScene
from game.scenes.factory_scene import FactoryScene
from game.scenes.festival_scene import FestivalScene
from game.scenes.house_scene import HouseScene
from game.scenes.outdoor_scene import OutdoorScene
from game.core.session import Session


class SceneManager:
    def __init__(self, game, session: Optional[Session] = None) -> None:
        self.game = game
        self.session = session or Session()
        self.player = PlayerState()
        self.scenes = {
            "outdoor": OutdoorScene(game),
            "house": HouseScene(game),
            "factory": FactoryScene(game),
            "festival": FestivalScene(game),
            "boss": BossScene(game),
        }
        for scene in self.scenes.values():
            scene.manager = self
        self.active_name = "outdoor"
        self.scenes["outdoor"].on_enter(self.player)
        self.scenes["outdoor"].sync_player(self.player)

    @property
    def active(self):
        return self.scenes[self.active_name]

    def switch(self, name: str, spawn: tuple[float, float] | None = None) -> None:
        if name not in self.scenes:
            raise ValueError(f"scene tidak dikenal: {name}")
        self.session.sales_open = False
        self.active_name = name
        scene = self.active
        if spawn is None:
            scene.on_enter(self.player)
        else:
            self.player.teleport(*spawn)
        scene.sync_player(self.player)
        self.session.say(scene.title, 2.0)

    def update(self, dt: float, keys: set[str]) -> None:
        self._tick_clock(dt)
        if (self.session.sales_open or self.session.cutscene > 0
                or self.session.lying()):
            keys = set()  # menu jual / cutscene / pingsan: petani berhenti
        for name, scene in self.scenes.items():
            if name == self.active_name:
                scene.update(dt, self.player, keys)
            else:
                scene.time += dt
                scene.update_animations(dt)
        tutorial.advance(self.game, self)
        self.session.guide = tutorial.guide(self.game, self)
        session, balance = self.session, self.game.state.balance
        if session.balance_seen is not None and balance != session.balance_seen:
            session.balance_delta = balance - session.balance_seen
            session.balance_timer = 2.5
        session.balance_seen = balance
        self.session.tick(dt)

    def _tick_clock(self, dt: float) -> None:
        """Jam berjalan kecuali tas terbuka / musim selesai; pukul 02:00
        petani pingsan dan bangun di rumah pagi berikutnya."""
        session = self.session
        if (session.inventory_open or session.sales_open
                or session.cutscene > 0 or self.game.state.finished):
            return
        session.clock += dt / clock.SECONDS_PER_MINUTE
        if session.clock >= clock.DAY_END:
            self.game.advance_day()
            session.clock = clock.DAY_START
            session.fade_out(0.8)
            self.switch("house")
            session.say("Kamu pingsan kelelahan pukul 02:00. Lain kali tidur "
                        f"di kasur. Hari {self.game.state.day}. "
                        f"{self.game.morning_news()}", 8.0)

    def interact(self) -> bool:
        target = self.active.nearest(self.player)
        if target is None:
            self.session.say("Tidak ada objek dalam jangkauan.", 2.5)
            return False
        return self.active.trigger(target.name, self.player)

    def click(self, sx: float, sy: float) -> bool:
        """Klik di koordinat layar 960x540 (kamera ditambahkan di sini)."""
        return self.active.click(sx + self.active.camera(), sy, self.player)

    def hover(self, sx: float, sy: float) -> str:
        return self.active.hover(sx + self.active.camera(), sy)

    def notify_process(self, step: str) -> None:
        factory = self.scenes.get("factory")
        if factory is not None:
            factory.notify_process(step)

    def state(self) -> dict:
        return {
            "scene": self.active_name,
            "scene_title": self.active.title,
            "player": {"x": round(self.player.x, 1),
                       "y": round(self.player.y, 1)},
            "message": self.session.message,
            "debug": self.session.debug,
            "fps": round(self.session.fps, 1),
        }
