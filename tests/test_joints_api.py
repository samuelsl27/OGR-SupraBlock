# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 003, RF-11, RF-20 to RF-22 and decision 9: the joints through the API, without a window."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from _fakes import analyses

from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.ops.joints import IMPORT_STEP, ORIENTATION_STEP, ORIENTATIONS_STEP, PROPERTIES_STEP
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError


def _new(workspace: Workspace, **arguments) -> str:
    return call(workspace, "project_new", **arguments)["project_id"]


def _refused(workspace, name, **arguments) -> ProjectError:
    try:
        call(workspace, name, **arguments)
    except ProjectError as error:
        return error
    raise AssertionError(f"{name} accepted {arguments}")


def _get(workspace, pid) -> dict:
    return call(workspace, "joints_get", project_id=pid)


def test_the_operations_are_in_the_table_with_their_steps():
    assert {"joints_get", "joint_orientations_set", "joint_properties_set", "joint_orientation_set",
            "joints_import"} <= set(OPERATIONS)
    assert (ORIENTATIONS_STEP, PROPERTIES_STEP, ORIENTATION_STEP, IMPORT_STEP) == (
        "Joint orientations", "Joint properties", "Joint orientation", "Import joints")


def test_joints_get_gives_the_joints_their_numbers_and_their_combinations():
    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        got = _get(workspace, pid)
        assert got["units"] == "metric_kpa"
        assert [f["name"] for f in got["joints"]["families"]] == ["Joint set 1"]
        combos = got["combinations"]
        assert [n["number"] for n in combos["numbers"]] == [1, 2, 3, 4]
        assert len(combos["wedge"]["tested"]) == 6 and combos["planar"]["tested"] == [3]
        assert [t["joint"] for t in combos["toppling"]["tested"]] == [4]


def test_the_default_names_follow_the_caller():
    with analyses():
        workspace = Workspace()
        pid = _new(workspace, names={"joint_set": "Familia 1", "joint_property": "Propiedad de junta 1"})
        joints = _get(workspace, pid)["joints"]
        assert joints["families"][0]["name"] == "Familia 1" and joints["properties"][0]["name"] == "Propiedad de junta 1"
        assert not call(workspace, "project_summary", project_id=pid)["modified"]


def test_changing_the_orientations_is_one_named_step_and_the_same_again_is_none():
    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        families = _get(workspace, pid)["joints"]["families"]
        new = dict(families[0], key="new-1", name="Bedding", orientations=[
            {"dip": 50.0, "dip_direction": 180.0, "property": "p1"}])
        families[0]["planar"]["lateral_limits"] = 25.0
        summary = call(workspace, "joint_orientations_set", project_id=pid, families=families + [new])
        assert summary["undo"] == "Joint orientations" and summary["modified"]
        joints = summary["joints"]["joints"]
        assert [f["key"] for f in joints["families"]] == ["f1", "f2"]  # a new key is renamed
        assert joints["families"][0]["planar"]["lateral_limits"] == 25.0
        assert summary["joints"]["combinations"]["planar"]["tested"] == [3, 5]
        steps = len(call(workspace, "history", project_id=pid)["steps"])
        call(workspace, "joint_orientations_set", project_id=pid, families=joints["families"])
        assert len(call(workspace, "history", project_id=pid)["steps"]) == steps
        call(workspace, "undo", project_id=pid)
        assert len(_get(workspace, pid)["joints"]["families"]) == 1


def test_what_is_not_valid_is_refused_and_the_model_is_left_as_it_was():
    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        families = _get(workspace, pid)["joints"]["families"]
        families[0]["included"] = False
        error = _refused(workspace, "joint_orientations_set", project_id=pid, families=families)
        assert error.said.code == "joints.none_included"  # RF-5
        families[0]["included"], families[0]["orientations"] = True, []
        assert _refused(workspace, "joint_orientations_set", project_id=pid,
                        families=families).said.code == "joints.empty_set"  # RF-5b
        families = _get(workspace, pid)["joints"]["families"]
        families[0]["toppling"]["spacing"] = 0.0
        error = _refused(workspace, "joint_orientations_set", project_id=pid, families=families)
        assert error.path == "joints.families[0].toppling.spacing"
        assert call(workspace, "project_summary", project_id=pid)["undo"] is None


