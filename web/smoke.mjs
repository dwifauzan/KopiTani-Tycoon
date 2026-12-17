// Uji asap bundel web di Pyodide (Node): wheel pycairo hasil build + pygame-ce
// memuat app.py, merender menu dan lima scene, lalu menulis PNG ke <out>.
// Pakai: node web/smoke.mjs <folder-bundel> <folder-out>
import { loadPyodide } from "pyodide";
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";

// Node keluar dengan kode 0 bila promise menggantung; anggap itu gagal.
let done = false;
process.on("exit", () => { if (!done) { console.error("smoke tidak selesai"); process.exitCode = 1; } });
// Cetak pesan saja (traceback Python), bukan dump sumber pyodide.asm.mjs.
process.on("unhandledRejection", err => { console.error(String(err?.message ?? err)); process.exit(1); });
process.on("uncaughtException", err => { console.error(String(err?.message ?? err)); process.exit(1); });

const [bundle, out] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const py = await loadPyodide();
const wheel = readdirSync(bundle).find(name => name.endsWith(".whl"));
// Jalur yang sama dengan index.html: loadPackage dengan lokasi wheel.
await py.loadPackage(["pygame-ce", resolve(bundle, wheel)]);
py.unpackArchive(new Uint8Array(readFileSync(`${bundle}/kopitani.zip`)), "zip",
                 { extractDir: "/home/pyodide/kopitani" });
const names = await py.runPythonAsync(`
import os, sys, time
os.chdir("/home/pyodide/kopitani")
sys.path.insert(0, os.getcwd())
import cairo
import app
from art.pixel import font
from game.hud import menu
assert app.WEB and font.WEB_TEXT, "deteksi emscripten gagal"
print("cairo", cairo.cairo_version_string(), "pycairo", cairo.version)

from game.core.data_loader import load_config, load_records
from game.core.logic import Game
from game.scenes.scene_manager import SceneManager
from game.core.session import Session
records = load_records("data/processed/regions.json")
config = load_config("data/processed/config.json")
game = Game(records, config, *sorted(records)[0])
manager = SceneManager(game, Session())
renderer = app.Renderer()
os.makedirs("/out", exist_ok=True)
frame = renderer.render_surface(game, manager, session=manager.session,
                                menu=(0, "", menu.main_items(False)))
frame.write_to_png("/out/menu.png")
for name in ("outdoor", "house", "factory", "festival", "boss"):
    manager.switch(name)
    manager.update(1 / 30, set())
    renderer.render_surface(game, manager)
    started = time.perf_counter()
    for _ in range(10):
        manager.update(1 / 30, set())
        frame = renderer.render_surface(game, manager)
    ms = (time.perf_counter() - started) * 100
    print(f"{name:9s} {ms:6.1f} ms/frame")
    frame.write_to_png(f"/out/{name}.png")
",".join(os.listdir("/out"))
`);
for (const name of names.split(",")) {
  writeFileSync(`${out}/${name}`, py.FS.readFile(`/out/${name}`));
}
console.log("smoke ok:", names);
done = true;
