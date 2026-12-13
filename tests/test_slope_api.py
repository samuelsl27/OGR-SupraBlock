# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 002, RF-18, RF-21, RF-22: the slope through the API, without a window."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from _fakes import CALLS, WEDGE, analyses

from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.ops.slope import GEOMETRY_STEP, PROPERTIES_STEP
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


def test_the_operations_are_in_the_table():
    assert {"slope_get", "slope_geometry_set", "slope_properties_set"} <= set(OPERATIONS)
    assert (GEOMETRY_STEP, PROPERTIES_STEP) == ("Slope geometry", "Slope properties")


def test_slope_get_gives_the_data_its_geometry_and_no_problem():
    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        got = call(workspace, "slope_get", project_id=pid)
        assert got["units"] == "metric_kpa"
        assert got["slope"]["face"] == {"dip": 65.0, "dip_direction": 185.0, "height": 15.0, "overhanging": False,
                                        "use_default_length": False, "length": 25.0}
        assert got["slope"]["material"] == {"unit_weight": 26.0, "rock_friction_angle": 38.0, "rock_cohesion": 0.0,
                                            "rock_tensile_strength": 0.0}  # spec 018
        geometry = got["geometry"]
        assert geometry["problems"] == [] and round(geometry["facing"], 9) == 185.0
        assert round(geometry["crest_trend"], 9) == 95.0 and geometry["length_limit"] == 25.0
        assert set(geometry["half_spaces"]) == {"face", "upper_face", "base", "bench"}


def test_each_change_is_one_named_step_and_the_same_again_is_none():
    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        summary = call(workspace, "slope_geometry_set", project_id=pid, face={"height": 20.0},
                       tension_crack={"exists": True, "distance": 2.0})
        assert summary["undo"] == "Slope geometry" and summary["modified"]
        slope = summary["slope"]["slope"]
        assert slope["face"]["height"] == 20.0 and slope["face"]["dip"] == 65.0  # the rest is kept
        assert slope["tension_crack"]["exists"] and slope["tension_crack"]["distance"] == 2.0
        call(workspace, "slope_geometry_set", project_id=pid, face={"height": 20.0})
        assert workspace.get(pid).history.steps() == ["Slope geometry"]
        summary = call(workspace, "slope_properties_set", project_id=pid, material={"unit_weight": 27.0})
        assert summary["undo"] == "Slope properties"
        call(workspace, "slope_geometry_set", project_id=pid, origin=[1, 2, 3])
        assert workspace.get(pid).project.section("slope").origin == (1.0, 2.0, 3.0)
        assert workspace.get(pid).history.steps() == ["Slope geometry", "Slope properties", "Slope geometry"]


def test_a_value_out_of_range_or_faces_that_make_no_slope_are_refused_and_change_nothing():
    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        before = workspace.get(pid).project
        error = _refused(workspace, "slope_geometry_set", project_id=pid, face={"dip": 95})
        assert error.said.code == "field.between" and error.path == "slope.face.dip"
        error = _refused(workspace, "slope_geometry_set", project_id=pid, upper_face={"dip": 70})
        assert error.said.code == "slope.not_a_slope" and "rises from the crest" in error.said.english
        error = _refused(workspace, "slope_geometry_set", project_id=pid, face={"colour": "red"})
        assert error.said.code == "field.unknown" and error.path == "slope.face.colour"
        error = _refused(workspace, "slope_properties_set", project_id=pid, material={"unit_weight": 0})
        assert error.said.code == "field.positive" and error.path == "slope.material.unit_weight"
        assert workspace.get(pid).project is before and workspace.get(pid).history.steps() == []


def test_undo_gives_the_slope_back_and_a_change_recomputes_as_the_settings_do():
    with analyses(WEDGE):
        workspace = Workspace(auto_compute=True)
        pid = _new(workspace)
        CALLS.clear()
        call(workspace, "slope_geometry_set", project_id=pid, face={"overhanging": True, "dip": 70.0,
                                                                     "dip_direction": 5.0})
        assert CALLS == ["wedge"]  # the slope is in the fingerprint of the model: the result was out of date
        call(workspace, "undo", project_id=pid)
        face = workspace.get(pid).project.section("slope").face
        assert (face.overhanging, face.dip, face.dip_direction) == (False, 65.0, 185.0)


def test_the_slope_goes_to_the_file_and_comes_back():
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-slope-"))
    try:
        with analyses():
            workspace = Workspace()
            pid = _new(workspace)
            call(workspace, "slope_geometry_set", project_id=pid, upper_face={"dip": 15.0, "bench_width": 9.0},
                 base={"inclination": 40.0})
            call(workspace, "project_save", project_id=pid, path=str(folder / "talud.ogrsb"))
            other = Workspace()
            opened = call(other, "project_open", path=str(folder / "talud.ogrsb"))["project_id"]
            assert other.get(opened).project.section("slope") == workspace.get(pid).project.section("slope")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_a_file_with_faces_that_make_no_slope_opens_and_says_why():
    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        document = workspace.get(pid)
        from ogr_suprablock.core.slope.section import with_group

        bad = with_group(document.project.section("slope"), "upper_face", dip=70.0)
        document.edit("test", document.project.with_section("slope", bad))
        got = call(workspace, "slope_get", project_id=pid)
        assert [p["code"] for p in got["geometry"]["problems"]] == ["slope.not_a_slope"]
        # the properties can still be changed: the problem is of the geometry
        call(workspace, "slope_properties_set", project_id=pid, material={"unit_weight": 25.0})
