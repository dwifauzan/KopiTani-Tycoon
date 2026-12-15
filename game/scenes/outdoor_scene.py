"""Outdoor Scene (tampak samping): kebun 1x5, rumah, pabrik, stand, petani."""
from __future__ import annotations

import math

import cairo

from art.objects import common as D
from art.objects.coffee_materials import draw_package
from art.objects.dimensions import draw_dimension_gate
from art.objects.environment import draw_factory_exterior
from art.objects import weather
from art.farm import (GROUND_Y, draw_background, draw_sky, draw_coffee_sack,
                             draw_coffee_tree, draw_grass_tuft, draw_house,
                             draw_garden_fence, draw_kiosk, draw_shrub,
                             draw_soil_plot)
from art import colors as C
from game.core import clock
from game.hud import hotbar, sales
from game.scenes.scene_graph import Node
from game.scenes.base import Interaction, PlayerState, Scene
from game.hud import cutscene
from game.scenes.gates import (EAST_GATE_X, WARP_Y, WEST_GATE_X, WORLD_X)


# Dunia 3 layar: alam liar kiri, desa (0..960), padang kanan.
ROAST_VALUE = {"light": 0.33, "medium": 0.66, "dark": 1.0}


def _span(node: Node, x0: float, x1: float) -> Node:
    """Tandai rentang x world node untuk culling di luar layar."""
    node.meta["span"] = (x0, x1)
    return node


