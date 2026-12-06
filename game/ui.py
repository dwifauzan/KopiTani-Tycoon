"""Overlay HUD Bagian A pada kanvas 320x180, dipanggil renderer Bagian B."""
from __future__ import annotations

import cairo

from docs import colors
from game import clock, hotbar, tutorial
from game.logic import Game
from game.session import Session
import pixel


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


def _text(ctx: cairo.Context, value: str, x: int, y: int, size: int = 7,
          color: colors.Color | None = None) -> None:
    # Font bitmap 3x5: 1 piksel font = 1 unit HUD (2 unit untuk judul besar).
    pixel.text(ctx, x, y, value, color or T.text, px=2 if size >= 9 else 1)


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
SLOT, SLOT_STEP = 20, 22
HOTBAR_X, HOTBAR_Y = (320 - (hotbar.HOTBAR_SIZE * SLOT_STEP - 2)) // 2, 157
BAG_X, BAG_Y = HOTBAR_X, 58              # tas: 3 baris x 7 slot
BTN_STEP, BTN_W, BTN_Y = 37, 34, 4       # tombol mesin, tengah atas
DATA_BTN = (291, 3, 26, 11)
BAG_BTN = (262, 3, 27, 11)
HOTBAR_TOGGLE = (242, 157, 18, 20)       # tab sembunyikan/tampilkan toolbar
MONTHS = ("JAN", "FEB", "MAR", "APR", "MEI", "JUN", "JUL", "AGU", "SEP",
          "OKT", "NOV", "DES")


def _inside(x: float, y: float, box: tuple[int, int, int, int]) -> bool:
    bx, by, bw, bh = box
    return bx <= x < bx + bw and by <= y < by + bh


def hotbar_slot_at(x: float, y: float) -> int | None:
    for i in range(hotbar.HOTBAR_SIZE):
        if _inside(x, y, (HOTBAR_X + i * SLOT_STEP, HOTBAR_Y, SLOT, SLOT)):
            return i
    return None


def bag_slot_at(x: float, y: float) -> int | None:
    for i in range(hotbar.HOTBAR_SIZE * hotbar.BAG_ROWS):
        row, col = divmod(i, hotbar.HOTBAR_SIZE)
        if _inside(x, y, (BAG_X + col * SLOT_STEP, BAG_Y + row * SLOT_STEP,
                          SLOT, SLOT)):
            return i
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
    """Ikon item di slot 20x20 dengan pojok kiri-atas (x, y)."""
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
        _text(ctx, f"{batch.kg:.1f}", x + 2, y + 19, 6, T.text)


def _slot(ctx: cairo.Context, game: Game, item: str | None, x: int, y: int,
          selected: bool, number: int | None = None) -> None:
    if selected:  # slot terpilih terangkat 2 unit dengan bingkai emas
        y -= 2
        _rect(ctx, x - 2, y - 2, SLOT + 4, SLOT + 4, T.gold)
    _rect(ctx, x, y, SLOT, SLOT, T.panel if selected else T.slot, 0.95)
    draw_item(ctx, game, item, x, y)
    if number is not None:
        _text(ctx, str(number), x + 2, y + 6, 6,
              T.accent if selected else T.muted)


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


