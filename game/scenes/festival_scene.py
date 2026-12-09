"""Dimensi festival & pasar gelap di balik gerbang kiri kebun.

Stan festival (x1,25) dan pasar gelap (x1,6) membuka menu jual yang sama
dengan stand kebun (pilih kemasan dari gudang); tiap penjualan menurunkan
permintaan pembeli itu. Tenda Kopi menjual secangkir kopi yang memulihkan
hati, panggung memberi tips bergiliran.
"""
from __future__ import annotations

from art.objects.dimensions import (draw_black_market, draw_dimension_gate,
                                 draw_festival_backdrop, draw_festival_crowd,
                                 draw_festival_stage, draw_festival_tent,
                                 draw_lantern_line)
from art.farm import GROUND_Y
from art import colors as C
from game.hud import sales
from game.core.logic import (BLACK_MARKET_SALE_RATE, COFFEE_CUP_IDR,
                        FESTIVAL_SALE_RATE)
from game.hud.hotbar import rupiah
from game.scenes.scene_graph import Node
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

    STAGE_TIPS = (
        "Musik festival meredam bisik-bisik tentang gerbang kanan: Sang "
        "Penguasa menunggu jawaban, bukan pedang.",
        "Penyanyi: \"Petik saat merah! Lewat dua hari, mutunya turun.\"",
        "MC: \"Pembeli bisa jenuh. Bagi jualanmu: stand, stan, pasar "
        "gelap.\"",
        "Penari membawa papan: Medium = harga terbaik, dark paling murah.",
        "Pemain gendang: \"Pupuk tiap hari = panen lebih berat!\"",
        "Pedagang: \"Pesanan pembeli langsung bayar bonus +50%. Penuhi "
        "sebelum tenggat!\"",
        "Pembawa acara: \"Tonton TV tiap pagi: hujan, terik, hama, harga "
        "naik.\"",
        "Penonton: \"Hati habis di arena boss? Ngopi di Tenda Kopi.\"",
    )

    def __init__(self, game) -> None:
        self.game = game
        self.tip = 0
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
            bounds=(-62, -132, 62, 0), interaction="coffee_tent",
            label="Tenda kopi",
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
            Interaction("festival_stall", "Jual ke stan festival "
                        f"(x{self._rate('festival', FESTIVAL_SALE_RATE)})",
                        (self.STALL_X, GROUND_Y - 34), 74),
            Interaction("coffee_tent", "Ngopi, hati penuh "
                        f"({rupiah(COFFEE_CUP_IDR)})",
                        (self.TENT_X, GROUND_Y - 34), 74),
            # Panggung selebar 192: jangkauan menutup seluruh lebarnya.
            Interaction("festival_stage", "Tonton panggung festival",
                        (self.STAGE_X, GROUND_Y - 30), 104),
            Interaction("black_market", "Jual ke pasar gelap "
                        f"(x{self._rate('black_market', BLACK_MARKET_SALE_RATE)})",
                        (self.MARKET_X, GROUND_Y - 34), 82),
        ]

    def trigger(self, name: str, player: PlayerState) -> bool:
        session = self.manager.session if self.manager else None
        if name == "festival_return":
            self.manager.switch("outdoor", spawn=WEST_RETURN)
            return True
        if session is None:
            return name in ("festival_stall", "black_market", "coffee_tent",
                            "festival_stage")
        if name in ("festival_stall", "black_market"):
            market = "festival" if name == "festival_stall" else name
            if not sales.open_menu(self.game, session, market):
                session.say(sales.EMPTY_NOTE, 4.0)
            return True
        if name == "coffee_tent":
            try:
                self.game.buy_coffee()
            except ValueError as exc:
                if str(exc).startswith("Hatimu"):
                    session.say("Barista: \"Hatimu masih penuh. Tahu "
                                "tidak? Robusta lebih pahit karena "
                                "kafeinnya dua kali Arabika.\"", 6.0)
                else:
                    session.say(str(exc), 4.0)
                return True
            session.say("Kopi hangat! Hati kembali penuh "
                        f"(-{rupiah(COFFEE_CUP_IDR)}).", 4.0)
            return True
        if name == "festival_stage":
            session.say(self.STAGE_TIPS[self.tip % len(self.STAGE_TIPS)],
                        6.0)
            self.tip += 1
            return True
        return False

    def _rate(self, market: str, rate: float) -> str:
        """Faktor efektif untuk label, gaya Indonesia: 1,6 / 1,1."""
        return f"{self.game.market_rate(market, rate):.1f}".replace(".", ",")
