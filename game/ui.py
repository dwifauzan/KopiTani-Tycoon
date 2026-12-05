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


def draw_ui(ctx: cairo.Context, game: Game, selected_plot: int | None = None,
            show_data: bool = False, tooltip: str = "",
            scene_name: str = "Kebun & Desa", message: str = "",
            debug: bool = False) -> None:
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

    # [GRAFKOM] Compositing: pemilih 9 petak di atas scene, dengan border emas.
    for i, plot in enumerate(state.plots):
        x = 8 + i * 30
        if i == selected_plot:
            _rect(ctx, x - 2, 16, 28, 16, colors.UI_GOLD)
        _rect(ctx, x, 18, 24, 12, colors.UI_PANEL)
        _text(ctx, f"{i + 1}:{plot.stage or '-'}", x + 2, 27, 6)
    if selected_plot is not None and not 0 <= selected_plot < len(state.plots):
        raise ValueError("petak harus 0..8")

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

    # Bar aksi bawah.
    _rect(ctx, 0, 158, 320, 22, colors.UI_PANEL_HEADER)
    if not state.finished:
        if selected_plot is not None:
            plot = state.plots[selected_plot]
            actions = (("ROBUSTA", "ARABIKA") if not plot.variety
                       else ("SIRAM", "PUPUK", "PANEN"))
            for i, action in enumerate(actions):
                x = 5 + i * 37
                _rect(ctx, x, 162, 34, 13, colors.UI_PANEL)
                if action in ("SIRAM", "PUPUK"):
                    _icon(ctx, "water" if action == "SIRAM" else "fertilizer",
                          x + 1, 164)
                label = {"ROBUSTA": "ROB", "ARABIKA": "ARA"}.get(action, action)
                _text(ctx, label, x + (
                    9 if action in ("SIRAM", "PUPUK") else 2), 171, 6,
                    colors.UI_TEXT)
            _text(ctx, f"Petak {selected_plot + 1}: "
                       f"{plot.variety or 'kosong'}", 5, 156, 5,
                  colors.UI_MUTED)
        else:
            _text(ctx, "Pilih petak, Spasi = aksi", 5, 171,
                  6, colors.UI_TEXT_LIGHT)

        if state.batches:
            batch = state.batches[0]
            _text(ctx, f"{batch.stage} {batch.kg:.1f}kg", 124, 156, 5,
                  colors.UI_MUTED)
            if batch.stage == "dried":
                actions = ("LIGHT", "MED", "DARK")
            elif batch.stage == "roasted":
                actions = ("JUAL",)
            else:
                actions = ("PROSES",)
            for i, action in enumerate(actions):
                x = 124 + i * 38
                _rect(ctx, x, 162, 35, 13, colors.UI_PANEL)
                _text(ctx, action, x + 2, 171, 6, colors.UI_TEXT)
        _rect(ctx, 278, 162, 37, 13, colors.UI_GOLD)
        _text(ctx, "HARI +", 280, 171, 6, colors.UI_TEXT)

    # Pesan sesi dan tooltip (di area langit, tidak menutupi petak/pemain).
    if message:
        width = min(192, max(40, len(message) * 4 + 6))
        _rect(ctx, 4, 34, width, 10, colors.UI_PANEL, 0.95)
        _text(ctx, message[:46], 7, 41, 6, colors.UI_TEXT)
    if tooltip:
        width = min(192, max(36, len(tooltip) * 4 + 6))
        _rect(ctx, 4, 45, width, 10, colors.UI_PANEL, 0.92)
        _text(ctx, tooltip[:46], 7, 52, 6)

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
