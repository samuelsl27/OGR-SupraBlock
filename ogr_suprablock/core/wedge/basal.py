# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The wedge of two joints and a basal joint (spec 004, RF-6, RF-7; plan, «Junta basal por búsqueda en
una variable»).

No source defines the maximum wedge with a basal joint (decision 5 of the spec): it is the largest block
bounded by the three joints, each moved parallel to itself, the slope face and the upper face that fits
in the slope: no vertex deeper than H under the crest (measured vertically, at the same place along the
crest), none farther than the bench width behind the crest, and an extent along the crest no larger
than the length. With the tetrahedral wedge it coincides when the basal joint is no face of it; and it
explains why the help of the program of reference demands a length and a bench width with a basal joint
(«otherwise the wedges grow without limit»).

The three joints meet at a vertex A. Moving A along the crest moves the wedge without changing it, and
moving it away from a point O of the crest scales it about O (the slope face and the upper face go
through O): the wedge depends only on the angle θ of A in the plane perpendicular to the crest.

**Every wedge of the pair** (review R03-03). Each code of the three joints (Goodman and Shi 1985) that is finite and
removable towards the free faces (``removability`` of OGR-CoreBlock 004, which does not depend on A; «unless the joint
planes are parallel, one of the two blocks is eliminated», the theory manual of pentahedral wedges, §1) gives a wedge,
the largest of that code: the largest of all is not always that of the least factor of safety. Two codes that differ
in a joint that is no face of their wedges give the same one, which is given once.

**The largest of a code** (review R03-02) is found, not sampled: the peak may be narrower than any grid. Between two
angles at which four planes meet in a point, the wedge keeps its faces and its vertices; along the chord between two
such positions of A its volume is a cubic and each of its three measures (depth under the crest, distance behind it,
extent along it) is the largest of several linear functions. The largest size that fits is the least of H / depth,
B / rear and L / extent, so the volume that fits has one maximum in each of these stretches (the cube root of the volume
is concave and the measures are convex: the Brunn–Minkowski inequality), which :func:`_zoom` closes in on. A socket
wedge (one whose slope face and upper face do not meet in it: it does not reach the crest) counts only when the socket
wedges are included; otherwise the largest wedge that reaches the crest is taken (RF-7, decision 6).

**The tension crack** (review R01-21), placed as the theory manual of the basal joint wedge types of the program of
reference does (§2; its help sends there): from the point P_b where the basal joint and joint 1 meet on the slope
face, up the face along its line of greatest slope to the crest (C), and from C the distance of the crack
perpendicular to the crest, back over the upper face (Q). The crack keeps the side of P_b. Its distance does not grow
with the wedge, so the wedge is no longer a homothety of A: A is searched in its whole plane, cut into the convex cells
in which the wedge keeps its faces, fits and its crack does not cross its slope face (review R01-34, RF-4: such a crack
forms no block; with it, the program of reference stops at the same wedge). In each the volume is a cubic of the two
coordinates of A, whose largest value is at a point without slope or on an edge. A wedge
that its crack does not reach is given without it and says so (R01-34, RF-1, RF-2), unless a larger one of the same code
fits once its crack has cut it: as in the wedges of two joints, the crack cuts before the limits (R02-29). A crack
of less area than the minimum, with that box ticked, is ignored: the wedge is the one without crack.

Units: lengths and coordinates in m; angles in radians inside, none outside; normals without unit.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import replace

import numpy as np
from ogr_coreblock.geometry import BlockLayout, block, removability

from ogr_suprablock.core.messages import Said, say
from ogr_suprablock.core.slope.geometry import SlopeGeometry
from ogr_suprablock.core.slope.model import Slope
from ogr_suprablock.core.wedge.geometry import (BASAL, CRACK, FACE, JOINT_1, JOINT_2, KINDS, UPPER, WedgeShape,
                                                centring, upward)

ROLES = (JOINT_1, JOINT_2, BASAL, FACE, UPPER)
LAYOUT = BlockLayout(tuple(KINDS[r] for r in ROLES))
#: the half-spaces of a wedge cut by the tension crack (review R01-21)
CRACK_ROLES = ROLES + (CRACK,)
CRACK_LAYOUT = BlockLayout(tuple(KINDS[r] for r in CRACK_ROLES))
#: how the best point of a stretch is refined: ZOOM_ROUNDS grids of ZOOM_SAMPLES points, each over the two steps around the
#: best of the one before (the step shrinks by 16 each time: 16⁻⁸ ≈ 2e-10 of the stretch at the end)
ZOOM_SAMPLES = 33
ZOOM_ROUNDS = 8
#: the positions along a stretch where the volume is measured: it is a cubic there, and four values give it
NODES = np.array([0.1, 0.35, 0.65, 0.9])
#: how many times each of the four mixed volumes of the wedges of the two ends of a stretch enters that cubic
_TIMES = np.array([1.0, 3.0, 3.0, 1.0])
#: how far A may be from the crest with a tension crack, in sizes of the slope (two joints almost parallel meet far away)
REACH = 1e4
#: how far inside its stretch or its cell the best point is taken (a fraction of it): on the very end four planes meet at a
#: point, and whether an edge is there is a matter of rounding
_INSIDE = 1e-7
#: the steps inside its cell (fractions of it) at which the wedge with a crack is tried, the largest that is a block kept
_STEPS = (1e-12, 1e-10, 1e-9, 1e-8, 1e-7, 1e-6, 1e-5, 1e-4)
#: the positions where the volume of a cell is measured, a cubic in all of it, are drawn in from its edges to this fraction
_WELL_INSIDE = 0.8
#: a measure under this (m) does not limit; an edge under this fraction of the size is no edge
_TINY = 1e-9
#: directions closer than this to one another have no point (or line) in common
_PARALLEL = 1e-12
#: two codes whose wedges have the same faces, each in the same place to this fraction of their size, give the same wedge
#: (R03-03, RF-4); a joint with less area than this fraction of its largest face is no face of it
_SAME = 1e-6
_NO_FACE = 1e-9


