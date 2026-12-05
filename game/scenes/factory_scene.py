"""Factory Interior Scene: conveyor, tiga kelompok mesin, animasi proses."""
from __future__ import annotations

import math

import cairo

from assets_b import common as D
from assets_b.coffee_materials import STAGE_MATERIAL, draw_material
from assets_b.conveyor import draw_conveyor
from assets_b.effects import draw_smoke
from assets_b.environment import (FLOOR_Y, draw_factory_interior,
                                  draw_receiving_area)
from assets_b.packaging import draw_packaging_area, draw_storage
from assets_b.processing_station import draw_processing_station
from assets_b.roasting_machine import draw_roasting_machine
from assets_b.sorting_machine import draw_sorting_machine
from docs import colors as C
from game.scene_graph import Node
from game.scenes.base import Interaction, PlayerState, Scene


ROAST_TARGET = {"light": 0.33, "medium": 0.66, "dark": 1.0}
STEP_DURATION = {"sorted": 4.0, "pulped": 4.0, "drying": 4.0,
                 "dried": 3.0, "roasted": 6.0}
STEP_LABEL = {"sorted": "Sortasi", "pulped": "Pulping",
              "drying": "Fermentasi & pencucian",
              "dried": "Pengeringan selesai", "roasted": "Sangrai & pendinginan"}
# Posisi bahan di conveyor (world x); conveyor 104..724 di depan mesin.
IDLE_ITEM_X = {"harvested": 120.0, "sorted": 200.0, "pulped": 300.0,
               "drying": 420.0, "dried": 540.0}
ROUTES = {"sorted": (120.0, 200.0), "pulped": (200.0, 300.0),
          "drying": (300.0, 420.0), "dried": (420.0, 540.0),
          "roasted": (560.0, 720.0)}
CONVEYOR_X, CONVEYOR_Y = 104.0, FLOOR_Y - 12


