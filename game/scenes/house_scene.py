"""House Interior Scene: tidur, prakiraan TV, keluar rumah."""
from __future__ import annotations

import cairo

from art.objects.environment import (FLOOR_Y, draw_bed, draw_door,
                                  draw_house_interior, draw_table_set,
                                  draw_tv)
from game.core import clock
from game.scenes.scene_graph import Node
from game.scenes.base import Interaction, PlayerState, Scene


class HouseScene(Scene):
    name = "house"
    title = "Rumah Petani"

    def __init__(self, game) -> None:
        self.game = game
        super().__init__(name="house", title="Rumah Petani",
                         walk_bounds=(40.0, FLOOR_Y, 920.0, FLOOR_Y),
                         spawn=(878.0, FLOOR_Y),
                         daylight=0.45)  # lampu ruang menyala malam

    def build(self) -> None:
        # Semua perabot berdiri di lantai FLOOR_Y, skala sama dengan petani.
        self.root.add(Node(
            "HouseInterior", z=0,
            draw_fn=lambda ctx: draw_house_interior(
                ctx, 960, 540, self._tv_text(), scale=1.0)))
        self.root.add(Node(
            "BedGroup", tx=60, ty=FLOOR_Y - 32, z=28, bounds=(0, 0, 84, 32),
            interaction="bed", label="Tidur dan ganti hari",
            draw_fn=lambda ctx: draw_bed(ctx, 0, 0)))
        self.root.add(Node(
            "TelevisionGroup", tx=640, ty=FLOOR_Y - 48, z=28,
            bounds=(0, 0, 52, 48), interaction="tv",
            label="Lihat prakiraan besok",
            draw_fn=lambda ctx: draw_tv(ctx, 0, 0)))
        self.root.add(Node(
            "ExitDoor", tx=860, ty=FLOOR_Y - 60, z=28, bounds=(0, 0, 36, 60),
            interaction="exit", label="Keluar ke kebun",
            draw_fn=lambda ctx: draw_door(ctx, 0, 0)))
        # Keset dan meja tidak interaktif, tetap punya nama untuk debug.
        self.root.add(Node(
            "Rug", tx=846, ty=FLOOR_Y - 4, z=26, draw_fn=lambda ctx: None))
        self.root.add(Node(
            "TableChair", tx=400, ty=FLOOR_Y - 30, z=27,
            draw_fn=lambda ctx: draw_table_set(ctx, 0, 0)))

    def _tv_text(self) -> str:
        if self.manager is not None and self.manager.session is not None:
            return self.manager.session.tv_message
        return "PRAKIRAAN"

    def _sleepy(self) -> bool:
        session = self.manager.session if self.manager else None
        return session is None or session.clock >= clock.BEDTIME

    def interactions(self, player: PlayerState) -> list[Interaction]:
        return [
            Interaction("bed", "Tidur" if self._sleepy()
                        else f"Tidur (mulai {clock.hhmm(clock.BEDTIME)})",
                        (102, FLOOR_Y), 60),
            Interaction("tv", "Lihat TV", (666, FLOOR_Y), 50),
            Interaction("exit", "Keluar", (878, FLOOR_Y), 50),
        ]

    def trigger(self, name: str, player: PlayerState) -> bool:
        session = self.manager.session if self.manager else None
        try:
            if name == "bed":
                if not self._sleepy():
                    # Tidur hanya sekali sehari, mulai senja: kasur tidak
                    # bisa dipakai untuk melompati hari berulang-ulang.
                    if session is not None:
                        session.say(
                            "Belum mengantuk. Tidur bisa mulai pukul "
                            f"{clock.hhmm(clock.BEDTIME)} (sekarang "
                            f"{clock.hhmm(session.clock)}).", 4.0)
                    return True
                self.game.advance_day()
                if session is not None:
                    session.clock = clock.DAY_START  # bangun pukul 06:00
                    session.fade_out(0.5)
                    if self.game.state.finished:
                        session.say("Musim selesai. Lihat hasil akhir.", 5.0)
                    else:
                        session.say(
                            f"Selamat pagi, hari {self.game.state.day}. "
                            f"{self.game.morning_news()}", 8.0)
                return True
            if name == "tv":
                if session is not None:
                    session.say(self.game.morning_news(order=True), 8.0)
                return True
            if name == "exit":
                self.manager.switch("outdoor", spawn=(362, 474))
                return True
        except ValueError as exc:
            if session is not None:
                session.say(str(exc), 4.0)
            return True
        return False