def limits_problem(slope: Slope) -> str | None:
    """Why no wedge with a basal joint can be made on ``slope``: the code of the message, or None."""

    if slope.face.use_default_length or slope.upper_face.use_default_bench_width:
        return "wedge.basal_needs_limits"
    return None  # review R01-21: the tension crack is taken («wedge.basal_with_crack» stays for saved results)


class _Frame:
    """The frame of the slope: the origin O on the crest, the crest c, the back direction and a second
    axis of the plane perpendicular to the crest; the normals of the faces and the limits."""

    def __init__(self, slope: Slope, geometry: SlopeGeometry):
        self.origin = np.asarray(slope.origin, dtype=float)
        self.crest = np.asarray(geometry.crest, dtype=float)
        self.back = np.asarray(geometry.back_vector, dtype=float)
        side = np.cross(self.crest, self.back)
        self.side = side / np.linalg.norm(side)
        self.face = np.asarray(geometry.face_normal, dtype=float)
        self.upper = np.asarray(geometry.upper_normal, dtype=float)
        self.height = slope.face.height
        self.bench = slope.upper_face.bench_width
        self.length = slope.face.length
        self.size = max(self.height, self.bench, self.length)

    def at(self, p) -> np.ndarray:
        """The point of the plane perpendicular to the crest at ``p`` (…, 2): so far back and so far along :attr:`side`."""

        p = np.asarray(p, dtype=float)
        return self.origin + p[..., :1] * self.back + p[..., 1:] * self.side

    def measures(self, points: np.ndarray) -> tuple[float, float, float]:
        """Depth under the crest, distance behind it and extent along it of a wedge's vertices."""

        along = (points - self.origin) @ self.crest
        depth = float(np.max(along * self.crest[2] - (points[:, 2] - self.origin[2])))
        rear = float(np.max((points - self.origin) @ self.back))
        return depth, rear, float(along.max() - along.min())

    def fit(self, points: np.ndarray) -> tuple[float, str, float]:
        """The largest factor that fits the wedge in the slope, the limit that gives it, and its depth."""

        depth, rear, extent = self.measures(points)
        ratios = [(self.height / depth if depth > _TINY else math.inf, "height"),
                  (self.bench / rear if rear > _TINY else math.inf, "bench_width"),
                  (self.length / extent if extent > _TINY else math.inf, "length")]
        factor, governs = min(ratios)
        return factor, governs, depth


def _half_spaces(frame: _Frame, signs: np.ndarray, joints: np.ndarray, apex: np.ndarray):
    """The half-spaces (N, 5, 3) and (N, 5) of the wedges of ``signs`` (N, 3) with apex ``apex`` (N, 3)."""

    n = len(apex)
    normals = np.empty((n, 5, 3))
    normals[:, :3] = signs[:, :, None] * joints[None]
    normals[:, 3], normals[:, 4] = frame.face, frame.upper
    ds = np.empty((n, 5))
    ds[:, :3] = np.einsum("nkd,nd->nk", normals[:, :3], apex)
    ds[:, 3], ds[:, 4] = frame.face @ frame.origin, frame.upper @ frame.origin
    return normals, ds


