"""Aplikasi desktop: aksi game Bagian A + render Scene Graph Bagian B.

Pycairo menggambar setiap frame; pygame membuka jendela OpenGL dan
menampilkan frame sebagai tekstur. Jalankan: python app.py (data asli
data/processed) atau python app.py --dummy (data contoh). Versi web
(Pyodide, lihat web/) memakai loop yang sama tanpa OpenGL.
"""
from __future__ import annotations

import argparse
import asyncio
import os
import subprocess
import sys
import time
from math import isfinite
from pathlib import Path

WEB = sys.platform == "emscripten"  # Pyodide di browser (web/index.html)


def _ensure_dependencies() -> None:
    """Cukup ``python app.py``: bila pygame/pycairo/PyOpenGL belum ada di
    Python ini, siapkan ``.venv`` (sekali saja) lalu jalankan ulang di sana."""
    try:
        import cairo, OpenGL, pygame  # noqa: F401, E401
        return
    except ImportError:
        pass
    root = Path(__file__).resolve().parent
    venv = root / ".venv"
    python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if Path(sys.prefix).resolve() == venv.resolve():
        raise SystemExit("Dependensi di .venv tidak lengkap. Jalankan: "
                         f"{python} -m pip install -r requirements.txt")
    probe = "import cairo, OpenGL, pygame"
    if not python.exists():
        print("Menyiapkan .venv (sekali saja)...", flush=True)
        subprocess.check_call([sys.executable, "-m", "venv", str(venv)])
    if subprocess.call([str(python), "-c", probe],
                       stderr=subprocess.DEVNULL) != 0:
        print("Memasang dependensi dari requirements.txt...", flush=True)
        if subprocess.call([str(python), "-m", "pip", "install", "-r",
                            str(root / "requirements.txt")]) != 0:
            raise SystemExit("Gagal memasang dependensi. pycairo butuh "
                             "library cairo: di macOS jalankan "
                             "'brew install cairo pkg-config', lalu ulangi.")
    os.execv(str(python), [str(python), str(root / "app.py"), *sys.argv[1:]])


if __name__ == "__main__":
    _ensure_dependencies()

from game.core.data_loader import load_config, load_records  # noqa: E402
from game.core.formulas import Config
from game.core.logic import Game
from game.hud.renderer import Renderer
from game.scenes.scene_manager import SceneManager
from game.core.session import Session
from game.core import clock as clock_mod
from game.hud import hotbar, menu, sales, ui
from game.core import save

_RENDERER = Renderer()


def render_frame(game: Game, show_data: bool = False, tooltip: str = "",
                 manager: SceneManager | None = None, debug: bool = False,
                 session: Session | None = None) -> bytes:
    if manager is None:
        session = session or Session()
        manager = SceneManager(game, session)
    return _RENDERER.render(game, manager, show_data, tooltip, debug, session)


def _valid_click(x, y) -> None:
    if (any(isinstance(v, bool) or not isinstance(v, (int, float))
            or not isfinite(v) for v in (x, y))
            or not 0 <= x < 320 or not 0 <= y < 180):
        raise ValueError("koordinat klik harus dalam kanvas 320x180")


def _press(manager: SceneManager, button: tuple[str, str, str]) -> None:
    """Jalankan tombol mesin pabrik lewat aturan scene yang sama."""
    _label, action, note = button
    if note:
        manager.session.say(note[0].upper() + note[1:] + ".", 3.0)
        return
    kind, _, arg = action.partition(":")
    if kind == "factory":
        manager.scenes["factory"].trigger(arg, manager.player)
    elif kind == "roast":
        manager.scenes["factory"].roast(arg)


def press_number(game: Game, manager: SceneManager, number: int) -> None:
    """Angka 1-7: tombol mesin bila tampil (pabrik), selain itu slot hotbar."""
    if manager.session.sales_open:
        sales.select(game, manager.session, number - 1)
        return
    buttons = ui.bar_buttons(game, manager.active_name,
                             manager.session.batch_index)
    if number <= len(buttons):
        _press(manager, buttons[number - 1])
    else:
        hotbar.select(game, manager.session, number - 1)


