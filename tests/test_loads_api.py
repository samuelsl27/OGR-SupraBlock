# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 008, RF-21, RF-23: the loads through the API, without a window."""

from __future__ import annotations

from _fakes import analyses

from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.ops.loads import APPLICATION_STEP, POINT_LOADS_STEP, PRESSURE_STEP, SEISMIC_STEP
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.project.compute import compute as compute_results


def _new(workspace: Workspace) -> str:
    return call(workspace, "project_new")["project_id"]


def _refused(workspace, name, **arguments) -> ProjectError:
    try:
        call(workspace, name, **arguments)
    except ProjectError as error:
        return error
    raise AssertionError(f"{name} accepted {arguments}")


def test_the_operations_are_in_the_table_with_their_steps():
    assert {"loads_get", "pressure_loads_set", "seismic_load_set", "point_loads_set",
            "force_application_set"} <= set(OPERATIONS)
    assert (PRESSURE_STEP, SEISMIC_STEP, POINT_LOADS_STEP, APPLICATION_STEP) == (
        "Pressure loads", "Seismic load", "Point loads", "Point of force application")


def test_a_new_project_has_no_loads_and_no_standard():
    with analyses():
        workspace = Workspace()
        got = call(workspace, "loads_get", project_id=_new(workspace))
        assert got["units"] == "metric_kpa" and got["design"] is False and got["standard"] == "none"
        assert got["loads"]["point_loads"] == [] and got["loads"]["application"] == {"sliding": 0.75, "shearing": 0.75,
                                                                                           "flexural": 0.9}  # spec 018


def test_each_operation_is_one_named_step_that_undo_takes_back():
    """RF-21: each dialog, one step with its name; undo brings the loads back; no change, no step."""

    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        call(workspace, "pressure_loads_set", project_id=pid, slope_face={"apply": True, "trend": 225.0, "plunge": 15.0,
                                                                          "pressure": 30.0})
        call(workspace, "seismic_load_set", project_id=pid, horizontal=0.1, vertical=-0.05)
        summary = call(workspace, "point_loads_set", project_id=pid,
                       loads=[{"trend": 168.0, "plunge": 70.0, "magnitude": 180.0, "face": "upper_face"}])
        call(workspace, "force_application_set", project_id=pid, sliding=0.9)
        document = workspace.get(pid)
        assert document.history.steps() == [PRESSURE_STEP, SEISMIC_STEP, POINT_LOADS_STEP, APPLICATION_STEP]
        loads = document.project.section("loads")
        assert loads.slope_face.apply and loads.slope_face.pressure == 30.0 and loads.seismic.vertical == -0.05
        [point] = loads.point_loads
        assert point.face == "upper_face" and point.effect == "neutral" and loads.application.sliding == 0.9
        assert summary["loads"]["loads"]["point_loads"][0]["magnitude"] == 180.0
        call(workspace, "seismic_load_set", project_id=pid, horizontal=0.1)  # the same: no step
        assert len(document.history.steps()) == 4
        call(workspace, "undo", project_id=pid)
        call(workspace, "undo", project_id=pid)
        assert workspace.get(pid).project.section("loads").point_loads == ()


def test_a_bad_value_is_refused_by_its_path_and_leaves_the_model():
    """RF-2, RF-23."""

    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        before = workspace.get(pid).project
        for name, arguments, path in (
                ("pressure_loads_set", {"upper_face": {"plunge": 95.0}}, "loads.pressure.upper_face.plunge"),
                ("seismic_load_set", {"direction": "sideways"}, "loads.seismic.direction"),
                ("seismic_load_set", {"vector": [1.0, 2.0]}, "loads.seismic.vector"),
                ("point_loads_set", {"loads": [{"magnitude": 1.0}, {"magnitude": -1.0}]},
                 "loads.point_loads[1].magnitude"),
                ("force_application_set", {"sliding": 0.3}, "loads.application.sliding")):
            error = _refused(workspace, name, project_id=pid, **arguments)
            assert error.path == path, (name, error.path)
        assert workspace.get(pid).project is before and workspace.get(pid).history.steps() == []


def test_the_same_loads_by_the_api_give_the_results_of_the_core():
    """RF-23: what the API computes is what the core computes with the same project."""

    workspace = Workspace()
    pid = _new(workspace)
    call(workspace, "seismic_load_set", project_id=pid, horizontal=0.1, compute=True)
    document = workspace.get(pid)
    expected = compute_results(document.project)
    for key in ("wedge", "planar", "toppling"):
        assert document.results[key].data["min_fs"] == expected[key].data["min_fs"], key
