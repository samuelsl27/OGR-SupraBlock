# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The water force on the faces of the blocks of the wedge and the planar failure (spec 007, RF-6, RF-7, RF-9 to
RF-12, RF-14, RF-25; plan, «Cuña y plana»).

The faces of a batch of blocks of OGR-CoreBlock 004 are turned into polygons (``face_polygons`` of OGR-CoreBlock
007) and each takes, by the role of its half-space:

- a joint (joint 1, joint 2, the basal joint, the plane of the planar failure) whose property applies the
  groundwater, and the tension crack when its box is ticked: the groundwater of the method (RF-9 to RF-12);
- the slope face and the upper face: the ponded water, when it is applied (RF-6). The joints and the crack do not
  take it: the faces are impermeable (RF-7), unless the ponded water enters the joints (review R02-10, RF-2): then
  they take the pressure of ``open_joints``;
- the planes that only clip the block (the sides of the planar block): nothing.

The force of each polygon is the integral of the pressure against its outward normal, into the block (``water_force``
of OGR-CoreBlock 007, exact for a pressure given at the vertices and cut at u ≥ 0). With the phreatic surface each
polygon is first cut by the vertical planes of the points of the surface (decision 9), so that the pressure is linear
on every piece and the integral stays exact. The sum is the water force the failure adds to the active forces (RF-14),
after the factor of its design standard.

«Percent filled» (review R01-30) gives each block its own diagram, from its own vertices, so that it follows every
block and every sample: z_T the elevation of the toe of the block (its lowest vertex), H its height, p the percent / 100
and γ = γw · Hu.

- **Planar failure** (Hoek and Bray 1981, ch. 7; Hoek 2007, ch. 7; Wyllie and Mah 2004, ch. 6): a pressure law in
  elevation on the plane and the crack. At mid-height u = γ · min(z − z_T, Zw − (z − z_T)) with Zw = p · H; at the toe
  u = γ · (Zw − (z − z_T)); at the base of the crack, with Zt = p · Hc (Hc the height of the face of the crack, z_B its
  base), u = γ · (Zt − (z − z_B)) on the crack and linear from 0 at the toe to γ · Zt at z_B on the plane. Each face
  is cut by the horizontal planes of the bends of its law and integrated exactly, piece by piece.
- **Wedge** (Hoek and Bray 1981, ch. 8, «filled fissures»): the pressure is nil on the traces of the faces on the free
  faces and largest at one point; on each face its diagram is a pyramid, whose volume is the area times a third of
  the largest pressure wherever that point is. Filled to p, the water is the upper face brought towards the point of
  the peak in the ratio p (the toe at mid-height and at the toe, the base of the crack at its base); the faces under it
  take a third of the peak: γ · p · H / 2, γ · p · H or γ · p · D, D the depth of the base of the crack under the
  upper face. Full and without a crack it is the mean γw · H / 6 of Hoek and Bray.

Units: forces in kN, pressures in kPa, areas in m².
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from ogr_coreblock.water import face_polygons, water_force

from ogr_suprablock.core.water.model import (
    CRACK_BASE,
    CUSTOM_PRESSURE,
    MID_HEIGHT,
    PERCENT_FILLED,
    TOE,
    WATER_SURFACE,
    Water,
)
from ogr_suprablock.core.water.open_joints import open_joint_pieces
from ogr_suprablock.core.water.pressure import (
    _clip,
    cut_by_surface,
    groundwater_nominal,
    ponded_nominal,
    surface_points,
)

#: the roles of the half-spaces that are joints with strength (wedge and planar)
JOINT_ROLES = frozenset({"joint_1", "joint_2", "basal", "joint"})
CRACK_ROLE = "tension_crack"
#: the free faces of the slope, which the ponded water loads
FREE_ROLES = frozenset({"face", "upper_face"})
UPPER_ROLE = "upper_face"
#: the laws of «percent filled» (review R01-30): that of the wedge and that of the planar failure (plan, decision 5)
WEDGE_LAW, PLANAR_LAW = "wedge", "planar"
#: a height below this (m) is none
_FLAT = 1e-9
_UP = np.array([0.0, 0.0, 1.0])


@dataclass(frozen=True)
class BlockWater:
    """The water on N blocks of m half-spaces: ``total`` (N, 3), the force of all the water, kN; per half-space
    (N, m) the groundwater force ``joint_force`` (kN) and ``joint_pressure``, that force over the area of the
    face (kPa), on the joints and the crack; ``ponded`` (N, 3), the force of the ponded water, and per
    half-space ``ponded_force`` (kN) on the free faces."""

    total: np.ndarray
    joint_force: np.ndarray
    joint_pressure: np.ndarray
    ponded: np.ndarray
    ponded_force: np.ndarray


