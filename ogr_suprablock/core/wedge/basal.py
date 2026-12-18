# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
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
through O): the wedge depends only on the angle θ of A in the plane perpendicular to the crest. For each
code of the three joints (Goodman and Shi 1985) that is finite and removable towards the free faces
(``removability`` of OGR-CoreBlock 004, which does not depend on A; «unless the joint planes are parallel,
one of the two blocks is eliminated», the theory manual of pentahedral wedges, §1) and each θ of a grid,
the wedge with A at distance 1 is scaled to the largest size that fits (three ratios: H / depth, B / rear,
L / extent), and the largest volume is refined on finer grids around it. A socket
wedge (one whose slope face and upper face do not meet in it: it does not reach the crest) counts only
when the socket wedges are included; otherwise the largest wedge that reaches the crest is taken (RF-7,
decision 6).

**The tension crack** (review R01-21), placed as the theory manual of the basal joint wedge types of the program of
reference does (§2; its help sends there): from the point P_b where the basal joint and joint 1 meet on the slope
face, up the face along its line of greatest slope to the crest (C), and from C the distance of the crack
perpendicular to the crest, back over the upper face (Q). The crack keeps the side of P_b. Its distance does not grow
with the wedge, so the wedge is no longer a homothety of A: for each θ the size s of A is searched too (a geometric
grid and bisection after the last admissible size), a size being admissible when the wedge fits and the crack does not
cross its slope face (review R01-34, RF-4: such a crack forms no block; with it, the program of reference stops at the
same wedge). The largest volume over θ and s is the wedge, refined on finer grids of θ as without crack. The wedge
without crack comes first: when its crack does not reach it, it is the wedge, which says so (R01-34, RF-1, RF-2); so
is a wedge of the search the crack does not reach. A crack of less area than the minimum, with that box ticked, is
ignored: the wedge is the one without crack.

Units: lengths and coordinates in m; angles in radians inside, none outside; normals without unit.
"""

from __future__ import annotations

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
#: the sizes of A tried with a tension crack, as fractions of the largest limit (H, B or L), and the halvings of the
#: step after the last admissible one (the grid steps by 3.16: 27 halvings leave it at 1e-8 of the size); about the
#: size of a neighbouring angle, a short grid of ±30 % in 9 sizes (a step of 6.8 %), halved 13 times (1e-5) on the way
#: and 23 times (1e-8) on the last refinement
SIZE_RANGE = (1e-3, 1e4)
SIZE_SAMPLES = 15
BISECTIONS = 27
NEAR_SAMPLES = 9
NEAR_BISECTIONS = (13, 23)
#: the grid of θ, and its refinements around the best: each one REFINE_SAMPLES angles over ±2 steps of the
#: previous one (the step shrinks by 18 each time: 2π/72/18⁵ ≈ 5e-8 rad at the end)
SAMPLES = 72
REFINEMENTS = 5
REFINE_SAMPLES = 37
#: a measure under this (m) does not limit; an edge under this fraction of the size is no edge
_TINY = 1e-9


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

    def apex(self, theta) -> np.ndarray:
        theta = np.asarray(theta, dtype=float)
        return (self.origin + np.cos(theta)[..., None] * self.back + np.sin(theta)[..., None] * self.side)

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


def _evaluate(frame: _Frame, signs: np.ndarray, joints: np.ndarray, thetas: np.ndarray):
    """For each θ (and its signs): the volume of the largest wedge that fits, whether it is a socket, the
    factor, the limit and the depth; volume 0 where there is no bounded wedge."""

    normals, ds = _half_spaces(frame, signs, joints, frame.apex(thetas))
    result = block(normals, ds, LAYOUT)
    out = []
    face, upper = ROLES.index(FACE), ROLES.index(UPPER)
    for i in range(len(thetas)):
        if not (result.valid[i] and result.volume[i] > 0.0):
            out.append((0.0, False, 0.0, "", 0.0))
            continue
        points = result.vertices[i].reshape(-1, 3)
        points = points[np.isfinite(points).all(axis=1)]
        factor, governs, depth = frame.fit(points)
        if not math.isfinite(factor):
            out.append((0.0, False, 0.0, "", 0.0))
            continue
        size = float(np.ptp(points, axis=0).max())
        socket = bool(result.edge_length[i, face, upper] <= _TINY * max(size, 1.0))
        out.append((float(result.volume[i]) * factor ** 3, socket, factor, governs, depth))
    return out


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

    def planes(self, apex: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The outward normals (N, 3) and terms (N,) of the crack for the vertices ``apex`` (N, 3) of the joints: P_b
        where joint 1 and the basal joint meet the slope face, C up the face on the crest, Q the distance back over the
        upper face; the side of P_b is kept."""

        f = self.frame
        rhs = np.stack([apex @ self.n1, apex @ self.nb, np.full(len(apex), f.face @ f.origin)], axis=1)
        pb = rhs @ self.inverse.T
        t = (f.upper @ f.origin - pb @ f.upper) / (f.upper @ self.up)
        q = pb + t[:, None] * self.up + self.distance * self.back
        side = (pb - q) @ self.normal
        # outward from the part of P_b; with P_b on the crack, the part in front of the slope (the normal backwards)
        sign = np.where(np.abs(side) > _TINY * f.size, -np.sign(side), np.sign(self.normal @ f.back) or 1.0)
        normals = sign[:, None] * self.normal[None]
        return normals, np.einsum("nd,nd->n", normals, q)


