# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 007, RF-2, RF-13, RF-17 to RF-22, RF-24, RF-27: the water through the API, without a window."""

from __future__ import annotations

from _fakes import analyses

from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.ops.slope import PROPERTIES_STEP
from ogr_suprablock.api.ops.water import DELETE_SURFACE_STEP, SURFACE_STEP
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.project.compute import compute as compute_results
from ogr_suprablock.core.water.section import WATER

from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS


def _new(workspace: Workspace, **arguments) -> str:
    return call(workspace, "project_new", **arguments)["project_id"]


def _refused(workspace, name, **arguments) -> ProjectError:
    try:
        call(workspace, name, **arguments)
    except ProjectError as error:
        return error
    raise AssertionError(f"{name} accepted {arguments}")


def test_the_operations_are_in_the_table():
    assert {"water_get", "phreatic_surface_set", "phreatic_surface_delete", "water_pressure"} <= set(OPERATIONS)
    assert (SURFACE_STEP, DELETE_SURFACE_STEP) == ("Phreatic surface", "Delete phreatic surface")


def test_a_new_project_is_dry_with_the_water_of_its_unit_system():
    """RF-2: 9.81 kN/m³ in the metric systems and 62.4 lb/ft³ in the imperial ones (OGR-CoreBlock 012), in kN/m³."""

    with analyses():
        workspace = Workspace()
        got = call(workspace, "water_get", project_id=_new(workspace))
        assert got["units"] == "metric_kpa" and got["problems"] == []
        assert got["water"]["groundwater"] == {"method": "dry", "elevation": 0.0, "unit_weight": 9.81, "hu": 1.0,
                                               "percent": 100.0, "peak": "mid_height"}  # R01-30 (format 18)
        imperial = _new(workspace, defaults={"units": "imperial_psf"})
        water = call(workspace, "water_get", project_id=imperial)["water"]
        expected = 62.4 * 4.4482216152605 / 0.3048 ** 3 / 1000.0  # lb/ft³ in kN/m³
        assert abs(water["groundwater"]["unit_weight"] - expected) < 1e-9
        assert abs(water["ponded"]["unit_weight"] - expected) < 1e-9


def test_the_properties_of_the_slope_change_the_material_and_the_water_in_one_step():
    """RF-22: «Slope properties» takes the material and the water, in part, as one step; slope_get gives the water."""

    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        summary = call(workspace, "slope_properties_set", project_id=pid, material={"unit_weight": 25.0},
                       water={"groundwater": {"method": "elevation", "elevation": -5.0},
                              "ponded": {"apply": True, "elevation": -10.0}})
        assert summary["undo"] == PROPERTIES_STEP
        water = call(workspace, "slope_get", project_id=pid)["water"]
        assert water["groundwater"]["method"] == "elevation" and water["groundwater"]["hu"] == 1.0
        assert water["ponded"] == {"apply": True, "elevation": -10.0, "unit_weight": 9.81, "enters_joints": False}
        assert call(workspace, "slope_get", project_id=pid)["slope"]["material"]["unit_weight"] == 25.0
        call(workspace, "undo", project_id=pid)
        assert call(workspace, "water_get", project_id=pid)["water"]["groundwater"]["method"] == "dry"


def test_a_wrong_water_is_refused_by_its_path_and_the_model_is_left():
    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        before = call(workspace, "water_get", project_id=pid)
        error = _refused(workspace, "slope_properties_set", project_id=pid, water={"groundwater": {"hu": 1.5}})
        assert error.said.fields["path"] == "water.groundwater.hu"
        error = _refused(workspace, "slope_properties_set", project_id=pid, water={"tension_crack": {"pressure": -1.0}})
        assert error.said.fields["path"] == "water.tension_crack.pressure"
        assert call(workspace, "water_get", project_id=pid) == before
        assert call(workspace, "history", project_id=pid)["steps"] == []


