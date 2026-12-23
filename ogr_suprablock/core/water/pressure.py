# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The pressure of the water at any point (spec 007, RF-6, RF-9, RF-10, RF-12, RF-17, RF-24; plan, «Presión en
los vértices, exacta», «La sección x»).

- **By elevation** (RF-9): u = Hu · γw · (zw − z), the hydrostatic pressure below the level zw (Hoek and Bray
  1981, ch. 7; Wyllie and Mah 2004, ch. 6), with ``water_table_pressure`` of OGR-CoreBlock 007.
- **By the phreatic surface** (RF-10): u = Hu · γw · (zs(x) − z), zs the elevation of the surface over the point
  in the vertical section in the direction the slope faces, extruded along the crest (decision 4), with
  ``water_surface_pressure`` of OGR-CoreBlock 007. x = (p − O) · b, b the horizontal unit vector into the slope
  (spec 002); the surface is linear between its points and horizontal beyond the first and the last.
- **Ponded water** (RF-6): u = γp · (zp − z), without Hu.

The levels are measured from the elevation of the origin O (decision 4). The pressures here are **nominal**
(negative above the water): given at the vertices of a polygon, ``water_force`` finds the line of zero pressure
between them and never applies suction (RF-12). On a polygon that crosses a point of the surface the pressure is
not linear: :func:`cut_by_surface` cuts it into pieces on which it is (decision 9).

