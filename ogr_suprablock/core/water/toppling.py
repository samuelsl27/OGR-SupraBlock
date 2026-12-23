# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The water of the toppling, joint by joint, in the section of the slope (spec 007, RF-15, RF-16, RF-25; decisions
2 and 3; plan, «Vuelco»).

As the theory of toppling of the program of reference puts it (a percent fill or the phreatic surface, «the
calculation of each block is identical»), per metre of slope, in the frame of the base of the blocks of spec 006
(u along the base into the slope, v along the joints):

- **the level of each joint** j, between the blocks j − 1 and j, is where the joint meets the water (the elevation,
  or the first crossing of the phreatic surface from below), and at most the top of the joint: the top of the
  contact of the two blocks, the lower of their two tops (the top of the last block for its rear joint) — «the
  maximum water level within the toppling joints» when the water is above the slope. The joint starts at the base of
  the block below it, j − 1;
- **its pressure** Hu · γw · (level − z) acts on the wet part of both faces, pushing them apart; with «custom
  pressure», that of the property of the joint, constant;
- **the base** of each block takes the pressure linear between those of its two lower corners, which lie on its two
  joints; at the toe the water leaves through the face of the slope: nil at its front corner. With «custom
  pressure», that of the property of the base;
- **the ponded water** (decision 3) loads the free faces of each block below its level (its top, the part of each
  side above its neighbour, the front of the toe), and a joint whose top lies under it takes the larger of its
  pressure and that of the pond (the joints open to the stepped surface).

Each face gives one force with its point in the section (x horizontal into the slope from the toe, z up from it),
which the toppling takes among the external forces of the block (spec 006, RF-15). Everything is linear by pieces on
a segment: the integrals are exact (the trapezoid, cut where the pressure is nil or where two laws cross).

**Source** (R02-07): the forces on the two sides and the base are those of Wyllie and Mah (2004), section 9.4.7, eqs.
9.31 and 9.32: V₁ = ½γw cos α yw² behind the block, driving it, V₃ = ½γw cos α zw² before it, holding it back, and
V₂ = ½γw cos α Δx (yw + zw) under it, with yw and zw the lengths of its two joints full of water, from its base. The
pressure at a point of a joint is that of the column of water in the joint, not that of the vertical depth under the
phreatic surface, which under a surface at β is 1 + tan α tan β times larger.

**When the water lifts a block** (review R01-28): the push of the water across the base of a block can be more than
its weight presses it (a constant pressure p on a toe of height h: p > γ h cos α). Its base then opens and the
strength max(0, c·A + N tan φ) is nil for any factor: the toppling stops at its lower limit, 0.1, and says which block
and why (``lower_limit`` of the toppling).

Units: lengths and coordinates in m, pressures in kPa, forces in kN per metre of slope.
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np

from ogr_suprablock.core.water.model import CUSTOM_PRESSURE, ELEVATION, WATER_SURFACE, Water
from ogr_suprablock.core.water.pressure import surface_points

#: under this (relative) a length or a pressure is none
_TINY = 1e-12


class WaterForce(NamedTuple):
    """The water force on one face of a block, kN/m: ``face`` (``"front"``, ``"rear"``, ``"base"`` or ``"top"``), its
    components and its point in the section; ``ponded_fx``, ``ponded_fz``: the part of the ponded water on the free
    part of the face (B11)."""

    face: str
    fx: float
    fz: float
    x: float
    z: float
    ponded_fx: float = 0.0
    ponded_fz: float = 0.0


