# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Where the bolts are and where they go (spec 009, RF-5, RF-6, RF-9, RF-13; plan, «Las cabezas»).

The frame of a face: the origin O of the slope (the mid-point of the crest, spec 002), ĉ the crest to the right of
whoever looks at the face (spec 002) and ê the direction of the face perpendicular to the crest, away from it: down
on the slope face, back on the upper face. A head of a pattern is O + (i·Sh + dh)·ĉ + (j·Sv + dv)·ê with i any whole
number and j ≥ 0 (decision 2 of the spec: the vertical spacing along the face, the pattern not cut at the length of
the slope); a spot bolt is a pattern of one head, its offsets its position (decision 4). A bolt goes from its head
into the rock: −n̂ of its face when normal to it, or along its trend and plunge.

For a block only the heads in the box of its polygon on the face are made (the indices i and j of the box); whether a
bolt acts is for ``bolt_crossing`` of OGR-CoreBlock 008 to say. In the toppling, a pattern is a set of rows: the row j
is ``n_j`` heads along the length L of the slope (|i·Sh + dh| ≤ L/2).

Units: lengths and coordinates in m, angles in degrees.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ogr_suprablock.core.loads.model import direction
from ogr_suprablock.core.slope.geometry import SlopeGeometry, inward_normal
from ogr_suprablock.core.support.model import NORMAL, SLOPE_FACE, BoltPattern, SpotBolt, Support

#: a head this close to the edge of a box (relative to the spacing) is in it: the bolt decides
_EDGE = 1e-9
#: a point this close (m) to the edge of a face is on it (review R01-25, RF-8)
_ON = 1e-9


@dataclass(frozen=True)
class Frame:
    """The frame of a face: ``origin`` O, ``crest`` ĉ, ``away`` ê and the outward unit ``normal`` n̂ of the face."""

    origin: np.ndarray
    crest: np.ndarray
    away: np.ndarray
    normal: np.ndarray

    def point(self, along: float, across: float) -> np.ndarray:
        return self.origin + along * self.crest + across * self.away

    def coordinates(self, points) -> tuple[np.ndarray, np.ndarray]:
        """(along ĉ, along ê) of points (…, 3)."""

        relative = np.asarray(points, dtype=float) - self.origin
        return relative @ self.crest, relative @ self.away


def frame(geometry: SlopeGeometry, origin, face: str) -> Frame:
    """The frame of the slope face or of the upper face (``face``) of a slope that is one (spec 002)."""

    crest = np.asarray(geometry.crest, dtype=float)
    normal = np.asarray(geometry.face_normal if face == SLOPE_FACE else geometry.upper_normal, dtype=float)
    away = np.cross(normal, crest)
    away /= np.linalg.norm(away)
    if face == SLOPE_FACE:
        if away[2] > 0.0:
            away = -away
    elif away @ np.asarray(geometry.back_vector, dtype=float) < 0.0:
        away = -away
    return Frame(np.asarray(origin, dtype=float), crest, away, normal)


@dataclass(frozen=True)
class Source:
    """A pattern or a spot bolt, ready to place: its ``kind`` (``"pattern"`` or ``"spot_bolt"``) and number from 1,
    its property key, its length (m), its unit direction (from the head into the rock), its face, its spacings and
    offsets (m; a spot bolt has no spacing and its position as offsets)."""

    kind: str
    number: int
    property: str
    length: float
    direction: np.ndarray
    face: str
    horizontal_spacing: float
    vertical_spacing: float
    horizontal_offset: float
    vertical_offset: float

    @property
    def name(self) -> str:
        return f"{self.kind}:{self.number}"

    @property
    def single(self) -> bool:
        return self.kind == "spot_bolt"

    def box(self, along, across) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """The heads in each of M boxes ``along`` × ``across`` (the least and the greatest of each, (M,), m, in the
        frame of the face): the first i and how many, the first j and how many. The boxes are widened by a little, so a
        head on an edge is given and the crossing decides; a spot bolt is the head i = j = 0 (R02-14, RF-1)."""

        (u0, u1), (w0, w1) = along, across
        if self.single:
            u, w = self.horizontal_offset, self.vertical_offset
            span = np.maximum(np.maximum(u1 - u0, w1 - w0), 1.0) * _EDGE
            inside = (u0 - span <= u) & (u <= u1 + span) & (w0 - span <= w) & (w <= w1 + span)
            none, one = np.zeros(len(inside), dtype=int), inside.astype(int)
            return none, one, none, one
        sh, sv = self.horizontal_spacing, self.vertical_spacing
        i = np.ceil((u0 - self.horizontal_offset) / sh - _EDGE).astype(int)
        j = np.maximum(np.ceil((w0 - self.vertical_offset) / sv - _EDGE).astype(int), 0)
        last_i = np.floor((u1 - self.horizontal_offset) / sh + _EDGE).astype(int)
        last_j = np.floor((w1 - self.vertical_offset) / sv + _EDGE).astype(int)
        return i, np.maximum(last_i - i + 1, 0), j, np.maximum(last_j - j + 1, 0)

    def heads(self, frame_: Frame, along: tuple[float, float], across: tuple[float, float]) -> np.ndarray:
        """The heads (k, 3) in one box (m, in the frame of its face), column by column."""

        i, count_i, j, count_j = (int(v[0]) for v in self.box(*(tuple(np.array([float(v)]) for v in side)
                                                                for side in (along, across))))
        ii, jj = np.meshgrid(np.arange(i, i + count_i), np.arange(j, j + count_j), indexing="ij")
        return self.placed(frame_, ii.reshape(-1), jj.reshape(-1))

    def placed(self, frame_: Frame, i: np.ndarray, j: np.ndarray) -> np.ndarray:
        """The heads (k, 3) of the column ``i`` and the row ``j`` (k,) of the pattern; a spot bolt, its place."""

        u = i * self.horizontal_spacing + self.horizontal_offset
        w = j * self.vertical_spacing + self.vertical_offset
        return frame_.origin + u[:, None] * frame_.crest + w[:, None] * frame_.away

    def rows(self, reach: float, length: float | None) -> list[tuple[float, float]]:
        """The rows of the toppling (RF-13): (distance from the crest along the face, the number of bolts of the row
        per metre of slope) for the rows j ≥ 0 within ``reach`` (m along the face); ``length`` the slope length (m),
        or None per metre (then a row is 1 / Sh bolts per metre, a spot bolt 1)."""

        if self.single:
            return [(self.vertical_offset, 1.0 / length if length else 1.0)] if self.vertical_offset <= reach * (
                1.0 + _EDGE) else []
        if length:
            half = 0.5 * length * (1.0 + _EDGE)
            first = math.ceil((-half - self.horizontal_offset) / self.horizontal_spacing)
            last = math.floor((half - self.horizontal_offset) / self.horizontal_spacing)
            per_metre = max(0, last - first + 1) / length
        else:
            per_metre = 1.0 / self.horizontal_spacing
        out = []
        j = max(0, math.ceil(-self.vertical_offset / self.vertical_spacing - _EDGE))
        while True:
            w = j * self.vertical_spacing + self.vertical_offset
            if w > reach * (1.0 + _EDGE) + _EDGE:
                return out
            out.append((w, per_metre))
            j += 1