Units: points and elevations in m, unit weights in kN/m³, pressures in kPa.
"""

from __future__ import annotations

import numpy as np
from ogr_coreblock.water import water_surface_pressure, water_table_pressure

from ogr_suprablock.core.water.model import CUSTOM_PRESSURE, DRY, ELEVATION, PERCENT_FILLED, WATER_SURFACE, Water

#: a vertex within this distance (m) of a cutting plane is on it
_ON = 1e-9


def section_x(slope, geometry, points) -> np.ndarray:
    """The x of the section of ``points`` (…, 3): the horizontal distance behind the origin, perpendicular to the
    crest (RF-17)."""

    points = np.asarray(points, dtype=float)
    if geometry.back_vector is None:  # faces that make no slope (spec 002, RF-17): no section
        return np.full(points.shape[:-1], np.nan)
    back = np.asarray(geometry.back_vector, dtype=float)
    return (points - np.asarray(slope.origin, dtype=float)) @ back


def surface_points(water: Water) -> tuple[np.ndarray, np.ndarray]:
    """The x and the z (from the origin's) of the points of the phreatic surface."""

    points = np.asarray(water.phreatic_surface, dtype=float).reshape(-1, 2)
    return points[:, 0], points[:, 1]


def surface_elevation(water: Water, slope, x) -> np.ndarray:
    """The elevation of the phreatic surface over the section abscissa ``x`` (m): linear between its points and
    horizontal beyond the first and the last (RF-10)."""

    xs, zs = surface_points(water)
    return np.interp(np.asarray(x, dtype=float), xs, zs) + float(slope.origin[2])


def _batch(points: np.ndarray) -> tuple[np.ndarray, tuple]:
    """``points`` (…, 3) as (N, K, 3) for the functions of OGR-CoreBlock 007, and the shape to give back."""

    shape = points.shape[:-1]
    if points.ndim == 1:
        return points.reshape(1, 1, 3), shape
    if points.ndim == 2:
        return points.reshape(1, -1, 3), shape
    return points.reshape(-1, points.shape[-2], 3), shape


def groundwater_nominal(water: Water, slope, geometry, points) -> np.ndarray | None:
    """The nominal pressure of the groundwater at ``points`` (…, 3), kPa, by elevation or by the phreatic surface
    (RF-9, RF-10); None when the method gives no pressure at a point: dry, custom pressure (one per joint, RF-11)
    or the surface missing (RF-13). Padding points (all NaN) give NaN."""

    method = water.groundwater.method
    if method in (DRY, CUSTOM_PRESSURE) or not water.has_joint_water():
        return None
    points = np.asarray(points, dtype=float)
    batch, shape = _batch(points)
    groundwater = water.groundwater
    if method == ELEVATION:
        level = float(slope.origin[2]) + groundwater.elevation
        result = water_table_pressure(batch, np.full(batch.shape[0], level), groundwater.hu, groundwater.unit_weight)
    elif method == WATER_SURFACE:
        surface = surface_elevation(water, slope, section_x(slope, geometry, batch))
        result = water_surface_pressure(batch, np.where(np.isnan(batch).all(axis=-1), np.nan, surface),
                                        groundwater.hu, groundwater.unit_weight)
    else:  # pragma: no cover  (check_water allows no other method)
        raise ValueError(method)
    return np.asarray(result.nominal).reshape(shape)


def ponded_nominal(water: Water, slope, points) -> np.ndarray | None:
    """The nominal pressure of the ponded water at ``points`` (…, 3), kPa, or None when it is not applied (RF-6)."""

    if not water.ponded.apply:
        return None
    points = np.asarray(points, dtype=float)
    batch, shape = _batch(points)
    ponded = water.ponded
    level = float(slope.origin[2]) + ponded.elevation
    result = water_table_pressure(batch, np.full(batch.shape[0], level), 1.0, ponded.unit_weight)
    return np.asarray(result.nominal).reshape(shape)


def pressure_at(water: Water, slope, geometry, points) -> dict:
    """The pressure of the groundwater and of the ponded water at ``points`` (…, 3), kPa, never negative (RF-12,
    RF-24): what the contours of spec 010 paint. None where the method gives none at a point. With the ponded water in
    the joints (review R02-10) the groundwater is the larger of the two, but with «custom pressure» and «percent filled»,
    whose pressure depends on the joint or on the block."""

    out = {}
    ground = groundwater_nominal(water, slope, geometry, points)
    if water.pond_enters_joints() and water.groundwater.method not in (CUSTOM_PRESSURE, PERCENT_FILLED):
        level = float(slope.origin[2]) + water.ponded.elevation
        pond = water.groundwater.unit_weight * (level - np.asarray(points, dtype=float)[..., 2])
        ground = pond if ground is None else np.fmax(ground, pond)
    for key, nominal in (("groundwater", ground), ("ponded", ponded_nominal(water, slope, points))):
        out[key] = None if nominal is None else np.maximum(nominal, 0.0)
    return out


# ------------------------------------------------------------ cutting a face by the surface (decision 9)


def _clip(polygon: np.ndarray, along: np.ndarray, value: float, keep_below: bool) -> np.ndarray:
    """The part of a convex polygon (K, 3) with ``p · along ≤ value`` (or ≥), by Sutherland and Hodgman (1974)."""

    side = polygon @ along - value
    if not keep_below:
        side = -side
    out = []
    count = len(polygon)
    for i in range(count):
        a, b = polygon[i], polygon[(i + 1) % count]
        sa, sb = side[i], side[(i + 1) % count]
        if sa <= _ON:
            out.append(a)
        if (sa < -_ON and sb > _ON) or (sb < -_ON and sa > _ON):
            out.append(a + sa / (sa - sb) * (b - a))
    return np.array(out) if out else np.zeros((0, 3))


def cut_by_surface(polygon, back, origin, xs) -> list[np.ndarray]:
    """The convex pieces of a plane convex ``polygon`` (K, 3, no padding) between the vertical planes x = xₖ of the
    points of the surface that fall strictly inside it (x along ``back`` from ``origin``), in the order of its
    vertices; the polygon itself when none does (one that only touches a cut, or lies on it, is counted once)."""

    polygon = np.asarray(polygon, dtype=float)
    back = np.asarray(back, dtype=float)
    offset = float(np.asarray(origin, dtype=float) @ back)
    x = polygon @ back - offset
    low, high = float(x.min()), float(x.max())
    inside = [float(c) for c in xs if low + _ON < c < high - _ON]
    if not inside:
        return [polygon]
    pieces = []
    edges = [-np.inf] + inside + [np.inf]
    for below, above in zip(edges[:-1], edges[1:]):
        piece = polygon
        if np.isfinite(below):
            piece = _clip(piece, back, below + offset, keep_below=False)
        if len(piece) and np.isfinite(above):
            piece = _clip(piece, back, above + offset, keep_below=True)
        if len(piece) >= 3:
            pieces.append(piece)
    return pieces
