# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The forces of the loads on the toppling blocks of a joint, in the section of the slope (spec 008, RF-6, RF-10,
RF-13, RF-14, RF-15; plan, «Fuerzas del vuelco»; R01-02, the point of a point load).

Per metre of slope, in the section of spec 006 (x horizontal into the slope from the toe, z up; u along the base of
the blocks into the slope, v along the joints). The direction d̂ of a load is projected on the section: its component
along the horizontal into the slope and its vertical one (the component along the crest does no work in a section).
Every force enters the toppling through the external forces of each block (spec 006, RF-15), with its point; in the
toppling all forces are external forces of the block, whatever the model of a pressure (the help of the reference:
«All forces in a Toppling Analysis are considered Active»).

- **A pressure** p acts only on the tops of the blocks («the distributed loading on each block is resolved into a
  single line load and then treated as a force acting at the midpoint of the block's top surface», the theory of the
  program of reference for toppling): each block takes p times the part of its width Δx that lies under the loaded
  face, at the middle of that part; the crest block splits its width in two halves, the front one for the slope face
  and the rear one for the upper face (decision 5 of the spec).
- **A point load** of F kN is F / L kN per metre (L the length of the slope; 25 m with an automatic length, R01-25),
  on the stepped outline of the blocks (R01-02; ``TopplingSection.outline``): on the slope face, at the level H − h above the
  toe (h its height below the crest), the point of the outline a horizontal line meets first, on the top of a block or
  on the exposed part of its joint; on the upper face, straight below the point d behind the crest (horizontally), the
  point of the outline a vertical line meets first. That is where the program of reference applies them: its batch
  results of the toppling tutorial on slope design and of problems 7 and 8 of its verification manual come out to
  1e-7 with it, and 0.3 to 3.4 % apart with the top of the block under the point that this program used before. A
  point below the toe, off the outline or on the rock of a step of the base is left out and said (RF-14).
- **The seismic load**: k · W of each block at its centre of gravity (Hoek and Bray 1981), W its design weight.

Each force takes the partial factor of the design standard (RF-15), as in the wedge (``core.loads.blocks``).

Units: lengths and coordinates in m, pressures in kPa, forces in kN per metre of slope.
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np
from ogr_coreblock.design import DesignStandard

from ogr_suprablock.core.loads.blocks import load_direction, load_factor, seismic_acceleration
from ogr_suprablock.core.loads.model import SLOPE_FACE, UPPER_FACE, Loads, PointLoad

#: under this (relative to the spacing) a length is none
_TINY = 1e-12


class LoadForce(NamedTuple):
    """A force of a load on one block, kN/m: its ``kind`` (``"pressure"``, ``"point_load"`` or ``"seismic"``), its
    components in the section and its point."""

    kind: str
    fx: float
    fz: float
    x: float
    z: float


class TopplingLoads(NamedTuple):
    """The forces of each block, and the point loads left out (rows from 1)."""

    forces: list[list[LoadForce]]
    ignored: list[int]


def _in_section(unit, back) -> tuple[float, float]:
    """The components (x into the slope, z up) of a 3D vector."""

    unit = np.asarray(unit, dtype=float)
    return float(unit @ np.asarray(back, dtype=float)), float(unit[2])


def _tan(degrees: float) -> float:
    return math.tan(math.radians(degrees))


def point_position(section, load: PointLoad) -> tuple[int, float, float] | None:
    """The block of a point load and its point (x, z) in the section, on the stepped outline of the blocks (R01-02):
    at its level on the slope face, straight below it on the upper face; None when it falls on no block (RF-13,
    RF-14)."""

    if load.face == SLOPE_FACE:
        z = section.height - load.height_below_crest
        found = section.outline_at_level(z) if z >= 0.0 else None
    else:
        crest_x = section.height / _tan(section.face_angle)
        found = section.outline_below(crest_x + load.distance_from_crest)
    if found is None or found[0] is None:
        return None
    return found


def toppling_loads(loads: Loads | None, section, weights, back, facing, length: float,
                   standard: DesignStandard, geometry=None) -> TopplingLoads:
    """The forces of ``loads`` on the blocks of ``section`` (spec 006's ``TopplingSection``), with their design
    ``weights`` (kN/m), the horizontal unit vectors ``back`` (into the slope) and ``facing`` (out of it) of the slope
    (spec 002), the ``length`` of the slope (m; 25 with an automatic one, review R01-25) and the design ``standard``."""

    count = len(section.heights)
    forces: list[list[LoadForce]] = [[] for _ in range(count)]
    if loads is None or not loads.has_forces():
        return TopplingLoads(forces, [])
    dx = section.spacing
    # the pressures on the tops (RF-6)
    for face, pressure in loads.pressures():
        value = pressure.pressure * load_factor(pressure.action, pressure.effect, standard)
        fx, fz = _in_section(load_direction(pressure, face, geometry), back)  # R01-25: or normal
        for i in range(count):
            cut = (i + 0.5) * dx if i == section.crest_block else section.crest_u
            lo, hi = ((i * dx, min((i + 1) * dx, cut)) if face == SLOPE_FACE else (max(i * dx, cut), (i + 1) * dx))
            if hi - lo > _TINY * dx:
                x, z = section.to_section(0.5 * (lo + hi), section.top(i))
                forces[i].append(LoadForce("pressure", value * (hi - lo) * fx, value * (hi - lo) * fz, x, z))
    # the point loads, per metre, on the stepped outline of the blocks (RF-13, RF-14; R01-02)
    ignored = []
    for row, load in enumerate(loads.point_loads, start=1):
        found = point_position(section, load)
        if found is None:
            ignored.append(row)
            continue
        block, x, z = found
        value = load.magnitude * load_factor(load.action, load.effect, standard) / length
        fx, fz = _in_section(load_direction(load, load.face, geometry), back)
        forces[block].append(LoadForce("point_load", value * fx, value * fz, x, z))
    # the seismic load at the centre of gravity (RF-10)
    acceleration = seismic_acceleration(loads, facing, standard)
    if np.any(acceleration):
        ax, az = _in_section(acceleration, back)
        for i, (height, weight) in enumerate(zip(section.heights, weights)):
            x, z = section.to_section((i + 0.5) * dx, section.base_level(i) + 0.5 * height)
            forces[i].append(LoadForce("seismic", ax * weight, az * weight, x, z))
    return TopplingLoads(forces, ignored)


def toppling_moment(section, i: int, force: LoadForce) -> float:
    """The moment of a force on block i about the lower corner of its base on the side of the face, toppling
    positive, kN·m/m: what makes a load favourable in the toppling («an action is favorable if it overall produces a
    resisting moment», the theory of the program of reference for toppling; B11, RF-20)."""

    a = math.radians(section.base_angle)
    u, v = force.x * math.cos(a) + force.z * math.sin(a), -force.x * math.sin(a) + force.z * math.cos(a)
    fu, fv = force.fx * math.cos(a) + force.fz * math.sin(a), -force.fx * math.sin(a) + force.fz * math.cos(a)
    return (u - i * section.spacing) * fv - (v - section.base_level(i)) * fu
