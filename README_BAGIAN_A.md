# Bagian A — data, logika, UI, server

Bagian A dapat dicoba dengan data contoh **DUMMY**. Angkanya bukan data nyata
dan tidak boleh dipakai sebagai hasil akhir proyek.

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py --dummy
```

Jendela game pygame/OpenGL langsung terbuka (`--region`, `--month` untuk
memilih data). Game sudah
terintegrasi dengan grafika Bagian B: kebun **1 baris (5 petak)**, rumah, pabrik,
conveyor, dan tiga kelompok mesin. Gunakan WASD/panah untuk berjalan, Spasi
untuk interaksi, dan F9 untuk Debug Mode. HUD Bagian A tetap menampilkan saldo,
hari, petak, aksi tanam/rawat/panen, dan aksi batch di pabrik. Hari berganti lewat kasur di rumah.

Aturan permainan (data iklim, pertumbuhan, grade, lama jemur, harga, saldo,
bintang) tetap berada di Bagian A (`game/logic.py`, `game/formulas.py`).
Bagian B hanya membaca state dan memanggil method tersebut.

Jalankan tes dengan `.venv/bin/python -m pytest -q tests`.

Untuk data asli, masukkan `regions.json` dan `config.json` ke `data/processed/`
sesuai skema pada `data/SOURCES.md`, lalu jalankan `python app.py` tanpa
`--dummy`. Isi `data/SOURCES.md` dengan identitas dataset dan literatur dahulu.
File mentah disimpan di `data/raw/` tanpa diedit. Belum ada pembersih CSV
karena format file sumber belum diberikan.
