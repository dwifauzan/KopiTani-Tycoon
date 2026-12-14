"""Overlay HUD Bagian A pada kanvas 320x180, dipanggil renderer Bagian B."""
from __future__ import annotations

import math
import re
import time

import cairo

from art import colors
from game.core import clock, daily
from game.hud import hotbar, tutorial
from game.core.logic import MAX_HEARTS, Game
from game.core.session import Session
from art import pixel
from art.pixel.image import load


def _png(ctx: cairo.Context, name: str, x: float, y: float) -> None:
    """Aset HUD dari assets/png/ui/ (1 piksel PNG = 1 unit HUD)."""
    surface = load(f"ui/{name}")
    ctx.save()
    ctx.set_source_surface(surface, x, y)
    ctx.get_source().set_filter(cairo.FILTER_NEAREST)
    ctx.rectangle(x, y, surface.get_width(), surface.get_height())
    ctx.fill()
    ctx.restore()


class T:
    """Tema HUD hangat & redup (nyaman dilihat lama). ``set_theme`` meredupkan
    panel saat malam agar tidak silau di langit gelap."""
    PANEL_DAY = (0.93, 0.87, 0.76)     # perkamen lembut, bukan putih
    panel = PANEL_DAY
    slot = (0.86, 0.79, 0.67)
    wood = (0.33, 0.23, 0.17)          # kayu kopi
    text = (0.25, 0.18, 0.13)
    light = (0.96, 0.91, 0.82)
    muted = (0.55, 0.46, 0.37)
    accent = (0.72, 0.33, 0.24)        # terakota, bukan merah menyala
    gold = (0.87, 0.66, 0.30)
    good = (0.42, 0.62, 0.30)          # hijau daun untuk uang masuk
    outline = (0.17, 0.12, 0.09)
    # Panel kaca HUD: biru malam tembus pandang, senada dengan slot hotbar.
    glass = (0.09, 0.11, 0.24)
    haze = (0.72, 0.72, 0.82)          # teks sekunder, kontras rendah
    honey = (0.95, 0.78, 0.44)         # aksen hangat di atas kaca gelap
    blush = (0.94, 0.58, 0.50)         # peringatan lembut


def set_theme(night: float) -> None:
    dim = 0.16 * night
    T.panel = colors.darken(T.PANEL_DAY, dim)
    T.slot = colors.darken((0.86, 0.79, 0.67), dim)


def _rect(ctx: cairo.Context, x: int, y: int, w: int, h: int,
          color: colors.Color, alpha: float = 1.0) -> None:
    """Panel pixel lembut: bayangan jatuh, sudut tumpul, sorot & garis."""
    if w < 4 or h < 4:
        colors.set_source(ctx, color, alpha)
        ctx.rectangle(x, y, w, h)
        ctx.fill()
        return
    ctx.set_source_rgba(0.08, 0.05, 0.03, 0.28 * alpha)  # bayangan lembut
    ctx.rectangle(x + 2, y + h, w - 2, 1)
    ctx.rectangle(x + w, y + 2, 1, h - 2)
    ctx.fill()
    colors.set_source(ctx, color, alpha)
    ctx.rectangle(x + 1, y, w - 2, h)
    ctx.rectangle(x, y + 1, w, h - 2)
    ctx.fill()
    colors.set_source(ctx, colors.lighten(color, 0.25), alpha)
    ctx.rectangle(x + 1, y + 1, w - 2, 1)
    ctx.fill()
    colors.set_source(ctx, colors.darken(color, 0.22), alpha)
    ctx.rectangle(x + 1, y + h - 2, w - 2, 1)
    ctx.fill()
    colors.set_source(ctx, T.outline, alpha * 0.85)
    ctx.rectangle(x + 1, y, w - 2, 1)
    ctx.rectangle(x + 1, y + h - 1, w - 2, 1)
    ctx.rectangle(x, y + 1, 1, h - 2)
    ctx.rectangle(x + w - 1, y + 1, 1, h - 2)
    ctx.fill()


def _glass(ctx: cairo.Context, x: int, y: int, w: int, h: int,
           alpha: float = 0.68, edge: colors.Color | None = None) -> None:
    """Panel kaca: sudut tumpul 1 piksel, tepi gelap, sorot tipis di atas.
    Satu gaya untuk semua kartu HUD agar tenang dipandang lama."""
    colors.set_source(ctx, edge or (0.03, 0.04, 0.10), alpha * 1.1
                      if edge is None else 1.0)
    ctx.rectangle(x + 1, y, w - 2, h)
    ctx.rectangle(x, y + 1, w, h - 2)
    ctx.fill()
    colors.set_source(ctx, T.glass, alpha)
    ctx.rectangle(x + 1, y + 1, w - 2, h - 2)
    ctx.fill()
    ctx.set_source_rgba(0.50, 0.55, 0.85, 0.22 * alpha / 0.68)
    ctx.rectangle(x + 2, y + 1, w - 4, 1)
    ctx.fill()


