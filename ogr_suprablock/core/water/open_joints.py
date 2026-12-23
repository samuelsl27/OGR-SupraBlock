# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The ponded water that enters the joints of the wedge and the planar failure (review R02-10, RF-2 to RF-4).

The slope is pervious: the water of the joints and the ponded water are one, under one free surface, and the pressure at
a point of a joint is hydrostatic, by its **vertical depth** under it (Hoek and Bray 1981, ch. 7; Wyllie and Mah 2004,
ch. 6). At each point it is the larger of two:

- that of the pond, γw · (z_pond − z), with the unit weight of the water of the joints (what enters them is water, though
  the pond may be a fill or tailings) and without Hu, which lowers the water of the rock and not that of a pond;
- that of the method of the groundwater: by elevation and by the phreatic surface, as without the pond; with «custom
  pressure», that of each joint; dry (or without its surface), none. «Percent filled» changes: its water reaches the
  lower of the slope face and of the upper face brought towards the toe of the block (its lowest vertex) in the ratio
  p of the percent, and the pressure is γw · Hu by the vertical depth under it. The place of its peak is not used.

Every pressure is an affine function of the point, so the water of the method is the least of one or two of them, and
the whole the largest of that and the pond's. Each face is cut where two of them are equal: on every piece the pressure
is one of them, given at its vertices, and ``water_force`` of OGR-CoreBlock 007 integrates it exactly.

A block wholly under the pond is pushed on all its faces and only loses the weight of the water it displaces
(Archimedes): without cohesion, its factor of safety is that of the dry block.

Units: points and elevations in m, unit weights in kN/m³, pressures in kPa.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

import numpy as np

from ogr_suprablock.core.water.model import CUSTOM_PRESSURE, ELEVATION, PERCENT_FILLED, WATER_SURFACE, Water
from ogr_suprablock.core.water.pressure import _ON, _clip, cut_by_surface, surface_points

#: a normal with less than this upwards is that of a vertical or overhanging face: it is not over the block
_STEEP = 1e-9
#: two laws whose gradients differ in less than this part of them are parallel
_PARALLEL = 1e-12


class Law(NamedTuple):
    """An affine function of the point p: ``gradient`` · p + ``constant``."""

    gradient: np.ndarray
    constant: float

    def at(self, points) -> np.ndarray:
        return np.asarray(points, dtype=float) @ self.gradient + self.constant

    def times(self, factor: float) -> "Law":
        return Law(factor * self.gradient, factor * self.constant)


def _under_plane(normal, d: float) -> Law:
    """The vertical depth under the plane ``normal`` · p = ``d``, whose normal points up."""

    normal = np.asarray(normal, dtype=float)
    return Law(-normal / normal[2], d / normal[2])


def _under_level(level: float) -> Law:
    return _under_plane((0.0, 0.0, 1.0), level)


class Strip(NamedTuple):
    """The water of the method where the section x is between ``low`` and ``high``: the depth under it is the least of
    ``depths``."""

    low: float
    high: float
    depths: tuple[Law, ...]


