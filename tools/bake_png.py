"""Bake aset besar (bangunan, ruang, perabot, badan mesin) ke assets/png/.

Sekali jalan menghasilkan PNG dari sumber pixel art prosedural; sesudahnya
game memuat PNG dan berkas itu boleh diedit manual (Aseprite, dll).
PNG yang sudah ada tidak ditimpa kecuali memakai --force.

    python tools/bake_png.py [--force] [nama ...]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cairo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from art.objects import environment as E  # noqa: E402
from art.objects.processing_station import _processing_body  # noqa: E402
from art.objects.roasting_machine import _roasting_body  # noqa: E402
from art.objects.sorting_machine import _sorting_body  # noqa: E402
from art.farm import _garden_fence_art, _house_art, _kiosk_art  # noqa: E402
from art.pixel import P, font  # noqa: E402
from art.pixel.image import ROOT  # noqa: E402

PAD = 160  # ruang di kiri/atas titik acuan untuk outline & papan nama

# nama -> (fungsi gambar di titik acuan 0,0, ukuran penuh tanpa crop | None)
ASSETS = {
    "house": (_house_art, None),
    "kiosk": (_kiosk_art, None),
    "garden_fence": (_garden_fence_art, None),
    "factory_exterior": (E._factory_exterior_art, None),
    "house_room": (E._house_room, (960, 540)),
    "factory_room": (E._factory_room, (960, 540)),
    "bed": (lambda c: E._bed_sprite().draw(c, -P, -P), None),
    "tv": (lambda c: E._tv_sprite().draw(c, -P, -P), None),
    "table_set": (lambda c: E._table_sprite().draw(c, -P, -P), None),
    "door": (lambda c: E._door_art(c, 0, 0, 36, 60), None),
    "receiving_crate": (E._receiving_body, None),
    "packaging_table": (E._packaging_table_body, None),
    "storage_rack": (E._storage_rack_body, None),
    "sorting_machine": (_sorting_body, None),
    "processing_station": (_processing_body, None),
    "roasting_machine": (_roasting_body, None),
}


def _crop(surface: cairo.ImageSurface) -> tuple[int, int, int, int]:
    """Kotak piksel ber-alfa > 0: (x, y, w, h)."""
    w, h, stride = surface.get_width(), surface.get_height(), surface.get_stride()
    data = surface.get_data()
    xs, ys = [], []
    for y in range(h):
        row = data[y * stride:y * stride + w * 4]
        alpha = row[3::4]
        if any(alpha):
            ys.append(y)
            xs.append(next(i for i, a in enumerate(alpha) if a))
            xs.append(w - 1 - next(i for i, a in enumerate(reversed(alpha)) if a))
    if not ys:
        raise ValueError("aset kosong")
    return min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1


def bake(name: str) -> tuple[cairo.ImageSurface, list[int], list[list]]:
    """PNG tanpa teks + offset + label teks (digambar tajam saat runtime)."""
    draw, full = ASSETS[name]
    pad = 0 if full else PAD
    width, height = full or (800, 560)
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width // P, height // P)
    ctx = cairo.Context(surface)
    ctx.scale(1.0 / P, 1.0 / P)
    ctx.set_antialias(cairo.ANTIALIAS_NONE)
    ctx.translate(pad, pad)
    font.defer()
    draw(ctx)
    texts = font.collect()
    surface.flush()
    if full:
        return surface, [0, 0], _labels(texts, 0, 0)
    x, y, w, h = _crop(surface)
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    octx = cairo.Context(out)
    octx.set_source_surface(surface, -x, -y)
    octx.paint()
    return out, [x * P - pad, y * P - pad], _labels(texts, x, y)


def _labels(texts: list[tuple], x: int, y: int) -> list[list]:
    """Teks yang dicatat -> [px, py, teks, rgb, ukuran px, align, ...] relatif
    ke pojok PNG (1 unit = 1 piksel PNG)."""
    return [[round(dx - x, 2), round(dy - y, 2), value, list(color), size,
             align, list(shadow) if shadow else None, alpha, bold, family]
            for (dx, dy, value, color, size, align, shadow, alpha, bold,
                 family) in texts]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("names", nargs="*", help="aset (default: semua)")
    parser.add_argument("--force", action="store_true",
                        help="timpa PNG yang sudah ada")
    args = parser.parse_args(argv)
    unknown = set(args.names) - set(ASSETS)
    if unknown:
        parser.error(f"aset tidak dikenal: {', '.join(sorted(unknown))}")
    ROOT.mkdir(parents=True, exist_ok=True)
    manifest_path = ROOT / "manifest.json"
    manifest = (json.loads(manifest_path.read_text())
                if manifest_path.exists() else {})
    labels_path = ROOT / "labels.json"
    labels = (json.loads(labels_path.read_text())
              if labels_path.exists() else {})
    for name in args.names or ASSETS:
        path = ROOT / f"{name}.png"
        if path.exists() and not args.force:
            print(f"lewati {path.name} (sudah ada; pakai --force)")
            continue
        surface, offset, texts = bake(name)
        surface.write_to_png(str(path))
        manifest[name] = offset
        if texts:
            labels[name] = texts
        else:
            labels.pop(name, None)
        print(f"tulis {path.name} {surface.get_width()}x"
              f"{surface.get_height()} offset {offset}")
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True)
                             + "\n")
    labels_path.write_text(json.dumps(labels, indent=1, sort_keys=True)
                           + "\n")


if __name__ == "__main__":
    main()
