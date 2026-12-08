"""Soal segel Sang Penguasa: kuis & teka-teki urutan tentang kopi.

Tiap segel punya beberapa soal. Brazier 1-3 di arena = pilihan 1-3.
Kuis: ``answer`` berisi satu indeks. Teka-teki urutan: ``answer`` berisi
urutan brazier yang harus dinyalakan. Salah menjawab mengganti soal, jadi
menebak tidak menguntungkan; ``explain`` selalu ditampilkan agar pemain belajar.
"""
from __future__ import annotations

from typing import NamedTuple


class Challenge(NamedTuple):
    kind: str                       # "kuis" | "urutan"
    prompt: str
    options: tuple[str, str, str]   # label brazier 1-3
    answer: tuple[int, ...]
    explain: str


SEALS: tuple[tuple[Challenge, ...], ...] = (
    # Segel 1: kebun & iklim
    (
        Challenge("kuis", "Kapan ceri kopi paling baik dipetik?",
                  ("Masih hijau", "Merah matang", "Kering di pohon"), (1,),
                  "Ceri merah matang memberi mutu terbaik (grade A)."),
        Challenge("kuis", "Kopi Arabika paling cocok ditanam di...",
                  ("Dataran tinggi", "Pantai berpasir", "Rawa"), (0,),
                  "Arabika suka dataran tinggi (>1.000 mdpl), Robusta "
                  "lebih rendah."),
        Challenge("kuis", "Dibanding Arabika, kafein Robusta...",
                  ("Lebih rendah", "Sama saja", "Lebih tinggi"), (2,),
                  "Kafein Robusta kira-kira dua kali kafein Arabika."),
        Challenge("kuis", "Apa fungsi pupuk bagi tanaman kopi?",
                  ("Menambah hara", "Mengusir hujan", "Memerahkan ceri"),
                  (0,),
                  "Pupuk menambah unsur hara sehingga tanaman tumbuh "
                  "lebih cepat."),
    ),
    # Segel 2: pascapanen & sangrai
    (
        Challenge("kuis", "Tujuan fermentasi & cuci pada proses basah?",
                  ("Buang lendir biji", "Tambah kafein", "Hijaukan biji"),
                  (0,),
                  "Fermentasi melunakkan lendir biji agar mudah dicuci "
                  "bersih."),
        Challenge("kuis", "Kadar air biji kering yang aman disimpan?",
                  ("Sekitar 12%", "Sekitar 30%", "Sekitar 50%"), (0,),
                  "Biji dijemur sampai kadar air ±12% agar tidak berjamur."),
        Challenge("kuis", "Hujan tinggi membuat penjemuran kopi...",
                  ("Lebih cepat", "Lebih lama", "Tidak berubah"), (1,),
                  "Udara lembap memperlambat kering; di game lama jemur "
                  "ikut curah hujan."),
        Challenge("kuis", "Sangrai paling lama menghasilkan profil...",
                  ("Light", "Medium", "Dark"), (2,),
                  "Makin lama disangrai, biji makin gelap: light, medium, "
                  "dark."),
        Challenge("kuis", "Kenapa kopi didinginkan setelah sangrai?",
                  ("Hentikan sangrai", "Tambah berat", "Hijaukan lagi"),
                  (0,),
                  "Pendinginan cepat menghentikan sangrai agar biji tidak "
                  "gosong."),
    ),
    # Segel 3: teka-teki urutan proses
    (
        Challenge("urutan", "Urutkan perjalanan kopi dari kebun.",
                  ("Sangrai", "Petik ceri merah", "Jemur"), (1, 2, 0),
                  "Petik ceri merah, jemur sampai kering, baru sangrai."),
        Challenge("urutan", "Urutkan langkah awal proses basah.",
                  ("Kupas kulit", "Sortasi ceri", "Fermentasi & cuci"),
                  (1, 0, 2),
                  "Sortasi dulu, kupas kulit (pulping), lalu fermentasi "
                  "& cuci."),
        Challenge("urutan", "Urutkan langkah sebelum kopi dijual.",
                  ("Kemas", "Sangrai", "Dinginkan"), (1, 2, 0),
                  "Sangrai, dinginkan, baru kemas agar aroma terjaga."),
        Challenge("urutan", "Urutkan dari biji basah ke biji sangrai.",
                  ("Hulling", "Jemur", "Sangrai"), (1, 0, 2),
                  "Jemur, kupas kulit tanduk (hulling), lalu sangrai."),
    ),
)
