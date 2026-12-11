# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The water force on the faces of the blocks of the wedge and the planar failure (spec 007, RF-6, RF-7, RF-9 to
RF-12, RF-14, RF-25; plan, «Cuña y plana»).

The faces of a batch of blocks of OGR-CoreBlock 004 are turned into polygons (``face_polygons`` of OGR-CoreBlock
007) and each takes, by the role of its half-space:

- a joint (joint 1, joint 2, the basal joint, the plane of the planar failure) whose property applies the
  groundwater, and the tension crack when its box is ticked: the groundwater of the method (RF-9 to RF-12);
- the slope face and the upper face: the ponded water, when it is applied (RF-6). The joints and the crack never
  take it: the faces are impermeable (RF-7);
- the planes that only clip the block (the sides of the planar block): nothing.

The force of each polygon is the integral of the pressure against its outward normal, into the block (``water_force``
of OGR-CoreBlock 007, exact for a pressure given at the vertices and cut at u ≥ 0). With the phreatic surface each
polygon is first cut by the vertical planes of the points of the surface (decision 9), so that the pressure is linear
on every piece and the integral stays exact. The sum is the water force the failure adds to the active forces (RF-14),
after the factor of its design standard.

Units: forces in kN, pressures in kPa, areas in m².
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from ogr_coreblock.water import face_polygons, water_force

from ogr_suprablock.core.water.model import CUSTOM_PRESSURE, WATER_SURFACE, Water
from ogr_suprablock.core.water.pressure import (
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


def block_water(water: Water, slope, geometry, roles, result, joint_apply, joint_pressure) -> BlockWater:
    """The water on the blocks of ``result`` (a ``BlockResult`` of OGR-CoreBlock 004 of N blocks whose half-spaces
    have the ``roles``), on ``slope`` and its ``geometry``. ``joint_apply`` (N, m) says, for the half-spaces that are
    joints, whether their property applies the groundwater, and ``joint_pressure`` (N, m) their custom pressure
    (kPa); the crack takes those of ``water`` (RF-4, RF-11, RF-12)."""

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
    if water.has_joint_water() and wet.any():
        if water.groundwater.method == CUSTOM_PRESSURE:  # RF-11: constant on each face
            constant = np.where(is_crack[None, :], water.tension_crack.pressure,
                                np.take_along_axis(joint_pressure, half_space, axis=1))
            found = water_force(polygons, np.broadcast_to(constant[..., None], polygons.shape[:-1]), wet=wet)
            joint_vectors, joint_magnitude = found.force, found.magnitude
        elif water.groundwater.method == WATER_SURFACE:  # RF-10, decision 9
            joint_vectors, joint_magnitude = _surface_force(water, slope, geometry, polygons, wet)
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