class _Crack:
    """The tension crack of the basal wedges of one pair and one basal orientation (review R01-21; the theory manual of
    basal joint wedge types of the program of reference, §2): its plane for each position of A."""

    def __init__(self, frame: _Frame, n1: np.ndarray, nb: np.ndarray, normal: np.ndarray, distance: float):
        self.frame, self.n1, self.nb = frame, n1, nb
        matrix = np.array([n1, nb, frame.face])
        scale = float(np.prod(np.linalg.norm(matrix, axis=1)))
        vertical = np.array([0.0, 0.0, 1.0])
        up = vertical - (vertical @ frame.face) * frame.face  # the line of greatest slope of the face, upwards
        back = np.cross(frame.crest, frame.upper)  # on the upper face, perpendicular to the crest
        self.valid = (abs(np.linalg.det(matrix)) > _TINY * scale and np.linalg.norm(up) > _TINY
                      and abs(frame.upper @ up) > _TINY * np.linalg.norm(up))
        if not self.valid:
            return
        self.inverse = np.linalg.inv(matrix)
        self.up = up / np.linalg.norm(up)
        back = back / np.linalg.norm(back)
        self.back = back if back @ frame.back > 0.0 else -back
        self.normal = np.asarray(normal, dtype=float)
        self.distance = float(distance)

    def _front(self, apex: np.ndarray) -> np.ndarray:
        """P_b, where joint 1 and the basal joint meet the slope face, for the vertices ``apex`` (…, 3) of the joints."""

        f = self.frame
        return np.stack([apex @ self.n1, apex @ self.nb, np.full(apex.shape[:-1], f.face @ f.origin)], axis=-1) @ self.inverse.T

    def point(self, apex: np.ndarray) -> np.ndarray:
        """Q, the point of the crack: from P_b up the face to the crest, and the distance back over the upper face."""

        f = self.frame
        pb = self._front(apex)
        t = (f.upper @ f.origin - pb @ f.upper) / (f.upper @ self.up)
        return pb + t[..., None] * self.up + self.distance * self.back

    def side(self, apex: np.ndarray) -> np.ndarray:
        """How far P_b is from the crack along its normal; linear in the position of A."""

        return (self._front(apex) - self.point(apex)) @ self.normal

    def kept(self, apex: np.ndarray) -> np.ndarray:
        """The sign (N,) that makes the normal of the crack outward from the part of P_b; with P_b on the crack, from the
        part in front of the slope (the normal backwards)."""

        side = self.side(apex)
        return np.where(np.abs(side) > _TINY * self.frame.size, -np.sign(side),
                        np.sign(self.normal @ self.frame.back) or 1.0)

    def planes(self, apex: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The outward normals (N, 3) and terms (N,) of the crack for the vertices ``apex`` (N, 3) of the joints."""

        normals = self.kept(apex)[:, None] * self.normal[None]
        return normals, np.einsum("nd,nd->n", normals, self.point(apex))


def _cracked(frame: _Frame, crack: _Crack, signs: np.ndarray, joints: np.ndarray, apex: np.ndarray, sockets: bool,
             fitting: bool = True):
    """For each vertex of the joints ``apex`` and signs (N rows): whether the wedge cut by the crack is admissible (it is a
    block, the crack does not cross its slope face and, with ``fitting``, it fits in the slope; a socket only with
    ``sockets``), its volume and the block result."""

    normals, ds = _half_spaces(frame, signs, joints, apex)
    crack_normals, crack_ds = crack.planes(apex)
    normals = np.concatenate([normals, crack_normals[:, None]], axis=1)
    ds = np.concatenate([ds, crack_ds[:, None]], axis=1)
    result = block(normals, ds, CRACK_LAYOUT)
    points = result.vertices.reshape(len(apex), -1, 3)
    finite = np.isfinite(points).all(axis=2)
    relative = np.where(finite[..., None], points - frame.origin, np.nan)
    along = relative @ frame.crest
    with np.errstate(all="ignore"):
        depth = np.nanmax(along * frame.crest[2] - relative[..., 2], axis=1, initial=-np.inf)
        rear = np.nanmax(relative @ frame.back, axis=1, initial=-np.inf)
        extent = np.nanmax(along, axis=1, initial=-np.inf) - np.nanmin(along, axis=1, initial=np.inf)
        span = np.nanmax(np.nanmax(relative, axis=1, initial=-np.inf) - np.nanmin(relative, axis=1, initial=np.inf),
                         axis=1, initial=0.0)
    face, upper, cut = CRACK_ROLES.index(FACE), CRACK_ROLES.index(UPPER), CRACK_ROLES.index(CRACK)
    tolerance = 1e-9  # the limit reached, to rounding
    fits = ((depth <= frame.height * (1.0 + tolerance)) & (rear <= frame.bench * (1.0 + tolerance))
            & (extent <= frame.length * (1.0 + tolerance)))
    crosses = result.edge_length[:, cut, face] > _TINY * np.maximum(span, 1.0)  # review R01-34, RF-4
    socket = result.edge_length[:, face, upper] <= _TINY * np.maximum(span, 1.0)
    admissible = result.valid & (result.volume > 0.0) & (fits | (not fitting)) & ~crosses & (sockets | ~socket)
    return admissible, np.where(admissible, result.volume, 0.0), result


def _triples(normals: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The triples of planes (T, 3) of ``normals`` (m, 3) that meet at a point, and the inverses (T, 3, 3) that give it from
    their terms."""

    found = np.array(list(itertools.combinations(range(len(normals)), 3)))
    matrices = normals[found]
    scale = np.prod(np.linalg.norm(matrices, axis=2), axis=1)
    found, matrices = (x[np.abs(np.linalg.det(matrices)) > _PARALLEL * scale] for x in (found, matrices))
    return found, np.linalg.inv(matrices)


def _corners(normals: np.ndarray, terms: np.ndarray, at: np.ndarray) -> np.ndarray:
    """The vertices of a block as affine functions of the position of A: (V, 3, k) from the ``terms`` (m, k) of its planes
    (k coefficients each); those of the block at the position ``at`` (k,), which are the same while its shape does not
    change."""

    triples, inverses = _triples(normals)
    points = np.einsum("tij,tjk->tik", inverses, terms[triples])
    here = points @ at
    d = terms @ at
    size = max(float(np.abs(d).max()), _TINY)
    return points[(here @ normals.T <= d + _TINY * size).all(axis=1)]


def _zoom(low: np.ndarray, high: np.ndarray, value) -> tuple[np.ndarray, np.ndarray]:
    """Where ``value`` (positions (K, S) → values (K, S)), which has one maximum in each [low, high] (K,), is the largest, and
    how much it is there."""

    rows = np.arange(len(low))
    start, end = np.array(low, dtype=float), np.array(high, dtype=float)
    grid = np.linspace(0.0, 1.0, ZOOM_SAMPLES)
    for _ in range(ZOOM_ROUNDS):
        x = start[:, None] + (end - start)[:, None] * grid
        found = value(x)
        k = np.argmax(found, axis=1)
        start, end = x[rows, np.maximum(k - 1, 0)], x[rows, np.minimum(k + 1, ZOOM_SAMPLES - 1)]
    return x[rows, k], found[rows, k]


# ------------------------------------------------------------ with a tension crack


def _split(polygon: np.ndarray, side: np.ndarray, keep: int) -> np.ndarray | None:
    """The part of a convex ``polygon`` (k, 2) where ``side``, a value at each vertex linear between them, has the sign
    ``keep``; None when nothing is left."""

    side = side * keep
    if (side >= 0.0).all():
        return polygon
    if (side <= 0.0).all():
        return None
    out = []
    for i in range(len(polygon)):
        j = (i + 1) % len(polygon)
        if side[i] >= 0.0:
            out.append(polygon[i])
        if (side[i] > 0.0) != (side[j] > 0.0) and side[i] != side[j] and side[i] != 0.0 and side[j] != 0.0:
            out.append(polygon[i] + side[i] / (side[i] - side[j]) * (polygon[j] - polygon[i]))
    return np.array(out) if len(out) >= 3 else None


def _area(polygon: np.ndarray) -> float:
    x, y = (polygon - polygon[0]).T
    return 0.5 * abs(float(x @ np.roll(y, -1) - y @ np.roll(x, -1)))


def _affine(function) -> np.ndarray:
    """The coefficients (…, 3) — by x, by y and the constant — of an affine function of the position (x, y) of A."""

    zero, x, y = (np.asarray(function(np.array(p)), dtype=float) for p in ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0)))
    return np.stack([x - zero, y - zero, zero], axis=-1)


