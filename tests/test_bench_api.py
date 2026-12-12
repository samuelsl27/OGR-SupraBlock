# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 013, RF-6, RF-15, RF-16, RF-19, RF-20: the persistence and the bench design by the API: read and change them in
one step, the refusal with a tension crack, and the tables of the bench design in the units of the project."""

from __future__ import annotations

from dataclasses import replace

from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import TensionCrack


def _workspace(project=None):
    workspace = Workspace(auto_compute=False)
    return workspace, workspace.add(Document(project or default_project("metric_kpa")))


def _error(workspace, project_id, name, **arguments):
    try:
        call(workspace, name, project_id=project_id, **arguments)
    except ProjectError as error:
        return error.said
    raise AssertionError(f"{name} should have been refused")


def _probabilistic(samples=20):
    project = default_project("metric_kpa")
    joints = project.section("joints")
    prop = replace(joints.properties[0], distributions={"friction_angle": Distribution("normal", 5.0, 15.0, 15.0)})
    project = project.with_section("joints", replace(joints, properties=(prop,) + tuple(joints.properties[1:])))
    return project.with_section("settings", replace(project.section("settings"), probabilistic=True, samples=samples))


def test_the_operations_are_in_the_api():
    assert {"bench_get", "bench_set", "bench_table"} <= set(OPERATIONS)


def test_read_and_change_in_one_step():
    workspace, pid = _workspace()
    found = call(workspace, "bench_get", project_id=pid)
    assert found["design"]["cells"] == 20 and not found["persistence"]["active"] and found["blocked"] is None
    assert not found["probabilistic"]
    call(workspace, "bench_set", project_id=pid, persistence={"active": True, "spacing": "small",
                                                              "joint_1": {"active": True, "mean": 12.0}},
         design={"cells": 10})
    bench = workspace.get(pid).project.section("bench")
    assert bench.persistence.active and bench.persistence.spacing == "small"
    assert bench.persistence.joint_1.active and bench.persistence.joint_1.mean == 12.0 and bench.design.cells == 10
    assert workspace.get(pid).history.steps() == ["Bench design"]
    said = _error(workspace, pid, "bench_set", design={"cells": 0})
    assert said.code == "bench.cells" and "bench.design.cells" in said.english
    call(workspace, "undo", project_id=pid)
    assert not workspace.get(pid).project.section("bench").persistence.active


def test_a_tension_crack_refuses_to_turn_it_on():
    project = default_project("metric_kpa")
    slope = project.section("slope")
    project = project.with_section("slope", replace(slope, tension_crack=TensionCrack(exists=True)))
    workspace, pid = _workspace(project)
    assert "tension crack" in call(workspace, "bench_get", project_id=pid)["blocked"]
    assert _error(workspace, pid, "bench_set", design={"active": True}).code == "bench.blocked_crack"
    call(workspace, "bench_set", project_id=pid, design={"cells": 5})  # a change that turns nothing on is kept


def test_the_tables_of_the_bench_design():
    workspace, pid = _workspace(_probabilistic())
    assert _error(workspace, pid, "bench_table", analysis="wedge").code == "views.no_result"
    call(workspace, "bench_set", project_id=pid, design={"active": True, "minimum": 60.0, "maximum": 80.0,
                                                         "interval": 10.0, "cells": 4}, compute=True)
    table = call(workspace, "bench_table", project_id=pid, analysis="wedge")
    assert table["angles"] == [60.0, 70.0, 80.0] and len(table["values"]) == 3  # 90° only as the reference
    assert table["header"][1] == "Bench width (m)" and table["header"][4] == "Failed blocks (FS < 1)"
    assert table["values"][0][1] == 7.0 and table["values"][0][2] == 120
    cells = table["cells"]
    assert table["angle"] == 60.0 and len(cells["values"]) == 4 and cells["values"][-1][0] == 7.0
    assert abs(cells["values"][-1][3] - table["values"][0][3] / 120) < 1e-12  # cumulative occurrence = valid / generated
    assert "second analysis" in table["second_note"]
    assert any("unreliable" in row[5] for row in cells["texts"])  # 20 samples: few blocks in a cell
    other = call(workspace, "bench_table", project_id=pid, analysis="wedge", angle=80.0)
    assert other["angle"] == 80.0
    assert _error(workspace, pid, "bench_table", analysis="wedge", angle=85.0).code == "bench.no_angle"
    call(workspace, "settings_set", project_id=pid, units="imperial_psf")
    feet = call(workspace, "bench_table", project_id=pid, analysis="wedge")
    assert feet["header"][1] == "Bench width (ft)" and abs(feet["values"][0][1] - 7.0 / 0.3048) < 1e-9
