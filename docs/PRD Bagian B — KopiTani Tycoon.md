# PRD Bagian B — KopiTani Tycoon

Dec 4, 2026 · @cantik

Dokumen ini adalah acuan implementasi Bagian B: Scene Graph, rendering Pycairo, tiga scene, conveyor, tiga kelompok mesin, animasi, dan Debug Mode F9. Desain mengikuti blueprint, tetapi **kode dan PRD yang ada di repository masih memakai rancangan lain**. Hal itu harus disepakati dengan Bagian A dan C sebelum coding.

## 0. Status Referensi dan Hasil Pemeriksaan Repository

### 0.1 Referensi dan cara pemeriksaan

- Repository [dwifauzan/KopiTani-Tycoon](https://github.com/dwifauzan/KopiTani-Tycoon), branch `main`, commit `b9fb64c` (30 November 2026).
- Blueprint: dokumen blueprint terpisah tidak dilampirkan dan tidak ditemukan di repository. Acuan desain adalah isi prompt PRD (enam tahap blueprint).
- Dibaca: `app.py`, seluruh `game/`, `static/index.html`, `assets_c/`, `demo.py`, `requirements.txt`, `tests/*.py`, `data/`, kedua README, dan modul utama `docs/`. Dua gambar preview juga dilihat.
- Hanya dibaca sebagian: `docs/test_procedural.py` dan `docs/ui_panel.py`. File `.pyc` tidak diperiksa.
- **Tidak ada kode yang berhasil dijalankan.** `pycairo` dan `flask-sock` tidak tersedia di lingkungan pemeriksaan. Semua pernyataan tentang perilaku kode berasal dari pembacaan kode.

### 0.2 Pertentangan antar-dokumen

| Aspek | Blueprint (dipakai PRD ini) | [docs/prd.md](https://github.com/dwifauzan/KopiTani-Tycoon/blob/main/docs/prd.md) v2.0 | Kode saat ini |
| --- | --- | --- | --- |
| Kebun | 9 petak (3×3) | 1 baris, 5 petak | `GameState.plots` berisi 5 |
| Dunia | 3 scene | 1 layar tampak samping | Hanya HUD, tanpa scene |
| Kanvas | World 960×540 | 320×180 diperbesar 3× | UI 320×180, `ctx.scale(3, 3)` |
| Karakter | Bergerak | Tidak berjalan | Tidak ada posisi pemain |
| Gaya | Kartun 2D, tanpa PNG eksternal | Pixel art, PNG hiasan boleh | Aset C bergaya kartun |
| Target frame | 8–12 FPS (awal) | ≥ 15 FPS | Tidak ada loop frame |

[docs/agents.md](https://github.com/dwifauzan/KopiTani-Tycoon/blob/main/docs/agents.md) adalah versi ketiga: grid 3×3 dan 960×540, tetapi melarang karakter berjalan. Kedua dokumen lama perlu diperbarui atau ditandai usang agar anggota tim tidak mengikuti acuan yang berbeda.

### 0.3 Sudah tersedia

| Fitur | Sumber |
| --- | --- |
| Tanam, siram, pupuk, tumbuh, panen, jual, bintang | `game/logic.py`: `Game.plant`, `care`, `advance_day`, `ripeness`, `harvest`, `sell`, `stars` |
| Tahap batch: `harvested → sorted → pulped → drying → dried → roasted` | `Game.process` |
| State murni tanpa objek grafis | `game/state.py`: `Plot`, `Batch`, `GameState` |
| Rumus pertumbuhan, lama jemur, nilai jual | `game/formulas.py`: `growth_per_day`, `drying_days`, `sale_value` |
| Validasi data wilayah dan bulan | `game/data_loader.py`: `load_records`, `load_config` |
| HUD, panel data, tooltip, layar akhir | `game/ui.py`: `draw_ui` |
| Server, frame PNG 960×540, klik dan hover | `app.py`: `create_app`, `render_frame`, `handle_click`, `tooltip_at` |
| Tampilan frame di browser | `static/index.html` |
| Aset kartun prosedural | `assets_c/assets.py` |
| Contoh class `Node` minimal | `docs/node.py` (ditulis Bagian C) |
| Warna biji sangrai | `docs/colors.py`: `bean_color` |

Ke-17 fungsi aset yang disebut dalam prompt terverifikasi ada di `assets_c/assets.py`.

### 0.4 Perlu diperbaiki atau dikembangkan

| No | Temuan | Dampak bagi Bagian B | Pemilik usulan |
| --- | --- | --- | --- |
| 1 | `requirements.txt` kini hanya berisi `pycairo`. Commit `b9fb64c` menghapus `flask`, `flask-sock`, `pytest` | Instalasi baru tidak dapat menjalankan server | A dan C |
| 2 | `Plot.stage` bernilai 0–4 (0 = kosong), sedangkan `draw_coffee_tree` memakai 0–3 | Perlu pemetaan tahap (bagian 18) | B |
| 3 | `draw_garden_grid` selalu menggambar pohon di tiap sel dan hanya menerima satu `ripeness` | Tidak dapat menampilkan petak kosong atau kematangan per petak | B menyusun per petak |
| 4 | Tombol petak `draw_ui` berada di y 390–450 pada koordinat world | Menutupi kebun dan rumah | A |
| 5 | `handle_click` dan `draw_ui` dirancang untuk 5 petak, satu layar | Harus mendukung 9 petak dan mengenal scene aktif | A |
| 6 | `draw_kiosk` memuat teks harga tetap `Rp 8k` | Bertentangan dengan aturan harga dari data | C |
| 7 | Server hanya mengirim frame sesudah ada pesan masuk | Animasi tidak dapat berjalan sendiri | A dan B |
| 8 | Modul `docs/` selain `colors.py` mengimpor `graphics.*` yang tidak ada | Modul tersebut tidak dapat diimpor | C |
| 9 | Hanya ada data `DUMMY`; folder `data/processed/` belum ada | Server tanpa `--dummy` tidak punya data | A |

### 0.5 Belum tersedia sama sekali

- Scene Graph produksi, Scene Manager, renderer scene.
- Outdoor, interior rumah, interior pabrik, bangunan pabrik, conveyor, mesin.
- Posisi dan gerak pemain, input keyboard, Debug Mode F9, loop animasi.
- Prakiraan cuaca besok.
- Fermentasi, pencucian, hulling, pendinginan, dan pengemasan sebagai tahap gameplay.

## 1. Pendahuluan

KopiTani Tycoon: Game Edukasi Agroindustri Kopi adalah game berbasis web berkonsep 2D farming life simulation, terinspirasi dari Harvest Moon: Save the Homeland (PS2). PRD (Product Requirements Document) ini menetapkan apa yang harus dibangun Bagian B, bagaimana rancangannya, dan kapan sebuah fitur dianggap selesai. Dokumen ini tidak berisi kode program.

| Istilah | Arti |
| --- | --- |
| Scene | Satu tampilan dunia, misalnya outdoor |
| Node | Satu objek dalam Scene Graph |
| Scene Graph | Susunan node berbentuk pohon (parent–child) |
| Transformasi lokal | Posisi, rotasi, dan skala node relatif terhadap parent |
| Traversal | Mengunjungi node satu per satu dari akar |
| Bounding box | Kotak pembatas sebuah objek |
| Z-order | Urutan gambar; yang digambar belakangan tampak di depan |
| HUD / UI | Informasi dan tombol di atas tampilan dunia |
| Tick | Pesan berkala untuk meminta frame berikutnya |
| Batch | Satu kumpulan hasil panen yang diolah |

## 2. Latar Belakang

Mutu dan nilai jual kopi dipengaruhi cara panen dan penanganan pascapanen. Hubungan cuaca, pertumbuhan, mutu, pengolahan, dan harga sulit dipahami dari tabel saja. Game ini membuat alur tersebut terlihat. Bagian B bertugas membuat proses pabrik dapat diamati, sekaligus menunjukkan konsep grafika komputer: hierarchical modeling, transformasi 2D, path, color blending, clipping, dan compositing.

## 3. Deskripsi Produk

Pemain adalah petani kopi: menanam, merawat, memanen, mengolah di pabrik, lalu menjual kopi sangrai kemasan di stand. Semua objek visual dibuat prosedural dengan Python dan Pycairo, tanpa PNG/JPG eksternal sebagai aset utama.

Teknologi: Python, Pycairo, Flask, Flask-Sock (WebSocket), HTML, CSS, JavaScript, dan JSON. World canvas 960×540 piksel. UI Bagian A berukuran 320×180 dan digambar dengan skala 3 kali.

## 4. Tujuan dan Sasaran Produk

| ID | Tujuan Bagian B | Ukuran keberhasilan |
| --- | --- | --- |
| G-1 | Scene Graph menjadi dasar semua objek dunia | Seluruh objek scene muncul dalam pohon debug F9 |
| G-2 | Tiga scene dapat dikunjungi | Perpindahan tidak mengubah saldo, hari, tanaman, atau batch |
| G-3 | Proses pengolahan terlihat | Tiap tahap batch punya animasi di stasiun yang sesuai |
| G-4 | Gambar mencerminkan Game State | Tampilan petak dan batch sama dengan data state |
| G-5 | Animasi lancar | Rata-rata minimal 8 FPS di laptop uji |

## 5. Target Pengguna

| Pengguna | Kebutuhan terhadap Bagian B |
| --- | --- |
| Pelajar dan mahasiswa | Alur pengolahan mudah diikuti secara visual |
| Masyarakat umum, penyuluh | Mesin dan tahap mudah dikenali |
| Dosen penguji | Dapat memeriksa hierarki dan transformasi lewat F9 |
| Tim pengembang | Struktur modular dan kontrak data jelas |

## 6. Ruang Lingkup Proyek

**Termasuk Bagian B:** Scene Graph, Scene Manager, renderer, integrasi aset C, susunan tiga scene, aset interior dan bangunan pabrik, conveyor, tiga kelompok mesin, animasi, efek proses, Debug Mode F9, integrasi visual dengan state, diagram, dan dokumentasi Bab IV laporan.

**Tidak termasuk Bagian B:** data BMKG/BPS, rumus pertumbuhan, cuaca, kualitas, harga dan saldo, aturan tanam sampai jual, isi HUD (Bagian A); desain pohon, buah, tanah, karakter, rumah, kios, karung (Bagian C).

**Di luar lingkup proyek:** grafik 3D, game engine, NPC, multiplayer, login, database server, komoditas selain kopi, dan kamera bergulir. Setiap scene pas dalam satu layar.

## 7. Batasan Sistem

1. Semua objek game digambar Pycairo di server. JavaScript hanya menampilkan frame dan mengirim input.
2. Bagian B hanya **membaca** Game State. Perubahan state terjadi lewat fungsi Bagian A.
3. Bagian B tidak menentukan angka agronomi, cuaca, atau harga. Durasi animasi adalah parameter visual, bukan data pertanian.
4. Mesin adalah representasi visual sederhana, bukan simulasi fisika.
5. Satu koneksi WebSocket memiliki satu permainan, seperti implementasi `app.py` saat ini. Progres tidak disimpan.
6. Koordinat dalam PRD adalah rancangan awal yang harus dievaluasi lewat preview.

## 8. Konsep Gameplay

Siklus utama: tanam → siram dan pupuk → tidur (ganti hari) → panen → olah di pabrik → kemas → jual di stand.

| Aktivitas | Lokasi | Status logika |
| --- | --- | --- |
| Tanam, siram, pupuk, panen | Kebun | Ada: `plant`, `care`, `harvest` |
| Merawat tanaman | Kebun | Hanya siram dan pupuk. Jenis perawatan lain perlu dikonfirmasi |
| Tidur | Rumah | `advance_day` ada; pemicunya belum |
| Menonton prakiraan besok | Rumah | Belum ada |
| Sortasi, kupas, jemur, sangrai | Pabrik | Ada: `process` |
| Kemas | Pabrik | Belum ada |
| Jual | Stand | `sell` ada untuk batch `roasted` |

Usulan kontrol (disepakati dengan Bagian A): panah atau WASD untuk bergerak, Spasi untuk berinteraksi dengan objek terdekat, klik tetap berfungsi, F9 untuk debug.

## 9. Arsitektur Sistem

Server memegang seluruh state dan gambar; browser hanya menjadi layar dan pengirim input.

**Diagram 1. Arsitektur sistem**

```text
+---------------- BROWSER ----------------+
| index.html: <img> frame, keyboard,      |
| klik, pewaktu tick                      |
+-------------------+---------------------+
       JSON input   |   ^  JSON state + PNG biner
                    v   |
+---------------- SERVER FLASK -----------+
| app.py (Flask-Sock)                     |
|   |                                     |
|   +--> [A] Game, GameState <-- data/    |
|   |            | dibaca saja            |
|   |            v                        |
|   +--> [B] SceneManager --> Scene Graph |
|                |              |         |
|                v              +--> [B] assets_b
|          [B] Renderer         +--> [C] assets_c
|                |                        |
|                +--> [A] draw_ui (HUD)   |
|                +--> [B] Debug overlay   |
+-----------------------------------------+
```

Tiga aturan pemisahan:

- Fungsi aset hanya menggambar. Ia tidak membaca `Game`.
- Node scene membaca state dan memanggil fungsi aset.
- Renderer hanya mengurus surface, traversal, urutan layer, dan keluaran PNG.

## 10. Blueprint Scene Graph

**Diagram 2. Hierarki seluruh objek**

```text
RootScene
├── SceneManager              (pengatur scene aktif, tidak digambar)
├── OutdoorScene
│   ├── BackgroundGroup       latar, semak, rumput
│   ├── FarmGroup
│   │   └── GardenGrid
│   │       └── Plot[0..8]
│   │           ├── Soil
│   │           └── CoffeeTree (jika ditanam)
│   │               └── Berries (jika berbuah)
│   ├── HouseGroup
│   ├── FactoryExteriorGroup
│   ├── SalesStandGroup       kios, karung
│   ├── PropsGroup
│   ├── CharacterGroup        petani
│   └── OutdoorUIGroup        penanda interaksi
├── HouseInteriorScene
│   ├── BackgroundGroup       dinding
│   ├── FloorGroup
│   ├── FurnitureGroup        meja, kursi
│   ├── BedGroup
│   ├── TelevisionGroup       badan, layar
│   ├── DecorationGroup       jendela, pintu keluar
│   ├── CharacterGroup
│   ├── InteractionGroup      zona tidur, TV, pintu
│   └── UIOverlay
├── FactoryInteriorScene
│   ├── FactoryEnvironment    dinding, lantai, area penerimaan, pintu
│   ├── ConveyorGroup
│   ├── SortingMachine
│   ├── PeelingDryingStation
│   ├── RoastingMachine       termasuk area pendinginan
│   ├── PackagingGroup
│   ├── StorageGroup
│   ├── CoffeeMaterialGroup   ceri, biji, kemasan
│   ├── EffectsGroup          air, udara, panas, asap
│   ├── CharacterGroup
│   └── FactoryUI
├── GlobalUIOverlay           draw_ui milik Bagian A
└── DebugOverlay              aktif dengan F9
```

Pada `Berries`: buah sudah digambar di dalam `draw_coffee_tree`. Karena itu `Berries` adalah **node logis** (muncul di debug, tanpa gambar sendiri) agar buah tidak tergambar dua kali.

### 10.1 Kontrak node

Dasar rancangan adalah `docs/node.py`, yang sudah memiliki `name`, `tx`, `ty`, `rotation`, `sx`, `sy`, `children`, `visible`, `clip`, `add`, `draw_self`, dan `render`. Penempatan resminya diusulkan di `game/scene_graph.py`.

| Kemampuan yang perlu ditambah | Kegunaan |
| --- | --- |
| Referensi parent dan pelepasan child | Menjaga struktur pohon |
| Z-order antar-saudara | Mengatur depan dan belakang |
| Pembaruan berbasis selang waktu | Animasi |
| Batas lokal (x0, y0, x1, y1) | Debug dan deteksi klik; mengikuti pola `local_bounds` di `docs/` |
| Matriks world | Posisi sebenarnya untuk debug |
| Jenis `static` atau `animated` | Pemisahan komponen |
| Status animasi | `idle`, `running`, `done` |

Urutan render tiap node: simpan state → translate → rotate → scale → clip (bila ada) → gambar diri → gambar child sesuai Z-order → pulihkan state.

## 11. Spesifikasi Setiap Scene

### 11.1 Sistem koordinat dan area aman

Titik (0,0) di kiri atas, X ke kanan, Y ke bawah. HUD saat ini memakai bar atas y 0–48 dan tombol aksi y 486–525. Area aman dunia yang diusulkan adalah y 48–480, dengan syarat Bagian A memindahkan atau menyembunyikan baris petak (y 390–450) dan tooltip (y 414–450).

### 11.2 Outdoor Scene

Urutan kiri ke kanan: kebun, rumah, pabrik, stand. Ini scene pertama setelah permainan dimulai.

| Objek | Titik awal | Perkiraan area (dihitung dari kode) | Zona interaksi |
| --- | --- | --- | --- |
| Background | (0,0) | 960×540; rumput mulai y 352, jalan y 465–480 | Tidak ada |
| Kebun | (20,250) | x 20–192, baris tanah di y 303, 373, 443 | Tiap petak |
| Rumah | (310,365) | x 302–418, y 360–460 | Pintu x 352–371 |
| Pabrik | (480,310) | Usulan 280×150: x 480–760, y 310–460 | Pintu di tengah bawah |
| Stand | (820,344) | x 815–937, y 348–446 | Depan meja kios |
| Jalur karakter | Usulan y kaki 474 | x 24–936; naik ke area kebun untuk petak | Tidak ada |

Hal yang harus diperiksa pada preview pertama:

- Dengan (20,250), baris tanah pertama (y 303) berada di atas garis rumput y 352, sehingga tampak melayang di bukit. Alternatif untuk dibandingkan: titik (20,320), tinggi sel 48, skala pohon 0,6. Posisi blueprint tetap menjadi titik awal.
- Alas stand (y 446) lebih tinggi 14 piksel daripada alas rumah (y 460).
- `demo.py` menaruh rumah di (514,365) dan kios di (826,344). Itu komposisi contoh C, bukan tata letak blueprint.

### 11.3 House Interior Scene

| Objek | Titik awal (x, y) | Ukuran awal | Interaksi |
| --- | --- | --- | --- |
| Dinding | (0,48) | 960×282 | Tidak ada |
| Lantai | (0,330) | 960×210 | Tidak ada |
| Tempat tidur | (60,320) | 190×100 | Tidur: akhiri hari |
| Jendela | (300,100) | 120×100 | Tidak ada |
| Meja dan kursi | (400,340) | 150×85 | Tidak ada |
| Televisi | (620,250) | 130×110 | Prakiraan cuaca besok |
| Pintu keluar | (840,190) | 75×210 | Kembali ke outdoor |
| Karakter (kaki) | y 440 | Skala disesuaikan | Bergerak horizontal |

Tidur meminta konfirmasi, lalu memanggil pergantian hari milik Bagian A, dengan efek layar memudar. Jika data prakiraan belum ada, layar TV menampilkan "Prakiraan belum tersedia". Data bulanan tidak boleh disajikan sebagai prakiraan besok.

### 11.4 Factory Interior Scene

Alur disusun kiri ke kanan.

| Area | Rentang x | Rentang y | Interaksi |
| --- | --- | --- | --- |
| Pintu keluar | 16–76 | 70–200 | Kembali ke outdoor |
| Penerimaan bahan baku | 16–96 | 250–370 | Lihat batch masuk |
| Mesin sortir | 108–228 | 170–365 | Jalankan sortasi |
| Stasiun kupas dan pengeringan | 244–604 | 150–365 | Kupas, mulai jemur, selesai jemur |
| Mesin sangrai dan pendinginan | 620–760 | 130–365 | Pilih Light, Medium, Dark |
| Pengemasan | 772–856 | 260–440 | Kemas (fitur baru) |
| Penyimpanan | 868–944 | 200–440 | Lihat produk jadi |
| Conveyor | 40–660 | 372–440 | Tidak ada |
| Karakter (kaki) | 24–936 | 475 | Bergerak horizontal |

### 11.5 Layer dan Z-order

| Z | Layer | Isi |
| --- | --- | --- |
| 0 | Latar | Langit, bukit, dinding |
| 10 | Lantai | Tanah, lantai |
| 20 | Struktur | Bangunan, furnitur, rangka belakang mesin |
| 30 | Objek utama | Kebun, mesin, conveyor |
| 40 | Material | Ceri, biji, karung, kemasan |
| 50 | Karakter | Petani |
| 60 | Bagian depan | Tutup transparan, rangka depan |
| 70 | Efek | Asap, uap, aliran udara |
| 80 | Penanda dunia | Sorotan interaksi, label |
| 90 | HUD | `draw_ui` |
| 100 | Debug | Overlay F9 |

Di kebun, petani diurutkan menurut posisi Y kaki terhadap baris petak (y-sorting): baris di bawah kaki petani digambar di depannya.

### 11.6 Scene Manager

**Diagram 3. Perpindahan scene**

```text
[Menu: pilih wilayah dan bulan] -- Mulai --> [OUTDOOR]

                 pintu rumah                pintu pabrik
   [HOUSE] <------------------- [OUTDOOR] -------------------> [FACTORY]
      |                          ^     ^                          |
      +------ pintu keluar ------+     +------ pintu keluar ------+
```

- Hanya scene aktif yang digambar dan menerima input dunia.
- Rumah dan pabrik tidak terhubung langsung.
- Pindah scene tidak membuat `Game` baru. Saldo, hari, petak, dan batch tetap.
- Saat keluar, karakter muncul di depan pintu yang sesuai.
- Status animasi proses dihitung terus walau pemain berada di scene lain.

## 12. Spesifikasi Conveyor

Conveyor adalah kelompok visual terpisah di dalam factory scene. Hasil kebun tidak diangkut dengan conveyor outdoor: sesudah panen, batch muncul di area penerimaan pabrik (usulan, perlu disepakati). Rumah dan stand tidak terganggu.

| Komponen | Jenis | Perilaku |
| --- | --- | --- |
| Rangka, kaki penyangga | Static | Diam |
| Area input, area output | Static | Penanda arah |
| Belt | Animated | Garis permukaan bergeser |
| Roller kiri, roller kanan | Animated | Berputar pada porosnya |
| Bahan kopi | Animated | Berpindah dari input ke output |

Aturan gerak:

- Pergeseran belt bertambah sebesar kecepatan × selang waktu, lalu diulang tiap jarak antar-garis.
- Sudut roller bertambah sebesar (kecepatan × selang waktu) / jari-jari, sehingga selaras dengan belt.
- Kecepatan awal 60 piksel per detik (parameter visual).
- Bahan hanya menempuh ruas antara stasiun asal dan tujuan sesuai tahap batch.
- Tanpa proses aktif, belt, roller, dan bahan diam.
- Bentuk bahan mengikuti tahap: ceri, biji berkulit tanduk, green beans, lalu biji sangrai.

## 13. Spesifikasi Tiga Kelompok Mesin

### 13.1 Alur produksi dan hubungannya dengan state

**Diagram 4. Alur produksi kopi**

```text
KEBUN --panen--> Penerimaan                              [harvested]
  -> (1) Mesin sortir                                    [sorted]
  -> (2) Pulping (buang kulit buah)                      [pulped]
         -> Fermentasi dan pencucian  (visual)
         -> Pengeringan (beberapa hari game)             [drying]
                                                         [dried]
         -> Hulling (buang kulit tanduk) = green beans   (visual)
  -> (3) Sangrai -> Pendinginan                          [roasted]
  -> Pengemasan                                          (tahap baru)
  -> Penyimpanan -> Stand penjualan
```

Tanda \[ \] adalah nilai `Batch.stage` yang sudah ada. Pulping dan hulling berbeda: pulping membuang kulit buah dari ceri segar sebelum pengeringan; hulling membuang kulit tanduk dari biji kering sebelum sangrai. Urutan ini mewakili jalur olah basah dan perlu dicocokkan dengan sumber pascapanen Bagian A.

| Transisi state | Animasi yang diputar |
| --- | --- |
| `harvested → sorted` | Conveyor masuk, sortir |
| `sorted → pulped` | Pulping |
| `pulped → drying` | Fermentasi, pencucian, biji masuk rak |
| `drying` (menunggu `ready_day`) | Rak dan kipas aktif; biji tetap di ruang pengering |
| `drying → dried` | Biji keluar dari rak |
| `dried → roasted` | Hulling, sangrai, pendinginan |

Catatan penting: `Game.process` berpindah tahap **seketika**. Karena itu Bagian B menyimpan antrean animasi visual sendiri yang dipicu oleh perubahan tahap. Animasi tidak mengubah state dan tidak menunda logika. Hulling, sangrai, dan pendinginan diputar berurutan sesudah state sudah `roasted`; tombol jual atau kemas disarankan menunggu animasi selesai (keputusan Bagian A).

### 13.2 Mesin 1: Coffee Sorting Machine

Fungsi: memilah ceri berdasarkan kondisi dan kualitas.

| Animasi | Rancangan awal |
| --- | --- |
| Getaran saringan | Translasi bolak-balik ±3 piksel |
| Putaran roller | Rotasi pada poros |
| Perpindahan ceri | Hopper → saringan → saluran |
| Pemisahan hasil | Dua saluran dengan warna ceri berbeda |
| Indikator | Abu-abu diam, hijau berjalan |

Warna ceri mengikuti komposisi `Batch.grades`. State saat ini tidak membuang ceri apa pun dan seluruh grade ikut dijual. Maka saluran reject hanya **visual** (usulan: menampilkan porsi grade C) dan tidak mengurangi `kg`.

### 13.3 Mesin 2: Peeling & Drying Station

Satu stasiun utama dengan empat subunit.

| Subunit | Komponen | Animasi |
| --- | --- | --- |
| Pulping Unit | Rangka, hopper, drum pulper, poros, saluran pulp, saluran hasil kupas | Drum berputar; pulp dan biji keluar terpisah |
| Fermentation & Washing | Bak fermentasi, bak cuci, saluran air, saluran buang | Permukaan air bergelombang, aliran air |
| Drying Unit | Ruang pengering, rak/tray, kipas, ventilasi, elemen pemanas (opsional) | Kipas berputar, garis aliran udara |
| Hulling Unit | Hopper, drum huller, poros, saluran kulit tanduk, saluran green beans | Drum berputar; dua keluaran terpisah |

### 13.4 Mesin 3: Coffee Roasting Machine

Fungsi: menyangrai green beans menjadi kopi sangrai.

| Urutan | Animasi | Teknik |
| --- | --- | --- |
| 1 | Biji masuk hopper | Translasi |
| 2 | Drum berputar, biji terlihat di jendela | Rotasi, clipping |
| 3 | Warna biji berubah | `bean_color` dari `docs/colors.py`: 0 hijau, 0,33 light, 0,66 medium, 1 dark |
| 4 | Efek panas, asap atau uap | Alpha, translasi |
| 5 | Pintu keluaran membuka | Rotasi pada engsel |
| 6 | Pendinginan | Kipas dan pengaduk berputar |

Warna akhir mengikuti `Batch.roast`. Indikator suhu hanya bergerak secara ilustratif, tanpa angka derajat, karena tidak ada data suhu sangrai.

### 13.5 Struktur parent–child

**Diagram 5. Parent–child mesin dan conveyor** — (S) static, (A) animated.

```text
SortingMachine
├── Frame (S)
├── InputHopper (S)
├── SieveAssembly (A: getar)
│   ├── Sieve
│   └── CherriesOnSieve (A)
├── VibrationMotor (A)
├── Roller (A: putar)
├── GoodChute (S)
├── RejectChute (S)
├── CollectorBins (S)
└── IndicatorPanel (A: warna)

PeelingDryingStation
├── PulpingUnit
│   ├── Frame (S), Hopper (S)
│   ├── Shaft (S)
│   │   └── PulperDrum (A: putar)
│   └── PulpChute (S), OutputChute (S)
├── FermentWashUnit
│   ├── FermentTank (S), WashTank (S)
│   │   └── WaterSurface (A)
│   └── WaterPipe (S), DrainPipe (S)
├── DryingUnit
│   ├── Chamber (S), Trays (S), Vents (S)
│   │   └── BeansOnTray (A: warna)
│   ├── Fan (A: putar)
│   ├── Heater (A: opsional)
│   └── AirFlow (A)
└── HullingUnit
    ├── Hopper (S)
    ├── Shaft (S)
    │   └── HullerDrum (A: putar)
    └── ParchmentChute (S), GreenBeanChute (S)

RoastingMachine
├── Frame (S), Body (S), Hopper (S)
├── RoastChamber (S, clip)
│   └── DrumShaft
│       └── Drum (A: putar)
│           └── Beans (A: warna)
├── HeatSource (A)
├── TemperatureIndicator (A)
├── Chimney (S)
│   └── Smoke (A)
├── OutletDoor (A: buka-tutup)
└── CoolingTray (S)
    ├── CoolingBeans (A)
    └── CoolingFan (A: putar)

Conveyor
├── Frame (S), Legs (S), InputArea (S), OutputArea (S)
├── Belt (A)
├── LeftRoller (A), RightRoller (A)
└── Items (A)
```

Memindahkan node induk mesin harus memindahkan seluruh child. Posisi child selalu relatif terhadap induknya. Porosnya adalah titik (0,0) lokal komponen yang berputar. Sebagian efek secara logis milik mesin; bila harus tampil di atas karakter, efek itu ditempatkan di `EffectsGroup` dengan posisi mengikuti titik jangkar mesin.

## 14. Inventaris dan Strategi Pemanfaatan Aset

### 14.1 Aset C yang dipakai ulang

Semua ada di [assets\_c/assets.py](https://github.com/dwifauzan/KopiTani-Tycoon/blob/main/assets_c/assets.py). Setiap fungsi menerima `ctx` sebagai parameter pertama.

| Fungsi dan parameter sesudah `ctx` | Titik acuan | Pemakaian |
| --- | --- | --- |
| `draw_background(width=960, height=540)` | (0,0) | Latar outdoor; sudah memuat matahari, awan, bukit, jalan |
| `draw_sun(x, y, radius=22)` | Pusat | Sudah dipanggil latar |
| `draw_cloud(x, y, scale=1.0)` | Pusat | Awan tambahan opsional |
| `draw_grass_tuft(x, y, scale=1.0)` | Pangkal | PropsGroup |
| `draw_shrub(x, y, scale=1.0)` | Tengah | PropsGroup |
| `draw_garden_grid(x, y, stages, wet_cells, fertilized_cells, ripeness, cell_width=62, cell_height=70, tree_scale=0.72)` | Kiri atas | Acuan ukuran grid saja (temuan 0.4 no. 3) |
| `draw_soil_plot(x, y, width=48, height=17, wet, fertilized)` | Kiri atas | Node Soil |
| `draw_coffee_tree(x, y, stage, ripeness, scale, seed)` | Pangkal batang | Node CoffeeTree; seed tetap per petak |
| `draw_coffee_berry(x, y, ripeness, size=4)` | Pusat | Ceri di conveyor dan sortir |
| `coffee_berry_color(ripeness)` | Mengembalikan RGB | Warna ceri |
| `draw_coffee_flower(x, y, size=3.2)` | Pusat | Sudah dipakai pohon |
| `draw_leaf(x, y, angle, size, color)` | Pangkal | Dekorasi opsional |
| `draw_farmer(x, y, scale, watering)` | Tengah kaki | Karakter di semua scene |
| `draw_house(x, y, scale)` | Kiri atas | Rumah eksterior |
| `draw_kiosk(x, y, scale)` | Kiri atas | Stand |
| `draw_coffee_sack(x, y, scale, fill_level)` | Kiri atas | Stand, gudang |
| `draw_steaming_cup(x, y, scale)` | Tengah | Meja rumah, kios |

Pendukung: palet `COLORS`, `draw_zone_badge`, dan `draw_tooltip`. Helper `_rounded`, `_ellipse`, `_line`, `_text` bersifat privat (awalan garis bawah); minta Bagian C menyediakan versi publik daripada menyalinnya. Panel contoh seperti `draw_ui_demo` tidak dipakai karena HUD milik Bagian A.

Pengembangan karakter: `draw_farmer` belum punya animasi jalan atau arah hadap. MVP memakai gerak naik-turun kecil dan pencerminan lewat skala X node. Ayunan kaki diajukan ke Bagian C.

### 14.2 Aset baru yang dibuat Bagian B

| Aset | File usulan | Prioritas |
| --- | --- | --- |
| Bangunan pabrik eksterior | `assets_b/environment.py` | P0 |
| Dinding, lantai, jendela, pintu interior | `environment.py` | P0 |
| Tempat tidur, TV, meja, kursi | `environment.py` | P0 |
| Area penerimaan | `environment.py` | P0 |
| Conveyor | `conveyor.py` | P0 |
| Mesin sortir | `sorting_machine.py` | P0 |
| Stasiun kupas dan pengeringan | `processing_station.py` | P0 |
| Mesin sangrai dan pendingin | `roasting_machine.py` | P0 |
| Ceri di jalur, biji berkulit tanduk, green beans, biji sangrai | `coffee_materials.py` | P0 |
| Meja kemas, kemasan, rak penyimpanan | `packaging.py` | P1 |
| Air, aliran udara, panas, asap | `effects.py` | P1 |
| Bounding box dan panel debug | `debug_visuals.py` | P0 |

Gaya aset baru: kartun 2D, bentuk geometris sederhana, sudut membulat, palet hijau, cokelat, krem, merah (memakai `COLORS`; warna logam diturunkan serasi), tidak fotorealistis. Setiap fungsi memakai `save()` dan `restore()`.

## 15. Spesifikasi Rendering Pipeline

**Diagram 6. Rendering pipeline**

```text
 1 Player Input
 2 -> Flask + WebSocket
 3 -> Game State
 4 -> Scene Manager
 5 -> Game Update  |  Animation Update
 6 -> Scene Graph Traversal
 7 -> Pycairo Renderer
 8 -> ImageSurface 960 x 540
 9 -> PNG Encoding
10 -> WebSocket
11 -> Browser Display -> (tick berikutnya, kembali ke 1)
```

| Tahap | Fungsi | Kondisi saat ini |
| --- | --- | --- |
| 1 Input | Klik, hover, keyboard, tick | Klik dan hover ada |
| 2 Flask + WebSocket | Menerima JSON, memvalidasi | `start`, `click`, `hover` |
| 3 Game State | Sumber kebenaran permainan | Ada |
| 4 Scene Manager | Menentukan scene aktif | Belum ada |
| 5 Update | Aturan game (dipicu perintah) dan animasi (dipicu waktu) | Hanya aturan game |
| 6 Traversal | Mengunjungi parent lalu child | Belum ada |
| 7 Renderer | Menggambar layer, UI, debug | Hanya UI |
| 8 Surface | `FORMAT_ARGB32` 960×540 | Ada di `render_frame` |
| 9 PNG | `write_to_png` ke memori | Ada |
| 10 Kirim | JSON state lalu PNG biner | Ada |
| 11 Tampil | `<img>` memakai blob URL | Ada |

### 15.1 Urutan render satu frame

1. Bersihkan surface.
2. Telusuri scene aktif menurut Z-order (latar statis boleh dari cache).
3. Di dalam `save()`, skala 3× dan panggil `draw_ui`, lalu `restore()`.
4. Jika debug aktif, gambar overlay dalam koordinat world.
5. Encode PNG dan kirim.

### 15.2 Transformasi

| Transformasi | Arti | Contoh |
| --- | --- | --- |
| Translation | Menggeser titik asal | Ceri di conveyor, saringan bergetar, posisi mesin |
| Rotation | Memutar (radian) | Roller, drum, kipas, pintu keluaran |
| Scaling | Memperbesar atau mencerminkan | HUD 3×, ukuran pohon, arah hadap karakter |

Urutan berpengaruh: translate dulu, lalu rotate, lalu scale. `ctx.save()` menyimpan state gambar (termasuk matriks, clip, dan warna sumber), sedangkan `ctx.restore()` mengembalikannya. Dengan pasangan ini transformasi sebuah node berlaku untuk child-nya tetapi tidak bocor ke saudaranya.

### 15.3 Integrasi dengan kode yang ada

- `render_frame(game, selected_plot, show_data, tooltip)` dipertahankan sebagai pintu masuk dan meneruskan ke renderer baru, agar tes yang ada tetap relevan.
- Browser tetap mengirim koordinat 320×180. Untuk dunia, server mengalikannya dengan 3.
- Klik diperiksa pada HUD lebih dulu, baru pada node scene (dari depan ke belakang, memakai invers matriks node).
- `image-rendering: pixelated` pada `index.html` diusulkan diganti ke mode halus karena gaya kartun.
- `draw_ui` mematikan antialias di dalam `save()`/`restore()`, sehingga dunia tetap halus.

## 16. Animation System

| Jenis | Mengubah | Pemicu | Contoh |
| --- | --- | --- | --- |
| Game Update | Kondisi permainan | Perintah pemain | `advance_day`, `process` |
| Animation Update | Tampilan saja | Selang waktu nyata | Drum berputar, asap naik |

Pertumbuhan pohon dan pergantian hari tidak pernah dihitung dari jumlah frame.

### 16.1 Loop frame

1. Browser mengirim `{"type": "tick"}` sekitar tiap 100 ms.
2. Tick baru hanya dikirim sesudah frame sebelumnya diterima, agar antrean tidak menumpuk.
3. Server menghitung selang waktu dengan jam monoton, dibatasi maksimum 0,25 detik.
4. Server memperbarui animasi, merender, lalu mengirim frame.
5. Tick berhenti saat tab tersembunyi atau koneksi putus.

Desain ini tidak membutuhkan thread tambahan karena loop `ws.receive()` yang ada tetap dipakai. Target awal 8–12 FPS, dievaluasi sesudah pengukuran. Teks status di `index.html` sebaiknya hanya diperbarui bila nilainya berubah.

### 16.2 Daftar animasi

| Objek | Jenis | Parameter awal (visual) |
| --- | --- | --- |
| Petani | Translasi, naik-turun | Aktif saat bergerak |
| Belt | Pergeseran garis | 60 px/detik |
| Roller | Rotasi | Mengikuti belt |
| Saringan | Getaran | ±3 px, 4 Hz |
| Drum pulper dan huller | Rotasi | 1 putaran/detik |
| Kipas pengering | Rotasi | 1,5 putaran/detik |
| Drum roasting | Rotasi | 0,5 putaran/detik |
| Kipas pendingin | Rotasi | 1,5 putaran/detik |
| Panas dan asap | Naik dan memudar | Maksimum 12 partikel, acak ber-seed |

Pada 8–12 FPS, gerak periodik yang terlalu cepat dapat tampak diam atau terbalik. Getaran 4 Hz hanya mendapat 2–3 sampel per siklus, dan kipas berbilah banyak mudah menipu mata; turunkan nilainya bila preview menunjukkan gejala itu. Durasi tiap proses usulan: 3–6 detik.

## 17. Debug Mode

### 17.1 Alur F9

1. `index.html` menangkap `keydown` F9 pada `window`, mencegah perilaku bawaan, dan mengabaikan pengulangan tombol.
2. Browser mengirim `{"type": "toggle_debug"}`.
3. Server membalik penanda debug milik koneksi (bukan bagian `GameState`).
4. Renderer menggambar `DebugOverlay` paling atas dan mengirim frame baru.

### 17.2 Isi overlay

| Informasi | Penyajian |
| --- | --- |
| Scene aktif | Judul panel |
| Jumlah node | Total node scene aktif |
| Parent–child dan nama | Pohon bertingkat; dibatasi 2–3 tingkat, node terpilih diperluas |
| Posisi X, Y | Posisi world node |
| Bounding box | Garis tipis; warna beda untuk static dan animated |
| Status animasi | `idle`, `running`, `done` |
| Conveyor dan mesin | Daftar status |
| FPS | Rata-rata bergulir dan waktu render (ms) |

Bounding box dihitung dari empat sudut yang ditransformasi, sehingga tetap benar untuk node berotasi. Fungsi aset C tidak menyediakan ukuran, jadi batas lokal ditulis pada node pembungkusnya. Debug tidak memanggil fungsi apa pun yang mengubah `Game` atau jalannya animasi.

## 18. Kontrak Integrasi Bagian A, B, dan C

Bagian B membaca data berikut dan tidak menyalin rumusnya.

| Data | Sumber | Status | Pemakaian visual |
| --- | --- | --- | --- |
| Posisi dan arah pemain | A | Belum ada | Posisi CharacterGroup |
| Hari, bulan, wilayah | `GameState.day`, `month`, `region_id` | Ada | HUD |
| Cuaca bulan aktif | `Game.data.rain_mm`, `temp_c` | Ada | Panel data |
| Prakiraan besok | A | Belum ada | Layar TV |
| Sembilan petak | `GameState.plots` | Ada, baru 5 | Node Plot |
| Varietas | `Plot.variety` | Ada | Kosong atau ditanami |
| Tahap tumbuh | `Plot.stage` | Ada | Argumen `stage` |
| Basah, dipupuk | `Plot.watered`, `fertilized` | Ada | `wet`, `fertilized` |
| Kematangan | `Game.ripeness(index)` | Ada | `ripeness` |
| Siap panen | `Plot.mature_day` tidak kosong | Ada | Penanda panen |
| Daftar batch | `GameState.batches` | Ada | Material dan stasiun |
| Identitas batch | A | Belum ada | Melacak antrean animasi |
| Tahap, berat, grade, roast | `Batch.stage`, `kg`, `grades`, `roast` | Ada | Mesin, warna, jumlah |
| Selesai jemur | `Batch.ready_day` | Ada | Status pengering |
| Progress proses jemur | Dari hari mulai dan `ready_day` | Hari mulai belum disimpan | Bar progress |
| Status kemasan | A | Belum ada | Pengemasan dan gudang |
| Saldo | `GameState.balance` | Ada | HUD |
| Harga dasar | `Game.data.price_idr_per_kg` | Ada | Papan stand |
| Akhir musim | `GameState.finished` | Ada | Interaksi dikunci |

### 18.1 Pemetaan tahap tanaman

| `Plot.stage` (A) | Arti | `stage` aset C | Tampilan |
| --- | --- | --- | --- |
| 0 | Kosong | Tidak memanggil pohon | Tanah saja |
| 1 | Tumbuh awal | 0 | Tunas |
| 2 | Daun muda | 1 | Daun muda |
| 3 | Berbunga | 2 | Berbunga |
| 4 | Berbuah | 3 | Berbuah, warna dari `ripeness` |

### 18.2 Yang diminta dari Bagian A

- 9 petak, serta `handle_click`, `tooltip_at`, dan `draw_ui` yang menyesuaikan.
- HUD yang mengenal scene aktif dan tidak menutupi dunia.
- Posisi pemain dan aturan geraknya. Bagian B menyediakan area jalan dan zona interaksi.
- Perintah `tick`, `toggle_debug`, `move`, dan `interact`.
- Identitas batch, hari mulai jemur, data prakiraan, dan tahap pengemasan.
- Pemulihan dependensi di `requirements.txt` (bersama Bagian C).

Pemilik `app.py` adalah Bagian A. Perubahan loop dan perintah dikerjakan bersama.

### 18.3 Yang diminta dari Bagian C

- Fungsi aset dan parameternya dibekukan; perubahan diberitahukan.
- Teks harga tetap pada kios dihapus atau dijadikan parameter.
- Helper gambar publik.
- Keputusan tentang `docs/node.py`, `docs/colors.py`, dan modul `docs/` yang tidak dapat diimpor. `docs/colors.py` jangan dipindahkan tanpa koordinasi karena dipakai `app.py` dan `game/ui.py`.

Pengemasan adalah **kebutuhan integrasi baru**. Sampai Bagian A menyediakannya, alur jual tetap `roasted → sell`, dan area kemas hanya dekorasi atau animasi singkat tanpa state.

## 19. Functional Requirements

Prioritas: **P0** wajib untuk MVP, **P1** wajib sebelum penyerahan, **P2** opsional. Kriteria terima tiap ID ada di bagian 21.

| ID | Kebutuhan dan deskripsi | Tujuan | Prioritas | Input | Output |
| --- | --- | --- | --- | --- | --- |
| FR-001 | **Scene Manager**: mengatur tiga scene | Perpindahan tanpa kehilangan data | P0 | Interaksi pintu | Scene aktif, posisi muncul |
| FR-002 | **Scene Graph**: node parent–child bertransformasi lokal | Hierarchical modeling | P0 | Pohon node | Gambar sesuai hierarki |
| FR-003 | **Outdoor Renderer**: kebun 9 petak, rumah, pabrik, stand | Dunia utama | P0 | GameState | Frame outdoor |
| FR-004 | **House Interior**: furnitur, tidur, TV, keluar | Ganti hari dan informasi cuaca | P0 | Interaksi, data prakiraan | Frame rumah, perintah ke A |
| FR-005 | **Factory Interior**: seluruh area pabrik | Ruang proses | P0 | GameState | Frame pabrik |
| FR-006 | **Conveyor**: rangka, belt, roller, bahan | Memperlihatkan perpindahan bahan | P0 | Tahap batch, waktu | Animasi angkut |
| FR-007 | **Sorting Machine** | Memperlihatkan pemilahan | P0 | `stage`, `grades` | Animasi sortir |
| FR-008 | **Peeling & Drying Station**: empat subunit | Memperlihatkan olah dan jemur | P0 | `stage`, `ready_day` | Animasi per subunit |
| FR-009 | **Roasting Machine** dan pendingin | Memperlihatkan sangrai | P0 | `stage`, `roast` | Animasi dan warna biji |
| FR-010 | **Animation System** berbasis waktu | Gerak tanpa mengubah logika | P0 | Tick | Frame berkala |
| FR-011 | **Debug Mode F9** | Pembuktian Scene Graph | P0 | Tombol F9 | Overlay debug |
| FR-012 | **Integrasi aset C** | Konsistensi dan tanpa duplikasi | P0 | Fungsi `assets_c` | Objek tergambar |
| FR-013 | **Karakter dan zona interaksi** | Pemain dapat menjelajah | P0 | Posisi pemain | Karakter, sorotan |
| FR-014 | **Klik pada objek dunia** | Interaksi dengan mouse | P0 | Koordinat klik | Node terkena, perintah |
| FR-015 | **Sinkronisasi state ke tampilan** | Gambar sesuai data | P0 | GameState | Node diperbarui |
| FR-016 | **Pengemasan dan penyimpanan** | Produk siap jual terlihat | P1 | Batch `roasted` / status kemas baru | Kemasan, stok visual |
| FR-017 | **Efek proses**: air, udara, panas, asap | Memperjelas proses | P1 | Status mesin | Efek visual |
| FR-018 | **Dekorasi tambahan** | Suasana | P2 | Tidak ada | Properti |

## 20. Non-Functional Requirements

| ID | Kebutuhan | Tujuan | Prioritas | Input | Output atau ukuran |
| --- | --- | --- | --- | --- | --- |
| NFR-001 | Performa | Animasi terbaca | P0 | Scene terberat | Rata-rata ≥ 8 FPS |
| NFR-002 | Responsif | Input terasa langsung | P0 | Klik, tombol | Waktu sampai frame |
| NFR-003 | Modularitas | Mudah dipelajari dan dibagi | P0 | Struktur kode | Satu tanggung jawab per file |
| NFR-004 | Pemisahan logika dan grafika | State aman | P0 | Kode B | Tidak menulis state |
| NFR-005 | Konsistensi visual | Satu gaya | P1 | Aset baru | Palet bersama |
| NFR-006 | Prosedural | Syarat mata kuliah | P0 | Kode aset | Tanpa file gambar eksternal |
| NFR-007 | Keterujian | Kesalahan cepat ditemukan | P1 | Pytest | Tes otomatis |
| NFR-008 | Ketahanan | Server tidak jatuh | P0 | Input salah | Pesan error, koneksi tetap |
| NFR-009 | Kompatibilitas | Dapat didemokan | P1 | Chrome, Firefox | Fungsi sama |
| NFR-010 | Dokumentasi | Bahan Bab IV | P1 | Kode, diagram | Penanda `[GRAFKOM]` |

## 21. Acceptance Criteria

| ID | Diterima jika |
| --- | --- |
| FR-001 | Frame pertama sesudah `start` adalah outdoor. Keempat perpindahan pintu berhasil. Isi `GameState` sama sebelum dan sesudah pindah |
| FR-002 | Menggeser parent 10 px menggeser posisi world semua child 10 px. Rotasi satu child tidak mengubah saudaranya |
| FR-003 | Urutan kiri ke kanan: kebun, rumah, pabrik, stand. 9 petak dapat dipilih terpisah. Bounding box keempat lokasi tidak saling menimpa |
| FR-004 | Semua objek pada 11.3 tampil. Tidur menaikkan `day` tepat 1 (atau mengakhiri musim). TV menampilkan data A atau teks belum tersedia |
| FR-005 | Semua area pada 11.4 tampil di dalam 960×540 dan terlihat di atas HUD |
| FR-006 | Delapan komponen tampil. Belt dan roller bergerak hanya saat proses aktif. Bahan bergerak dari input ke output |
| FR-007 | Sembilan komponen tampil. Saringan bergetar dan roller berputar saat `harvested → sorted`. `kg` dan `grades` tidak berubah oleh animasi |
| FR-008 | Empat subunit tampil dan berlabel. Drum pulper aktif pada pulping, drum huller aktif sebelum sangrai. Kipas aktif selama `drying` |
| FR-009 | Dua belas komponen tampil. Warna akhir light, medium, dark berbeda dan sesuai `Batch.roast`. Pintu dan kipas pendingin bergerak berurutan |
| FR-010 | Frame berubah tanpa input pemain. Sesudah 1.000 tick, `GameState` tidak berubah |
| FR-011 | F9 menyalakan dan mematikan overlay dengan seluruh informasi 17.2. State sama sebelum dan sesudahnya |
| FR-012 | Latar, tanah, pohon, petani, rumah, kios, karung digambar fungsi C; tidak ada salinan fungsinya di `assets_b` |
| FR-013 | Karakter tidak keluar area jalan. Sorotan muncul hanya dalam jangkauan. Spasi menjalankan interaksi terdekat |
| FR-014 | Klik pusat tiap objek interaktif mengembalikan node yang benar; klik area kosong tidak memicu aksi |
| FR-015 | Untuk lima nilai `Plot.stage`, tampilan sesuai tabel 18.1 |
| FR-016 | Batch `roasted` menampilkan kemasan; bila tahap kemas tersedia, jumlah di gudang sama dengan state |
| FR-017 | Efek muncul hanya saat mesin terkait berjalan dan hilang dalam 2 detik sesudah selesai |
| FR-018 | Dapat dimatikan tanpa mengubah fungsi lain |
| NFR-001 | Rata-rata ≥ 8 FPS selama 60 detik di scene pabrik, pada laptop yang dicatat spesifikasinya |
| NFR-002 | 95% input menghasilkan frame baru ≤ 300 ms di localhost |
| NFR-003 | File sesuai bagian 23; tiap mesin di file sendiri |
| NFR-004 | Pencarian kode `assets_b`, `scenes`, renderer tidak menemukan penulisan ke `game.state` |
| NFR-005 | Aset baru memakai palet bersama dan sudut membulat; lolos daftar periksa gaya 14.2 |
| NFR-006 | Tidak ada pemuatan PNG/JPG untuk objek game |
| NFR-007 | Tes lama dan tes baru lulus |
| NFR-008 | JSON salah, tipe tidak dikenal, dan koordinat luar kanvas menghasilkan pesan error tanpa memutus koneksi |
| NFR-009 | Skenario utama lulus di kedua browser |
| NFR-010 | Tiap teknik grafika dapat ditemukan dengan mencari `[GRAFKOM]` |

Ambang angka (8 FPS, 300 ms, 2 detik) adalah usulan awal dan boleh direvisi sesudah pengukuran, dengan alasan tertulis.

## 22. Testing Plan

Tes yang sudah ada: `tests/test_assets.py` (3 fungsi tes) dan `tests/test_game.py` (7 fungsi tes). Keduanya belum dijalankan dalam pemeriksaan ini dan belum menguji Scene Graph.

| ID | Skenario | Langkah | Hasil diharapkan | Kriteria berhasil |
| --- | --- | --- | --- | --- |
| T-01 | Scene Graph | Bangun pohon 3 tingkat, render | Semua node dikunjungi sesuai Z-order; node tersembunyi dilewati | Urutan kunjungan sama dengan daftar harapan |
| T-02 | Transformasi parent–child | Geser, putar, skala parent | Posisi world child mengikuti | Selisih ≤ 0,01 px; state matriks pulih |
| T-03 | Outdoor | Render dengan petak bertahap 0–4 | Susunan dan tahap benar | PNG 960×540; diperiksa terhadap daftar periksa visual |
| T-04 | Interior rumah | Masuk, tidur, tonton TV, keluar | Semua objek dan aksi bekerja | `day` naik 1; kembali di depan pintu rumah |
| T-05 | Interior pabrik | Masuk dengan 0 dan beberapa batch | Area lengkap, tanpa error | Tidak ada objek di luar kanvas |
| T-06 | Conveyor | Jalankan, ambil keadaan pada t0 dan t0+0,5 s | Belt, roller, bahan berubah | Bahan maju sekitar 30 px pada 60 px/s |
| T-07 | Animasi sortir | Proses batch `harvested` | Getar, roller, pemisahan | Status `running` lalu `done`; grade tetap |
| T-08 | Animasi stasiun olah | Jalankan pulping, jemur, hulling | Subunit aktif sesuai tahap | Hanya subunit terkait berstatus `running` |
| T-09 | Animasi sangrai | Sangrai tiga tingkat | Warna akhir berbeda, pendinginan berjalan | Warna sesuai nilai `bean_color` |
| T-10 | Debug F9 | Tekan F9 di tiap scene dua kali | Overlay muncul lalu hilang | Jumlah node benar; state tidak berubah |
| T-11 | Integrasi A | Tanam → rawat → panen → olah → jual | Tiap perubahan state tampak | Satu siklus selesai tanpa error |
| T-12 | Integrasi C | Panggil semua aset lewat node | Tampil dengan titik acuan benar | Tidak ada error; matriks pulih sesudah panggilan |
| T-13 | Pengiriman frame | Kirim 300 tick | Satu frame per tick, tanpa penumpukan | PNG valid; FPS memenuhi NFR-001 |
| T-14 | Pindah scene | Simpan nilai state, pindah 10 kali | Saldo, hari, petak, batch utuh | State identik |

Pengujian input salah (NFR-008) dan uji ulang di dua browser dilakukan pada minggu 8.

## 23. Struktur Folder

Ini **usulan**. Tanda \[ada\] berarti sudah ada di repository; \[baru\] belum ada.

```text
KopiTani-Tycoon/
├── app.py                    [ada]  server; perlu diubah bersama A
├── static/index.html         [ada]  tambah tick, keyboard, F9
├── assets_c/assets.py        [ada]  aset Bagian C
├── assets_b/                 [baru] fungsi gambar murni
│   ├── environment.py        interior, bangunan pabrik
│   ├── conveyor.py
│   ├── sorting_machine.py
│   ├── processing_station.py
│   ├── roasting_machine.py
│   ├── coffee_materials.py
│   ├── packaging.py
│   ├── effects.py
│   └── debug_visuals.py
├── game/                     [ada]
│   ├── state.py, logic.py, formulas.py, data_loader.py, ui.py  [ada, milik A]
│   ├── scene_graph.py        [baru] class Node, transformasi, hit-test
│   ├── scene_manager.py      [baru] scene aktif, perpindahan, update
│   ├── renderer.py           [baru] surface, traversal, layer, PNG
│   └── scenes/               [baru]
│       ├── outdoor_scene.py
│       ├── house_scene.py
│       └── factory_scene.py  termasuk antrean animasi proses
├── docs/                     [ada]  colors.py masih dipakai kode
└── tests/                    [ada]  tambah tes node, scene, animasi
```

Folder Python baru memerlukan `__init__.py`. Alur ketergantungan satu arah: `app.py` → renderer dan scene manager → scenes → scene graph dan aset. `assets_b` tidak mengimpor `game.logic`.

## 24. Roadmap Pengerjaan

Target kelompok: minggu 6 dapat dimainkan dari tanam sampai jual; minggu 7 penyempurnaan; minggu 8 pengujian akhir, laporan, latihan presentasi. Minggu berjalan saat ini belum diketahui; bila sisa waktu sebelum akhir minggu 6 sempit, kerjakan hanya kolom MVP.

| Urutan | Pekerjaan | Target | Selesai jika (MVP) |
| --- | --- | --- | --- |
| 1 | Scene Graph dasar | Sebelum minggu 6 | T-01, T-02 lulus |
| 2 | Scene Manager | Sebelum minggu 6 | Tiga scene kosong dapat berpindah |
| 3 | Renderer | Sebelum minggu 6 | Frame dunia + HUD tampil di browser |
| 4 | Integrasi aset C | Sebelum minggu 6 | T-12 lulus |
| 5 | Outdoor Scene | Minggu 6 | 9 petak sesuai state |
| 6 | House Interior | Minggu 6 | Tidur dan keluar bekerja |
| 7 | Factory Interior | Minggu 6 | Batch dapat diproses di pabrik |
| 8 | Conveyor | Minggu 6 statis; minggu 7 penuh | Bahan terlihat berpindah |
| 9 | Tiga mesin | Minggu 6 statis; minggu 7 penuh | Komponen lengkap dengan bentuk sederhana |
| 10 | Animation System | Loop tick minggu 6; lengkap minggu 7 | Drum berputar tanpa input |
| 11 | Debug Mode | Minggu 7 | FR-011 lulus |
| 12 | Integrasi dan testing | Minggu 6 (alur), 7, 8 | T-01 sampai T-14 lulus |

Urutan minggu 7: animasi mesin → efek → F9 → pengemasan visual → polesan. Minggu 8: uji akhir, ukur FPS, tulis Bab IV, ambil tangkapan layar, latihan demo. Dekorasi tidak dikerjakan sebelum seluruh P0 berjalan.

Isi Bab IV yang disiapkan: diagram 1–6, tabel transformasi, daftar teknik grafika beserta lokasi file, tangkapan layar tiap scene dan debug, hasil uji, serta keterbatasan.

## 25. Risiko dan Mitigasi

| Risiko | Dampak | Mitigasi |
| --- | --- | --- |
| Tim mengikuti dokumen berbeda | Hasil tidak dapat digabung | Sepakati blueprint; tandai PRD v2.0 dan agents.md usang |
| Bagian A belum mendukung 9 petak dan gerak | MVP tertunda | Sepakati kontrak lebih dulu; uji B dengan state tiruan |
| Encode PNG 960×540 lambat | FPS rendah | Ukur sejak minggu pertama; cache latar; kirim ulang hanya bila berubah saat diam |
| HUD menutupi dunia | Petak dan pintu tidak terlihat | Selesaikan tata letak HUD sebelum menyusun scene |
| Lingkup terlalu besar untuk waktu tersedia | Fitur setengah jadi | P0 dulu; bentuk mesin sederhana |
| Animasi tidak sinkron dengan state | Tampilan membingungkan | Animasi hanya dipicu perubahan state; uji pindah scene |
| Urutan proses dianggap fakta tanpa sumber | Isi edukasi keliru | Bagian A memberi rujukan pascapanen |
| Aturan dosen soal aset dan data | Revisi mendadak | Tanpa PNG eksternal; label DUMMY tetap sampai data asli ada |

## 26. Kesimpulan

Bagian B dapat dibangun di atas fondasi yang sudah ada: logika tanam sampai jual dari Bagian A dan aset kartun dari Bagian C. Seluruh struktur dunia, mesin, animasi, dan debug masih harus dibuat. Pekerjaan paling mendesak bukan menggambar, melainkan menyepakati 9 petak, tata letak HUD, posisi pemain, dan perintah WebSocket baru.

## Penutup

### Keputusan desain yang ditetapkan

1. World canvas 960×540; HUD 320×180 diskalakan 3×.
2. Tiga scene: outdoor, rumah, pabrik, diatur Scene Manager.
3. Urutan outdoor: kebun 3×3, rumah, pabrik, stand.
4. Hierarki Scene Graph mengikuti bagian 10; mesin memisahkan komponen static dan animated.
5. Tiga kelompok mesin: sortir; kupas dan pengeringan (empat subunit); sangrai.
6. Conveyor utama hanya di dalam pabrik.
7. Semua objek digambar Pycairo di server; aset C dipakai ulang.
8. Bagian B hanya membaca Game State.
9. Game Update terpisah dari Animation Update; target awal 8–12 FPS.
10. Debug Mode F9 wajib.
11. Perubahan keputusan di atas harus dicatat beserta alasannya.

Usulan teknis PRD yang **belum** menjadi keputusan: koordinat interior, tick dari browser, tombol Spasi dan WASD, saluran reject visual, serta durasi animasi.

### Perlu dikonfirmasi dengan Bagian A

- [ ] Mengubah 5 petak menjadi 9 petak.
- [ ] Menyesuaikan tata letak HUD dan klik per scene.
- [ ] Posisi pemain, aturan gerak, dan kontrol keyboard.
- [ ] Perintah WebSocket `tick`, `move`, `interact`, `toggle_debug`.
- [ ] Sumber dan format prakiraan cuaca besok.
- [ ] Tahap pengemasan: status baru atau visual saja.
- [ ] Identitas batch dan hari mulai jemur.
- [ ] Cara memilih batch bila lebih dari satu (HUD saat ini hanya menangani batch pertama).
- [ ] Cara membawa hasil panen ke area penerimaan.
- [ ] Perlakuan saluran reject terhadap berat dan grade.
- [ ] Rujukan urutan fermentasi, pencucian, pengeringan, dan hulling.
- [ ] Apakah "merawat tanaman" mencakup lebih dari siram dan pupuk.

### Perlu dikonfirmasi dengan Bagian C

- [ ] Pemetaan tahap tanaman pada 18.1.
- [ ] Teks harga tetap pada kios.
- [ ] Helper gambar publik.
- [ ] Animasi jalan petani.
- [ ] Posisi grid kebun terhadap garis rumput.
- [ ] Status modul `docs/` dan pemilik class `Node`.

### Perlu dikonfirmasi dengan seluruh tim atau dosen

- [ ] Blueprint ini menggantikan PRD v2.0 (side view, pixel art, 5 petak).
- [ ] Target FPS: 8–12 atau ≥ 15 seperti dokumen lama.
- [ ] Minggu berjalan saat ini dan tanggal akhir minggu 6.
- [ ] Dokumen blueprint asli, bila ada, untuk dicocokkan dengan PRD ini.

### Pekerjaan sebelum implementasi dimulai

- [ ] Rapat A, B, C untuk menyepakati acuan desain dan daftar konfirmasi.
- [ ] Memulihkan `flask`, `flask-sock`, `pytest` di `requirements.txt`.
- [ ] Menjalankan server `--dummy`, `demo.py`, dan seluruh tes di laptop; catat hasilnya.
- [ ] Membekukan kontrak data bagian 18.
- [ ] Membuat sketsa atau preview tata letak tiga scene dan menetapkan posisi.
- [ ] Mengukur waktu render dan encode PNG 960×540.
- [ ] Menentukan lokasi resmi class `Node` dan membuat branch kerja Bagian B.
