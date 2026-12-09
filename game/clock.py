"""Jam harian: 06:00 sampai 02:00, fase waktu, dan warna langit/cahaya.

Waktu disimpan sebagai menit sejak 00:00 hari ini (boleh > 1440 lewat
tengah malam). Semua fungsi murni agar mudah dites.
"""
from __future__ import annotations

import math

DAY_START = 6 * 60          # bangun pukul 06:00
DAY_END = 26 * 60           # pukul 02:00: petani pingsan kelelahan
SECONDS_PER_MINUTE = 0.7    # 1 hari permainan (20 jam) = 14 menit nyata
BEDTIME = 18 * 60           # kasur baru bisa dipakai mulai senja (anti spam)

PHASES = ((23 * 60, "TENGAH MALAM"), (19 * 60, "MALAM"),
          (17 * 60 + 30, "SENJA"), (15 * 60, "SORE"), (10 * 60, "SIANG"),
          (5 * 60, "PAGI"), (0, "TENGAH MALAM"))

# Jam -> (langit atas, langit cakrawala, cahaya dunia). Diinterpolasi linear.
_KEYS = (
    (6.0, (0.33, 0.38, 0.66), (0.99, 0.66, 0.56), (0.82, 0.74, 0.82)),
    (7.5, (0.38, 0.62, 0.92), (0.82, 0.91, 0.99), (1.00, 1.00, 1.00)),
    (12.0, (0.24, 0.54, 0.95), (0.62, 0.84, 1.00), (1.00, 1.00, 1.00)),
    (16.0, (0.32, 0.55, 0.88), (0.96, 0.86, 0.66), (1.00, 0.96, 0.90)),
    (18.0, (0.32, 0.27, 0.56), (1.00, 0.50, 0.30), (1.00, 0.78, 0.64)),
    (19.0, (0.12, 0.11, 0.30), (0.58, 0.30, 0.46), (0.62, 0.56, 0.76)),
    (21.0, (0.04, 0.05, 0.15), (0.12, 0.16, 0.34), (0.40, 0.44, 0.64)),
    (24.0, (0.02, 0.02, 0.07), (0.06, 0.08, 0.20), (0.30, 0.34, 0.52)),
    (26.0, (0.02, 0.02, 0.07), (0.06, 0.08, 0.20), (0.30, 0.34, 0.52)),
)


def phase(minute: float) -> str:
    hour_minute = minute % 1440
    return next(name for start, name in PHASES if hour_minute >= start)


def hhmm(minute: float) -> str:
    m = int(minute) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def _mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _sample(minute: float, slot: int):
    hour = min(max(minute / 60.0, _KEYS[0][0]), _KEYS[-1][0])
    for lo, hi in zip(_KEYS, _KEYS[1:]):
        if hour <= hi[0]:
            return _mix(lo[slot], hi[slot], (hour - lo[0]) / (hi[0] - lo[0]))
    return _KEYS[-1][slot]


def sky(minute: float) -> tuple[tuple, tuple]:
    """Warna langit (atas, cakrawala)."""
    return _sample(minute, 1), _sample(minute, 2)


def light(minute: float) -> tuple[float, float, float]:
    """Pengali warna dunia (1,1,1 = siang penuh)."""
    return _sample(minute, 3)


def night(minute: float) -> float:
    """0 siang .. 1 malam pekat: kecerahan bintang & lampu jendela.
    Bintang muncul saat senja dan memudar saat pagi."""
    hour = minute / 60.0
    if hour < 7.0:
        return max(0.0, (7.0 - hour) / 1.0 * 0.7)
    return min(1.0, max(0.0, (hour - 18.0) / 1.5))


def _arc(progress: float) -> tuple[float, float] | None:
    if not 0.0 <= progress <= 1.0:
        return None
    return 60 + 840 * progress, 360 - 250 * math.sin(math.pi * progress)


def sun(minute: float) -> tuple[float, float] | None:
    """Posisi layar matahari (05:30 terbit kiri, 18:30 terbenam kanan)."""
    return _arc((minute - 330) / (18.5 * 60 - 330))


def moon(minute: float) -> tuple[float, float] | None:
    """Bulan terbit 18:00, puncak sekitar 00:00, terbenam 06:30."""
    if minute < 12 * 60:  # pagi hari = lanjutan malam sebelumnya
        minute += 1440
    return _arc((minute - 18 * 60) / (12.5 * 60))
