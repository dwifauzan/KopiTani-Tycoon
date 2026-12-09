"""Tutorial permainan pertama: tunjukkan, jangan ceritakan.

Satu langkah aktif, maju otomatis saat syaratnya terpenuhi (dicek tiap
frame). ``session.tutorial_step`` -1 = mati. Tiap frame ``guide`` membaca
state dan memberi SATU aksi berikutnya: teks pendek (``[X]`` = tombol),
slot hotbar yang perlu dipilih, dan objek tujuan di dunia (diberi penanda).
"""
from __future__ import annotations

from typing import NamedTuple

_PROCESSED = ("drying", "dried", "roasted")
# Interaksi pabrik untuk tiap tahap batch (penanda di mesin yang tepat).
_MACHINE = {"harvested": "sorting", "sorted": "processing",
            "pulped": "processing", "drying": "processing",
            "dried": "roasting", "roasted": "packaging"}

# (judul, syarat selesai(game, manager))
STEPS = (
    ("Cangkul tanah", lambda g, m: any(p.tilled for p in g.state.plots)),
    ("Tanam bibit", lambda g, m: any(p.variety for p in g.state.plots)),
    ("Siram tanaman",
     lambda g, m: any(p.watered or p.growth > 0 for p in g.state.plots)),
    ("Tunggu & panen",
     lambda g, m: bool(g.state.batches) or g.state.sold_kg > 0),
    ("Ke pabrik", lambda g, m: m.active_name == "factory"),
    ("Olah kopi",
     lambda g, m: any(b.stage in _PROCESSED for b in g.state.batches)
     or g.state.sold_kg > 0),
    ("Jemur & sangrai",
     lambda g, m: any(b.stage == "roasted" for b in g.state.batches)
     or g.state.sold_kg > 0),
    ("Jual kopi", lambda g, m: g.state.sold_kg > 0),
)


class Guide(NamedTuple):
    text: str                               # aksi berikutnya, "[X]" = tombol
    slot: int | None = None                 # slot hotbar yang perlu dipilih
    target: tuple[str, str] | None = None   # (scene, nama interaksi)


def advance(game, manager) -> None:
    session = manager.session
    while 0 <= session.tutorial_step < len(STEPS):
        title, done = STEPS[session.tutorial_step]
        if not done(game, manager):
            return
        session.tutorial_step += 1
        if session.tutorial_step == len(STEPS):
            session.tutorial_step = -1
            session.say("Tutorial selesai! Kumpulkan uang sampai target "
                        "bintang sebelum musim habis.", 8.0)
        else:
            session.say(f"Bagus! {title} selesai. Berikutnya: "
                        f"{STEPS[session.tutorial_step][0]}.", 3.5)


def _go(manager, scene: str, target: str, text: str) -> Guide:
    """Arahkan ke ``target`` di ``scene``; bila di scene lain, ke pintunya."""
    here = manager.active_name
    if here == scene:
        return Guide(text, target=(scene, target))
    if here in ("house", "factory"):
        return Guide("Keluar dulu [F]", target=(here, "exit"))
    if here != "outdoor":
        return Guide("Kembali ke kebun [F]", target=(here, f"{here}_return"))
    door, word = {"house": ("house_door", "rumah"),
                  "factory": ("factory_door", "pabrik")}[scene]
    return Guide(f"Masuk {word} [F]", target=("outdoor", door))


def _plot(game, want) -> int | None:
    return next((i for i, p in enumerate(game.state.plots) if want(p)), None)


def _use(game, manager, slot: int, item: str, index: int | None,
         verb: str) -> Guide:
    """Pilih item hotbar dulu, lalu pakai di petak ``index``."""
    from game.hud import hotbar
    if index is None:
        return Guide(verb)
    if hotbar.selected(game, manager.session) != item:
        return Guide(f"Pilih {hotbar.TOOL_NAMES[item].lower()} "
                     f"[{slot + 1}]", slot=slot)
    return _go(manager, "outdoor", f"plot:{index}",
               f"{verb} petak {index + 1} [F]")


def _sleep(manager, why: str) -> Guide:
    from game.core import clock
    if manager.session.clock < clock.BEDTIME:
        return _go(manager, "house", "bed",
                   f"{why} Tidur mulai {clock.hhmm(clock.BEDTIME)}")
    return _go(manager, "house", "bed", f"{why} Tidur [F]")


def guide(game, manager) -> Guide | None:
    """Satu aksi berikutnya untuk langkah aktif; None bila tutorial mati."""
    session, state = manager.session, game.state
    step = session.tutorial_step
    if not 0 <= step < len(STEPS):
        return None
    if step == 0:
        return _use(game, manager, 0, "hoe",
                    _plot(game, lambda p: not p.tilled), "Cangkul")
    if step == 1:
        return _use(game, manager, 2, "seed:Arabika",
                    _plot(game, lambda p: p.tilled and not p.variety),
                    "Tanam di")
    if step == 2:
        return _use(game, manager, 1, "water",
                    _plot(game, lambda p: p.variety and not p.watered),
                    "Siram")
    if step == 3:
        ripe = next((i for i, p in enumerate(state.plots)
                     if p.mature_day is not None
                     and game.ripeness(i) >= game.config.grade_red_at), None)
        if ripe is not None:
            return _go(manager, "outdoor", f"plot:{ripe}",
                       "Panen ceri merah [F]")
        dry = _plot(game, lambda p: p.variety and not p.watered)
        if dry is not None:
            return _use(game, manager, 1, "water", dry, "Siram")
        return _sleep(manager, "Tunggu ceri merah.")
    if not state.batches:
        return _go(manager, "factory", "sorting", "Pabrik kopi")
    index = session.batch_index
    batch = state.batches[index if 0 <= index < len(state.batches) else 0]
    if step == 4:
        return _go(manager, "factory", "sorting", "Pabrik kopi")
    if step in (5, 6):
        if batch.stage == "drying" and state.day < batch.ready_day:
            return _sleep(manager, f"Jemur s/d hari {batch.ready_day}.")
        machine = _MACHINE[batch.stage]
        if manager.active_name != "factory":
            return _go(manager, "factory", machine, "")
        from game.hud import ui
        buttons = ui.bar_buttons(game, "factory", index)
        text = ("Pilih sangrai [1] [2] [3]" if batch.stage == "dried"
                else f"{buttons[0][0].title()} [1]" if buttons
                else "Tunggu mesin")
        return Guide(text, target=("factory", machine))
    # Langkah 8: kemas di pabrik, lalu jual di stand.
    if not state.warehouse:
        if manager.active_name != "factory":
            return _go(manager, "factory", "packaging", "")
        return Guide("Kemas kopi [1]", target=("factory", "packaging"))
    return _go(manager, "outdoor", "stand", "Jual di stand [F]")
