"""Koordinat gerbang dimensi di kebun.

Dipakai oleh outdoor (gerbang masuk) dan scene dimensi (titik kembali) agar
posisi spawn selalu konsisten. Nilai diturunkan dari lebar dunia outdoor.
"""
from __future__ import annotations

WORLD_X = (-960.0, 1920.0)
WARP_Y = 474.0
WEST_GATE_X = WORLD_X[0] + 42.0      # gerbang festival, ujung kiri
EAST_GATE_X = WORLD_X[1] - 42.0      # gerbang boss, ujung kanan
WEST_RETURN = (WEST_GATE_X + 50.0, WARP_Y)
EAST_RETURN = (EAST_GATE_X - 50.0, WARP_Y)
