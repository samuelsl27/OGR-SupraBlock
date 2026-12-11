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
from ogr_suprablock.core.slope.geometry import SlopeGeometry
from ogr_suprablock.core.support.model import NORMAL, SLOPE_FACE, BoltPattern, SpotBolt, Support

#: a head this close to the edge of a box (relative to the spacing) is in it: the bolt decides
_EDGE = 1e-9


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

    def heads(self, frame_: Frame, along: tuple[float, float], across: tuple[float, float]) -> np.ndarray:
        """The heads (k, 3) in the box ``along`` × ``across`` (m, in the frame of its face; the box widened by a
        little, so a head on its edge is given and the crossing decides)."""

        (u0, u1), (w0, w1) = along, across
        if self.single:
            u, w = self.horizontal_offset, self.vertical_offset
            span = max(u1 - u0, w1 - w0, 1.0) * _EDGE
            if u0 - span <= u <= u1 + span and w0 - span <= w <= w1 + span:
                return frame_.point(u, w)[None]
            return np.zeros((0, 3))
        sh, sv = self.horizontal_spacing, self.vertical_spacing
        i = np.arange(math.ceil((u0 - self.horizontal_offset) / sh - _EDGE),
                      math.floor((u1 - self.horizontal_offset) / sh + _EDGE) + 1)
        j = np.arange(max(0, math.ceil((w0 - self.vertical_offset) / sv - _EDGE)),
                      math.floor((w1 - self.vertical_offset) / sv + _EDGE) + 1)
        if len(i) == 0 or len(j) == 0:
            return np.zeros((0, 3))
        uu, ww = np.meshgrid(i * sh + self.horizontal_offset, j * sv + self.vertical_offset, indexing="ij")
        return frame_.origin + uu.reshape(-1, 1) * frame_.crest + ww.reshape(-1, 1) * frame_.away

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
        normal = np.asarray(geometry.face_normal if item.face == SLOPE_FACE else geometry.upper_normal, dtype=float)
        return -normal / np.linalg.norm(normal)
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
