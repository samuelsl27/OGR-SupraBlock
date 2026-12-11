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

Units: lengths and coordinates in m; angles in radians inside, none outside; normals without unit.
"""

from __future__ import annotations

import math

import numpy as np
from ogr_coreblock.geometry import BlockLayout, block, removability

from ogr_suprablock.core.messages import Said, say
from ogr_suprablock.core.slope.geometry import SlopeGeometry
from ogr_suprablock.core.slope.model import Slope
from ogr_suprablock.core.wedge.geometry import BASAL, FACE, JOINT_1, JOINT_2, KINDS, UPPER, WedgeShape, centring

ROLES = (JOINT_1, JOINT_2, BASAL, FACE, UPPER)
LAYOUT = BlockLayout(tuple(KINDS[r] for r in ROLES))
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
    if slope.tension_crack.exists:
        return "wedge.basal_with_crack"
    return None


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


def basal_wedge(slope: Slope, geometry: SlopeGeometry, first: int, second: int, row: int, n1: np.ndarray,
                n2: np.ndarray, nb: np.ndarray, sockets: bool) -> WedgeShape | Said:
    """The wedge of joints ``first`` and ``second`` (upward unit normals ``n1``, ``n2``) with the
    orientation ``row`` of the basal joint set (``nb``), or why there is none (RF-6, RF-7)."""

    problem = limits_problem(slope)
    if problem is not None:
        return say(problem)
    frame = _Frame(slope, geometry)
    joints = np.array([n1, n2, nb])
    codes = np.arange(8)
    kept = removability(np.broadcast_to(joints, (8, 3, 3)), codes, np.array([frame.face, frame.upper]))
    codes = codes[kept.valid & kept.removable]
    if len(codes) == 0:
        return say("wedge.basal_no_wedge", first=first, second=second, basal=row)
    signs_of = {int(c): np.where(((int(c) >> np.array([2, 1, 0])) & 1) == 0, -1.0, 1.0) for c in codes}

    grid = np.arange(SAMPLES) * (2.0 * math.pi / SAMPLES)
    best = None
    for code in codes:
        signs = np.broadcast_to(signs_of[int(code)], (SAMPLES, 3))
        for theta, (volume, socket, *_rest) in zip(grid, _evaluate(frame, signs, joints, grid)):
            if volume > 0.0 and (sockets or not socket) and (best is None or volume > best[0]):
                best = (volume, int(code), float(theta))
    if best is None:
        return say("wedge.basal_no_wedge", first=first, second=second, basal=row)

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
