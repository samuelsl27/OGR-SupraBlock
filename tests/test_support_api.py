# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 009, RF-2, RF-4, RF-14, RF-22, RF-24: the support through the API, without a window."""

from __future__ import annotations

from _fakes import analyses

from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.ops.support import PATTERNS_STEP, PROPERTIES_STEP, SHOTCRETE_STEP, SPOT_BOLTS_STEP
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError


def _new(workspace: Workspace) -> str:
    return call(workspace, "project_new")["project_id"]


def _refused(workspace, name, **arguments) -> ProjectError:
    try:
        call(workspace, name, **arguments)
    except ProjectError as error:
        return error
    raise AssertionError(f"{name} accepted {arguments}")


def test_the_operations_are_in_the_table_with_their_steps():
    assert {"support_get", "bolt_properties_set", "bolt_patterns_set", "spot_bolts_set",
            "shotcrete_set"} <= set(OPERATIONS)
    assert (PROPERTIES_STEP, PATTERNS_STEP, SPOT_BOLTS_STEP, SHOTCRETE_STEP) == (
        "Bolt properties", "Bolt patterns", "Spot bolts", "Shotcrete")


def test_a_new_project_has_a_bolt_property_and_no_support():
    with analyses():
        workspace = Workspace()
        got = call(workspace, "support_get", project_id=_new(workspace))
        assert got["units"] == "metric_kpa" and got["design"] is False and not got["bolt_force_couple"]
        support = got["support"]
        assert [p["key"] for p in support["bolt_properties"]] == ["b1"] and support["patterns"] == []
        assert support["spot_bolts"] == [] and support["shotcrete"]["apply"] is False
        assert got["users"] == {"b1": {"patterns": [], "spot_bolts": []}}


def test_each_operation_is_one_named_step_that_undo_takes_back():
    """RF-22: each dialog, one step with its name; undo brings the support back; no change, no step."""

    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        properties = call(workspace, "support_get", project_id=pid)["support"]["bolt_properties"]
        changed = [{**properties[0], "kind": "simple_bolt_force", "active": False}]
        call(workspace, "bolt_properties_set", project_id=pid, properties=changed)
        call(workspace, "bolt_patterns_set", project_id=pid,
             patterns=[{"length": 20.0, "orientation": "trend_plunge", "trend": 225.0, "plunge": 15.0,
                        "horizontal_spacing": 2.0, "vertical_spacing": 2.0}])
        call(workspace, "spot_bolts_set", project_id=pid, bolts=[{"horizontal": -3.0, "vertical": 4.0}])
        summary = call(workspace, "shotcrete_set", project_id=pid, apply=True, thickness=0.2)
        document = workspace.get(pid)
        assert document.history.steps() == [PROPERTIES_STEP, PATTERNS_STEP, SPOT_BOLTS_STEP, SHOTCRETE_STEP]
        support = document.project.section("support")
        [pattern], [spot] = support.patterns, support.spot_bolts
        assert support.bolt_properties[0].kind == "simple_bolt_force" and not support.bolt_properties[0].active
        assert pattern.property == "b1" and pattern.horizontal_spacing == 2.0 and pattern.face == "slope_face"
        assert spot.horizontal == -3.0 and spot.length == 15.0 and support.shotcrete.thickness == 0.2
        assert summary["support"]["users"]["b1"] == {"patterns": [1], "spot_bolts": [1]}
        call(workspace, "shotcrete_set", project_id=pid, apply=True)  # no change: no step
        assert len(document.history.steps()) == 4
        call(workspace, "undo", project_id=pid)
        assert not workspace.get(pid).project.section("support").shotcrete.apply


def test_a_bad_datum_is_refused_by_its_path_and_leaves_the_model():
    """RF-2: the path of the datum, as a file names it; nothing changes."""

    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        before = workspace.get(pid).project
        for name, arguments, path in (
                ("bolt_patterns_set", {"patterns": [{"horizontal_spacing": 0.0}]},
                 "support.patterns[0].horizontal_spacing"),
                ("bolt_patterns_set", {"patterns": [{"property": "b7"}]}, "support.patterns[0].property"),
                ("spot_bolts_set", {"bolts": [{"plunge": 95.0}]}, "support.spot_bolts[0].plunge"),
                ("shotcrete_set", {"strength": -1.0}, "support.shotcrete.strength")):
            error = _refused(workspace, name, project_id=pid, **arguments)
            assert getattr(error, "path", None) == path, (name, error.said.english)
        assert workspace.get(pid).project is before and workspace.get(pid).history.steps() == []


def test_a_property_in_use_cannot_be_taken_away():
    """RF-4: the patterns and the spot bolts that use it are named."""

    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        call(workspace, "bolt_patterns_set", project_id=pid, patterns=[{}])
        error = _refused(workspace, "bolt_properties_set", project_id=pid, properties=[])
        assert error.said.code == "support.property_in_use" and "1" in error.said.english


def test_the_box_of_the_force_couple_is_a_setting():
    """RF-14: ``settings_set(bolt_force_couple=…)`` makes a step «Project settings» and ``settings_get`` gives it."""

    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        call(workspace, "settings_set", project_id=pid, bolt_force_couple=True)
        assert call(workspace, "settings_get", project_id=pid)["bolt_force_couple"] is True
        assert workspace.get(pid).history.steps() == ["Project settings"]


def test_the_result_changes_with_the_support():
    """RF-24: the same calculation as the core, through the API: the shotcrete raises the least FS of the wedges."""

    workspace = Workspace()
    pid = _new(workspace)
    call(workspace, "compute", project_id=pid)
    before = workspace.get(pid).results["wedge"].data["min_fs"]
    call(workspace, "shotcrete_set", project_id=pid, apply=True, thickness=0.3, compute=True)
    after = workspace.get(pid).results["wedge"].data
    assert after["min_fs"] > before and after["support"]["shotcrete"]["apply"]
