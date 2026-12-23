# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Read and change the loads of the slope (spec 008, RF-21, RF-23; plan, «API»).

One operation per dialog, each one named step of the history (none when nothing changes). Values in internal units
(degrees, kPa, kN, m). A change is read again whole, so it is checked as a file is, by its path
(``loads.point_loads[2].magnitude``), and a refused one leaves the model as it was. Spec 017 exposes these by MCP.
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from ogr_suprablock.api.ops.project import project_summary, recompute
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.loads.model import NORMAL, TREND_PLUNGE, Loads, PointLoad
from ogr_suprablock.core.loads.section import LOADS

#: the names of the steps (texts of the interface, RF-21)
PRESSURE_STEP = "Pressure loads"
SEISMIC_STEP = "Seismic load"
POINT_LOADS_STEP = "Point loads"
APPLICATION_STEP = "Point of force application"


def loads_get(workspace: Workspace, project_id: str) -> dict:
    """The loads as the file writes them, the unit system of the project (for display only), the design standard,
    whose name says whether the class of a load is used (RF-15), and the trend and plunge of the normal of each face
    towards the rock (review R01-25, RF-4: what a load «normal to the face» uses; None if the slope is not one)."""

    from ogr_suprablock.core.slope.geometry import normal_directions

    project = workspace.get(project_id).project
    standard = project.section("settings").design_standard
    return {"units": project.units, "loads": LOADS.write(project.section("loads")), "standard": standard.name,
            "design": standard.name != "none", "normal_directions": normal_directions(project.section("slope"))}


def _oriented(part: Mapping[str, Any]) -> dict:
    """Review R01-25, RF-1: a load given with a trend or a plunge and without an orientation is by trend and plunge
    (giving the direction is asking for it)."""

    part = dict(part)
    if "orientation" not in part and ("trend" in part or "plunge" in part):
        part["orientation"] = TREND_PLUNGE
    return part


def _distributions(workspace: Workspace, project_id: str, given: Mapping[str, Any]) -> dict:
    """The distributions of the loads with those ``given`` by their key (spec 012, RF-2; R02-13)."""

    from ogr_suprablock.api.ops.slope import merged_distributions

    return merged_distributions(LOADS.write(workspace.get(project_id).project.section("loads"))["distributions"], given)


def _change(workspace: Workspace, project_id: str, step: str, changes: Mapping[str, Any],
            compute: bool | None) -> dict:
    document = workspace.get(project_id)
    project = document.project
    loads = LOADS.merged(project.section("loads"), changes, "loads")
    document.edit(step, project.with_section("loads", loads))
    recompute(workspace, project_id, compute)
    return {**project_summary(workspace, project_id), "loads": loads_get(workspace, project_id)}


def pressure_loads_set(workspace: Workspace, project_id: str, slope_face: Mapping[str, Any] | None = None,
                       upper_face: Mapping[str, Any] | None = None, compute: bool | None = None,
                       distributions: Mapping[str, Any] | None = None) -> dict:
    """«Loading > Pressure…» (RF-4, RF-5, RF-15): the pressure on the slope face and on the upper face, each in part
    (``apply``, ``orientation``, ``trend``, ``plunge``, ``pressure``, ``model``, ``action``, ``effect``), as one step
    «Pressure loads». ``orientation`` is ``normal`` (to the face, towards the rock; review R01-25) or ``trend_plunge``;
    a part with a trend or a plunge and no orientation is by trend and plunge. ``distributions``: those of the
    pressures, ``{"slope_face.pressure": distribution or None, "upper_face.pressure": …}`` (R02-13, RF-2)."""

    given = {face: _oriented(part) if isinstance(part, Mapping) else part
             for face, part in (("slope_face", slope_face), ("upper_face", upper_face)) if part is not None}
    changes: dict[str, Any] = {"pressure": given}
    if distributions is not None:
        changes["distributions"] = _distributions(workspace, project_id, distributions)
    return _change(workspace, project_id, PRESSURE_STEP, changes, compute)


def seismic_load_set(workspace: Workspace, project_id: str, direction: str | None = None,
                     horizontal: float | None = None, vertical: float | None = None, coefficient: float | None = None,
                     trend: float | None = None, plunge: float | None = None, vector: Sequence[float] | None = None,
                     compute: bool | None = None, distributions: Mapping[str, Any] | None = None) -> dict:
    """«Loading > Seismic…» (RF-7 to RF-10): the way of the direction (``slope``, ``trend_plunge``, ``vector``), the
    horizontal and vertical coefficients of the first, the coefficient and the trend and plunge or the vector (east,
    north, up) of the others; one step «Seismic load». ``distributions``: those of the coefficients,
    ``{"seismic.horizontal": distribution or None, "seismic.vertical": …, "seismic.coefficient": …}``; only those of the
    way chosen are sampled (R02-13, RF-2)."""

    given = {"direction": direction, "horizontal": horizontal, "vertical": vertical, "coefficient": coefficient,
             "trend": trend, "plunge": plunge, "vector": list(vector) if vector is not None else None}
    changes: dict[str, Any] = {"seismic": {k: v for k, v in given.items() if v is not None}}
    if distributions is not None:
        changes["distributions"] = _distributions(workspace, project_id, distributions)
    return _change(workspace, project_id, SEISMIC_STEP, changes, compute)


def point_loads_set(workspace: Workspace, project_id: str, loads: Sequence[Mapping[str, Any]],
                    compute: bool | None = None) -> dict:
    """«Loading > Point Loads…» (RF-11 to RF-15): the whole table, each row with ``trend``, ``plunge``, ``magnitude``
    (kN), ``face`` (``slope_face`` or ``upper_face``), ``height_below_crest`` and ``distance_from_crest`` (m),
    ``action`` and ``effect``, the ``distribution`` of its magnitude as the file writes it (spec 012, RF-2) and the
    ``orientation`` of its force, ``normal`` to its face (towards the rock) or ``trend_plunge`` (review R01-25); a field
    left out takes its default: a row without orientation is normal, unless it gives a trend or a plunge. One step
    «Point loads»."""

    default = LOADS.write(Loads(point_loads=(PointLoad(orientation=NORMAL),)))["point_loads"][0]
    rows = [{**default, **_oriented(row)} if isinstance(row, Mapping) else row for row in loads]
    return _change(workspace, project_id, POINT_LOADS_STEP, {"point_loads": rows}, compute)


def force_application_set(workspace: Workspace, project_id: str, sliding: float | None = None,
                          distributions: Mapping[str, Any] | None = None, compute: bool | None = None,
                          shearing: float | None = None, flexural: float | None = None) -> dict:
    """«Loading > Point of Force Application…» (RF-16): the ratios of the height at which a sliding, a shearing and a
    flexural block push the one below, from 0.5 to 1, which only the block flexure toppling uses (spec 018, RF-4;
    review R01-41, RF-5: in the block toppling a sliding block pushes at the step and a third of its height); the
    ratios not given keep their value; one step «Point of force application».
    ``distributions``: those of the ratios, ``{"application.sliding": distribution or None, …}`` (spec 012, RF-2)."""

    ratios = {k: v for k, v in (("sliding", sliding), ("shearing", shearing), ("flexural", flexural)) if v is not None}
    changes: dict[str, Any] = {"application": ratios}
    if distributions is not None:
        changes["distributions"] = _distributions(workspace, project_id, distributions)
    return _change(workspace, project_id, APPLICATION_STEP, changes, compute)
