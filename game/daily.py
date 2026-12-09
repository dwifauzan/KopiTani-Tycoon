"""Kabar pagi dan pesanan pembeli: tujuan kecil yang berganti tiap hari.

Murni & deterministik: acakan diberi seed wilayah-bulan-hari, jadi muat
ulang simpanan atau tes selalu mendapat kabar dan pesanan yang sama.
Latar riset (Winarno & Harijani 2022; Putra dkk. 2025): petani yang menjual
langsung ke konsumen menyimpan bagian harga jauh lebih besar daripada lewat
tengkulak, dan mutu produk paling berpengaruh pada nilai tambah.
"""
from __future__ import annotations

import random

# id -> (judul TV, kabar pagi). Efeknya dibaca game.logic.
EVENTS = {
    "biasa": ("CERAH BERAWAN", "Hari tenang. Kebun menunggu tanganmu."),
    "hujan": ("HUJAN SEMALAM", "Hujan semalam: semua pohon sudah tersiram."),
    "terik": ("TERIK", "Matahari terik: jemuran kopi kering sehari lebih "
              "cepat."),
    "harga": ("HARGA NAIK", "Harga kopi naik: semua pembeli bayar +20% hari "
              "ini."),
    "festival": ("FESTIVAL RAMAI", "Festival ramai: stan festival bayar +30% "
                 "dan permintaannya penuh."),
    "hama": ("AWAS HAMA", "Hama penggerek buah! Pohon tak dipupuk hari "
             "ini tumbuh setengah."),
}
# Hari tenang lebih sering agar kejutan terasa istimewa.
_WEIGHTS = {"biasa": 4, "hujan": 2, "terik": 2, "harga": 1, "festival": 1,
            "hama": 1}
PRICE_BOOST = 1.2
FESTIVAL_BOOST = 1.3

# Pembeli langsung: nama dan alasan singkat, sesuai saluran pasar riset.
CUSTOMERS = (
    ("Kedai Senja", "kafe di kota"),
    ("Bu Ratna", "warung kopi desa"),
    ("Roastery Malang", "penyangrai kecil"),
    ("Koperasi Tani", "toko koperasi"),
    ("Hotel Bromo", "sarapan tamu"),
    ("Pak Darto", "penikmat kopi tubruk"),
)
ORDER_DAYS = 4      # tenggat pesanan
ORDER_BONUS = 0.5   # bonus +50% harga kemasan bila pesanan terpenuhi
GRADE_A_SHARE = 0.5  # "mutu A" = minimal separuh ceri grade A


def _rng(region: str, month: int, day: int, what: str) -> random.Random:
    return random.Random(f"{region}-{month}-{day}-{what}")


def roll_event(region: str, month: int, day: int) -> str:
    if day <= 2:  # dua hari pertama tenang: pemain masih belajar
        return "biasa"
    names = list(_WEIGHTS)
    return _rng(region, month, day, "event").choices(
        names, weights=[_WEIGHTS[n] for n in names])[0]


def roll_order(region: str, month: int, day: int,
               roasts: list[str]) -> dict:
    rng = _rng(region, month, day, "order")
    name, why = rng.choice(CUSTOMERS)
    return {"customer": name, "why": why, "roast": rng.choice(roasts),
            "grade_a": rng.random() < 0.5, "due": day + ORDER_DAYS}


def matches(order: dict, roast: str, grades: dict[str, int]) -> bool:
    if not order or roast != order["roast"]:
        return False
    total = sum(grades.values())
    return not order["grade_a"] or (
        total > 0 and grades.get("A", 0) / total >= GRADE_A_SHARE)


def describe(order: dict) -> str:
    """'MEDIUM mutu A' untuk kartu HUD dan pesan."""
    return order["roast"].upper() + (" mutu A" if order["grade_a"] else "")