@dataclass(frozen=True)
class JointWaterLaws:
    """The pressure of the water of the joints of one block: that of the pond (``pond``, the depth under it, times
    ``unit_weight``) and that of the method (``strips``, times ``unit_weight`` · ``hu``)."""

    pond: Law
    strips: tuple[Strip, ...]
    unit_weight: float
    hu: float
    back: np.ndarray
    origin: np.ndarray

    def section_x(self, points) -> np.ndarray:
        return (np.asarray(points, dtype=float) - self.origin) @ self.back

    def _strip_of(self, x: float) -> Strip | None:
        return next((s for s in self.strips if s.low <= x <= s.high), None)

    def pressure(self, points, constant: float | None = None) -> np.ndarray:
        """The pressure at ``points`` (N, 3), kPa, never negative; ``constant``: that of the joint with «custom
        pressure»."""

        points = np.asarray(points, dtype=float).reshape(-1, 3)
        out = np.maximum(self.unit_weight * self.pond.at(points), 0.0 if constant is None else constant)
        for i, x in enumerate(self.section_x(points)):
            strip = self._strip_of(float(x))
            if strip is not None:
                depth = min(float(law.at(points[i])) for law in strip.depths)
                out[i] = max(out[i], self.unit_weight * self.hu * depth)
        return np.maximum(out, 0.0)

    def surface(self, points) -> np.ndarray:
        """The elevation of the free surface of the water over (or under) ``points`` (N, 3), m."""

        points = np.asarray(points, dtype=float).reshape(-1, 3)
        depth = self.pond.at(points)
        for i, x in enumerate(self.section_x(points)):
            strip = self._strip_of(float(x))
            if strip is not None and self.hu > 0.0:
                depth[i] = max(depth[i], min(float(law.at(points[i])) for law in strip.depths))
        return depth + points[:, 2]

    def pieces(self, polygon: np.ndarray, constant: float | None = None):
        """The pieces of a plane convex ``polygon`` (K, 3) on which the pressure is one affine function, each with its
        nominal pressure at its vertices (kPa; ``water_force`` leaves out what is negative)."""

        pond = self.pond.times(self.unit_weight)
        out = []

        def add(piece, law: Law | None) -> None:  # the larger of the law of the method and that of the pond
            for part, chosen in ((piece, pond),) if law is None else zip(split(piece, law, pond), (pond, law)):
                if part is not None:
                    out.append((part, chosen.at(part)))

        if constant is not None:
            add(polygon, Law(np.zeros(3), constant))
            return out
        if not self.strips:
            add(polygon, None)
            return out
        cuts = [s.low for s in self.strips[1:]]
        for piece in cut_by_surface(polygon, self.back, self.origin, cuts):
            x = self.section_x(piece)
            depths = self._strip_of(float(0.5 * (x.min() + x.max()))).depths
            laws = [law.times(self.unit_weight * self.hu) for law in depths]
            if len(laws) == 1:
                add(piece, laws[0])
                continue
            for part, law in zip(split(piece, laws[0], laws[1]), laws):  # the least of the two
                if part is not None:
                    add(part, law)
        return out

    def knots(self, start, end, constant: float | None = None) -> list[np.ndarray]:
        """The points of the segment from ``start`` to ``end`` between which the pressure is linear: its two ends and
        those where it bends, in order."""

        start, end = np.asarray(start, dtype=float), np.asarray(end, dtype=float)
        pond = self.pond.times(self.unit_weight)
        zero = Law(np.zeros(3), 0.0)
        found = {0.0, 1.0}

        def cross(a: Law, b: Law) -> None:
            at_start, at_end = (float(a.at(p) - b.at(p)) for p in (start, end))
            if at_start * at_end < 0.0:
                found.add(at_start / (at_start - at_end))

        groups = [[law.times(self.unit_weight * self.hu) for law in s.depths] for s in self.strips] or [[]]
        for laws in groups:
            laws = [*laws, pond, zero] + ([Law(np.zeros(3), constant)] if constant is not None else [])
            for i, a in enumerate(laws):
                for b in laws[i + 1:]:
                    cross(a, b)
        x0, x1 = (float(self.section_x(p)) for p in (start, end))
        for strip in self.strips[1:]:
            if (x0 - strip.low) * (x1 - strip.low) < 0.0:
                found.add((strip.low - x0) / (x1 - x0))
        points = [start + t * (end - start) for t in sorted(found)]
        length = float(np.linalg.norm(end - start))
        # only the points where it bends: those the crossings of laws that do not rule there leave out
        kept = [points[0]]
        for i in range(1, len(points) - 1):
            if np.linalg.norm(points[i] - kept[-1]) <= _ON * max(1.0, length):
                continue
            a, p, b = (float(self.pressure(q, constant)[0]) for q in (kept[-1], points[i], points[i + 1]))
            t = float(np.linalg.norm(points[i] - kept[-1]) / np.linalg.norm(points[i + 1] - kept[-1]))
            if abs(p - (a + t * (b - a))) > 1e-9 * max(a, p, b, 1e-300):
                kept.append(points[i])
        return kept + [points[-1]]


def split(polygon: np.ndarray, a: Law, b: Law) -> tuple[np.ndarray | None, np.ndarray | None]:
    """The parts of a plane convex ``polygon`` where a ≤ b and where a ≥ b; None for one that is not there."""

    gradient = a.gradient - b.gradient
    size = float(np.linalg.norm(gradient))
    if size <= _PARALLEL * float(np.linalg.norm(a.gradient) + np.linalg.norm(b.gradient)):
        return (polygon, None) if float(np.mean(a.at(polygon) - b.at(polygon))) <= 0.0 else (None, polygon)
    along, value = gradient / size, (b.constant - a.constant) / size
    side = polygon @ along - value
    if side.max() <= _ON:
        return polygon, None
    if side.min() >= -_ON:
        return None, polygon
    parts = [_clip(polygon, along, value, keep_below=below) for below in (True, False)]
    return tuple(p if len(p) >= 3 else None for p in parts)