def _crack_cells(frame: _Frame, crack: _Crack, joints: np.ndarray) -> list[np.ndarray]:
    """The convex cells of the plane of A in each of which the shape of the block is the same for every code: those of the
    lines where four of the six planes meet at a point, and the line where the crack changes the side it keeps."""

    normals = np.vstack([joints, frame.face, frame.upper, crack.normal])
    fours = np.array(list(itertools.combinations(range(6), 4)))

    def values(p):
        apex = frame.at(p)
        term = float(crack.normal @ (crack.point(apex) - frame.origin))
        d = np.concatenate([joints @ (apex - frame.origin), [0.0, 0.0, term]])
        rows = np.concatenate([normals, d[:, None] / frame.size], axis=1)
        return np.append(np.linalg.det(rows[fours]), crack.side(apex) / frame.size)

    lines = _affine(values) * np.array([frame.size, frame.size, 1.0])  # in sizes of the slope
    lines = lines[np.linalg.norm(lines[:, :2], axis=1) > _PARALLEL]
    lines = lines / np.linalg.norm(lines[:, :2], axis=1)[:, None]
    cells = [REACH * np.array([(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)])]
    for line in lines:
        cut = []
        for cell in cells:
            side = cell @ line[:2] + line[2]
            side = np.where(np.abs(side) <= 1e-12 * (1.0 + np.abs(cell).max(axis=1)), 0.0, side)
            if (side >= 0.0).all() or (side <= 0.0).all():
                cut.append(cell)
                continue
            cut += [part for part in (_split(cell, side, 1), _split(cell, side, -1)) if part is not None]
        cells = cut
    return [cell * frame.size for cell in cells]


def _within(frame: _Frame, cell: np.ndarray, corners: np.ndarray) -> np.ndarray | None:
    """The part of ``cell`` where the block of vertices ``corners`` (V, 3, 3; affine functions of the position of A) fits in
    the slope, or None."""

    along = np.einsum("vik,i->vk", corners, frame.crest)
    depth = (along * frame.crest[2] - corners[:, 2]) / frame.height
    rear = np.einsum("vik,i->vk", corners, frame.back) / frame.bench
    extent = (along[:, None] - along[None]).reshape(-1, 3) / frame.length
    limits = np.concatenate([depth, rear, extent])
    for _ in range(len(limits)):
        room = 1.0 - (cell @ limits[:, :2].T + limits[:, 2])  # (vertices of the cell, limits)
        worst = int(np.argmin(room.min(axis=0)))
        if room[:, worst].min() >= -1e-12:
            return cell
        cell = _split(cell, room[:, worst], 1)
        if cell is None:
            return None
        limits = np.delete(limits, worst, axis=0)
    return cell


#: the ten points of a triangle (barycentric coordinates) that give a cubic of two variables, and the powers of the last
#: two coordinates in it
_LATTICE = np.array([(i, j, 3 - i - j) for i in range(4) for j in range(4 - i)]) / 3.0
_POWERS = np.array([(i, j) for i in range(4) for j in range(4 - i)])
_CUBIC = np.linalg.inv(_LATTICE[:, 1, None] ** _POWERS[:, 0] * _LATTICE[:, 2, None] ** _POWERS[:, 1])


def _triangle(polygon: np.ndarray) -> np.ndarray:
    """The largest triangle on the vertices of a convex ``polygon``."""

    found = np.array(list(itertools.combinations(range(len(polygon)), 3)))
    a, b, c = (polygon[found[:, i]] for i in range(3))
    area = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]))
    return polygon[found[int(np.argmax(area))]]


def _best_of_cubic(cubic: np.ndarray, polygon: np.ndarray) -> tuple[np.ndarray, float]:
    """Where a volume, a cubic of the position (its coefficients by :data:`_POWERS`) whose cube root is concave, is the
    largest in a convex ``polygon`` (k, 2): the largest along y at each x has a closed form (the roots of a parabola), and
    it has one maximum along x."""

    following = np.roll(polygon, -1, axis=0)
    span = following[:, 0] - polygon[:, 0]
    edges = np.abs(span) > 1e-14
    x0, y0 = polygon[edges, 0], polygon[edges, 1]
    slope = (following[edges, 1] - y0) / span[edges]
    left, right = np.minimum(x0, following[edges, 0]), np.maximum(x0, following[edges, 0])
    bottom, top = np.minimum(y0, following[edges, 1]), np.maximum(y0, following[edges, 1])  # of an edge almost upright

    def along(x):
        y = np.where((x[:, None] >= left - 1e-12) & (x[:, None] <= right + 1e-12),
                     np.clip(y0 + slope * (x[:, None] - x0), bottom, top), np.nan)
        low, high = np.nanmin(y, axis=1), np.nanmax(y, axis=1)
        c = np.zeros((4, len(x)))  # the cubic along y, by the power of y
        for (i, j), value in zip(_POWERS, cubic):
            c[j] += value * x ** i
        with np.errstate(all="ignore"):
            root = np.sqrt(np.maximum(c[2] ** 2 - 3.0 * c[3] * c[1], 0.0))
            q = -(c[2] + np.where(c[2] >= 0.0, root, -root))
            tops = np.array([low, high, q / (3.0 * c[3]), c[1] / q])
        tops = np.clip(np.where(np.isfinite(tops), tops, low), low, high)
        found = ((c[3] * tops + c[2]) * tops + c[1]) * tops + c[0]
        k = np.argmax(found, axis=0)
        rows = np.arange(len(x))
        return found[k, rows], tops[k, rows]

    x, value = _zoom(polygon[:, 0].min()[None], polygon[:, 0].max()[None], lambda x: along(x[0])[0][None])
    return np.array([x[0], along(x)[1][0]]), float(value[0])


