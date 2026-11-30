# KopiTani Tycoon — Bagian C (Aset Visual)

Folder ini berisi aset visual prosedural untuk Bagian C. Seluruh objek dibuat dengan **Python + Pycairo**, bukan mengambil gambar dari internet atau memotong gambar mockup.

## Isi folder

- `assets_c/assets.py` — fungsi gambar untuk background, matahari, awan, bukit, rumput, petak, daun, bunga, buah, pohon kopi 4 tahap, semak, petani, rumah, karung, kios, serta panel UI.
- `demo.py` — contoh komposisi 960×540. Area pabrik sengaja disisakan untuk dikerjakan Bagian B.
- `preview_bagian_c.png` — hasil render contoh.
- `tests/test_assets.py` — tes dasar pemanggilan fungsi dan rentang warna buah.

## Instalasi

Disarankan memakai Python 3.10 atau lebih baru.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

## Membuat preview

Dari folder `KopiTani_Bagian_C` jalankan:

```bash
python demo.py
```

File `preview_bagian_c.png` akan dibuat di folder yang sama.

## Contoh pemakaian oleh anggota tim

```python
import cairo
from assets_c.assets import draw_background, draw_coffee_tree, draw_soil_plot

surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 960, 540)
ctx = cairo.Context(surface)
draw_background(ctx, 960, 540)
draw_soil_plot(ctx, 80, 300, width=48, height=17, wet=True, fertilized=False)
draw_coffee_tree(ctx, 104, 302, stage=3, ripeness=0.85, scale=0.7, seed=12)
surface.write_to_png("hasil.png")
```

## Fungsi utama

| Fungsi | Kegunaan |
|---|---|
| `draw_background(ctx, width, height)` | Langit, matahari, awan, bukit, rumput, jalan |
| `draw_soil_plot(ctx, x, y, width, height, wet, fertilized)` | Petak tanah |
| `draw_leaf(ctx, x, y, angle, size, color)` | Daun kopi |
| `draw_coffee_berry(ctx, x, y, ripeness, size)` | Buah kopi |
| `coffee_berry_color(ripeness)` | Warna buah hijau-kuning-merah |
| `draw_coffee_flower(ctx, x, y, size)` | Bunga kopi |
| `draw_coffee_tree(ctx, x, y, stage, ripeness, scale, seed)` | Pohon kopi 4 tahap |
| `draw_garden_grid(ctx, x, y, stages, wet_cells, fertilized_cells)` | Kebun 3×3 (9 petak) |
| `draw_shrub(ctx, x, y, scale)` | Semak |
| `draw_farmer(ctx, x, y, scale, watering)` | Karakter petani |
| `draw_house(ctx, x, y, scale)` | Rumah petani |
| `draw_coffee_sack(ctx, x, y, scale, fill_level)` | Karung kopi |
| `draw_kiosk(ctx, x, y, scale)` | Kios kopi |
| `draw_saldo_panel(...)`, `draw_date_panel(...)`, `draw_weather_panel(...)` | Panel informasi |
| `draw_zone_badge(...)`, `draw_action_button(...)`, `draw_tooltip(...)` | Komponen UI |

## Ketentuan integrasi

1. Semua fungsi menerima objek `ctx` Cairo dari kode pemanggil.
2. Fungsi gambar menyimpan dan mengembalikan state Cairo dengan `ctx.save()` / `ctx.restore()`.
3. `stage` pohon memakai angka 0–3: tunas, daun muda, berbunga, berbuah.
4. `ripeness` memakai angka 0.0–1.0: hijau → kuning/oranye → merah.
5. `wet`, `fertilized`, `saldo`, `month`, `day`, dan data cuaca hanya parameter tampilan. Aturan permainan tetap dikelola Bagian A.
6. Conveyor, bangunan pabrik, dan mesin tidak dimasukkan karena merupakan tanggung jawab Bagian B.
7. File ini tidak mengubah struktur Flask atau format state kelompok. Hubungkan field dari state game ke parameter fungsi pada tahap integrasi.

## Menjalankan tes

```bash
pip install pytest
python -m pytest -q
```

Catatan: file ini merupakan modul aset Bagian C yang berdiri sendiri. Jika tim sudah memiliki aturan nama folder atau kontrak fungsi dari `AGENTS.md`/`prd.md`, sesuaikan import atau nama fungsi saat integrasi tanpa mengubah logika aset.
