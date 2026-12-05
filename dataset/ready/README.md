# Dataset tahap integrasi: Lumajang Robusta, 2024

`regions.json` dan `config.json` lulus skema `game.data_loader`. Keduanya sudah dipasang di `data/processed/` dan dipakai `python app.py`; keputusan integrasi (satuan OSE, ekonomi Rupiah) ada di `data/SOURCES.md`.

## Asal dan transformasi

| Kolom | Sumber | Transformasi dan batas |
| --- | --- | --- |
| `region_id`, `month` | Cakupan yang dipilih: Kabupaten Lumajang, Robusta, Januari–Desember 2024 | Satu ID untuk 12 bulan. |
| `rain_mm`, `temp_c` | [NASA POWER monthly point](https://power.larc.nasa.gov/docs/services/api/temporal/monthly/), salinan `../nasa_power_lumajang_2024.json`; titik **-8.13, 113.22** | `PRECTOTCORR` semula **mm/hari**: dikalikan jumlah hari kalender tiap bulan 2024 lalu dibulatkan 2 desimal; `T2M` dalam °C. Nilai titik ini adalah **proksi**, bukan rerata semua kebun di Lumajang atau pengamatan stasiun BMKG. Entri `202413` (ringkasan tahunan) diabaikan. |
| `production_kg`, `area_ha`, `price_idr_per_kg` | [Laporan Tahunan 2024 Pemkab Lumajang, halaman PDF 119](../lumajang_laporan_tahunan_2024.pdf), tabel **Kopi Robusta**, baris **Jumlah** | 1.458,73 ton × 1.000 = **1.458.730 kg**; luas total **4.088,20 ha**; harga rata-rata **Rp65.000/kg**. Ketiganya **angka tahunan yang diulang** untuk setiap bulan agar memenuhi skema; bukan produksi, luas, atau harga bulanan. Wujud produksi tabel: **OSE/kopi berasan**. |
| `temp_range`, `trees_per_ha` | [Permentan 49/2014](../kementan_pedoman_budidaya_kopi_2014.pdf), halaman PDF 9 dan 14 | Batas ideal suhu Robusta 21–24 °C. Jarak tanam 2,5 × 2,5 m berarti 10.000 / 6,25 = **1.600 pohon/ha**. Batas luar suhu 15 dan 30 °C adalah asumsi permainan. |
| Parameter `config.json` lainnya | `data/dummy/config.json` | **Default rancangan game**, bukan angka hasil observasi/kalibrasi. `rain_range` belum diturunkan dari pedoman curah hujan tahunan; biaya, modal, target, grade, roasting, pertumbuhan, dan pengeringan belum dikalibrasi. |

## Pemeriksaan dan pemakaian nanti

Validasi format dari akar repositori:

```sh
python3 -c 'from game.data_loader import load_records, load_config; r=load_records("dataset/ready/regions.json"); c=load_config("dataset/ready/config.json"); assert len(r)==12 and len({k[1] for k in r})==12; print("valid:", len(r), "bulan")'
```

**Sebelum integrasi:** `Game.harvest()` menganggap `production_kg / area_ha / trees_per_ha` sebagai kg buah ceri per pohon, sedangkan laporan mencatat kopi OSE/berasan. Memindahkan JSON ini langsung ke `data/processed/` akan membuat berat panen dan nilai jual tidak sebanding. Perlu keputusan konversi OSE → ceri atau penyesuaian model game, kalibrasi ekonomi, serta iklim yang mewakili kebun. Dataset ini siap sebagai **input tervalidasi untuk tahap integrasi**, belum sebagai simulasi agronomi/ekonomi yang sahih.
