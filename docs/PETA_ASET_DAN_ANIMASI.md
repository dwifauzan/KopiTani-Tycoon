# Peta aset dan animasi KopiTani Tycoon

Dokumen ini menunjukkan **di mana gambar dibuat**, **di mana gambar dipakai**, dan **di mana geraknya diatur** pada game yang dijalankan lewat `python app.py --dummy`.

## Alur dari input sampai gambar muncul

```text
static/index.html (klik, WASD/panah, Spasi, tick)
  -> app.py (WebSocket, perintah dan render_frame)
  -> game/scenes/scene_manager.py (scene aktif, update waktu dan pemain)
  -> game/scenes/*.py (susun Node, pilih aset, atur parameter animasi)
  -> game/hud/renderer.py (render scene + HUD + debug ke PNG 960x540)
  -> static/index.html (tampilkan PNG di elemen <img>)
```

`game/scenes/scene_graph.py` menyediakan `Node`: hubungan induk-anak, posisi/rotasi/skala lokal, urutan gambar (`z`), dan hit-test. `draw_fn` pada node memanggil fungsi gambar dari folder aset. Tombol **F9** menampilkan node dan batas interaksinya melalui `game/hud/renderer.py` dan `art/objects/debug_visuals.py`.

## Aset di luar ruangan (Bagian C)

Semua fungsi pada tabel ini berada di `art/farm.py`. Scene yang memakainya adalah `game/scenes/outdoor_scene.py`, kecuali petani yang dipakai oleh `game/scenes/base.py` di semua scene.

| Aset/fungsi | Dipakai untuk | Perubahan yang terlihat |
| --- | --- | --- |
| `draw_background`, `draw_sun`, `draw_cloud` | Langit, matahari, awan, bukit dan rumput | Saat ini gambar latar tetap. |
| `draw_soil_plot` | Sembilan petak kebun | Warna/penanda mengikuti `Plot.watered` dan `Plot.fertilized`. |
| `draw_coffee_tree`, `draw_leaf`, `draw_coffee_flower`, `draw_coffee_berry` | Pohon, daun, bunga, dan ceri pada petak yang ditanam | `OutdoorScene._draw_plot` mengubah `Plot.stage` game (1–4) ke tahap aset (0–3), lalu mengirim `Game.ripeness(index)` dan seed tetap per petak. Bentuk pohon mengikuti state game; aset ini belum memiliki ayunan cabang di game aktif. |
| `draw_grass_tuft`, `draw_shrub`, `draw_zone_badge` | Hiasan dan penanda zona | Tetap. |
| `draw_house`, `draw_kiosk`, `draw_coffee_sack` | Rumah, stand jual, karung di luar | Saat ini gambar bangunan dan dua karung tetap; karung di stand bukan hitungan batch dinamis. |
| `draw_farmer` | Pemain di setiap scene | `Scene.update` di `game/scenes/base.py` mengubah posisi, arah hadap, dan efek naik-turun saat berjalan. |

Fungsi `draw_garden_row`, `draw_garden_grid`, dan `draw_ui_demo` di `art/farm.py` adalah pembantu/demo. HUD game aktif digambar oleh `game/hud/ui.py`, bukan `draw_ui_demo`.

## Aset rumah dan pabrik (Bagian B)

| File aset | Apa yang digambar | Pemanggil di game |
| --- | --- | --- |
| `art/objects/environment.py` | Eksterior pabrik; interior rumah dan pabrik, termasuk kasur, TV, pintu, meja, rak, dan area penerimaan | `game/scenes/outdoor_scene.py`, `house_scene.py`, `factory_scene.py` |
| `art/objects/conveyor.py` | Belt, roller, rangka, dan bahan di jalur | `game/scenes/factory_scene.py` |
| `art/objects/sorting_machine.py` | Hopper, saringan, roller, dan bak sortir | `game/scenes/factory_scene.py` |
| `art/objects/processing_station.py` | Pulper, bak fermentasi/cuci, pengering, dan huller | `game/scenes/factory_scene.py` |
| `art/objects/roasting_machine.py` | Drum sangrai, indikator panas, pintu keluaran, baki dan kipas pendingin | `game/scenes/factory_scene.py` |
| `art/objects/coffee_materials.py` | Ceri, parchment, biji hijau/sangrai, dan kemasan | Dipakai oleh aset conveyor, mesin, dan pengemasan; bahan di conveyor juga dipanggil oleh `FactoryScene._draw_item`. |
| `art/objects/packaging.py` | Meja kemas dan gudang | `game/scenes/factory_scene.py` |
| `art/objects/dimensions.py` | Gerbang dimensi, latar festival, tenda, pasar gelap, panggung, kerumunan, altar, boss, segel, rune, dan brazier | `game/scenes/festival_scene.py`, `game/scenes/boss_scene.py`, dan gerbang di `game/scenes/outdoor_scene.py` |
| `art/objects/effects.py` | Asap, panas, aliran udara, gelombang air dan efek kecil lain | Dipakai oleh aset mesin dan `FactoryScene._draw_effects`. |
| `art/objects/common.py` | Bentuk dasar Pycairo: garis, kotak, lingkaran, teks, panah, dll. | Dipakai oleh modul aset Bagian B dan beberapa scene. |
| `art/objects/debug_visuals.py` | Kotak batas dan panel debug | `game/hud/renderer.py` saat F9 aktif. |
| `art/colors.py` | Palet, gradasi warna ceri dan tingkat sangrai | Dipakai oleh Bagian B, scene, renderer, dan HUD. |

