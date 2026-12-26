# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""New, open, save, close, validate and summarise a project (spec 001, RF-5, RF-8 to RF-13, RF-15,
RF-35)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any, Mapping

from ogr_suprablock.api import units as unit_systems
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import ProjectError, Term, say
from ogr_suprablock.core.joints.model import new_project_joints
from ogr_suprablock.core.loads.model import NORMAL
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.compute import ANALYSES, compute as compute_results, versions
from ogr_suprablock.core.project.document import Document, State
from ogr_suprablock.core.project.model import default_project


def project_summary(workspace: Workspace, project_id: str) -> dict:
    """What a project is now: its file, whether it changed, its units, its analyses and the state of
    each result, and what undo and redo would do."""

    document = workspace.get(project_id)
    project = document.project
    states = document.states()
    results = {}
    for key, state in states.items():
        entry: dict[str, Any] = {"name": ANALYSES[key].name, "state": state.value}
        result = document.results.get(key)
        if state is State.FAILED:
            entry["message"] = result.error.english
        elif state is State.DISABLED:
            entry["message"] = say("compute.disabled", analysis=Term(ANALYSES[key].name)).english
        if result is not None and result.data is not None and state is State.CURRENT:
            entry["data"] = dict(result.data)
        results[key] = entry
    history = document.history
    return {
        "project_id": project_id,
        "path": str(document.path) if document.path else None,
        "modified": document.modified,
        "units": project.units,
        "units_label": unit_systems.label(project.units),
        "analyses": dict(project.section("settings").analyses),
        "results": results,
        "out_of_date": list(document.out_of_date()),
        "undo": history.undo_name(),
        "redo": history.redo_name(),
    }


def project_list(workspace: Workspace) -> dict:
    """Spec 017, RF-2: the open projects, in the order they were opened: their id, their file (null if never saved),
    whether they have unsaved changes and their unit system."""

    return {"projects": [{"project_id": project_id, "path": str(document.path) if document.path else None,
                          "modified": document.modified, "units": document.project.units}
                         for project_id, document in workspace.documents.items()]}


def recompute(workspace: Workspace, project_id: str, wanted: bool | None) -> None:
    """After a change: compute what is out of date when asked, or when the workspace computes
    automatically (RF-19, RF-20)."""

    document = workspace.get(project_id)
    if (workspace.auto_compute if wanted is None else wanted) and document.out_of_date():
        document.store(compute_results(document.project, keys=document.out_of_date()))


def _check_defaults(defaults: Mapping[str, Any] | None) -> Mapping[str, Any] | None:
    """User defaults with a unit system this version does not know lose it (not trusted)."""

    if defaults and defaults.get("units") not in unit_systems.UNIT_KEYS:
        return {k: v for k, v in defaults.items() if k != "units"}
    return defaults


def project_new(workspace: Workspace, defaults: Mapping[str, Any] | None = None,
                compute: bool | None = None, names: Mapping[str, str] | None = None) -> dict:
    """RF-5: the default project (with the settings the user made the default, RF-26; and the author and the company,
    spec 016, as ``defaults["summary"]``), created now (spec 016, RF-1). ``names``: the
    names of its joint set and joint properties in the language of the caller, ``joint_set``, ``joint_property`` and
    ``joint_property_2`` (spec 003, decision 9; review R01-25, RF-7); English without them."""

    project = default_project(unit_systems.DEFAULT_UNITS, _check_defaults(defaults))
    # the water of a new project takes the unit weight of the water of its unit system (spec 007, RF-2)
    weight = unit_systems.system(project.units).water_unit_weight
    water = project.section("water")
    project = project.with_section("water", replace(water, ponded=replace(water.ponded, unit_weight=weight),
                                                    groundwater=replace(water.groundwater, unit_weight=weight)))
    # review R02-04, RF-1: and the automatic slope length, 25 of its unit of length
    project = unit_systems.fit_automatic_length(project)
    # spec 016, RF-1: the date a new project is created (the model's default is empty, a deterministic value)
    from ogr_suprablock.core.summary.model import now_text

    project = project.with_section("summary", replace(project.section("summary"), created=now_text()))
    # review R01-25, RF-1: the pressures of a new project are normal to their face, towards the rock
    loads = project.section("loads")
    project = project.with_section("loads", replace(loads, slope_face=replace(loads.slope_face, orientation=NORMAL),
                                                    upper_face=replace(loads.upper_face, orientation=NORMAL)))
    # review R01-25, RF-7: two joint properties, named in the language of the caller
    project = project.with_section("joints", new_project_joints(**{k: v for k, v in (names or {}).items()
                                                                   if k in ("joint_set", "joint_property",
                                                                            "joint_property_2")}))
    project_id = workspace.add(Document(project))
    recompute(workspace, project_id, compute)
    return project_summary(workspace, project_id)


