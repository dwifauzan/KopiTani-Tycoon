# Sumber data Bagian A

`data/processed/` berisi data asli **Lumajang Robusta 2024** (salinan
`data/sources/ready/`, diunduh 4 Desember 2026; detail transformasi di
`data/sources/ready/README.md`). Game memakai folder ini saat `python app.py`.
`data/dummy/` (bertanda `DUMMY`) hanya untuk `--dummy`, tes, dan pratinjau.

| Kelompok | Instansi | Judul dataset/dokumen | Periode | Satuan | Cakupan | File mentah |
| --- | --- | --- | --- | --- | --- | --- |
| Iklim | NASA POWER | API data bulanan, PRECTOTCORR & T2M | 2024 | mm/bulan, °C | titik -8.13, 113.22 (proksi) | `data/sources/nasa_power_lumajang_2024.json` |
| Produksi | Pemkab Lumajang | Laporan Tahunan 2024 hlm. PDF 119 | 2024 (tahunan) | kg OSE, ha | Kab. Lumajang, Robusta | `data/sources/lumajang_laporan_tahunan_2024.pdf` |
| Harga | Pemkab Lumajang | Laporan Tahunan 2024 hlm. PDF 119 | 2024 (rata-rata) | Rp/kg OSE | Kab. Lumajang, Robusta | `data/sources/lumajang_laporan_tahunan_2024.pdf` |
| Agronomi | Kementan | Permentan 49/2014 hlm. PDF 9 & 14 | 2014 | °C, pohon/ha | nasional | `data/sources/kementan_pedoman_budidaya_kopi_2014.pdf` |
| Pascapanen | — | rancangan game | — | hari, faktor grade | — | — |
| Ekonomi game | — | rancangan game (lihat di bawah) | — | Rp | — | — |

## Keputusan integrasi (Desember 2026)

- **Satuan berat:** produksi laporan berwujud OSE (kopi berasan). Game tidak
  mengonversi ke ceri: berat batch dibaca sebagai **setara OSE** (sekitar
  0,22 kg per petak/pohon per panen), dan harga jual memakai harga OSE yang
  sama, sehingga kg × Rp/kg konsisten.
- **Ekonomi dalam Rupiah (rancangan, belum dikalibrasi):** modal Rp25.000,
  siram Rp100, pupuk Rp250 per petak, target bintang Rp200.000. Satu panen
  mutu A sangrai medium bernilai ±Rp16.000.
- **Pertumbuhan:** `base_growth` 0,25 dipilih lewat simulasi agar satu musim
  30 hari memberi beberapa panen pada bulan basah (Jan–Apr, Nov).
- **Batas yang diketahui:** bulan kering (Mei–Okt, hujan 3–64 mm) dan
  Desember (371 mm) hampir tidak tumbuh karena `rain_range` [0,100,200,400]
  belum diturunkan dari pedoman; perawatan (siram/pupuk) baru impas, belum
  menguntungkan. Keduanya perlu keputusan aturan game.

`regions.json` adalah array objek dengan kolom: `region_id`, `month` (1–12),
`rain_mm`, `temp_c`, `production_kg`, `area_ha`, `price_idr_per_kg`, dan
`sources` berisi `climate`, `production`, `price`.

`config.json` memakai nama field dari `game.formulas.Config` dan `sources`
berisi `agronomy`, `postharvest`, `economy`. Sumber harus menjelaskan angka
yang dipakai; `TODO: sumber` pada kode menandai angka yang masih dibutuhkan.