`game/scenes/house_scene.py` memasang interior rumah dan menangani kasur (ganti hari), TV, serta pintu keluar. `game/scenes/outdoor_scene.py` memasang kebun, rumah, eksterior pabrik dan stand, lalu menghubungkan klik/interaksi ke aksi game; gerbang kiri/kanan di ujung dunia memindahkan pemain ke dimensi lain. `game/scenes/factory_scene.py` memasang conveyor, mesin, kemasan dan gudang. `game/scenes/festival_scene.py` memasang stan festival, panggung, dan pasar gelap, sedangkan `game/scenes/boss_scene.py` memasang altar ramalan, brazier rune, dan Sang Penguasa. Koordinat gerbang serta titik kembali dibagi lewat `game/scenes/gates.py`.

## Lokasi penggerak animasi

| Gerak/perubahan | Pengatur | Fungsi gambar yang menerima hasilnya |
| --- | --- | --- |
| Jalan, arah hadap, gerak naik-turun petani | `Scene.update` dan `Scene.sync_player` di `game/scenes/base.py` | `draw_farmer` lewat `Scene._draw_player` |
| Sorot objek terdekat yang berdenyut | `Scene._draw_highlight` di `game/scenes/base.py` | Digambar langsung dengan `art/objects/common.py` |
| Perpindahan scene dan update semua scene | `SceneManager.switch` / `SceneManager.update` | Scene aktif dirender; waktu animasi scene lain tetap diperbarui. |
| Belt, roller, posisi bahan, saringan, drum, kipas, panas dan pendinginan | `FactoryScene.notify_process` dan `FactoryScene.update_animations` | `_draw_item`, `_draw_sorting`, `_draw_processing`, `_draw_roasting`, `_draw_effects` meneruskan nilai ke `art/objects/`. |
| Tahap tumbuh dan kematangan ceri | `Game.advance_day` / `Game.ripeness` di `game/core/logic.py`; dibaca `OutdoorScene._draw_plot` | `draw_coffee_tree` |
| Gerbang berdenyut, lampu bergoyang, kerumunan, boss mengambang, segel dan rune berkedip | `FestivalScene` / `BossScene` memakai `self.time` dari `Scene.update` | `draw_*` di `art/objects/dimensions.py` |
| Status proses, jumlah kemasan, saldo, hari | `game/core/logic.py`, `game/core/state.py`, `game/core/session.py` | Scene pabrik dan HUD `game/hud/ui.py` |
| Fade saat tidur | `Session.fade_out` / `Session.tick` | Overlay gelap di `game/hud/renderer.py` |

Animasi mesin mulai ketika aksi proses di `FactoryScene.trigger` atau tombol HUD di `app.py` memanggil `FactoryScene.notify_process` (tombol HUD melewati `SceneManager.notify_process`). Setelah itu browser mengirim perintah `tick`; `app.py` menghitung `dt`, `SceneManager.update` memperbarui scene, dan `Renderer.render` membuat PNG baru. Rumus dan perubahan hasil permainan tetap berada di `game/core/logic.py` dan `game/core/formulas.py`; efek visual di pabrik memakai durasi animasi pada `FactoryScene.STEP_DURATION`.

Folder `docs/archive/bagian_c/` menyimpan modul/prototipe visual lama (`coffee_tree.py`, `leaf.py`, `soil.py`, `sacks.py`, dan lain-lain). Modul tersebut bukan jalur render game aktif. `tools/preview.py`, `tools/demo_farm.py`, dan gambar di `docs/images/` adalah pratinjau, bukan aset bitmap yang dibaca saat permainan berjalan.
