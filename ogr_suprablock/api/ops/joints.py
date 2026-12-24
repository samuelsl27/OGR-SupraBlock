# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Read and change the joints (spec 003, RF-11, RF-20, RF-22; plan, «API»).

The window's dialogs and its panel use these, and spec 017 exposes them by MCP. Values in internal
units (m, degrees, kPa), the sets and the properties written as the project file writes them
(``core.joints.section``). Each change is read again whole and checked as a file is, by its path
(``joints.families[0].toppling.spacing``), and makes one step with its name (RF-20). A key the model
does not have yet («new-1», as the common editors give them) is renamed to the next free one (``f3``,
``p2``).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping, Sequence

from ogr_suprablock.api.ops.project import project_summary, recompute
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.joints.combinations import combinations
from ogr_suprablock.core.joints.importing import ImportNames, ImportOptions, imported, read_joint_file
from ogr_suprablock.core.joints.model import Joints, free_key
from ogr_suprablock.core.joints.section import JOINTS, kept_property_statistics
from ogr_suprablock.core.messages import say

#: the names of the steps (texts of the interface, RF-20)
ORIENTATIONS_STEP = "Joint orientations"
PROPERTIES_STEP = "Joint properties"
ORIENTATION_STEP = "Joint orientation"
IMPORT_STEP = "Import joints"


def joints_get(workspace: Workspace, project_id: str) -> dict:
    """The joints as the file writes them, the unit system of the project (for display only) and the
    numbers and combinations they make on the slope (RF-7, RF-12 to RF-17)."""

    project = workspace.get(project_id).project
    joints = project.section("joints")
    return {"units": project.units, "joints": JOINTS.write(joints),
            "combinations": combinations(project.section("slope"), joints).as_dict()}


def _edit(workspace: Workspace, project_id: str, step: str, joints: Joints, compute: bool | None) -> dict:
    document = workspace.get(project_id)
    document.edit(step, document.project.with_section("joints", joints))
    recompute(workspace, project_id, compute)
    return {**project_summary(workspace, project_id), "joints": joints_get(workspace, project_id)}


def _renamed(items: Sequence[Mapping[str, Any]], known: set[str], prefix: str) -> tuple[list[dict], dict[str, str]]:
    """``items`` with every key the model does not have renamed to the next free one, and old → new."""

    taken = set(known) | {item.get("key") for item in items if isinstance(item, Mapping) and item.get("key") in known}
    out, renamed = [], {}
    for item in items:
        if not isinstance(item, Mapping):
            out.append(item)  # read() names what is wrong
            continue
        item = dict(item)
        if item.get("key") not in known:
            new = free_key(prefix, taken)
            taken.add(new)
            renamed[str(item.get("key"))] = new
            item["key"] = new
        out.append(item)
    return out, renamed


def joint_orientations_set(workspace: Workspace, project_id: str, families: Sequence[Mapping[str, Any]],
                           basal: Mapping[str, Any] | None = None, compute: bool | None = None) -> dict:
    """«Joints > Orientations…»: every set, and the basal joint set ``basal`` (``{"colour",
    "orientations"}``, spec 004, RF-18) when given, as one step «Joint orientations» (none when nothing
    changes). A value out of range, a property that is not there, no set in the analysis (RF-5) or one in
    it without orientations (RF-5b) are refused, and the model is left as it was."""

    joints = workspace.get(project_id).project.section("joints")
    families, _ = _renamed(list(families), {f.key for f in joints.families}, "f")
    return _edit(workspace, project_id, ORIENTATIONS_STEP, JOINTS.read_families(joints, families, basal=basal),
                 compute)


def _users_text(joints: Joints, key: str) -> dict:
    numbers, bases = joints.users(key)
    return {"joints": ", ".join(str(n) for n in numbers) or "—",
            "sets": ", ".join(f"«{joints.family(k).name}»" for k in bases) or "—"}