def test_a_property_in_use_is_deleted_only_with_the_one_that_replaces_it():
    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        first = _get(workspace, pid)["joints"]["properties"][0]  # a new project brings two (R01-25): the first
        second = dict(first, key="new-1", name="Rough", model="barton_bandis")
        summary = call(workspace, "joint_properties_set", project_id=pid, properties=[first, second])
        properties = summary["joints"]["joints"]["properties"]
        # p2 was the second property of the new project (R01-25), left out here: a key is not used again
        assert summary["undo"] == "Joint properties" and [p["key"] for p in properties] == ["p1", "p3"]
        error = _refused(workspace, "joint_properties_set", project_id=pid, properties=[properties[1]])
        assert error.said.code == "joints.property_in_use"
        assert "1, 2, 3, 4" in error.said.english and "Joint set 1" in error.said.english
        summary = call(workspace, "joint_properties_set", project_id=pid, properties=[properties[1]],
                       replacements={"p1": "p3"})
        family = summary["joints"]["joints"]["families"][0]
        assert {o["property"] for o in family["orientations"]} == {"p3"} and family["toppling"]["base_property"] == "p3"
        assert len(call(workspace, "history", project_id=pid)["steps"]) == 2  # one step each
        bad = _refused(workspace, "joint_properties_set", project_id=pid, properties=[dict(properties[1], waviness=95.0)])
        assert bad.path == "joints.properties[0].waviness"


def test_one_orientation_by_its_number_is_one_step():
    with analyses():
        workspace = Workspace()
        pid = _new(workspace)
        summary = call(workspace, "joint_orientation_set", project_id=pid, number=3, dip=35.0)
        orientation = summary["joints"]["joints"]["families"][0]["orientations"][2]
        assert summary["undo"] == "Joint orientation" and (orientation["dip"], orientation["dip_direction"]) == (35.0, 185.0)
        assert _refused(workspace, "joint_orientation_set", project_id=pid, number=9, dip=10.0).said.code == "joints.no_joint"
        assert _refused(workspace, "joint_orientation_set", project_id=pid, number=1, dip=95.0).path.endswith(
            "orientations[0].dip")


def test_importing_a_file_is_one_step_and_says_what_it_brought():
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-joints-"))
    try:
        table = folder / "joints.csv"
        table.write_text("Dip;Dip direction;Set\n45;125;A\n45;125;A\n30;185;B\n", encoding="utf-8")
        with analyses():
            workspace = Workspace()
            pid = _new(workspace)
            summary = call(workspace, "joints_import", project_id=pid, path=str(table))
            assert summary["undo"] == "Import joints"
            assert summary["import"]["families"] == 2 and summary["import"]["repeated"] == 1
            assert [f["name"] for f in summary["joints"]["joints"]["families"]] == ["A", "B"]
            nothing = _refused(workspace, "joints_import", project_id=pid, path=str(table), planes="user")
            assert nothing.said.code == "import.no_user_planes"
            missing = _refused(workspace, "joints_import", project_id=pid, path=str(folder / "none.csv"))
            assert missing.said.code == "import.cannot_read"
            # saved and opened, the joints come back
            target = folder / "project.ogrsb"
            call(workspace, "project_save", project_id=pid, path=str(target))
            other = Workspace()
            opened = call(other, "project_open", path=str(target))["project_id"]
            assert _get(other, opened)["joints"] == summary["joints"]["joints"]
    finally:
        shutil.rmtree(folder, ignore_errors=True)
