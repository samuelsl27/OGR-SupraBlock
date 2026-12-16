# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Read and change the slope (spec 002, RF-18, RF-22; plan, «API»).

The window's two dialogs use these, and spec 017 exposes them by MCP. Values in internal units (m,
m², kN/m³, degrees). A change gives groups in part, which are mixed with the slope in use and read
again whole, so it is checked as a file is, by its path (``slope.face.dip``). A change of the
geometry whose faces make no slope is refused (RF-17); a file that has one opens, and ``slope_get``
says why.
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from ogr_suprablock.api.ops.project import project_summary, recompute
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.section import SLOPE
from ogr_suprablock.core.water.model import project_water_problems
from ogr_suprablock.core.water.section import WATER

#: the names of the steps the two dialogs make (texts of the interface, RF-18)
GEOMETRY_STEP = "Slope geometry"
PROPERTIES_STEP = "Slope properties"


def slope_get(workspace: Workspace, project_id: str) -> dict:
    """The slope as the file writes it, the unit system of the project (for display only) and the
    geometry it makes, with its problems (RF-12, RF-17)."""

    project = workspace.get(project_id).project
    slope = project.section("slope")
    water = project.section("water")
    return {"units": project.units, "slope": SLOPE.write(slope), "geometry": slope_geometry(slope).as_dict(),
            # the water, which «Slope > Properties…» edits too (spec 007, RF-22)
            "water": WATER.write(water), "water_problems": [p.as_dict() for p in project_water_problems(project)]}


def merged_distributions(current: dict, given: Mapping[str, Any] | None) -> dict:
    """The distributions of a section as the file writes them, ``current``, with those ``given`` by the key of their
    datum: a distribution as the file writes it, or None to take it away (spec 012, RF-2, RF-21)."""

    out = dict(current)
    for key, value in (given or {}).items():
        if value is None:
            out.pop(key, None)
        else:
            out[key] = dict(value) if isinstance(value, Mapping) else value  # read() names what is wrong
    return out


def _change(workspace: Workspace, project_id: str, step: str, changes: Mapping[str, Any], check_shape: bool,
            compute: bool | None) -> dict:
    document = workspace.get(project_id)
    project = document.project
    slope = SLOPE.merged(project.section("slope"), changes, "slope")
    if check_shape:
        problems = slope_geometry(slope).problems
        if problems:
            raise ApiError(problems[0])
    document.edit(step, project.with_section("slope", slope))
    recompute(workspace, project_id, compute)
    return {**project_summary(workspace, project_id), "slope": slope_get(workspace, project_id)}


def slope_geometry_set(workspace: Workspace, project_id: str, origin: Sequence[float] | None = None,
                       face: Mapping[str, Any] | None = None, upper_face: Mapping[str, Any] | None = None,
                       base: Mapping[str, Any] | None = None, tension_crack: Mapping[str, Any] | None = None,
                       distributions: Mapping[str, Any] | None = None, compute: bool | None = None) -> dict:
    """«Slope > Geometry…»: one step «Slope geometry» for everything changed at once (RF-18); none
    when nothing changes. A value out of range (RF-16) or faces that make no slope (RF-17) are
    refused, and the model is left as it was. ``distributions``: those of the data of the slope by their key
    (``face.dip``), each as the file writes it or None to take it away (spec 012, RF-2)."""

    given = {"origin": origin, "face": face, "upper_face": upper_face, "base": base, "tension_crack": tension_crack}
    if distributions is not None:
        current = SLOPE.write(workspace.get(project_id).project.section("slope"))["distributions"]
        given["distributions"] = merged_distributions(current, distributions)
    return _change(workspace, project_id, GEOMETRY_STEP, {k: v for k, v in given.items() if v is not None},
                   True, compute)


def slope_properties_set(workspace: Workspace, project_id: str, material: Mapping[str, Any] | None = None,
                         water: Mapping[str, Any] | None = None, distributions: Mapping[str, Any] | None = None,
                         compute: bool | None = None) -> dict:
    """«Slope > Properties…»: the unit weight of the rock (RF-11), the strength of the intact rock for the block flexure
    toppling (spec 018, RF-3: ``rock_friction_angle``, ``rock_cohesion``, ``rock_tensile_strength``) and the water (spec 007, RF-22: the ponded water,
    the groundwater and the water of the crack, each group in part; the phreatic surface has its own operations), as
    one step «Slope properties». A value out of range is refused by its path and the model is left as it was.
    ``distributions``: those of the unit weight (``material.unit_weight``) and of the water (``ponded.elevation``,
    ``groundwater.elevation``, ``groundwater.hu``), each as the file writes it or None (spec 012, RF-2)."""

    from ogr_suprablock.core.water.model import DISTRIBUTED as WATER_DISTRIBUTED

    document = workspace.get(project_id)
    project = document.project
    changes: dict[str, Any] = {"material": material} if material is not None else {}
    water_changes: dict[str, Any] = dict(water) if water is not None else {}
    if distributions is not None:
        of_water = {k: v for k, v in distributions.items() if k in WATER_DISTRIBUTED}
        of_slope = {k: v for k, v in distributions.items() if k not in WATER_DISTRIBUTED}
        if of_slope:
            changes["distributions"] = merged_distributions(SLOPE.write(project.section("slope"))["distributions"],
                                                            of_slope)
        if of_water:
            water_changes["distributions"] = merged_distributions(
                WATER.write(project.section("water"))["distributions"], of_water)
    slope = SLOPE.merged(project.section("slope"), changes, "slope")
    changed = project.with_section("slope", slope)
    if water_changes:
        changed = changed.with_section("water", WATER.merged(project.section("water"), water_changes, "water"))
    document.edit(PROPERTIES_STEP, changed)
    recompute(workspace, project_id, compute)
    return {**project_summary(workspace, project_id), "slope": slope_get(workspace, project_id)}
