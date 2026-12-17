# KopiTani Tycoon

Game edukasi agroindustri kopi berbasis web. Seluruh objek game digambar
prosedural dengan **Python + Pycairo** di server dalam gaya **pixel art 2D
tampak samping** (referensi gaya: `docs/reference-terraria/`; desain aset orisinal);
aplikasi desktop **pygame** menampilkan setiap frame sebagai tekstur **OpenGL**
dan mengirim input keyboard/mouse ke logika game.

**Main di itch.io:** https://patrickchor.itch.io/kopitani

**Tim pengembang:** Abin Mohammad Syafrial, Muhammad Dwi Fauzan, Achmed Ghofar
Anis Putra Rusbandi · **Dosen pengampu:** Gama Wisnu Fajarianto, S.Kom.,
M.Kom. · Final Project Grafika Komputer, Program Studi Informatika, Fakultas
Ilmu Komputer, Universitas Jember, 2026 ([kredit lengkap](#kredit)).

> **Dokumen acuan aktif:** [`PRD Bagian B — KopiTani Tycoon.md`](docs/PRD%20Bagian%20B%20—%20KopiTani%20Tycoon.md).
> PRD v2.0 di `docs/prd.md` sudah ditandai **obsolete**; `docs/agents.md` kini
> berisi panduan kerja yang mengikuti PRD Bagian B (menggantikan versi lama
> yang memakai 5 petak / 1 layar / pixel art).

## Status implementasi

- [x] Lima scene: kebun & desa, interior rumah, interior pabrik, festival,
      dan arena Sang Penguasa.
- [x] Scene graph hierarkis (`game/scenes/scene_graph.py`, `game/scenes/scene_manager.py`).
- [x] Renderer Pycairo 960×540 + HUD 320×180 diskalakan 3×.
- [x] Toolbar bawah bisa disembunyikan dengan tab panah atau tombol `H`.
- [x] Kebun 1 baris (5 petak) dengan tanam, siram, pupuk, panen.
- [x] Pemain bergerak, arah hadap, dan interaksi objek terdekat.
- [x] Conveyor bergerak, roller berputar, bahan berpindah sesuai tahap.
- [x] Tiga kelompok mesin: sortir, kupas/jemur, sangrai/pendingin.
- [x] Animasi proses lengkap dengan state `Batch` dari Bagian A.
- [x] Pengemasan dan gudang: kopi sangrai dikemas menjadi stok siap jual.
- [x] Debug Mode **F9**: bounding box, pohon scene penuh, FPS, waktu render.
- [x] Siklus jual di stand dan akhir musim dengan bintang (menu stand memilih
      kemasan dari gudang; harga ikut berat, mutu, dan tingkat sangrai).
- [x] Dua dimensi lewat gerbang di ujung dunia: **festival + pasar gelap**
      (jual kemasan x1,25 / x1,6) dan **Dimensi Sang Penguasa** (tiga segel
      kuis & teka-teki kopi, hadiah Rp 50.000).
- [x] **Kabar pagi** tiap hari (hujan, terik, harga naik, festival ramai,
      hama) di pesan bangun tidur, TV, dan chip kanan atas, plus **pesanan
      pembeli** bertenggat 4 hari dengan bonus +50%
      ([rincian](#kabar-pagi-dan-pesanan-pembeli)).

![Pratinjau scene utama, dua dimensi, dan Debug F9](docs/images/preview.png)

Buat ulang pratinjau dengan `python tools/preview.py` (memakai `data/dummy`).

## Menjalankan

```bash
python app.py        # macOS tanpa perintah `python`: python3 app.py
```

Satu perintah cukup. Bila pygame/pycairo/PyOpenGL belum terpasang di Python
yang dipakai, `app.py` membuat `.venv` (sekali saja), memasang
`requirements.txt`, lalu menjalankan ulang dirinya di `.venv`. pycairo butuh
library cairo: di macOS `brew install cairo pkg-config` bila pemasangan gagal.

Jendela game langsung terbuka dengan data asli Lumajang Robusta 2024
(`data/processed`, bulan pertama). Pilih bulan lain dengan
`python app.py --month 3`. Tutup dengan `Esc`.
Jendela boleh diubah ukurannya; gambar tetap 16:9 dan tajam.

Data contoh (bertanda `DUMMY`) tetap ada di `data/dummy` dan dipakai lewat
`python app.py --dummy`, oleh tes, dan oleh skrip pratinjau. Keputusan
integrasi data asli tercatat di `data/SOURCES.md`.

### Rilis ke itch.io

Ada build Windows, macOS, Linux, dan **web (HTML5)**.

**Web:** `app.py` yang sama dijalankan Pyodide 314 (Python WebAssembly) dengan
pygame-ce bawaan Pyodide. pycairo belum punya wheel WebAssembly resmi, jadi
`web/build_pycairo.sh` membangunnya dari source (zlib, libpng, pixman, cairo,
pycairo) di GitHub Actions (`.github/workflows/web.yml`). Di browser frame
Cairo di-blit langsung ke canvas (tanpa OpenGL), teks dirasterisasi
`pygame.font` karena cairo wasm tanpa FreeType, dan simpanan tinggal di
IndexedDB. Hasil workflow: artifact `KopiTani-web` (zip berisi `index.html`,
wheel, `kopitani.zip`) dan `smoke-frames` (PNG tiap scene dari uji di Pyodide).
Saat tag `v*`, bundel di-push ke channel `web`; di dashboard itch.io tandai
file itu *This file will be played in the browser* (ukuran 960x540).

- Lokal: `pip install pyinstaller && pyinstaller kopitani.spec` → `dist/`.
- Otomatis: `.github/workflows/itch.yml` membangun ketiga OS dan
  `butler push` ke channel `windows`, `mac`, `linux`. Isi secret
  `BUTLER_API_KEY` dan variable `ITCH_GAME` (`user/nama-game`) di GitHub,
  lalu `git tag v1.0 && git push --tags`.
- Materi halaman: `python tools/cover.py` (cover 630x500) dan
  `python tools/trailer.py` (trailer ±58 detik + musik chiptune, butuh ffmpeg atau
  `pip install imageio-ffmpeg`), hasil di `docs/images/`. Teks halaman
  itch.io siap tempel: `docs/ITCH_PAGE.md`.

## Kontrol

| Input | Aksi |
| --- | --- |
| `A` `D` / panah | Gerakkan petani |
| Sentuh gerbang kiri/kanan | Masuk Dimensi Festival / Dimensi Sang Penguasa |
| `1`–`7` / roda mouse / klik slot | Pilih slot hotbar (di pabrik, `1`–`3` = tombol mesin di tengah atas) |
| `H` / tab panah kanan | Sembunyikan atau tampilkan toolbar bawah |
| `Shift` (tahan) | Lari (~1,8x lebih cepat) |
| `Spasi` | Lompat |
| `F` | Pakai item terpilih pada petak terdekat, atau interaksi pintu/stand/kasur/mesin |
| `E` / `I` / tombol `E TAS` | Buka/tutup tas (3 x 7 slot; klik batch = batch aktif di pabrik) |
| Klik objek | Pakai item pada petak di depan petani / masuk rumah / pabrik |
| Kasur di rumah | Tidur = ganti hari |
| `F9` | Toggle Debug Mode |

Hotbar: 1 cangkul, 2 penyiram, 3 bibit Arabika, 4 bibit Robusta, 5 pupuk,
6–7 kopi hasil panen (batch lain ada di tas). Urutan di kebun: cangkul →
bibit → siram/pupuk tiap hari → panen dengan tangan saat ceri merah. Tanah
tetap gembur setelah panen. Kartu kiri atas menampilkan wilayah, hari,
bulan, suhu, hujan, dan uang.

Game dibuka di **menu utama**: MAIN BARU, LANJUTKAN (hanya tampil bila
ada simpanan), KELUAR. Simpanan di `~/.kopitani_tycoon/save.json`, ditulis otomatis
tiap hari baru, saat memilih KE MENU UTAMA, dan saat jendela ditutup.
`Esc` saat bermain membuka menu jeda (jam berhenti): LANJUTKAN atau KE MENU
UTAMA; `Esc` lagi = lanjut main.
MAIN BARU menimpa simpanan lama pada penyimpanan berikutnya.
Saat musim berakhir, simpanan dihapus; layar Akhir Musim punya tombol
KE MENU UTAMA (`Enter`/`F`/klik) dan LANJUTKAN tidak tampil lagi.
MAIN BARU memulai tutorial 8 langkah: cangkul, tanam, siram, tidur & panen,
ke pabrik, olah, jemur & sangrai, jual. Tutorial **menunjukkan**, bukan
menceritakan (`game/hud/tutorial.py`, fungsi `guide`):

- Pil tujuan kanan-atas: titik progres, judul langkah, dan **satu aksi
  berikutnya** yang menyesuaikan keadaan, dengan chip tombol (mis.
  `Pilih cangkul [1]` lalu `Cangkul petak 1 [F]`).
- Penanda emas `!` memantul di atas objek tujuan (petak, pintu, kasur, mesin,
  stand); bila objek di luar layar, panah di tepi layar menunjuk arahnya.
- Slot hotbar yang perlu dipilih berdenyut emas.

Langkah maju otomatis saat dikerjakan dan ikut tersimpan. `T` menyembunyikan
pil dan penanda.

Waktu berjalan dari 06:00 sampai 02:00 (1 hari = 14 menit nyata; berhenti
saat tas terbuka): pagi, siang, sore, senja, malam, tengah malam. Langit
berganti warna, matahari dan bulan (berfase tiap hari) melintas, bintang dan
Bimasakti muncul dari senja sampai pagi, sesekali ada bintang jatuh. Malam
hari jendela menyala dan kunang-kunang muncul. Tidur di kasur (bisa mulai pukul
18:00, sekali sehari) = hari baru pukul 06:00; jika belum tidur pukul 02:00, petani pingsan dan bangun di
rumah. Menyiram gratis; pupuk berbayar.

Dunia luar selebar 3 layar (x -960..1920): kamera mengikuti petani dan
berhenti di gerbang di kedua ujung. Gerbang kiri (bertanda `FESTIVAL`)
membawa ke Dimensi Festival; gerbang kanan (bertanda `SARANG BOSS`) membawa
ke Dimensi Sang Penguasa. Cukup berjalan menyentuh gerbang untuk berpindah;
gerbang `KEBUN` di tiap dimensi mengembalikan petani ke kebun. Objek di luar
layar tidak digambar (culling), latar bergeser berlapis (parallax). Rumah dan
pabrik tetap satu layar.

Label `[F] ...` selalu menyebut aksi item terpilih dan biayanya, misalnya
`Siram (Rp 100)`. Tanda `!` muncul saat ceri sudah merah (mutu A).

## Siklus permainan

```text
Tanam -> rawat -> tidur -> panen -> sortasi -> pulping
      -> fermentasi & cuci -> jemur (beberapa hari)
      -> hulling -> sangrai -> pendinginan -> kemas -> jual
```

### Keputusan yang menentukan untung

| Keputusan | Akibat |
| --- | --- |
| Kapan panen | Ceri merah = grade A selama 2 hari; lewat itu turun satu grade tiap 2 hari. Tanda `!` emas = siap, merah berkedip = kelewat matang. |
| Pupuk (Rp 250/hari) | Tiap hari dipupuk +5% berat panen (maks +25%). |
| Tingkat sangrai | Medium x1,1, light x1,0, dark x0,9. |
| Di mana menjual | Stand x1, festival x1,25, pasar gelap x1,6. Tiap penjualan menurunkan permintaan pembeli itu (x0,7, min 40%), pulih +10%/hari. |

Harga kemasan = berat x harga wilayah (Rp/kg) x grade x sangrai, dihitung
saat dikemas. Simulasi 30 hari (data Lumajang, bulan 1, pemain sempurna):
hanya stand ~Rp 168 rb (target bintang Rp 200 rb), tiga pembeli + pupuk
~Rp 347 rb, panen telat 5 hari ~Rp 100 rb.

### Kabar pagi dan pesanan pembeli

Tiap pagi ada kabar baru (pesan bangun tidur, TV di rumah, chip kanan atas).
Kabar ditarik dengan seed wilayah-bulan-hari, jadi sama setelah muat ulang;
dua hari pertama selalu tenang.

| Kabar | Efek hari itu |
| --- | --- |
| Hujan semalam | Semua pohon tertanam langsung tersiram. Kebun mendung dan hujan turun sampai ±11:00. |
| Terik | Jemuran kopi kering sehari lebih cepat. Langit silau dan hawa panas bergelombang siang hari. |
| Harga naik | Semua pembeli bayar +20%. |
| Festival ramai | Stan festival bayar +30% dan permintaannya penuh. |
| Awas hama | Pohon yang tidak dipupuk hari itu tumbuh setengah. |

Setelah kemasan pertama, pembeli langsung (Kedai Senja, Bu Ratna, Roastery
Malang, dst.) memesan satu jenis sangrai, kadang wajib mutu A (≥ 50% ceri
grade A), dengan tenggat 4 hari. Kemasan yang cocok tampil hijau di menu jual
dan dibayar **+50%** di pembeli mana pun. Pesanan basi diganti pagi berikutnya;
jumlah pesanan terpenuhi muncul di layar akhir musim. Dasarnya riset rantai
nilai robusta Jawa Timur: menjual langsung menyimpan bagian harga jauh lebih
besar bagi petani (Winarno & Harijani 2022, doi:10.15517/am.v33i3.48082;
Putra dkk. 2025, doi:10.29303/agrimansion.v26i3.1950).

Pindah scene tidak membuat permainan baru. Saldo, hari, petak, dan batch tetap
sama. Animasi mesin tetap dihitung walaupun pemain berada di scene lain.

## Dimensi tambahan

### Dimensi Festival (gerbang kiri)

Festival malam dengan tenda, panggung musik, dan pasar gelap. Semua bisa
didekati lalu tekan `F` (atau klik):

- **Stan Kopi** dan **Pasar Gelap** membuka menu jual yang sama dengan stand
  kebun: pilih kemasan dari gudang, lihat harga kini dan permintaan pembeli.
- **Tenda Kopi**: secangkir kopi Rp 2.000 memulihkan hati penuh (berguna
  sebelum masuk arena boss); bila hati masih penuh, barista berbagi fakta kopi.
- **Panggung**: tips bergiliran (jendela panen, permintaan, sangrai, pupuk,
  gerbang boss).

| Penjual | Faktor harga | Catatan |
| --- | --- | --- |
| Stan festival | x1,25 | ramah, cocok untuk menjual cepat |
| Pasar gelap | x1,6 | bayaran tertinggi, tanpa banyak tanya |

Penjualan tetap memakai `Game.sell_packaged`, jadi stok gudang, berat terjual,
dan statistik mutu ikut tercatat seperti penjualan di stand biasa. Panggung
festival memberi petunjuk tentang gerbang kanan. Gerbang `KEBUN` di kiri
dimensi mengembalikan petani ke kebun.

### Dimensi Sang Penguasa (gerbang kanan)

Boss raksasa dikalahkan dengan **pengetahuan kopi**, bukan serangan. Tiga
segel; tiap segel mengambil satu soal dari bank 10–11 soal (31 total, isi di
`game/core/boss_quiz.py`). Soal pembuka bergeser tiap hari permainan, jadi
kunjungan di hari lain memberi soal lain:

| Segel | Jenis | Topik |
| --- | --- | --- |
| 1 | Kuis 3 pilihan | kebun & iklim (petik, Robusta Lumajang, penaung, bunga, pangkas) |
| 2 | Kuis 3 pilihan | pascapanen & sangrai (fermentasi, kadar air, OSE, sortasi, grade, simpan) |
| 3 | Teka-teki urutan | susun 3 tahap: proses basah/kering, tumbuh, warna ceri, sangrai, rantai jual, seduh |

Soal tampil di kartu kanan-atas; tekan `F` di altar untuk membacanya sebagai
pesan. Tiga brazier = pilihan 1–3: dekati lalu tekan `F` (labelnya menyebut
pilihannya). Untuk teka-teki urutan, nyalakan brazier satu per satu sesuai
urutan proses. Jawaban salah menampilkan penjelasan, menghapus progres segel,
dan **mengganti soal** sehingga menebak tidak menguntungkan.

Masuk lewat gerbang memutar **cutscene pembuka** (kilat portal, bilah
sinematik, layar berguncang, judul `SANG PENGUASA`); `F`/`Spasi`/`Enter`/`Esc`
melewatinya. Petani punya **3 hati** (kanan-atas): tiap jawaban salah = -1 hati
dengan kilat merah. Hati habis = petani terlempar pulang ke depan rumah dengan
hati penuh: ia terbaring pingsan sebentar (bintang pusing berputar), lalu
bangun dan bergumam lupa habis dari mana; progres segel yang sudah pecah tetap tersimpan.

Setelah segel
ketiga pecah, Sang Penguasa tumbang dan hadiah **Rp 50.000** masuk saldo satu
kali. Progres (`boss_stage`, `boss_progress`, `boss_defeated`) tersimpan di
Game State, sehingga bisa dilanjutkan setelah menutup game. Gerbang `KEBUN`
di kiri arena mengembalikan petani ke kebun.

## Dasar riset

Alur tanam → panen → olah → sangrai → kemas → jual mengikuti sumber berikut.

1. Winarno, S. T., & Harijani, W. S. (2022). Robusta coffee (*Coffea
   canephora*) value chain in East Java, Indonesia. *Agronomía
   Mesoamericana*, 33(3), 48082.
   [doi:10.15517/am.v33i3.48082](https://doi.org/10.15517/am.v33i3.48082).
   Rantai lengkap robusta di enam kabupaten Jawa Timur termasuk Lumajang:
   petik hanya ceri merah, proses semi-basah/kering, sangrai, kemas, pasar
   lokal-nasional. Biji kering → kopi bubuk menambah nilai ±42%; petani hanya
   menerima ±3,4% harga akhir. Dasar mutu → harga dan pesanan pembeli langsung.
2. Putra, M. A. P., Roidah, I. S., & Tondang, I. S. (2025). Efisiensi
   pemasaran dalam rantai pasok kopi robusta di Kecamatan Puspo, Kabupaten
   Pasuruan. *Jurnal Agrimansion*, 26(3).
   [doi:10.29303/agrimansion.v26i3.1950](https://doi.org/10.29303/agrimansion.v26i3.1950).
   Saluran pendek: farmer's share 69,44%; lewat tengkulak hanya 13,3%.
   Dasar pembeli berbeda dengan faktor harga berbeda.
3. Soejono, D., Arum, A. P., Utami, R. A., & Romadhona, S. (2025). Potensi
   produk organik Kabupaten Lumajang: studi komoditas kopi robusta. *Mimbar
   Agribisnis*, 11(2).
   [doi:10.25157/ma.v11i2.18353](https://doi.org/10.25157/ma.v11i2.18353).
   Lumajang menyumbang 7,83% produksi kopi Jawa Timur.
4. Kementerian Pertanian. Permentan 49/2014 (budidaya kopi) dan Permentan
   52/2012 beserta lampirannya (pascapanen kopi). Salinan ada di `data/sources/`.

## Struktur kode

Dikelompokkan menurut tugas: **aturan** tidak menggambar, **gambar** tidak
mengubah aturan, dan **scene** menghubungkan keduanya.

```text
app.py              mulai di sini: python app.py (jendela, input, loop)

game/               permainannya
  core/             ATURAN & DATA, tanpa gambar
    logic.py          tanam -> panen -> olah -> kemas -> jual, boss
    state.py          isi simpanan: petak, batch, gudang, saldo
    formulas.py       rumus tumbuh, jemur, harga
    daily.py          kabar pagi dan pesanan pembeli
    boss_quiz.py      soal kuis Sang Penguasa
    clock.py          jam harian 06:00-02:00, warna langit
    session.py        status sementara: menu terbuka, pesan, timer
    save.py           simpan/muat JSON
    data_loader.py    baca data wilayah/bulan
  scenes/           TEMPAT di dunia (scene graph)
    scene_graph.py    Node: transformasi, z-order, hit-test
    scene_manager.py  scene aktif, pindah scene, jam
    base.py           pemain: jalan, lari, lompat, interaksi
    outdoor_scene.py  kebun, rumah, pabrik, stand, gerbang
    house_scene.py    kasur, TV, pintu
    factory_scene.py  conveyor dan mesin
    festival_scene.py stan, tenda kopi, panggung, pasar gelap
    boss_scene.py     arena kuis Sang Penguasa
    gates.py          titik gerbang dan kembali
  hud/              LAYAR di atas dunia
    renderer.py       gabungkan dunia + HUD jadi satu frame
    ui.py             kartu info, hotbar, tas, hati, pesan
    hotbar.py         isi slot alat
    sales.py          menu jual
    menu.py           menu utama dan jeda
    tutorial.py       langkah tutorial dan penanda tujuan
    cutscene.py       cutscene masuk arena boss

art/                semua KODE GAMBAR (Pycairo)
  pixel/              grid piksel, font tajam, pemuat PNG
  colors.py           palet warna
  farm.py             kebun, pohon, petani, rumah, kios (Bagian C)
  objects/            mesin pabrik, interior, dimensi, efek (Bagian B)

assets/png/         gambar hasil bake + manifest.json + labels.json
data/               data yang dibaca game
  processed/          data asli Lumajang (default)
  dummy/              data contoh (--dummy)
  sources/            PDF/JSON sumber mentah + catatan olahan
tools/              skrip bantu: bake PNG, pratinjau, demo kebun
tests/              pytest
docs/               dokumen, PRD, gambar pratinjau, referensi Terraria,
                    prototipe lama (archive/)
```

Peta detail lokasi aset, pemanggil, dan penggerak animasi ada di
[`docs/PETA_ASET_DAN_ANIMASI.md`](docs/PETA_ASET_DAN_ANIMASI.md).

## Aset PNG vs Cairo

Aset besar (rumah, pabrik, kios, ruang dalam rumah/pabrik, perabot, dan
badan mesin) dimuat dari `assets/png/`. Satu piksel PNG = satu piksel logis
(2 unit world); posisi relatif tiap PNG ada di `assets/png/manifest.json`.
Aset kecil dan bagian bergerak (matahari, awan, pohon kopi, petani, biji,
drum berputar, air, asap) tetap digambar Pycairo.

PNG boleh diedit langsung. Untuk membuat ulang dari sumber prosedural:

```bash
.venv/bin/python tools/bake_png.py            # hanya yang belum ada
.venv/bin/python tools/bake_png.py --force bed  # timpa aset tertentu
```

Jika ukuran PNG yang diedit berubah, sesuaikan offset di `manifest.json`.

Teks papan nama (mis. `PABRIK KOPI`, label stasiun pabrik) **tidak** di-bake
ke PNG: `bake_png.py` menyimpannya di `assets/png/labels.json` dan
`draw_png` menggambarnya saat runtime. Semua teks dunia dicatat selama pass
480x270 lalu digambar tajam di kanvas 960x540 (`art/pixel/font.py`: `defer` /
`flush`), sehingga tidak kabur ikut perbesaran 2x.

Aset HUD (slot hotbar, slot terpilih emas, panel inventaris, bingkai bar
boss) ada di `assets/png/ui/`, bergaya referensi `docs/reference-terraria/` tetapi
digambar orisinal. 1 piksel PNG = 1 unit HUD 320x180. Buat ulang dengan
`.venv/bin/python tools/bake_ui_png.py`; jika ukurannya diubah, sesuaikan
`SLOT`, `INV_W/INV_H`, atau `BOSS_BAR/BOSS_FILL` di `game/hud/ui.py`.

## Alur frame

```text
input pygame -> handle_click / apply_move / interact -> SceneManager.update
-> Renderer.render_surface (Pycairo 960x540) -> glTexSubImage2D -> quad OpenGL
```

Loop berjalan 30 FPS. Pycairo tetap menggambar seluruh dunia dan HUD; OpenGL
hanya menampilkan frame sebagai tekstur dengan filter `GL_NEAREST`.

## Tes

```bash
pytest -q
```

Tes mencakup aturan Bagian A, aset Bagian C, transformasi scene graph,
hit-test, lima scene, sembilan petak, animasi conveyor/mesin, Debug F9,
warp gerbang, harga premium festival/pasar gelap, teka-teki boss, dan
kompatibilitas `render_frame` lama.

## Catatan grafika

Cari komentar `[GRAFKOM]` di kode untuk menemukan penerapan tiap teknik.
Materi grafika yang ditunjukkan:

1. **Hierarchical modeling / scene graph** — node induk, anak, z-order, dan
   transformasi lokal `translate → rotate → scale`.
2. **Procedural modeling & rasterisasi pixel art** — pohon, karakter,
   bangunan, mesin, dan UI dibangun sebagai grid piksel (`pixel.Sprite`) dengan
   garis luar otomatis. Dunia dirender di 480x270 tanpa antialias lalu
   diperbesar 2x dengan filter nearest-neighbour (`game/hud/renderer.py`).
3. **Transformasi 2D** — pencerminan karakter, rotasi drum/roller/kipas,
   translasi bahan di conveyor.
4. **Clipping & masking** — jendela drum sangrai, belt, dan layar TV.
5. **Compositing / alpha** — asap, uap, aliran udara, bayangan, fade tidur.
6. **Color blending** — warna ceri dan biji sangrai mengikuti nilai state.

## Kredit

Final Project mata kuliah Grafika Komputer, Program Studi Informatika,
Fakultas Ilmu Komputer, Universitas Jember, 2026.

| Peran | Nama |
| --- | --- |
| Tim pengembang | Abin Mohammad Syafrial |
| | Muhammad Dwi Fauzan |
| | Achmed Ghofar Anis Putra Rusbandi |
| Dosen pengampu | Gama Wisnu Fajarianto, S.Kom., M.Kom. |
