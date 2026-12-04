"""Outdoor Scene: kebun 3x3, rumah, pabrik, stand, dan petani."""
from __future__ import annotations

import cairo

from assets_b import common as D
from assets_b.environment import draw_factory_exterior
from assets_c.assets import (draw_background, draw_coffee_sack, draw_coffee_tree,
                             draw_grass_tuft, draw_house, draw_kiosk,
                             draw_shrub, draw_soil_plot, draw_zone_badge)
from docs import colors as C
from game.scene_graph import Node
from game.scenes.base import Interaction, PlayerState, Scene


class OutdoorScene(Scene):
    name = "outdoor"
    title = "Kebun & Desa"

    def __init__(self, game) -> None:
        self.game = game
        super().__init__(name="outdoor", title="Kebun & Desa",
                         walk_bounds=(24.0, 296.0, 936.0, 478.0),
                         spawn=(120.0, 474.0))

    def build(self) -> None:
        self.root.add(Node(
            "Background", z=0, kind="static",
            draw_fn=lambda ctx: draw_background(ctx, 960, 540)))
        self._build_props()
        self._build_buildings()
        self._build_garden()
        self._build_front_props()

    # ------------------------------------------------------------------ props
    def _build_props(self) -> None:
        for x, y, scale in ((48, 370, 0.8), (140, 410, 0.6),
                            (260, 472, 0.8), (450, 480, 0.7),
                            (790, 480, 0.7), (930, 470, 0.9)):
            self.root.add(Node(
                f"GrassTuft[{x}]", z=5, draw_fn=(
                    lambda ctx, x=x, y=y, s=scale:
                    draw_grass_tuft(ctx, x, y, s))))
        for x, y, scale in ((210, 348, 0.7), (760, 350, 0.8),
                            (470, 472, 0.6)):
            self.root.add(Node(
                f"Shrub[{x}]", z=8, draw_fn=(
                    lambda ctx, x=x, y=y, s=scale: draw_shrub(ctx, x, y, s))))
        self.root.add(Node(
            "ZoneBadge[1]", z=9,
            draw_fn=lambda ctx: draw_zone_badge(ctx, 18, 232, 1, "KEBUN")))
        self.root.add(Node(
            "ZoneBadge[2]", z=9,
            draw_fn=lambda ctx: draw_zone_badge(ctx, 300, 336, 2, "RUMAH")))
        self.root.add(Node(
            "ZoneBadge[3]", z=9,
            draw_fn=lambda ctx: draw_zone_badge(ctx, 470, 282, 3, "PABRIK")))
        self.root.add(Node(
            "ZoneBadge[4]", z=9,
            draw_fn=lambda ctx: draw_zone_badge(ctx, 812, 316, 4, "STAND")))

    # -------------------------------------------------------------- bangunan
    def _build_buildings(self) -> None:
        house = Node("HouseGroup", z=20, tx=310, ty=365)
        house.add(Node("House", draw_fn=lambda ctx: draw_house(ctx, 0, 0, 1.0),
                       label="Rumah petani"))
        house.add(Node(
            "HouseDoor", tx=42, ty=58, bounds=(0, 0, 19, 37),
            interaction="house_door", label="Masuk rumah",
            draw_fn=lambda ctx: None))
        self.root.add(house)

        factory = Node("FactoryExteriorGroup", z=21, tx=480, ty=310)
        factory.add(Node(
            "FactoryExterior", draw_fn=lambda ctx: draw_factory_exterior(ctx, 0, 0),
            label="Pabrik kopi"))
        factory.add(Node(
            "FactoryDoor", tx=108, ty=92, bounds=(0, 0, 74, 58),
            interaction="factory_door", label="Masuk pabrik",
            draw_fn=lambda ctx: None))
        self.root.add(factory)

        stand = Node("SalesStandGroup", z=22, tx=820, ty=344,
                     bounds=(-5, 28, 117, 100), interaction="stand",
                     label="Stand kopi")
        stand.add(Node(
            "Kiosk", draw_fn=lambda ctx: draw_kiosk(ctx, 0, 0, 1.0)))
        stand.add(Node(
            "Sack[0]", tx=-34, ty=62,
            draw_fn=lambda ctx: draw_coffee_sack(ctx, 0, 0, 0.8, 0.8)))
        stand.add(Node(
            "Sack[1]", tx=-12, ty=64,
            draw_fn=lambda ctx: draw_coffee_sack(ctx, 0, 0, 0.72, 0.55)))
        self.root.add(stand)

    # ----------------------------------------------------------------- kebun
    def _build_garden(self) -> None:
        cell_w, cell_h = 58, 70
        for index in range(9):
            row, col = divmod(index, 3)
            px = 20 + col * cell_w
            py = 303 + row * cell_h
            node = Node(
                f"Plot[{index}]", z=py + 18, tx=px, ty=py,
                bounds=(0, 0, 48, 18), interaction=f"plot:{index}",
                label=f"Petak {index + 1}",
                draw_fn=lambda ctx, i=index: self._draw_plot(ctx, i))
            self.root.add(node)
        # Pagar pembatas kebun (kanan dan bawah).
        self.root.add(Node(
            "GardenFenceRight", z=299, tx=196, ty=300,
            draw_fn=lambda ctx: self._draw_fence_vertical(ctx, 166)))
        self.root.add(Node(
            "GardenFenceBottom", z=463, tx=18, ty=463,
            draw_fn=lambda ctx: self._draw_fence_horizontal(ctx, 182)))

    def _draw_plot(self, ctx: cairo.Context, index: int) -> None:
        plot = self.game.state.plots[index]
        draw_soil_plot(ctx, 0, 0, 48, 17, plot.watered, plot.fertilized)
        if plot.variety:
            stage = min(4, max(1, plot.stage))
            ripeness = self.game.ripeness(index) if stage >= 4 else 0.0
            draw_coffee_tree(ctx, 24, 2, stage - 1, ripeness, 0.62,
                             seed=300 + index)
        if plot.mature_day is not None:
            D.circle(ctx, 44, -34, 6, C.UI_GOLD, 0.95, C.OUTLINE, 0.8)
            D.text(ctx, 44, -31, "!", 7, C.UI_TEXT, True, "center")

    def _draw_fence_vertical(self, ctx: cairo.Context, length: float) -> None:
        D.rect(ctx, 0, 0, 4, length, (0.48, 0.33, 0.18))
        D.rect(ctx, -4, 2, 12, 4, (0.63, 0.44, 0.25))
        D.rect(ctx, -4, length - 7, 12, 4, (0.63, 0.44, 0.25))
        for y in range(12, int(length), 28):
            D.rect(ctx, -5, y, 14, 5, (0.56, 0.39, 0.22))

    def _draw_fence_horizontal(self, ctx: cairo.Context, length: float) -> None:
        D.rect(ctx, 0, 0, length, 4, (0.48, 0.33, 0.18))
        D.rect(ctx, 2, -4, 4, 12, (0.63, 0.44, 0.25))
        D.rect(ctx, length - 7, -4, 4, 12, (0.63, 0.44, 0.25))
        for x in range(12, int(length), 28):
            D.rect(ctx, x, -5, 5, 14, (0.56, 0.39, 0.22))

    def _build_front_props(self) -> None:
        for x, y, scale in ((30, 470, 0.7), (250, 478, 0.6),
                            (700, 478, 0.6), (920, 482, 0.7)):
            self.root.add(Node(
                f"FrontGrass[{x}]", z=540,
                draw_fn=(lambda ctx, x=x, y=y, s=scale:
                         draw_grass_tuft(ctx, x, y, s))))

    # -------------------------------------------------------------- interaksi
    def interactions(self, player: PlayerState) -> list[Interaction]:
        targets = [
            Interaction("house_door", "Masuk rumah", (362, 442), 62),
            Interaction("factory_door", "Masuk pabrik", (627, 431), 68),
            Interaction("stand", "Jual kopi sangrai", (876, 398), 74),
        ]
        for index in range(9):
            row, col = divmod(index, 3)
            targets.append(Interaction(
                f"plot:{index}", f"Petak {index + 1}",
                (20 + col * 58 + 24, 303 + row * 70 + 8), 44))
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
            if name == "stand":
                self._sell(session)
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
        if node.interaction.startswith("plot:"):
            index = int(node.interaction.split(":", 1)[1])
            if self.manager is not None and self.manager.session is not None:
                self.manager.session.selected_plot = index
                self.manager.session.say(f"Petak {index + 1} dipilih.", 2.0)
            return True
        return self.trigger(node.interaction, player)

    def _plot_action(self, index: int, session) -> None:
        plot = self.game.state.plots[index]
        if session is not None:
            session.selected_plot = index
        if not plot.variety:
            self.game.plant(index, "Robusta")
            message = f"Robusta ditanam di petak {index + 1}."
        elif plot.mature_day is not None:
            batch = self.game.harvest(index)
            message = f"Panen {batch.kg:.1f} kg masuk penerimaan pabrik."
        elif not plot.watered:
            self.game.care(index, "water")
            message = f"Petak {index + 1} disiram."
        elif not plot.fertilized:
            self.game.care(index, "fertilize")
            message = f"Petak {index + 1} dipupuk."
        else:
            message = "Petak sudah dirawat hari ini."
        if session is not None:
            session.say(message, 4.0)

    def _sell(self, session) -> None:
        batch = next((b for b in self.game.state.batches
                      if b.stage == "roasted"), None)
        if batch is None:
            if session is not None:
                session.say("Belum ada kopi sangrai. Olah dulu di pabrik.", 4.0)
            return
        amount = self.game.sell(batch)
        if session is not None:
            session.say(f"Terjual. Saldo +Rp {amount:,.0f}".replace(",", "."),
                        4.0)