def joint_water_laws(water: Water, slope, geometry, vertices, upper=None, face=None) -> JointWaterLaws:
    """The laws of the block of ``vertices`` (K, 3) with the ponded water in its joints. ``upper`` and ``face``: the
    plane of its upper face and that of its slope face, each its outward normal and its d; only «percent filled» needs
    them."""

    origin = np.asarray(slope.origin, dtype=float)
    back = np.asarray(geometry.back_vector, dtype=float)
    groundwater = water.groundwater
    infinite = float("inf")
    strips: list[Strip] = []
    if groundwater.method == ELEVATION:
        strips = [Strip(-infinite, infinite, (_under_level(origin[2] + groundwater.elevation),))]
    elif groundwater.method == WATER_SURFACE and water.has_joint_water():
        xs, zs = surface_points(water)
        strips = [Strip(-infinite, float(xs[0]), (_under_level(origin[2] + zs[0]),))]
        for x0, z0, x1, z1 in zip(xs[:-1], zs[:-1], xs[1:], zs[1:]):
            slope_of = (z1 - z0) / (x1 - x0)
            normal = np.array([0.0, 0.0, 1.0]) - slope_of * back  # z = z₀ + s (x − x₀), x = (p − O) · b
            strips.append(Strip(float(x0), float(x1),
                                (_under_plane(normal, origin[2] + z0 - slope_of * (x0 + float(origin @ back))),)))
        strips.append(Strip(float(xs[-1]), infinite, (_under_level(origin[2] + zs[-1]),)))
    elif groundwater.method == PERCENT_FILLED:
        vertices = np.asarray(vertices, dtype=float).reshape(-1, 3)
        toe = vertices[int(np.argmin(vertices[:, 2]))]
        normal, d = np.asarray(upper[0], dtype=float), float(upper[1])
        low = float(normal @ toe)
        depths = [_under_plane(normal, low + groundwater.percent / 100.0 * (d - low))]
        normal, d = np.asarray(face[0], dtype=float), float(face[1])
        if normal[2] > _STEEP * float(np.linalg.norm(normal)):  # an overhanging face is under the block
            depths.append(_under_plane(normal, d))
        strips = [Strip(-infinite, infinite, tuple(depths))]
    return JointWaterLaws(_under_level(origin[2] + water.ponded.elevation), tuple(strips), groundwater.unit_weight,
                          groundwater.hu, back, origin)


def open_joint_pieces(water: Water, slope, geometry, roles, vertices, polygons, wet, constant, planes):
    """The pieces of the wet polygons of N blocks, their nominal pressures and the polygon (block, face) of each.
    ``vertices`` (N, …, 3), ``polygons`` (N, F, K, 3), ``wet`` (N, F), ``constant`` (N, F) the custom pressure of each,
    ``planes`` the outward normals (N, m, 3) and the d (N, m) of the half-spaces."""

    custom = water.groundwater.method == CUSTOM_PRESSURE
    percent = water.groundwater.method == PERCENT_FILLED
    if percent and planes is None:
        raise ValueError("«percent filled» needs the half-spaces of the blocks")
    pieces, pressures, owners = [], [], []
    laws = None
    for case in range(wet.shape[0]):
        faces = np.nonzero(wet[case])[0]
        if not len(faces):
            continue
        if percent:  # the water of each block is its own
            points = np.asarray(vertices[case], dtype=float).reshape(-1, 3)
            points = points[np.isfinite(points).all(axis=1)]
            if not len(points):
                continue
            sides = [(planes[0][case][i], planes[1][case][i])
                     for i in (roles.index("upper_face"), roles.index("face"))]
            laws = joint_water_laws(water, slope, geometry, points, *sides)
        elif laws is None:
            laws = joint_water_laws(water, slope, geometry, ())
        for face in faces:
            polygon = polygons[case, face]
            polygon = polygon[np.isfinite(polygon).all(axis=1)]
            if len(polygon) < 3:
                continue
            for piece, pressure in laws.pieces(polygon, float(constant[case, face]) if custom else None):
                pieces.append(piece)
                pressures.append(pressure)
                owners.append((case, face))
    return pieces, pressures, owners
