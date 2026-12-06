"""Dimensi Sang Penguasa: boss besar yang dikalahkan lewat urutan rune.

Teka-teki memakai ``Game.boss_input`` sehingga aturan, hadiah, dan progres
tersimpan di Game State. Scene hanya menampilkan ramalan, rune, dan umpan
balik visual.
"""
from __future__ import annotations

import math

import cairo

from assets_b import common as D
from assets_b.dimensions import (draw_boss_backdrop, draw_boss_entity,
                                 draw_brazier, draw_dimension_gate, draw_rune,
                                 draw_rune_track, draw_seals)
from assets_c.assets import GROUND_Y
from docs import colors as C
from game.scene_graph import Node
from game.scenes.base import Interaction, PlayerState, Scene
from game.scenes.gates import EAST_RETURN


class BossScene(Scene):
    name = "boss"
    title = "Dimensi Sang Penguasa"

    WORLD_W = 960.0
    RETURN_X = 80.0
    BRAZIERS = (190.0, 360.0, 530.0)
    ALTAR_X = 650.0
    BOSS_X = 780.0

    def __init__(self, game) -> None:
        self.game = game
        self.flash_rune = -1
        self.flash_until = 0.0
        self.celebrate_until = 0.0
        self.error_until = 0.0
        self.hint_until = 0.0
        super().__init__(
            name="boss", title="Dimensi Sang Penguasa",
            walk_bounds=(60.0, 474.0, self.WORLD_W - 50.0, 474.0),
            spawn=(120.0, 474.0), foot_offset=GROUND_Y - 474.0,
            world_x=(0.0, self.WORLD_W), daylight=0.0)

    def build(self) -> None:
        self.root.add(Node(
            "BossBackdrop", z=0,
            draw_fn=lambda ctx: draw_boss_backdrop(
                ctx, self.WORLD_W, GROUND_Y, self.time)))
        self.root.add(Node(
            "BossSeals", z=18, kind="animated", tx=self.BOSS_X, ty=0,
            draw_fn=lambda ctx: draw_seals(
                ctx, 0, 208, self.game.state.boss_stage, self.time)))
        self.root.add(Node(
            "BossEntity", z=20, kind="animated", tx=self.BOSS_X,
            ty=GROUND_Y,
            draw_fn=lambda ctx: draw_boss_entity(
                ctx, 0, 0, self.time, self.game.state.boss_stage,
                self.game.state.boss_defeated)))
        self.root.add(Node(
            "BossHints", z=800, kind="animated", tx=self.BOSS_X, ty=0,
            draw_fn=self._draw_hints))

        for i, x in enumerate(self.BRAZIERS):
            self.root.add(Node(
                f"RuneBrazier[{i}]", z=24, kind="animated", tx=x,
                ty=GROUND_Y, bounds=(-20, -82, 20, 0),
                interaction=f"rune:{i}", label=f"Nyalakan rune {i + 1}",
                draw_fn=lambda ctx, i=i: draw_brazier(
                    ctx, 0, 0, i, self._rune_lit(i), self.time)))

        self.root.add(Node(
            "BossAltar", z=23, tx=self.ALTAR_X, ty=GROUND_Y,
            bounds=(-32, -58, 32, 0), interaction="boss_altar",
            label="Baca ramalan",
            draw_fn=self._draw_altar))
        self.root.add(Node(
            "BossReturn", z=26, tx=self.RETURN_X, ty=GROUND_Y,
            bounds=(-42, -120, 42, 0), interaction="boss_return",
            label="Kembali ke kebun",
            draw_fn=lambda ctx: draw_dimension_gate(
                ctx, 0, 0, "KEBUN", C.PX_RUNE, self.time)))

    # -------------------------------------------------------------- interaksi
    def interactions(self, player: PlayerState) -> list[Interaction]:
        targets = [
            Interaction("boss_return", "Kembali ke kebun",
                        (self.RETURN_X, GROUND_Y - 20), 64),
            Interaction("boss_altar", "Baca ramalan",
                        (self.ALTAR_X, GROUND_Y - 24), 66),
        ]
        for i, x in enumerate(self.BRAZIERS):
            targets.append(Interaction(
                f"rune:{i}", f"Nyalakan rune {i + 1}",
                (x, GROUND_Y - 24), 50))
        return targets

    def trigger(self, name: str, player: PlayerState) -> bool:
        session = self.manager.session if self.manager else None
        if name == "boss_return":
            self.manager.switch("outdoor", spawn=EAST_RETURN)
            return True
        if name == "boss_altar":
            self.hint_until = self.time + 18.0
            if session is not None:
                sequence = self.game.boss_sequence()
                if not sequence:
                    session.say("Altar sunyi. Sang Penguasa sudah tumbang.",
                                5.0)
                else:
                    order = " - ".join(str(rune + 1) for rune in sequence)
                    session.say(
                        f"Ramalan terukir: {order}. Nyalakan rune sesuai "
                        "urutan itu.", 7.0)
            return True
        if name.startswith("rune:"):
            if session is None:
                return True
            index = int(name.split(":", 1)[1])
            before = self.game.state.boss_stage
            try:
                ok, message = self.game.boss_input(index)
            except ValueError as exc:
                session.say(str(exc), 4.0)
                return True
            self.flash_rune = index
            self.flash_until = self.time + (1.4 if ok else 0.55)
            if not ok:
                self.error_until = self.time + 0.6
            elif self.game.state.boss_stage != before:
                self.celebrate_until = self.time + 2.0
                self.hint_until = self.time + 10.0
            session.say(message, 7.0 if self.game.state.boss_defeated else 4.0)
            return True
        return False

    def _rune_lit(self, index: int) -> bool:
        if self.game.state.boss_defeated:
            return True
        if self.time < self.celebrate_until:
            return True
        return index == self.flash_rune and self.time < self.flash_until

    def _draw_hints(self, ctx: cairo.Context) -> None:
        player = self.manager.player if self.manager else None
        near_altar = player is not None and player.x >= 600.0
        reveal = (self.game.state.boss_defeated or near_altar
                  or self.time < self.hint_until)
        draw_rune_track(
            ctx, 0, 166, self.game.boss_sequence(),
            self.game.state.boss_progress, reveal, self.time,
            self.game.state.boss_defeated)

    def _draw_altar(self, ctx: cairo.Context) -> None:
        ctx.save()
        D.ellipse(ctx, 0, 0, 34, 5, C.SHADOW, 0.35)
        D.box(ctx, -30, -26, 60, 26, C.PX_BOSS_ROCK, 4)
        D.box(ctx, -34, -34, 68, 10, C.PX_STONE_DARK, 4)
        D.rect(ctx, -26, -33, 52, 2, C.PX_RUNE_DIM, 0.8)
        for i in range(3):
            draw_rune(ctx, -18 + i * 18, -14, i, C.PX_RUNE_DIM, 3.6, 0.85)
        if self.time < self.hint_until or self.game.state.boss_defeated:
            D.rect(ctx, -24, -46, 48, 10, C.PX_BOSS_GROUND, 0.8)
            D.text(ctx, 0, -38, "RAMALAN", 5, C.PX_RUNE_LIGHT, True,
                   "center")
        ctx.restore()

    def draw_lights(self, ctx: cairo.Context, minute: float) -> None:
        """Ember ungu melayang agar arena terasa hidup."""
        if self.game.state.boss_defeated:
            return
        for i in range(16):
            x = (i * 157 + 60) % self.WORLD_W
            y = 120 + (i * 71) % 280
            drift = math.sin(self.time * 0.8 + i) * 7
            blink = 0.15 + 0.35 * (0.5 + 0.5 * math.sin(
                self.time * 2.0 + i * 1.3))
            D.rect(ctx, x + drift, y, 3, 3, C.PX_BOSS_GLOW, blink)
