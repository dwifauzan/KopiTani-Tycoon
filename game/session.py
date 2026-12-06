"""State sesi milik satu koneksi WebSocket.

Session bukan bagian GameState: slot hotbar, tas, menu jual, debug, pesan, dan
FPS boleh berubah tanpa menyentuh aturan permainan.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Session:
    hotbar_slot: int = 0          # slot hotbar terpilih (0..6)
    hotbar_hidden: bool = False   # sembunyikan toolbar bawah (H)
    inventory_open: bool = False  # tas (E)
    sales_open: bool = False      # menu jual stand (Spasi di stand)
    sales_index: int = 0          # kemasan terpilih di menu jual
    sales_scroll: int = 0         # baris pertama yang terlihat
    warp_lock: float = 0.0        # jeda agar gerbang dimensi tidak memicu ulang
    clock: float = 6 * 60         # menit sejak 00:00 (lihat game.clock)
    tutorial_step: int = -1       # -1 = tutorial mati (lihat game.tutorial)
    tutorial_hidden: bool = False  # [T] sembunyikan kartu tutorial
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
        if self.warp_lock > 0:
            self.warp_lock = max(0.0, self.warp_lock - dt)