def _info_card(ctx: cairo.Context, game: Game, session: Session) -> None:
    """Kartu info kiri-atas: wilayah, hari, jam + garis waktu, cuaca, uang."""
    state, data, minute = game.state, game.data, session.clock
    _rect(ctx, 3, 3, 100, 53, T.wood, 0.95)
    _rect(ctx, 5, 13, 96, 41, T.panel)
    _text(ctx, state.region_id.upper().replace("-", " ")[:24], 7, 10, 6,
          T.gold)
    _icon(ctx, "calendar", 6, 14)
    _text(ctx, f"HARI {state.day}/{game.config.season_days}  "
          f"{MONTHS[state.month - 1]}", 14, 20, 6)
    if any("DUMMY" in source.upper() for source in data.sources.values()):
        _text(ctx, "DUMMY", 78, 20, 6, T.accent)
    night = clock.night(minute) > 0.5
    _icon(ctx, "moon" if night else "sun", 6, 22)
    late = minute >= clock.DAY_END - 120
    _text(ctx, f"{clock.hhmm(minute)} {clock.phase(minute)}", 14, 28, 6,
          T.accent if late else T.text)
    _day_bar(ctx, 8, 31, 90, minute)
    _icon(ctx, "temperature", 6, 36)
    _text(ctx, f"{data.temp_c:.0f}C", 14, 42, 6)
    _icon(ctx, "rain", 34, 36)
    _text(ctx, f"{data.rain_mm:.0f}MM/BLN", 42, 42, 6)
    _icon(ctx, "coin", 6, 44)
    money = hotbar.rupiah(state.balance)
    _text(ctx, money, 14, 51, 6)
    if session.balance_timer > 0 and session.balance_delta:
        # Perubahan uang melayang naik lalu memudar.
        rise = int((2.5 - session.balance_timer) * 3)
        sign = "+" if session.balance_delta > 0 else "-"
        label = sign + hotbar.rupiah(abs(session.balance_delta))
        color = T.good if session.balance_delta > 0 else T.accent
        _text(ctx, label, 18 + len(money) * 4, 51 - rise, 6, color)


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
    lines = _wrap(value)
    width = min(196, max(40, max(len(line) for line in lines) * 4 + 10))
    height = 5 + 7 * len(lines)
    _rect(ctx, 4, y, width, height, T.panel, alpha)
    colors.set_source(ctx, stripe or T.gold, alpha)
    ctx.rectangle(6, y + 2, 2, height - 4)
    ctx.fill()
    if alpha > 0.5:  # teks hilang sebelum panel agar tidak berkedip
        for i, line in enumerate(lines):
            _text(ctx, line, 11, y + 8 + i * 7, 6, T.text)
    return y + height + 2


def _tutorial_card(ctx: cairo.Context, session: Session) -> None:
    """Kartu tutorial kanan-atas: langkah aktif + petunjuk."""
    step = session.tutorial_step
    header = f"TUTORIAL {step + 1}/{len(tutorial.STEPS)}"
    if session.tutorial_hidden:
        _rect(ctx, 236, 17, 81, 11, T.wood, 0.9)
        _text(ctx, header + " [T]", 239, 25, 6, T.gold)
        return
    title, hint, _ = tutorial.STEPS[step]
    lines = _wrap(hint.upper(), 27, 5)
    h = 24 + 7 * len(lines)
    _rect(ctx, 202, 17, 115, h, T.wood, 0.95)
    _rect(ctx, 204, 27, 111, h - 12, T.panel)
    _text(ctx, header, 206, 25, 6, T.gold)
    _text(ctx, "[T]", 303, 25, 6, T.light)
    _text(ctx, "> " + title.upper(), 207, 35, 6, T.accent)
    for i, line in enumerate(lines):
        _text(ctx, line, 207, 43 + 7 * i, 6, T.text)


