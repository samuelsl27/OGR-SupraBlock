# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The numbers of the joints and the combinations each failure tries (spec 003, RF-7, RF-12, RF-13,
RF-15 to RF-17; plan, «Combinaciones en `core/joints/combinations.py`»).

- **Numbers** (RF-7): every orientation, from 1, in the order of the sets and their rows, the
  excluded sets too, so that excluding one renumbers nothing.
- **Wedge** (RF-12, RF-13): with one set in the analysis, every pair of its orientations; with several,
  every pair of orientations of different sets (the help of the reference program and that of its
  wedge program, decision 1 of spec 003). Two parallel planes make no wedge (their line of intersection
  is the ``PARALLEL`` code of ``intersection_line``, OGR-CoreBlock 002).
- **Planar** (RF-15): each orientation of a set in the analysis whose dip direction is within the
  lateral limits of sliding of its set from the direction of the face; **toppling** (RF-16): within its
  lateral limits of toppling from the opposite one, with the spacing and the base property of its set.
  The limits are empirical, 20° to 30° (Goodman 1980; Hudson and Harrison 1997), closed (decision 2),
  and the angle between two directions is |``azimuth_difference``| of OGR-CoreBlock 002.

The **direction of the face** is the azimuth of its outward normal in plan (spec 002): its dip
direction, or the opposite one when it overhangs. When the slope has no direction (its faces make no
slope, spec 002 RF-17) the planar and the toppling try nothing and say why.

What is not tried carries its reason (RF-17); specs 004 to 006 add theirs to the same lists.

Units: angles in degrees, the spacing in m.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, replace

import numpy as np
from ogr_coreblock.orientation import azimuth_difference, intersection_line, plane_normal

from ogr_suprablock.core.joints.model import Joints
from ogr_suprablock.core.messages import Said, say
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Slope


@dataclass(frozen=True)
class NumberedJoint:
    """An orientation with its number (RF-7): the key of its set, its row there, its plane and its
    property."""

    number: int
    family: str
    row: int
    dip: float
    dip_direction: float
    property: str


@dataclass(frozen=True)
class Skipped:
    """A joint or a pair not tried, and why."""

    joints: tuple[int, ...]
    reason: Said


@dataclass(frozen=True)
class TopplingJoint:
    """A joint tried for toppling with the spacing (m) and the base property of its set (RF-16)."""

    joint: int
    spacing: float
    base_property: str


@dataclass(frozen=True)
class Combinations:
    """What each failure tries and what it does not, with the reason; ``reference``: the direction of
    the face (degrees), None when the slope has none; ``problems``: those of the slope then."""

    numbers: tuple[NumberedJoint, ...]
    wedge: tuple[tuple[int, int], ...]
    wedge_skipped: tuple[Skipped, ...]
    planar: tuple[int, ...]
    planar_skipped: tuple[Skipped, ...]
    toppling: tuple[TopplingJoint, ...]
    toppling_skipped: tuple[Skipped, ...]
    reference: float | None
    problems: tuple[Said, ...] = ()

    def as_dict(self) -> dict:
        """JSON-able, for the API (English reasons)."""

        def skipped(items, key):
            return [{key: list(s.joints) if key == "joints" else s.joints[0], "reason": s.reason.as_dict()}
                    for s in items]

        return {
            "numbers": [{"number": n.number, "family": n.family, "row": n.row, "dip": n.dip,
                         "dip_direction": n.dip_direction, "property": n.property} for n in self.numbers],
            "wedge": {"tested": [list(p) for p in self.wedge], "skipped": skipped(self.wedge_skipped, "joints")},
            "planar": {"reference": self.reference, "tested": list(self.planar),
                       "skipped": skipped(self.planar_skipped, "joint")},
            "toppling": {"reference": None if self.reference is None else (self.reference + 180.0) % 360.0,
                         "tested": [{"joint": t.joint, "spacing": t.spacing, "base_property": t.base_property}
                                    for t in self.toppling],
                         "skipped": skipped(self.toppling_skipped, "joint")},
            "problems": [p.as_dict() for p in self.problems],
        }