def project_open(workspace: Workspace, path: str | Path, compute: bool | None = None) -> dict:
    """RF-8, RF-9, RF-12, RF-13: open a file; one already open is not opened twice."""

    path = Path(path)
    already = workspace.find(path)
    if already is not None:
        return {**project_summary(workspace, already), "already_open": True}
    data = fileformat.read_file(path)
    loaded = fileformat.from_bytes(data, unit_systems.UNIT_KEYS)
    # review R02-04, RF-1, RF-4: the automatic length of its units (a file before format 22 kept 25 m in any units),
    # before the document is made, so that its results are compared with it
    project = unit_systems.fit_automatic_length(loaded.project)
    document = Document(project, path, loaded.results, fileformat.digest(data))
    project_id = workspace.add(document)
    recompute(workspace, project_id, compute)
    summary = {**project_summary(workspace, project_id), "already_open": False}
    if loaded.converted_from is not None:
        summary["converted"] = say("file.converted", old=loaded.converted_from,
                                   new=fileformat.CURRENT_VERSION).as_dict()
    changed = unit_systems.length_change(loaded.project, project)
    if loaded.converted_from is not None and _automatic_length_changed(loaded.converted_from, project):
        summary["automatic_length"] = say("file.automatic_length", length=unit_systems.short(
            project.section("slope").automatic_length, "length", project.units)).as_dict()
    elif changed is not None:  # review R02-04, RF-4
        summary["automatic_length"] = say("file.automatic_length_units", length=changed[0], old=changed[1]).as_dict()
    if _only_the_largest_basal_wedges(loaded):
        summary["basal_wedges"] = say("file.basal_wedges").as_dict()
    return summary


def _only_the_largest_basal_wedges(loaded) -> bool:
    """Reviews R03-02, RF-4 and R03-03, RF-7: a file with the wedge result of a version that gave only the largest wedge of
    each pair with a basal joint: the result does not say how many combinations it tried. One without the limits it needs
    had no wedge and has none."""

    if "settings" not in loaded.project.sections or "wedge" not in loaded.project.section("settings").active():
        return False
    if loaded.project.section("settings").block_shape != "basal_joint":
        return False
    result = loaded.results.get("wedge")
    data = None if result is None else result.data
    if not data or data.get("block_shape") != "basal_joint" or data.get("combinations") is not None:
        return False
    return (data.get("reason") or {}).get("code") != "wedge.basal_needs_limits"


def _automatic_length_changed(version: int, project) -> bool:
    """Review R01-25, RF-5: a file before format 20 with the automatic length that computes the planar failure or the
    toppling, which were per metre then and are 25 m long now."""

    active = project.section("settings").active() if "settings" in project.sections else ()
    return version < 20 and project.section("slope").face.use_default_length and \
        any(key in active for key in ("planar", "toppling"))


def project_save(workspace: Workspace, project_id: str, path: str | Path | None = None,
                 overwrite: bool = False) -> dict:
    """RF-6, RF-10, RF-11: save atomically; a file changed on disk since it was read or written is
    not overwritten unless asked."""

    document = workspace.get(project_id)
    target = Path(path) if path is not None else document.path
    if target is None:
        raise ApiError(say("api.no_path"))
    same = document.path is not None and target.resolve() == document.path.resolve()
    if same and not overwrite and fileformat.changed_on_disk(target, document.disk_digest):
        raise ApiError(say("file.changed_on_disk", name=target.name))
    data = fileformat.to_bytes(document.project, document.results, *versions())
    document.mark_saved(target, fileformat.write_file(target, data))
    return project_summary(workspace, project_id)


def project_close(workspace: Workspace, project_id: str, discard: bool = False) -> dict:
    """RF-15: a project with unsaved changes is closed only when they are discarded."""

    document = workspace.get(project_id)
    if document.modified and not discard:
        raise ApiError(say("api.unsaved"))
    workspace.remove(project_id)
    return {"project_id": project_id, "closed": True}


def project_validate(workspace: Workspace, path: str | Path) -> dict:
    """Whether a file would open, and why not, without opening it."""

    try:
        loaded = fileformat.from_bytes(fileformat.read_file(Path(path)), unit_systems.UNIT_KEYS)
    except ProjectError as error:
        return {"valid": False, "error": error.said.as_dict(), "path": getattr(error, "path", None)}
    return {"valid": True, "converted_from": loaded.converted_from, "written_by": dict(loaded.written_by)}
