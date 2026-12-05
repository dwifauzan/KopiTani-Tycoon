"""Outdoor Scene (tampak samping): kebun 1x5, rumah, pabrik, stand, petani."""
from __future__ import annotations

import cairo

from assets_b import common as D
from assets_b.environment import draw_factory_exterior
from assets_c.assets import (GROUND_Y, draw_background, draw_coffee_sack,
                             draw_coffee_tree, draw_grass_tuft, draw_house,
                             draw_kiosk, draw_shrub, draw_soil_plot)
from docs import colors as C
from game.scene_graph import Node
from game.scenes.base import Interaction, PlayerState, Scene


class OutdoorScene(Scene):
    name = "outdoor"
    title = "Kebun & Desa"

    cell_offset_y: int = 442  # Posisi Y baris garden sejajar dengan kuning/handle pintu

    def __init__(self, game) -> None:
        self.game = game
        self.watering_plot = -1
        super().__init__(name="outdoor", title="Kebun & Desa",
                         walk_bounds=(24.0, 296.0, 936.0, 478.0),
                         spawn=(120.0, 474.0), foot_offset=GROUND_Y - 474.0)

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
        # Semua hiasan berdiri di garis tanah (tampak samping).
        for x, scale in ((8, 0.8), (306, 0.6), (430, 0.8), (466, 0.6),
                         (772, 0.7), (948, 0.9)):
            self.root.add(Node(
                f"GrassTuft[{x}]", z=5, draw_fn=(
                    lambda ctx, x=x, s=scale:
                    draw_grass_tuft(ctx, x, GROUND_Y, s))))
        for x, scale in ((448, 0.8), (766, 0.7), (952, 0.8)):
            self.root.add(Node(
                f"Shrub[{x}]", z=8, draw_fn=(
                    lambda ctx, x=x, s=scale:
                    draw_shrub(ctx, x, GROUND_Y, s))))

    # -------------------------------------------------------------- bangunan
    def _build_buildings(self) -> None:
        house = Node("HouseGroup", z=20, tx=304, ty=364)
        house.add(Node("House", draw_fn=lambda ctx: draw_house(ctx, 0, 0, 1.0),
                       label="Rumah petani"))
        house.add(Node(
            "HouseDoor", tx=42, ty=62, bounds=(0, 0, 20, 40),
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
            "Sack[0]", tx=-34, ty=86,
            draw_fn=lambda ctx: draw_coffee_sack(ctx, 0, 0, 0.8, 0.8)))
        stand.add(Node(
            "Sack[1]", tx=-12, ty=86,
            draw_fn=lambda ctx: draw_coffee_sack(ctx, 0, 0, 0.72, 0.55)))
        self.root.add(stand)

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
            self.root.add(node)
        # Pagar dibuang (gausah pager) agar view player lebih terbuka
        # Batas kanvas cukup lebar untuk 5 petak (20 + 5*58 = 310)

    def _draw_plot(self, ctx: cairo.Context, index: int) -> None:
        plot = self.game.state.plots[index]
        bed = GROUND_Y - self.cell_offset_y - 12  # bedengan di atas tanah
        draw_soil_plot(ctx, 0, bed, 48, 12, plot.watered, plot.fertilized)
        if plot.variety:
            stage = min(4, max(1, plot.stage))
            ripeness = self.game.ripeness(index) if stage >= 4 else 0.0
            draw_coffee_tree(ctx, 24, bed, stage - 1, ripeness, 0.62,
                             seed=300 + index)
        if (plot.mature_day is not None and self.game.ripeness(index)
                >= self.game.config.grade_red_at):
            D.box(ctx, 38, -44, 14, 16, C.PX_GOLD, 4)
            D.text(ctx, 45, -32, "!", 6, C.UI_TEXT, True, "center")
        if index == self.watering_plot and self.time < self.watering_until:
            # Tetes air jatuh dari gembor ke bedengan.
            for i in range(4):
                phase = (self.time * 2.5 + i / 4) % 1.0
                D.rect(ctx, 14 + i * 7, bed - 30 + phase * 28, 2, 4,
                       C.PX_GLASS, 0.9)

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
        for x, scale in ((308, 0.6), (452, 0.7), (794, 0.6), (940, 0.7)):
            self.root.add(Node(
                f"FrontGrass[{x}]", z=540,
                draw_fn=(lambda ctx, x=x, s=scale:
                         draw_grass_tuft(ctx, x, GROUND_Y + 2, s))))

    # -------------------------------------------------------------- interaksi
    def plot_next(self, index: int) -> tuple[str, str]:
        """Aksi Spasi berikutnya untuk petak: (kode, label).

        Satu aturan dipakai untuk label "[Spasi] ..." dan aksinya, sehingga
        pemain selalu tahu apa yang terjadi (dan biayanya) sebelum menekan.
        """
        game, cfg = self.game, self.game.config
        plot = game.state.plots[index]
        if not plot.variety:
            return "choose", f"Petak {index + 1}: pilih bibit"
        if plot.mature_day is not None:
            ripe = game.ripeness(index)
            if ripe >= cfg.grade_red_at:
                return "harvest", f"Panen petak {index + 1}"
            return "wait", f"Belum matang ({ripe:.0%})"
        if not plot.watered:
            return "water", f"Siram (Rp {cfg.water_cost:g})"
        if not plot.fertilized:
            return "fertilize", f"Pupuk (Rp {cfg.fertilizer_cost:g})"
        return "done", f"Petak {index + 1} sudah dirawat"

    def interactions(self, player: PlayerState) -> list[Interaction]:
        targets = [
            Interaction("house_door", "Masuk rumah", (362, 442), 62),
            Interaction("factory_door", "Masuk pabrik", (627, 431), 68),
            Interaction("stand", "Jual kopi sangrai", (876, 398), 74),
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
        self.plot_command(index, self.plot_next(index)[0])

    def plot_command(self, index: int, action: str,
                     variety: str = "Robusta") -> None:
        """Jalankan aksi petak (dari Spasi atau tombol HUD) + umpan balik."""
        session = self.manager.session if self.manager else None
        game, n = self.game, index + 1
        try:
            if action == "plant":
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
                message = (f"Panen {batch.kg:.1f} kg mutu {grade}. "
                           "Olah di pabrik.")
            elif action == "choose":
                message = "Pilih bibit di bar bawah: [1] Robusta, [2] Arabika."
            elif action == "wait":
                message = (f"Ceri {game.ripeness(index):.0%} matang. Tunggu "
                           "merah agar mutu A, atau panen awal di bar bawah.")
            else:
                message = "Sudah disiram dan dipupuk. Tidur untuk ganti hari."
        except ValueError as exc:
            message = str(exc)
        if session is not None:
            session.selected_plot = index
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
