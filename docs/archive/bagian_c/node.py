"""Node scene graph.

CATATAN TIM: file ini hanya implementasi MINIMAL dan **referensi** untuk modul
Bagian C. Implementasi resmi ada di ``game/scene_graph.py`` (parent, z-order,
hit-test, status animasi). Jangan memakai kelas ini untuk scene Bagian B.
"""
from __future__ import annotations

from typing import Callable, Optional

import cairo


class Node:
    """Satu simpul scene graph dengan transformasi LOKAL."""

    def __init__(self, name: str = "node") -> None:
        self.name = name
        self.tx = 0.0
        self.ty = 0.0
        self.rotation = 0.0  # radian
        self.sx = 1.0
        self.sy = 1.0
        self.children: list[Node] = []
        self.visible = True
        self.clip: Optional[Callable[[cairo.Context], None]] = None

    def add(self, child: "Node") -> "Node":
        self.children.append(child)
        return child

    def draw_self(self, ctx: cairo.Context) -> None:
        """Override di subclass."""

    def render(self, ctx: cairo.Context) -> None:
        if not self.visible:
            return
        ctx.save()
        ctx.translate(self.tx, self.ty)
        ctx.rotate(self.rotation)
        ctx.scale(self.sx, self.sy)
        if self.clip:
            self.clip(ctx)
            ctx.clip()
        self.draw_self(ctx)
        for c in self.children:
            c.render(ctx)
        ctx.restore()
