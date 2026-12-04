"""Mesin sortir kopi: hopper, saringan bergetar, roller, dua saluran."""
from __future__ import annotations

import math

import cairo

from docs import colors as C
from . import common as D
from . import coffee_materials as M


def draw_sorting_machine(ctx: cairo.Context, x: float, y: float,
                         shake: float = 0.0, roller_angle: float = 0.0,
                         running: bool = False, t: float = 0.0,
                         grades: dict[str, int] | None = None,
                         scale: float = 1.0) -> None:
    """Mesin sortir 120x195; x,y adalah sudut kiri-atas."""
    grades = grades or {"A": 1, "B": 1, "C": 1}
    total = max(1, sum(grades.values()))
    reject_ratio = grades.get("C", 0) / total

    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)

    D.ellipse(ctx, 60, 190, 58, 8, C.SHADOW, 0.18)
    # Kaki dan rangka.
    for fx in (16, 90):
        D.rect(ctx, fx, 154, 8, 36, (0.38, 0.40, 0.40))
        D.rect(ctx, fx - 4, 186, 17, 5, (0.48, 0.50, 0.49))
    D.metal(ctx, 4, 58, 112, 104, 6)
    D.rect(ctx, 8, 62, 104, 14, (0.72, 0.74, 0.73), 0.65)

    # Hopper.
    D.poly(ctx, [(24, 0), (82, 0), (72, 58), (34, 58)],
           (0.48, 0.51, 0.52), 1.0, C.OUTLINE, 1.2)
    D.poly(ctx, [(30, 5), (76, 5), (68, 51), (38, 51)],
           (0.30, 0.33, 0.34))
    for i in range(4):
        D.line(ctx, 33 + i * 11, 8, 37 + i * 10, 50,
               (0.60, 0.62, 0.61), 1.0, 0.45)
    # Ceri di hopper.
    for i in range(5):
        M.draw_cherry(ctx, 42 + (i % 3) * 12, 44 - (i // 3) * 8,
                      0.65 + i * 0.06, 3.2)

    # Saringan bergetar.
    ctx.save()
    ctx.translate(shake, 0)
    D.box(ctx, 14, 76, 92, 14, (0.42, 0.44, 0.43), 3)
    for i in range(10):
        D.line(ctx, 18 + i * 9, 78, 18 + i * 9, 88,
               (0.66, 0.68, 0.66), 0.8, 0.65)
    # Ceri berjalan di saringan bila aktif.
    if running:
        for i in range(6):
            phase = (t * 0.55 + i / 6) % 1.0
            px = 18 + phase * 82
            M.draw_cherry(ctx, px, 82 + math.sin(phase * 12) * 1.2,
                          0.55 + i * 0.07, 2.8)
    else:
        for i in range(4):
            M.draw_cherry(ctx, 24 + i * 20, 82, 0.65 + i * 0.08, 2.8)
    # Motor getar.
    D.circle(ctx, 18, 82, 5, (0.34, 0.36, 0.36))
    D.circle(ctx, 18, 82, 2, (0.76, 0.78, 0.75))
    ctx.restore()

    # Roller pemisah.
    ctx.save()
    ctx.translate(99, 112)
    ctx.rotate(roller_angle)
    D.circle(ctx, 0, 0, 13, (0.50, 0.52, 0.53), 1.0, C.OUTLINE, 1.2)
    for i in range(4):
        a = i * math.tau / 4
        D.line(ctx, 0, 0, math.cos(a) * 11, math.sin(a) * 11,
               (0.27, 0.29, 0.30), 2.0)
    ctx.restore()
    D.circle(ctx, 99, 112, 4.5, (0.33, 0.35, 0.36))

    # Saluran baik dan saluran reject.
    D.poly(ctx, [(24, 94), (42, 94), (28, 150), (10, 150)],
           (0.52, 0.36, 0.20), 1.0, C.OUTLINE, 1.0)
    D.poly(ctx, [(78, 94), (96, 94), (112, 150), (94, 150)],
           (0.48, 0.28, 0.22), 1.0, C.OUTLINE, 1.0)
    # Butir di saluran.
    for i in range(4):
        M.draw_cherry(ctx, 18 + i * 4, 108 + i * 10, 0.86, 2.6)
    for i in range(max(1, int(2 + reject_ratio * 4))):
        M.draw_cherry(ctx, 88 + i * 3, 108 + i * 10, 0.38, 2.6)

    # Bak penampung.
    D.box(ctx, 4, 158, 40, 30, (0.46, 0.34, 0.21), 3)
    D.box(ctx, 78, 158, 38, 30, (0.42, 0.28, 0.20), 3)
    for i in range(4):
        M.draw_cherry(ctx, 14 + (i % 2) * 12, 172 + (i // 2) * 7,
                      0.86, 3.0)
    for i in range(3):
        M.draw_cherry(ctx, 88 + (i % 2) * 11, 172 + (i // 2) * 7,
                      0.36, 3.0)

    # Panel indikator.
    D.box(ctx, 42, 62, 42, 11, (0.20, 0.22, 0.22), 3)
    D.circle(ctx, 49, 67.5, 3.2, (0.30, 0.78, 0.34) if running
             else (0.52, 0.52, 0.50))
    if running:
        D.circle(ctx, 49, 67.5, 5.5, (0.30, 0.90, 0.38), 0.22)
    D.text(ctx, 58, 71, "SORTIR", 5.5, (0.82, 0.84, 0.78))

    # Label.
    D.text(ctx, 60, 196, "MESIN SORTIR", 6.2, (0.91, 0.88, 0.78),
           True, "center")
    ctx.restore()