def _per_face(values: np.ndarray, half_space: np.ndarray, m: int) -> np.ndarray:
    """Values per polygon (N, F) summed per half-space (N, m) over the convex parts."""

    n = values.shape[0]
    out = np.zeros((n, m))
    np.add.at(out, (np.repeat(np.arange(n), values.shape[1]), half_space.reshape(-1)), values.reshape(-1))
    return out


def _surface_force(water: Water, slope, geometry, polygons: np.ndarray, wet: np.ndarray):
    """The force (N, F, 3) and its magnitude (N, F) of the groundwater of the phreatic surface on the wet polygons,
    each cut by the points of the surface and integrated piece by piece (decision 9)."""

    n, f = wet.shape
    xs, _ = surface_points(water)
    back, origin = np.asarray(geometry.back_vector, dtype=float), np.asarray(slope.origin, dtype=float)
    pieces, owners = [], []
    for case, face in zip(*np.nonzero(wet)):
        polygon = polygons[case, face]
        polygon = polygon[~np.isnan(polygon).any(axis=1)]
        if len(polygon) < 3:
            continue
        for piece in cut_by_surface(polygon, back, origin, xs):
            pieces.append(piece)
            owners.append((case, face))
    force = np.zeros((n, f, 3))
    magnitude = np.zeros((n, f))
    if not pieces:
        return force, magnitude
    width = max(len(p) for p in pieces)
    batch = np.full((1, len(pieces), width, 3), np.nan)
    for i, piece in enumerate(pieces):
        batch[0, i, :len(piece)] = piece
    pressure = groundwater_nominal(water, slope, geometry, batch)
    result = water_force(batch, np.where(np.isnan(pressure), 0.0, pressure))
    cases, faces = (np.array(index) for index in zip(*owners))
    np.add.at(force, (cases, faces), result.force[0])
    np.add.at(magnitude, (cases, faces), result.magnitude[0])
    return force, magnitude


def _finite(points: np.ndarray) -> np.ndarray:
    points = np.asarray(points, dtype=float).reshape(-1, 3)
    return points[np.isfinite(points).all(axis=1)]


def _batch_force(pieces: list[np.ndarray], pressures: list[np.ndarray], owners: list[tuple[int, int]], n: int, f: int):
    """The force (n, f, 3) and its magnitude (n, f) of ``pieces`` (convex polygons) with the nominal pressure at their
    vertices, each added to the polygon (case, face) that owns it (``water_force`` of OGR-CoreBlock 007)."""

    force = np.zeros((n, f, 3))
    magnitude = np.zeros((n, f))
    if not pieces:
        return force, magnitude
    width = max(len(p) for p in pieces)
    batch = np.full((1, len(pieces), width, 3), np.nan)
    pressure = np.zeros((1, len(pieces), width))
    for i, (piece, values) in enumerate(zip(pieces, pressures)):
        batch[0, i, :len(piece)] = piece
        pressure[0, i, :len(piece)] = values
    result = water_force(batch, pressure)
    cases, faces = (np.array(index) for index in zip(*owners))
    np.add.at(force, (cases, faces), result.force[0])
    np.add.at(magnitude, (cases, faces), result.magnitude[0])
    return force, magnitude


def planar_fill_level(peak: str, p: float, toe: float, height: float, crack) -> float | None:
    """The elevation the water «percent filled» reaches in a planar block (the module's docstring): p of its ``height``
    over its ``toe``, or p of the height of its crack over the base of the crack (``crack``: that base and that height;
    None without one: dry, None). The law of the calculation takes it, and the dialog says it (review R02-23, RF-4)."""

    if peak == CRACK_BASE:
        return None if crack is None else crack[0] + p * crack[1]
    return toe + p * height


