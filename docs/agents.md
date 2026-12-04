# AGENTS.md — KopiTani Tycoon

Panduan kerja untuk AI coding agent yang membangun proyek ini. Baca seluruh
file sebelum menulis kode.

> **Acuan aktif:** [`PRD Bagian B — KopiTani Tycoon.md`](../PRD%20Bagian%20B%20—%20KopiTani%20Tycoon.md).
> Jika instruksi user bertentangan dengan PRD Bagian B, tanyakan dulu.
> `docs/prd.md` (v2.0) dan `docs/agents.md` versi lama sudah **obsolete**.

## 1. Ringkasan

**KopiTani Tycoon** adalah game edukasi 2D berbasis web tentang budidaya dan
pengolahan pascapanen kopi. Pemain menanam, merawat, memanen, mengolah lewat
tiga kelompok mesin, mengemas, lalu menjual.

Ini final project Grafika Komputer. Penilaian utama ada pada penerapan konsep
grafika: **scene graph hierarkis, procedural modeling Pycairo, transformasi 2D,
clipping, compositing, dan color blending**.

## 2. Syarat wajib

1. Semua objek game digambar prosedural dengan **Pycairo** di server.
2. Gunakan **scene graph** (`game/scene_graph.py`) untuk objek dunia.
3. Jangan menambah library grafis besar (PIL untuk menggambar, Pygame,
   Three.js, Phaser, React) tanpa izin user.
4. Browser hanya menampilkan PNG dan mengirim input; jangan menggambar objek
   game dengan Canvas 2D di JavaScript.
5. Bagian B **membaca** Game State dan memanggil method Bagian A
   (`Game.plant`, `care`, `harvest`, `process`, `sell`, `advance_day`).
   Bagian B tidak boleh menulis field state secara langsung.
6. Debug F9 tidak boleh mengubah Game State atau animasi.
7. Pertahankan tes lama; target `pytest -q` seluruhnya lulus.

## 3. Tech stack

| Bagian | Teknologi |
| --- | --- |
| Bahasa | Python 3.11+ |
| Render | Pycairo (`cairo.ImageSurface`, `cairo.Context`) |
| Server | Flask + `flask-sock` |
| Frontend | HTML + CSS + JavaScript murni |
| Data | JSON/CSV lokal di `data/` |
| Tes | pytest |

## 4. Struktur folder aktual

```text
app.py                     entry Flask + WebSocket + handler klik
game/
  state.py                 GameState, Plot, Batch (9 petak)
  logic.py                 aturan permainan Bagian A
  formulas.py              rumus pertumbuhan/grade/harga
  data_loader.py           baca data wilayah dan bulan
  session.py               state per koneksi (pilihan, debug, pesan)
  scene_graph.py           Node: parent/child, z-order, transform, hit-test
  scene_manager.py         scene aktif, perpindahan, update animasi
  renderer.py              render dunia + HUD 3x + debug + PNG
  ui.py                    HUD 320x180 milik Bagian A
  scenes/
    base.py                player, interaksi, highlight
    outdoor_scene.py       kebun 3x3, rumah, pabrik, stand
    house_scene.py         tidur, TV, pintu keluar
    factory_scene.py       conveyor, tiga kelompok mesin, animasi
assets_b/                  aset prosedural Bagian B
assets_c/assets.py         aset prosedural Bagian C
docs/colors.py             palet bersama + bean_color/cherry_color
static/index.html          frame PNG, keyboard, F9, loop tick
tests/                     tes A, C, dan B
data/dummy/                data contoh untuk `python app.py --dummy`
```

## 5. Model scene

- Satu scene = satu pohon `Node`. Hanya scene aktif yang dirender dan menerima
  input dunia.
- Transformasi lokal: `translate(tx,ty) → rotate(rotation) → scale(sx,sy)`.
- `z` menentukan urutan gambar anak; `sorted_children()` memakai `(z, urutan)`.
- `bounds` adalah kotak lokal untuk hit-test dan bounding box debug.
- Node tanpa `draw_fn` boleh dipakai sebagai node logis (mis. komponen mesin)
  agar muncul di pohon F9 tanpa menggambar dua kali.
- Pindah scene tidak membuat `Game` baru. Animasi scene tidak aktif tetap
  dihitung di `SceneManager.update`.

Koordinat acuan PRD Bagian B:

| Objek | Posisi |
| --- | --- |
| Kebun | x 20–192, baris tanah y 303, 373, 443 |
| Rumah | (310, 365), pintu x 352–371 |
| Pabrik eksterior | (480, 310) |
| Stand | (820, 344) |
| Kaki pemain outdoor | y 474 |
| Conveyor pabrik | x 40–660, y 372–440 |
| Kaki pemain pabrik | y ± 475 |

HUD: bar atas 0–48, bar aksi bawah 474–540. Area dunia yang aman ± y 48–480.

## 6. Protokol WebSocket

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

Server → Client:

1. Satu pesan JSON `state` untuk setiap perintah (scene, hari, saldo, batch,
   pesan, debug, FPS).
2. Satu frame **binary PNG** 960×540 untuk `start`, `click`, `interact`,
   `toggle_debug`, dan `tick`. `move`/`hover` hanya mengirim `state`; frame
   berikutnya datang dari `tick` agar tidak menumpuk.

Browser mengirim `tick` berikutnya hanya setelah frame sebelumnya diterima.
Jangan menambah thread render; loop `ws.receive()` yang ada dipakai.

## 7. Alur proses batch

```text
harvested -> sorted -> pulped -> drying -> dried -> roasted
```

`Game.process` mengubah state **seketika**. Animasi visual disimpan terpisah di
`FactoryScene` (durasi 3–6 detik) dan tidak menunda logika. Status animasi tetap
berjalan saat pemain berada di scene lain. Penjemuran memakai `Batch.ready_day`
dari Bagian A.

## 8. Debug F9

- Browser menangkap `keydown` F9, mengabaikan repeat, kirim `toggle_debug`.
- Server membalik `Session.debug`, bukan `GameState`.
- Renderer menggambar bounding box dari empat sudut yang ditransformasi, panel
  statistik, dan pohon scene lengkap dengan indentasi, posisi world, serta
  status `idle`/`running`/`done`.

## 9. Gaya kode

- Modul baru memakai type hint dan docstring singkat berbahasa Indonesia.
- Aset prosedural baru masuk `assets_b/`; aset C dipakai ulang lewat
  `assets_c.assets`.
- Palet memakai `docs.colors`; jangan menulis RGB acak jika ada warna palet.
- Jangan mengubah koordinat HUD lama tanpa memperbarui tes di `tests/`.
- Semua fungsi gambar wajib `ctx.save()` / `ctx.restore()`.

## 10. Menjalankan dan menguji

```bash
pip install -r requirements.txt
python app.py --dummy
pytest -q
```

Jika `pytest` tidak menemukan modul proyek, jalankan dari akar repository
dengan `PYTHONPATH` yang menunjuk ke akar tersebut, atau gunakan konfigurasi
`pytest.ini` yang sudah ada.
