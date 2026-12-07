# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Read and change the project settings (spec 001, RF-23 to RF-25, RF-27, RF-35)."""

from __future__ import annotations

from typing import Mapping

from ogr_suprablock.api import units as unit_systems
from ogr_suprablock.api.ops.project import project_summary, recompute
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project.sections import SETTINGS

#: the name of the step an accepted «Project Settings» makes (a text of the interface)
STEP = "Project settings"


def settings_get(workspace: Workspace, project_id: str) -> dict:
    project = workspace.get(project_id).project
    return {"units": project.units, "units_label": unit_systems.label(project.units),
            "unit_list": unit_systems.unit_list(project.units),
            "analyses": dict(project.section("settings").analyses)}


def settings_set(workspace: Workspace, project_id: str, units: str | None = None,
                 analyses: Mapping[str, bool] | None = None, compute: bool | None = None) -> dict:
    """One step of the history for everything changed at once (RF-23, RF-26: «Project settings»).
    The unit system changes no internal value (RF-25) and leaves the results current (decision 5);
    all analyses unticked is refused (RF-24)."""

    document = workspace.get(project_id)
    project = document.project
    if units is not None:
        if units not in unit_systems.UNIT_KEYS:
            raise FieldError("field.choice", "units", found=units, allowed=", ".join(unit_systems.UNIT_KEYS))
        project = project.with_units(units)
    if analyses is not None:
        merged = {**project.section("settings").analyses, **analyses}
        project = project.with_section("settings", SETTINGS.read({"analyses": merged}, "settings"))
    document.edit(STEP, project)
    recompute(workspace, project_id, compute)
    return project_summary(workspace, project_id)