def draw_ui(ctx: cairo.Context, game: Game, session: Session,
            show_data: bool = False, tooltip: str = "", message: str = "",
            debug: bool = False, scene: str = "outdoor") -> None:
    """HUD: kartu info, hotbar, tas, tombol mesin, pesan, hasil musim."""
    state, data = game.state, game.data
    ctx.save()
    ctx.set_antialias(cairo.ANTIALIAS_NONE)
    set_theme(clock.night(session.clock))
    _info_card(ctx, game, session)

    # Tombol kanan-atas: tas (E) dan panel data.
    _rect(ctx, *BAG_BTN, T.gold if session.inventory_open
          else T.panel)
    _text(ctx, "E TAS", BAG_BTN[0] + 4, 11, 6, T.text)
    _rect(ctx, *DATA_BTN, T.gold if show_data else T.panel)
    _text(ctx, "DATA", DATA_BTN[0] + 5, 11, 6, T.text)
    if debug:
        _text(ctx, "F9", 250, 11, 6, T.accent)

    if (0 <= session.tutorial_step and not show_data
            and not session.inventory_open):
        _tutorial_card(ctx, session)

    if show_data:
        _rect(ctx, 198, 18, 118, 64, T.panel)
        _rect(ctx, 198, 18, 118, 12, T.wood)
        _text(ctx, "DATA WILAYAH", 202, 27, 7, T.light)
        _icon(ctx, "rain", 201, 32)
        _text(ctx, f"Hujan  {data.rain_mm:g} mm", 211, 40)
        _icon(ctx, "temperature", 201, 42)
        _text(ctx, f"Suhu   {data.temp_c:g} C", 211, 50)
        _text(ctx, f"Harga  {hotbar.rupiah(data.price_idr_per_kg)}/kg", 202, 60)
        dummy = any("DUMMY" in source.upper()
                    for source in data.sources.values())
        source = ("DUMMY - bukan data nyata" if dummy
                  else "Sumber: " + data.sources["climate"])
        _text(ctx, source[:30], 202, 76, 6,
              T.accent if dummy else T.muted)

    # [GRAFKOM] Compositing: hotbar ala Terraria di atas scene.
    items = hotbar.bag(game)
    if not session.hotbar_hidden:
        _rect(ctx, HOTBAR_X - 5, HOTBAR_Y - 5,
              hotbar.HOTBAR_SIZE * SLOT_STEP + 8, 28, T.wood,
              0.78)  # nampan kayu di bawah hotbar
        for i in range(hotbar.HOTBAR_SIZE):
            _slot(ctx, game, items[i], HOTBAR_X + i * SLOT_STEP, HOTBAR_Y,
                  i == session.hotbar_slot, i + 1)
        name = hotbar.item_name(game, items[session.hotbar_slot])
        if name:  # nama item terpilih di kiri hotbar (tidak menutupi petani)
            lines = _wrap(name.upper(), 18, 2)
            _rect(ctx, 3, 180 - 6 - 7 * len(lines), 78, 4 + 7 * len(lines),
                  T.wood, 0.9)
            for i, line in enumerate(lines):
                _text(ctx, line, 6, 180 - 3 - 7 * (len(lines) - 1 - i), 6,
                      T.light)
    # Tab kecil di kanan toolbar: klik atau H untuk sembunyikan.
    _rect(ctx, *HOTBAR_TOGGLE, T.wood, 0.9)
    _triangle(ctx, HOTBAR_TOGGLE[0] + HOTBAR_TOGGLE[2] // 2,
              HOTBAR_TOGGLE[1] + HOTBAR_TOGGLE[3] // 2, session.hotbar_hidden,
              T.gold)

    # Tombol mesin (pabrik) di tengah atas; angka 1-3 memilihnya.
    buttons = bar_buttons(game, scene, session.batch_index)
    for i, (label, action, note) in enumerate(buttons):
        x = _button_x(len(buttons), i)
        _rect(ctx, x, BTN_Y, BTN_W, 13, T.muted if note
              else T.panel)
        _text(ctx, f"{i + 1} {label}", x + 3, BTN_Y + 9, 6,
              T.panel if note else T.text)

    # Tas (E): 3 baris x 7 slot; baris pertama = hotbar.
    if session.inventory_open:
        _rect(ctx, BAG_X - 6, BAG_Y - 14, 7 * SLOT_STEP + 10, 3 * SLOT_STEP
              + 28, T.wood, 0.96)
        _text(ctx, "TAS", BAG_X, BAG_Y - 5, 7, T.light)
        _text(ctx, "KLIK BATCH = PILIH UNTUK PABRIK", BAG_X + 24, BAG_Y - 5,
              6, T.gold)
        for i, item in enumerate(items):
            row, col = divmod(i, hotbar.HOTBAR_SIZE)
            active = (item == f"batch:{session.batch_index}"
                      if item and item.startswith("batch:")
                      else i == session.hotbar_slot)
            _slot(ctx, game, item, BAG_X + col * SLOT_STEP,
                  BAG_Y + row * SLOT_STEP, active)
        _text(ctx, f"{len(state.batches)} BATCH KOPI", BAG_X,
              BAG_Y + 3 * SLOT_STEP + 8, 6, T.light)

    # Pesan sesi dan tooltip di bawah kartu info.
    y = 60
    if message:
        timer = session.message_timer
        y = _note_box(ctx, message, y,
                      0.95 * min(1.0, timer / 0.6) if timer > 0 else 0.95)
    if tooltip:
        _note_box(ctx, tooltip, y, 0.92, T.muted)

    if state.finished:
        _rect(ctx, 60, 38, 200, 103, T.panel)
        _rect(ctx, 60, 38, 200, 18, T.wood)
        _text(ctx, "AKHIR MUSIM", 68, 50, 10, T.light)
        if game.stars():
            for i in range(game.stars()):
                _icon(ctx, "star", 68 + i * 12, 65)
        else:
            _text(ctx, "Belum ada bintang", 68, 75, 8, T.gold)
        _text(ctx, f"Saldo: Rp {state.balance:,.0f}".replace(",", "."),
              68, 94)
        pct = 100 * state.sold_grade_a_kg / state.sold_kg if state.sold_kg else 0
        _text(ctx, f"Kopi grade A: {pct:.0f}%", 68, 108)
        _text(ctx, "Mutu panen memengaruhi harga jual.", 68, 126, 6)
    ctx.restore()