class FactoryScene(Scene):
    name = "factory"
    title = "Pabrik Kopi"

    def __init__(self, game) -> None:
        self.game = game
        super().__init__(name="factory", title="Pabrik Kopi",
                         walk_bounds=(24.0, FLOOR_Y, 936.0, FLOOR_Y),
                         spawn=(60.0, FLOOR_Y),
                         daylight=0.45)  # lampu ruang menyala malam
        self.process_step: str | None = None
        self.process_start = 0.0
        self.process_end = 0.0
        self.conveyor_offset = 0.0
        self.roller_angle = 0.0
        self.pulper_angle = 0.0
        self.huller_angle = 0.0
        self.fan_angle = 0.0
        self.drum_angle = 0.0
        self.cooling_fan_angle = 0.0
        self.item_x = IDLE_ITEM_X["harvested"]
        self.item_y = CONVEYOR_Y - 2
        self.item_visible = False
        self.item_stage = "harvested"
        self.item_ripeness = 0.85
        self.roast_value = 0.0
        self.heat = 0.0
        self.door_open = 0.0
        self.cooling = 0.0
        self.drying = False
        self.active_units: set[str] = set()
        self.receiving_count = 0

    # ------------------------------------------------------------------ build
    def build(self) -> None:
        self.root.add(Node(
            "FactoryEnvironment", z=0,
            draw_fn=lambda ctx: draw_factory_interior(ctx, 960, 540)))
        self._build_conveyor()
        self._build_sorting()
        self._build_processing()
        self._build_roasting()
        self._build_packaging()
        self._build_receiving()
        self.root.add(Node(
            "FactoryExit", z=30, tx=12, ty=FLOOR_Y - 86,
            bounds=(0, 0, 36, 86), interaction="exit",
            label="Keluar ke kebun",
            draw_fn=lambda ctx: None))
        # Zona klik di lantai depan pintu, agar klik bawah pintu juga keluar.
        self.root.add(Node(
            "FactoryExitZone", z=30, tx=0, ty=FLOOR_Y,
            bounds=(0, 0, 56, 40), interaction="exit",
            label="Keluar ke kebun",
            draw_fn=lambda ctx: None))
        self.root.add(Node(
            "EffectsGroup", kind="animated", z=900,
            draw_fn=self._draw_effects))

    def _part(self, parent: Node, name: str, *, tx: float = 0.0,
              ty: float = 0.0, z: float = 0.0,
              animated: bool = False, draw_fn=None) -> Node:
        node = Node(name, tx=tx, ty=ty, z=z,
                    kind="animated" if animated else "static",
                    draw_fn=draw_fn)
        parent.add(node)
        return node

    def _build_conveyor(self) -> None:
        conveyor = Node(
            "ConveyorGroup", z=40, tx=CONVEYOR_X, ty=CONVEYOR_Y,
            draw_fn=lambda ctx: draw_conveyor(
                ctx, 0, 0, 620, self.conveyor_offset,
                self._conveyor_running(), 12))
        self.root.add(conveyor)
        self._part(conveyor, "Frame")
        self._part(conveyor, "Legs", ty=6)
        self._part(conveyor, "InputArea", tx=4)
        self._part(conveyor, "OutputArea", tx=596)
        self.belt_node = self._part(conveyor, "Belt", animated=True)
        self.roller_left = self._part(conveyor, "LeftRoller", tx=3, ty=3,
                                      animated=True)
        self.roller_right = self._part(conveyor, "RightRoller", tx=617, ty=3,
                                       animated=True)
        self.items_node = self._part(conveyor, "Items", z=10, animated=True,
                                     tx=0, ty=0, draw_fn=self._draw_item)

    def _build_sorting(self) -> None:
        machine = Node(
            "SortingMachine", z=30, tx=110, ty=FLOOR_Y - 76,
            bounds=(0, 0, 64, 76), interaction="sorting",
            label="Jalankan sortasi", draw_fn=self._draw_sorting)
        self.root.add(machine)
        self._part(machine, "Frame")
        self._part(machine, "InputHopper", tx=14)
        self.sieve_node = self._part(machine, "SieveAssembly", tx=6, ty=30,
                                     animated=True)
        self._part(self.sieve_node, "Sieve")
        self.cherries_node = self._part(self.sieve_node, "CherriesOnSieve",
                                        tx=4, ty=-2, animated=True)
        self.vibration_node = self._part(machine, "VibrationMotor",
                                         tx=6, ty=34, animated=True)
        self.roller_node = self._part(machine, "Roller", tx=54, ty=42,
                                      animated=True)
        self._part(machine, "GoodChute", tx=4, ty=52)
        self._part(machine, "RejectChute", tx=36, ty=52)
        self._part(machine, "CollectorBins", tx=4, ty=52)
        self.indicator_node = self._part(machine, "IndicatorPanel",
                                         tx=10, ty=46, animated=True)

    def _build_processing(self) -> None:
        machine = Node(
            "PeelingDryingStation", z=30, tx=184, ty=FLOOR_Y - 80,
            bounds=(0, 0, 384, 80), interaction="processing",
            label="Kupas / jemur batch", draw_fn=self._draw_processing)
        self.root.add(machine)
        pulping = self._part(machine, "PulpingUnit", tx=0, ty=0)
        self._part(pulping, "Frame")
        self._part(pulping, "Hopper", tx=14)
        shaft = self._part(pulping, "Shaft", tx=38, ty=44)
        self.pulper_drum = self._part(shaft, "PulperDrum", animated=True)
        self._part(pulping, "PulpChute", tx=10, ty=60)
        self._part(pulping, "OutputChute", tx=56, ty=60)
        ferment = self._part(machine, "FermentWashUnit", tx=84, ty=26)
        tank = self._part(ferment, "FermentTank", tx=4, ty=4)
        self.water_surface = self._part(tank, "WaterSurface", tx=4, ty=10,
                                        animated=True)
        self._part(ferment, "WashTank", tx=48, ty=8)
        self._part(ferment, "WaterPipe", tx=66, ty=-12)
        self._part(ferment, "DrainPipe", tx=88, ty=36)
        drying = self._part(machine, "DryingUnit", tx=184, ty=8)
        self._part(drying, "Chamber", tx=6, ty=6)
        self._part(drying, "Trays", tx=12, ty=18)
        self._part(drying, "Vents", tx=82, ty=10)
        self.whole_beans = self._part(drying, "BeansOnTray", tx=14, ty=16,
                                      animated=True)
        self.drying_fan = self._part(drying, "Fan", tx=22, ty=54,
                                     animated=True)
        self.airflow_node = self._part(drying, "AirFlow", tx=32, ty=50,
                                       animated=True)
        hulling = self._part(machine, "HullingUnit", tx=292, ty=22)
        self._part(hulling, "Hopper", tx=12, ty=-22)
        hshaft = self._part(hulling, "Shaft", tx=36, ty=22)
        self.huller_drum = self._part(hshaft, "HullerDrum", animated=True)
        self._part(hulling, "ParchmentChute", tx=10, ty=40)
        self._part(hulling, "GreenBeanChute", tx=56, ty=28)

    def _build_roasting(self) -> None:
        machine = Node(
            "RoastingMachine", z=30, tx=584, ty=FLOOR_Y - 100,
            bounds=(0, 0, 96, 100), interaction="roasting",
            label="Sangrai batch kering", draw_fn=self._draw_roasting)
        self.root.add(machine)
        self._part(machine, "Frame")
        self._part(machine, "Body", ty=30)
        self._part(machine, "Hopper", tx=22, ty=10)
        chamber = self._part(machine, "RoastChamber", tx=18, ty=36,
                             animated=True)
        drum_shaft = self._part(chamber, "DrumShaft", tx=16, ty=16)
        self.drum_node = self._part(drum_shaft, "Drum", animated=True)
        self.beans_node = self._part(self.drum_node, "Beans", tx=0, ty=0,
                                     animated=True)
        self.heat_node = self._part(machine, "HeatSource", tx=14, ty=70,
                                    animated=True)
        self.temp_node = self._part(machine, "TemperatureIndicator",
                                    tx=62, ty=38, animated=True)
        chimney = self._part(machine, "Chimney", tx=74)
        self.smoke_node = self._part(chimney, "Smoke", animated=True)
        self.door_node = self._part(machine, "OutletDoor", tx=52, ty=66,
                                    animated=True)
        tray = self._part(machine, "CoolingTray", tx=14, ty=76)
        self.cooling_beans_node = self._part(tray, "CoolingBeans", tx=6, ty=2,
                                            animated=True)
        self.cooling_fan_node = self._part(tray, "CoolingFan", tx=62, ty=5,
                                           animated=True)

    def _build_packaging(self) -> None:
        area = Node(
            "PackagingGroup", z=30, tx=724, ty=FLOOR_Y - 26,
            bounds=(0, -24, 70, 50), interaction="packaging",
            label="Kemas kopi sangrai", draw_fn=self._draw_packaging)
        self.root.add(area)
        self._part(area, "Table")
        self._part(area, "Cartons", tx=4, ty=-16)
        self.packages_node = self._part(area, "Packages", tx=40, ty=-14,
                                        animated=True)
        self._part(area, "Label", tx=24, ty=-22)
        storage = Node(
            "StorageGroup", z=30, tx=836, ty=FLOOR_Y - 64,
            bounds=(0, 0, 70, 64), interaction="storage",
            label="Lihat gudang", draw_fn=self._draw_storage)
        self.root.add(storage)
        self._part(storage, "Rack")
        self._part(storage, "Shelf", ty=20)
        self.stored_node = self._part(storage, "StoredProducts", tx=8, ty=6,
                                      animated=True)

    def _build_receiving(self) -> None:
        area = Node(
            "ReceivingArea", z=30, tx=56, ty=FLOOR_Y - 30,
            bounds=(0, -26, 44, 56), interaction="receiving",
            label="Lihat batch masuk", draw_fn=self._draw_receiving)
        self.root.add(area)
        self._part(area, "Bin")
        self.receiving_badge = self._part(area, "BatchCount", tx=32, ty=-22,
                                          animated=True)

    # ------------------------------------------------------------------ sync
    def _batch(self):
        batches = self.game.state.batches
        if not batches:
            return None
        index = 0
        if self.manager is not None and self.manager.session is not None:
            index = self.manager.session.batch_index
        if not 0 <= index < len(batches):
            index = 0
        return batches[index]

    def _step_elapsed(self) -> float:
        if self.process_step is None:
            return 0.0
        return max(0.0, self.time - self.process_start)

    def _step_progress(self) -> float:
        if self.process_step is None:
            return 0.0
        duration = max(0.1, self.process_end - self.process_start)
        return min(1.0, self._step_elapsed() / duration)

    def _steady_drying(self) -> bool:
        batch = self._batch()
        return bool(batch and batch.stage == "drying"
                    and self.game.state.day < batch.ready_day)

    def _conveyor_running(self) -> bool:
        return self.process_step is not None or self._steady_drying()

    def _roast_target(self) -> float:
        batch = self._batch()
        if batch is None or batch.roast is None:
            return 0.0
        return ROAST_TARGET.get(batch.roast, 0.66)

    def notify_process(self, step: str) -> None:
        if step not in STEP_DURATION:
            return
        self.process_step = step
        self.process_start = self.time
        self.process_end = self.time + STEP_DURATION[step]
        if self.manager is not None and self.manager.session is not None:
            self.manager.session.say(f"{STEP_LABEL.get(step, step)} berjalan...",
                                     3.0)
        self.update_animations(0.0)

    # -------------------------------------------------------------- animation
    def update_animations(self, dt: float) -> None:
        batch = self._batch()
        if self.process_step is not None and self.time >= self.process_end:
            finished = self.process_step
            self.process_step = None
            if self.manager is not None and self.manager.session is not None:
                self.manager.session.say(
                    f"{STEP_LABEL.get(finished, finished)} selesai.", 3.0)

        running = self._conveyor_running()
        if running:
            self.conveyor_offset += 60.0 * dt
            self.roller_angle += 60.0 * dt / 13.0
        if self.process_step == "pulped":
            self.pulper_angle += math.tau * dt
        if self.process_step == "roasted":
            elapsed = self._step_elapsed()
            if elapsed < 2.0:
                self.huller_angle += math.tau * dt
            if elapsed < 4.2:
                self.drum_angle += math.tau * 0.5 * dt
            if elapsed > 2.2:
                self.cooling_fan_angle += math.tau * 1.5 * dt
        if self.process_step == "drying" or self._steady_drying():
            self.fan_angle += math.tau * 1.5 * dt

        # Nilai visual sangrai.
        if self.process_step == "roasted":
            progress = self._step_progress()
            self.roast_value = self._roast_target() * min(1.0, progress * 1.15)
            self.heat = max(0.0, 1.0 - max(0.0, progress - 0.72) / 0.28)
            self.door_open = max(0.0, min(1.0, (progress - 0.72) / 0.18))
            self.cooling = max(0.0, min(1.0, (progress - 0.58) / 0.25))
        else:
            self.roast_value = self._roast_target()
            self.heat = 0.0
            self.door_open = 0.0
            self.cooling = 0.0

        # Posisi bahan di conveyor.
        self.item_visible = False
        if batch is not None:
            self.item_stage = batch.stage
            if self.process_step is not None:
                progress = self._step_progress()
                start, end = ROUTES.get(self.process_step, (120.0, 140.0))
                self.item_x = start + (end - start) * progress
                self.item_visible = self.process_step != "roasted" or progress < 0.72
            elif batch.stage in IDLE_ITEM_X:
                self.item_x = IDLE_ITEM_X[batch.stage]
                self.item_visible = True
            self.item_ripeness = 0.85

        active: set[str] = set()
        if self.process_step == "pulped":
            active.add("pulping")
        if self.process_step == "drying":
            active.add("washing")
            active.add("drying")
        if self.process_step == "roasted" and self._step_elapsed() < 2.0:
            active.add("hulling")
        if self._steady_drying():
            active.add("drying")
        self.active_units = active
        self.drying = "drying" in active
        self.receiving_count = len(self.game.state.batches)

        # Status animasi untuk debug F9 (hierarki mesin dan conveyor).
        def mark(node: Node | None, state: str) -> None:
            if node is not None:
                node.set_anim(state)

        sorting_running = self.process_step == "sorted"
        roast_running = self.process_step == "roasted"
        drying_running = "drying" in active
        pulping_running = "pulping" in active
        hulling_running = "hulling" in active
        for node in self.nodes():
            if node.name == "SortingMachine":
                mark(node, "running" if sorting_running else "idle")
            elif node.name == "PeelingDryingStation":
                mark(node, "running" if active else "idle")
            elif node.name == "RoastingMachine":
                mark(node, "running" if roast_running else "idle")
            elif node.name == "ConveyorGroup":
                mark(node, "running" if running else "idle")
            elif node.name == "EffectsGroup":
                mark(node, "running" if (active or roast_running
                                          or self.cooling > 0.05)
                     else "idle")
        mark(self.belt_node, "running" if running else "idle")
        mark(self.items_node, "running" if self.item_visible else "idle")
        mark(self.roller_left, "running" if running else "idle")
        mark(self.roller_right, "running" if running else "idle")
        mark(self.sieve_node, "running" if sorting_running else "idle")
        mark(self.cherries_node, "running" if sorting_running else "idle")
        mark(self.vibration_node, "running" if sorting_running else "idle")
        mark(self.roller_node, "running" if sorting_running else "idle")
        mark(self.indicator_node, "running" if sorting_running else "idle")
        mark(self.pulper_drum, "running" if pulping_running else "idle")
        mark(self.water_surface, "running" if drying_running else "idle")
        mark(self.whole_beans, "running" if drying_running else "idle")
        mark(self.drying_fan, "running" if drying_running else "idle")
        mark(self.airflow_node, "running" if drying_running else "idle")
        mark(self.huller_drum, "running" if hulling_running else "idle")
        mark(self.drum_node, "running" if roast_running else "idle")
        mark(self.beans_node, "done" if batch and batch.stage == "roasted"
             else ("running" if roast_running else "idle"))
        mark(self.heat_node, "running" if self.heat > 0.02 else "idle")
        mark(self.temp_node, "running" if roast_running else "idle")
        mark(self.door_node, "running" if self.door_open > 0.02 else "idle")
        mark(self.cooling_fan_node, "running" if self.cooling > 0.05 else "idle")
        mark(self.cooling_beans_node, "done" if batch and batch.stage == "roasted"
             else ("running" if self.cooling > 0.05 else "idle"))
        mark(self.smoke_node, "running" if self.heat > 0.02 else "idle")
        mark(self.packages_node, "done" if self.packaged_count() else "idle")
        mark(self.stored_node, "done" if self.packaged_count() else "idle")
        mark(self.receiving_badge, "running" if self.receiving_count else "idle")

    def packaged_count(self) -> int:
        session = self.manager.session if self.manager else None
        return session.packaged if session else 0

    # ------------------------------------------------------------------ draw
    def _draw_item(self, ctx: cairo.Context) -> None:
        if not self.item_visible:
            return
        lx = self.item_x - CONVEYOR_X
        ly = self.item_y - CONVEYOR_Y
        draw_material(ctx, lx, ly, self.item_stage,
                      self.item_ripeness, self.roast_value, 2.5)

    def _draw_sorting(self, ctx: cairo.Context) -> None:
        batch = self._batch()
        shake = (math.sin(self.time * math.tau * 4.0) * 3.0
                 if self.process_step == "sorted" else 0.0)
        draw_sorting_machine(
            ctx, 0, 0, shake=shake,
            roller_angle=self.roller_angle,
            running=self.process_step == "sorted", t=self.time,
            grades=batch.grades if batch else None)

    def _draw_processing(self, ctx: cairo.Context) -> None:
        beans = C.BEAN_GREEN
        if self.process_step == "roasted":
            beans = C.bean_color(self.roast_value)
        elif self._batch() and self._batch().stage == "dried":
            beans = C.BEAN_GREEN
        draw_processing_station(
            ctx, 0, 0, pulper_angle=self.pulper_angle,
            huller_angle=self.huller_angle, fan_angle=self.fan_angle,
            water_phase=self.time, beans_color=beans,
            active=self.active_units, t=self.time)

    def _draw_roasting(self, ctx: cairo.Context) -> None:
        draw_roasting_machine(
            ctx, 0, 0, drum_angle=self.drum_angle,
            roast=self.roast_value, heat=self.heat,
            door_open=self.door_open,
            cooling_fan_angle=self.cooling_fan_angle,
            cooling=self.cooling,
            running=self.process_step == "roasted",
            cooling_active=self.cooling > 0, t=self.time)

    def _draw_packaging(self, ctx: cairo.Context) -> None:
        session = self.manager.session if self.manager else None
        packages = session.packaged if session else 0
        batch = self._batch()
        draw_packaging_area(ctx, 0, 0, packages,
                            bool(batch and batch.stage == "roasted"))

    def _draw_storage(self, ctx: cairo.Context) -> None:
        session = self.manager.session if self.manager else None
        draw_storage(ctx, 0, 0, session.packaged if session else 0)

    def _draw_receiving(self, ctx: cairo.Context) -> None:
        draw_receiving_area(ctx, 0, 0, 44, 30, self.receiving_count)

    def _draw_effects(self, ctx: cairo.Context) -> None:
        if self.heat > 0.02:
            draw_smoke(ctx, 664, FLOOR_Y - 104, self.time, 5, 0.5)

    # -------------------------------------------------------------- interaksi
    def interactions(self, player: PlayerState) -> list[Interaction]:
        return [
            Interaction("exit", "Keluar pabrik", (30, FLOOR_Y), 30),
            Interaction("receiving", "Lihat penerimaan", (78, FLOOR_Y), 26),
            Interaction("sorting", "Sortasi", (142, FLOOR_Y), 40),
            Interaction("processing", "Kupas / jemur", (376, FLOOR_Y), 200),
            Interaction("roasting", "Sangrai", (632, FLOOR_Y), 52),
            Interaction("packaging", "Kemas", (760, FLOOR_Y), 40),
            Interaction("storage", "Gudang", (870, FLOOR_Y), 40),
        ]

    def trigger(self, name: str, player: PlayerState) -> bool:
        session = self.manager.session if self.manager else None
        batch = self._batch()
        try:
            if name == "exit":
                self.manager.switch("outdoor", spawn=(627, 474))
                return True
            if name == "receiving":
                count = len(self.game.state.batches)
                if session is not None:
                    session.say(
                        f"{count} batch di penerimaan. Tahap: "
                        f"{batch.stage if batch else '-'}", 4.0)
                return True
            if batch is None:
                if session is not None:
                    session.say("Belum ada batch. Panen kopi dulu.", 4.0)
                return True
            if name == "sorting":
                if batch.stage != "harvested":
                    if session is not None:
                        session.say(f"Batch sudah {batch.stage}.", 3.0)
                    return True
                self.game.process(batch, "sorted")
                self.notify_process("sorted")
                return True
            if name == "processing":
                if batch.stage == "sorted":
                    self.game.process(batch, "pulped")
                    self.notify_process("pulped")
                elif batch.stage == "pulped":
                    self.game.process(batch, "drying")
                    self.notify_process("drying")
                elif batch.stage == "drying":
                    self.game.process(batch, "dried")
                    self.notify_process("dried")
                else:
                    if session is not None:
                        session.say(f"Tahap batch: {batch.stage}.", 3.0)
                return True
            if name == "roasting":
                if session is not None:
                    session.say(
                        "Pilih tingkat sangrai: [1] LIGHT, "
                        "[2] MEDIUM, [3] DARK." if batch.stage == "dried"
                        else "Batch belum kering. Jemur dulu.", 4.0)
                return True
            if name == "packaging":
                if batch.stage != "roasted":
                    if session is not None:
                        session.say("Hanya kopi sangrai yang dikemas.", 3.0)
                    return True
                if session is not None:
                    session.packaged_ids &= {
                        id(item) for item in self.game.state.batches}
                    if id(batch) in session.packaged_ids:
                        session.say("Batch ini sudah dikemas.", 3.0)
                        return True
                    session.packaged_ids.add(id(batch))
                    session.packaged += 1
                    session.say("Kemasan ditambahkan ke gudang (visual).", 3.0)
                return True
            if name == "storage":
                if session is not None:
                    session.say(f"{session.packaged} kemasan di gudang.", 3.0)
                return True
        except ValueError as exc:
            if session is not None:
                session.say(str(exc), 4.0)
            return True
        return False

    def roast(self, level: str) -> None:
        """Sangrai batch kering dengan tingkat pilihan pemain (dari HUD)."""
        session = self.manager.session if self.manager else None
        batch = self._batch()
        try:
            if batch is None:
                raise ValueError("Belum ada batch.")
            self.game.process(batch, "roasted", level)
            self.notify_process("roasted")
        except ValueError as exc:
            if session is not None:
                session.say(str(exc), 4.0)

    def click(self, wx: float, wy: float, player: PlayerState) -> bool:
        node = self.root.hit_test_interactive(wx, wy)
        if node is None or not node.interaction:
            return False
        return self.trigger(node.interaction, player)