def restricted(combos: Combinations, pairs=None, joints=None) -> Combinations:
    """``combos`` with only the wedge ``pairs`` and the planar and toppling ``joints`` given (None: all of them): what a
    sensitivity analysis computes, the block it follows (spec 011, plan «Solo la combinación del bloque»)."""

    changes = {}
    if pairs is not None:
        pairs = {tuple(p) for p in pairs}
        changes.update(wedge=tuple(p for p in combos.wedge if p in pairs),
                       wedge_skipped=tuple(s for s in combos.wedge_skipped if tuple(s.joints) in pairs))
    if joints is not None:
        joints = set(joints)
        changes.update(planar=tuple(n for n in combos.planar if n in joints),
                       planar_skipped=tuple(s for s in combos.planar_skipped if s.joints[0] in joints),
                       toppling=tuple(t for t in combos.toppling if t.joint in joints),
                       toppling_skipped=tuple(s for s in combos.toppling_skipped if s.joints[0] in joints))
    return replace(combos, **changes) if changes else combos


def _angle(value: float) -> str:
    """An angle as a message writes it: to the thousandth, no trailing zeros."""

    return f"{round(value, 3):g}"


def face_direction(slope: Slope) -> tuple[float | None, tuple[Said, ...]]:
    """The azimuth the face looks to (its outward normal in plan, spec 002), or None and why."""

    geometry = slope_geometry(slope)
    if geometry.problems:
        return None, geometry.problems
    # the upward normal of a plane points to its dip direction in plan (OGR-CoreBlock 002): written
    # from the datum, not from the vector, so that 185° stays 185° to the last bit
    face = slope.face
    return (face.dip_direction + (180.0 if face.overhanging else 0.0)) % 360.0, ()


def _within(numbers, directions, limits, reference: float, out: list, skipped: list) -> list[int]:
    """The joints whose direction is within their limits of ``reference``; the others in ``skipped``."""

    differences = np.abs(azimuth_difference(reference, np.asarray(directions, dtype=float)).angle)
    kept = []
    for number, difference, limit in zip(numbers, differences, limits):
        if difference <= limit:
            kept.append(number)
        else:
            skipped.append(Skipped((number,), say("combination.outside_limits", joint=number,
                                                  angle=_angle(float(difference)), reference=_angle(reference),
                                                  limits=_angle(limit))))
    out.extend(kept)
    return kept


def combinations(slope: Slope, joints: Joints) -> Combinations:
    """The numbers and the combinations of ``joints`` on ``slope`` (values in range)."""

    numbers, by_set = [], []
    for number, index, row in joints.numbered():
        family = joints.families[index]
        orientation = family.orientations[row]
        numbers.append(NumberedJoint(number, family.key, row, orientation.dip, orientation.dip_direction,
                                     orientation.property))
    first = 1
    for family in joints.families:
        if family.included:
            by_set.append(list(range(first, first + len(family.orientations))))
        first += len(family.orientations)

    # the wedge: the pairs of one set, or across sets (RF-12, RF-13)
    if len(by_set) == 1:
        pairs = list(itertools.combinations(by_set[0], 2))
    else:
        pairs = sorted((a, b) if a < b else (b, a) for one, other in itertools.combinations(by_set, 2)
                       for a in one for b in other)
    wedge, wedge_skipped = [], []
    if pairs:
        tried = np.array(pairs) - 1
        dips = np.array([n.dip for n in numbers])
        directions = np.array([n.dip_direction for n in numbers])
        normals = plane_normal(dips, directions).vector
        valid = intersection_line(normals[tried[:, 0]], normals[tried[:, 1]]).valid
        for (a, b), ok in zip(pairs, valid):
            if ok:
                wedge.append((a, b))
            else:
                wedge_skipped.append(Skipped((a, b), say("combination.parallel", first=a, second=b)))

    # planar and toppling, within the lateral limits of each set (RF-15, RF-16)
    reference, problems = face_direction(slope)
    planar, planar_skipped, toppling, toppling_skipped = [], [], [], []
    if reference is not None:
        opposite = (reference + 180.0) % 360.0
        first = 1
        for family in joints.families:
            count = len(family.orientations)
            if family.included and count:
                members = list(range(first, first + count))
                directions = [o.dip_direction for o in family.orientations]
                _within(members, directions, [family.planar_lateral_limits] * count, reference, planar,
                        planar_skipped)
                kept = _within(members, directions, [family.toppling_lateral_limits] * count, opposite, [],
                               toppling_skipped)
                toppling.extend(TopplingJoint(n, family.toppling_spacing, family.base_property) for n in kept)
            first += count
    order = (lambda s: s.joints)
    return Combinations(tuple(numbers), tuple(wedge), tuple(wedge_skipped), tuple(sorted(planar)),
                        tuple(sorted(planar_skipped, key=order)), tuple(sorted(toppling, key=lambda t: t.joint)),
                        tuple(sorted(toppling_skipped, key=order)), reference, problems)
