"""Menu jual: pilih kemasan dari gudang pabrik (ala Harvest Moon).

Satu menu untuk tiga pembeli: stand kebun, stan festival, dan pasar gelap;
judul, faktor harga, dan permintaan mengikuti ``session.sales_market``.

Menu tidak menyimpan stok sendiri. Sumber kebenarannya tetap
``GameState.warehouse`` dan penjualan lewat ``Game.sell_packaged``, jadi
tampilan stand, gudang pabrik, dan saldo selalu sinkron.
"""
from __future__ import annotations

import cairo

from game.core import daily
from game.hud import hotbar
from game.core.logic import BLACK_MARKET_SALE_RATE, FESTIVAL_SALE_RATE, Game
from game.core.session import Session
from game.hud.ui import T, _rect, _text
from art.pixel import text_width


# pembeli -> (judul menu, faktor harga dasar)
MARKETS = {"stand": ("JUAL KOPI", 1.0),
           "festival": ("STAN FESTIVAL", FESTIVAL_SALE_RATE),
           "black_market": ("PASAR GELAP", BLACK_MARKET_SALE_RATE)}
EMPTY_NOTE = "Gudang kosong. Kemas kopi sangrai di pabrik dulu."

# Tata letak HUD 320x180; dipakai juga oleh app.handle_click.
PANEL = (24, 12, 272, 156)
LIST_X, LIST_Y = 34, 46
ROW_W, ROW_STEP, ROW_H = 252, 17, 15
VISIBLE_ROWS = 5
SELL_BTN = (34, 134, 58, 15)
CLOSE_BTN = (228, 134, 58, 15)
HINT_Y = 161


def _inside(x: float, y: float, box: tuple[int, int, int, int]) -> bool:
    bx, by, bw, bh = box
    return bx <= x < bx + bw and by <= y < by + bh


def _clamp(game: Game, session: Session) -> int:
    """Jaga indeks dan posisi gulir tetap valid; kembalikan jumlah kemasan."""
    count = len(game.state.warehouse)
    if count == 0:
        session.sales_index = session.sales_scroll = 0
        return 0
    index = max(0, min(session.sales_index, count - 1))
    top = max(0, min(session.sales_scroll, max(0, count - VISIBLE_ROWS)))
    if index < top:
        top = index
    elif index >= top + VISIBLE_ROWS:
        top = index - VISIBLE_ROWS + 1
    session.sales_index, session.sales_scroll = index, top
    return count


def open_menu(game: Game, session: Session, market: str = "stand") -> bool:
    """Buka menu pembeli ``market`` bila gudang berisi; False = kosong."""
    if not game.state.warehouse:
        return False
    session.sales_market = market if market in MARKETS else "stand"
    session.sales_open = True
    session.sales_index = min(session.sales_index,
                              len(game.state.warehouse) - 1)
    session.sales_scroll = 0
    session.keys.clear()  # jangan jalan saat menu terbuka
    _clamp(game, session)
    return True


def close(session: Session) -> None:
    session.sales_open = False


def move(game: Game, session: Session, step: int) -> None:
    """Geser pilihan atas/bawah, berputar di ujung daftar."""
    count = len(game.state.warehouse)
    if count == 0:
        return
    session.sales_index = (session.sales_index + step) % count
    _clamp(game, session)


def select(game: Game, session: Session, index: int) -> None:
    count = len(game.state.warehouse)
    if 0 <= index < count:
        session.sales_index = index
        _clamp(game, session)


def sell_selected(game: Game, session: Session) -> float | None:
    """Jual kemasan terpilih; tutup menu bila gudang menjadi kosong."""
    if _clamp(game, session) == 0:
        close(session)
        return None
    item = game.state.warehouse[session.sales_index]
    market = session.sales_market
    done, order = game.state.orders_done, dict(game.state.order)
    try:
        amount = game.sell_packaged(item, rate=MARKETS[market][1],
                                    market=market)
    except ValueError as exc:
        session.say(str(exc), 4.0)
        return None
    full = (" Pembeli ini mulai jenuh, coba tempat lain atau besok."
            if game.state.demand[market] < 0.6 else "")
    if game.state.orders_done > done:
        session.say(f"Pesanan {order['customer']} terpenuhi! Total "
                    f"+{hotbar.rupiah(amount)} (bonus +50%).", 5.0)
    else:
        session.say(
        f"Terjual {item.kg:.2f} kg {item.roast.upper()}. "
            f"Saldo +{hotbar.rupiah(amount)}.{full}", 5.0)
    if not game.state.warehouse:
        close(session)
    else:
        _clamp(game, session)
    return amount