def _with_crack(frame: _Frame, crack: _Crack, joints: np.ndarray, codes, signs_of, sockets: bool) -> dict:
    """The largest admissible wedge cut by the crack of each code (R03-02, RF-2): code → the vertex of its joints; without
    those that have none."""

    cells = _crack_cells(frame, crack, joints) if len(codes) else []
    if not cells:
        return {}
    centres = np.array([cell.mean(axis=0) for cell in cells])
    signs = np.repeat(np.array([signs_of[int(c)] for c in codes]), len(cells), axis=0)
    admissible, _, _ = _cracked(frame, crack, signs, joints, frame.at(np.tile(centres, (len(codes), 1))), sockets,
                                fitting=False)
    tried = []  # (code, the part of its cell where it fits, its largest triangle)
    for row in np.flatnonzero(admissible):
        code, cell, centre = int(codes[row // len(cells)]), cells[row % len(cells)], centres[row % len(cells)]
        kept = float(crack.kept(frame.at(centre)[None])[0])
        normals = np.vstack([signs_of[code][:, None] * joints, frame.face, frame.upper, kept * crack.normal])

        def terms(p):
            apex = frame.at(p)
            return np.concatenate([normals[:3] @ (apex - frame.origin), [0.0, 0.0],
                                   [normals[5] @ (crack.point(apex) - frame.origin)]])

        part = _within(frame, cell, _corners(normals, _affine(terms), np.append(centre, 1.0)))
        # one of no width is the edge of its neighbours
        if part is not None and _area(part) > max(1e-18 * frame.size ** 2, 1e-12 * float(np.ptp(part, axis=0).max()) ** 2):
            tried.append((code, part, _triangle(part)))
    if not tried:
        return {}
    points = np.concatenate([_LATTICE @ triangle for _, _, triangle in tried])
    # well inside the cell: near its edges, where the block changes, rounding may leave no block
    middle = np.repeat([part.mean(axis=0) for _, part, _ in tried], len(_LATTICE), axis=0)
    points = middle + _WELL_INSIDE * (points - middle)
    signs = np.repeat([signs_of[code] for code, _, _ in tried], len(_LATTICE), axis=0)
    _, _, found = _cracked(frame, crack, signs, joints, frame.at(points), sockets, fitting=False)
    volumes = np.where(found.valid, found.volume, 0.0).reshape(len(tried), -1)
    of, points = [], []
    for (code, part, triangle), values in zip(tried, volumes):
        # in the coordinates of the triangle the lattice was taken in: well scaled whatever the cell
        centre = part.mean(axis=0)
        inner = centre + _WELL_INSIDE * (triangle - centre)
        to_plane = np.array([inner[1] - inner[0], inner[2] - inner[0]])
        local = np.linalg.solve(to_plane.T, (part - inner[0]).T).T
        at, volume = _best_of_cubic(_CUBIC @ values, local)
        if volume > 0.0:
            where = inner[0] + at @ to_plane
            of += [code] * len(_STEPS)
            points += [where + step * (centre - where) for step in _STEPS]
    if not of:
        return {}
    # the largest of its own blocks: at the edge of its cell, or the least step inside it that rounding lets be a block
    apex = frame.at(np.array(points))
    admissible, volume, _ = _cracked(frame, crack, np.array([signs_of[code] for code in of]), joints, apex, sockets)
    found = {}
    for code in dict.fromkeys(of):
        volumes = np.where(np.array(of) == code, volume, 0.0)
        best = int(np.argmax(volumes))
        if volumes[best] > 0.0:
            found[code] = apex[best]
    return found


def _crack_shape(frame: _Frame, crack: _Crack, joints: np.ndarray, code: int, signs: np.ndarray, apex: np.ndarray,
                 sockets: bool, minimum: float | None) -> WedgeShape | None:
    """The wedge of the search with a crack, centred on the origin along the crest: with the crack, or without it when
    the crack does not reach it (``crack_outside``); None when its crack has less area than ``minimum``."""

    _, _, result = _cracked(frame, crack, signs[None], joints, apex[None], sockets)
    normals, ds = _half_spaces(frame, signs[None], joints, apex[None])
    crack_normals, crack_ds = crack.planes(apex[None])
    points = _points(result)
    span = max(float(np.ptp(points, axis=0).max()), 1.0)
    area = float(result.face_area[0, CRACK_ROLES.index(CRACK)])
    # review R01-34, RF-1: it does not reach the wedge, which is closed without it (a crack of no area that closes an
    # unbounded block only touches it at a point, to rounding: it stays)
    outside = area <= _TINY * span ** 2 and bool(block(normals, ds, LAYOUT).valid[0])
    if not outside and minimum is not None and area < minimum:
        return None  # the help of the program of reference: «compute as if Tension Crack is not selected»
    if outside:
        normals, ds, roles = normals[0], ds[0], ROLES
    else:
        normals = np.vstack([normals[0], crack_normals[0]])
        ds, roles = np.append(ds[0], crack_ds[0]), CRACK_ROLES
    depth, rear, extent = frame.measures(points)
    ratios = {"height": depth / frame.height, "bench_width": rear / frame.bench, "length": extent / frame.length}
    governs = max(ratios, key=ratios.get)
    if ratios[governs] < 1.0 - 1e-6:
        governs = CRACK  # no limit is reached: the crack stops the wedge where it would cross its slope face
    face, upper = CRACK_ROLES.index(FACE), CRACK_ROLES.index(UPPER)
    socket = bool(result.edge_length[0, face, upper] <= _TINY * span)
    ds = ds + normals @ centring(points, frame.origin, frame.face, frame.upper, frame.crest, frame.origin)
    return WedgeShape(normals, ds, roles, code, 1.0, governs, depth, crack=not outside, socket=socket,
                      crack_outside=outside, codes=(code,))


def basal_wedges(slope: Slope, geometry: SlopeGeometry, first: int, second: int, row: int, n1: np.ndarray,
                 n2: np.ndarray, nb: np.ndarray, sockets: bool) -> list[WedgeShape] | Said:
    """The wedges of joints ``first`` and ``second`` (upward unit normals ``n1``, ``n2``) with the orientation ``row`` of
    the basal joint set (``nb``): the largest of each removable code, in the order of the codes, each wedge once (R03-03,
    RF-1, RF-4; its ``codes`` are those that give it); or why there is none (RF-6, RF-7). With the tension crack of
    ``slope`` (review R01-21). A wedge the basal joint is no face of comes without it: it is that of the two joints."""

    problem = limits_problem(slope)
    if problem is not None:
        return say(problem)
    frame = _Frame(slope, geometry)
    tension = slope.tension_crack
    if tension.exists:  # review R01-21, RF-4: first where it goes, which needs joint 1 and the basal joint to meet
        crack = _Crack(frame, n1, nb, upward(tension.dip, tension.dip_direction), tension.distance)
        if not crack.valid:
            return say("wedge.basal_crack_no_point", first=first, second=second, basal=row)
    joints = np.array([n1, n2, nb])
    codes = np.arange(8)
    kept = removability(np.broadcast_to(joints, (8, 3, 3)), codes, np.array([frame.face, frame.upper]))
    codes = codes[kept.valid & kept.removable]
    signs_of = {int(c): np.where(((int(c) >> np.array([2, 1, 0])) & 1) == 0, -1.0, 1.0) for c in codes}
    found = _without_crack(frame, joints, codes, signs_of, sockets) if len(codes) else {}
    if tension.exists:
        found = _all_cracked(frame, crack, joints, codes, signs_of, sockets, found,
                             tension.minimum_area if tension.use_minimum_area else None)
    if not found:
        return say("wedge.basal_no_wedge", first=first, second=second, basal=row)
    return _each_once([found[code] for code in sorted(found)])


def basal_wedge(slope: Slope, geometry: SlopeGeometry, first: int, second: int, row: int, n1: np.ndarray,
                n2: np.ndarray, nb: np.ndarray, sockets: bool, code: int | None = None) -> WedgeShape | Said:
    """The wedge of :func:`basal_wedges` of ``code`` (one of its ``codes``), or the largest of them all; or why there is
    none."""

    shapes = basal_wedges(slope, geometry, first, second, row, n1, n2, nb, sockets)
    if isinstance(shapes, Said):
        return shapes
    if code is not None:
        same = next((shape for shape in shapes if code in shape.codes), None)
        return same if same is not None else say("wedge.basal_no_wedge", first=first, second=second, basal=row)
    volumes = [float(block(s.normals[None], s.ds[None], s.layout).volume[0]) for s in shapes]
    return shapes[int(np.argmax(volumes))]


def _all_cracked(frame: _Frame, crack: _Crack, joints: np.ndarray, codes, signs_of, sockets: bool,
                 plain: dict[int, WedgeShape], minimum: float | None) -> dict[int, WedgeShape]:
    """The wedge of each code with the tension crack: the largest whose slope face the crack does not cross (R03-02,
    RF-2). When no larger one cut by its crack fits, it is the one without crack (``plain``), to the last digit, if its
    crack does not reach it (R01-34, RF-1). It is the one without crack too when that crack has less area than
    ``minimum`` (the help of the program of reference)."""

    out = {code: replace(shape, crack_outside=True) for code, shape in plain.items() if _not_reached(frame, crack, shape)}
    for code, apex in _with_crack(frame, crack, joints, [int(c) for c in codes], signs_of, sockets).items():
        shape = _crack_shape(frame, crack, joints, code, signs_of[code], apex, sockets, minimum)
        if shape is None:  # its crack is ignored
            shape = plain.get(code)
        elif code in out and (shape.crack_outside or _volume(shape) <= _volume(out[code]) * (1.0 + _SAME)):
            continue
        if shape is not None:
            out[code] = shape
    return out


def _volume(shape: WedgeShape) -> float:
    return float(block(shape.normals[None], shape.ds[None], shape.layout).volume[0])


def _faces(shape: WedgeShape) -> tuple[dict[str, np.ndarray], float]:
    """The planes of the faces of a wedge, by their role (its normal and its term over the size of the wedge), and its
    volume: what says whether two wedges are the same one."""

    result = block(shape.normals[None], shape.ds[None], shape.layout)
    area = result.face_area[0]
    size = max(float(area.max()) ** 0.5, _TINY)
    planes = np.concatenate([shape.normals, shape.ds[:, None] / size], axis=1)
    return ({role: planes[i] for i, role in enumerate(shape.roles) if area[i] > _NO_FACE * area.max()},
            float(result.volume[0]))


def _same(one, other) -> bool:
    """Whether two wedges, by their :func:`_faces`, are the same."""

    (planes, volume), (others, another) = one, other
    return (planes.keys() == others.keys() and abs(volume - another) <= _SAME * volume
            and all(np.abs(planes[role] - others[role]).max() <= _SAME for role in planes))


def _each_once(shapes: list[WedgeShape]) -> list[WedgeShape]:
    """The wedges of the codes of a pair of joints and a basal joint, each once (R03-03, RF-4): two codes give the same one
    when the joint they differ in is no face of it. The basal joint is taken out of a wedge it is no face of."""

    out: list[WedgeShape] = []
    marks: list[tuple] = []
    for shape in shapes:
        mark = _faces(shape)
        same = next((k for k, other in enumerate(marks) if _same(other, mark)), None)
        if same is not None:
            out[same] = replace(out[same], codes=out[same].codes + shape.codes)
            continue
        if BASAL not in mark[0]:
            keep = [i for i, role in enumerate(shape.roles) if role != BASAL]
            bare = replace(shape, normals=shape.normals[keep], ds=shape.ds[keep], roles=tuple(shape.roles[i] for i in keep))
            again = block(bare.normals[None], bare.ds[None], bare.layout)
            if again.valid[0] and abs(again.volume[0] - mark[1]) <= _SAME * mark[1]:
                shape = bare
        out.append(shape)
        marks.append(mark)
    return out


def once_for_all(found: list[tuple[int, WedgeShape]]) -> list[tuple[tuple[tuple[int, int], ...], WedgeShape]]:
    """The wedges of a pair of joints with every orientation of the basal joint set, ``(row, wedge)``, each with the (row,
    code) that give it: that of the two joints alone is the same for all those that do not touch it (R03-03, RF-4)."""

    out: list[list] = []
    alone: list[tuple[int, tuple]] = []
    for row, shape in found:
        codes = tuple((row, code) for code in shape.codes)
        if BASAL not in shape.roles:
            mark = _faces(shape)
            same = next((k for k, other in alone if _same(other, mark)), None)
            if same is not None:
                out[same][0] += codes
                continue
            alone.append((len(out), mark))
        out.append([codes, shape])
    return [(codes, shape) for codes, shape in out]


#: the shapes of a wedge with a basal joint (R03-03, RF-2; the theory manual of basal joint wedge types of the program of
#: reference, without its tension crack, which has its own columns)
JOINTS_ONLY, MEET, APART, SOCKET, ONE_JOINT = "joints", "meet", "apart", "socket", "one_joint"


def form_of(roles, areas: np.ndarray, edges: np.ndarray, socket: bool) -> str:
    """The shape of a wedge from the areas (m,) and the edges (m, m) of its half-spaces, and whether it is a socket: the two joints alone; with the
    basal joint, joints 1 and 2 that meet or not, or a socket wedge; or only one of the two joints."""

    present = {role for role, area in zip(roles, areas) if area > _NO_FACE * areas.max()}
    if BASAL not in present:
        return JOINTS_ONLY
    if not {JOINT_1, JOINT_2} <= present:
        return ONE_JOINT
    if socket:
        return SOCKET
    least = 1e-6 * float(areas.max()) ** 0.5
    return MEET if edges[roles.index(JOINT_1), roles.index(JOINT_2)] > least else APART


def _not_reached(frame: _Frame, crack: _Crack, shape: WedgeShape) -> bool:
    """Whether the crack placed for the wedge ``shape`` without crack (from its own vertex of the joints) does not go
    into it (review R01-34, RF-1)."""

    try:
        apex = np.linalg.solve(shape.normals[:3], shape.ds[:3])  # joint 1, joint 2 and the basal joint meet there
    except np.linalg.LinAlgError:  # two of them parallel: no vertex to place the crack from
        return False
    normal, term = crack.planes(apex[None])
    points = _points(block(shape.normals[None], shape.ds[None], shape.layout))
    span = max(float(np.ptp(points, axis=0).max()), 1.0)
    return bool((points @ normal[0] <= term[0] + _TINY * span).all())


# ------------------------------------------------------------ without tension crack


def _stretches(frame: _Frame, joints: np.ndarray) -> np.ndarray:
    """The angles of A where the shape of the block changes for some code, in order (M,), the first one again at the end:
    those where four of the five planes meet at a point (A on the slope face or on the upper face, or two joints meeting the
    crest at the same point), and the four quadrants, so that no stretch passes 90°."""

    towards = joints @ frame.crest
    lines = [frame.face, frame.upper] + [joints[i] * towards[k] - joints[k] * towards[i]
                                         for i, k in ((0, 1), (0, 2), (1, 2))]
    angles = [0.0, 0.5 * math.pi, math.pi, 1.5 * math.pi]
    for line in lines:  # line · (A − O) = 0
        x, y = float(line @ frame.back), float(line @ frame.side)
        if math.hypot(x, y) > _PARALLEL:
            angle = math.atan2(-x, y) % math.pi
            angles += [angle, angle + math.pi]
    angles = np.sort(np.array(angles) % (2.0 * math.pi))
    angles = angles[np.concatenate([[True], np.diff(angles) > _TINY])]
    return np.append(angles, angles[0] + 2.0 * math.pi)


def _without_crack(frame: _Frame, joints: np.ndarray, codes, signs_of, sockets: bool) -> dict[int, WedgeShape]:
    """The largest wedge without crack of each code (RF-6, RF-7; R03-02, RF-1; R03-03, RF-1); without those that have
    none."""

    angles = _stretches(frame, joints)
    ends = np.stack([np.cos(angles), np.sin(angles)], axis=1)
    starts, ends = ends[:-1], ends[1:]
    m, k = len(starts), len(NODES)
    apex = frame.at(starts[:, None] + NODES[:, None] * (ends - starts)[:, None])  # (stretches, nodes, 3)
    signs = np.array([signs_of[int(c)] for c in codes])
    normals, ds = _half_spaces(frame, np.repeat(signs, m * k, axis=0), joints, np.tile(apex.reshape(-1, 3), (len(codes), 1)))
    result = block(normals, ds, LAYOUT)
    volume = np.where(result.valid, result.volume, 0.0).reshape(len(codes), m, k)
    edge = result.edge_length[:, ROLES.index(FACE), ROLES.index(UPPER)].reshape(len(codes), m, k)
    socket = (edge <= _TINY).all(axis=2)
    alive = (volume > 0.0).all(axis=2) & (sockets | ~socket)
    rows = np.argwhere(alive)
    if not len(rows):
        return {}
    # the depth, the distance behind the crest and the extent along it of the vertices, over their limits: linear along the
    # stretch, given by their values at its two ends (1 and 2); a vertex the block has not is left out
    count = 0
    corners = []
    for i, j in rows:
        n = np.vstack([signs[i][:, None] * joints, frame.face, frame.upper])
        terms = np.zeros((5, 2))
        terms[:3] = n[:3] @ (np.stack([frame.at(starts[j]), frame.at(ends[j])], axis=1) - frame.origin[:, None])
        corners.append(_corners(n, terms, np.array([0.5, 0.5])))
        count = max(count, len(corners[-1]))
    held = np.full((len(rows), count, 3, 2), np.nan)
    for r, found in enumerate(corners):
        held[r, :len(found)] = found
    along = np.einsum("rvik,i->rvk", held, frame.crest)
    depth = (along * frame.crest[2] - held[:, :, 2]) / frame.height
    rear = np.einsum("rvik,i->rvk", held, frame.back) / frame.bench
    along = along / frame.length
    # the cubic by its four mixed volumes, none negative
    powers = np.arange(4)
    mixed = volume[rows[:, 0], rows[:, 1]] @ np.linalg.inv(
        _TIMES * (1.0 - NODES[:, None]) ** (3 - powers) * NODES[:, None] ** powers).T
    mixed = np.maximum(mixed, 0.0) * _TIMES

    def measure(x, r=slice(None)):
        t = np.stack([1.0 - x, x], axis=-1)
        d, b, a = (np.einsum("rvk,rsk->rvs", forms[r], t) for forms in (depth, rear, along))
        return np.maximum(np.maximum(np.nanmax(d, axis=1), np.nanmax(b, axis=1)), np.nanmax(a, axis=1) - np.nanmin(a, axis=1))

    def fitted(x):
        """The volume of the largest wedge that fits, at the positions ``x`` of the stretches: its cube root is the ratio of
        a concave function (Brunn–Minkowski) and a convex one, so it has one maximum in each."""

        y = 1.0 - x
        v = ((mixed[:, :1] * y + mixed[:, 1:2] * x) * y + mixed[:, 2:3] * x * x) * y + mixed[:, 3:] * x ** 3
        return v / measure(x) ** 3

    def built(x, r):
        """The same from the blocks themselves, for the rows ``r``."""

        apex = frame.at(starts[rows[r, 1], None] + x[..., None] * (ends - starts)[rows[r, 1], None]).reshape(-1, 3)
        found = block(*_half_spaces(frame, np.repeat(signs[rows[r, 0]], x.shape[1], axis=0), joints, apex), LAYOUT)
        v = np.where(found.valid, found.volume, 0.0).reshape(x.shape)
        return np.where(v > 0.0, v / measure(x, r) ** 3, 0.0)

    low, high = np.full(len(rows), _INSIDE), np.full(len(rows), 1.0 - _INSIDE)
    where, largest = _zoom(low, high, fitted)
    at_ends = measure(np.tile([0.0, 1.0], (len(rows), 1)))
    shrink = at_ends.min(axis=1) / at_ends.max(axis=1)
    # where the wedge shrinks to a point it only changes its size: any position gives the same one. Where it almost does,
    # its volume there is lost in the rounding of the cubic, and is taken from the blocks
    same = shrink <= _TINY
    small = np.flatnonzero(~same & (shrink < 1e-3))
    if len(small):
        where[small], largest[small] = _zoom(low[small], high[small], lambda x: built(x, small))
    middle = fitted(np.full((len(rows), 1), 0.5))[:, 0]
    # where it does not change (a joint that is no face of it), its middle: far from where that joint would touch it
    level = same | (middle >= largest * (1.0 - 1e-9))
    largest = np.where(level, middle, largest)
    where = np.where(level, 0.5, where)
    out = {}
    for i in np.unique(rows[:, 0]):
        mine = np.flatnonzero(rows[:, 0] == i)
        tied = mine[largest[mine] >= largest[mine].max() * (1.0 - 1e-9)]
        r = int(tied[np.argmax(level[tied])])  # of two as large, the one that does not change
        j = rows[r, 1]
        point = frame.at(starts[j] + where[r] * (ends[j] - starts[j]))
        out[int(codes[i])] = _plain_shape(frame, joints, int(codes[i]), signs[i], point, bool(socket[i, j]))
    return out


def _plain_shape(frame: _Frame, joints: np.ndarray, code: int, signs: np.ndarray, apex: np.ndarray,
                 socket: bool) -> WedgeShape:
    """The wedge without crack whose joints meet towards ``apex``, at the largest size that fits, with its trace on the crest
    centred on the origin, as the tetrahedral wedge (spec 009, decision 3)."""

    normals, ds = _half_spaces(frame, signs[None], joints, apex[None])
    points = _points(block(normals, ds, LAYOUT))
    factor, governs, depth = frame.fit(points)
    points = frame.origin + factor * (points - frame.origin)
    normals, ds = _half_spaces(frame, signs[None], joints, (frame.origin + factor * (apex - frame.origin))[None])
    ds = ds[0] + normals[0] @ centring(points, frame.origin, frame.face, frame.upper, frame.crest, frame.origin)
    return WedgeShape(normals[0], ds, ROLES, code, 1.0, governs, depth * factor, socket=socket, codes=(code,))


def _points(result) -> np.ndarray:
    points = result.vertices[0].reshape(-1, 3)
    return points[np.isfinite(points).all(axis=1)]
