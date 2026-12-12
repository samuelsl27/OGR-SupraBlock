# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015, RF-4, RF-7 to RF-9, RF-13, RF-14, RF-17: the mode filter and the scaling by the API: read and change them
in one step that undoes, the refusals, the current values of the block in view and the table with the blocks the
filter excludes."""

from __future__ import annotations

from dataclasses import replace

from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import TensionCrack


def _workspace(project=None, auto=False):
    workspace = Workspace(auto_compute=auto)
    return workspace, workspace.add(Document(project or default_project("metric_kpa")))


def _error(workspace, project_id, name, **arguments):
    try:
        call(workspace, name, project_id=project_id, **arguments)
    except ProjectError as error:
        return error.said
    raise AssertionError(f"{name} should have been refused")


def test_the_operations_are_in_the_api():
    assert {"mode_filter_get", "mode_filter_set", "scale_get", "scale_set"} <= set(OPERATIONS)


def test_the_filter_changes_in_one_step_that_undoes():
    """RF-17 and B9."""

    workspace, pid = _workspace()
    found = call(workspace, "mode_filter_get", project_id=pid)
    assert not found["applied"] and not found["effective"] and found["excludes"] == [] and not found["basal_shape"]
    got = call(workspace, "mode_filter_set", project_id=pid, applied=True, joint_2=False)
    assert got["effective"] and got["excludes"] == ["joint_2"]
    assert workspace.get(pid).history.steps() == ["Mode filter"]
    said = _error(workspace, pid, "mode_filter_set", stable="no")
    assert said.code == "field.type" and "mode_filter.stable" in said.english
    assert _error(workspace, pid, "mode_filter_set", sliding=True).code == "field.unknown"
    call(workspace, "undo", project_id=pid)
    assert not workspace.get(pid).project.section("mode_filter").applied


def test_the_rows_of_the_wedge_with_the_current_values_of_the_block_in_view():
    """RF-7, RF-8, NFR (d): the parameters of the wedge in the order of the dialog, named with the orientation of the
    joints of the block in view (as the reference: «Joint 1 [45/125]»), its current values; the crack and the basal
    rows grey with their reason."""

    workspace, pid = _workspace(auto=True)
    call(workspace, "compute", project_id=pid)
    found = call(workspace, "scale_get", project_id=pid, analysis="wedge")
    rows = {r["key"]: r for r in found["rows"]}
    assert list(rows) == ["trace_length.joint_1", "trace_length.joint_2", "trace_length.tension_crack",
                          "trace_length.basal", "persistence.joint_1", "persistence.joint_2",
                          "persistence.tension_crack", "persistence.basal", "volume", "weight"]
    assert rows["trace_length.joint_1"]["name"] == "Joint 1 [45/125]" and rows["trace_length.joint_1"]["group"] == \
        "trace_length"
    for key, expected, half in (("trace_length.joint_1", 20.95, 0.005), ("trace_length.joint_2", 16.34, 0.005),
                                ("persistence.joint_1", 22.45, 0.005), ("persistence.joint_2", 22.45, 0.005),
                                ("volume", 245.6, 0.05), ("weight", 6385.71, 0.005)):
        assert abs(rows[key]["current"] - expected) <= half, key
    assert not rows["trace_length.tension_crack"]["enabled"] and "tension crack" in rows["trace_length.tension_crack"][
        "reason"]
    assert not rows["persistence.basal"]["enabled"] and "basal" in rows["persistence.basal"]["reason"]
    assert found["block"] == 1 and found["blocked"] is None and not found["scaled"]
    planar = call(workspace, "scale_get", project_id=pid, analysis="planar")
    names = [(r["key"], r["name"]) for r in planar["rows"]]
    assert names[0] == ("persistence.joint", "Failure plane [30/185]") and len(names) == 4
    assert abs(planar["rows"][0]["current"] - 27.67) < 0.005
    # without a current result there is no current value
    call(workspace, "mode_filter_set", project_id=pid, applied=True, both=False, compute=False)
    assert all(r["current"] is None for r in call(workspace, "scale_get", project_id=pid, analysis="wedge")["rows"])


def test_the_scaling_changes_in_one_step_and_maximize_clears_it():
    """RF-13, RF-17: a limit ticked scales the wedge; «Maximize» clears every limit in one step, keeping the values."""

    workspace, pid = _workspace(auto=True)
    got = call(workspace, "scale_set", project_id=pid, analysis="wedge",
               limits={"trace_length.joint_1": {"active": True, "value": 10.0}, "volume": {"value": 50.0}})
    assert got["scaled"] and workspace.get(pid).history.steps() == ["Scale block"]
    rows = {r["key"]: r for r in got["rows"]}
    assert abs(rows["trace_length.joint_1"]["current"] - 10.0) < 1e-9 and rows["volume"]["value"] == 50.0
    assert not rows["volume"]["active"]
    cleared = call(workspace, "scale_set", project_id=pid, analysis="wedge", maximize=True)
    rows = {r["key"]: r for r in cleared["rows"]}
    assert not cleared["scaled"] and rows["trace_length.joint_1"]["value"] == 10.0
    assert abs(rows["trace_length.joint_1"]["current"] - 20.95) < 0.005
    call(workspace, "undo", project_id=pid)
    assert workspace.get(pid).project.section("scale").wedge.active() == {"trace_length.joint_1": 10.0}


def test_the_refusals_of_the_scaling():
    """«Casos límite» and RF-14: a value of 0, a parameter or a failure that does not exist, and turning a limit on
    with the persistence acting."""

    workspace, pid = _workspace()
    said = _error(workspace, pid, "scale_set", analysis="wedge", limits={"volume": {"active": True, "value": 0.0}})
    assert said.code == "field.positive" and "scale.wedge.volume.value" in said.english
    assert _error(workspace, pid, "scale_set", analysis="wedge", limits={"height": 3.0}).code == "scale.unknown_limit"
    assert _error(workspace, pid, "scale_set", analysis="toppling", limits={}).code == "scale.unknown_failure"
    assert _error(workspace, pid, "scale_get", analysis="toppling").code == "scale.unknown_failure"
    call(workspace, "bench_set", project_id=pid, persistence={"active": True})
    call(workspace, "settings_set", project_id=pid, probabilistic=True)
    assert "persistence" in call(workspace, "scale_get", project_id=pid, analysis="planar")["blocked"]
    said = _error(workspace, pid, "scale_set", analysis="planar", limits={"volume": {"active": True}})
    assert said.code == "scale.blocked_persistence"
    call(workspace, "scale_set", project_id=pid, analysis="planar", limits={"volume": {"value": 5.0}})  # nothing on
    # and the other way: with a limit on, the persistence cannot be turned on
    workspace, pid = _workspace()
    call(workspace, "scale_set", project_id=pid, analysis="planar", limits={"volume": {"active": True}})
    said = _error(workspace, pid, "bench_set", persistence={"active": True})
    assert said.code == "bench.blocked_scale"


def test_the_crack_row_applies_with_a_crack():
    project = default_project("metric_kpa")
    slope = project.section("slope")
    project = project.with_section("slope", replace(slope, tension_crack=TensionCrack(True, 70.0, 185.0, 3.0)))
    workspace, pid = _workspace(project, auto=True)
    call(workspace, "compute", project_id=pid)
    rows = {r["key"]: r for r in call(workspace, "scale_get", project_id=pid, analysis="wedge")["rows"]}
    assert rows["trace_length.tension_crack"]["enabled"] and rows["trace_length.tension_crack"]["current"] > 0.0


def test_the_table_shows_the_blocks_excluded_when_asked():
    """RF-4, RF-5: the excluded blocks after the others, with the column «Excluded By»; not by default; the message
    of the table says the filter."""

    workspace, pid = _workspace(auto=True)
    call(workspace, "mode_filter_set", project_id=pid, applied=True, both=False)
    table = call(workspace, "results_table", project_id=pid, analysis="wedge")
    assert table["rows"] == [] and table["excluded_count"] == 1
    assert table["message"] == "The mode filter excludes every block"
    shown = call(workspace, "results_table", project_id=pid, analysis="wedge", excluded=True)
    [row] = shown["rows"]
    assert row["excluded"] and shown["columns"][-1]["key"] == "excluded_by"
    assert row["texts"][-1] == "Sliding on joints 1 and 2"
    planar = call(workspace, "results_table", project_id=pid, analysis="planar", excluded=True)
    assert planar["excluded_count"] == 0 and all(not r["excluded"] for r in planar["rows"])
    assert planar["columns"][-1]["key"] != "excluded_by"
