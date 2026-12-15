"""Trailer gameplay ±45 detik (960x540, 30 fps) untuk halaman itch.io.

Game asli dimainkan dengan input berskrip, tiap frame dirender Pycairo,
lalu dikodekan ffmpeg. Jalankan dari akar repository::

    python tools/trailer.py

Butuh ffmpeg di PATH (atau ``pip install imageio-ffmpeg``).
Hasil: ``docs/images/trailer.mp4``.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import cairo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from art.pixel.font import text_px
from game.core import clock
from game.core.data_loader import load_config, load_records
from game.core.logic import Game
from game.core.session import Session
from game.hud import cutscene, sales
from game.hud.renderer import Renderer
from game.scenes.scene_manager import SceneManager
from tools.trailer_music import render as render_music

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"  # data asli Lumajang, sama seperti app.py
OUT = ROOT / "docs" / "images" / "trailer.mp4"
FPS = 30
DT = 1.0 / FPS
GOLD, RED, WHITE = (1.0, 0.84, 0.42), (0.95, 0.36, 0.22), (1.0, 1.0, 1.0)
SHADOW = (0.15, 0.07, 0.02)
TEAM = ("Abin Mohammad Syafrial", "Muhammad Dwi Fauzan",
        "Achmed Ghofar Anis Putra Rusbandi")
LECTURER = "Gama Wisnu Fajarianto, S.Kom., M.Kom."


def _ffmpeg() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    import imageio_ffmpeg  # cadangan bila ffmpeg sistem tidak ada
    return imageio_ffmpeg.get_ffmpeg_exe()


class Director:
    """Jalankan game frame demi frame dan kirim tiap frame ke ffmpeg."""

    def __init__(self, pipe) -> None:
        self.pipe = pipe
        records = load_records(DATA / "regions.json")
        region, month = sorted(records)[0]
        self.game = Game(records, load_config(DATA / "config.json"),
                         region, month)
        self.session = Session(help_visible=False, hotbar_hidden=True)
        self.manager = SceneManager(self.game, self.session)
        self.renderer = Renderer()
        self.caption = ""
        self.frames = 0

    def frame(self, keys: frozenset[str] = frozenset(), overlay=None) -> None:
        self.manager.update(DT, set(keys))
        surface = self.renderer.render_surface(
            self.game, self.manager, session=self.session)
        ctx = cairo.Context(surface)
        if self.caption:
            ctx.set_source_rgba(0.08, 0.04, 0.02, 0.75)
            ctx.rectangle(0, 470, 960, 56)
            ctx.fill()
            text_px(ctx, 480, 507, self.caption, GOLD, 26, align="center",
                    shadow=SHADOW)
        if overlay:
            overlay(ctx)
        surface.flush()
        self.pipe.write(bytes(surface.get_data()))
        self.frames += 1

    def wait(self, seconds: float, overlay=None) -> None:
        for _ in range(round(seconds * FPS)):
            self.frame(overlay=overlay)

    def walk_to(self, x: float, run: bool = False) -> None:
        player = self.manager.player
        key = "right" if x > player.x else "left"
        keys = frozenset({key, "run"} if run else {key})
        for _ in range(FPS * 8):
            if (player.x >= x) == (key == "right"):
                break
            self.frame(keys)

    def card(self, title: str, subtitle: str, seconds: float) -> None:
        """Judul besar di atas layar yang digelapkan."""
        def overlay(ctx: cairo.Context) -> None:
            ctx.set_source_rgba(0.06, 0.03, 0.02, 0.72)
            ctx.paint()
            text_px(ctx, 480, 255, title, GOLD, 72, align="center",
                    shadow=SHADOW)
            text_px(ctx, 480, 315, subtitle, WHITE, 28, align="center",
                    shadow=SHADOW, bold=False)
        caption, self.caption = self.caption, ""
        self.wait(seconds, overlay)
        self.caption = caption


def credits(d: Director, seconds: float) -> None:
    """Kredit tim dan dosen pengampu."""
    def overlay(ctx: cairo.Context) -> None:
        ctx.set_source_rgba(0.06, 0.03, 0.02, 0.85)
        ctx.paint()
        text_px(ctx, 480, 110, "TIM PENGEMBANG", GOLD, 34, align="center",
                shadow=SHADOW)
        for row, name in enumerate(TEAM):
            text_px(ctx, 480, 160 + row * 40, name, WHITE, 28,
                    align="center", shadow=SHADOW, bold=False)
        text_px(ctx, 480, 330, "DOSEN PENGAMPU", GOLD, 34, align="center",
                shadow=SHADOW)
        text_px(ctx, 480, 380, LECTURER, WHITE, 28, align="center",
                shadow=SHADOW, bold=False)
        text_px(ctx, 480, 445, "Final Project Grafika Komputer 2026", RED,
                22, align="center", shadow=SHADOW)
        text_px(ctx, 480, 478, "Informatika, Universitas Jember", WHITE, 22,
                align="center", shadow=SHADOW)
    d.caption = ""
    d.wait(seconds, overlay)


def plot_x(index: int) -> float:
    return 20 + index * 58 + 24


def shoot(d: Director) -> None:
    game, session, manager = d.game, d.session, d.manager
    outdoor = manager.scenes["outdoor"]
    manager.switch("outdoor")
    manager.player.teleport(300, 474)
    session.clock = 7 * 60

    d.card("KOPITANI TYCOON", "Dari kebun sampai secangkir kopi", 3.0)

    # 1. Tanam: cangkul, bibit, siram di tiga petak.
    d.caption = "Cangkul, tanam, dan siram kebunmu"
    for index in range(3):
        d.walk_to(plot_x(index) + 10)
        for slot, action in ((0, "till"), (3, "plant:Robusta"), (1, "water")):
            session.hotbar_slot = slot
            outdoor.plot_command(index, action)
            d.wait(0.5)

    # Cuaca dari kabar pagi (dipaksa agar pasti tampil di trailer).
    game.state.event, session.clock = "hujan", 7 * 60 + 30
    d.caption = "Hujan pagi menyiram kebun otomatis"
    d.wait(3.0)
    game.state.event, session.clock = "terik", 12 * 60
    d.caption = "Hari terik: jemuran kopi lebih cepat kering"
    d.wait(2.5)

    # 2. Waktu berjalan: langit siang ke malam, kopi tumbuh dan berbuah.
    d.caption = "Siang berganti malam, kopi tumbuh berbuah"
    days = 0
    while game.ripeness(0) < game.config.grade_red_at and days < 60:
        game.advance_day()
        for index in range(3):
            try:
                game.care(index, "water")
            except ValueError:  # sudah tersiram hujan / sudah berbuah
                pass
        days += 1
    steps = FPS * 5
    for i in range(steps):  # satu putaran langit 06:00 -> 01:30 dalam 5 detik
        session.clock = clock.DAY_START + (clock.DAY_END - 30
                                           - clock.DAY_START) * i / steps
        d.frame()
    session.clock = 8 * 60

    # 3. Panen ceri merah.
    d.caption = "Petik ceri merah untuk mutu terbaik"
    for index in range(3):
        d.walk_to(plot_x(index) + 10)
        outdoor.plot_command(index, "harvest")
        d.wait(0.6)

    # 4. Pabrik: sortir, kupas, jemur, sangrai, kemas.
    d.walk_to(627, run=True)
    manager.switch("factory")
    factory = manager.scenes["factory"]
    d.caption = "Sortir, kupas, fermentasi, jemur"
    for step in ("sorting", "processing", "processing"):
        factory.trigger(step, manager.player)
        d.wait(2.2)
    batch = factory._batch()
    while game.state.day < batch.ready_day:
        game.advance_day()
    factory.trigger("processing", manager.player)
    d.wait(2.0)
    d.caption = "Sangrai sesuai selera pembeli, lalu kemas"
    factory.roast("medium")
    d.wait(3.0)
    factory.trigger("packaging", manager.player)
    d.wait(2.0)

    # 5. Jual di stand.
    factory.trigger("exit", manager.player)
    d.caption = "Jual di stand, festival, atau pasar gelap"
    d.walk_to(876, run=True)
    sales.open_menu(game, session, "stand")
    d.wait(1.5)
    sales.sell_selected(game, session)
    d.wait(1.5)
    sales.close(session)

    # 6. Dimensi festival.
    outdoor._warp("festival", "Festival kopi dan pasar gelap terbuka.")
    d.caption = "Festival malam penuh pembeli"
    d.wait(0.5)
    d.walk_to(manager.player.x + 320)
    d.wait(0.5)

    # 7. Dimensi Sang Penguasa: cutscene lalu arena kuis.
    manager.switch("outdoor")
    d.caption = ""
    outdoor._warp("boss", "Kamu melangkah ke dimensi Sang Penguasa.")
    d.wait(cutscene.BOSS_INTRO)
    d.caption = "Kalahkan Sang Penguasa dengan ilmu kopi"
    d.walk_to(manager.player.x + 200)
    d.wait(1.5)

    credits(d, 4.0)
    d.card("KOPITANI TYCOON", "Main sekarang  -  Windows | macOS | Linux", 2.5)


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = _ffmpeg()
    with tempfile.TemporaryDirectory() as tmp:
        silent, music = Path(tmp) / "video.mp4", Path(tmp) / "music.wav"
        # Cairo ARGB32 = BGRA di memori little-endian.
        proc = subprocess.Popen(
            [ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo",
             "-pix_fmt", "bgra", "-s", "960x540", "-r", str(FPS), "-i", "-",
             "-vf", "scale=1920:1080:flags=neighbor", "-c:v", "libx264",
             "-pix_fmt", "yuv420p", "-crf", "18", str(silent)],
            stdin=subprocess.PIPE)
        director = Director(proc.stdin)
        try:
            shoot(director)
        finally:
            proc.stdin.close()
            proc.wait()
        seconds = director.frames / FPS
        render_music(seconds, music)
        subprocess.run(
            [ffmpeg, "-y", "-loglevel", "error", "-i", str(silent),
             "-i", str(music), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
             "-shortest", "-movflags", "+faststart", str(OUT)], check=True)
    print(f"{OUT} ({seconds:.1f} detik)")

if __name__ == "__main__":
    main()
