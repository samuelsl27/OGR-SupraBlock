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

#: the names of the steps the two dialogs make (texts of the interface, RF-18)
GEOMETRY_STEP = "Slope geometry"
PROPERTIES_STEP = "Slope properties"


def slope_get(workspace: Workspace, project_id: str) -> dict:
    """The slope as the file writes it, the unit system of the project (for display only) and the
    geometry it makes, with its problems (RF-12, RF-17)."""

    project = workspace.get(project_id).project
    slope = project.section("slope")
    return {"units": project.units, "slope": SLOPE.write(slope), "geometry": slope_geometry(slope).as_dict()}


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
                       compute: bool | None = None) -> dict:
    """«Slope > Geometry…»: one step «Slope geometry» for everything changed at once (RF-18); none
    when nothing changes. A value out of range (RF-16) or faces that make no slope (RF-17) are
    refused, and the model is left as it was."""

    given = {"origin": origin, "face": face, "upper_face": upper_face, "base": base, "tension_crack": tension_crack}
    return _change(workspace, project_id, GEOMETRY_STEP, {k: v for k, v in given.items() if v is not None},
                   True, compute)


def slope_properties_set(workspace: Workspace, project_id: str, material: Mapping[str, Any] | None = None,
                         compute: bool | None = None) -> dict:
    """«Slope > Properties…»: the unit weight of the rock (RF-11; spec 006 adds its strength), as one
    step «Slope properties»."""

    return _change(workspace, project_id, PROPERTIES_STEP, {"material": material} if material is not None else {},
                   False, compute)
