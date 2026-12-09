"""Hotbar & tas: alat/bibit tetap + batch kopi hasil panen.

Satu aturan (``plot_use``) dipakai untuk label "[F] ..." dan aksinya,
sehingga pemain selalu tahu apa yang terjadi sebelum menekan.
"""
from __future__ import annotations

from game.core.logic import Game
from game.core.session import Session

HOTBAR_SIZE = 7
BAG_ROWS = 3  # baris 1 tas = hotbar
TOOLS = ("hoe", "water", "seed:Arabika", "seed:Robusta", "fertilizer")
TOOL_NAMES = {"hoe": "Cangkul", "water": "Penyiram",
              "seed:Arabika": "Bibit Arabika", "seed:Robusta": "Bibit Robusta",
              "fertilizer": "Pupuk"}
BATCH_WORD = {"harvested": "panen", "sorted": "tersortir",
              "pulped": "terkupas", "drying": "dijemur", "dried": "kering",
              "roasted": "sangrai"}


def rupiah(value: float) -> str:
    return f"Rp {value:,.0f}".replace(",", ".")


def cost(value: float) -> str:
    return rupiah(value) if value else "gratis"


def bag(game: Game) -> list[str | None]:
    """Semua slot tas: 5 alat, lalu batch kopi (slot 6-7 masuk hotbar)."""
    items: list[str | None] = list(TOOLS)
    items += [f"batch:{i}" for i in range(len(game.state.batches))]
    size = HOTBAR_SIZE * BAG_ROWS
    return (items + [None] * size)[:size]


def selected(game: Game, session: Session) -> str | None:
    return bag(game)[session.hotbar_slot]


def select(game: Game, session: Session, slot: int) -> None:
    """Pilih slot tas; batch yang dipilih jadi batch aktif di pabrik."""
    if not 0 <= slot < HOTBAR_SIZE * BAG_ROWS:
        raise ValueError("slot tidak ada")
    item = bag(game)[slot]
    if slot < HOTBAR_SIZE:
        session.hotbar_slot = slot
    if item and item.startswith("batch:"):
        session.batch_index = int(item.split(":")[1])


def item_name(game: Game, item: str | None) -> str:
    if item is None:
        return ""
    cfg = game.config
    if item == "water":
        return f"Penyiram ({cost(cfg.water_cost)})"
    if item == "fertilizer":
        return f"Pupuk ({cost(cfg.fertilizer_cost)})"
    if item in TOOL_NAMES:
        return TOOL_NAMES[item]
    batch = game.state.batches[int(item.split(":")[1])]
    name = f"Kopi {BATCH_WORD[batch.stage]} {batch.kg:.2f} kg"
    if batch.stage == "drying":
        name += f", siap hari {batch.ready_day}"
    if batch.stage == "roasted":
        name += ", kemas di pabrik"
    return name


def plot_use(game: Game, index: int, item: str | None) -> tuple[str, str]:
    """Aksi item terpilih pada petak: (kode, label). Panen selalu dengan
    tangan bila ceri sudah merah, apa pun itemnya."""
    plot, cfg, n = game.state.plots[index], game.config, index + 1
    if plot.mature_day is not None:
        ripe = game.ripeness(index)
        if ripe >= cfg.grade_red_at:
            if game.overripe_days(index):
                return "harvest", f"Panen petak {n} (kelewat matang!)"
            return "harvest", f"Panen petak {n}"
        return "wait", f"Belum matang ({ripe:.0%})"
    if item == "hoe":
        if plot.variety:
            return "none", "Petak sudah ditanami"
        if plot.tilled:
            return "none", "Sudah dicangkul, pilih bibit [3]/[4]"
        return "till", f"Cangkul petak {n}"
    if item and item.startswith("seed:"):
        variety = item.split(":")[1]
        if plot.variety:
            return "none", "Petak sudah ditanami"
        if not plot.tilled:
            return "none", "Cangkul dulu [1]"
        return f"plant:{variety}", f"Tanam {variety}"
    if item in ("water", "fertilizer"):
        if not plot.variety:
            return "none", "Tanam bibit dulu"
        if item == "water":
            if plot.watered:
                return "none", "Sudah disiram hari ini"
            return "water", f"Siram ({cost(cfg.water_cost)})"
        if plot.fertilized:
            return "none", "Sudah dipupuk hari ini"
        return "fertilize", f"Pupuk ({cost(cfg.fertilizer_cost)})"
    if not plot.variety:
        return "none", ("Pilih bibit [3]/[4]" if plot.tilled
                        else "Pilih cangkul [1]")
    return "none", "Pilih penyiram [2] / pupuk [5]"
