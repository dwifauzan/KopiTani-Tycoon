"""Menu utama: Main Baru, Lanjutkan, Keluar. Koordinat HUD 320x180."""
from __future__ import annotations

import cairo

from art import colors
from game.hud.ui import T, _rect, _text
from art.pixel import text_width

ITEMS = (("new", "MAIN BARU"), ("continue", "LANJUTKAN"), ("quit", "KELUAR"))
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


def enabled(i: int, has_save: bool, items=ITEMS) -> bool:
    return items[i][0] != "continue" or has_save


def move(selected: int, step: int, has_save: bool, items=ITEMS) -> int:
    """Panah atas/bawah, melompati tombol yang mati."""
    for _ in range(len(items)):
        selected = (selected + step) % len(items)
        if enabled(selected, has_save, items):
            return selected
    return selected


def draw_menu(ctx: cairo.Context, selected: int, has_save: bool,
              note: str = "", items=ITEMS) -> None:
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
        on = enabled(i, has_save, items)
        chosen = i == selected and on
        if chosen:
            _rect(ctx, x - 2, y - 2, w + 4, h + 4, T.gold)
        _rect(ctx, x, y, w, h, T.panel if on else T.wood,
              1.0 if on else 0.7)
        text = ("> " + label + " <") if chosen else label
        _text(ctx, text, x + (w - text_width(text)) // 2, y + 11, 6,
              T.text if on else T.light)
    hint = note or "PANAH + ENTER ATAU KLIK"
    hint = hint.upper()[:70]
    _text(ctx, hint, (320 - text_width(hint)) // 2, 172, 6,
          T.light)