def _text(ctx: cairo.Context, value: str, x: int, y: int, size: int = 7,
          color: colors.Color | None = None) -> None:
    # Ukuran font dikunci ke piksel perangkat agar tetap nyaman saat diskalakan.
    pixel.text(ctx, x, y, value, color or T.text, px=2 if size >= 9 else 1)


def _outlined(ctx: cairo.Context, x: float, y: float, value: str,
              color: colors.Color, align: str = "center") -> None:
    """Teks bergaris tepi gelap 1 piksel layar: terbaca di latar apa pun."""
    d = 1 / 3  # 1 piksel perangkat pada HUD yang diskalakan 3x
    for dx, dy in ((-d, 0), (d, 0), (0, -d), (0, d), (d, d)):
        pixel.text(ctx, x + dx, y + dy, value, T.outline, align=align, px=1)
    pixel.text(ctx, x, y, value, color, align=align, px=1)


_ICONS = {
    "coin": [".ggg.", "gGGgg", "gGggg", "ggggd", ".ddd."],
    "calendar": ["r.r.r", "rrrrr", "wwwww", "wkwkw", "wwwww"],
    "water": ["..b..", ".bbb.", "bbBbb", "bBbbb", ".bbb."],
    "rain": [".www.", "wwwww", ".....", "b.b.b", ".b.b."],
    "fertilizer": [".kkk.", "yyyyy", "yGyGy", "yyyyy", "yyyyy"],
    "temperature": [".w.", ".r.", ".r.", "rrr", "rrr"],
    "star": ["..g..", "ggggg", ".ggg.", ".g.g.", "g...g"],
    "door": ["ddddd", "dwwwd", "dwwwd", "dwwgd", "dwwwd"],
    "sun": ["g.g.g", ".GGG.", "gGGGg", ".GGG.", "g.g.g"],
    "moon": [".gg..", "gg...", "gG...", "gg...", ".gg.."],
}
_ICON_COLORS = {
    "g": colors.PX_GOLD, "G": colors.PX_FLAME_CORE, "d": colors.PX_WOOD_DARK,
    "r": colors.PX_CLOTH_RED, "w": colors.PX_CLOTH_WHITE,
    "k": colors.PX_OUTLINE, "b": colors.PX_GLASS, "B": colors.PX_GLASS_LIGHT,
    "y": colors.PX_BURLAP,
}


def _icon(ctx: cairo.Context, name: str, x: int, y: int) -> None:
    """Ikon pixel 5x5 (1 piksel = 1 unit HUD)."""
    rows = _ICONS.get(name)
    if rows is None:
        return
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch in _ICON_COLORS:
                colors.set_source(ctx, _ICON_COLORS[ch])
                ctx.rectangle(x + 1 + dx, y + 1 + dy, 1, 1)
                ctx.fill()