def _segment(start, end, laws) -> tuple[float, float]:
    """The integral of p(t) = max(0, maxᵢ lawᵢ(t)) along the segment from ``start`` to ``end`` (t from 0 to 1, each law
    linear, given by its values at the two ends) and its first moment in t: (∫ p dl, ∫ p t dl)."""

    length = math.dist(start, end)
    if length <= _TINY or not laws:
        return 0.0, 0.0
    cuts = {0.0, 1.0}
    for i, (a, b) in enumerate(laws):
        if (a > 0.0) != (b > 0.0) and a != b:
            cuts.add(a / (a - b))
        for c, d in laws[i + 1:]:
            if (a - c) * (b - d) < 0.0:
                cuts.add((a - c) / ((a - c) - (b - d)))
    cuts = sorted(t for t in cuts if 0.0 <= t <= 1.0)

    def value(t: float) -> float:
        return max(0.0, *(a + (b - a) * t for a, b in laws))

    force = moment = 0.0
    for t0, t1 in zip(cuts[:-1], cuts[1:]):
        p0, p1 = value(t0), value(t1)
        if t1 - t0 <= _TINY or p0 + p1 <= 0.0:
            continue
        piece = 0.5 * (p0 + p1) * (t1 - t0) * length
        force += piece
        moment += piece * (t0 + (t1 - t0) * (p0 + 2.0 * p1) / (3.0 * (p0 + p1)))
    return force, moment


class _Frame:
    """The section of a toppling joint and the water on it: points, levels and pressures."""

    def __init__(self, water: Water, section) -> None:
        self.water, self.section = water, section
        a = math.radians(section.base_angle)
        self.cos, self.sin = math.cos(a), math.sin(a)
        self.along = np.array([self.cos, self.sin])  # u: along the base, into the slope
        self.up = np.array([-self.sin, self.cos])  # v: along the joint, upwards
        self.dx = section.spacing
        self.count = len(section.heights)
        # the origin of the slope is at the crest: H above the toe, H / tan θ behind it
        self.crest_x = section.height / math.tan(math.radians(section.face_angle))
        groundwater = water.groundwater
        self.method = groundwater.method if water.has_joint_water() else None
        self.gamma_hu = groundwater.unit_weight * groundwater.hu
        self.pond = section.height + water.ponded.elevation if water.ponded.apply else None
        self.gamma_pond = water.ponded.unit_weight
        self.levels = {j: self._level(j) for j in range(1, self.count + 1)}

    def point(self, u: float, v: float) -> tuple[float, float]:
        return self.section.to_section(u, v)

    def joint_top(self, j: int) -> float:
        """v of the top of the joint j (between the blocks j − 1 and j): the top of their contact."""

        s = self.section
        return min(s.top(j - 1), s.top(j)) if j < self.count else s.top(j - 1)

    def _level(self, j: int) -> float | None:
        """The elevation (section z) the groundwater reaches in the joint j, or None when it is dry there."""

        if self.method not in (ELEVATION, WATER_SURFACE):
            return None
        s, u = self.section, j * self.dx
        low, top = s.base_level(j - 1), self.joint_top(j)

        def height(v: float) -> float:  # the water over the point (u, v) of the joint
            x, z = self.point(u, v)
            if self.method == ELEVATION:
                return s.height + self.water.groundwater.elevation - z
            xs, zs = surface_points(self.water)
            return float(np.interp(x - self.crest_x, xs, zs)) + s.height - z

        if height(low) <= 0.0:
            return None
        # the first crossing from below: the height is linear between the points of the surface along the joint
        stops = [low, top]
        if self.method == WATER_SURFACE and abs(self.sin) > _TINY:
            xs, _ = surface_points(self.water)
            stops += [(u * self.cos - (xk + self.crest_x)) / self.sin for xk in xs]
        stops = sorted(v for v in stops if low <= v <= top)
        before = low
        for v in stops[1:]:
            h0, h1 = height(before), height(v)
            if h1 <= 0.0:
                cross = before + (v - before) * h0 / (h0 - h1)
                return self.point(u, cross)[1]
            before = v
        return self.point(u, top)[1]

    def pond_fills(self, j: int) -> bool:
        return self.pond is not None and self.pond >= self.point(j * self.dx, self.joint_top(j))[1]

    def pond_law(self, start, end) -> tuple[float, float]:
        return self.gamma_pond * (self.pond - start[1]), self.gamma_pond * (self.pond - end[1])


