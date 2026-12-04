"""Dasar scene Bagian B: pergerakan pemain, zona interaksi, highlight."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Iterable, Optional

import cairo

from assets_b import common as D
from assets_c.assets import draw_farmer
from docs import colors as C
from game.scene_graph import Node
from game.session import Session


@dataclass
class PlayerState:
    x: float = 120.0
    y: float = 474.0
    facing: int = 1
    moving: bool = False
    bob: float = 0.0

    def teleport(self, x: float, y: float, facing: int = 1) -> None:
        self.x = float(x)
        self.y = float(y)
        self.facing = 1 if facing >= 0 else -1
        self.moving = False


@dataclass
class Interaction:
    name: str
    label: str
    center: tuple[float, float]
    radius: float = 95.0
    action: str = ""
    payload: object = None


@dataclass
class Scene:
    name: str = "scene"
    title: str = "Scene"
    walk_bounds: tuple[float, float, float, float] = (24.0, 48.0, 936.0, 478.0)
    spawn: tuple[float, float] = (120.0, 474.0)
    speed: float = 155.0
    time: float = 0.0
    watering: bool = False
    manager: object = None

    def __post_init__(self) -> None:
        self.game = getattr(self, "game", None)
        self.root = Node(self.name)
        self.player_node = Node(
            "Farmer", kind="animated", z=self.spawn[1],
            bounds=(-17.0, -58.0, 17.0, 5.0), draw_fn=self._draw_player)
        self.root.add(self.player_node)
        self.highlight_node = Node(
            "InteractionHighlight", kind="animated", z=900,
            draw_fn=self._draw_highlight)
        self.root.add(self.highlight_node)
        self.build()

    # --------------------------------------------------------------- lifecycle
    def build(self) -> None:
        """Override: tambahkan node scene."""

    def on_enter(self, player: PlayerState) -> None:
        player.teleport(*self.spawn)

    def sync_player(self, player: PlayerState) -> None:
        self.player_node.tx = player.x
        self.player_node.ty = player.y
        self.player_node.z = player.y
        self.player_node.sx = player.facing
        self.player_node.sy = 1.0
        self.player_node.visible = True

    def update(self, dt: float, player: PlayerState,
               keys: set[str]) -> None:
        self.time += dt
        dx = (1 if "right" in keys else 0) - (1 if "left" in keys else 0)
        dy = (1 if "down" in keys else 0) - (1 if "up" in keys else 0)
        if dx or dy:
            length = math.hypot(dx, dy)
            x = player.x + dx / length * self.speed * dt
            y = player.y + dy / length * self.speed * dt
            x0, y0, x1, y1 = self.walk_bounds
            player.x = max(x0, min(x1, x))
            player.y = max(y0, min(y1, y))
            if dx:
                player.facing = 1 if dx > 0 else -1
            player.moving = True
            player.bob = abs(math.sin(self.time * 11.0)) * 2.0
        else:
            player.moving = False
            player.bob = 0.0
        self.sync_player(player)
        self.update_animations(dt)

    def update_animations(self, dt: float) -> None:
        """Override: animasi mesin/efek."""

    # --------------------------------------------------------------- interaksi
    def interactions(self, player: PlayerState) -> list[Interaction]:
        return []

    def nearest(self, player: PlayerState) -> Optional[Interaction]:
        best: Optional[Interaction] = None
        best_distance = float("inf")
        for target in self.interactions(player):
            distance = math.hypot(target.center[0] - player.x,
                                  target.center[1] - player.y)
            if distance <= target.radius and distance < best_distance:
                best = target
                best_distance = distance
        return best

    def trigger(self, name: str, player: PlayerState) -> bool:
        """Override: jalankan aksi interaksi. True bila aksi dikenali."""
        return False

    def click(self, wx: float, wy: float, player: PlayerState) -> bool:
        node = self.root.hit_test_interactive(wx, wy)
        if node is None or not node.interaction:
            return False
        return self.trigger(node.interaction, player)

    def hover(self, wx: float, wy: float) -> str:
        node = self.root.hit_test_interactive(wx, wy)
        if node is None:
            return ""
        return node.label or node.interaction or ""

    # ------------------------------------------------------------------ gambar
    def _draw_player(self, ctx: cairo.Context) -> None:
        D.ellipse(ctx, 0, 1, 16, 5, C.SHADOW, 0.22)
        draw_farmer(ctx, 0, -self._player_bob, 0.88,
                    watering=self.watering)

    @property
    def _player_bob(self) -> float:
        if self.manager is None:
            return 0.0
        return getattr(self.manager.player, "bob", 0.0)

    def _draw_highlight(self, ctx: cairo.Context) -> None:
        if self.manager is None or self.manager.session is None:
            return
        target = self.nearest(self.manager.player)
        if target is None:
            return
        pulse = 0.5 + 0.5 * math.sin(self.time * 4.0)
        x, y = target.center
        D.ellipse(ctx, x, y + 8, 20 + pulse * 4, 7 + pulse * 1.5,
                  C.UI_GOLD, 0.20 + pulse * 0.18)
        D.ellipse(ctx, x, y + 8, 15, 5, C.UI_GOLD, 0.35,
                  C.UI_GOLD, 1.2)
        label = f"[Spasi] {target.label}"
        width = max(70, len(label) * 5.6)
        D.rounded(ctx, x - width / 2, y - 35, width, 18, 8)
        D.rgb(ctx, (1.0, 0.96, 0.84), 0.94)
        ctx.fill_preserve()
        D.rgb(ctx, C.OUTLINE, 0.7)
        ctx.set_line_width(1.0)
        ctx.stroke()
        D.text(ctx, x, y - 22, label, 7.0, C.UI_TEXT, True, "center")

    def render(self, ctx: cairo.Context) -> None:
        self.root.render(ctx)

    def nodes(self) -> Iterable[Node]:
        return self.root.walk()

    def node_count(self) -> int:
        return self.root.count()