def _planar_laws(peak: str, p: float, gamma: float, toe: float, height: float, crack) -> dict | None:
    """The knots (z, u) of the law of each kind of face of a planar block («joint», «crack»), or None when it is dry
    (review R01-30; the module's docstring). ``crack``: the elevation of its base and its height, or None."""

    surface = planar_fill_level(peak, p, toe, height, crack)
    if surface is None:
        return None
    if peak == CRACK_BASE:
        base, crack_height = crack
        level = p * crack_height
        if level <= _FLAT:
            return None
        top = gamma * level
        # the plane, linear in elevation from nil at the toe to the pressure of the crack at its base
        joint = ((toe, 0.0), (base, top)) if base - toe > _FLAT else ((base - 1.0, top), (base, top))
        return {"joint": joint, "crack": ((base, top), (surface, 0.0))}
    level = p * height
    if level <= _FLAT:
        return None
    if peak == TOE:
        law = ((toe, gamma * level), (surface, 0.0))
    else:  # MID_HEIGHT
        law = ((toe, 0.0), (toe + level / 2.0, gamma * level / 2.0), (surface, 0.0))
    return {"joint": law, "crack": law}


def _percent_filled_force(water: Water, roles, result, polygons: np.ndarray, half_space: np.ndarray, wet: np.ndarray,
                          planes, law: str):
    """The force (N, F, 3) and its magnitude (N, F) of the groundwater «percent filled» on the wet polygons of each block
    (review R01-30, RF-1): the law of the planar failure or that of the wedge (the module's docstring). ``planes``:
    the outward normals (N, m, 3) and the d (N, m) of the half-spaces of the blocks, for the upper face of each."""

    n, f = wet.shape
    groundwater = water.groundwater
    p = groundwater.percent / 100.0
    gamma = groundwater.unit_weight * groundwater.hu
    role_of = [roles[i] for i in half_space[0]] if f else []
    crack_faces = [k for k, role in enumerate(role_of) if role == CRACK_ROLE]
    normals, ds = (np.asarray(a, dtype=float) for a in planes)
    upper = roles.index(UPPER_ROLE)
    pieces, pressures, owners = [], [], []
    for case in range(n):
        faces = np.nonzero(wet[case])[0]
        if not len(faces) or p <= 0.0 or gamma <= 0.0:
            continue
        vertices = _finite(result.vertices[case])
        if not len(vertices):
            continue
        low = int(np.argmin(vertices[:, 2]))
        toe, height = float(vertices[low, 2]), float(vertices[:, 2].max() - vertices[low, 2])
        crack_points = _finite(polygons[case, crack_faces]) if crack_faces else np.zeros((0, 3))
        has_crack = len(crack_points) >= 3
        if law == PLANAR_LAW:
            crack = (float(crack_points[:, 2].min()), float(np.ptp(crack_points[:, 2]))) if has_crack else None
            laws = _planar_laws(groundwater.peak, p, gamma, toe, height, crack)
            if laws is None:
                continue
            for face in faces:
                polygon = _finite(polygons[case, face])
                if len(polygon) < 3:
                    continue
                knots = laws["crack" if role_of[face] == CRACK_ROLE else "joint"]
                zs, us = (np.array(v) for v in zip(*knots))
                for piece in cut_by_surface(polygon, _UP, np.zeros(3), zs):
                    pieces.append(piece)
                    pressures.append(np.interp(piece[:, 2], zs, us))
                    owners.append((case, face))
            continue
        # the wedge: the upper face of this block, as a unit normal and its d
        size = float(np.linalg.norm(normals[case, upper]))
        along, d = normals[case, upper] / size, float(ds[case, upper]) / size
        if groundwater.peak == CRACK_BASE:
            if not has_crack or along[2] <= _FLAT:
                continue
            centre = crack_points[int(np.argmin(crack_points[:, 2]))]
            largest = gamma * p * (d - float(along @ centre)) / along[2]  # p · D, D the depth under the upper face
        else:
            centre = vertices[low]
            largest = gamma * p * height * (0.5 if groundwater.peak == MID_HEIGHT else 1.0)
        if largest <= 0.0:
            continue
        level = float(along @ centre) + p * (d - float(along @ centre))  # the upper face brought to the peak, ratio p
        for face in faces:
            polygon = _finite(polygons[case, face])
            if len(polygon) < 3:
                continue
            piece = _clip(polygon, along, level, keep_below=True)
            if len(piece) >= 3:
                pieces.append(piece)
                pressures.append(np.full(len(piece), largest / 3.0))  # the mean of the pyramid
                owners.append((case, face))
    return _batch_force(pieces, pressures, owners, n, f)


