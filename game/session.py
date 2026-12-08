"""State sesi milik satu koneksi WebSocket.

Session bukan bagian GameState: slot hotbar, tas, menu jual, debug, pesan, dan
FPS boleh berubah tanpa menyentuh aturan permainan.
"""
from __future__ import annotations

from dataclasses import dataclass, field


KNOCKOUT_SECONDS = 6.5  # pingsan di depan rumah: berbaring lalu bicara
KNOCKOUT_LIE = 2.4      # detik pertama: berbaring, tidak bisa bergerak


@dataclass
class Session:
    hotbar_slot: int = 0          # slot hotbar terpilih (0..6)
    hotbar_hidden: bool = False   # sembunyikan toolbar bawah (H)
    inventory_open: bool = False  # tas (E)
    sales_open: bool = False      # menu jual stand (F di stand)
    sales_index: int = 0          # kemasan terpilih di menu jual
    sales_scroll: int = 0         # baris pertama yang terlihat
    sales_market: str = "stand"   # pembeli menu jual: stand/festival/black_market
    warp_lock: float = 0.0        # jeda agar gerbang dimensi tidak memicu ulang
    clock: float = 6 * 60         # menit sejak 00:00 (lihat game.clock)
    tutorial_step: int = -1       # -1 = tutorial mati (lihat game.tutorial)
    tutorial_hidden: bool = False  # [T] sembunyikan kartu tutorial
    guide: object = None          # tutorial.Guide aktif (dihitung tiap frame)
    balance_seen: float | None = None  # untuk animasi +Rp/-Rp di kartu info
    balance_delta: float = 0.0
    balance_timer: float = 0.0
    show_data: bool = False
    tooltip: str = ""
    debug: bool = False
    message: str = ""
    message_timer: float = 0.0
    tv_message: str = "Prakiraan belum tersedia."
    batch_index: int = 0
    fade: float = 0.0
    cutscene: float = 0.0         # sisa detik cutscene masuk arena boss
    hurt: float = 0.0             # kilat merah saat hati berkurang
    knockout: float = 0.0         # sisa detik adegan pingsan (hati habis)
    fps: float = 0.0
    frame_ms: float = 0.0
    keys: set[str] = field(default_factory=set)
    help_visible: bool = True

    def say(self, text: str, seconds: float = 4.0) -> None:
        self.message = str(text)
        self.message_timer = float(seconds)

    def fade_out(self, seconds: float = 0.35) -> None:
        self.fade = max(self.fade, float(seconds))

    def tick(self, dt: float) -> None:
        if self.message_timer > 0:
            self.message_timer = max(0.0, self.message_timer - dt)
            if self.message_timer == 0:
                self.message = ""
        if self.balance_timer > 0:
            self.balance_timer = max(0.0, self.balance_timer - dt)
        if self.fade > 0:
            self.fade = max(0.0, self.fade - dt)
        if self.cutscene > 0:
            self.cutscene = max(0.0, self.cutscene - dt)
        if self.hurt > 0:
            self.hurt = max(0.0, self.hurt - dt)
        if self.knockout > 0:
            self.knockout = max(0.0, self.knockout - dt)

    def lying(self) -> bool:
        """Petani masih terbaring setelah pingsan (input gerak diabaikan)."""
        return self.knockout > KNOCKOUT_SECONDS - KNOCKOUT_LIE
        if self.warp_lock > 0:
            self.warp_lock = max(0.0, self.warp_lock - dt)
