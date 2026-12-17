"""Menu utama: Main Baru, Lanjutkan, Keluar. Koordinat HUD 320x180."""
from __future__ import annotations

import sys

import cairo

from art import colors
from game.hud.ui import T, _rect, _text
from art.pixel import text_width

ITEMS = (("new", "MAIN BARU"), ("continue", "LANJUTKAN"), ("quit", "KELUAR"))
if sys.platform == "emscripten":  # browser: tab ditutup sendiri
    ITEMS = ITEMS[:2]
PAUSE_ITEMS = (("resume", "LANJUTKAN"), ("menu", "KE MENU UTAMA"))
BTN_X, BTN_W, BTN_H, BTN_Y, BTN_STEP = 115, 90, 16, 92, 21


def button_rect(i: int) -> tuple[int, int, int, int]:
    return BTN_X, BTN_Y + i * BTN_STEP, BTN_W, BTN_H


def item_at(x: float, y: float, items=ITEMS) -> int | None:
    for i in range(len(items)):
        bx, by, bw, bh = button_rect(i)
        if bx <= x < bx + bw and by <= y < by + bh:
            return i
    return None


def main_items(has_save: bool) -> tuple[tuple[str, str], ...]:
    """Tanpa simpanan, tombol LANJUTKAN tidak ditampilkan sama sekali."""
    return ITEMS if has_save else tuple(i for i in ITEMS if i[0] != "continue")


def move(selected: int, step: int, items=ITEMS) -> int:
    """Panah atas/bawah, berputar di ujung daftar."""
    return (selected + step) % len(items)


def draw_menu(ctx: cairo.Context, selected: int, note: str = "",
              items=ITEMS) -> None:
    paused = items is PAUSE_ITEMS
    if paused:  # jeda: dunia tetap terlihat tapi digelapkan
        ctx.set_source_rgba(0.05, 0.04, 0.03, 0.55)
        ctx.paint()
        title = "JEDA"
    else:
        title = "KOPITANI TYCOON"
    # Judul dengan bayangan.
    for dx, dy, color in ((1, 1, colors.PX_OUTLINE), (0, 0, T.gold)):
        _text(ctx, title, (320 - text_width(title, px=2)) // 2 + dx,
              52 + dy, 9, color)
    sub = "PERMAINAN DIJEDA" if paused else "PETANI KOPI LUMAJANG"
    _rect(ctx, 96, 60, 128, 11, T.wood, 0.9)
    _text(ctx, sub, (320 - text_width(sub)) // 2, 68, 6, T.light)
    for i, (_, label) in enumerate(items):
        x, y, w, h = button_rect(i)
        chosen = i == selected
        if chosen:
            _rect(ctx, x - 2, y - 2, w + 4, h + 4, T.gold)
        _rect(ctx, x, y, w, h, T.panel)
        text = ("> " + label + " <") if chosen else label
        _text(ctx, text, x + (w - text_width(text)) // 2, y + 11, 6, T.text)
    hint = note or "PANAH + ENTER ATAU KLIK"
    hint = hint.upper()[:70]
    _text(ctx, hint, (320 - text_width(hint)) // 2, 172, 6,
          T.light)
