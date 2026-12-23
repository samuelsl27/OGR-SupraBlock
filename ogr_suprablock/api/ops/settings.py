# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Read and change the project settings (spec 001, RF-23 to RF-25, RF-27, RF-35)."""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from ogr_suprablock.api import units as unit_systems
from ogr_suprablock.api.ops.project import project_summary, recompute
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import FieldError, say
from ogr_suprablock.core.project.sections import SETTINGS

#: the name of the step an accepted «Project Settings» makes (a text of the interface)
STEP = "Project settings"


def settings_get(workspace: Workspace, project_id: str) -> dict:
    """The project settings: units (spec 001), analyses, and, from spec 004, the design factor of safety,
    the design standard (``{"name", "predefined", "factors"}``, the fifteen partial factors of
    OGR-CoreBlock 009 in their order), the standards of the user, the shape of the wedge and whether the
    socket wedges are included; from spec 005, the orientation definition of the planar failure
    (``"true_dip"`` or ``"apparent_dip"``); from spec 006, the generation of the toppling blocks
    (``"equal_area"`` or ``"goodman_bray"``); from spec 018, the toppling model (``toppling_model``: ``"block"`` or
    ``"block_flexure"``); from spec 009, whether the bolts inside the toppling blocks act as a
    force couple (``bolt_force_couple``); from spec 012, the statistics: ``probabilistic``, ``sampling``
    (``latin_hypercube`` or ``monte_carlo``), ``samples``, ``constant_seed`` and ``seed``."""

    project = workspace.get(project_id).project
    written = SETTINGS.write(project.section("settings"))
    return {"units": project.units, "units_label": unit_systems.label(project.units),
            "unit_list": unit_systems.unit_list(project.units),
            "analyses": dict(project.section("settings").analyses),
            "design_fs": written["design"]["factor_of_safety"], "design_standard": written["design"]["standard"],
            "user_standards": written["design"]["user_standards"],
            "wedge_shape": written["wedge"]["block_shape"], "socket_wedges": written["wedge"]["socket_wedges"],
            "orientation_definition": written["planar"]["orientation_definition"],
            "block_generation": written["toppling"]["block_generation"],
            "toppling_model": written["toppling"]["toppling_model"],
            "bolt_force_couple": written["toppling"]["bolt_force_couple"], **written["statistics"],
            # R01-04, RF-5: whether the angle of Barton-Bandis is limited to 70° (the text above is the contract of
            # the MCP server, spec 019: it is not changed)
            "barton_bandis_limit": written["strength"]["barton_bandis_limit"],
            # R02-15, RF-4: whether the bolts give the toppling their tensile capacity alone (the same)
            "bolt_tension_only": written["toppling"]["bolt_tension_only"]}


def settings_set(workspace: Workspace, project_id: str, units: str | None = None,
                 analyses: Mapping[str, bool] | None = None, design_fs: float | None = None,
                 design_standard: Mapping[str, Any] | None = None,
                 user_standards: Sequence[Mapping[str, Any]] | None = None, wedge_shape: str | None = None,
                 socket_wedges: bool | None = None, orientation_definition: str | None = None,
                 block_generation: str | None = None, toppling_model: str | None = None,
                 bolt_force_couple: bool | None = None,
                 probabilistic: bool | None = None, sampling: str | None = None, samples: int | None = None,
                 constant_seed: bool | None = None, seed: int | None = None, barton_bandis_limit: bool | None = None,
                 bolt_tension_only: bool | None = None,
                 compute: bool | None = None) -> dict:
    """One step of the history for everything changed at once (RF-23, RF-26: «Project settings»).
    The unit system changes no internal value (RF-25) and leaves the results current (decision 5), but for the
    automatic slope length, 25 of its unit of length, which follows it (review R02-04: then the planar failure and the
    toppling are out of date, and ``automatic_length`` says the length now and before);
    all analyses unticked is refused (RF-24). The fields of specs 004 to 006 are written as
    ``settings_get`` gives them, and read again whole and checked as a file is, by their path
    (``settings.design...``, ``settings.planar.orientation_definition``,
    ``settings.toppling.block_generation``, ``settings.toppling.toppling_model``)."""

    document = workspace.get(project_id)
    project = before = document.project
    if units is not None:
        if units not in unit_systems.UNIT_KEYS:
            raise FieldError("field.choice", "units", found=units, allowed=", ".join(unit_systems.UNIT_KEYS))
        # review R02-04, RF-3: the automatic slope length follows the units, in the same step
        project = unit_systems.fit_automatic_length(project.with_units(units))
    written = SETTINGS.write(project.section("settings"))
    changed = False
    if analyses is not None:
        written["analyses"] = {**written["analyses"], **analyses}
        changed = True
    for value, group, name in ((design_fs, "design", "factor_of_safety"), (design_standard, "design", "standard"),
                               (user_standards, "design", "user_standards"), (wedge_shape, "wedge", "block_shape"),
                               (socket_wedges, "wedge", "socket_wedges"),
                               (orientation_definition, "planar", "orientation_definition"),
                               (block_generation, "toppling", "block_generation"),
                               (toppling_model, "toppling", "toppling_model"),  # spec 018, RF-1
                               (bolt_force_couple, "toppling", "bolt_force_couple"),
                               # spec 012, RF-1
                               (probabilistic, "statistics", "probabilistic"), (sampling, "statistics", "sampling"),
                               (samples, "statistics", "samples"), (constant_seed, "statistics", "constant_seed"),
                               (seed, "statistics", "seed"),
                               (barton_bandis_limit, "strength", "barton_bandis_limit"),  # R01-04, RF-5
                               (bolt_tension_only, "toppling", "bolt_tension_only")):  # R02-15, RF-4
        if value is not None:
            written[group][name] = list(value) if name == "user_standards" else value
            changed = True
    if changed:
        project = project.with_section("settings", SETTINGS.read(written, "settings"))
    document.edit(STEP, project)
    recompute(workspace, project_id, compute)
    summary = project_summary(workspace, project_id)
    changed = unit_systems.length_change(before, project)
    if changed is not None:  # review R02-04, RF-3
        summary["automatic_length"] = say("settings.automatic_length", length=changed[0], old=changed[1]).as_dict()
    return summary
