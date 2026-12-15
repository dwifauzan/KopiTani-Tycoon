"""Musik chiptune orisinal untuk trailer, disintesis tanpa library tambahan.

Lead gelombang kotak, bass segitiga, kick dan hi-hat derau; progresi
C - Am - F - G, 112 BPM, tangga nada pentatonik mayor.
"""
from __future__ import annotations

import math
import random
import wave
from array import array
from pathlib import Path

RATE = 44100
BPM = 112
STEP = 60 / BPM / 2  # satu not 1/8

# Akar akor (MIDI) dan melodi 8 langkah per birama (None = diam).
CHORDS = (48, 45, 41, 43)  # C, Am, F, G
MELODY = (
    (72, None, 76, 79, 81, 79, 76, None),
    (72, None, 69, 72, 76, None, 74, 72),
    (69, None, 72, 74, 77, 76, 74, None),
    (74, None, 79, 77, 76, 74, 72, 74),
    (79, None, 81, 79, 76, None, 72, 74),
    (76, 72, 69, None, 72, 76, 81, None),
    (77, None, 76, 74, 72, None, 69, 72),
    (74, 76, 79, None, 74, None, 79, None),
)


def _hz(note: int) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


def render(seconds: float, path: Path) -> None:
    """Tulis WAV mono 16-bit sepanjang ``seconds`` dengan fade masuk/keluar."""
    total = int(seconds * RATE)
    out = [0.0] * total
    noise = random.Random(7)

    def add(start: float, length: float, fn) -> None:
        i0, n = int(start * RATE), int(length * RATE)
        for i in range(n):
            if i0 + i >= total:
                return
            out[i0 + i] += fn(i / RATE, i / n)

    steps = int(seconds / STEP) + 1
    for s in range(steps):
        t0 = s * STEP
        bar, pos = divmod(s, 8)
        root = CHORDS[bar % 4]
        note = MELODY[bar % 8][pos]
        intro = bar < 2  # dua birama pertama tanpa lead
        if note is not None and not intro:
            f = _hz(note)
            add(t0, STEP * 0.9, lambda t, p, f=f: 0.16 * (
                1 if (t * f) % 1 < 0.25 else -1) * (1 - p) ** 0.6)
        # Bass segitiga: akar, akar, kuint, akar oktaf.
        b = _hz(root - 12 + (0, 0, 7, 12)[pos // 2])
        add(t0, STEP * 0.95, lambda t, p, f=b: 0.22 * (
            4 * abs((t * f) % 1 - 0.5) - 1) * (1 - p * 0.5))
        if pos in (0, 4):  # kick: sinus turun nada
            add(t0, 0.18, lambda t, p: 0.5 * math.sin(
                2 * math.pi * (110 * t - 120 * t * t)) * (1 - p) ** 2)
        if pos % 2 == 1:  # hi-hat
            add(t0, 0.05, lambda t, p: 0.06 * (noise.random() * 2 - 1)
                * (1 - p))
        if pos == 4 and not intro:  # snare
            add(t0, 0.12, lambda t, p: 0.14 * (noise.random() * 2 - 1)
                * (1 - p) ** 1.5)

    fade_in, fade_out = 0.4 * RATE, 2.5 * RATE
    pcm = array("h")
    for i, v in enumerate(out):
        gain = min(1.0, i / fade_in, (total - i) / fade_out)
        pcm.append(int(max(-1.0, min(1.0, v * gain)) * 30000))
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(pcm.tobytes())


if __name__ == "__main__":
    render(20.0, Path("trailer_music.wav"))