def _triangle(ctx: cairo.Context, cx: int, cy: int, up: bool,
              color: colors.Color, size: int = 4) -> None:
    """Segitiga kecil untuk tab buka/tutup toolbar."""
    colors.set_source(ctx, color)
    ctx.new_path()
    if up:
        ctx.move_to(cx - size, cy + size // 2)
        ctx.line_to(cx + size, cy + size // 2)
        ctx.line_to(cx, cy - size)
    else:
        ctx.move_to(cx - size, cy - size // 2)
        ctx.line_to(cx + size, cy - size // 2)
        ctx.line_to(cx, cy + size)
    ctx.close_path()
    ctx.fill()


# Tata letak HUD 320x180; dipakai juga oleh app.handle_click agar klik dan
# gambar selalu cocok.
SLOT, SLOT_STEP = 18, 20
HOTBAR_X, HOTBAR_Y = (320 - (hotbar.HOTBAR_SIZE * SLOT_STEP - 2)) // 2, 160
BAG_X, BAG_Y = HOTBAR_X, 67              # grid penyimpanan di atas hotbar
BTN_STEP, BTN_W, BTN_Y = 37, 34, 4       # tombol mesin, tengah atas
DATA_BTN = (290, 4, 26, 12)
BAG_BTN = (260, 4, 28, 12)
HOTBAR_TOGGLE = (242, 160, 18, 18)       # tab sembunyikan/tampilkan toolbar
INV_W = hotbar.HOTBAR_SIZE * SLOT_STEP + 16          # panel tas (PNG ui/)
INV_H = (hotbar.BAG_ROWS - 1) * SLOT_STEP + 37
BOSS_BAR = (134, 2, 124, 26)             # bingkai PNG ui/boss_bar
BOSS_FILL = (21, 9, 95, 9)               # lubang isi, relatif ke BOSS_BAR
FINISH_BTN = (110, 138, 100, 14)         # KE MENU UTAMA di layar akhir musim
MONTHS = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep",
          "Okt", "Nov", "Des")


def _inside(x: float, y: float, box: tuple[int, int, int, int]) -> bool:
    bx, by, bw, bh = box
    return bx <= x < bx + bw and by <= y < by + bh


def hotbar_slot_at(x: float, y: float) -> int | None:
    for i in range(hotbar.HOTBAR_SIZE):
        if _inside(x, y, (HOTBAR_X + i * SLOT_STEP, HOTBAR_Y, SLOT, SLOT)):
            return i
    return None


def bag_slot_at(x: float, y: float) -> int | None:
    storage_slots = hotbar.HOTBAR_SIZE * (hotbar.BAG_ROWS - 1)
    for i in range(storage_slots):
        row, col = divmod(i, hotbar.HOTBAR_SIZE)
        if _inside(x, y, (BAG_X + col * SLOT_STEP, BAG_Y + row * SLOT_STEP,
                          SLOT, SLOT)):
            return i + hotbar.HOTBAR_SIZE
    return None


def _button_x(count: int, i: int) -> int:
    return (320 - (count * BTN_STEP - 3)) // 2 + i * BTN_STEP


def bar_buttons(game: Game, scene: str,
                batch_index: int = 0) -> list[tuple[str, str, str]]:
    """Tombol mesin pabrik untuk batch aktif: (label, aksi, alasan_mati).

    Kebun memakai hotbar; ganti hari hanya lewat kasur.
    """
    state = game.state
    if state.finished or scene != "factory" or not state.batches:
        return []
    batch = state.batches[batch_index if 0 <= batch_index < len(state.batches)
                          else 0]
    if batch.stage == "dried":
        return [("LIGHT", "roast:light", ""), ("MEDIUM", "roast:medium", ""),
                ("DARK", "roast:dark", "")]
    label, action = {
        "harvested": ("SORTIR", "factory:sorting"),
        "sorted": ("KUPAS", "factory:processing"),
        "pulped": ("CUCI", "factory:processing"),
        "drying": ("ANGKAT", "factory:processing"),
        "roasted": ("KEMAS", "factory:packaging"),
    }[batch.stage]
    note = (f"jemur sampai hari {batch.ready_day}"
            if batch.stage == "drying" and state.day < batch.ready_day
            else "")
    return [(label, action, note)]


def context_button_at(game: Game, scene: str, batch_index: int, x: float,
                      y: float) -> tuple[str, str, str] | None:
    buttons = bar_buttons(game, scene, batch_index)
    for i, button in enumerate(buttons):
        if _inside(x, y, (_button_x(len(buttons), i), BTN_Y, BTN_W, 13)):
            return button
    return None


# Ikon item 12x12 (1 piksel = 1 unit HUD).
_ITEM_ART = {
    "hoe": ["............", ".......mmmm.", "......mMMMm.", ".......mmm..",
            "......w.....", ".....w......", "....w.......", "...w........",
            "..w.........", ".w..........", "w...........", "............"],
    "water": ["............", "....kkkk....", "...k....k...", "..cccccccc..",
              "..cCCcccccc.c", "..cCccccccccc", "..cccccccc.c.",
              "..cccccccc..", "..cccccccc..", "...cccccc...", "............",
              "............"],
    "bag": ["............", "....kkkk....", ".....kk.....", "...yyyyyy...",
            "..yyyyyyyy..", "..yLLLLLLy..", "..yLLLLLLy..", "..yLLLLLLy..",
            "..yyyyyyyy..", "..yyyyyyyy..", "...yyyyyy...", "............"],
    "beans": ["............", "............", "...bb..bb...", "..bhbbbbhb..",
              "..bbbbbbbb..", "...bb..bb...", ".bb..bb.....", "bhbbbbhb.bb.",
              "bbbbbbbb.bhb", ".bb..bb..bbb", "..........b.", "............"],
}
_BEAN_COLOR = {"harvested": colors.cherry_color(0.9),
               "sorted": colors.cherry_color(0.9),
               "pulped": (0.83, 0.72, 0.48), "drying": (0.83, 0.72, 0.48),
               "dried": colors.BEAN_GREEN, "roasted": colors.bean_color(0.66)}


def _art(ctx: cairo.Context, rows: list[str], palette: dict, x: int,
         y: int) -> None:
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch in palette:
                colors.set_source(ctx, palette[ch])
                ctx.rectangle(x + dx, y + dy, 1, 1)
                ctx.fill()


def draw_item(ctx: cairo.Context, game: Game, item: str | None, x: int,
              y: int) -> None:
    """Gambar ikon item pada slot dengan pojok kiri-atas (x, y)."""
    if item is None:
        return
    ix, iy = x + 4, y + 4
    base = {"k": colors.PX_OUTLINE, "w": colors.PX_WOOD,
            "m": colors.PX_METAL_DARK, "M": colors.PX_METAL_LIGHT,
            "y": colors.PX_BURLAP}
    if item == "hoe":
        _art(ctx, _ITEM_ART["hoe"], base, ix, iy)
    elif item == "water":
        _art(ctx, _ITEM_ART["water"], {**base, "c": (0.29, 0.56, 0.72),
                                       "C": colors.PX_GLASS_LIGHT}, ix, iy)
    elif item.startswith("seed:") or item == "fertilizer":
        label = {"seed:Arabika": colors.PX_CLOTH_RED,
                 "seed:Robusta": colors.PX_WOOD_DARK,
                 "fertilizer": colors.PX_GRASS_DARK}[item]
        _art(ctx, _ITEM_ART["bag"], {**base, "L": label}, ix, iy)
        mark = {"seed:Arabika": "A", "seed:Robusta": "R"}.get(item)
        if mark:
            pixel.text(ctx, ix + 6, iy + 10, mark, T.light,
                       align="center", px=1)
        else:
            for dx in (4, 6, 8):
                colors.set_source(ctx, colors.PX_CLOTH_WHITE)
                ctx.rectangle(ix + dx, iy + 6, 1, 1)
                ctx.fill()
    else:
        batch = game.state.batches[int(item.split(":")[1])]
        color = _BEAN_COLOR[batch.stage]
        _art(ctx, _ITEM_ART["beans"], {"b": color,
                                       "h": colors.lighten(color, 0.35)},
             ix, iy)
        # Jumlah kg kecil di pojok kanan-bawah, seperti angka tumpukan.
        pixel.text(ctx, x + SLOT - 2, y + SLOT - 2, f"{batch.kg:.1f}",
                   T.light, align="right", px=0.67, shadow=T.outline)


def _slot(ctx: cairo.Context, game: Game, item: str | None, x: int, y: int,
          selected: bool, number: int | None = None) -> None:
    # [GRAFKOM] Compositing: slot PNG semi-transparan; terpilih = emas besar.
    if selected:
        _png(ctx, "slot_selected", x - 2, y - 2)
    else:
        _png(ctx, "slot", x, y)
    draw_item(ctx, game, item, x, y)
    if number is not None:
        _text(ctx, str(number), x + 2, y + 6, 6,
              T.outline if selected else T.light)


def _day_bar(ctx: cairo.Context, x: int, y: int, w: int,
             minute: float) -> None:
    """Garis waktu hari 06:00-02:00 berwarna langit; penanda = jam kini."""
    span = clock.DAY_END - clock.DAY_START
    for i in range(w):
        top, horizon = clock.sky(clock.DAY_START + span * (i + 0.5) / w)
        colors.set_source(ctx, tuple((a + b) / 2 for a, b in zip(top, horizon)))
        ctx.rectangle(x + i, y, 1, 3)
        ctx.fill()
    done = int(w * min(1.0, max(0.0, (minute - clock.DAY_START) / span)))
    ctx.set_source_rgba(0.08, 0.05, 0.03, 0.35)  # bagian hari yang lewat
    ctx.rectangle(x, y, done, 3)
    ctx.fill()
    colors.set_source(ctx, T.light)
    ctx.rectangle(x + min(done, w - 1), y - 1, 1, 5)
    ctx.fill()


INFO = (4, 4, 112, 40)  # kartu info kiri-atas


def _info_card(ctx: cairo.Context, game: Game, session: Session) -> None:
    """Kartu status tanpa judul: jam di atas, hari, uang & cuaca di bawah."""
    state, data, minute = game.state, game.data, session.clock
    x, y, w, h = INFO
    left, right = x + 5, x + w - 5
    _glass(ctx, x, y, w, h)
    late = minute >= clock.DAY_END - 120
    time = clock.hhmm(minute)
    pixel.text(ctx, left, y + 11, time, T.blush if late else T.light, px=1.3)
    pixel.text(ctx, left + pixel.text_width(time, px=1.3) + 4, y + 11,
               clock.phase(minute).title(), T.haze, px=1)
    _day_bar(ctx, left, y + 15, w - 10, minute)

    pixel.text(ctx, left, y + 27,
               f"Hari {state.day}/{game.config.season_days} · "
               f"{MONTHS[state.month - 1]}", T.light, px=1)
    pixel.text(ctx, right, y + 27, hotbar.rupiah(state.balance), T.honey,
               align="right", px=1)
    pixel.text(ctx, left, y + 35,
               f"{data.temp_c:.0f}°C · {data.rain_mm:.0f} mm/bln", T.haze,
               px=1)
    if any("DUMMY" in source.upper() for source in data.sources.values()):
        pixel.text(ctx, right, y + 35, "DUMMY", T.blush, align="right", px=1)
    if session.balance_timer > 0 and session.balance_delta:
        rise = int((2.5 - session.balance_timer) * 0.8)
        sign = "+" if session.balance_delta > 0 else "-"
        label = sign + hotbar.rupiah(abs(session.balance_delta))
        color = T.good if session.balance_delta > 0 else T.blush
        _outlined(ctx, right, y + 21 - rise, label, color, align="right")


_boss_trail = [1.0]  # sisa HP yang tertinggal, menyusul isi bar per frame


def _boss_health_bar(ctx: cairo.Context, game: Game) -> None:
    """Meter visual tiga segel; progresnya membaca puzzle boss tanpa HP baru."""
    state = game.state
    sequence = game.boss_sequence()
    seal_progress = (state.boss_progress / len(sequence)
                     if sequence else 0.0)
    remaining = (0.0 if state.boss_defeated else
                 max(0.0, 3.0 - state.boss_stage - seal_progress) / 3.0)
    seals_left = max(0, 3 - state.boss_stage)

    x, y = BOSS_BAR[:2]
    fx, fy, fw, fh = BOSS_FILL
    fx, fy = x + fx, y + fy
    ctx.set_source_rgba(0.10, 0.03, 0.06, 0.85)  # sisa HP kosong
    ctx.rectangle(fx, fy, fw, fh)
    ctx.fill()
    # Jejak damage: bagian yang baru hilang memudar pelan menyusul isi bar.
    trail = _boss_trail[0] = (remaining if remaining >= _boss_trail[0]
                              else max(remaining, _boss_trail[0] - 0.008))
    fill_width = round(fw * remaining)
    trail_width = round(fw * trail) - fill_width
    if trail_width > 0:
        ctx.set_source_rgba(1.0, 0.86, 0.90, 0.85)
        ctx.rectangle(fx + fill_width, fy, trail_width, fh)
        ctx.fill()
    if fill_width:
        # Gradasi vertikal merah muda menyala -> merah tua.
        grad = cairo.LinearGradient(0, fy, 0, fy + fh)
        grad.add_color_stop_rgb(0, *colors.PX_BOSS_GLOW_LIGHT)
        grad.add_color_stop_rgb(0.3, *colors.PX_BOSS_GLOW)
        grad.add_color_stop_rgb(1, 0.38, 0.06, 0.16)
        ctx.set_source(grad)
        ctx.rectangle(fx, fy, fill_width, fh)
        ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.9 if trail_width > 0 else 0.45)
        ctx.rectangle(fx + fill_width - 1, fy, 1, fh)  # tepi isi menyala
        ctx.fill()
    for segment in (fw // 3, 2 * fw // 3):  # pembatas tiga segel
        ctx.set_source_rgba(0.05, 0.05, 0.12, 0.8)
        ctx.rectangle(fx + segment, fy, 1, fh)
        ctx.fill()
    _png(ctx, "boss_bar", x, y)
    # Permata segel di bawah tiap segmen: menyala selama segel utuh.
    for i in range(3):
        gx, gy = fx + fw * (2 * i + 1) // 6 - 1, fy + fh + 2
        intact = i < seals_left and not state.boss_defeated
        if intact:
            colors.set_source(ctx, colors.PX_BOSS_GLOW, 0.35)
            ctx.rectangle(gx - 1, gy - 1, 5, 4)
            ctx.fill()
        colors.set_source(ctx, colors.PX_BOSS_GLOW if intact
                          else (0.22, 0.20, 0.28))
        ctx.rectangle(gx, gy, 3, 2)
        ctx.fill()
        colors.set_source(ctx, colors.PX_BOSS_GLOW_LIGHT if intact
                          else (0.10, 0.09, 0.14))
        ctx.rectangle(gx + (0 if intact else 1), gy, 1, 1 if intact else 2)
        ctx.fill()
    status = "Tumbang" if state.boss_defeated else f"{seals_left}/3 segel"
    _outlined(ctx, fx + fw / 2, fy + fh - 2, f"Sang Penguasa · {status}",
              T.light)


def _wrap(value: str, width: int = 46, lines: int = 2) -> list[str]:
    out = [""]
    for word in value.split():
        if out[-1] and len(out[-1]) + 1 + len(word) > width:
            if len(out) == lines:
                break
            out.append(word)
        else:
            out[-1] = f"{out[-1]} {word}".strip()
    return [line[:width] for line in out]


def _note_box(ctx: cairo.Context, value: str, y: int,
              alpha: float, stripe: colors.Color | None = None) -> int:
    """Toast 1-2 baris dengan garis warna di kiri; kembalikan y di bawahnya."""
    lines = _wrap(value, 46, 3)
    width = min(196, max(40, int(max(pixel.text_width(line)
                                     for line in lines)) + 14))
    height = 6 + 8 * len(lines)
    _glass(ctx, INFO[0], y, width, height, 0.68 * alpha)
    colors.set_source(ctx, stripe or T.honey, alpha)
    ctx.rectangle(INFO[0] + 3, y + 3, 1, height - 6)
    ctx.fill()
    if alpha > 0.5:  # teks hilang sebelum panel agar tidak berkedip
        for i, line in enumerate(lines):
            pixel.text(ctx, INFO[0] + 8, y + 9 + i * 8, line, T.light, px=1)
    return y + height + 3


TUTOR_X, TUTOR_Y, TUTOR_W = 202, 20, 114


def _pulse(speed: float = 4.0) -> float:
    """0..1 berdenyut untuk penanda tutorial (waktu nyata, hanya visual)."""
    return 0.5 + 0.5 * math.sin(time.monotonic() * speed)


def _key_line(ctx: cairo.Context, x: float, y: int, value: str) -> None:
    """Teks dengan ``[X]`` digambar sebagai chip tombol berbingkai madu."""
    for k, part in enumerate(re.split(r"\[([^\]]+)\]", value)):
        if not part:
            continue
        if k % 2:  # bagian ganjil = nama tombol
            w = pixel.text_width(part) + 6
            _glass(ctx, round(x), y - 7, round(w), 9, 0.95, T.honey)
            pixel.text(ctx, x + w / 2, y, part, T.honey, align="center",
                       px=1)
            x += w + 3
        else:
            pixel.text(ctx, x, y, part.strip(), T.light, px=1)
            x += pixel.text_width(part.strip()) + 3


def _tutorial_card(ctx: cairo.Context, session: Session) -> None:
    """Pil tujuan kanan-atas: titik progres, judul langkah, SATU aksi
    berikutnya dengan chip tombol. Penanda dunia & slot ada di tempatnya."""
    step = session.tutorial_step
    total = len(tutorial.STEPS)
    x, y, w = TUTOR_X, TUTOR_Y, TUTOR_W
    if session.tutorial_hidden:
        header = f"Tutorial {step + 1}/{total}  [T]"
        _glass(ctx, x + w - 70, y, 70, 12)
        pixel.text(ctx, x + w - 5, y + 9, header, T.haze, align="right",
                   px=1)
        return
    _glass(ctx, x, y, w, 37)
    for i in range(total):  # titik progres: selesai, aktif, berikutnya
        dx, dy = x + 6 + i * 7, y + 5
        if i < step:
            colors.set_source(ctx, T.honey)
            ctx.rectangle(dx, dy, 4, 4)
        elif i == step:
            colors.set_source(ctx, T.light, 0.5 + 0.5 * _pulse())
            ctx.rectangle(dx - 1, dy - 1, 6, 6)
        else:
            colors.set_source(ctx, T.haze, 0.35)
            ctx.rectangle(dx, dy, 4, 4)
        ctx.fill()
    pixel.text(ctx, x + w - 6, y + 10, "[T]", T.haze, align="right", px=1)
    pixel.text(ctx, x + 6, y + 21, tutorial.STEPS[step][0], T.honey, px=1)
    guide = session.guide
    if guide is not None:
        _key_line(ctx, x + 6, y + 32, guide.text)


def _daily_card(ctx: cairo.Context, game: Game, y: int) -> None:
    """Kabar hari ini dan pesanan aktif di bawah kartu tujuan."""
    state, x, w = game.state, TUTOR_X, TUTOR_W
    order = state.order
    if state.event != "biasa":
        _glass(ctx, x, y, w, 12, edge=T.honey)
        pixel.text(ctx, x + 6, y + 9, daily.EVENTS[state.event][0], T.honey,
                   px=1)
        pixel.text(ctx, x + w - 5, y + 9, "TV", T.haze, align="right", px=1)
        y += 15
    if not order:
        return
    left = order["due"] - state.day
    _glass(ctx, x, y, w, 37)
    pixel.text(ctx, x + 6, y + 10, f"Pesanan · {order['customer']}",
               T.honey, px=1)
    pixel.text(ctx, x + 6, y + 21, daily.describe(order), T.light, px=1)
    pixel.text(ctx, x + 6, y + 32, "Bonus +50%", T.good, px=1)
    pixel.text(ctx, x + w - 6, y + 32,
               "hari terakhir!" if left <= 0 else f"{left + 1} hari lagi",
               T.blush if left <= 0 else T.haze, align="right", px=1)


def _hearts(ctx: cairo.Context, game: Game, session: Session) -> None:
    """Hati petani di bawah tombol kanan-atas; hati yang baru hilang
    bergetar selama kilat merah ``session.hurt``."""
    hearts = game.state.hearts
    for i in range(MAX_HEARTS):
        x = DATA_BTN[0] + DATA_BTN[2] - (MAX_HEARTS - i) * 11 + 2
        dx = (round(math.sin(session.hurt * 60) * 1.5)
              if session.hurt > 0 and i == hearts else 0)
        _png(ctx, "heart_full" if i < hearts else "heart_empty", x + dx,
             DATA_BTN[1] + DATA_BTN[3] + 3)


def _quiz_card(ctx: cairo.Context, game: Game) -> None:
    """Soal segel aktif: kuis 3 pilihan atau teka-teki urutan brazier."""
    challenge = game.boss_challenge()
    if challenge is None:
        return
    state = game.state
    ordering = challenge.kind == "urutan"
    lines = _wrap(challenge.prompt, 27, 3)
    x, y, w = TUTOR_X, TUTOR_Y + 12, TUTOR_W
    h = 46 + 8 * len(lines) + 8
    _glass(ctx, x, y, w, h, 0.78)
    title = "Teka-teki urutan" if ordering else "Kuis"
    pixel.text(ctx, x + 6, y + 9, f"Segel {state.boss_stage + 1}/3 · {title}",
               T.honey, px=1)
    colors.set_source(ctx, T.honey, 0.25)
    ctx.rectangle(x + 6, y + 12, w - 12, 1)
    ctx.fill()
    for i, line in enumerate(lines):
        pixel.text(ctx, x + 6, y + 21 + 8 * i, line, T.light, px=1)
    top = y + 25 + 8 * len(lines)
    # Teka-teki urutan: brazier yang sudah benar ditandai urutannya.
    done = challenge.answer[:state.boss_progress] if ordering else ()
    for i, option in enumerate(challenge.options):
        row = top + 8 * i
        lit = i in done
        _glass(ctx, x + 5, row - 6, 9, 8, 0.9, T.honey if lit else None)
        pixel.text(ctx, x + 9.5, row, str(i + 1), T.honey, align="center",
                   px=1)
        label = option + (f"  ({done.index(i) + 1})" if lit else "")
        pixel.text(ctx, x + 18, row, label, T.honey if lit else T.light,
                   px=1)
    hint = ("Nyalakan brazier sesuai urutan" if ordering
            else "Nyalakan brazier jawabanmu")
    pixel.text(ctx, x + w / 2, y + h - 5, hint, T.haze, align="center",
               px=1)


def draw_ui(ctx: cairo.Context, game: Game, session: Session,
            show_data: bool = False, tooltip: str = "", message: str = "",
            debug: bool = False, scene: str = "outdoor") -> None:
    """HUD: kartu info, hotbar, tas, tombol mesin, pesan, hasil musim."""
    state, data = game.state, game.data
    ctx.save()
    ctx.set_antialias(cairo.ANTIALIAS_NONE)
    set_theme(clock.night(session.clock))
    _info_card(ctx, game, session)
    if scene == "boss":
        _boss_health_bar(ctx, game)
        _hearts(ctx, game, session)
    if session.hurt > 0:  # kilat merah saat hati berkurang
        ctx.set_source_rgba(0.75, 0.08, 0.12, 0.35 * session.hurt / 0.6)
        ctx.paint()

    # Tombol kanan-atas: tas (E) dan panel data; aktif = bingkai madu.
    for box, label, on in ((BAG_BTN, "Tas  E", session.inventory_open),
                           (DATA_BTN, "Data", show_data)):
        _glass(ctx, *box, edge=T.honey if on else None)
        pixel.text(ctx, box[0] + box[2] / 2, box[1] + 9, label,
                   T.honey if on else T.light, align="center", px=1)
    if debug:
        pixel.text(ctx, BAG_BTN[0] - 4, BAG_BTN[1] + 9, "F9", T.blush,
                   align="right", px=1)

    if scene == "boss" and not show_data and not session.inventory_open:
        _quiz_card(ctx, game)  # soal segel menggantikan kartu tutorial
    elif not show_data and not session.inventory_open:
        if 0 <= session.tutorial_step:
            _tutorial_card(ctx, session)
        _daily_card(ctx, game, TUTOR_Y + (40 if 0 <= session.tutorial_step
                                          else 0))

    if show_data:
        x, y = TUTOR_X, TUTOR_Y
        _glass(ctx, x, y, TUTOR_W, 58)
        pixel.text(ctx, x + 6, y + 9, "Data wilayah", T.honey, px=1)
        _icon(ctx, "rain", x + 4, y + 13)
        pixel.text(ctx, x + 14, y + 20, f"Hujan  {data.rain_mm:g} mm",
                   T.light, px=1)
        _icon(ctx, "temperature", x + 4, y + 22)
        pixel.text(ctx, x + 14, y + 29, f"Suhu   {data.temp_c:g} °C",
                   T.light, px=1)
        _icon(ctx, "coin", x + 4, y + 31)
        pixel.text(ctx, x + 14, y + 38,
                   f"Harga  {hotbar.rupiah(data.price_idr_per_kg)}/kg",
                   T.light, px=1)
        dummy = any("DUMMY" in source.upper()
                    for source in data.sources.values())
        source = ("DUMMY - bukan data nyata" if dummy
                  else "Sumber: " + data.sources["climate"])
        pixel.text(ctx, x + 6, y + 51, source[:30],
                   T.blush if dummy else T.haze, px=1)

    # [GRAFKOM] Compositing: hotbar ala Terraria di atas scene.
    items = hotbar.bag(game)
    if not session.hotbar_hidden:
        for i in range(hotbar.HOTBAR_SIZE):
            _slot(ctx, game, items[i], HOTBAR_X + i * SLOT_STEP, HOTBAR_Y,
                  i == session.hotbar_slot, i + 1)
            guide = session.guide
            if (guide is not None and guide.slot == i and not
                    session.tutorial_hidden and i != session.hotbar_slot):
                # Tutorial: slot yang perlu dipilih berdenyut madu.
                sx = HOTBAR_X + i * SLOT_STEP
                colors.set_source(ctx, T.honey, 0.4 + 0.6 * _pulse(6.0))
                ctx.set_line_width(1)
                ctx.rectangle(sx - 1.5, HOTBAR_Y - 1.5, SLOT + 3, SLOT + 3)
                ctx.stroke()
        name = hotbar.item_name(game, items[session.hotbar_slot])
        if name:  # nama item di atas hotbar, teks berbayang tanpa kotak
            _outlined(ctx, HOTBAR_X + (hotbar.HOTBAR_SIZE * SLOT_STEP) / 2,
                      HOTBAR_Y - 4, name, T.light)
    # Tab kecil di kanan toolbar: klik atau H untuk sembunyikan.
    _png(ctx, "slot", *HOTBAR_TOGGLE[:2])
    _triangle(ctx, HOTBAR_TOGGLE[0] + HOTBAR_TOGGLE[2] // 2,
              HOTBAR_TOGGLE[1] + HOTBAR_TOGGLE[3] // 2, session.hotbar_hidden,
              T.gold)

    # Tombol mesin (pabrik) di tengah atas; angka 1-3 memilihnya.
    buttons = bar_buttons(game, scene, session.batch_index)
    for i, (label, action, note) in enumerate(buttons):
        x = _button_x(len(buttons), i)
        _glass(ctx, x, BTN_Y, BTN_W, 13, 0.5 if note else 0.75)
        pixel.text(ctx, x + BTN_W / 2, BTN_Y + 9, f"{i + 1} {label}",
                   T.haze if note else T.light, align="center", px=1)

    # Grid penyimpanan terpisah dari hotbar yang selalu terlihat di bawah.
    if session.inventory_open:
        panel_x, panel_y = BAG_X - 8, BAG_Y - 17
        panel_w, panel_h = INV_W, INV_H
        _png(ctx, "inventory_panel", panel_x, panel_y)
        _text(ctx, "Inventaris", panel_x + 17, panel_y + 12, 6, T.light)
        close_hint = "E untuk tutup"
        _text(ctx, close_hint,
              panel_x + panel_w - 10 - pixel.text_width(close_hint),
              panel_y + 12, 6, T.gold)
        for storage_index, item in enumerate(items[hotbar.HOTBAR_SIZE:]):
            row, col = divmod(storage_index, hotbar.HOTBAR_SIZE)
            active = (item == f"batch:{session.batch_index}"
                      if item and item.startswith("batch:")
                      else False)
            _slot(ctx, game, item, BAG_X + col * SLOT_STEP,
                  BAG_Y + row * SLOT_STEP, active)
        # Footer: batch aktif (dipakai mesin pabrik), atau petunjuk awal.
        footer = (hotbar.item_name(game, f"batch:{session.batch_index}")
                  if state.batches else "Belum ada kopi, panen dulu")
        _outlined(ctx, panel_x + panel_w / 2, panel_y + panel_h - 5,
                  footer, T.gold if state.batches else T.light)

    # Pesan sesi dan tooltip di bawah kartu info.
    y = INFO[1] + INFO[3] + 4
    if message:
        timer = session.message_timer
        y = _note_box(ctx, message, y,
                      0.95 * min(1.0, timer / 0.6) if timer > 0 else 0.95)
    if tooltip:
        _note_box(ctx, tooltip, y, 0.92, T.haze)

    if state.finished:
        _glass(ctx, 60, 38, 200, 120, 0.9)
        pixel.text(ctx, 160, 54, "Akhir Musim", T.honey, align="center",
                   px=2)
        if game.stars():
            for i in range(game.stars()):
                _icon(ctx, "star", 68 + i * 12, 63)
        else:
            pixel.text(ctx, 68, 75, "Belum ada bintang", T.haze, px=1)
        pixel.text(ctx, 68, 92, f"Saldo: {hotbar.rupiah(state.balance)}",
                   T.light, px=1)
        pct = 100 * state.sold_grade_a_kg / state.sold_kg if state.sold_kg else 0
        pixel.text(ctx, 68, 104, f"Kopi grade A: {pct:.0f}%", T.light, px=1)
        pixel.text(ctx, 68, 116, f"Pesanan terpenuhi: {state.orders_done}",
                   T.light, px=1)
        pixel.text(ctx, 68, 128, "Mutu panen memengaruhi harga jual.",
                   T.haze, px=1)
        x, y, w, h = FINISH_BTN
        _rect(ctx, x - 2, y - 2, w + 4, h + 4, T.gold)
        _rect(ctx, x, y, w, h, T.panel)
        label = "KE MENU UTAMA [ENTER]"
        _text(ctx, label, x + (w - pixel.text_width(label)) // 2, y + 10, 6, T.text)
    ctx.restore()
