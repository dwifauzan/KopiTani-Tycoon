"""Overlay HUD Bagian A pada kanvas 320x180, dipanggil renderer Bagian B."""
from __future__ import annotations

import cairo

from docs import colors
from game.logic import Game
import pixel


def _rect(ctx: cairo.Context, x: int, y: int, w: int, h: int,
          color: colors.Color, alpha: float = 1.0) -> None:
    """Panel/tombol pixel: isi, sorot atas, bayangan bawah, garis luar."""
    colors.set_source(ctx, color, alpha)
    ctx.rectangle(x, y, w, h)
    ctx.fill()
    if w < 4 or h < 4:
        return
    colors.set_source(ctx, colors.lighten(color, 0.25), alpha)
    ctx.rectangle(x + 1, y + 1, w - 2, 1)
    ctx.fill()
    colors.set_source(ctx, colors.darken(color, 0.22), alpha)
    ctx.rectangle(x + 1, y + h - 2, w - 2, 1)
    ctx.fill()
    colors.set_source(ctx, colors.PX_OUTLINE, alpha)
    ctx.rectangle(x + 1, y, w - 2, 1)
    ctx.rectangle(x + 1, y + h - 1, w - 2, 1)
    ctx.rectangle(x, y + 1, 1, h - 2)
    ctx.rectangle(x + w - 1, y + 1, 1, h - 2)
    ctx.fill()


def _text(ctx: cairo.Context, value: str, x: int, y: int, size: int = 7,
          color: colors.Color = colors.UI_TEXT) -> None:
    # Font bitmap 3x5: 1 piksel font = 1 unit HUD (2 unit untuk judul besar).
    pixel.text(ctx, x, y, value, color, px=2 if size >= 9 else 1)


_ICONS = {
    "coin": [".ggg.", "gGGgg", "gGggg", "ggggd", ".ddd."],
    "calendar": ["r.r.r", "rrrrr", "wwwww", "wkwkw", "wwwww"],
    "water": ["..b..", ".bbb.", "bbBbb", "bBbbb", ".bbb."],
    "rain": [".www.", "wwwww", ".....", "b.b.b", ".b.b."],
    "fertilizer": [".kkk.", "yyyyy", "yGyGy", "yyyyy", "yyyyy"],
    "temperature": [".w.", ".r.", ".r.", "rrr", "rrr"],
    "star": ["..g..", "ggggg", ".ggg.", ".g.g.", "g...g"],
    "door": ["ddddd", "dwwwd", "dwwwd", "dwwgd", "dwwwd"],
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


# Tata letak HUD 320x180; dipakai juga oleh app.handle_click agar klik dan
# gambar selalu cocok.
CHIP_X, CHIP_STEP, CHIP_W = 8, 56, 52   # chip petak, y 18..30
BTN_X, BTN_STEP, BTN_W = 5, 37, 34      # tombol bar bawah, y 162..175
BAR_Y = 158
STAGE_WORD = ("KOSONG", "TUNAS", "MUDA", "BUNGA", "BUAH")
BATCH_WORD = {"harvested": "PANEN", "sorted": "TERSORTIR",
              "pulped": "TERKUPAS", "drying": "DIJEMUR", "dried": "KERING",
              "roasted": "SANGRAI"}
_HINT = {"outdoor": "Dekati petak lalu tekan Spasi",
         "house": "Spasi di kasur: tidur, hari+1",
         "factory": "Belum ada batch. Panen dulu."}


def bar_buttons(game: Game, scene: str,
                selected_plot: int | None) -> list[tuple[str, str, str]]:
    """Tombol bar bawah sesuai scene dan target: (label, aksi, alasan_mati).

    Aturan yang sama dengan interaksi dunia: aksi petak hanya di kebun,
    proses batch hanya di pabrik, ganti hari hanya lewat kasur.
    """
    state = game.state
    if state.finished:
        return []
    if scene == "outdoor" and selected_plot is not None:
        plot = state.plots[selected_plot]
        if not plot.variety:
            return [("ROBUSTA", "plant:Robusta", ""),
                    ("ARABIKA", "plant:Arabika", "")]
        if plot.mature_day is not None:
            return [("PANEN", "harvest", "")]
        return [("SIRAM", "water",
                 "sudah disiram hari ini" if plot.watered else ""),
                ("PUPUK", "fertilize",
                 "sudah dipupuk hari ini" if plot.fertilized else "")]
    if scene == "factory" and state.batches:
        batch = state.batches[0]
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
    return []


def plot_word(game: Game, index: int) -> str:
    plot = game.state.plots[index]
    if (plot.mature_day is not None
            and game.ripeness(index) >= game.config.grade_red_at):
        return "MATANG"
    return STAGE_WORD[plot.stage]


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
              alpha: float) -> int:
    """Kotak pesan 1-2 baris; kembalikan y di bawahnya."""
    lines = _wrap(value)
    width = min(192, max(40, max(len(line) for line in lines) * 4 + 6))
    height = 4 + 7 * len(lines)
    _rect(ctx, 4, y, width, height, colors.UI_PANEL, alpha)
    for i, line in enumerate(lines):
        _text(ctx, line, 7, y + 8 + i * 7, 6, colors.UI_TEXT)
    return y + height + 1


