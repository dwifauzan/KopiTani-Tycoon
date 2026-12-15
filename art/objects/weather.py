"""Cuaca kebun dari kabar pagi (``GameState.event``): hujan dan terik.

Hanya visual; efek aturannya (siram otomatis, jemur lebih cepat) ada di
``game.core.logic``. Kekuatan cuaca 0..1 mengikuti jam agar muncul dan reda
perlahan.
"""
from __future__ import annotations

import math

import cairo

from art.objects import common as D

RAIN = (0.70, 0.80, 0.95)
STORM_SKY = (0.42, 0.47, 0.56)
HEAT = (1.0, 0.78, 0.40)


def _ramp(minute: float, start: float, peak: float, end: float,
          fade: float) -> float:
    """0 sebelum ``start``, naik ke 1 di ``peak``, turun ke 0 di ``end``."""
    if minute < start or minute > end:
        return 0.0
    if minute < peak:
        return (minute - start) / max(1.0, peak - start)
    return min(1.0, (end - minute) / fade)


def rain_strength(event: str, minute: float) -> float:
    """Hujan semalam masih turun pagi hari, reda menjelang 11:00."""
    return _ramp(minute, 0, 0, 11 * 60, 90) if event == "hujan" else 0.0


def heat_strength(event: str, minute: float) -> float:
    """Terik memuncak siang (12:00) dan reda sore."""
    return (_ramp(minute, 8 * 60, 12 * 60, 17 * 60, 150)
            if event == "terik" else 0.0)


def draw_sky_weather(ctx: cairo.Context, width: float, height: float,
                     rain: float, heat: float) -> None:
    """Lapisan langit: mendung kelabu saat hujan, silau hangat saat terik."""
    if rain > 0:
        D.rect(ctx, 0, 0, width, height, STORM_SKY, 0.55 * rain)
    if heat > 0:
        D.rect(ctx, 0, 0, width, height, HEAT, 0.22 * heat)
        # [GRAFKOM] Gradien radial ADD: silau matahari tanpa menutup langit.
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_ADD)
        glow = cairo.RadialGradient(width * 0.5, 60, 0, width * 0.5, 60,
                                    width * 0.7)
        glow.add_color_stop_rgba(0, *HEAT, 0.55 * heat)
        glow.add_color_stop_rgba(1, *HEAT, 0.0)
        ctx.set_source(glow)
        ctx.paint()
        ctx.restore()


def draw_rain(ctx: cairo.Context, x0: float, width: float, ground: float,
              t: float, strength: float) -> None:
    """Tetes hujan miring jatuh + cipratan di tanah (koordinat dunia)."""
    if strength <= 0:
        return
    D.rect(ctx, x0, 0, width, ground + 80, STORM_SKY, 0.16 * strength)
    count = int(150 * strength)
    fall = ground + 40
    for i in range(count):
        speed = 520 + (i * 37) % 160
        y = (i * 131 + t * speed) % fall - 20
        x = x0 + (i * 89 + (i * i) % 53) % width - y * 0.18
        alpha = (0.45 + (i % 3) * 0.15) * strength
        for k in range(3):  # garis miring 3 piksel = tetes pixel art
            D.rect(ctx, x - k * 2, y + k * 4, 2, 4, RAIN, alpha)
        if y > ground - 14:
            D.rect(ctx, x - 4, ground - 2, 2, 2, RAIN, alpha)
            D.rect(ctx, x + 4, ground - 2, 2, 2, RAIN, alpha)


def draw_heat(ctx: cairo.Context, x0: float, width: float, ground: float,
              t: float, strength: float) -> None:
    """Hawa panas: rona hangat + garis fatamorgana bergelombang di atas tanah."""
    if strength <= 0:
        return
    D.rect(ctx, x0, 0, width, ground + 80, HEAT, 0.12 * strength)
    for row in range(4):
        y = ground - 18 - row * 14
        for i in range(0, int(width), 24):
            wave = math.sin(t * 3.0 + i * 0.05 + row * 1.3)
            if wave > 0.4:
                D.rect(ctx, x0 + i + wave * 6, y + wave * 2, 12, 2,
                       (1.0, 0.95, 0.80), 0.45 * strength * wave)