def bolt_direction(item: BoltPattern | SpotBolt, geometry: SlopeGeometry) -> np.ndarray:
    """The unit direction of the bolts of ``item``, from the head into the rock (RF-5)."""

    if item.orientation == NORMAL:
        return inward_normal(geometry, item.face)
    return direction(item.trend, item.plunge)


def sources(support: Support | None, geometry: SlopeGeometry) -> list[Source]:
    """The patterns and the spot bolts of ``support``, in their order."""

    if support is None:
        return []
    out = []
    for number, p in enumerate(support.patterns, start=1):
        out.append(Source("pattern", number, p.property, p.length, bolt_direction(p, geometry), p.face,
                          p.horizontal_spacing, p.vertical_spacing, p.horizontal_offset, p.vertical_offset))
    for number, b in enumerate(support.spot_bolts, start=1):
        out.append(Source("spot_bolt", number, b.property, b.length, bolt_direction(b, geometry), b.face, 0.0, 0.0,
                          b.horizontal, b.vertical))
    return out


@dataclass(frozen=True)
class SpotPlace:
    """Where a spot bolt goes (review R01-25, RF-8): its ``face`` and its position on it as :class:`SpotBolt` gives
    it, the ``horizontal`` distance along the crest from the origin and the ``vertical`` one from the crest along the
    face (m), and the ``point`` (east, north, up) of the slope that was clicked."""

    face: str
    horizontal: float
    vertical: float
    point: tuple[float, float, float]


def spot_on_slope(slope, start, direction) -> SpotPlace | None:
    """The point of the slope face or of the upper face that the line of sight from ``start`` along ``direction`` (east,
    north, up) meets first, as the place of a spot bolt (review R01-25, RF-8): the slope face from the crest down to
    the toe, the upper face from the crest back to the bench width when it is given, both within the slope length when
    it is given (centred on the origin); None when the line meets neither, or the slope is not one (spec 002). The
    rest of the rock (behind the bench, below the toe) is no face a bolt is installed on."""

    from ogr_suprablock.core.slope.geometry import slope_geometry
    from ogr_suprablock.core.support.model import UPPER_FACE

    geometry = slope_geometry(slope)
    if geometry.problems:
        return None
    start, direction = np.asarray(start, dtype=float), np.asarray(direction, dtype=float)
    origin = np.asarray(slope.origin, dtype=float)
    half = None if slope.face.use_default_length else 0.5 * slope.face.length
    best = None
    for face in (SLOPE_FACE, UPPER_FACE):
        axes = frame(geometry, origin, face)
        facing = float(axes.normal @ direction)
        if abs(facing) < 1e-12:
            continue
        t = float(axes.normal @ (origin - start)) / facing
        if t <= 0.0 or (best is not None and t >= best[0]):
            continue
        point = start + t * direction
        along, across = (float(v) for v in axes.coordinates(point))
        if across < -_ON or (half is not None and abs(along) > half * (1.0 + _EDGE) + _ON):
            continue
        if face == SLOPE_FACE:
            down = -float(axes.away[2])
            if down <= 0.0 or across * down > slope.face.height * (1.0 + _EDGE) + _ON:
                continue  # below the toe
        elif not slope.upper_face.use_default_bench_width:
            flat = float(np.hypot(axes.away[0], axes.away[1]))
            if across * flat > slope.upper_face.bench_width * (1.0 + _EDGE) + _ON:
                continue  # beyond the bench
        best = (t, SpotPlace(face, along, max(across, 0.0), tuple(float(v) for v in point)))
    return None if best is None else best[1]