def toppling_water(water: Water | None, section, joint_property, base_property, factor: float = 1.0) -> list[list[WaterForce]]:
    """The water forces on each block of ``section`` (a ``TopplingSection`` of spec 006), from the toe: ``joint_property``
    and ``base_property`` say whether the groundwater reaches the joints and the bases and their custom pressure;
    ``factor`` is that of the water pressure of the design standard (OGR-CoreBlock 009). Empty lists without water."""

    count = len(section.heights)
    if water is None or not water.has_water():
        return [[] for _ in range(count)]
    frame = _Frame(water, section)
    s, dx = section, frame.dx
    custom = frame.method == CUSTOM_PRESSURE
    joint_wet, base_wet = joint_property.apply_water, base_property.apply_water
    out = []
    for i in range(count):
        forces = []
        u0, u1 = i * dx, (i + 1) * dx
        bottom, top = s.base_level(i), s.top(i)

        def side(face: str, j: int, u: float, inward) -> None:
            """The face of block i on the joint j at u: its part in the joint, from its base to the top of the joint,
            and its free part above."""

            wet_top = max(bottom, min(top, frame.joint_top(j))) if j >= 1 else bottom
            parts = []
            low, high = frame.point(u, bottom), frame.point(u, wet_top)
            laws = []
            if joint_wet and j >= 1:
                level = frame.levels.get(j)
                if custom:
                    laws.append((joint_property.water_pressure, joint_property.water_pressure))
                elif level is not None:
                    laws.append((frame.gamma_hu * (level - low[1]), frame.gamma_hu * (level - high[1])))
                if frame.pond_fills(j):
                    laws.append(frame.pond_law(low, high))
            parts.append((low, high, laws, False))
            if frame.pond is not None and top > wet_top:
                free = frame.point(u, top)
                parts.append((high, free, [frame.pond_law(high, free)], True))
            _add(forces, face, parts, inward, factor)

        side("rear", i + 1, u1, -frame.along)
        side("front", i if i >= 1 else 0, u0, frame.along)
        # the base, linear between its corners (the toe: nil at its front, where the water leaves)
        front, rear = frame.point(u0, bottom), frame.point(u1, bottom)
        if base_wet:
            corners = []
            for j, corner in ((i, front), (i + 1, rear)):
                value = 0.0
                if custom:
                    value = base_property.water_pressure
                elif j >= 1 and frame.levels.get(j) is not None:
                    value = frame.gamma_hu * (frame.levels[j] - corner[1])
                if frame.pond is not None and ((j >= 1 and frame.pond_fills(j)) or j == 0):
                    value = max(value, frame.gamma_pond * (frame.pond - corner[1]))
                corners.append(max(0.0, value))
            _add(forces, "base", [(front, rear, [tuple(corners)], False)], frame.up, factor)
        if frame.pond is not None:  # its top, a free face
            start, end = frame.point(u0, top), frame.point(u1, top)
            _add(forces, "top", [(start, end, [frame.pond_law(start, end)], True)], -frame.up, factor)
        out.append(forces)
    return out


def _add(forces: list, face: str, parts, inward, factor: float) -> None:
    """One force for the parts of a face (segments with their laws), pushing along ``inward``; nothing when none."""

    total = 0.0
    point = np.zeros(2)
    ponded = 0.0
    for start, end, laws, free in parts:
        force, moment = _segment(start, end, laws)
        if force <= 0.0:
            continue
        t = moment / force
        point += force * (np.asarray(start) + t * (np.asarray(end) - np.asarray(start)))
        total += force
        if free:
            ponded += force
    if total <= _TINY:
        return
    point /= total
    fx, fz = factor * total * inward
    forces.append(WaterForce(face, float(fx), float(fz), float(point[0]), float(point[1]),
                             float(factor * ponded * inward[0]), float(factor * ponded * inward[1])))
