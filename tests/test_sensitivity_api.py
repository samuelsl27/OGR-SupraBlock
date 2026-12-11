# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 011, RF-13 to RF-16: the sensitivity analysis by the API: the variables of a block, the sweep kept as one step
of the history, its table and its export to CSV and Excel."""

from __future__ import annotations

import csv
import io
import math
import shutil
import tempfile
from dataclasses import replace
from pathlib import Path

from test_views_export import read_xlsx
from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.ops.sensitivity import STEP
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.joints.model import Orientation, default_joints, with_family
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.project.compute import CalculationCancelled
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import Slope, UpperFace

COHESION = [{"variable": "joint.4.cohesion", "from": 0.0, "to": 10.0}]


def _workspace(units="metric_kpa", slope=TUTORIAL_1, joints=TUTORIAL_1_JOINTS):
    project = default_project(units).with_section("slope", slope).with_section("joints", joints)
    workspace = Workspace(auto_compute=False)
    project_id = workspace.add(Document(project))
    call(workspace, "compute", project_id=project_id)
    return workspace, project_id


def _error(workspace, project_id, name, **arguments):
    try:
        call(workspace, name, project_id=project_id, **arguments)
    except ProjectError as error:
        return error.said
    raise AssertionError(f"{name} should have been refused")


def test_the_operations_are_in_the_api():
    assert {"sensitivity_variables", "sensitivity_run", "sensitivity_table", "sensitivity_export"} <= set(OPERATIONS)


def test_the_variables_of_the_critical_block_or_of_an_identifier():
    workspace, project_id = _workspace()
    found = call(workspace, "sensitivity_variables", project_id=project_id, analysis="wedge")
    assert found["block_id"] == 2 and found["block"] == {"joints": [1, 4], "basal": None, "joint": None}
    assert found["title"] == "Block 2: joints 1 and 4" and found["saved"] is None and found["design_fs"] == 1.0
    found = call(workspace, "sensitivity_variables", project_id=project_id, analysis="wedge", block_id=3)
    by_key = {v["variable"]: v for v in found["variables"]}
    assert by_key["joint.4.cohesion"]["label"] == "Joint 4 (45/052) · cohesion"
    assert by_key["joint.4.cohesion"]["unit"] == "kPa" and by_key["slope.face.dip"]["unit"] == "°"
    assert by_key["slope.material.unit_weight"]["unit"] == "kN/m³" and by_key["slope.face.dip"]["current"] == 70.0
    assert by_key["slope.face.dip"]["proposed"] == [60.0, 80.0]
    toppling = call(workspace, "sensitivity_variables", project_id=project_id, analysis="planar")
    assert toppling["title"] == "Block 1: joint 4"


def test_the_sweep_is_kept_as_one_step_and_the_results_stay_current():
    workspace, project_id = _workspace()
    document = workspace.get(project_id)
    data = call(workspace, "sensitivity_run", project_id=project_id, analysis="wedge", block_id=3,
                variables=COHESION + [{"variable": "slope.face.dip", "from": 65.0, "to": 75.0}], intervals=10)
    assert data["title"] == "Factor of Safety vs. Percent of Range (Wedge)"
    assert data["subtitle"] == "Block 3: joints 3 and 4" and data["block_id"] == 3 and data["units"] == "metric_kpa"
    cohesion, dip = data["curves"]
    assert abs(cohesion["fs"][0] - 0.700207538209709) < 1e-9 and cohesion["unit"] == "kPa" and dip["unit"] == "°"
    assert document.history.undo_name() == STEP and not document.out_of_date()
    saved = call(workspace, "sensitivity_variables", project_id=project_id, analysis="wedge", block_id=3)["saved"]
    assert saved == {"intervals": 10, "rows": [{"variable": "joint.4.cohesion", "from": 0.0, "to": 10.0},
                                                {"variable": "slope.face.dip", "from": 65.0, "to": 75.0}]}
    # the block of joints 1 and 3 has no joint 4: only the row of the slope face is proposed again (RF-15)
    other = call(workspace, "sensitivity_variables", project_id=project_id, analysis="wedge", block_id=1)["saved"]
    assert other["rows"] == [{"variable": "slope.face.dip", "from": 65.0, "to": 75.0}]
    one = call(workspace, "sensitivity_run", project_id=project_id, analysis="wedge", block_id=3, variables=COHESION,
               intervals=4, save=False)
    assert one["title"] == "Factor of Safety vs. Joint 4 (45/052) · cohesion (Wedge)"
    assert len(document.history.steps()) == 1  # without saving, no step
    call(workspace, "undo", project_id=project_id)
    assert call(workspace, "sensitivity_variables", project_id=project_id, analysis="wedge")["saved"] is None
    assert not document.out_of_date()


def test_a_cancelled_sweep_keeps_nothing():
    workspace, project_id = _workspace()
    document = workspace.get(project_id)
    try:
        call(workspace, "sensitivity_run", project_id=project_id, analysis="wedge", variables=COHESION,
             cancelled=lambda: True)
    except CalculationCancelled:
        pass
    else:
        raise AssertionError("the sweep should have stopped")
    assert document.history.steps() == []


def test_what_cannot_be_swept_is_refused_with_its_reason():
    workspace, project_id = _workspace()
    assert _error(workspace, project_id, "sensitivity_variables", analysis="rock").fields["path"] == "analysis"
    assert _error(workspace, project_id, "sensitivity_variables", analysis="wedge", block_id=99).code == "views.no_block"
    said = _error(workspace, project_id, "sensitivity_run", analysis="wedge", block_id=3,
                  variables=[{"variable": "joint.4.cohesion", "from": 5.0, "to": 5.0}])
    assert said.code == "sensitivity.same_ends" and said.fields["path"] == "rows[0]"
    said = _error(workspace, project_id, "sensitivity_run", analysis="wedge", block_id=3, variables=COHESION,
                  intervals=0)
    assert said.code == "sensitivity.intervals"
    assert _error(workspace, project_id, "sensitivity_run", analysis="wedge", variables=[{"variable": "x"}]).code == \
        "field.missing"
    document = workspace.get(project_id)
    document.edit("Changed", document.project.with_section("slope", replace(TUTORIAL_1, material=replace(
        TUTORIAL_1.material, unit_weight=25.0))))
    assert _error(workspace, project_id, "sensitivity_variables", analysis="wedge").code == "views.no_result"


def test_the_table_is_in_the_units_of_the_project():
    workspace, project_id = _workspace("metric_mpa")
    chart = call(workspace, "sensitivity_run", project_id=project_id, analysis="wedge", block_id=3, variables=COHESION,
                 intervals=2, save=False)
    table = call(workspace, "sensitivity_table", project_id=project_id, chart=chart)
    assert table["header"] == ["Percent of Range (%)", "Joint 4 (45/052) · cohesion (MPa)",
                               "Factor of Safety: Joint 4 (45/052) · cohesion"]
    assert [row[0] for row in table["values"]] == [0.0, 50.0, 100.0]
    assert [row[1] for row in table["values"]] == [0.0, 0.005, 0.01]
    assert abs(table["values"][0][2] - 0.700207538209709) < 1e-9
    assert table["texts"][0][2] == "0.700" and table["texts"][2][1] == "0.01"  # the decimals of a stress (spec 010)


def test_a_stable_point_and_the_export_to_csv_and_excel():
    slope = replace(Slope(), upper_face=UpperFace(10.0, 5.0, False, 7.5))
    joints = with_family(default_joints(), 0, orientations=(Orientation(0.0, 185.0, "p1"),))
    workspace, project_id = _workspace(slope=slope, joints=joints)
    chart = call(workspace, "sensitivity_run", project_id=project_id, analysis="planar",
                 variables=[{"variable": "joint.1.dip", "from": 0.0, "to": 20.0}], intervals=2, save=False)
    table = call(workspace, "sensitivity_table", project_id=project_id, chart=chart)
    assert math.isinf(table["values"][0][2]) and table["texts"][0][2] == "∞ (stable)"
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-sensitivity-"))
    try:
        done = call(workspace, "sensitivity_export", project_id=project_id, chart=chart, path=str(folder / "s.csv"))
        assert done["rows"] == 3 and done["columns"] == 3
        rows = list(csv.reader(io.StringIO((folder / "s.csv").read_bytes().decode("utf-8-sig"))))
        assert rows[0] == table["header"] and rows[1][2] == "∞ (stable)" and float(rows[2][1]) == 10.0
        assert abs(float(rows[2][2]) - table["values"][1][2]) < 1e-12
        call(workspace, "sensitivity_export", project_id=project_id, chart=chart, path=str(folder / "s.xlsx"))
        cells = read_xlsx((folder / "s.xlsx").read_bytes())
        assert cells[0] == table["header"] and cells[1][2] == "∞ (stable)" and cells[3][1] == 20.0
    finally:
        shutil.rmtree(folder, ignore_errors=True)
