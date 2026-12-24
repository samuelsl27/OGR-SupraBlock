# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Read and change the support of the slope (spec 009, RF-2, RF-22, RF-24; plan, «API»).

One operation per dialog, each one named step of the history (none when nothing changes). Values in internal units
(degrees, kN, kN/m, kPa, kN/m³, m). A change is read again whole, so it is checked as a file is, by its path
(``support.patterns[0].horizontal_spacing``), and a refused one leaves the model as it was. A bolt property that a
pattern or a spot bolt uses cannot be taken away (RF-4). The box of the force couple of the toppling is a project
setting (``settings_set(bolt_force_couple=…)``, RF-14). Spec 017 exposes these by MCP.
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from ogr_suprablock.api.ops.project import project_summary, recompute
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError, say
from ogr_suprablock.core.support.model import BoltPattern, SpotBolt, Support
from ogr_suprablock.core.support.section import SUPPORT

#: the names of the steps (texts of the interface, RF-22)
PROPERTIES_STEP = "Bolt properties"
PATTERNS_STEP = "Bolt patterns"
SPOT_BOLTS_STEP = "Spot bolts"
SHOTCRETE_STEP = "Shotcrete"


def support_get(workspace: Workspace, project_id: str) -> dict:
    """The support as the file writes it, the unit system of the project (for display only), the design standard,
    who uses each bolt property (the patterns and the spot bolts, numbers from 1) and the trend and plunge of the normal
    of each face towards the rock (review R01-25, RF-4: what a bolt «normal to the face» uses; None if the slope is not
    one)."""

    from ogr_suprablock.core.slope.geometry import normal_directions

    project = workspace.get(project_id).project
    support = project.section("support")
    standard = project.section("settings").design_standard
    users = {p.key: {"patterns": list(support.users(p.key)[0]), "spot_bolts": list(support.users(p.key)[1])}
             for p in support.bolt_properties}
    return {"units": project.units, "support": SUPPORT.write(support), "standard": standard.name,
            "design": standard.name != "none", "users": users,
            "bolt_force_couple": bool(project.section("settings").bolt_force_couple),
            "bolt_tension_only": bool(project.section("settings").bolt_tension_only),  # R02-15
            "normal_directions": normal_directions(project.section("slope"))}


def _change(workspace: Workspace, project_id: str, step: str, changes: Mapping[str, Any],
            compute: bool | None) -> dict:
    document = workspace.get(project_id)
    project = document.project
    support = SUPPORT.merged(project.section("support"), changes, "support")
    document.edit(step, project.with_section("support", support))
    recompute(workspace, project_id, compute)
    return {**project_summary(workspace, project_id), "support": support_get(workspace, project_id)}


def bolt_properties_set(workspace: Workspace, project_id: str, properties: Sequence[Mapping[str, Any]],
                        compute: bool | None = None) -> dict:
    """«Support > Bolt Properties…» (RF-4): the whole list, each as the file writes it (``key``, ``name``, ``colour``,
    ``kind``, ``parameters``, ``table``, ``active``, ``use_efficiency``, ``efficiency``, ``use_shear``,
    ``bonded_percent``: the bonded length of a ``grouted_dowel`` as a percentage of the length of each of its bolts, over
    0 and up to 100, or None to take the one of its ``parameters``, in m; left out, it stays as it was unless that one
    changes; and, in a probabilistic analysis, ``statistics``: the distributions of its parameters, review R01-31; a
    property given without them keeps those of its key); one step «Bolt properties». A property in use cannot be left out."""

    current = workspace.get(project_id).project.section("support")
    kept = {p.get("key") for p in properties if isinstance(p, Mapping)}
    for prop in current.bolt_properties:
        patterns, spots = current.users(prop.key)
        if prop.key not in kept and (patterns or spots):
            raise ProjectError(say("support.property_in_use", name=prop.name,
                                   patterns=", ".join(map(str, patterns)) or "—",
                                   spots=", ".join(map(str, spots)) or "—"))
    return _change(workspace, project_id, PROPERTIES_STEP, {"bolt_properties": list(properties)}, compute)


def _rows(given: Sequence[Mapping[str, Any]], default) -> list:
    """The rows given, each a field left out taking its default (the first property's key for the property)."""

    return [{**default, **row} if isinstance(row, Mapping) else row for row in given]


def bolt_patterns_set(workspace: Workspace, project_id: str, patterns: Sequence[Mapping[str, Any]],
                      compute: bool | None = None) -> dict:
    """«Support > Bolt Patterns…» (RF-5 to RF-7, RF-15): the whole list, each with ``property``, ``length``,
    ``orientation`` (``normal`` or ``trend_plunge``), ``trend``, ``plunge``, ``face`` (``slope_face`` or
    ``upper_face``), the spacings and offsets and the optimization (``optimize``, ``layout`` ``square`` or
    ``rectangle``, ``interval``, ``ratio``); a field left out takes its default. One step «Bolt patterns»."""

    first = workspace.get(project_id).project.section("support").bolt_properties[0].key
    default = SUPPORT.write(Support(patterns=(BoltPattern(first),)))["patterns"][0]
    return _change(workspace, project_id, PATTERNS_STEP, {"patterns": _rows(patterns, default)}, compute)


def spot_bolts_set(workspace: Workspace, project_id: str, bolts: Sequence[Mapping[str, Any]],
                   compute: bool | None = None) -> dict:
    """«Support > Spot Bolts…» (RF-9): the whole table, each with ``property``, ``length``, ``orientation``, ``trend``,
    ``plunge``, ``face`` and its position, ``horizontal`` (along the crest from the origin) and ``vertical`` (from the
    crest along the face); a field left out takes its default. One step «Spot bolts»."""

    first = workspace.get(project_id).project.section("support").bolt_properties[0].key
    default = SUPPORT.write(Support(spot_bolts=(SpotBolt(first),)))["spot_bolts"][0]
    return _change(workspace, project_id, SPOT_BOLTS_STEP, {"spot_bolts": _rows(bolts, default)}, compute)


def shotcrete_set(workspace: Workspace, project_id: str, apply: bool | None = None, thickness: float | None = None,
                  strength: float | None = None, unit_weight: float | None = None,
                  compute: bool | None = None) -> dict:
    """«Support > Shotcrete…» (RF-10): whether it is applied to the slope face, its thickness (m), shear strength (kPa)
    and unit weight (kN/m³), in part; one step «Shotcrete»."""

    given = {"apply": apply, "thickness": thickness, "strength": strength, "unit_weight": unit_weight}
    return _change(workspace, project_id, SHOTCRETE_STEP,
                   {"shotcrete": {k: v for k, v in given.items() if v is not None}}, compute)
