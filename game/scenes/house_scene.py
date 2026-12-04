"""House Interior Scene: tidur, prakiraan TV, keluar rumah."""
from __future__ import annotations

import cairo

from assets_b.environment import draw_house_interior, draw_bed, draw_table_set, draw_tv
from game.scene_graph import Node
from game.scenes.base import Interaction, PlayerState, Scene


class HouseScene(Scene):
    name = "house"
    title = "Rumah Petani"

    def __init__(self, game) -> None:
        self.game = game
        super().__init__(name="house", title="Rumah Petani",
                         walk_bounds=(40.0, 356.0, 920.0, 470.0),
                         spawn=(868.0, 440.0))

    def build(self) -> None:
        self.root.add(Node(
            "HouseInterior", z=0,
            draw_fn=lambda ctx: draw_house_interior(
                ctx, 960, 540, self._tv_text(), scale=1.0)))
        self.root.add(Node(
            "BedGroup", tx=60, ty=320, z=28, bounds=(0, 0, 190, 100),
            interaction="bed", label="Tidur dan ganti hari",
            draw_fn=lambda ctx: draw_bed(ctx, 0, 0, 190, 100, scale=1.0)))
        self.root.add(Node(
            "TelevisionGroup", tx=620, ty=250, z=28, bounds=(0, 0, 130, 110),
            interaction="tv", label="Lihat prakiraan besok",
            draw_fn=lambda ctx: draw_tv(ctx, 0, 0, 130, 110, screen_text=self._tv_text(), scale=1.0)))
        self.root.add(Node(
            "ExitDoor", tx=840, ty=190, z=28, bounds=(0, 0, 75, 210),
            interaction="exit", label="Keluar ke kebun",
            draw_fn=lambda ctx: None))
        # Karpet dan meja tidak interaktif, tetap punya nama untuk debug.
        self.root.add(Node(
            "Rug", tx=380, ty=432, z=26,
            draw_fn=lambda ctx: None))
        self.root.add(Node(
            "TableChair", tx=400, ty=340, z=27,
            draw_fn=lambda ctx: draw_table_set(ctx, 0, 0, 150, 85, scale=1.0)))

    def _tv_text(self) -> str:
        if self.manager is not None and self.manager.session is not None:
            return self.manager.session.tv_message
        return "PRAKIRAAN"

    def interactions(self, player: PlayerState) -> list[Interaction]:
        return [
            Interaction("bed", "Tidur", (155, 390), 105),
            Interaction("tv", "Lihat TV", (685, 392), 100),
            Interaction("exit", "Keluar", (877, 388), 110),
        ]

    def trigger(self, name: str, player: PlayerState) -> bool:
        session = self.manager.session if self.manager else None
        try:
            if name == "bed":
                self.game.advance_day()
                if session is not None:
                    session.fade_out(0.5)
                    if self.game.state.finished:
                        session.say("Musim selesai. Lihat hasil akhir.", 5.0)
                    else:
                        session.say(
                            f"Selamat pagi. Hari {self.game.state.day}.",
                            4.0)
                return True
            if name == "tv":
                if session is not None:
                    session.say(
                        "Prakiraan besok belum tersedia. Data bulanan tidak "
                        "dipakai sebagai prakiraan harian.", 6.0)
                return True
            if name == "exit":
                self.manager.switch("outdoor", spawn=(362, 474))
                return True
        except ValueError as exc:
            if session is not None:
                session.say(str(exc), 4.0)
            return True
        return False