def test_the_phreatic_surface_is_set_deleted_and_undone():
    """RF-17, RF-19, RF-20: a step «Phreatic surface», another «Delete phreatic surface» that undo takes back; a
    surface of one point or with the x not growing is refused by its path; with none there is nothing to delete."""

    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        summary = call(workspace, "phreatic_surface_set", project_id=pid, points=[[-10.0, -5.0], [15.0, -5.0]])
        assert summary["undo"] == SURFACE_STEP
        assert summary["water"]["water"]["phreatic_surface"] == [[-10.0, -5.0], [15.0, -5.0]]
        error = _refused(workspace, "phreatic_surface_set", project_id=pid, points=[[0.0, 1.0], [0.0, 2.0]])
        assert error.said.code == "water.surface_order" and error.said.fields["path"] == "water.phreatic_surface[1][0]"
        assert _refused(workspace, "phreatic_surface_set", project_id=pid, points=[[0.0, 1.0]]).said.code == \
            "water.surface_points"
        assert call(workspace, "phreatic_surface_delete", project_id=pid)["undo"] == DELETE_SURFACE_STEP
        assert call(workspace, "water_get", project_id=pid)["water"]["phreatic_surface"] == []
        assert _refused(workspace, "phreatic_surface_delete", project_id=pid).said.code == "water.nothing_to_delete"
        call(workspace, "undo", project_id=pid)
        assert len(call(workspace, "water_get", project_id=pid)["water"]["phreatic_surface"]) == 2


def test_the_api_says_the_surface_that_is_missing():
    """RF-13: the method «water surface» without a surface: the joints dry and the message."""

    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        call(workspace, "slope_properties_set", project_id=pid, water={"groundwater": {"method": "water_surface"}})
        [problem] = call(workspace, "water_get", project_id=pid)["problems"]
        assert problem["code"] == "water.no_surface" and "dry" in problem["message"]


def test_the_pressure_at_points_for_the_contours():
    """RF-24: the pressure of the groundwater and of the ponded water at the points given, kPa; null where the method
    gives none (dry)."""

    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        dry = call(workspace, "water_pressure", project_id=pid, points=[[0.0, 0.0, -15.0]])
        assert dry["groundwater"] is None and dry["ponded"] is None
        call(workspace, "slope_properties_set", project_id=pid,
             water={"groundwater": {"method": "elevation", "elevation": -5.0}, "ponded": {"apply": True}})
        got = call(workspace, "water_pressure", project_id=pid, points=[[0.0, 0.0, -15.0], [0.0, 0.0, 1.0]])
        assert abs(got["groundwater"][0] - 98.1) < 1e-9 and got["groundwater"][1] == 0.0
        assert abs(got["ponded"][0] - 147.15) < 1e-9 and got["ponded"][1] == 0.0
        assert got["units"] == "metric_kpa"


def test_the_result_of_the_api_is_that_of_the_core():
    """RF-27: tutorial 3 by the API (its slope and joints given in the core, its water by the API) and by the core."""

    from test_water_validation import TUTORIAL_3_WATER, _tutorial_3_project

    workspace = Workspace()
    pid = _new(workspace, compute=False)
    document = workspace.get(pid)
    document.edit("Tutorial 1", document.project.with_section("slope", TUTORIAL_1)
                  .with_section("joints", TUTORIAL_1_JOINTS))
    written = WATER.write(TUTORIAL_3_WATER)
    call(workspace, "slope_properties_set", project_id=pid, water={k: v for k, v in written.items()
                                                                     if k != "phreatic_surface"}, compute=False)
    call(workspace, "phreatic_surface_set", project_id=pid, points=written["phreatic_surface"], compute=True)
    # the loads of the project, whose pressures a new project gives normal to the face (R01-25)
    expected = compute_results(_tutorial_3_project().with_section("loads", document.project.section("loads")))
    for key in ("wedge", "planar", "toppling"):
        assert document.results[key].data == expected[key].data