class OutdoorScene(Scene):
    name = "outdoor"
    title = "Kebun & Desa"

    cell_offset_y: int = 442  # Posisi Y baris garden sejajar dengan kuning/handle pintu

    def __init__(self, game) -> None:
        self.game = game
        self.watering_plot = -1
        super().__init__(name="outdoor", title="Kebun & Desa",
                         walk_bounds=(WORLD_X[0] + 24, 296.0,
                                      WORLD_X[1] - 24, 478.0),
                         spawn=(120.0, 474.0), foot_offset=GROUND_Y - 474.0,
                         world_x=WORLD_X)

    def build(self) -> None:
        self.root.add(Node(
            "Background", z=0, kind="static",
            draw_fn=self._draw_background))
        self._build_props()
        self._build_wilds()
        self._build_buildings()
        self._build_garden()
        self._build_front_props()

    # ------------------------------------------------------------------ props
    def _build_props(self) -> None:
        # Semua hiasan berdiri di garis tanah (tampak samping).
        for x, scale in ((8, 0.8), (306, 0.6), (430, 0.8), (466, 0.6),
                         (772, 0.7), (948, 0.9)):
            self.root.add(_span(Node(
                f"GrassTuft[{x}]", z=5, draw_fn=(
                    lambda ctx, x=x, s=scale:
                    draw_grass_tuft(ctx, x, GROUND_Y, s))), x - 30, x + 30))
        for x, scale in ((448, 0.8), (766, 0.7), (952, 0.8)):
            self.root.add(_span(Node(
                f"Shrub[{x}]", z=8, draw_fn=(
                    lambda ctx, x=x, s=scale:
                    draw_shrub(ctx, x, GROUND_Y, s))), x - 40, x + 40))

    def draw_sky(self, ctx: cairo.Context, cam: float, minute: float) -> None:
        draw_sky(ctx, 960, cam, minute, self.time, self.game.state.day)
        event = self.game.state.event
        weather.draw_sky_weather(ctx, 960, 540,
                                 weather.rain_strength(event, minute),
                                 weather.heat_strength(event, minute))

    # Jendela rumah & pabrik (world) yang menyala saat malam.
    WINDOWS = ((316, 402, 20, 20), (376, 402, 20, 20), (496, 374, 28, 24),
               (530, 374, 28, 24), (680, 374, 28, 24), (714, 374, 28, 24))

    def draw_lights(self, ctx: cairo.Context, minute: float) -> None:
        cam, event = self.camera(), self.game.state.event
        weather.draw_rain(ctx, cam, 960, GROUND_Y, self.time,
                          weather.rain_strength(event, minute))
        weather.draw_heat(ctx, cam, 960, GROUND_Y, self.time,
                          weather.heat_strength(event, minute))
        glow = clock.night(minute) if minute > 12 * 60 else 0.0
        if glow <= 0:
            return
        warm = (1.0, 0.80, 0.38)
        for x, y, w, h in self.WINDOWS:
            D.rect(ctx, x - 6, y - 6, w + 12, h + 12, warm, 0.10 * glow)
            D.rect(ctx, x, y, w, h, warm, 0.75 * glow)
        # Kunang-kunang berkedip di kebun dan padang.
        for i in range(18):
            bx = (-700 + i * 157) % 2600 - 900
            x = bx + 16 * math.sin(self.time * 0.6 + i)
            y = 420 + 14 * math.sin(self.time * 1.1 + i * 2.3)
            blink = max(0.0, math.sin(self.time * 2.2 + i * 1.7)) * glow
            if blink > 0.05:
                D.rect(ctx, x - 4, y - 4, 10, 10, (0.85, 1.0, 0.45),
                       0.18 * blink)
                D.rect(ctx, x, y, 2, 2, (0.95, 1.0, 0.6), blink)

    def _draw_background(self, ctx: cairo.Context) -> None:
        cam = self.camera()
        ctx.save()
        ctx.translate(cam, 0)  # latar digambar di ruang layar + parallax
        draw_background(ctx, 960, 540, cam)
        ctx.restore()

    # ----------------------------------------------------------- dimensi
    def update(self, dt: float, player: PlayerState,
               keys: set[str]) -> None:
        """Setelah bergerak, sentuhan di gerbang langsung memindahkan scene."""
        super().update(dt, player, keys)
        if self.manager is None or self.manager.session is None:
            return
        session = self.manager.session
        if session.sales_open or session.warp_lock > 0:
            return
        if player.x <= WEST_GATE_X:
            self._warp("festival", "Festival kopi dan pasar gelap terbuka.")
        elif player.x >= EAST_GATE_X:
            self._warp("boss", "Kamu melangkah ke dimensi Sang Penguasa.")

    def _warp(self, scene_name: str, message: str) -> None:
        """Pindah dimensi tanpa memicu gerbang lagi pada frame yang sama."""
        session = self.manager.session
        session.keys.clear()
        session.warp_lock = 1.0
        session.fade_out(0.35)
        self.manager.switch(scene_name)
        session.say(message, 4.0)
        if scene_name == "boss" and not self.game.state.boss_defeated:
            session.cutscene = cutscene.BOSS_INTRO

    def _build_wilds(self) -> None:
        """Alam di kiri & kanan desa; hanya digambar saat masuk layar."""
        x0, x1 = WORLD_X
        for i, x in enumerate(range(int(x0) + 60, int(x1) - 40, 70)):
            if 0 <= x <= 960:
                continue  # area desa sudah punya hiasan sendiri
            if abs(x - WEST_GATE_X) < 90 or abs(x - EAST_GATE_X) < 90:
                continue  # jangan menutupi gerbang dimensi
            seed = (i * 37) % 11
            if seed % 3 == 0:
                node = Node(f"WildShrub[{x}]", z=8, draw_fn=(
                    lambda ctx, x=x, s=0.6 + seed * 0.04:
                    draw_shrub(ctx, x, GROUND_Y, s)))
            elif seed % 3 == 1:
                node = Node(f"WildTree[{x}]", z=7, draw_fn=(
                    lambda ctx, x=x, sd=seed:
                    draw_coffee_tree(ctx, x, GROUND_Y, 3, 0.2, 0.8,
                                     seed=500 + sd)))
            else:
                node = Node(f"WildRock[{x}]", z=6, draw_fn=(
                    lambda ctx, x=x, sd=seed: self._draw_rock(ctx, x, sd)))
            self.root.add(_span(node, x - 50, x + 50))
            tuft = x + 30
            self.root.add(_span(Node(
                f"WildGrass[{tuft}]", z=5, draw_fn=(
                    lambda ctx, x=tuft: draw_grass_tuft(ctx, x, GROUND_Y,
                                                        0.7))),
                tuft - 30, tuft + 30))
        # Gerbang dimensi: disentuh saat berjalan, atau tekan F.
        for name, x, label, color in (
                ("GateFestival", WEST_GATE_X, "FESTIVAL", C.PX_FEST_GOLD),
                ("GateBoss", EAST_GATE_X, "SARANG BOSS", C.PX_BOSS_GLOW)):
            self.root.add(_span(Node(
                name, z=9, draw_fn=(
                    lambda ctx, x=x, label=label, color=color:
                    draw_dimension_gate(ctx, x, GROUND_Y, label, color,
                                        self.time))), x - 70, x + 70))

    @staticmethod
    def _draw_rock(ctx: cairo.Context, x: float, seed: int) -> None:
        w = 20 + seed * 2
        D.box(ctx, x - w / 2, GROUND_Y - 12, w, 14, C.PX_STONE, 4)
        D.rect(ctx, x - w / 2 + 4, GROUND_Y - 10, w / 3, 2, C.PX_STONE_LIGHT)

    # -------------------------------------------------------------- bangunan
    def _build_buildings(self) -> None:
        house = Node("HouseGroup", z=20, tx=304, ty=364)
        house.add(Node("House", draw_fn=lambda ctx: draw_house(ctx, 0, 0, 1.0),
                       label="Rumah petani"))
        house.add(Node(
            "HouseDoor", tx=42, ty=62, bounds=(0, 0, 20, 40),
            interaction="house_door", label="Masuk rumah",
            draw_fn=lambda ctx: None))
        self.root.add(_span(house, 290, 430))

        factory = Node("FactoryExteriorGroup", z=21, tx=480, ty=310)
        factory.add(Node(
            "FactoryExterior", draw_fn=lambda ctx: draw_factory_exterior(ctx, 0, 0),
            label="Pabrik kopi"))
        factory.add(Node(
            "FactoryDoor", tx=108, ty=92, bounds=(0, 0, 74, 58),
            interaction="factory_door", label="Masuk pabrik",
            draw_fn=lambda ctx: None))
        self.root.add(_span(factory, 470, 775))

        stand = Node("SalesStandGroup", z=22, tx=820, ty=344,
                     bounds=(-5, 28, 117, 100), interaction="stand",
                     label="Stand kopi")
        stand.add(Node(
            "Kiosk", draw_fn=lambda ctx: draw_kiosk(ctx, 0, 0, 1.0)))
        stand.add(Node(
            "StockDisplay", z=2, kind="animated",
            draw_fn=self._draw_stand_stock))
        stand.add(Node(
            "Sack[0]", tx=-34, ty=86,
            draw_fn=lambda ctx: draw_coffee_sack(ctx, 0, 0, 0.8, 0.8)))
        stand.add(Node(
            "Sack[1]", tx=-12, ty=86,
            draw_fn=lambda ctx: draw_coffee_sack(ctx, 0, 0, 0.72, 0.55)))
        self.root.add(_span(stand, 770, 950))

    def _draw_stand_stock(self, ctx: cairo.Context) -> None:
        """Tampilkan kemasan dari gudang pabrik di meja stand."""
        items = self.game.state.warehouse
        if not items:
            D.text(ctx, 62, 86, "KOSONG", 6, C.UI_TEXT_LIGHT, True, "center")
            return
        for i, item in enumerate(items[:6]):
            draw_package(ctx, 14 + i * 13, 72, 0.45,
                         ROAST_VALUE.get(item.roast, 0.66), "")
        if len(items) > 6:
            D.text(ctx, 100, 86, f"+{len(items) - 6}", 6, C.UI_TEXT_LIGHT,
                   True, "center")

    # ----------------------------------------------------------------- kebun
    def _build_garden(self) -> None:
        cell_w, cell_h = 58, 70
        # Grid 1x5: satu baris 5 petak horizontal
        for index in range(5):
            col = index  # Untuk 1x5, col = index langsung
            px = 20 + col * cell_w
            # Semua petak pada baris Y sama (cell_offset_y)
            py = self.cell_offset_y
            node = Node(
                f"Plot[{index}]", z=py + 18, tx=px, ty=py,
                bounds=(0, 0, 48, 18), interaction=f"plot:{index}",
                label=f"Petak {index + 1}",
                draw_fn=lambda ctx, i=index: self._draw_plot(ctx, i))
            self.root.add(_span(node, px - 10, px + 60))
        # Pagar kayu di belakang petak (z di bawah petak & pemain).
        self.root.add(_span(Node(
            "GardenFence", z=12,
            draw_fn=lambda ctx: draw_garden_fence(ctx, 6, GROUND_Y)), 0, 310))
        # Batas kanvas cukup lebar untuk 5 petak (20 + 5*58 = 310)

    def _draw_plot(self, ctx: cairo.Context, index: int) -> None:
        plot = self.game.state.plots[index]
        bed = GROUND_Y - self.cell_offset_y - 4  # puncak gundukan tanah
        draw_soil_plot(ctx, 0, bed, 48, 12, plot.watered, plot.fertilized,
                       planted=plot.tilled, seed=index)
        if plot.variety:
            stage = min(4, max(1, plot.stage))
            ripeness = self.game.ripeness(index) if stage >= 4 else 0.0
            draw_coffee_tree(ctx, 24, bed + 2, stage - 1, ripeness, 0.62,
                             seed=300 + index)
        if (plot.mature_day is not None and self.game.ripeness(index)
                >= self.game.config.grade_red_at):
            # Emas = siap panen; merah bata berkedip = kelewat matang.
            late = self.game.overripe_days(index) > 0
            if not late or int(self.time * 3) % 2:
                D.box(ctx, 38, -44, 14, 16,
                      C.PX_CLOTH_RED if late else C.PX_GOLD, 4)
                D.text(ctx, 45, -32, "!", 6,
                       C.UI_TEXT_LIGHT if late else C.UI_TEXT, True,
                       "center")
        if index == self.watering_plot and self.time < self.watering_until:
            # Tetes air jatuh dari gembor ke bedengan.
            for i in range(4):
                phase = (self.time * 2.5 + i / 4) % 1.0
                D.rect(ctx, 14 + i * 7, bed - 28 + phase * 28, 2, 4,
                       C.PX_GLASS, 0.9)

    def _build_front_props(self) -> None:
        for x, scale in ((308, 0.6), (452, 0.7), (794, 0.6), (940, 0.7)):
            self.root.add(_span(Node(
                f"FrontGrass[{x}]", z=540,
                draw_fn=(lambda ctx, x=x, s=scale:
                         draw_grass_tuft(ctx, x, GROUND_Y + 2, s))),
                x - 30, x + 30))

    # -------------------------------------------------------------- interaksi
    def _item(self) -> str | None:
        session = self.manager.session if self.manager else None
        return hotbar.selected(self.game, session) if session else None

    def plot_next(self, index: int) -> tuple[str, str]:
        """Aksi F untuk petak dengan item hotbar terpilih: (kode, label)."""
        return hotbar.plot_use(self.game, index, self._item())

    def interactions(self, player: PlayerState) -> list[Interaction]:
        targets = [
            Interaction("house_door", "Masuk rumah", (362, 442), 62),
            Interaction("factory_door", "Masuk pabrik", (627, 431), 68),
            Interaction("stand", "Jual kopi kemasan", (876, 430), 80),
            Interaction("gate_festival", "Masuk festival", 
                        (WEST_GATE_X, WARP_Y - 18), 62),
            Interaction("gate_boss", "Masuk dimensi boss",
                        (EAST_GATE_X, WARP_Y - 18), 62),
        ]
        for index in range(len(self.game.state.plots)):
            targets.append(Interaction(
                f"plot:{index}", self.plot_next(index)[1],
                (20 + index * 58 + 24, 442 + 8), 44))
        return targets

    def trigger(self, name: str, player: PlayerState) -> bool:
        session = self.manager.session if self.manager else None
        try:
            if name == "house_door":
                self.manager.switch("house")
                return True
            if name == "factory_door":
                self.manager.switch("factory")
                return True
            if name == "gate_festival":
                self._warp("festival", "Festival kopi dan pasar gelap terbuka.")
                return True
            if name == "gate_boss":
                self._warp("boss", "Kamu melangkah ke dimensi Sang Penguasa.")
                return True
            if name == "stand":
                if session is None:
                    return True
                if not sales.open_menu(self.game, session, "stand"):
                    session.say(sales.EMPTY_NOTE, 4.0)
                return True
            if name.startswith("plot:"):
                index = int(name.split(":", 1)[1])
                self._plot_action(index, session)
                return True
        except (ValueError, IndexError) as exc:
            if session is not None:
                session.say(str(exc), 4.0)
            return True
        return False

    def click(self, wx: float, wy: float, player: PlayerState) -> bool:
        node = self.root.hit_test_interactive(wx, wy)
        if node is None or not node.interaction:
            return False
        target = self.nearest(player)
        if node.interaction.startswith("plot:") and (
                target is None or target.name != node.interaction):
            if self.manager is not None and self.manager.session is not None:
                index = int(node.interaction.split(":", 1)[1])
                self.manager.session.say(f"Dekati petak {index + 1} dulu.",
                                         2.0)
            return True
        return self.trigger(node.interaction, player)

    def _plot_action(self, index: int, session) -> None:
        self.plot_command(index, self.plot_next(index)[0])

    def plot_command(self, index: int, action: str) -> None:
        """Jalankan aksi petak (kode dari ``hotbar.plot_use``) + umpan balik."""
        session = self.manager.session if self.manager else None
        game, n = self.game, index + 1
        try:
            if action == "till":
                game.till(index)
                message = f"Petak {n} dicangkul. Pilih bibit [3]/[4] lalu F."
            elif action.startswith("plant:"):
                variety = action.split(":", 1)[1]
                game.plant(index, variety)
                message = f"{variety} ditanam di petak {n}. Siram tiap hari."
            elif action == "water":
                game.care(index, "water")
                self.watering_plot = index
                self.watering_until = self.time + 0.9
                message = f"Petak {n} disiram. Tumbuh lebih cepat hari ini."
            elif action == "fertilize":
                game.care(index, "fertilize")
                message = f"Petak {n} dipupuk. Tumbuh lebih cepat hari ini."
            elif action == "harvest":
                batch = game.harvest(index)
                grade = max(batch.grades, key=batch.grades.get)
                message = (f"Panen {batch.kg:.2f} kg mutu {grade} masuk tas. "
                           "Olah di pabrik.")
            else:  # wait / none: jelaskan kenapa belum bisa
                message = self.plot_next(index)[1] + "."
        except ValueError as exc:
            message = str(exc)
        if session is not None:
            session.say(message, 4.0)
