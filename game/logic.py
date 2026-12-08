"""Aturan tanam sampai jual, terpisah dari render dan input WebSocket."""
from __future__ import annotations

from math import isfinite

from game.boss_quiz import SEALS, Challenge
from game.data_loader import RegionMonth
from game.formulas import Config, drying_days, growth_per_day, sale_value
from game.state import Batch, GameState, PackagedCoffee, Plot


# Harga sementara per kemasan sampai sistem harga produk jadi ditentukan.
PLACEHOLDER_PACKAGE_PRICE_IDR = 10_000.0
# Dimensi festival membeli lebih mahal; pasar gelap paling berani.
FESTIVAL_SALE_RATE = 1.5
BLACK_MARKET_SALE_RATE = 2.5
# Urutan rune (0..2) untuk tiga segel Sang Penguasa.
BOSS_REWARD_IDR = 100_000.0
MAX_HEARTS = 3


class Game:
    def __init__(self, records: dict[tuple[str, int], RegionMonth], config: Config,
                 region_id: str, month: int) -> None:
        self.records = records
        self.config = config
        self.state = GameState(config.starting_balance, region_id, month)
        self.data  # fail early if the selected region/month has no data

    @property
    def data(self) -> RegionMonth:
        try:
            return self.records[(self.state.region_id, self.state.month)]
        except KeyError as exc:
            raise ValueError("data wilayah/bulan tidak tersedia") from exc

    def select_region(self, region_id: str, month: int) -> None:
        self._active()
        if (region_id, month) not in self.records:
            raise ValueError("data wilayah/bulan tidak tersedia")
        self.state.region_id, self.state.month = region_id, month

    def _active(self) -> None:
        if self.state.finished:
            raise ValueError("musim sudah berakhir")

    def _plot(self, index: int) -> Plot:
        if type(index) is not int or not 0 <= index < len(self.state.plots):
            raise ValueError(f"petak harus 1..{len(self.state.plots)}")
        return self.state.plots[index]

    def till(self, index: int) -> None:
        """Cangkul petak (gratis); syarat sebelum menanam."""
        self._active()
        plot = self._plot(index)
        if plot.variety:
            raise ValueError("petak sudah ditanami")
        if plot.tilled:
            raise ValueError("petak sudah dicangkul")
        plot.tilled = True

    def plant(self, index: int, variety: str) -> None:
        self._active()
        plot = self._plot(index)
        if variety not in ("Robusta", "Arabika") or plot.variety:
            raise ValueError("varietas tidak dikenal atau petak sudah ditanam")
        if not plot.tilled:
            raise ValueError("cangkul tanah dulu")
        plot.variety = variety

    def care(self, index: int, action: str) -> None:
        self._active()
        plot = self._plot(index)
        if action not in ("water", "fertilize"):
            raise ValueError("tindakan tidak dikenal")
        if not plot.variety:
            raise ValueError("petak masih kosong, tanam dulu")
        if plot.stage == 4:
            raise ValueError("pohon sudah berbuah, tidak perlu dirawat")
        flag = "watered" if action == "water" else "fertilized"
        cost = self.config.water_cost if action == "water" else self.config.fertilizer_cost
        if getattr(plot, flag):
            raise ValueError("sudah disiram hari ini" if action == "water"
                             else "sudah dipupuk hari ini")
        if self.state.balance < cost:
            raise ValueError(f"saldo kurang: butuh Rp {cost:g}")
        setattr(plot, flag, True)
        self.state.balance -= cost

    def advance_day(self) -> None:
        self._active()
        if self.state.day >= self.config.season_days:
            self.state.finished = True
            return
        for plot in self.state.plots:
            if plot.variety and plot.growth < 1:
                plot.growth = min(1.0, plot.growth + growth_per_day(
                    self.data.rain_mm, self.data.temp_c, plot.watered,
                    plot.fertilized, self.config))
                if plot.growth >= 0.75 and plot.mature_day is None:
                    plot.mature_day = self.state.day + 1
            plot.watered = plot.fertilized = False
        self.state.day += 1

    def ripeness(self, index: int) -> float:
        plot = self._plot(index)
        if plot.mature_day is None:
            return 0.0
        return min(1.0, max(0.0, (self.state.day - plot.mature_day) / self.config.ripen_days))

    def harvest(self, index: int, berry_ripeness: list[float] | None = None) -> Batch:
        self._active()
        plot = self._plot(index)
        if plot.mature_day is None:
            raise ValueError("pohon belum berbuah")
        berries = berry_ripeness if berry_ripeness is not None else [self.ripeness(index)]
        if not isinstance(berries, list) or not berries or any(
                isinstance(v, bool) or not isinstance(v, (int, float))
                or not isfinite(v) or not 0 <= v <= 1 for v in berries):
            raise ValueError("kematangan ceri harus 0..1 dan tidak kosong")
        grades = {grade: 0 for grade in ("A", "B", "C")}
        for value in berries:
            grade = ("A" if value >= self.config.grade_red_at else
                     "B" if value >= self.config.grade_yellow_at else "C")
            grades[grade] += 1
        kg = self.data.yield_kg_per_ha / self.config.trees_per_ha
        batch = Batch(kg=kg, grades=grades)
        self.state.batches.append(batch)
        self.state.plots[index] = Plot(tilled=True)  # tanah tetap gembur
        return batch

    def process(self, batch: Batch, step: str, roast: str | None = None) -> None:
        self._active()
        if not any(item is batch for item in self.state.batches):
            raise ValueError("batch bukan milik permainan ini")
        next_step = {"harvested": "sorted", "sorted": "pulped",
                     "pulped": "drying", "drying": "dried", "dried": "roasted"}
        if next_step.get(batch.stage) != step:
            raise ValueError("urutan proses tidak valid")
        if step == "dried" and self.state.day < batch.ready_day:
            raise ValueError("penjemuran belum selesai")
        if step == "roasted":
            if roast not in self.config.roast_factors:
                raise ValueError("tingkat roasting tidak dikenal")
            batch.roast = roast
        if step == "drying":
            batch.ready_day = self.state.day + drying_days(self.data.rain_mm, self.config)
        batch.stage = step

    def package(self, batch: Batch) -> PackagedCoffee:
        """Pindahkan batch sangrai ke gudang sebagai satu kemasan siap jual."""
        self._active()
        if not any(item is batch for item in self.state.batches):
            raise ValueError("batch bukan milik permainan ini")
        if batch.stage != "roasted" or batch.roast is None:
            raise ValueError("hanya kopi sangrai yang bisa dikemas")
        item = PackagedCoffee(
            kg=batch.kg, grades=dict(batch.grades), roast=batch.roast,
            price=PLACEHOLDER_PACKAGE_PRICE_IDR,
            packaged_day=self.state.day)
        self.state.batches.remove(batch)
        self.state.warehouse.append(item)
        return item

    def sell(self, item: Batch | PackagedCoffee) -> float:
        """Jual batch sangrai (API lama) atau satu kemasan dari gudang.

        Jalur utama permainan adalah ``package`` lalu ``sell_packaged``.
        ``Batch`` tetap diterima agar pemanggil lama tidak langsung rusak.
        """
        self._active()
        if isinstance(item, Batch):
            if (not any(batch is item for batch in self.state.batches)
                    or item.stage != "roasted" or item.roast is None):
                raise ValueError("batch belum siap dijual")
            amount = sale_value(item.kg, self.data.price_idr_per_kg,
                                item.grades, item.roast, self.config)
            total = sum(item.grades.values())
            self.state.sold_kg += item.kg
            if total:
                self.state.sold_grade_a_kg += (
                    item.kg * item.grades.get("A", 0) / total)
            self.state.balance += amount
            self.state.batches.remove(item)
            return amount
        return self.sell_packaged(item)

    def sell_packaged(self, item: PackagedCoffee | None = None,
                      rate: float = 1.0) -> float:
        """Jual kemasan tertentu (default tertua) dengan faktor harga.

        ``rate`` dipakai stan festival dan pasar gelap; penjualan biasa
        memakai 1.0 sehingga harga kemasan tidak berubah.
        """
        self._active()
        if isinstance(rate, bool) or not isfinite(rate) or rate <= 0:
            raise ValueError("faktor harga harus angka positif")
        if item is None:
            if not self.state.warehouse:
                raise ValueError("gudang belum berisi kopi kemasan")
            item = self.state.warehouse[0]
        if not any(entry is item for entry in self.state.warehouse):
            raise ValueError("kemasan bukan milik gudang ini")
        amount = item.price * rate
        total = sum(item.grades.values())
        self.state.sold_kg += item.kg
        if total:
            self.state.sold_grade_a_kg += (
                item.kg * item.grades.get("A", 0) / total)
        self.state.balance += amount
        self.state.warehouse.remove(item)
        return amount

    # ------------------------------------------------------- Sang Penguasa
    def boss_revive(self) -> None:
        """Pulihkan hati penuh (setelah pingsan di arena boss)."""
        self.state.hearts = MAX_HEARTS

    def boss_challenge(self) -> Challenge | None:
        """Soal segel aktif (kuis / teka-teki urutan); None bila tumbang."""
        if self.state.boss_defeated:
            return None
        pool = SEALS[max(0, min(self.state.boss_stage, len(SEALS) - 1))]
        return pool[self.state.boss_pick % len(pool)]

    def boss_sequence(self) -> tuple[int, ...]:
        """Jawaban segel aktif sebagai urutan brazier; kosong bila tumbang."""
        challenge = self.boss_challenge()
        return challenge.answer if challenge else ()

    def boss_input(self, rune: int) -> tuple[bool, str]:
        """Nyalakan brazier ``rune`` sebagai jawaban; kembalikan (benar, pesan).

        Salah: progres segel hilang dan soal diganti (tidak bisa menebak).
        """
        self._active()
        if self.state.boss_defeated:
            return False, "Sang Penguasa sudah tumbang. Dimensi ini tenang."
        if type(rune) is not int or not 0 <= rune <= 2:
            raise ValueError("rune harus 0..2")
        challenge = self.boss_challenge()
        sequence = challenge.answer
        if rune != sequence[self.state.boss_progress]:
            self.state.boss_progress = 0
            self.state.boss_pick += 1
            self.state.hearts = max(0, self.state.hearts - 1)
            if self.state.hearts == 0:
                return False, (f"Salah! {challenge.explain} Hatimu habis, "
                               "kamu terlempar pulang.")
            return False, (f"Salah! {challenge.explain} Hati "
                           f"-1, sisa {self.state.hearts}.")
        self.state.boss_progress += 1
        if self.state.boss_progress < len(sequence):
            return True, (f"Benar, lanjutkan urutannya "
                          f"({self.state.boss_progress}/{len(sequence)}).")
        self.state.boss_progress = 0
        self.state.boss_pick = 0
        self.state.boss_stage += 1
        if self.state.boss_stage >= len(SEALS):
            self.state.boss_defeated = True
            self.state.balance += BOSS_REWARD_IDR
            reward = f"{BOSS_REWARD_IDR:,.0f}".replace(",", ".")
            return True, (f"Benar! Segel terakhir pecah, Sang Penguasa "
                          f"tumbang. Hadiah Rp {reward} masuk saldo.")
        return True, (f"Benar! {challenge.explain} Segel "
                      f"{self.state.boss_stage} pecah.")

    def stars(self) -> int:
        if not self.state.finished:
            raise ValueError("musim belum berakhir")
        if self.state.balance <= self.config.starting_balance:
            return 0
        if self.state.balance < self.config.star_target:
            return 1
        if self.state.sold_kg and self.state.sold_grade_a_kg / self.state.sold_kg >= 0.7:
            return 3
        return 2
