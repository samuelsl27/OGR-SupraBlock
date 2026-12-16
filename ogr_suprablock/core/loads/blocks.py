# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The forces of the loads on the blocks of the wedge and the planar failure (spec 008, RF-5, RF-8 to RF-10, RF-12,
RF-15; plan, «Fuerzas de la cuña y la plana»).

All of them act through the centre of gravity of the block, as OGR-CoreBlock 006 takes every force (Hoek and Bray
1981; Wyllie and Mah 2004):

- **a pressure** p on the slope face or on the upper face: the force p · A · d̂, A the area of that face of the block
  (none if it has not got it) and d̂ the direction of the load; active (it joins the resultant active force) or
  passive (it adds to the resisting force) by its model (RF-5);
- **a point load** of magnitude F: F · d̂ on every block that has the face it is applied to, always active, as an
  active bolt of the same direction and capacity (RF-12; spec 009);
- d̂ is the trend and plunge of the load, or the normal of its face towards the rock (review R01-25, RF-1);
- **the seismic load**: k · W in its direction (RF-8 to RF-10), W the design weight the equilibrium takes, as
  OGR-CoreBlock 006 forms it (A = W + active + k W d̂).

Each force takes the partial factor of the design standard of the project (OGR-CoreBlock 009): a pressure or a point
load that of its class (``design_load``), the seismic load that of the seismic coefficient (``design_seismic``; RF-15).

Units: areas in m², pressures in kPa, forces and weights in kN.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np
from ogr_coreblock.design import DesignStandard, LoadAction, LoadEffect, design_load, design_seismic

from ogr_suprablock.core.loads.model import ACTIONS, EFFECTS, NORMAL, PASSIVE, SLOPE_FACE, Loads
from ogr_suprablock.core.messages import Said, say

#: the face of a load → the role of the half-space of the block (specs 004 and 005)
ROLES = {SLOPE_FACE: "face", "upper_face": "upper_face"}
#: a face with less area than this, relative to the largest face of the block, is no face of it
_NO_FACE = 1e-9

_ACTION = {"permanent": LoadAction.PERMANENT, "variable": LoadAction.VARIABLE}
_EFFECT = {"unfavourable": LoadEffect.UNFAVOURABLE, "favourable": LoadEffect.FAVOURABLE, "neutral": LoadEffect.NEUTRAL}
assert set(_ACTION) == set(ACTIONS) and set(_EFFECT) == set(EFFECTS)


class BlockLoads(NamedTuple):
    """The design forces of the loads on a batch of blocks, kN (N, 3): ``active`` and ``passive`` as the equilibrium
    takes them, and by kind: the pressures of model active (``pressure``) and passive (``passive``), the point loads
    and the seismic load."""

    active: np.ndarray
    passive: np.ndarray
    pressure: np.ndarray
    point_loads: np.ndarray
    seismic: np.ndarray


def load_factor(action: str, effect: str, standard: DesignStandard) -> float:
    """The partial factor of a load of this class in ``standard`` (OGR-CoreBlock 009, EN 1997-1 table A.3)."""

    found = design_load(np.array([[1.0, 0.0, 0.0]]), np.array([int(_ACTION[action])]),
                        np.array([int(_EFFECT[effect])]), standard)
    return float(found.value[0, 0])


def load_direction(item, face: str, geometry=None) -> np.ndarray:
    """The unit direction (east, north, up) of the force of a pressure or a point load ``item`` on ``face``: its trend
    and plunge, or the normal of the face towards the rock with the orientation «normal» (review R01-25, RF-1), which
    needs the ``geometry`` of the slope (spec 002)."""

    if getattr(item, "orientation", None) == NORMAL:
        if geometry is None:
            raise ValueError("a load normal to its face needs the geometry of the slope")
        from ogr_suprablock.core.slope.geometry import inward_normal

        return inward_normal(geometry, face)
    return item.unit()


def seismic_factor(standard: DesignStandard) -> float:
    """The partial factor of the seismic coefficient in ``standard`` (``design_seismic`` of 1: the coefficient itself
    may be negative, RF-8)."""

    return float(design_seismic(np.array([1.0]), standard).value[0])


