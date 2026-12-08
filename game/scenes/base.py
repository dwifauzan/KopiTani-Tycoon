"""Dasar scene Bagian B: pergerakan pemain, zona interaksi, highlight."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Iterable, Optional

import cairo

from assets_b import common as D
from assets_c.assets import draw_farmer
from docs import colors as C
from game import clock
from game.scene_graph import Node
from game.session import Session


VIEW_W = 960.0  # lebar layar dalam unit world
JUMP_SPEED = 360.0  # kecepatan awal lompat (unit/detik): puncak ~46 unit
GRAVITY = 1400.0


@dataclass
class PlayerState:
    x: float = 120.0
    y: float = 474.0
    facing: int = 1
    moving: bool = False
    bob: float = 0.0
    z: float = 0.0   # tinggi lompatan di atas tanah; y tetap garis tanah
    vz: float = 0.0

    def teleport(self, x: float, y: float, facing: int = 1) -> None:
        self.x = float(x)
        self.y = float(y)
        self.facing = 1 if facing >= 0 else -1
        self.moving = False
        self.z = self.vz = 0.0

    def jump(self) -> bool:
        """Mulai lompat bila sedang di tanah (Spasi)."""
        if self.z > 0 or self.vz > 0:
            return False
        self.vz = JUMP_SPEED
        return True

    def fall(self, dt: float) -> None:
        """[GRAFKOM] Translasi vertikal: gerak parabola dengan gravitasi."""
        if self.z <= 0 and self.vz <= 0:
            return
        self.vz -= GRAVITY * dt
        self.z = max(0.0, self.z + self.vz * dt)
        if self.z == 0.0:
            self.vz = 0.0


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
    foot_offset: float = 0.0  # geser visual kaki ke garis tanah scene
    time: float = 0.0
    watering_until: float = -1.0  # pose menyiram aktif sampai waktu ini
    manager: object = None
    world_x: tuple[float, float] = (0.0, VIEW_W)  # batas kiri/kanan dunia
    daylight: float = 1.0  # 1 = luar ruang; < 1 = lampu dalam ruang meredam malam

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
        self.player_node.ty = player.y - player.z
        self.player_node.z = player.y
        self.player_node.sx = player.facing
        self.player_node.sy = 1.0
        self.player_node.visible = True

    def update(self, dt: float, player: PlayerState,
               keys: set[str]) -> None:
        self.time += dt
        # Hanya izinkan pergerakan kiri-kanan menggunakan "left"/"right" (A/D)
        dx = (1 if "right" in keys else 0) - (1 if "left" in keys else 0)
        dy = 0  # Nonaktifkan pergerakan ke-atas/ke-bawah
        if dx != 0:
            x = player.x + dx * self.speed * dt
            x0, y0, x1, y1 = self.walk_bounds
            player.x = max(x0, min(x1, x))
            player.facing = 1 if dx > 0 else -1
            player.moving = True
            player.bob = abs(math.sin(self.time * 11.0)) * 2.0
        else:
            player.moving = False
            player.bob = 0.0
        player.fall(dt)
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
        player = getattr(self.manager, "player", None)
        moving = bool(player and player.moving)
        z = player.z if player else 0.0
        # Siklus jalan 4 frame (~8 fps) seperti sprite sheet referensi;
        # di udara kaki tetap terbuka (frame 1).
        frame = 1 if z > 0 else int(self.time * 8.0) % 4 if moving else 0
        # Bayangan tetap di tanah dan mengecil saat petani makin tinggi.
        shrink = max(0.4, 1.0 - z / 80.0)
        D.ellipse(ctx, 0, self.foot_offset + z, 12 * shrink, 3 * shrink,
                  C.SHADOW, 0.25 * shrink)
        draw_farmer(ctx, 0, self.foot_offset, 1.0,
                    watering=self.time < self.watering_until, frame=frame)

    def _draw_highlight(self, ctx: cairo.Context) -> None:
        if self.manager is None or self.manager.session is None:
            return
        target = self.nearest(self.manager.player)
        if target is None:
            return
        blink = int(self.time * 3.0) % 2
        x, y = target.center
        # Selalu di atas kepala petani (titik interaksi interior ada di lantai).
        player = self.manager.player
        y = min(y, player.y + self.foot_offset - 52 - player.z)
        # Panah penunjuk memantul + label bergaya papan pixel.
        D.arrow(ctx, x, y - 4 + blink * 2, 8, C.PX_GOLD, "down")
        label = f"[F] {target.label}"
        width = len(label) * 8 + 14
        cam = self.camera()
        x = max(cam + width / 2 + 4, min(cam + VIEW_W - 4 - width / 2, x))
        D.box(ctx, x - width / 2, y - 36, width, 20, C.UI_PANEL, 4)
        D.text(ctx, x, y - 21, label, 6, C.UI_TEXT, True, "center")

    def camera(self) -> float:
        """X kiri layar: kamera terkunci ke pemain, berhenti di batas dunia."""
        x0, x1 = self.world_x
        player = getattr(self.manager, "player", None)
        target = (player.x if player else x0) - VIEW_W / 2
        cam = max(x0, min(x1 - VIEW_W, target))
        return round(cam / 2) * 2  # tetap di grid piksel (P = 2)

    def minute(self) -> float:
        session = getattr(self.manager, "session", None)
        return session.clock if session else clock.DAY_START + 360

    def draw_sky(self, ctx: cairo.Context, cam: float, minute: float) -> None:
        """Override: langit (ruang layar), di belakang dunia."""

    def draw_lights(self, ctx: cairo.Context, minute: float) -> None:
        """Override: cahaya malam (koordinat dunia), tidak ikut diredupkan."""

    def render(self, ctx: cairo.Context) -> None:
        cam, minute = self.camera(), self.minute()
        self.draw_sky(ctx, cam, minute)
        # [GRAFKOM] Dunia dirender ke grup, lalu dikalikan warna cahaya jam
        # (OPERATOR_MULTIPLY) dengan mask alfa grup: langit tetap utuh.
        ctx.push_group()
        ctx.translate(-cam, 0)
        self.highlight_node.visible = False
        self.root.render(ctx, (cam, cam + VIEW_W))
        self.highlight_node.visible = True
        world = ctx.pop_group()
        ctx.set_source(world)
        ctx.paint()
        tint = tuple(1 - (1 - c) * self.daylight
                     for c in clock.light(minute))
        if min(tint) < 0.999:
            ctx.save()
            ctx.set_operator(cairo.OPERATOR_MULTIPLY)
            ctx.set_source_rgb(*tint)
            ctx.mask(world)
            ctx.restore()
        ctx.save()
        ctx.translate(-cam, 0)
        self.draw_lights(ctx, minute)
        self.highlight_node.render(ctx)
        ctx.restore()

    def nodes(self) -> Iterable[Node]:
        return self.root.walk()

    def node_count(self) -> int:
        return self.root.count()