def draw_ui(ctx: cairo.Context, game: Game, selected_plot: int | None = None,
            show_data: bool = False, tooltip: str = "",
            scene_name: str = "Kebun & Desa", message: str = "",
            debug: bool = False, scene: str = "outdoor") -> None:
    """Gambar HUD, panel data, tombol petak, tooltip, dan hasil akhir musim."""
    state, data = game.state, game.data
    ctx.save()
    ctx.set_antialias(cairo.ANTIALIAS_NONE)

    # Bar atas.
    _rect(ctx, 0, 0, 320, 16, colors.UI_PANEL_HEADER)
    _icon(ctx, "coin", 4, 4)
    _text(ctx, f"Rp {state.balance:,.0f}".replace(",", "."), 14, 11,
          color=colors.UI_TEXT_LIGHT)
    _icon(ctx, "calendar", 80, 4)
    _text(ctx, f"H{state.day}/{game.config.season_days}", 90, 11,
          color=colors.UI_TEXT_LIGHT)
    _text(ctx, f"{state.region_id[:8]} {state.month:02d}", 122, 11,
          color=colors.UI_TEXT_LIGHT)
    _text(ctx, scene_name[:16], 175, 11, 6, colors.UI_GOLD)
    if any("DUMMY" in source.upper() for source in data.sources.values()):
        _text(ctx, "DUMMY", 236, 11, 6, colors.UI_ACCENT)
    _text(ctx, "DATA", 288, 11, 7, colors.UI_GOLD)
    if debug:
        _text(ctx, "F9", 275, 11, 6, colors.UI_ACCENT)

    # [GRAFKOM] Compositing: chip petak di atas scene, border emas = dipilih.
    if selected_plot is not None and not 0 <= selected_plot < len(state.plots):
        raise ValueError(f"petak harus 1..{len(state.plots)}")
    for i, plot in enumerate(state.plots):
        x = CHIP_X + i * CHIP_STEP
        if i == selected_plot:
            _rect(ctx, x - 2, 16, CHIP_W + 4, 16, colors.UI_GOLD)
        _rect(ctx, x, 18, CHIP_W, 12, colors.UI_PANEL)
        word = plot_word(game, i)
        _text(ctx, f"{i + 1} {word}", x + 3, 27, 6,
              colors.UI_ACCENT if word == "MATANG" else colors.UI_TEXT)
        if plot.watered:
            _icon(ctx, "water", x + CHIP_W - 14, 21)
        if plot.fertilized:
            _icon(ctx, "fertilizer", x + CHIP_W - 8, 21)

    # Panel data wilayah.
    if show_data:
        _rect(ctx, 198, 34, 118, 64, colors.UI_PANEL)
        _rect(ctx, 198, 34, 118, 12, colors.UI_PANEL_HEADER)
        _text(ctx, "DATA WILAYAH", 202, 43, 7, colors.UI_TEXT_LIGHT)
        _icon(ctx, "rain", 201, 48)
        _text(ctx, f"Hujan  {data.rain_mm:g} mm", 211, 56)
        _icon(ctx, "temperature", 201, 58)
        _text(ctx, f"Suhu   {data.temp_c:g} C", 211, 66)
        _text(ctx, f"Harga  Rp {data.price_idr_per_kg:,.0f}/kg".replace(",", "."),
              202, 76)
        dummy = any("DUMMY" in source.upper()
                    for source in data.sources.values())
        source = ("DUMMY - bukan data nyata" if dummy
                  else "Sumber: " + data.sources["climate"])
        _text(ctx, source[:30], 202, 92, 6,
              colors.UI_ACCENT if dummy else colors.UI_MUTED)

    # Bar aksi bawah: tombol konteks (kiri) + status batch (kanan).
    _rect(ctx, 0, BAR_Y, 320, 180 - BAR_Y, colors.UI_PANEL_HEADER)
    buttons = bar_buttons(game, scene, selected_plot)
    for i, (label, action, note) in enumerate(buttons):
        x = BTN_X + i * BTN_STEP
        _rect(ctx, x, 162, BTN_W, 13, colors.UI_MUTED if note
              else colors.UI_PANEL)
        icon = {"water": "water", "fertilize": "fertilizer"}.get(action)
        if icon:
            _icon(ctx, icon, x + 1, 164)
        _text(ctx, label, x + (8 if icon else 3), 171, 6,
              colors.UI_PANEL if note else colors.UI_TEXT)
    if not buttons and not state.finished:
        _text(ctx, _HINT.get(scene, ""), 5, 171, 6, colors.UI_TEXT_LIGHT)
    if state.batches:
        batch = state.batches[0]
        status = f"BATCH {BATCH_WORD[batch.stage]} {batch.kg:.1f}KG"
        if batch.stage == "drying":
            status += f" SIAP H{batch.ready_day}"
        if batch.stage == "roasted":
            status += " - JUAL DI STAND"
        if len(state.batches) > 1:
            status += f" +{len(state.batches) - 1}"
        _text(ctx, status, 315 - len(status) * 4, 171, 6, colors.UI_GOLD)

    # Pesan sesi dan tooltip (di area langit, tidak menutupi petak/pemain).
    y = 34
    if message:
        y = _note_box(ctx, message, y, 0.95)
    if tooltip:
        _note_box(ctx, tooltip, y, 0.92)

    if state.finished:
        _rect(ctx, 60, 38, 200, 103, colors.UI_PANEL)
        _rect(ctx, 60, 38, 200, 18, colors.UI_PANEL_HEADER)
        _text(ctx, "AKHIR MUSIM", 68, 50, 10, colors.UI_TEXT_LIGHT)
        if game.stars():
            for i in range(game.stars()):
                _icon(ctx, "star", 68 + i * 12, 65)
        else:
            _text(ctx, "Belum ada bintang", 68, 75, 8, colors.UI_GOLD)
        _text(ctx, f"Saldo: Rp {state.balance:,.0f}".replace(",", "."),
              68, 94)
        pct = 100 * state.sold_grade_a_kg / state.sold_kg if state.sold_kg else 0
        _text(ctx, f"Kopi grade A: {pct:.0f}%", 68, 108)
        _text(ctx, "Mutu panen memengaruhi harga jual.", 68, 126, 6)
    ctx.restore()
