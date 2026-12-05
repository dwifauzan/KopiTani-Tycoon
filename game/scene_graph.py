"""Scene Graph Bagian B.

Node menyimpan transformasi lokal (translate, rotate, scale), anak-anak dengan
Z-order, batas lokal untuk hit-test/debug, dan status animasi. Modul ini tidak
mengimpor ``game.logic`` dan tidak pernah menulis ke Game State.

[GRAFKOM] Hierarchical modeling: transformasi parent berlaku untuk seluruh
child, tetapi tidak bocor ke saudaranya karena setiap render memakai
``ctx.save()`` / ``ctx.restore()``.
"""
from __future__ import annotations

import math
from typing import Callable, Iterable, Iterator, Optional

import cairo

DrawFn = Callable[[cairo.Context], None]
ClipFn = Callable[[cairo.Context], None]
UpdateFn = Callable[[float], None]

Bounds = tuple[float, float, float, float]


def clone_matrix(matrix: cairo.Matrix) -> cairo.Matrix:
    """Salin Matrix karena pycairo tidak menyediakan ``copy()``."""
    return cairo.Matrix(matrix.xx, matrix.yx, matrix.xy,
                        matrix.yy, matrix.x0, matrix.y0)


def compose(parent: cairo.Matrix, local: cairo.Matrix) -> cairo.Matrix:
    """Gabungkan matriks parent lalu local (parent * local)."""
    # ``local.multiply(parent)`` menghasilkan parent * local pada pycairo.
    return local.multiply(parent)


def inverted(matrix: cairo.Matrix) -> cairo.Matrix:
    result = clone_matrix(matrix)
    result.invert()
    return result


