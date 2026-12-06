"""Tutorial permainan pertama: satu langkah aktif, maju otomatis saat
syaratnya terpenuhi (dicek tiap frame). ``session.tutorial_step`` -1 = mati."""
from __future__ import annotations

_PROCESSED = ("drying", "dried", "roasted")

# (judul, petunjuk, syarat selesai(game, manager))
STEPS = (
    ("Cangkul tanah",
     "Pilih cangkul [1], jalan (A/D) ke petak tanah di kebun, tekan Spasi.",
     lambda g, m: any(p.tilled for p in g.state.plots)),
    ("Tanam bibit",
     "Pilih bibit Arabika [3] atau Robusta [4], lalu Spasi di petak yang "
     "sudah dicangkul.",
     lambda g, m: any(p.variety for p in g.state.plots)),
    ("Siram tanaman",
     "Pilih penyiram [2] lalu Spasi. Menyiram gratis. Pupuk [5] berbayar "
     "tapi mempercepat tumbuh.",
     lambda g, m: any(p.watered or p.growth > 0 for p in g.state.plots)),
    ("Tunggu & panen",
     "Tidur di kasur rumah untuk ganti hari. Siram tiap hari. Saat ceri "
     "merah (tanda !), tekan Spasi untuk panen.",
     lambda g, m: bool(g.state.batches) or g.state.sold_kg > 0),
    ("Ke pabrik",
     "Hasil panen masuk tas (E). Jalan ke Pabrik Kopi dan tekan Spasi di "
     "pintunya.",
     lambda g, m: m.active_name == "factory"),
    ("Olah kopi",
     "Tekan 1 berulang: SORTIR, KUPAS, CUCI sampai kopi dijemur. Pilih "
     "batch lain di slot 6-7.",
     lambda g, m: any(b.stage in _PROCESSED for b in g.state.batches)
     or g.state.sold_kg > 0),
    ("Jemur & sangrai",
     "Jemur butuh beberapa hari (tidur). Setelah siap tekan 1 ANGKAT, lalu "
     "pilih sangrai 1-3.",
     lambda g, m: any(b.stage == "roasted" for b in g.state.batches)
     or g.state.sold_kg > 0),
    ("Jual kopi",
     "Kemas kopi sangrai di meja kemas pabrik. Di stand, tekan Spasi lalu "
     "pilih kemasan gudang dan jual.",
     lambda g, m: g.state.sold_kg > 0),
)


def advance(game, manager) -> None:
    session = manager.session
    while 0 <= session.tutorial_step < len(STEPS):
        if not STEPS[session.tutorial_step][2](game, manager):
            return
        session.tutorial_step += 1
        if session.tutorial_step == len(STEPS):
            session.tutorial_step = -1
            session.say("Tutorial selesai! Kumpulkan uang sampai target "
                        "bintang sebelum musim habis.", 8.0)