def _cracked(frame: _Frame, crack: _Crack, signs: np.ndarray, joints: np.ndarray, thetas: np.ndarray,
             sizes: np.ndarray, sockets: bool):
    """For each θ, size of A and signs (N rows): whether the wedge cut by the crack is admissible (it is a block, it fits
    and the crack does not cross its slope face; a socket only with ``sockets``), its volume and the block result."""

    apex = frame.origin + sizes[:, None] * (frame.apex(thetas) - frame.origin)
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
    tolerance = 1e-12  # as the factor of the wedge without crack: the limit reached, to rounding
    fits = ((depth <= frame.height * (1.0 + tolerance)) & (rear <= frame.bench * (1.0 + tolerance))
            & (extent <= frame.length * (1.0 + tolerance)))
    crosses = result.edge_length[:, cut, face] > _TINY * np.maximum(span, 1.0)  # review R01-34, RF-4
    socket = result.edge_length[:, face, upper] <= _TINY * np.maximum(span, 1.0)
    admissible = result.valid & (result.volume > 0.0) & fits & ~crosses & (sockets | ~socket)
    return admissible, np.where(admissible, result.volume, 0.0), result


def _largest(frame: _Frame, crack: _Crack, signs: np.ndarray, joints: np.ndarray, thetas: np.ndarray,
             sockets: bool, around: float | None = None, last_round: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """For each θ (with its signs): the size of A of the largest admissible wedge cut by the crack, and its volume (0:
    none; for an angle that cannot hold the largest wedge, a smaller admissible one). ``around``: a size near the
    answer (that of a neighbouring θ): the angles whose boundary is within ±30 % of it are searched there, the others
    on the whole grid; ``last_round``: the short grid is searched to the end (1e-8 of the size, not 1e-5)."""

    whole = np.geomspace(*SIZE_RANGE, SIZE_SAMPLES) * frame.size
    if around is None:
        return _search(frame, crack, signs, joints, thetas, sockets, whole, BISECTIONS)
    n = len(thetas)
    near = around * np.geomspace(1.0 / 1.3, 1.3, NEAR_SAMPLES)
    ok, _, _ = _cracked(frame, crack, np.repeat(signs, NEAR_SAMPLES, axis=0), joints, np.repeat(thetas, NEAR_SAMPLES),
                        np.tile(near, n), sockets)
    ok = ok.reshape(n, NEAR_SAMPLES)
    inside = ok[:, 0] & ~ok[:, -1]  # the boundary between the first and the last size of the short grid
    sizes, volumes = np.zeros(n), np.zeros(n)
    for rows, grid, halvings in ((inside, near, NEAR_BISECTIONS[bool(last_round)]), (~inside, whole, BISECTIONS)):
        if rows.any():
            sizes[rows], volumes[rows] = _search(frame, crack, signs[rows], joints, thetas[rows], sockets, grid,
                                                 halvings)
    return sizes, volumes


def _search(frame: _Frame, crack: _Crack, signs: np.ndarray, joints: np.ndarray, thetas: np.ndarray, sockets: bool,
            grid: np.ndarray, halvings: int) -> tuple[np.ndarray, np.ndarray]:
    """:func:`_largest` on the sizes ``grid``, then ``halvings`` bisections after the last admissible one."""

    n, m = len(thetas), len(grid)
    admissible, volume, _ = _cracked(frame, crack, np.repeat(signs, m, axis=0), joints, np.repeat(thetas, m),
                                     np.tile(grid, n), sockets)
    admissible, volume = admissible.reshape(n, m), volume.reshape(n, m)
    found = admissible.any(axis=1)
    last = np.where(found, m - 1 - np.argmax(admissible[:, ::-1], axis=1), 0)
    low, high = grid[last], grid[np.minimum(last + 1, m - 1)]
    rows = np.arange(n)
    best = np.argmax(volume, axis=1)
    on_grid = volume[rows, best]  # a smaller size of the grid may hold more (the volume need not grow with the size)
    held = volume[rows, last]  # the volume at the last admissible size
    # Only the angle of the largest wedge matters: one whose wedge can no longer pass the best one found stops. The
    # crack does not grow with the wedge, so the wedge of size s is s³ V₁(d/s), the crack d/s behind its place on the
    # wedge of size 1. When the crack keeps the same side from «low» to «high» (which side is linear in d/s: it changes
    # once at most) and its outward normal points back over the upper face, a crack farther back keeps more: V₁ grows
    # with d/s, and from «low» to «high» the volume grows by (high/low)³ at most. Any other angle is searched to the end.
    directions = frame.apex(thetas) - frame.origin
    at_low, _ = crack.planes(frame.origin + low[:, None] * directions)
    at_high, _ = crack.planes(frame.origin + high[:, None] * directions)
    bounded = (at_low @ crack.back >= 0.0) & (np.sign(at_low @ crack.normal) == np.sign(at_high @ crack.normal))
    active = found.copy()
    for _ in range(halvings):
        index = np.flatnonzero(active)
        if not index.size:
            break
        middle = np.sqrt(low[index] * high[index])
        ok, volumes, _ = _cracked(frame, crack, signs[index], joints, thetas[index], middle, sockets)
        low[index] = np.where(ok, middle, low[index])
        high[index] = np.where(ok, high[index], middle)
        held[index] = np.where(ok, volumes, held[index])
        lead = max(float(held.max()), float(on_grid.max()))
        active &= ~bounded | (held * (high / low) ** 3 >= lead * (1.0 - 1e-12))
    sizes = np.where(held >= on_grid, low, grid[best])
    volumes = np.where(found, np.maximum(held, on_grid), 0.0)
    return sizes, volumes


def _with_crack(frame: _Frame, crack: _Crack, joints: np.ndarray, codes, signs_of, sockets: bool):
    """The largest admissible wedge cut by the crack: (code, θ, size), or None when there is none."""

    grid = np.arange(SAMPLES) * (2.0 * math.pi / SAMPLES)
    signs = np.concatenate([np.broadcast_to(signs_of[int(c)], (SAMPLES, 3)) for c in codes])
    sizes, volumes = _largest(frame, crack, signs, joints, np.tile(grid, len(codes)), sockets)
    if not (volumes > 0.0).any():
        return None
    k = int(np.argmax(volumes))
    code, theta, size = int(codes[k // SAMPLES]), float(grid[k % SAMPLES]), float(sizes[k])
    step = 2.0 * math.pi / SAMPLES
    for level in range(REFINEMENTS):  # a finer grid around the best, as without crack
        thetas = theta + np.linspace(-step, step, REFINE_SAMPLES)
        sizes, volumes = _largest(frame, crack, np.broadcast_to(signs_of[code], (len(thetas), 3)), joints, thetas,
                                  sockets, around=size, last_round=level == REFINEMENTS - 1)
        k = int(np.argmax(volumes))
        theta, size = float(thetas[k]), float(sizes[k])
        step *= 2.0 / (REFINE_SAMPLES - 1)
    return code, theta, size


def _crack_shape(frame: _Frame, crack: _Crack, joints: np.ndarray, code: int, signs: np.ndarray, theta: float,
                 size: float, sockets: bool, minimum: float | None) -> WedgeShape | None:
    """The wedge of the search with a crack, centred on the origin along the crest: with the crack, or without it when
    the crack does not reach it (``crack_outside``); None when its crack has less area than ``minimum``."""

    _, _, result = _cracked(frame, crack, signs[None], joints, np.array([theta]), np.array([size]), sockets)
    apex = frame.origin + size * (frame.apex(theta) - frame.origin)
    normals, ds = _half_spaces(frame, signs[None], joints, apex[None])
    crack_normals, crack_ds = crack.planes(apex[None])
    points = result.vertices[0].reshape(-1, 3)
    points = points[np.isfinite(points).all(axis=1)]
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
                      crack_outside=outside)


def basal_wedge(slope: Slope, geometry: SlopeGeometry, first: int, second: int, row: int, n1: np.ndarray,
                n2: np.ndarray, nb: np.ndarray, sockets: bool) -> WedgeShape | Said:
    """The wedge of joints ``first`` and ``second`` (upward unit normals ``n1``, ``n2``) with the
    orientation ``row`` of the basal joint set (``nb``), or why there is none (RF-6, RF-7); with the tension crack of
    ``slope`` (review R01-21)."""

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
    if len(codes) == 0:
        return say("wedge.basal_no_wedge", first=first, second=second, basal=row)
    signs_of = {int(c): np.where(((int(c) >> np.array([2, 1, 0])) & 1) == 0, -1.0, 1.0) for c in codes}
    plain = _without_crack(frame, joints, codes, signs_of, sockets)
    if not tension.exists:
        return plain if plain is not None else say("wedge.basal_no_wedge", first=first, second=second, basal=row)
    # review R01-21: the wedge without crack, when its crack does not reach it (R01-34, RF-1: to the last digit) ...
    if plain is not None and _not_reached(frame, crack, plain):
        return replace(plain, crack_outside=True)
    # ... or the largest wedge whose slope face the crack does not cross
    found = _with_crack(frame, crack, joints, codes, signs_of, sockets)
    if found is None:
        return say("wedge.basal_no_wedge", first=first, second=second, basal=row)
    code, theta, size = found
    shape = _crack_shape(frame, crack, joints, code, signs_of[code], theta, size, sockets,
                         tension.minimum_area if tension.use_minimum_area else None)
    if shape is not None:
        return shape
    # its crack has less area than the minimum: the wedge without crack (the help of the program of reference)
    return plain if plain is not None else say("wedge.basal_no_wedge", first=first, second=second, basal=row)


def _not_reached(frame: _Frame, crack: _Crack, shape: WedgeShape) -> bool:
    """Whether the crack placed for the wedge ``shape`` without crack (from its own vertex of the joints) does not go
    into it (review R01-34, RF-1)."""

    try:
        apex = np.linalg.solve(shape.normals[:3], shape.ds[:3])  # joint 1, joint 2 and the basal joint meet there
    except np.linalg.LinAlgError:  # two of them parallel: no vertex to place the crack from
        return False
    normal, term = crack.planes(apex[None])
    points = block(shape.normals[None], shape.ds[None], shape.layout).vertices[0].reshape(-1, 3)
    points = points[np.isfinite(points).all(axis=1)]
    span = max(float(np.ptp(points, axis=0).max()), 1.0)
    return bool((points @ normal[0] <= term[0] + _TINY * span).all())


def _without_crack(frame: _Frame, joints: np.ndarray, codes, signs_of, sockets: bool) -> WedgeShape | None:
    """The largest wedge without crack (RF-6, RF-7), or None."""

    grid = np.arange(SAMPLES) * (2.0 * math.pi / SAMPLES)
    best = None
    for code in codes:
        signs = np.broadcast_to(signs_of[int(code)], (SAMPLES, 3))
        for theta, (volume, socket, *_rest) in zip(grid, _evaluate(frame, signs, joints, grid)):
            if volume > 0.0 and (sockets or not socket) and (best is None or volume > best[0]):
                best = (volume, int(code), float(theta))
    if best is None:
        return None

    _, code, theta = best
    signs = signs_of[code]
    step = 2.0 * math.pi / SAMPLES
    for _ in range(REFINEMENTS):  # a finer grid around the best, each in one batch
        thetas = theta + np.linspace(-step, step, REFINE_SAMPLES)
        values = [volume if (sockets or not socket) else 0.0
                  for volume, socket, *_rest in _evaluate(frame, np.broadcast_to(signs, (len(thetas), 3)), joints,
                                                          thetas)]
        theta = float(thetas[int(np.argmax(values))])
        step *= 2.0 / (REFINE_SAMPLES - 1)
    signs = signs[None]
    _, socket, factor, governs, depth = _evaluate(frame, signs, joints, np.array([theta]))[0]
    apex = frame.origin + factor * (frame.apex(theta) - frame.origin)
    normals, ds = _half_spaces(frame, signs, joints, apex[None])
    # its trace on the crest centred on the origin, as the tetrahedral wedge (spec 009, decision 3)
    found = block(normals, ds, LAYOUT)
    points = found.vertices[0].reshape(-1, 3)
    points = points[np.isfinite(points).all(axis=1)]
    if len(points):
        ds = ds + normals @ centring(points, frame.origin, frame.face, frame.upper, frame.crest, frame.origin)
    return WedgeShape(normals[0], ds[0], ROLES, code, 1.0, governs, depth * factor, socket=socket)
