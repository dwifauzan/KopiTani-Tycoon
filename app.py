"""Aplikasi desktop: aksi game Bagian A + render Scene Graph Bagian B.

Pycairo menggambar setiap frame; pygame membuka jendela OpenGL dan
menampilkan frame sebagai tekstur. Jalankan: python app.py --dummy
"""
from __future__ import annotations

import argparse
from math import isfinite
from pathlib import Path

from game.data_loader import load_config, load_records
from game.formulas import Config
from game.logic import Game
from game.renderer import Renderer
from game.scene_manager import SceneManager
from game.session import Session
from game import ui

_RENDERER = Renderer()


def render_frame(game: Game, selected_plot: int | None, show_data: bool,
                 tooltip: str = "", manager: SceneManager | None = None,
                 debug: bool = False,
                 session: Session | None = None) -> bytes:
    if manager is None:
        session = session or Session()
        manager = SceneManager(game, session)
    return _RENDERER.render(game, manager, selected_plot, show_data,
                            tooltip, debug, session)


def _plot_index(x: float, count: int) -> int | None:
    offset = x - ui.CHIP_X
    index = int(offset // ui.CHIP_STEP)
    if offset >= 0 and offset % ui.CHIP_STEP <= ui.CHIP_W and index < count:
        return index
    return None


def _button_at(game: Game, manager: SceneManager, x: float,
               selected_plot: int | None) -> tuple[str, str, str] | None:
    buttons = ui.bar_buttons(game, manager.active_name, selected_plot)
    offset = x - ui.BTN_X
    index = int(offset // ui.BTN_STEP)
    if offset >= 0 and offset % ui.BTN_STEP <= ui.BTN_W and index < len(buttons):
        return buttons[index]
    return None


def _valid_click(x, y) -> None:
    if (any(isinstance(v, bool) or not isinstance(v, (int, float))
            or not isfinite(v) for v in (x, y))
            or not 0 <= x < 320 or not 0 <= y < 180):
        raise ValueError("koordinat klik harus dalam kanvas 320x180")


def _press(game: Game, manager: SceneManager, selected_plot: int | None,
           button: tuple[str, str, str]) -> None:
    """Jalankan tombol HUD lewat aturan scene yang sama dengan Spasi."""
    _label, action, note = button
    if note:
        manager.session.say(note[0].upper() + note[1:] + ".", 3.0)
        return
    kind, _, arg = action.partition(":")
    if kind in ("plant", "water", "fertilize", "harvest"):
        manager.scenes["outdoor"].plot_command(selected_plot, kind,
                                               arg or "Robusta")
    elif kind == "factory":
        manager.scenes["factory"].trigger(arg, manager.player)
    elif kind == "roast":
        manager.scenes["factory"].roast(arg)


def handle_click(game: Game, x: float, y: float,
                 selected_plot: int | None, show_data: bool,
                 manager: SceneManager | None = None,
                 session: Session | None = None) -> tuple[int | None, bool]:
    _valid_click(x, y)
    if manager is None:
        manager = SceneManager(game, session or Session())
    session = manager.session

    # Toggle panel data di bar atas.
    if 277 <= x and y < 16:
        return selected_plot, not show_data

    # Chip petak.
    if 16 <= y < 32:
        index = _plot_index(x, len(game.state.plots))
        if index is not None:
            session.selected_plot = index
            return index, show_data

    # Bar aksi bawah.
    if y >= ui.BAR_Y:
        button = _button_at(game, manager, x, selected_plot)
        if button is not None:
            _press(game, manager, selected_plot, button)
        return session.selected_plot, show_data

    # Klik dunia (koordinat 320x180 dikali 3).
    manager.click(x * 3, y * 3)
    return session.selected_plot, show_data


def tooltip_at(game: Game, x: float, y: float,
               manager: SceneManager | None = None) -> str:
    _valid_click(x, y)
    if 277 <= x and y < 16:
        return "Klik untuk lihat data dan sumber"
    if 16 <= y < 32:
        index = _plot_index(x, len(game.state.plots))
        if index is not None:
            plot = game.state.plots[index]
            care = [w for w, done in (("disiram", plot.watered),
                                      ("dipupuk", plot.fertilized)) if done]
            return (f"Petak {index + 1}: {plot.variety or 'kosong'}, "
                    f"{ui.plot_word(game, index).lower()}"
                    + (f", {' & '.join(care)}" if care else ""))
    if manager is None:
        return ""
    if y >= ui.BAR_Y:
        button = _button_at(game, manager, x, manager.session.selected_plot)
        if button is None:
            return ""
        return f"{button[0]}: {button[2]}" if button[2] else button[0]
    return manager.hover(x * 3, y * 3)


_KEY_MAP = {
    "arrowleft": "left", "a": "left", "left": "left",
    "arrowright": "right", "d": "right", "right": "right",
    "arrowup": "up", "w": "up", "up": "up",
    "arrowdown": "down", "s": "down", "down": "down",
}


def apply_move(manager: SceneManager, command: dict) -> None:
    session = manager.session
    if "key" in command:
        key = str(command["key"]).lower()
        direction = _KEY_MAP.get(key)
        if direction is None:
            return
        if command.get("down", True):
            session.keys.add(direction)
        else:
            session.keys.discard(direction)
        return
    if "keys" in command and isinstance(command["keys"], list):
        session.keys = {_KEY_MAP[str(k).lower()] for k in command["keys"]
                        if str(k).lower() in _KEY_MAP}
        return
    dx = float(command.get("dx", 0))
    dy = float(command.get("dy", 0))
    scene = manager.active
    x0, y0, x1, y1 = scene.walk_bounds
    manager.player.x = max(x0, min(x1, manager.player.x + dx * 18))
    manager.player.y = max(y0, min(y1, manager.player.y + dy * 18))
    if dx:
        manager.player.facing = 1 if dx > 0 else -1
    scene.sync_player(manager.player)


# ------------------------------------------------------------ pygame + OpenGL
SIZE = (960, 540)


def _letterbox(width: int, height: int) -> tuple[int, int, int, int]:
    """Area 16:9 terbesar di jendela (x, y dari kiri-atas, w, h)."""
    scale = min(width / SIZE[0], height / SIZE[1])
    w, h = int(SIZE[0] * scale), int(SIZE[1] * scale)
    return (width - w) // 2, (height - h) // 2, w, h


def _to_hud(pos: tuple[int, int],
            box: tuple[int, int, int, int]) -> tuple[float, float] | None:
    """Posisi mouse jendela -> koordinat HUD 320x180 (None bila di luar)."""
    x, y, w, h = box
    hx, hy = (pos[0] - x) * 320 / w, (pos[1] - y) * 180 / h
    return (hx, hy) if 0 <= hx < 320 and 0 <= hy < 180 else None


def run(records, config: Config, region_id: str, month: int) -> None:
    """Jendela desktop: Pycairo menggambar frame, OpenGL menampilkannya."""
    import pygame
    from OpenGL import GL

    game = Game(records, config, region_id, month)
    manager = SceneManager(game, Session())
    session = manager.session
    renderer = Renderer()
    show_data, tooltip = False, ""

    pygame.init()
    pygame.display.set_mode(SIZE, pygame.OPENGL | pygame.DOUBLEBUF
                            | pygame.RESIZABLE)
    pygame.display.set_caption("KopiTani Tycoon")
    box = _letterbox(*pygame.display.get_window_size())

    # [GRAFKOM] Frame Cairo (ARGB32 = BGRA di memori little-endian) diunggah
    # ke satu tekstur OpenGL; filter NEAREST menjaga piksel tetap tajam.
    texture = GL.glGenTextures(1)
    GL.glBindTexture(GL.GL_TEXTURE_2D, texture)
    for param in (GL.GL_TEXTURE_MIN_FILTER, GL.GL_TEXTURE_MAG_FILTER):
        GL.glTexParameteri(GL.GL_TEXTURE_2D, param, GL.GL_NEAREST)
    GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8, SIZE[0], SIZE[1], 0,
                    GL.GL_BGRA, GL.GL_UNSIGNED_BYTE, None)
    GL.glEnable(GL.GL_TEXTURE_2D)
    GL.glClearColor(0.0, 0.0, 0.0, 1.0)

    clock = pygame.time.Clock()
    running = True
    while running:
        dt = min(0.25, clock.tick(30) / 1000.0)
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                    event.type == pygame.KEYDOWN
                    and event.key == pygame.K_ESCAPE):
                running = False
            elif event.type in (pygame.VIDEORESIZE,
                                pygame.WINDOWSIZECHANGED):
                box = _letterbox(*pygame.display.get_window_size())
            elif event.type == pygame.WINDOWFOCUSLOST:
                session.keys.clear()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F9:
                    session.debug = not session.debug
                elif event.key == pygame.K_SPACE:
                    manager.interact()
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    # Angka 1-3 = tombol bar bawah (tanpa mouse).
                    i = event.key - pygame.K_1
                    session.selected_plot, show_data = handle_click(
                        game, ui.BTN_X + i * ui.BTN_STEP + 1, 166,
                        session.selected_plot, show_data, manager, session)
                else:
                    apply_move(manager, {"key": pygame.key.name(event.key),
                                         "down": True})
            elif event.type == pygame.KEYUP:
                apply_move(manager, {"key": pygame.key.name(event.key),
                                     "down": False})
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                point = _to_hud(event.pos, box)
                if point is not None:
                    try:
                        session.selected_plot, show_data = handle_click(
                            game, *point, session.selected_plot, show_data,
                            manager, session)
                    except ValueError as exc:
                        session.say(str(exc), 4.0)
                    tooltip = ""
            elif event.type == pygame.MOUSEMOTION:
                point = _to_hud(event.pos, box)
                tooltip = tooltip_at(game, *point, manager) if point else ""

        manager.update(dt, session.keys)
        frame = renderer.render_surface(game, manager, session.selected_plot,
                                        show_data, tooltip, session.debug,
                                        session)
        GL.glTexSubImage2D(GL.GL_TEXTURE_2D, 0, 0, 0, SIZE[0], SIZE[1],
                           GL.GL_BGRA, GL.GL_UNSIGNED_BYTE,
                           bytes(frame.get_data()))
        win_h = pygame.display.get_window_size()[1]
        x, y, w, h = box
        GL.glViewport(0, 0, *pygame.display.get_window_size())
        GL.glClear(GL.GL_COLOR_BUFFER_BIT)
        GL.glViewport(x, win_h - y - h, w, h)  # OpenGL: asal di kiri-bawah
        GL.glBegin(GL.GL_QUADS)
        for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
            GL.glTexCoord2f(u, v)
            GL.glVertex2f(u * 2 - 1, 1 - v * 2)
        GL.glEnd()
        pygame.display.flip()
    pygame.quit()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="KopiTani Tycoon (desktop)")
    parser.add_argument("--dummy", action="store_true",
                        help="pakai data contoh di data/dummy")
    parser.add_argument("--region", help="id wilayah (default: pertama)")
    parser.add_argument("--month", type=int, help="bulan 1-12")
    args = parser.parse_args(argv)
    root = (Path(__file__).resolve().parent / "data"
            / ("dummy" if args.dummy else "processed"))
    records = load_records(root / "regions.json")
    options = sorted(records)
    region = args.region or options[0][0]
    month = args.month or next(m for r, m in options if r == region)
    if (region, month) not in records:
        choices = ", ".join(f"{r} bulan {m}" for r, m in options)
        raise SystemExit(f"Data {region} bulan {month} tidak ada. "
                         f"Pilihan: {choices}")
    run(records, load_config(root / "config.json"), region, month)


if __name__ == "__main__":
    main()