class Node:
    """Satu simpul scene graph dengan transformasi lokal."""

    _sequence = 0

    def __init__(self, name: str = "node", *, kind: str = "static",
                 z: float = 0.0, tx: float = 0.0, ty: float = 0.0,
                 rotation: float = 0.0, sx: float = 1.0, sy: float = 1.0,
                 bounds: Optional[Bounds] = None,
                 draw_fn: Optional[DrawFn] = None,
                 clip: Optional[ClipFn] = None,
                 update_fn: Optional[UpdateFn] = None,
                 visible: bool = True,
                 interaction: Optional[str] = None,
                 label: str = "") -> None:
        Node._sequence += 1
        self._order = Node._sequence
        self.name = name
        self.kind = kind if kind in ("static", "animated") else "static"
        self.z = float(z)
        self.tx = float(tx)
        self.ty = float(ty)
        self.rotation = float(rotation)
        self.sx = float(sx)
        self.sy = float(sy)
        self.bounds = bounds
        self.clip = clip
        self.visible = visible
        self.interaction = interaction
        self.label = label
        self.parent: Optional[Node] = None
        self.children: list[Node] = []
        self.anim_state = "idle"
        self.opacity = 1.0
        self.meta: dict = {}
        self._draw_fn = draw_fn
        self._update_fn = update_fn

    # ------------------------------------------------------------ struktur
    def add(self, child: "Node") -> "Node":
        if child.parent is not None and child in child.parent.children:
            child.parent.children.remove(child)
        child.parent = self
        self.children.append(child)
        return child

    def add_many(self, *children: "Node") -> "Node":
        for child in children:
            self.add(child)
        return self

    def remove(self, child: "Node") -> None:
        if child in self.children:
            self.children.remove(child)
            child.parent = None

    def clear(self) -> None:
        for child in self.children:
            child.parent = None
        self.children.clear()

    def ancestors(self) -> Iterator["Node"]:
        node = self.parent
        while node is not None:
            yield node
            node = node.parent

    def walk(self) -> Iterator["Node"]:
        yield self
        for child in self.sorted_children():
            yield from child.walk()

    def sorted_children(self) -> list["Node"]:
        return sorted(self.children, key=lambda item: (item.z, item._order))

    def count(self) -> int:
        return sum(1 for _ in self.walk())

    # ---------------------------------------------------------- transformasi
    def local_matrix(self) -> cairo.Matrix:
        matrix = cairo.Matrix()
        matrix.translate(self.tx, self.ty)
        if self.rotation:
            matrix.rotate(self.rotation)
        matrix.scale(self.sx, self.sy)
        return matrix

    def world_matrix(self) -> cairo.Matrix:
        local = self.local_matrix()
        if self.parent is None:
            return local
        return compose(self.parent.world_matrix(), local)

    def world_position(self) -> tuple[float, float]:
        return self.world_matrix().transform_point(0.0, 0.0)

    def world_bounds(self) -> Optional[tuple[tuple[float, float], ...]]:
        if self.bounds is None:
            return None
        matrix = self.world_matrix()
        x0, y0, x1, y1 = self.bounds
        return tuple(matrix.transform_point(x, y) for x, y in
                     ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))

    def local_bounds(self) -> Optional[Bounds]:
        return self.bounds

    # --------------------------------------------------------------- render
    def draw_self(self, ctx: cairo.Context) -> None:
        if self._draw_fn is not None:
            self._draw_fn(ctx)

    def render(self, ctx: cairo.Context,
               view: Optional[tuple[float, float]] = None) -> None:
        """Gambar node + anak. ``view`` = rentang x world yang terlihat:
        anak dengan ``meta["span"]`` di luar rentang itu tidak digambar."""
        if not self.visible or self.opacity <= 0:
            return
        ctx.save()
        ctx.translate(self.tx, self.ty)
        if self.rotation:
            ctx.rotate(self.rotation)
        ctx.scale(self.sx, self.sy)
        if self.clip is not None:
            self.clip(ctx)
            ctx.clip()
        if self.opacity < 1.0:
            ctx.push_group()
        self.draw_self(ctx)
        for child in self.sorted_children():
            span = child.meta.get("span") if view else None
            if span and (span[1] < view[0] or span[0] > view[1]):
                continue  # [GRAFKOM] culling: di luar layar, lewati
            child.render(ctx)
        if self.opacity < 1.0:
            ctx.pop_group_to_source()
            ctx.paint_with_alpha(self.opacity)
        ctx.restore()

    # --------------------------------------------------------------- update
    def update(self, dt: float) -> None:
        if self._update_fn is not None:
            self._update_fn(dt)
        for child in self.children:
            child.update(dt)

    def set_anim(self, state: str) -> None:
        if state not in ("idle", "running", "done"):
            raise ValueError("status animasi harus idle/running/done")
        self.anim_state = state

    # ------------------------------------------------------------- hit-test
    def hit_test(self, x: float, y: float) -> Optional["Node"]:
        """Kembalikan node terdepan yang memuat titik world (x, y)."""
        if not self.visible:
            return None
        for child in reversed(self.sorted_children()):
            found = child.hit_test(x, y)
            if found is not None:
                return found
        if self.bounds is None:
            return None
        local = inverted(self.world_matrix()).transform_point(x, y)
        x0, y0, x1, y1 = self.bounds
        if x0 <= local[0] <= x1 and y0 <= local[1] <= y1:
            return self
        return None

    def hit_test_interactive(self, x: float, y: float) -> Optional["Node"]:
        """Node interaktif terdepan; node hiasan/pemain dilewati."""
        if not self.visible:
            return None
        for child in reversed(self.sorted_children()):
            found = child.hit_test_interactive(x, y)
            if found is not None:
                return found
        if self.bounds is None or not self.interaction:
            return None
        local = inverted(self.world_matrix()).transform_point(x, y)
        x0, y0, x1, y1 = self.bounds
        if x0 <= local[0] <= x1 and y0 <= local[1] <= y1:
            return self
        return None

    def contains_world(self, x: float, y: float) -> bool:
        return self.hit_test(x, y) is not None

    def distance_to_world(self, x: float, y: float) -> float:
        px, py = self.world_position()
        if self.bounds is not None:
            x0, y0, x1, y1 = self.bounds
            px += (x0 + x1) / 2.0
            py += (y0 + y1) / 2.0
        return math.hypot(px - x, py - y)


class GroupNode(Node):
    """Node tanpa gambar, hanya mengelompokkan child (mis. BackgroundGroup)."""

    def __init__(self, name: str, *, z: float = 0.0,
                 visible: bool = True) -> None:
        super().__init__(name, z=z, visible=visible)


def iter_nodes(root: Node) -> Iterable[Node]:
    return root.walk()
