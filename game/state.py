"""State permainan murni; tidak menyimpan objek grafika."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Plot:
    variety: str | None = None
    tilled: bool = False  # dicangkul dulu sebelum bisa ditanami
    growth: float = 0.0
    mature_day: int | None = None
    watered: bool = False
    fertilized: bool = False
    fed_days: int = 0  # hari dipupuk selama tumbuh; menambah berat panen

    @property
    def stage(self) -> int:
        return min(4, int(self.growth * 4) + 1) if self.variety else 0


@dataclass
class Batch:
    kg: float
    grades: dict[str, int]
    stage: str = "harvested"
    ready_day: int = 0
    roast: str | None = None


@dataclass
class PackagedCoffee:
    """Produk sangrai yang sudah dikemas dan disimpan di gudang."""
    kg: float
    grades: dict[str, int]
    roast: str
    price: float
    packaged_day: int = 1


@dataclass
class GameState:
    balance: float
    region_id: str
    month: int
    day: int = 1
    plots: list[Plot] = field(default_factory=lambda: [Plot() for _ in range(5)])
    batches: list[Batch] = field(default_factory=list)
    warehouse: list[PackagedCoffee] = field(default_factory=list)
    sold_kg: float = 0.0
    sold_grade_a_kg: float = 0.0
    finished: bool = False
    # Dimensi Sang Penguasa: urutan rune yang sudah beres (0..3) dan posisi
    # input pada urutan aktif. Disimpan agar teka-teki tidak reset saat load.
    boss_stage: int = 0
    boss_progress: int = 0
    boss_defeated: bool = False
    boss_pick: int = 0  # soal ke berapa di pool segel aktif; naik saat salah
    hearts: int = 3     # nyawa petani di arena boss; salah jawab = -1
    # Permintaan tiap pembeli (1 = penuh). Tiap penjualan menurunkannya,
    # tiap hari pulih: menjual semua ke satu tempat makin tidak untung.
    demand: dict[str, float] = field(default_factory=dict)
    # Kabar pagi (game.daily.EVENTS) dan pesanan pembeli aktif ({} = belum
    # ada); dict biasa agar simpanan JSON tetap sederhana.
    event: str = "biasa"
    order: dict = field(default_factory=dict)
    orders_done: int = 0
