# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The failure mode filter and the scaling of the blocks without a window (spec 015, RF-1, RF-7 to RF-9, RF-13, RF-14,
RF-17; plan, «API»).

- :func:`mode_filter_get`: the ``mode_filter`` section as the file writes it, whether it acts and what it excludes;
- :func:`mode_filter_set`: change it, one step of the history «Mode filter»;
- :func:`scale_get`: the limits of a failure (wedge or planar) as the file writes them, and one row per parameter with
  its name, whether it is ticked, its value, the current value of the block in view (internal units; None without one),
  whether it applies and why not (RF-7 to RF-9, RF-14);
- :func:`scale_set`: change the limits of a failure, or clear them all (``maximize``, RF-13), one step «Scale block»;
  turning a limit on while the persistence or the bench design act is refused (RF-14).

Values internal unless said; texts English unless the caller gives ``translate`` (the window gives ``tr``). Spec 017
exposes these by MCP.
"""

from __future__ import annotations

from typing import Callable, Mapping

from ogr_suprablock.api.ops.project import recompute
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import say

Translate = Callable[[str], str]
#: the names of the steps (texts of the interface, RF-17)
FILTER_STEP = "Mode filter"
SCALE_STEP = "Scale block"
FAILURES = ("wedge", "planar")
#: the groups of the table of the dialog and the name of each row, by the key of the parameter (texts of the interface)
GROUPS = {"trace_length": "Trace lengths", "persistence": "Maximum persistence", "block": "Block data"}
ROLE_NAMES = {"joint_1": "Joint 1", "joint_2": "Joint 2", "tension_crack": "Tension crack", "basal": "Basal joint",
              "joint": "Failure plane"}
MEASURE_NAMES = {"volume": "Volume", "weight": "Weight"}
#: why a row does not apply (texts of the interface)
REASONS = {"no_crack": "The slope has no tension crack", "no_basal": "Only with the wedge shape «basal joint»"}


def _same(text: str) -> str:
    return text


def mode_filter_get(workspace: Workspace, project_id: str) -> dict:
    """RF-1, RF-17: the mode filter as the file writes it, whether it changes a result and the options it excludes,
    and whether the wedges have a basal joint (its three options act only then)."""

    from ogr_suprablock.core.modes.model import effective, excludes
    from ogr_suprablock.core.modes.section import MODE_FILTER

    project = workspace.get(project_id).project
    found = project.section("mode_filter")
    # review R01-12: «minimum» (written by the section) and the units its values are shown in
    return {**MODE_FILTER.write(found), "effective": effective(found), "excludes": list(excludes(found)),
            "basal_shape": project.section("settings").block_shape == "basal_joint", "units": project.units}


def mode_filter_set(workspace: Workspace, project_id: str, compute: bool | None = None, **fields) -> dict:
    """RF-1, RF-17: one step «Mode filter» with the fields given (``applied`` and the options, as
    :func:`mode_filter_get` writes them; the others stay), read again whole and checked by their path."""

    from ogr_suprablock.core.modes.section import MODE_FILTER

    document = workspace.get(project_id)
    project = document.project
    current = MODE_FILTER.write(project.section("mode_filter"))
    written = {**current, **fields}
    given = fields.get("minimum")
    if isinstance(given, dict):  # review R01-12: the minimum given is merged into the one there, measure by measure
        written["minimum"] = {**current["minimum"], **{
            m: {**current["minimum"].get(m, {}), **v} if isinstance(v, dict) else v for m, v in given.items()}}
    found = MODE_FILTER.read(written, "mode_filter")
    document.edit(FILTER_STEP, project.with_section("mode_filter", found))
    recompute(workspace, project_id, compute)
    return mode_filter_get(workspace, project_id)


def _check_failure(analysis: str) -> None:
    if analysis not in FAILURES:
        raise ApiError(say("scale.unknown_failure", path="analysis", found=str(analysis)))


def _viewed(document, analysis: str, block_id):
    """The row of the block in view (the critical one by default) of the current result, or None."""

    from ogr_suprablock.core.project.document import State
    from ogr_suprablock.core.views.columns import ROWS_KEY

    result = document.results.get(analysis)
    if document.state_of(analysis) is not State.CURRENT or result is None or result.data is None:
        return None
    data = result.data
    block_id = data.get("critical") if block_id is None else block_id
    return next((r for r in data.get(ROWS_KEY[analysis]) or [] if r.get("id") == block_id), None)


def current_value(analysis: str, row, key: str):
    """The current value of a parameter in a row of a result (RF-7): the measure of the block in view."""

    if row is None:
        return None
    measure, _, role = key.partition(".")
    if not role:
        return row.get(measure)
    if analysis == "planar":
        return row.get("plane_length" if role == "joint" else "crack_length")
    if role == "tension_crack":
        return row.get("crack_trace" if measure == "trace_length" else "crack_persistence")
    return next((f.get(measure) for f in row.get("faces", ()) if f.get("role") == role), 0.0)


def _orientations(project, row, analysis: str) -> dict[str, str]:
    """The orientation of each joint of the block in view, «dip/dip direction», as the dialog of the reference names
    them («Joint 1 [45/125]»)."""

    if row is None:
        return {}
    from ogr_suprablock.core.joints.combinations import combinations

    numbers = {n.number: n for n in combinations(project.section("slope"), project.section("joints")).numbers}

    def written(number):
        found = numbers.get(number)
        return f"{found.dip:g}/{found.dip_direction:g}" if found is not None else ""

    if analysis == "planar":
        return {"joint": written(row.get("joint"))}
    joints = list(row.get("joints") or ())
    return {role: written(n) for role, n in zip(("joint_1", "joint_2"), joints)}


def scale_get(workspace: Workspace, project_id: str, analysis: str, block_id: int | None = None,
              translate: Translate | None = None) -> dict:
    """RF-7 to RF-9, RF-14, RF-17: the limits of ``analysis`` as the file writes them and one row per parameter, in
    the order of the dialog: its ``key``, ``group`` and ``name`` (with the orientation of its joint in the block in
    view), its ``quantity``, ``active`` and ``value`` (stored, internal), ``current`` (that of the block in view, the
    critical one by default; None without a current result), ``enabled`` and ``reason`` (why not). ``blocked``: what
    keeps the whole scaling off (the persistence, RF-14), or None."""

    from ogr_suprablock.core.scale.model import PARAMETERS, scale_blocked
    from ogr_suprablock.core.scale.section import write_failure

    _check_failure(analysis)
    translate = translate or _same
    document = workspace.get(project_id)
    project = document.project
    failure = project.section("scale").of(analysis)
    row = _viewed(document, analysis, block_id)
    names = _orientations(project, row, analysis)
    crack = project.section("slope").tension_crack.exists
    basal = project.section("settings").block_shape == "basal_joint"
    blocked = scale_blocked(project)
    rows = []
    for key, (measure, role, quantity) in PARAMETERS[analysis].items():
        limit = failure.limit(key)
        reason = ""
        if role == "tension_crack" and not crack:
            reason = translate(REASONS["no_crack"])
        elif role == "basal" and not basal:
            reason = translate(REASONS["no_basal"])
        if role is None:
            group, name = "block", translate(MEASURE_NAMES[measure])
        else:
            group, name = measure, translate(ROLE_NAMES[role])
            if names.get(role):
                name = f"{name} [{names[role]}]"
        current = current_value(analysis, row, key)
        rows.append({"key": key, "group": group, "group_name": translate(GROUPS[group]), "name": name,
                     "quantity": quantity, "active": bool(limit.active), "value": float(limit.value),
                     "current": None if current is None else float(current), "enabled": not reason, "reason": reason})
    return {"units": project.units, "analysis": analysis, "limits": write_failure(failure, analysis), "rows": rows,
            "block": None if row is None else row.get("id"),
            "blocked": blocked.render(translate) if blocked is not None else None,
            "scaled": bool(failure.active())}


def scale_set(workspace: Workspace, project_id: str, analysis: str, limits: Mapping | None = None,
              maximize: bool = False, compute: bool | None = None) -> dict:
    """RF-10, RF-13, RF-14, RF-17: one step «Scale block» with the ``limits`` of ``analysis`` given (key of the
    parameter → ``{"active", "value"}``, either or both; the others stay), checked by their path
    (``scale.wedge.volume.value``), or every limit cleared with ``maximize`` (their values kept). Turning a limit on
    while the persistence or the bench design act is refused (RF-14)."""

    from ogr_suprablock.core.scale.model import PARAMETERS, scale_blocked
    from ogr_suprablock.core.scale.section import SCALE

    _check_failure(analysis)
    document = workspace.get(project_id)
    project = document.project
    scale = project.section("scale")
    failure = scale.of(analysis)
    written = SCALE.write(scale)

    def node(key: str) -> dict:
        measure, _, role = key.partition(".")
        return written[analysis][measure][role] if role else written[analysis][measure]

    if maximize:
        for key in PARAMETERS[analysis]:
            node(key)["active"] = False
    else:
        for key, given in (limits or {}).items():
            if key not in PARAMETERS[analysis]:
                raise ApiError(say("scale.unknown_limit", path=f"limits.{key}", found=str(key)))
            node(key).update(given if isinstance(given, Mapping) else {"value": given})
    found = SCALE.read(written, "scale")  # checks every value by its path
    turned_on = set(found.of(analysis).active()) - set(failure.active())
    reason = scale_blocked(project)
    if turned_on and reason is not None:
        raise ApiError(reason)
    document.edit(SCALE_STEP, project.with_section("scale", found))
    recompute(workspace, project_id, compute)
    return scale_get(workspace, project_id, analysis)
