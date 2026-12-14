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
        Challenge("kuis", "Jenis kopi utama yang ditanam petani Lumajang?",
                  ("Robusta", "Arabika", "Liberika"), (0,),
                  "Lumajang termasuk sentra kopi Robusta di Jawa Timur."),
        Challenge("kuis", "Apa guna pohon penaung di kebun kopi?",
                  ("Kurangi terik", "Usir ceri", "Tambah kafein"), (0,),
                  "Penaung seperti lamtoro meredam terik dan menjaga tanah "
                  "tetap lembap."),
        Challenge("kuis", "Bunga kopi berwarna...",
                  ("Putih", "Merah", "Biru"), (0,),
                  "Bunga kopi putih harum; setelah diserbuki jadi ceri "
                  "hijau."),
        Challenge("kuis", "Dari bunga sampai ceri matang butuh sekitar...",
                  ("2 minggu", "8-11 bulan", "5 tahun"), (1,),
                  "Ceri matang 8-11 bulan setelah berbunga; Robusta lebih "
                  "lama."),
        Challenge("kuis", "Satu ceri kopi umumnya berisi berapa biji?",
                  ("Satu", "Dua", "Sepuluh"), (1,),
                  "Umumnya dua biji berhadapan; ceri berbiji satu disebut "
                  "peaberry."),
        Challenge("kuis", "Untuk apa pohon kopi dipangkas?",
                  ("Atur cabang buah", "Matikan pohon", "Hentikan bunga"),
                  (0,),
                  "Cabang tua dibuang agar hara dan sinar ke cabang yang "
                  "berbuah."),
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
        Challenge("kuis", "Pada proses kering (natural), yang dijemur...",
                  ("Ceri utuh", "Biji sangrai", "Bubuk kopi"), (0,),
                  "Proses natural menjemur ceri utuh beserta kulitnya."),
        Challenge("kuis", "Biji kopi hijau kering siap jual disebut...",
                  ("Kopi beras (OSE)", "Ceri", "Ampas"), (0,),
                  "Kopi beras/OSE: biji kering tanpa kulit, siap jual atau "
                  "sangrai."),
        Challenge("kuis", "Biji cacat (hitam, pecah) dibuang saat...",
                  ("Sortasi", "Sangrai", "Seduh"), (0,),
                  "Sortasi membuang biji cacat; makin sedikit cacat, grade "
                  "makin tinggi."),
        Challenge("kuis", "Di game, harga kopi grade C dibanding grade A?",
                  ("40%", "70%", "100%"), (0,),
                  "Faktor grade: A 1; B 0,7; C 0,4. Petik ceri merah untuk "
                  "grade A."),
        Challenge("kuis", "Sangrai dark membuat rasa kopi lebih...",
                  ("Pahit", "Asam buah", "Hijau"), (0,),
                  "Dark lebih pahit dan tebal; light lebih asam beraroma "
                  "buah."),
        Challenge("kuis", "Kopi bubuk paling awet disimpan di...",
                  ("Wadah kedap", "Toples terbuka", "Dekat kompor"), (0,),
                  "Wadah kedap udara, sejuk, dan kering menjaga aroma "
                  "kopi."),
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
        Challenge("urutan", "Urutkan langkah proses kering (natural).",
                  ("Hulling", "Petik ceri", "Jemur ceri utuh"), (1, 2, 0),
                  "Petik, jemur ceri utuh, lalu kupas kulit kering "
                  "(hulling)."),
        Challenge("urutan", "Urutkan pertumbuhan pohon kopi.",
                  ("Berbunga", "Tunas", "Berbuah"), (1, 0, 2),
                  "Tunas tumbuh jadi pohon, berbunga, lalu bunga jadi ceri."),
        Challenge("urutan", "Urutkan warna ceri kopi saat matang.",
                  ("Merah", "Hijau", "Kuning"), (1, 2, 0),
                  "Ceri hijau, menguning, lalu merah; petik saat merah."),
        Challenge("urutan", "Urutkan tingkat sangrai dari yang tersingkat.",
                  ("Dark", "Light", "Medium"), (1, 2, 0),
                  "Light paling singkat, lalu medium, dark paling lama."),
        Challenge("urutan", "Urutkan jalan kopi dari petani ke penikmat.",
                  ("Konsumen", "Petani", "Pengepul"), (1, 2, 0),
                  "Petani menjual ke pengepul, lalu kopi sampai ke "
                  "konsumen."),
        Challenge("urutan", "Urutkan cara menyeduh kopi tubruk.",
                  ("Tuang air panas", "Giling biji", "Endapkan ampas"),
                  (1, 0, 2),
                  "Giling, tuang air ±90°C, tunggu ampas mengendap."),
    ),
)
