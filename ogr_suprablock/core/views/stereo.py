# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the stereonet shows (spec 010, RF-19 to RF-21; plan, «Estereográfica»), as plain data the window turns into
the ``StereonetData`` of OGR-CoreBlock 014.

- The slope face, the upper face and the tension crack (if there is one).
- Each numbered joint (spec 003) once, named by its number and the failures that try it («Joint 1 - Wedge, Planar»),
  with its set (the colour of its pole), failed when a block of one of those failures that uses it and passes the filter
  of results has a factor of safety under 1 (RF-14, RF-20).
- The line of intersection of each pair of joints that forms a wedge passing the filter, failed likewise.
- The sliding direction of the block in view of each failure (the window highlights it).
- With the kinematic limits (RF-21, decision 3): the lateral limits of planar sliding and of toppling as radial
  traces at the direction the face looks to ± each limit given to the sets (for the planar failure the dip direction of
  the plane must fall between them; for toppling the pole), and the friction cone of each joint property with a
  friction angle (Markland's test, Wyllie and Mah 2004, §2.6: the friction angle of Mohr-Coulomb, the residual one of
  Barton-Bandis).
"""

from __future__ import annotations

from typing import Mapping

from ogr_suprablock.core.joints.combinations import combinations
from ogr_suprablock.core.views.filters import passing

#: the failures, by their English name (a key of ``tr()``)
NAMES = {"wedge": "Wedge", "planar": "Planar", "toppling": "Toppling"}


def _failed(row: Mapping) -> bool:
    fs = row.get("fs")
    return fs is not None and fs < 1.0


def stereo_data(project, results: Mapping[str, Mapping | None], active=None, viewed: Mapping[str, Mapping] | None = None,
                ctx: Mapping | None = None) -> dict:
    """The planes, intersections, lines and cones of the stereonet. ``results``: failure → its current result (or
    None); ``active``: the filter applied; ``viewed``: failure → the row in view."""

    slope, joints = project.section("slope"), project.section("joints")
    face, upper, crack = slope.face, slope.upper_face, slope.tension_crack
    planes = [{"key": "face", "role": "face", "number": None, "analyses": (), "dip": face.dip,
               "dip_direction": face.dip_direction, "family": None, "failures": {}},
              {"key": "upper_face", "role": "upper_face", "number": None, "analyses": (), "dip": upper.dip,
               "dip_direction": upper.dip_direction, "family": None, "failures": {}}]
    if crack.exists:
        planes.append({"key": "tension_crack", "role": "tension_crack", "number": None, "analyses": (),
                       "dip": crack.dip, "dip_direction": crack.dip_direction, "family": None, "failures": {}})
    combos = combinations(slope, joints)
    # the failures that use each joint: those that form a block with it, or, without a result, those that try it
    from ogr_suprablock.core.views.columns import rows

    used: dict[str, set[int]] = {}
    for analysis in NAMES:
        found = rows(analysis, results.get(analysis))
        if results.get(analysis):
            used[analysis] = {n for r in found for n in (r.get("joints") or (r.get("joint"),))}
        elif analysis == "wedge":
            used[analysis] = {n for pair in combos.wedge for n in pair}
        elif analysis == "planar":
            used[analysis] = set(combos.planar)
        else:
            used[analysis] = {t.joint for t in combos.toppling}
    uses = {n.number: [a for a in NAMES if n.number in used[a]] for n in combos.numbers}
    kept = {analysis: passing(active, analysis, results.get(analysis), ctx) for analysis in NAMES}
    for numbered in combos.numbers:
        analyses = tuple(a for a in NAMES if a in uses.get(numbered.number, ()))
        failures = {}
        for analysis in analyses:
            if analysis == "wedge":
                mine = [r for r in kept["wedge"] if numbered.number in r.get("joints", ())]
            else:
                mine = [r for r in kept[analysis] if r.get("joint") == numbered.number]
            if results.get(analysis):
                failures[analysis] = any(_failed(r) for r in mine)
        planes.append({"key": f"joint_{numbered.number}", "role": analyses[0] if analyses else "joint",
                       "number": numbered.number, "analyses": analyses, "dip": numbered.dip,
                       "dip_direction": numbered.dip_direction, "family": numbered.family, "failures": failures})
    intersections, seen = [], set()
    for row in kept["wedge"]:
        pair = tuple(row.get("joints", ()))
        if len(pair) != 2:
            continue
        key = f"intersection_{pair[0]}_{pair[1]}"
        if key in seen:
            for item in intersections:
                if item["key"] == key:
                    item["failed"] = item["failed"] or _failed(row)
            continue
        seen.add(key)
        intersections.append({"key": key, "planes": (f"joint_{pair[0]}", f"joint_{pair[1]}"), "failed": _failed(row),
                              "viewed": bool(viewed and viewed.get("wedge") is row)})
    lines = []
    for analysis, row in (viewed or {}).items():
        sliding = (row or {}).get("sliding") or {}
        if sliding.get("trend") is not None and sliding.get("plunge") is not None:
            lines.append({"key": f"sliding_{analysis}", "analysis": analysis, "trend": sliding["trend"],
                          "plunge": sliding["plunge"], "failed": _failed(row)})
    return {"planes": planes, "intersections": intersections, "lines": lines,
            "limits": kinematic_limits(project, combos.reference), "cones": friction_cones(joints),
            "families": [{"key": f.key, "name": f.name, "colour": f.colour} for f in joints.families],
            "computed": any(results.get(a) for a in NAMES)}


def kinematic_limits(project, reference: float | None) -> list[dict]:
    """The radial traces of the lateral limits (RF-21): (failure, limit, trend), one pair per different limit."""

    if reference is None:
        return []
    out = []
    joints = project.section("joints")
    for analysis, attribute in (("planar", "planar_lateral_limits"), ("toppling", "toppling_lateral_limits")):
        limits = sorted({getattr(f, attribute) for f in joints.families if f.included})
        for limit in limits:
            for sign in (-1.0, 1.0):
                out.append({"key": f"limit_{analysis}_{limit:g}_{'+' if sign > 0 else '-'}", "analysis": analysis,
                            "limit": limit, "trend": (reference + sign * limit) % 360.0})
    return out


#: the friction angle of a joint property by its model (RF-21)
_FRICTION = {"mohr_coulomb": "friction_angle", "barton_bandis": "residual_friction_angle"}


def friction_cones(joints) -> list[dict]:
    """The friction angle of each joint property that has one (RF-21)."""

    from ogr_coreblock.strength import MODELS

    from ogr_suprablock.core.joints.model import MODEL_KEYS

    out = []
    for prop in joints.properties:
        name = _FRICTION.get(prop.model)
        if name is None:
            continue
        info = MODELS[MODEL_KEYS[prop.model]]
        keys = [getattr(p, "key", p) for p in info.parameters]
        phi = float(prop.values()[keys.index(name)])
        if 0.0 <= phi <= 90.0:
            out.append({"key": f"cone_{prop.key}", "name": prop.name, "phi": phi, "colour": prop.colour})
    return out
