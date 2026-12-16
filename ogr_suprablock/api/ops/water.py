# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Read the water, put and delete the phreatic surface, and the pressure at any point (spec 007, RF-13, RF-17 to
RF-21, RF-24; plan, «API»).

The water itself changes with the properties of the slope (``slope_properties_set``, one step «Slope properties»,
as the dialog). Values in internal units (m, kN/m³, kPa). A change is read again whole, so it is checked as a file
is, by its path (``water.phreatic_surface[1][0]``), and a refused one leaves the model as it was. Spec 017 exposes
these by MCP.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Sequence

import numpy as np

from ogr_suprablock.api.ops.project import project_summary, recompute
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import FieldError, say
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.water.model import project_water_problems
from ogr_suprablock.core.water.pressure import pressure_at
from ogr_suprablock.core.water.section import WATER

#: the names of the steps (texts of the interface, RF-19, RF-20)
SURFACE_STEP = "Phreatic surface"
DELETE_SURFACE_STEP = "Delete phreatic surface"


def water_get(workspace: Workspace, project_id: str) -> dict:
    """The water as the file writes it, the unit system of the project (for display only) and what the water says
    while it is computed (RF-13: the surface missing)."""

    # review R01-30, RF-3: the problems say too «percent filled» without the crack it needs, or with the toppling (the
    # docstring is the description of the tool, frozen by the contract of spec 017)
    project = workspace.get(project_id).project
    water = project.section("water")
    return {"units": project.units, "water": WATER.write(water),
            "problems": [p.as_dict() for p in project_water_problems(project)]}


def phreatic_surface_set(workspace: Workspace, project_id: str, points: Sequence[Sequence[float]],
                         compute: bool | None = None) -> dict:
    """RF-17, RF-19: the phreatic surface, its points (x, z) in m (x behind the origin, perpendicular to the crest; z
    from the origin's elevation), two or more with the x growing, as one step «Phreatic surface»; none when nothing
    changes."""

    document = workspace.get(project_id)
    project = document.project
    given = [list(p) if isinstance(p, (list, tuple)) else p for p in points]
    water = WATER.merged(project.section("water"), {"phreatic_surface": given}, "water")
    if len(water.phreatic_surface) < 2:
        raise FieldError("water.surface_points", "water.phreatic_surface", found=len(water.phreatic_surface))
    document.edit(SURFACE_STEP, project.with_section("water", water))
    recompute(workspace, project_id, compute)
    return {**project_summary(workspace, project_id), "water": water_get(workspace, project_id)}


def phreatic_surface_delete(workspace: Workspace, project_id: str, compute: bool | None = None) -> dict:
    """RF-20: delete the phreatic surface as one step «Delete phreatic surface», which undo takes back."""

    document = workspace.get(project_id)
    project = document.project
    water = project.section("water")
    if not water.phreatic_surface:
        raise ApiError(say("water.nothing_to_delete"))
    document.edit(DELETE_SURFACE_STEP, project.with_section("water", replace(water, phreatic_surface=())))
    recompute(workspace, project_id, compute)
    return {**project_summary(workspace, project_id), "water": water_get(workspace, project_id)}


def water_pressure(workspace: Workspace, project_id: str, points: Sequence[Sequence[float]]) -> dict:
    """RF-24: the pressure of the groundwater and of the ponded water at ``points`` (x, y, z in m, global axes), kPa,
    never negative; null where the method gives none at a point (dry, custom pressure: one per joint; no ponded
    water). What the contours of spec 010 paint."""

    project = workspace.get(project_id).project
    slope = project.section("slope")
    array = np.asarray(points, dtype=float).reshape(-1, 3)
    found = pressure_at(project.section("water"), slope, slope_geometry(slope), array)
    return {"units": project.units,
            **{key: None if value is None else [float(v) for v in value] for key, value in found.items()}}