def block_water(water: Water, slope, geometry, roles, result, joint_apply, joint_pressure, planes=None,
                law: str = WEDGE_LAW) -> BlockWater:
    """The water on the blocks of ``result`` (a ``BlockResult`` of OGR-CoreBlock 004 of N blocks whose half-spaces
    have the ``roles``), on ``slope`` and its ``geometry``. ``joint_apply`` (N, m) says, for the half-spaces that are
    joints, whether their property applies the groundwater, and ``joint_pressure`` (N, m) their custom pressure
    (kPa); the crack takes those of ``water`` (RF-4, RF-11, RF-12). With «percent filled» (review R01-30) ``planes``
    gives the half-spaces of the blocks (outward normals (N, m, 3) and d (N, m)) and ``law`` the failure: «wedge» or
    «planar»."""

    m = len(roles)
    polygons_result = face_polygons(result.vertices, result.faces)
    polygons = polygons_result.polygons
    half_space = polygons_result.half_space
    n, f = half_space.shape
    zero = np.zeros((n, m))
    joint_apply = np.asarray(joint_apply, dtype=bool).reshape(n, m)
    joint_pressure = np.asarray(joint_pressure, dtype=float).reshape(n, m)
    role_of = np.array([roles[i] for i in half_space[0]]) if f else np.array([], dtype=str)

    # the faces the groundwater reaches (RF-12)
    is_joint = np.isin(role_of, list(JOINT_ROLES))
    is_crack = role_of == CRACK_ROLE
    wet = (is_joint[None, :] & np.take_along_axis(joint_apply, half_space, axis=1)) | \
        (is_crack[None, :] & water.tension_crack.apply)
    joint_vectors = np.zeros((n, f, 3))
    joint_magnitude = np.zeros((n, f))
    if water.pond_enters_joints() and wet.any():  # review R02-10: one water, in the joints and in front of the slope
        constant = np.where(is_crack[None, :], water.tension_crack.pressure,
                            np.take_along_axis(joint_pressure, half_space, axis=1))
        joint_vectors, joint_magnitude = _batch_force(
            *open_joint_pieces(water, slope, geometry, roles, result.vertices, polygons, wet, constant, planes), n, f)
    elif water.has_joint_water() and wet.any():
        if water.groundwater.method == CUSTOM_PRESSURE:  # RF-11: constant on each face
            constant = np.where(is_crack[None, :], water.tension_crack.pressure,
                                np.take_along_axis(joint_pressure, half_space, axis=1))
            found = water_force(polygons, np.broadcast_to(constant[..., None], polygons.shape[:-1]), wet=wet)
            joint_vectors, joint_magnitude = found.force, found.magnitude
        elif water.groundwater.method == WATER_SURFACE:  # RF-10, decision 9
            joint_vectors, joint_magnitude = _surface_force(water, slope, geometry, polygons, wet)
        elif water.groundwater.method == PERCENT_FILLED:  # review R01-30, RF-1
            if planes is None:
                raise ValueError("«percent filled» needs the half-spaces of the blocks")
            joint_vectors, joint_magnitude = _percent_filled_force(water, roles, result, polygons, half_space, wet,
                                                                   planes, law)
        else:  # RF-9: by elevation, the pressure at the vertices
            pressure = groundwater_nominal(water, slope, geometry, polygons)
            found = water_force(polygons, np.where(np.isnan(pressure), 0.0, pressure), wet=wet)
            joint_vectors, joint_magnitude = found.force, found.magnitude
    joint_vectors = np.nan_to_num(joint_vectors)
    joint_magnitude = np.nan_to_num(joint_magnitude)

    # the ponded water on the free faces (RF-6, RF-7)
    ponded_vectors = np.zeros((n, f, 3))
    ponded_magnitude = np.zeros((n, f))
    pressure = ponded_nominal(water, slope, polygons)
    free = np.broadcast_to(np.isin(role_of, list(FREE_ROLES))[None, :], (n, f))
    if pressure is not None and free.any():
        found = water_force(polygons, np.where(np.isnan(pressure), 0.0, pressure), wet=free)
        ponded_vectors, ponded_magnitude = np.nan_to_num(found.force), np.nan_to_num(found.magnitude)

    joint_force = _per_face(joint_magnitude, half_space, m) if f else zero
    area = np.asarray(result.face_area, dtype=float).reshape(n, m)
    with np.errstate(invalid="ignore", divide="ignore"):
        joint_pressure_mean = np.where(area > 0.0, joint_force / np.where(area > 0.0, area, 1.0), 0.0)
    ponded = ponded_vectors.sum(axis=1)
    return BlockWater(total=joint_vectors.sum(axis=1) + ponded, joint_force=joint_force,
                      joint_pressure=joint_pressure_mean, ponded=ponded,
                      ponded_force=_per_face(ponded_magnitude, half_space, m) if f else zero)
