# PRD v2.0 — SUDAH DIGANTIKAN (OBSOLETE)

> **Jangan memakai dokumen ini sebagai acuan implementasi.**
>
> Dokumen aktif adalah
> [`PRD Bagian B — KopiTani Tycoon.md`](../PRD%20Bagian%20B%20—%20KopiTani%20Tycoon.md)
> di akar repository. Dokumen tersebut menang atas `docs/prd.md`,
> `docs/agents.md`, dan README lama jika ada perbedaan.

## Mengapa digantikan

PRD v2.0 (25 November 2026) merancang satu layar 320×180 dengan 5 petak,
pixel art, dan pabrik cutaway. Implementasi final mengikuti PRD Bagian B:
dunia 960×540 dengan tiga scene, sembilan petak, gaya kartun prosedural, dan
scene graph hierarkis.

| Aspek | PRD v2.0 (usang) | PRD Bagian B (aktif) |
| --- | --- | --- |
| Dunia | 1 layar 320×180, diperbesar 3× | 960×540, HUD 320×180 diskalakan 3× |
| Scene | Satu layar | Outdoor, rumah, pabrik |
| Kebun | 1 baris 5 petak | Grid 3×3 = 9 petak |
| Gaya | Pixel art | Kartun prosedural Pycairo |
| Karakter | Statis | Berjalan, menghadap kiri/kanan |
| Pabrik | Cutaway dalam satu layar | Scene interior terpisah |
| Mesin | 3 stasiun | 3 kelompok mesin + conveyor |
| Target frame | ≥ 15 fps | 8–12 fps awal, minimal 8 fps |
| Input | Klik | Klik, hover, WASD/panah, Spasi, F9 |
| Debug | Tidak dirinci | F9: bounding box, pohon scene, FPS |

## Isi yang masih berlaku

Aturan permainan Bagian A tetap berlaku dan tidak diubah oleh PRD Bagian B:

- Data wilayah/bulan dari `data/`.
- Rumus pertumbuhan, kematangan, grade, lama jemur, harga, dan saldo.
- Tahap batch: `harvested → sorted → pulped → drying → dried → roasted`.
- Akhir musim 30 hari dan sistem bintang.

Untuk detail scene, koordinat, conveyor, mesin, animasi, dan Debug F9, baca
PRD Bagian B. Untuk ringkasan cara menjalankan proyek, baca `README.md`.
