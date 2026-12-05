# KopiTani Tycoon

Game edukasi agroindustri kopi berbasis web. Seluruh objek game digambar
prosedural dengan **Python + Pycairo** di server dalam gaya **pixel art 2D
tampak samping** (referensi gaya: `ref-teraria/`; desain aset orisinal);
browser hanya menampilkan frame PNG dan mengirim input lewat WebSocket.

> **Dokumen acuan aktif:** [`PRD Bagian B — KopiTani Tycoon.md`](PRD%20Bagian%20B%20—%20KopiTani%20Tycoon.md).
> PRD v2.0 di `docs/prd.md` sudah ditandai **obsolete**; `docs/agents.md` kini
> berisi panduan kerja yang mengikuti PRD Bagian B (menggantikan versi lama
> yang memakai 5 petak / 1 layar / pixel art).

## Status implementasi

- [x] Tiga scene: kebun & desa, interior rumah, interior pabrik.
- [x] Scene graph hierarkis (`game/scene_graph.py`, `game/scene_manager.py`).
- [x] Renderer Pycairo 960×540 + HUD 320×180 diskalakan 3×.
- [x] Kebun 3×3 (9 petak) dengan tanam, siram, pupuk, panen.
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

Buka `http://127.0.0.1:5000`, pilih wilayah + bulan, lalu tekan **Mulai**.

Data contoh ada di `data/dummy`. Untuk data hasil pemrosesan gunakan
`python app.py` (folder `data/processed`).

## Kontrol

| Input | Aksi |
| --- | --- |
| `WASD` / panah | Gerakkan petani |
| `Spasi` | Interaksi dengan objek terdekat |
| Klik objek | Pilih petak / masuk rumah / masuk pabrik / aksi mesin |
| Klik chip petak di HUD | Pilih petak 1–9 |
| Tombol bawah HUD | Tanam, siram, pupuk, panen, proses, jual, hari berikutnya |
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
app.py                     server Flask + WebSocket + kompatibilitas tes
game/
  state.py                 GameState, Plot, Batch (9 petak)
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
    outdoor_scene.py       kebun 3×3, rumah, pabrik, stand
    house_scene.py         tidur, TV, pintu keluar
    factory_scene.py       conveyor, mesin, animasi proses
pixel/                     toolkit pixel art: Sprite, font 3x5, layer statis
assets_b/                  aset prosedural baru Bagian B
assets_c/assets.py         aset prosedural Bagian C yang dipakai ulang
docs/colors.py             palet dan warna biji kopi
static/index.html          frame, keyboard, F9, loop tick
tests/                     tes Bagian A, aset C, dan scene B
```

Peta detail lokasi aset, pemanggil, dan penggerak animasi ada di
[`docs/PETA_ASET_DAN_ANIMASI.md`](docs/PETA_ASET_DAN_ANIMASI.md).

## Protokol WebSocket

Client → Server:

```json
{"type": "start", "region_id": "contoh-a", "month": 1}
{"type": "move", "key": "ArrowRight", "down": true}
{"type": "click", "x": 120.5, "y": 147.3}
{"type": "hover", "x": 120.5, "y": 147.3}
{"type": "interact"}
{"type": "toggle_debug"}
{"type": "tick"}
```

Server → Client mengirim satu pesan JSON `state` untuk setiap perintah. Frame
**binary PNG** dikirim untuk `start`, `click`, `interact`, `toggle_debug`, dan
`tick`; `move` dan `hover` hanya memperbarui state agar `tick` berikutnya
merender satu frame. Browser mengirim `tick` berikutnya hanya setelah frame
sebelumnya diterima agar antrean frame tidak menumpuk.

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
