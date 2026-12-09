"""Cutscene masuk Dimensi Sang Penguasa (ruang layar 960x540).

Linimasa dibaca dari ``elapsed`` (detik sejak mulai) sehingga deterministik:
kilat portal -> bilah sinematik -> guncangan + cahaya boss -> kartu judul
diketik huruf demi huruf -> bilah ditarik kembali.
"""
from __future__ import annotations

import math

import cairo

from art import pixel

BOSS_INTRO = 4.5  # detik; bisa dilewati dengan F / Spasi / Enter / Esc
TITLE = "SANG PENGUASA"
SUBTITLE = "Penjaga Rahasia Kopi Nusantara"
_GLOW = (0.88, 0.27, 0.48)
_GOLD = (0.95, 0.78, 0.44)
_CREAM = (0.95, 0.91, 0.82)


def _ramp(value: float, start: float, end: float) -> float:
    """0 sebelum ``start``, 1 sesudah ``end``, halus di antaranya."""
    k = min(1.0, max(0.0, (value - start) / (end - start)))
    return k * k * (3 - 2 * k)


def shake(elapsed: float) -> tuple[float, float]:
    """[GRAFKOM] Translasi guncangan layar: amplitudo meluruh 0.6-2.0 s."""
    if not 0.6 <= elapsed <= 2.0:
        return 0.0, 0.0
    amp = 7.0 * (1.0 - (elapsed - 0.6) / 1.4)
    return (round(math.sin(elapsed * 61.0) * amp),
            round(math.cos(elapsed * 47.0) * amp * 0.6))


def draw_boss_intro(ctx: cairo.Context, elapsed: float,
                    boss_x: float = 780.0) -> None:
    """Overlay cutscene di atas dunia; HUD disembunyikan pemanggil."""
    w, h = 960, 540
    out = _ramp(elapsed, BOSS_INTRO - 0.6, BOSS_INTRO)  # penutupan

    # Vinyet gelap: fokus ke tengah arena.
    vignette = cairo.RadialGradient(w / 2, h / 2, 160, w / 2, h / 2, 620)
    vignette.add_color_stop_rgba(0, 0, 0, 0, 0)
    vignette.add_color_stop_rgba(1, 0.03, 0.0, 0.05, 0.75 * (1 - out))
    ctx.set_source(vignette)
    ctx.paint()

    # Cahaya boss berdenyut saat dunia berguncang.
    glow = _ramp(elapsed, 0.6, 1.4) * (1 - out)
    if glow:
        pulse = 0.6 + 0.4 * math.sin(elapsed * 9.0)
        halo = cairo.RadialGradient(boss_x, 300, 10, boss_x, 300, 260)
        halo.add_color_stop_rgba(0, *_GLOW, 0.55 * glow * pulse)
        halo.add_color_stop_rgba(1, *_GLOW, 0)
        ctx.set_source(halo)
        ctx.paint()

    # Bilah sinematik masuk lalu keluar.
    bar = 72 * _ramp(elapsed, 0.0, 0.6) * (1 - out)
    ctx.set_source_rgb(0.02, 0.01, 0.03)
    ctx.rectangle(0, 0, w, bar)
    ctx.rectangle(0, h - bar, w, bar)
    ctx.fill()

    # Kartu judul: garis emas melebar, judul diketik, subjudul memudar.
    card = _ramp(elapsed, 1.2, 1.6) * (1 - out)
    if card:
        cy = 250
        span = 300 * _ramp(elapsed, 1.2, 1.9)
        for y in (cy - 46, cy + 22):
            ctx.set_source_rgba(*_GOLD, 0.8 * card)
            ctx.rectangle(w / 2 - span, y, span * 2, 2)
            ctx.fill()
        shown = TITLE[:int(len(TITLE) * _ramp(elapsed, 1.3, 2.3) + 0.999)]
        for dx, dy, color in ((3, 3, (0.08, 0.0, 0.08)), (0, 0, _GLOW)):
            pixel.text(ctx, w / 2 + dx, cy + dy, shown, color,
                       align="center", px=6, alpha=card)
        sub = _ramp(elapsed, 2.3, 2.8) * (1 - out)
        if sub:
            pixel.text(ctx, w / 2, cy + 46, SUBTITLE, _CREAM,
                       align="center", px=3, alpha=sub)
    if bar > 30:
        pixel.text(ctx, w - 24, h - 26, "F  lewati", _CREAM,
                   align="right", px=2, alpha=0.55 * (1 - out))

    # Kilat portal di awal menutupi pergantian scene.
    flash = 1.0 - _ramp(elapsed, 0.0, 0.5)
    if flash:
        ctx.set_source_rgba(0.96, 0.86, 1.0, flash)
        ctx.paint()