def handle_click(game: Game, x: float, y: float, show_data: bool,
                 manager: SceneManager | None = None,
                 session: Session | None = None) -> bool:
    """Klik di HUD 320x180; kembalikan status panel data."""
    _valid_click(x, y)
    if manager is None:
        manager = SceneManager(game, session or Session())
    session = manager.session
    if session.sales_open:
        sales.click(game, session, x, y)
        return show_data
    if ui._inside(x, y, ui.DATA_BTN):
        return not show_data
    if ui._inside(x, y, ui.BAG_BTN):
        session.inventory_open = not session.inventory_open
        return show_data
    if ui._inside(x, y, ui.HOTBAR_TOGGLE):
        session.hotbar_hidden = not session.hotbar_hidden
        return show_data
    if session.inventory_open:
        slot = ui.bag_slot_at(x, y)
        if slot is not None:
            hotbar.select(game, session, slot)
            return show_data
    if not session.hotbar_hidden:
        slot = ui.hotbar_slot_at(x, y)
        if slot is not None:
            hotbar.select(game, session, slot)
            return show_data
    button = ui.context_button_at(game, manager.active_name,
                                  session.batch_index, x, y)
    if button is not None:
        _press(manager, button)
        return show_data
    manager.click(x * 3, y * 3)  # klik dunia (koordinat layar 960x540)
    return show_data


def tooltip_at(game: Game, x: float, y: float,
               manager: SceneManager | None = None) -> str:
    _valid_click(x, y)
    if ui._inside(x, y, ui.DATA_BTN):
        return "Klik untuk lihat data dan sumber"
    if ui._inside(x, y, ui.BAG_BTN):
        return "Buka/tutup tas (E)"
    if manager is None:
        return ""
    if manager.session.sales_open:
        return sales.tooltip_at(game, manager.session, x, y)
    if ui._inside(x, y, ui.HOTBAR_TOGGLE):
        return ("Tampilkan toolbar (H)" if manager.session.hotbar_hidden
                else "Sembunyikan toolbar (H)")
    slot = (ui.bag_slot_at(x, y) if manager.session.inventory_open
            else None)
    if slot is None and not manager.session.hotbar_hidden:
        slot = ui.hotbar_slot_at(x, y)
    if slot is not None:
        return hotbar.item_name(game, hotbar.bag(game)[slot])
    button = ui.context_button_at(game, manager.active_name,
                                  manager.session.batch_index, x, y)
    if button is not None:
        return f"{button[0]}: {button[2]}" if button[2] else button[0]
    return manager.hover(x * 3, y * 3)