def item_at(game: Game, session: Session, x: float,
            y: float) -> int | None:
    """Indeks kemasan pada baris daftar yang diklik, atau None."""
    _clamp(game, session)
    if not (LIST_X <= x < LIST_X + ROW_W
            and LIST_Y <= y < LIST_Y + VISIBLE_ROWS * ROW_STEP):
        return None
    row = int((y - LIST_Y) // ROW_STEP)
    index = session.sales_scroll + row
    return index if 0 <= row < VISIBLE_ROWS and index < len(
        game.state.warehouse) else None


def click(game: Game, session: Session, x: float, y: float) -> bool:
    """Klik menu: pilih baris, jual, atau tutup. True bila ditangani."""
    if not session.sales_open:
        return False
    if _inside(x, y, CLOSE_BTN):
        close(session)
        return True
    if _inside(x, y, SELL_BTN):
        sell_selected(game, session)
        return True
    index = item_at(game, session, x, y)
    if index is not None:
        select(game, session, index)
        return True
    return False


def tooltip_at(game: Game, session: Session, x: float, y: float) -> str:
    if not session.sales_open:
        return ""
    if _inside(x, y, SELL_BTN):
        return "Jual kemasan terpilih (Spasi)"
    if _inside(x, y, CLOSE_BTN):
        return "Tutup stand (Esc)"
    index = item_at(game, session, x, y)
    if index is not None:
        item = game.state.warehouse[index]
        return f"Pilih {item.roast.upper()} {item.kg:.1f} kg"
    return ""


def _center(ctx: cairo.Context, value: str, x: int, y: int, size: int,
            color: tuple[float, float, float]) -> None:
    _text(ctx, value, x - int(text_width(value) / 2), y, size,
          color)


def _right(ctx: cairo.Context, value: str, x: int, y: int, size: int,
           color: tuple[float, float, float]) -> None:
    _text(ctx, value, x - int(text_width(value)), y, size, color)


def _grade_label(item) -> str:
    grades = item.grades or {}
    parts = [f"{grade}{grades[grade]}" for grade in ("A", "B", "C")
             if grades.get(grade)]
    return " ".join(parts) if parts else "-"


def _row_text(index: int, item, rate: float = 1.0) -> str:
    price = round(item.price * rate)  # harga kini, ikut permintaan stand
    return (f"{index + 1:>2}  {item.roast.upper():<6}  {item.kg:>5.1f} KG  "
            f"MUTU {_grade_label(item):<8} {hotbar.rupiah(price)}")


def draw(ctx: cairo.Context, game: Game, session: Session) -> None:
    """Gambar menu di kanvas HUD 320x180 (dipanggil setelah draw_ui)."""
    if not session.sales_open:
        return
    ctx.save()
    ctx.set_source_rgba(0.05, 0.04, 0.03, 0.62)
    ctx.paint()

    px, py, pw, ph = PANEL
    _rect(ctx, px, py, pw, ph, T.panel)
    _rect(ctx, px, py, pw, 18, T.wood)
    title, base = MARKETS[session.sales_market]
    _text(ctx, title, px + 8, py + 13, 9, T.light)
    _right(ctx, f"SALDO {hotbar.rupiah(game.state.balance)}", px + pw - 8,
           py + 13, 6, T.gold)
    market = session.sales_market
    rate = game.market_rate(market, base)  # termasuk kabar pagi
    demand = game.state.demand.get(market, 1.0)
    factor = f"x{base:g}".replace(".", ",")
    hot = rate > base * demand + 1e-9  # kabar pagi menaikkan harga
    _text(ctx, f"STOK GUDANG · HARGA {factor} · PERMINTAAN {demand:.0%}"
          + (" · HARGA NAIK!" if hot else ""),
          px + 8, py + 26, 6, T.good if hot else
          T.accent if demand < 0.75 else T.muted)
    order = game.state.order

    count = _clamp(game, session)
    if count == 0:
        _center(ctx, "GUDANG KOSONG", px + pw // 2, py + 66, 8, T.muted)
        _center(ctx, "KEMAS KOPI SANGRAI DI PABRIK", px + pw // 2,
                py + 82, 6, T.muted)
    else:
        first = session.sales_scroll
        last = min(first + VISIBLE_ROWS, count)
        _right(ctx, f"{first + 1}-{last}/{count}", px + pw - 8, py + 26, 6,
               T.muted)
        for row in range(VISIBLE_ROWS):
            index = first + row
            if index >= count:
                break
            item = game.state.warehouse[index]
            ry = LIST_Y + row * ROW_STEP
            chosen = index == session.sales_index
            if chosen:
                _rect(ctx, LIST_X - 4, ry - 3, ROW_W + 8, ROW_H, T.gold)
            elif row % 2 == 1:
                _rect(ctx, LIST_X - 4, ry - 3, ROW_W + 8, ROW_H, T.slot,
                      0.55)
            wanted = daily.matches(order, item.roast, item.grades)
            _text(ctx, _row_text(index, item, rate), LIST_X, ry + 9, 6,
                  T.good if wanted and not chosen else T.text)

    _rect(ctx, *SELL_BTN, T.gold if count else T.muted)
    _center(ctx, "JUAL", SELL_BTN[0] + SELL_BTN[2] // 2, SELL_BTN[1] + 11, 6,
            T.text)
    _rect(ctx, *CLOSE_BTN, T.wood)
    _center(ctx, "TUTUP", CLOSE_BTN[0] + CLOSE_BTN[2] // 2, CLOSE_BTN[1] + 11,
            6, T.light)
    if order:  # baris hijau = cocok pesanan
        _center(ctx, f"PESANAN {order['customer'].upper()}: "
                f"{daily.describe(order).upper()} · BONUS +50% (HIJAU)",
                px + pw // 2, HINT_Y, 6, T.good)
    else:
        _center(ctx, "PANAH PILIH  SPASI JUAL  ESC TUTUP", px + pw // 2,
                HINT_Y, 6, T.muted)
    ctx.restore()
