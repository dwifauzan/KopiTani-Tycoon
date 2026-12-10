# Kumpulan sumber data kopi

Diunduh pada **4 Desember 2026** untuk dikaji sebelum dipakai. Berkas PDF dan JSON di folder utama ini adalah salinan sumber. Hasil olahan dan batas pemakaiannya ada di [`ready/README.md`](ready/README.md). Hasil tersebut terpasang di `data/processed/` dan dipakai `python app.py`; `data/dummy/` hanya untuk `--dummy`.

| Berkas | Penerbit dan sumber asli | Isi yang relevan | Batas penggunaan |
| --- | --- | --- | --- |
| `bmkg_iklim_indonesia_2024.pdf` | BMKG, [Iklim Indonesia Tahun 2024](https://iklim.bmkg.go.id/bmkgadmin/storage/buletin/1105%20Layout%20Climate%20State%202024.pdf) | Ringkasan iklim nasional tahun 2024 | Laporan ringkasan, **bukan** data hujan/suhu bulanan stasiun untuk `regions.json`. |
| `kementan_outlook_kopi_2026.pdf` | Pusdatin Kementan, [Outlook Kopi 2026](https://satudata.pertanian.go.id/assets/docs/publikasi/e003f285f63196915abc675f9d5c5cf4.pdf) | Luas areal, produksi, produktivitas, harga, dan analisis kopi | Bedakan angka tetap 2024, angka sementara 2025, dan estimasi/proyeksi 2026 ke atas. |
| `kementan_statistik_harga_pertanian_2025.pdf` | Pusdatin Kementan, [Statistik Harga Komoditas Pertanian 2025](https://satudata.pertanian.go.id/assets/docs/publikasi/c9c87ec57f8a22249659ace0dc306047.pdf) | Harga produsen kopi Robusta/Arabika, termasuk rincian menurut provinsi/tahun dan seri bulanan tertentu | Periksa tingkat harga, jenis kopi, wilayah, dan periode sebelum memilih nilai game. |
| `kementan_pedoman_budidaya_kopi_2014.pdf` | Kementan, [Permentan 49/2014](https://jdih.pertanian.go.id/jdih-ops/storage/sources/files/2014permentan49.pdf) | Syarat tumbuh dan panduan budidaya kopi | Pedoman teknis, bukan hasil pengamatan cuaca atau laju tumbuh per hari dalam game. |
| `kementan_pedoman_pascapanen_kopi_2012.pdf` | Kementan, [Permentan 52/2012](https://jdih.pertanian.go.id/jdih-ops/storage/sources/files/Permentan_Pedoman_Kopi.pdf) | Dasar peraturan penanganan pascapanen | Baca bersama lampiran berikut. |
| `kementan_lampiran_pascapanen_kopi_2012.pdf` | Kementan, [lampiran Permentan 52/2012](https://jdih.pertanian.go.id/jdih-ops/storage/sources/files/Lampiran_Pascapanen_Kopi.pdf) | Sortasi, fermentasi, pengeringan, mutu, dan penyimpanan | Durasi/parameter teknis perlu ditafsirkan sesuai proses yang dipilih, bukan langsung dianggap konstanta game. |
| `lumajang_laporan_tahunan_2024.pdf` | Pemkab Lumajang, [Laporan Tahunan 2024](https://ppid.lumajangkab.go.id/file/LAPTAH-2024pdf1738315777.pdf) | Luas, produksi, dan harga Robusta 2024 | Angka tahunan; wujud produksi OSE. |
| `winarno_harijani_2022_rantai_nilai_robusta.pdf` | Winarno & Harijani (2022), *Agronomía Mesoamericana* 33(3), [doi:10.15517/am.v33i3.48082](https://doi.org/10.15517/am.v33i3.48082) | Rantai nilai robusta tanam→panen→olah→sangrai→kemas→jual di Bondowoso, Jember, Lumajang, Pasuruan, Malang, Ngawi (Okt 2019–Mar 2020, 120 responden) | Jurnal acuan utama alur game; angka nilai tambah dipakai sebagai arah desain, bukan konstanta. |
| `nasa_power_lumajang_2024.json` | NASA POWER, [API data bulanan](https://power.larc.nasa.gov/docs/services/api/temporal/monthly/) | Hujan dan suhu 2024 pada titik Lumajang | Proksi satu titik, bukan rerata kabupaten. |

## Sumber yang masih perlu diambil

- **BMKG per stasiun, per bulan:** [cek ketersediaan](https://dataonline.bmkg.go.id/ketersediaandata), lalu [login dan unduh data bulanan](https://dataonline.bmkg.go.id/faq). Portal BMKG mensyaratkan akun dan membatasi akses data bulanan; karena itu file hujan/suhu stasiun belum ada di folder ini.
- **BPS produksi dan luas kopi:** [produksi menurut provinsi](https://www.bps.go.id/id/statistics-table/2/MjU2NiMy/produksi-tanaman-perkebunan-menurut-provinsi-dan-jenis-tanaman--ribu-ton-.html), [luas areal menurut provinsi](https://www.bps.go.id/id/statistics-table/2/MjU2NSMy/luas-areal-tanaman-perkebunan-menurut-provinsi-dan-jenis-tanaman.html), dan [Kabupaten Jember Dalam Angka 2025](https://jemberkab.bps.go.id/id/publication/2025/02/28/0b6aa001308d7457d545932f/kabupaten-jember-dalam-angka-2025.html). Unduhan otomatis tabel BPS menghasilkan halaman verifikasi; server PDF BPS tidak tersambung pada percobaan ini. Tidak ada salinan BPS yang disimpan sebagai data valid.

Keputusan integrasi (satuan, ekonomi, batas) tercatat di `data/SOURCES.md`.
