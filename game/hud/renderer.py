"""Renderer Bagian B: surface 960x540, traversal scene, HUD, debug."""
from __future__ import annotations

import io
import time
from collections import deque

import cairo

from art.objects import debug_visuals
from art import colors
from game.hud import cutscene
from art.pixel import font
from game.core.session import Session
from art.pixel import P
from game.hud.menu import draw_menu
from game.hud.sales import draw as draw_sales
from game.hud.ui import draw_ui


class Renderer:
    def __init__(self) -> None:
        self.frame_intervals: deque[float] = deque(maxlen=30)
        self.last_frame_at: float | None = None
        self.last_render_ms = 0.0

    def render(self, game, manager, show_data: bool = False,
               tooltip: str = "", debug: bool = False,
               session: Session | None = None) -> bytes:
        """Frame sebagai PNG (preview dan tes)."""
        surface = self.render_surface(game, manager, show_data, tooltip,
                                      debug, session)
        output = io.BytesIO()
        surface.write_to_png(output)
        return output.getvalue()

    def render_surface(self, game, manager, show_data: bool = False,
                       tooltip: str = "",
                       debug: bool = False,
                       session: Session | None = None,
                       menu: tuple | None = None) -> cairo.ImageSurface:
        """Frame 960x540 ARGB32 mentah, siap diunggah sebagai tekstur."""
        session = session or manager.session or Session()
        started = time.perf_counter()
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 960, 540)
        ctx = cairo.Context(surface)
        ctx.set_source_rgb(*colors.SKY_BOTTOM)
        ctx.paint()

        # [GRAFKOM] Dunia dirender di grid pixel art 480x270 tanpa antialias,
        # lalu diperbesar 2x dengan nearest-neighbour agar tiap piksel tajam.
        world = cairo.ImageSurface(cairo.FORMAT_ARGB32, 960 // P, 540 // P)
        wctx = cairo.Context(world)
        wctx.scale(1.0 / P, 1.0 / P)
        wctx.set_antialias(cairo.ANTIALIAS_NONE)
        font.defer()  # teks dunia dicatat, digambar tajam sesudah perbesaran
        try:
            manager.active.render(wctx)
        except BaseException:
            font.cancel()
            raise
        world.flush()
        intro = (session.cutscene > 0 and manager.active_name == "boss"
                 and menu is None)
        elapsed = cutscene.BOSS_INTRO - session.cutscene
        shake = cutscene.shake(elapsed) if intro else (0.0, 0.0)
        ctx.save()
        ctx.translate(*shake)
        ctx.scale(P, P)
        ctx.set_source_surface(world, 0, 0)
        ctx.get_source().set_filter(cairo.FILTER_NEAREST)
        ctx.paint()
        ctx.restore()
        font.flush(ctx, P, shake)

        # [GRAFKOM] HUD 320x180 diskalakan 3x, terpisah dari dunia.
        ctx.save()
        ctx.scale(3, 3)
        if menu is not None:  # (terpilih, ada_simpanan, catatan[, item])
            draw_menu(ctx, *menu)
        elif intro:  # cutscene: HUD disembunyikan
            pass
        else:
            draw_ui(ctx, game, session, show_data, tooltip,
                    message=session.message, debug=debug,
                    scene=manager.active_name)
            draw_sales(ctx, game, session)
        ctx.restore()

        if intro:
            cutscene.draw_boss_intro(ctx, elapsed)

        if debug:
            self._draw_debug(ctx, manager, session, game)

        # Efek fade saat tidur.
        if session.fade > 0:
            alpha = min(1.0, session.fade / 0.5) * 0.65
            ctx.set_source_rgba(0.05, 0.04, 0.03, alpha)
            ctx.paint()

        surface.flush()

        now = time.perf_counter()
        self.last_render_ms = (now - started) * 1000.0
        if self.last_frame_at is not None:
            interval = now - self.last_frame_at
            if 0 < interval < 1.0:
                self.frame_intervals.append(interval)
        self.last_frame_at = now
        if self.frame_intervals:
            average = sum(self.frame_intervals) / len(self.frame_intervals)
            session.fps = 1.0 / average if average > 0 else 0.0
        session.frame_ms = self.last_render_ms
        return surface

    # ------------------------------------------------------------------ debug
    def _draw_debug(self, ctx: cairo.Context, manager, session: Session,
                    game) -> None:
        scene = manager.active
        cam = scene.camera()
        ctx.save()
        ctx.translate(-cam, 0)
        for node in scene.nodes():
            bounds = node.world_bounds()
            if bounds is None or not node.visible:
                continue
            color = ((0.98, 0.62, 0.20) if node.kind == "animated"
                     else (0.35, 0.78, 1.0))
            debug_visuals.draw_bounding_box(
                ctx, bounds, color, node.name if len(node.name) < 18 else "")
        ctx.restore()

        stats = [
            f"scene  : {scene.title} ({scene.name})",
            f"nodes  : {scene.node_count()}",
            f"player : {manager.player.x:.1f}, {manager.player.y:.1f}"
            f" | kamera x {cam:.0f}",
            f"fps    : {session.fps:.1f} | render {session.frame_ms:.1f} ms",
        ]
        if scene.name == "factory":
            units = ",".join(sorted(scene.active_units)) or "-"
            stats.append(
                f"proses : {scene.process_step or 'idle'} | unit: {units}")
        debug_visuals.draw_debug_panel(
            ctx, 10, 52, 430, 24 + len(stats) * 11, stats,
            "DEBUG F9 - SCENE GRAPH")

        # Pohon penuh: setiap node tampil dengan indentasi, posisi world,
        # dan status animasinya.
        rows: list[str] = []
        for node in scene.nodes():
            depth = sum(1 for _ in node.ancestors())
            indent = "  " * depth
            marker = "*" if node.kind == "animated" else "-"
            state = node.anim_state if node.kind == "animated" else ""
            wx, wy = node.world_position()
            rows.append(
                f"{indent}{marker}{node.name[:20]} "
                f"({wx:.0f},{wy:.0f}) {state}")

        columns = max(1, (len(rows) + 39) // 40)
        per_column = (len(rows) + columns - 1) // columns
        for column in range(columns):
            chunk = rows[column * per_column:(column + 1) * per_column]
            if not chunk:
                continue
            height = 26 + len(chunk) * 8.6
            title = ("SCENE TREE" if columns == 1
                     else f"SCENE TREE {column + 1}/{columns}")
            debug_visuals.draw_debug_panel(
                ctx, 10 + column * 305, 132, 298, height, chunk,
                title, line_height=8.6, size=6.5)