def seismic_acceleration(loads: Loads, facing, standard: DesignStandard) -> np.ndarray:
    """The design seismic force per unit weight (east, north, up), without unit."""

    if loads.seismic.is_null():
        return np.zeros(3)
    return seismic_factor(standard) * loads.seismic.acceleration(facing)


def loads_on_blocks(loads: Loads | None, facing, roles, face_area, weight, standard: DesignStandard,
                    geometry=None) -> BlockLoads:
    """The forces of ``loads`` on a batch of N blocks: ``facing`` the horizontal unit vector towards where the slope
    faces (spec 002), ``roles`` the role of each half-space of the blocks, ``face_area`` (N, m) their areas (m²),
    ``weight`` (N,) their design weights (kN); ``geometry`` that of the slope, for the loads normal to a face."""

    area = np.asarray(face_area, dtype=float)
    n = area.shape[0]
    zero = np.zeros((n, 3))
    if loads is None or not loads.has_forces():
        return BlockLoads(zero, zero, zero, zero, zero)
    largest = area.max(axis=1) if area.size else np.zeros(n)

    def area_of(face: str) -> np.ndarray:
        role = ROLES[face]
        if role not in roles:
            return np.zeros(n)
        values = area[:, list(roles).index(role)]
        return np.where(values > _NO_FACE * largest, values, 0.0)

    active, passive = zero.copy(), zero.copy()
    for face, pressure in loads.pressures():
        force = (pressure.pressure * load_factor(pressure.action, pressure.effect, standard)) * \
            area_of(face)[:, None] * load_direction(pressure, face, geometry)[None, :]
        if pressure.model == PASSIVE:
            passive += force
        else:
            active += force
    points = zero.copy()
    for load in loads.point_loads:
        on = area_of(load.face) > 0.0
        points[on] += load.magnitude * load_factor(load.action, load.effect, standard) * \
            load_direction(load, load.face, geometry)
    seismic = np.asarray(weight, dtype=float).reshape(n)[:, None] * seismic_acceleration(loads, facing, standard)[None, :]
    return BlockLoads(active + points + seismic, passive, active, points, seismic)


def favours(force, trend: float, plunge: float) -> bool:
    """Whether ``force`` (kN, 3) pushes against the movement of a block whose direction of movement is (``trend``,
    ``plunge``) in degrees (B11; RF-20)."""

    import math

    force = np.asarray(force, dtype=float)
    size = float(np.linalg.norm(force))
    if not (math.isfinite(trend) and math.isfinite(plunge)) or size == 0.0:
        return False
    t, p = math.radians(trend), math.radians(plunge)
    movement = np.array([math.sin(t) * math.cos(p), math.cos(t) * math.cos(p), -math.sin(p)])
    return float(force @ movement) < -1e-9 * size


def cancelled_loads(loads: Loads | None, standard: DesignStandard) -> list[Said]:
    """The loads of ``loads`` that ``standard`` makes nil, its partial factor 0 (review R01-25, RF-3): with the
    Eurocode 7 a variable favourable load (EN 1997-1, table A.3, γQ = 0), or what a standard of the user says. A
    pressure applied, a point load and the seismic load; one that is nil already is not said."""

    if loads is None:
        return []
    from ogr_suprablock.core.project.sections import standard_name

    out = []
    name = standard_name(standard)
    for face, pressure in loads.pressures():
        if pressure.pressure != 0.0 and load_factor(pressure.action, pressure.effect, standard) == 0.0:
            out.append(say(f"loads.cancelled_{face}", standard=name))
    for number, load in enumerate(loads.point_loads, start=1):
        if load.magnitude != 0.0 and load_factor(load.action, load.effect, standard) == 0.0:
            out.append(say("loads.cancelled_point_load", standard=name, number=number))
    if not loads.seismic.is_null() and seismic_factor(standard) == 0.0:
        out.append(say("loads.cancelled_seismic", standard=name))
    return out


def project_cancelled_loads(project) -> list[Said]:
    """:func:`cancelled_loads` of ``project``: its loads and its design standard."""

    return cancelled_loads(project.section("loads"), project.section("settings").design_standard)
