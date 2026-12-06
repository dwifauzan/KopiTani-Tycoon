"""Dimensi festival & pasar gelap di balik gerbang kiri kebun.

Festival menjual kemasan dengan harga ramah (x1,5), sedangkan pasar gelap
berani membayar x2,5. Keduanya memakai ``Game.sell_packaged`` sehingga stok
gudang dan statistik penjualan tetap sinkron dengan stand biasa.
"""
from __future__ import annotations

import cairo

from assets_b import common as D
from assets_b.dimensions import (draw_black_market, draw_dimension_gate,
                                 draw_festival_backdrop, draw_festival_crowd,
                                 draw_festival_stage, draw_festival_tent,
                                 draw_lantern_line)
from assets_c.assets import GROUND_Y
from docs import colors as C
from game.hotbar import rupiah
from game.logic import BLACK_MARKET_SALE_RATE, FESTIVAL_SALE_RATE
from game.scene_graph import Node
from game.scenes.base import Interaction, PlayerState, Scene
from game.scenes.gates import WEST_RETURN


class FestivalScene(Scene):
    name = "festival"
    title = "Dimensi Festival"

    RETURN_X = 84.0
    STALL_X = 330.0
    TENT_X = 620.0
    STAGE_X = 910.0
    MARKET_X = 1210.0
    WORLD_W = 1440.0

    def __init__(self, game) -> None:
        self.game = game
        super().__init__(
            name="festival", title="Dimensi Festival",
            walk_bounds=(50.0, 474.0, self.WORLD_W - 50.0, 474.0),
            spawn=(150.0, 474.0), foot_offset=GROUND_Y - 474.0,
            world_x=(0.0, self.WORLD_W), daylight=0.0)

    def build(self) -> None:
        self.root.add(Node(
            "FestivalBackdrop", z=0,
            draw_fn=lambda ctx: draw_festival_backdrop(
                ctx, self.WORLD_W, GROUND_Y, self.time)))
        self.root.add(Node(
            "LanternLine[0]", z=12,
            draw_fn=lambda ctx: draw_lantern_line(
                ctx, 30, self.WORLD_W - 30, 126, self.time)))
        self.root.add(Node(
            "LanternLine[1]", z=12,
            draw_fn=lambda ctx: draw_lantern_line(
                ctx, 90, self.WORLD_W - 90, 188, self.time, 74)))

        stall = Node(
            "FestivalStall", z=22, tx=self.STALL_X, ty=GROUND_Y,
            bounds=(-62, -132, 62, 0), interaction="festival_stall",
            label="Stan festival",
            draw_fn=lambda ctx: draw_festival_tent(
                ctx, 0, 0, C.PX_FEST_RED, C.PX_FEST_CREAM, "STAN KOPI",
                self.time))
        self.root.add(stall)

        tent = Node(
            "CoffeeTent", z=21, tx=self.TENT_X, ty=GROUND_Y,
            bounds=(-62, -132, 62, 0),
            draw_fn=lambda ctx: draw_festival_tent(
                ctx, 0, 0, C.PX_FEST_TEAL, C.PX_FEST_CREAM, "TENDA KOPI",
                self.time))
        self.root.add(tent)

        stage = Node(
            "FestivalStage", z=23, tx=self.STAGE_X, ty=GROUND_Y,
            bounds=(-96, -120, 96, 0), interaction="festival_stage",
            label="Panggung festival",
            draw_fn=lambda ctx: draw_festival_stage(ctx, 0, 0, self.time))
        self.root.add(stage)

        market = Node(
            "BlackMarket", z=24, tx=self.MARKET_X, ty=GROUND_Y,
            bounds=(-76, -138, 76, 0), interaction="black_market",
            label="Pasar gelap",
            draw_fn=lambda ctx: draw_black_market(ctx, 0, 0, self.time))
        self.root.add(market)

        for i, (x, count) in enumerate(((240, 4), (500, 5), (760, 4),
                                        (1060, 5), (1340, 3))):
            self.root.add(Node(
                f"FestivalCrowd[{i}]", z=26, kind="animated",
                draw_fn=lambda ctx, x=x, count=count, i=i:
                draw_festival_crowd(ctx, x, GROUND_Y, self.time, i, count)))

        self.root.add(Node(
            "FestivalReturn", z=27, tx=self.RETURN_X, ty=GROUND_Y,
            bounds=(-42, -120, 42, 0), interaction="festival_return",
            label="Kembali ke kebun",
            draw_fn=lambda ctx: draw_dimension_gate(
                ctx, 0, 0, "KEBUN", C.PX_FEST_GOLD, self.time)))

    # -------------------------------------------------------------- interaksi
    def interactions(self, player: PlayerState) -> list[Interaction]:
        return [
            Interaction("festival_return", "Kembali ke kebun",
                        (self.RETURN_X, GROUND_Y - 20), 64),
            Interaction("festival_stall", "Jual ke stan festival (x1,5)",
                        (self.STALL_X, GROUND_Y - 34), 74),
            Interaction("festival_stage", "Tonton panggung festival",
                        (self.STAGE_X, GROUND_Y - 30), 80),
            Interaction("black_market", "Jual ke pasar gelap (x2,5)",
                        (self.MARKET_X, GROUND_Y - 34), 82),
        ]

    def trigger(self, name: str, player: PlayerState) -> bool:
        session = self.manager.session if self.manager else None
        if name == "festival_return":
            self.manager.switch("outdoor", spawn=WEST_RETURN)
            return True
        if name == "festival_stall":
            self._sell(session, FESTIVAL_SALE_RATE,
                       "Stan festival membeli kemasanmu")
            return True
        if name == "black_market":
            self._sell(session, BLACK_MARKET_SALE_RATE,
                       "Pasar gelap membeli kemasanmu tanpa bertanya")
            return True
        if name == "festival_stage":
            if session is not None:
                session.say(
                    "Musik festival meredam bisik-bisik tentang gerbang "
                    "kanan: Sang Penguasa menunggu jawaban, bukan pedang.",
                    6.0)
            return True
        return False

    def _sell(self, session, rate: float, lead: str) -> None:
        if session is None:
            return
        try:
            amount = self.game.sell_packaged(rate=rate)
        except ValueError as exc:
            session.say(str(exc), 4.0)
            return
        session.say(f"{lead}: +{rupiah(amount)}.", 4.0)
