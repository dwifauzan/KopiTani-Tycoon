# KopiTani Tycoon

Game edukasi agroindustri kopi berbasis web. Seluruh objek game digambar
prosedural dengan **Python + Pycairo** di server dalam gaya **pixel art 2D
tampak samping** (referensi gaya: `ref-teraria/`; desain aset orisinal);
aplikasi desktop **pygame** menampilkan setiap frame sebagai tekstur **OpenGL**
dan mengirim input keyboard/mouse ke logika game.

> **Dokumen acuan aktif:** [`PRD Bagian B — KopiTani Tycoon.md`](PRD%20Bagian%20B%20—%20KopiTani%20Tycoon.md).
> PRD v2.0 di `docs/prd.md` sudah ditandai **obsolete**; `docs/agents.md` kini
> berisi panduan kerja yang mengikuti PRD Bagian B (menggantikan versi lama
> yang memakai 5 petak / 1 layar / pixel art).

## Status implementasi

- [x] Tiga scene: kebun & desa, interior rumah, interior pabrik.
- [x] Scene graph hierarkis (`game/scene_graph.py`, `game/scene_manager.py`).
- [x] Renderer Pycairo 960×540 + HUD 320×180 diskalakan 3×.
- [x] Kebun 1 baris (5 petak) dengan tanam, siram, pupuk, panen.
- [x] Pemain bergerak, arah hadap, dan interaksi objek terdekat.
- [x] Conveyor bergerak, roller berputar, bahan berpindah sesuai tahap.
- [x] Tiga kelompok mesin: sortir, kupas/jemur, sangrai/pendingin.
- [x] Animasi proses lengkap dengan state `Batch` dari Bagian A.
- [x] Pengemasan dan gudang visual.
- [x] Debug Mode **F9**: bounding box, pohon scene penuh, FPS, waktu render.
- [x] Siklus jual di stand dan akhir musim dengan bintang.

![Pratinjau tiga scene dan Debug F9](preview_bagian_b.png)

Buat ulang pratinjau dengan `python preview_bagian_b.py` (memakai `data/dummy`).

## Menjalankan

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
python app.py --dummy
```

Jendela game langsung terbuka (wilayah dan bulan pertama). Pilih data lain
dengan `python app.py --dummy --region contoh-a --month 1`. Tutup dengan `Esc`.
Jendela boleh diubah ukurannya; gambar tetap 16:9 dan tajam.

Data contoh ada di `data/dummy`. Untuk data hasil pemrosesan gunakan
`python app.py` (folder `data/processed`).

## Kontrol

| Input | Aksi |
| --- | --- |
| `WASD` / panah | Gerakkan petani |
| `Spasi` | Interaksi dengan objek terdekat |
| Klik objek | Pilih petak / masuk rumah / masuk pabrik / aksi mesin |
| Klik chip petak di HUD | Pilih petak 1–5 (chip menunjukkan tahap + ikon siram/pupuk) |
| Tombol bawah HUD / `1` `2` `3` | Pilihan untuk target saat ini: bibit, siram, pupuk, panen (kebun); proses dan tingkat sangrai (pabrik) |
| Kasur di rumah | Tidur = ganti hari |

Dunia luar selebar 3 layar (x -960..1920): kamera mengikuti petani dan
berhenti di papan `BATAS` di kedua ujung. Objek di luar layar tidak
digambar (culling), latar bergeser berlapis (parallax). Rumah dan pabrik
tetap satu layar.

Label `[Spasi] ...` selalu menyebut aksi berikutnya dan biayanya, misalnya
`Siram (Rp 5)`. Tanda `!` dan chip `MATANG` muncul saat ceri sudah merah
(mutu A).
| `F9` | Toggle Debug Mode |

## Siklus permainan

```text
Tanam -> rawat -> tidur -> panen -> sortasi -> pulping
      -> fermentasi & cuci -> jemur (beberapa hari)
      -> hulling -> sangrai -> pendinginan -> kemas -> jual
```

Pindah scene tidak membuat permainan baru. Saldo, hari, petak, dan batch tetap
sama. Animasi mesin tetap dihitung walaupun pemain berada di scene lain.

## Struktur kode

```text
app.py                     jendela pygame + OpenGL, input, kompatibilitas tes
game/
  state.py                 GameState, Plot, Batch (5 petak)
  logic.py                 aturan tanam sampai jual (Bagian A)
  formulas.py              rumus pertumbuhan, grade, harga
  data_loader.py           pembacaan data wilayah/bulan
  scene_graph.py           Node, transformasi, z-order, hit-test
  scene_manager.py         scene aktif, perpindahan, update animasi
  session.py               state per koneksi (pilihan, debug, pesan)
  renderer.py              render dunia + HUD + debug + PNG
  ui.py                    HUD 320×180 milik Bagian A
  scenes/
    base.py                player, interaksi, highlight
    outdoor_scene.py       kebun 1x5, rumah, pabrik, stand
    house_scene.py         tidur, TV, pintu keluar
    factory_scene.py       conveyor, mesin, animasi proses
pixel/                     toolkit pixel art: Sprite, font 3x5, layer statis
assets/png/                aset besar sebagai PNG + manifest.json (offset)
tools/bake_png.py          bake ulang PNG dari sumber prosedural
assets_b/                  aset prosedural baru Bagian B
assets_c/assets.py         aset prosedural Bagian C yang dipakai ulang
docs/colors.py             palet dan warna biji kopi
tests/                     tes Bagian A, aset C, dan scene B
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
hit-test, tiga scene, sembilan petak, animasi conveyor/mesin, Debug F9, dan
kompatibilitas `render_frame` lama.

## Catatan grafika

Cari komentar `[GRAFKOM]` di kode untuk menemukan penerapan tiap teknik.
Materi grafika yang ditunjukkan:

1. **Hierarchical modeling / scene graph** — node induk, anak, z-order, dan
   transformasi lokal `translate → rotate → scale`.
2. **Procedural modeling & rasterisasi pixel art** — pohon, karakter,
   bangunan, mesin, dan UI dibangun sebagai grid piksel (`pixel.Sprite`) dengan
   garis luar otomatis. Dunia dirender di 480x270 tanpa antialias lalu
   diperbesar 2x dengan filter nearest-neighbour (`game/renderer.py`).
3. **Transformasi 2D** — pencerminan karakter, rotasi drum/roller/kipas,
   translasi bahan di conveyor.
4. **Clipping & masking** — jendela drum sangrai, belt, dan layar TV.
5. **Compositing / alpha** — asap, uap, aliran udara, bayangan, fade tidur.
6. **Color blending** — warna ceri dan biji sangrai mengikuti nilai state.