def joint_properties_set(workspace: Workspace, project_id: str, properties: Sequence[Mapping[str, Any]],
                         replacements: Mapping[str, str] | None = None, compute: bool | None = None) -> dict:
    """«Joints > Properties…»: every property, as one step «Joint properties». A property left out that
    an orientation or the base of a set uses needs the one that replaces it in ``replacements``
    (deleted key → key, RF-11); without it, the change is refused and the message names who uses it."""

    joints = workspace.get(project_id).project.section("joints")
    properties, renamed = _renamed(list(properties), {p.key for p in joints.properties}, "p")
    properties = [kept_property_statistics(joints, p) for p in properties]  # spec 012
    replacements = {old: renamed.get(new, new) for old, new in (replacements or {}).items()}
    kept = {p.get("key") for p in properties if isinstance(p, Mapping)}
    for prop in joints.properties:
        numbers, bases = joints.users(prop.key)
        if prop.key not in kept and (numbers or bases) and prop.key not in replacements:
            raise ApiError(say("joints.property_in_use", name=prop.name, **_users_text(joints, prop.key)))
    families = []
    for family in JOINTS.write(joints)["families"]:
        toppling = family["toppling"]
        toppling["base_property"] = replacements.get(toppling["base_property"], toppling["base_property"])
        for orientation in family["orientations"]:
            orientation["property"] = replacements.get(orientation["property"], orientation["property"])
        families.append(family)
    basal = JOINTS.write_basal(joints.basal_set())
    for orientation in basal["orientations"]:  # spec 004: the basal joint set too
        orientation["property"] = replacements.get(orientation["property"], orientation["property"])
    changed = JOINTS.read({"properties": properties, "families": families, "basal": basal}, "joints")
    return _edit(workspace, project_id, PROPERTIES_STEP, changed, compute)


def joint_orientation_set(workspace: Workspace, project_id: str, number: int, dip: float | None = None,
                          dip_direction: float | None = None, property: str | None = None,
                          compute: bool | None = None) -> dict:
    """The joint ``number`` (RF-7) with a new dip, dip direction or property, as one step «Joint
    orientation» (the panel, RF-24)."""

    joints = workspace.get(project_id).project.section("joints")
    found = next(((index, row) for n, index, row in joints.numbered() if n == number), None)
    if found is None:
        raise ApiError(say("joints.no_joint", number=number))
    index, row = found
    families = JOINTS.write(joints)["families"]
    orientation = families[index]["orientations"][row]
    for name, value in (("dip", dip), ("dip_direction", dip_direction), ("property", property)):
        if value is not None:
            orientation[name] = value
    return _edit(workspace, project_id, ORIENTATION_STEP, JOINTS.read_families(joints, families), compute)


def import_options(planes: str = "poles", keep_sets: bool = True, target: str = "", replace: bool = True,
                   unassigned: bool = True, property: str = "", terzaghi: bool = False,
                   names: Mapping[str, str] | None = None) -> ImportOptions:
    """The options of an import from the arguments of :func:`joints_import`."""

    if planes not in ("poles", "means", "user"):
        raise ApiError(say("field.choice", path="planes", found=str(planes), allowed="poles, means, user"))
    return ImportOptions(planes, bool(keep_sets), target, bool(replace), bool(unassigned), property, bool(terzaghi),
                         ImportNames(**(names or {})))


def joints_import(workspace: Workspace, project_id: str, path: str | Path, planes: str = "poles",
                  keep_sets: bool = True, target: str = "", replace: bool = True, unassigned: bool = True,
                  property: str = "", terzaghi: bool = False, names: Mapping[str, str] | None = None,
                  compute: bool | None = None) -> dict:
    """«Joints > Import Joints…» (RF-18): the joints of a file, as one step «Import joints». The file is a CSV
    table (its name ends in .csv; dip and dip direction, strike and dip, or trend and plunge of the pole, and
    optionally the set and the quantity), a project of a stereonet program, version 7 or 8 (its archive or
    its data text alone), or the results file of its version 9, recognised by its content (OGR-CoreBlock 011; review
    R01-19, RF-4). The options are those
    of ``core.joints.importing.ImportOptions``; ``names`` gives the names of the sets made (``joint_set`` with
    «{n}», ``unassigned``, ``user_planes``). What it brought and what was left out is in ``import``; an import
    that would bring nothing is refused with why."""

    joints = workspace.get(project_id).project.section("joints")
    report = imported(joints, read_joint_file(path), import_options(planes, keep_sets, target, replace, unassigned,
                                                                    property, terzaghi, names))
    if report.joints is None:
        raise ApiError(report.reason)
    return {**_edit(workspace, project_id, IMPORT_STEP, report.joints, compute), "import": report.as_dict()}