_KEY_MAP = {
    "arrowleft": "left", "a": "left", "left": "left",
    "arrowright": "right", "d": "right", "right": "right",
    "arrowup": "up", "w": "up", "up": "up",
    "arrowdown": "down", "s": "down", "down": "down",
    "left shift": "run", "right shift": "run", "shift": "run",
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


async def run(records, config: Config, region_id: str, month: int,
              data_name: str = "processed",
              save_path: Path = save.DEFAULT_PATH) -> None:
    """Jendela desktop: Pycairo menggambar frame, OpenGL menampilkannya.
    Di web frame langsung di-blit ke canvas. Mulai di menu utama; simpan
    otomatis tiap hari baru dan saat keluar."""
    import pygame

    def new_game():
        g = Game(records, config, region_id, month)
        return g, SceneManager(g, Session())

    # Latar menu: kebun asli dengan langit berputar satu hari tiap 40 detik.
    backdrop_game, backdrop = new_game()
    backdrop.player.teleport(470, backdrop.active.spawn[1])
    game, manager = backdrop_game, backdrop
    session = manager.session
    renderer = Renderer()
    show_data, tooltip = False, ""
    has_save = save_path.exists()
    in_menu, selected, note, menu_time = True, int(has_save), "", 0.0
    paused = False  # menu jeda (Esc) di tengah permainan
    last_day = None

    def store() -> None:
        """Simpan progres; musim selesai = progres dihapus."""
        nonlocal has_save, note
        try:
            if game.state.finished:
                save_path.unlink(missing_ok=True)
                has_save = False
                return
            save.save(save_path, game, manager, data_name)
            has_save = True
        except OSError as exc:
            session.say(f"Gagal menyimpan: {exc}", 6.0)
            note = f"Gagal menyimpan: {exc}"

    def end_season() -> None:
        """Tombol KE MENU UTAMA di layar akhir musim."""
        nonlocal in_menu, selected, note
        store()  # musim selesai: simpanan dihapus, LANJUTKAN hilang
        in_menu, selected = True, 0
        note = "Musim selesai. Progres dihapus, mulai MAIN BARU."

    def choose(i: int) -> bool:
        """Jalankan tombol menu/jeda; False = keluar dari aplikasi."""
        nonlocal game, manager, session, in_menu, paused, note, last_day
        nonlocal show_data, selected
        action = (menu.PAUSE_ITEMS if paused
                  else menu.main_items(has_save))[i][0]
        if action == "quit":
            return WEB  # browser: tidak ada KELUAR, tab ditutup sendiri
        if action == "resume":
            paused = False
            return True
        if action == "menu":
            store()
            paused, in_menu, selected = False, True, 1
            note = "Tersimpan. Pilih LANJUTKAN untuk kembali."
            return True
        if action == "continue":
            try:
                game, manager = save.load(save_path, records, config,
                                          data_name)
            except ValueError as exc:
                note = str(exc)
                return True
        else:
            game, manager = new_game()
            manager.session.tutorial_step = 0  # main baru = tutorial
            manager.session.say("Selamat datang di kebun! Ikuti penanda "
                                "emas dan tujuan di kanan atas.", 6.0)
        session, in_menu, show_data = manager.session, False, False
        last_day = game.state.day
        return True

    pygame.init()
    if WEB:  # canvas 960x540; CSS yang memperbesar (web/index.html)
        screen = pygame.display.set_mode(SIZE)
    else:
        import logging
        # PyOpenGL memperingatkan numpy yang tidak dipakai; sembunyikan derau.
        logging.getLogger("OpenGL").setLevel(logging.ERROR)
        from OpenGL import GL
        pygame.display.set_mode(SIZE, pygame.OPENGL | pygame.DOUBLEBUF
                                | pygame.RESIZABLE)
    pygame.display.set_caption("KopiTani Tycoon")
    box = _letterbox(*pygame.display.get_window_size())

    if not WEB:
        # [GRAFKOM] Frame Cairo (ARGB32 = BGRA di memori little-endian)
        # diunggah ke satu tekstur OpenGL; filter NEAREST menjaga piksel tajam.
        texture = GL.glGenTextures(1)
        GL.glBindTexture(GL.GL_TEXTURE_2D, texture)
        for param in (GL.GL_TEXTURE_MIN_FILTER, GL.GL_TEXTURE_MAG_FILTER):
            GL.glTexParameteri(GL.GL_TEXTURE_2D, param, GL.GL_NEAREST)
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8, SIZE[0], SIZE[1],
                        0, GL.GL_BGRA, GL.GL_UNSIGNED_BYTE, None)
        GL.glEnable(GL.GL_TEXTURE_2D)
        GL.glClearColor(0.0, 0.0, 0.0, 1.0)

    clock = pygame.time.Clock()
    running = True
    while running:
        started = time.perf_counter()
        # Browser: tick tanpa batas (SDL_Delay memblokir tab); jeda frame
        # diberikan lewat asyncio.sleep di akhir loop.
        dt = min(0.25, clock.tick(0 if WEB else 30) / 1000.0)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                if not in_menu:
                    store()
                running = False
            elif event.type in (pygame.VIDEORESIZE,
                                pygame.WINDOWSIZECHANGED):
                box = _letterbox(*pygame.display.get_window_size())
            elif in_menu or paused:
                items = (menu.PAUSE_ITEMS if paused
                         else menu.main_items(has_save))
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        selected = menu.move(selected, -1, items)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        selected = menu.move(selected, 1, items)
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE,
                                       pygame.K_KP_ENTER):
                        running = choose(selected)
                    elif event.key == pygame.K_ESCAPE:
                        if paused:
                            paused = False  # Esc lagi = lanjut main
                        else:
                            running = WEB
                elif event.type in (pygame.MOUSEMOTION,
                                    pygame.MOUSEBUTTONDOWN):
                    point = _to_hud(event.pos, box)
                    i = menu.item_at(*point, items) if point else None
                    if i is not None:
                        selected = i
                        if (event.type == pygame.MOUSEBUTTONDOWN
                                and event.button == 1):
                            running = choose(i)
            elif session.sales_open:
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        sales.move(game, session, -1)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        sales.move(game, session, 1)
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE,
                                       pygame.K_KP_ENTER):
                        sales.sell_selected(game, session)
                    elif event.key == pygame.K_ESCAPE:
                        sales.close(session)
                    elif pygame.K_1 <= event.key <= pygame.K_9:
                        sales.select(game, session, event.key - pygame.K_1)
                elif event.type == pygame.MOUSEWHEEL:
                    sales.move(game, session, -event.y)
                elif event.type == pygame.WINDOWFOCUSLOST:
                    session.keys.clear()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    point = _to_hud(event.pos, box)
                    if point is not None:
                        sales.click(game, session, *point)
                        tooltip = ""
                elif event.type == pygame.MOUSEMOTION:
                    point = _to_hud(event.pos, box)
                    tooltip = (sales.tooltip_at(game, session, *point)
                               if point else "")
            elif session.cutscene > 0:
                # Cutscene: input game diabaikan; tombol aksi melewatinya.
                if event.type == pygame.KEYDOWN and event.key in (
                        pygame.K_f, pygame.K_SPACE, pygame.K_RETURN,
                        pygame.K_ESCAPE):
                    session.cutscene = 0.0
                session.keys.clear()
            elif game.state.finished:
                # Layar akhir musim: hanya tombol KE MENU UTAMA.
                point = (_to_hud(event.pos, box) if event.type
                         == pygame.MOUSEBUTTONDOWN and event.button == 1
                         else None)
                if ((event.type == pygame.KEYDOWN and event.key in (
                        pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE,
                        pygame.K_f, pygame.K_ESCAPE))
                        or (point and ui._inside(*point, ui.FINISH_BTN))):
                    end_season()
                session.keys.clear()
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                session.keys.clear()  # Esc: jeda, jam berhenti
                paused, selected = True, 0
            elif event.type == pygame.WINDOWFOCUSLOST:
                session.keys.clear()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F9:
                    session.debug = not session.debug
                elif event.key == pygame.K_SPACE:
                    manager.player.jump()
                elif event.key == pygame.K_f:
                    manager.interact()
                elif pygame.K_1 <= event.key <= pygame.K_7:
                    press_number(game, manager, event.key - pygame.K_0)
                elif event.key == pygame.K_t:
                    session.tutorial_hidden = not session.tutorial_hidden
                elif event.key == pygame.K_h:
                    session.hotbar_hidden = not session.hotbar_hidden
                elif event.key in (pygame.K_e, pygame.K_i):
                    session.inventory_open = not session.inventory_open
                else:
                    apply_move(manager, {"key": pygame.key.name(event.key),
                                         "down": True})
            elif event.type == pygame.KEYUP:
                apply_move(manager, {"key": pygame.key.name(event.key),
                                     "down": False})
            elif event.type == pygame.MOUSEWHEEL:
                # Roda mouse menggeser slot hotbar (seperti Terraria).
                if not session.hotbar_hidden:
                    slot = ((session.hotbar_slot - event.y)
                            % hotbar.HOTBAR_SIZE)
                    hotbar.select(game, session, slot)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                point = _to_hud(event.pos, box)
                if point is not None:
                    try:
                        show_data = handle_click(game, *point, show_data,
                                                 manager, session)
                    except ValueError as exc:
                        session.say(str(exc), 4.0)
                    tooltip = ""
            elif event.type == pygame.MOUSEMOTION:
                point = _to_hud(event.pos, box)
                tooltip = tooltip_at(game, *point, manager) if point else ""

        if in_menu:
            menu_time += dt
            backdrop.session.clock = clock_mod.DAY_START + (menu_time * 30) % (
                clock_mod.DAY_END - clock_mod.DAY_START - 30)
            backdrop.update(dt, set())
            frame = renderer.render_surface(
                backdrop_game, backdrop, session=backdrop.session,
                menu=(selected, note, menu.main_items(has_save)))
        elif paused:
            frame = renderer.render_surface(
                game, manager, session=session,
                menu=(selected, "", menu.PAUSE_ITEMS))
        else:
            manager.update(dt, session.keys)
            if game.state.day != last_day:  # simpan otomatis tiap hari baru
                last_day = game.state.day
                store()
            frame = renderer.render_surface(game, manager, show_data, tooltip,
                                            session.debug, session)
        if WEB:
            screen.blit(pygame.image.frombuffer(frame.get_data(), SIZE,
                                                "BGRA"), (0, 0))
            pygame.display.flip()
            await asyncio.sleep(max(0.0, 1 / 30 - (time.perf_counter()
                                                   - started)))
            continue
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


async def main(argv: list[str] | None = None) -> None:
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
    await run(records, load_config(root / "config.json"), region, month,
              root.name)


if __name__ == "__main__":
    asyncio.run(main())
