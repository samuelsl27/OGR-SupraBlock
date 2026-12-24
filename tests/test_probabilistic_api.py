# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012, RF-1, RF-2, RF-16, RF-18, RF-19, RF-21: the probabilistic analysis by the API: its settings, the
distributions with the operations of their section, the variables, the summary, the model of a sample and the table."""

from __future__ import annotations

from dataclasses import replace

from _probabilistic import tutorial_5

from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project

NORMAL = {"kind": "normal", "std": 3.0, "relative_minimum": 9.0, "relative_maximum": 9.0}


def _workspace(project=None, compute=False):
    workspace = Workspace(auto_compute=False)
    project_id = workspace.add(Document(project or default_project("metric_kpa")))
    if compute:
        call(workspace, "compute", project_id=project_id)
    return workspace, project_id


def _error(workspace, project_id, name, **arguments):
    try:
        call(workspace, name, project_id=project_id, **arguments)
    except ProjectError as error:
        return error.said
    raise AssertionError(f"{name} should have been refused")


def test_the_operations_are_in_the_api():
    assert {"random_variables", "probabilistic_summary", "probabilistic_sample"} <= set(OPERATIONS)


def test_the_statistics_are_settings_of_one_step():
    workspace, pid = _workspace()
    found = call(workspace, "settings_get", project_id=pid)
    assert (found["probabilistic"], found["sampling"], found["samples"], found["constant_seed"], found["seed"]) == \
        (False, "latin_hypercube", 1000, True, 10116)
    call(workspace, "settings_set", project_id=pid, probabilistic=True, samples=20, sampling="monte_carlo", seed=4)
    settings = workspace.get(pid).project.section("settings")
    assert settings.probabilistic and settings.samples == 20 and settings.sampling == "monte_carlo"
    assert workspace.get(pid).history.steps() == ["Project settings"]
    said = _error(workspace, pid, "settings_set", samples=0)
    assert said.code == "probabilistic.samples" and "settings.statistics.samples" in said.english
    call(workspace, "undo", project_id=pid)
    assert not workspace.get(pid).project.section("settings").probabilistic


def test_the_distributions_go_with_the_operations_of_their_section():
    workspace, pid = _workspace()
    call(workspace, "slope_geometry_set", project_id=pid, distributions={"face.dip": NORMAL})
    call(workspace, "slope_properties_set", project_id=pid,
         distributions={"material.unit_weight": {**NORMAL, "std": 1.0, "relative_minimum": 2.0,
                                                 "relative_maximum": 2.0},
                        "groundwater.hu": {"kind": "uniform", "std": 0.0, "relative_minimum": 0.2,
                                           "relative_maximum": 0.0}})
    call(workspace, "force_application_set", project_id=pid, sliding=0.75,
         distributions={"application.sliding": {"kind": "uniform", "std": 0.0, "relative_minimum": 0.1,
                                                "relative_maximum": 0.1}})
    rows = call(workspace, "loads_get", project_id=pid)["loads"]["point_loads"]
    call(workspace, "point_loads_set", project_id=pid, loads=[{"magnitude": 50.0, "distribution": NORMAL}] + rows)
    project = workspace.get(pid).project
    assert dict(project.section("slope").distributions) == {"face.dip": Distribution("normal", 3.0, 9.0, 9.0),
                                                           "material.unit_weight": Distribution("normal", 1.0, 2.0, 2.0)}
    assert dict(project.section("water").distributions)["groundwater.hu"].kind == "uniform"
    assert project.section("loads").point_loads[0].distribution.kind == "normal"
    assert dict(project.section("loads").distributions)["application.sliding"].relative_maximum == 0.1
    assert workspace.get(pid).history.steps() == ["Slope geometry", "Slope properties", "Point of force application",
                                                  "Point loads"]
    call(workspace, "slope_geometry_set", project_id=pid, distributions={"face.dip": None})
    assert dict(workspace.get(pid).project.section("slope").distributions).keys() == {"material.unit_weight"}
    said = _error(workspace, pid, "slope_geometry_set", distributions={"face.overhanging": NORMAL})
    assert said.code == "probabilistic.unknown_key"
    said = _error(workspace, pid, "slope_geometry_set", distributions={"face.dip": {**NORMAL, "kind": "cauchy"}})
    assert said.code == "field.choice"


def test_the_variables_the_analysis_samples():
    workspace, pid = _workspace(tutorial_5(samples=10))
    found = call(workspace, "random_variables", project_id=pid)
    assert found["probabilistic"] and found["problem"] is None
    assert [v["key"] for v in found["variables"]][:3] == ["slope.face.dip", "slope.upper_face.dip",
                                                         "property.p1.friction_angle"]
    first = found["variables"][0]
    assert first["mean"] == 70.0 and first["distribution"] == NORMAL and first["columns"][0]["label"] == \
        "Slope face dip"
    fisher = next(v for v in found["variables"] if v["key"] == "orientation.f1.1")
    assert fisher["distribution"] is None and [c["label"] for c in fisher["columns"]] == [
        "Joint 2 · dip", "Joint 2 · dip direction"]


def test_the_summary_with_and_without_a_cap_and_the_model_of_a_sample():
    workspace, pid = _workspace(tutorial_5(samples=8), compute=True)
    found = call(workspace, "probabilistic_summary", project_id=pid)
    assert set(found["summaries"]) == {"wedge", "planar", "toppling"} and found["default_cap"] == 100.0
    wedge = found["summaries"]["wedge"]
    assert wedge["generated"] == 48 and wedge["seed"] == 10116 and wedge["samples"] == 8 and wedge["cap"] == 100.0
    capped = call(workspace, "probabilistic_summary", project_id=pid, analysis="wedge", cap=1.0)["summaries"]["wedge"]
    assert capped["cap"] == 1.0 and capped["maximum"] <= 1.0 and capped["probability_of_failure"] == \
        wedge["probability_of_failure"]
    sample = call(workspace, "probabilistic_sample", project_id=pid, sample=3)
    assert sample["model"]["slope"]["face"]["dip"] == sample["values"]["slope.face.dip"]
    assert _error(workspace, pid, "probabilistic_sample", sample=9).code == "probabilistic.no_sample"


def test_without_a_probabilistic_result_the_summary_says_why():
    workspace, pid = _workspace(compute=True)
    assert _error(workspace, pid, "probabilistic_summary").code == "probabilistic.not_probabilistic"
    assert _error(workspace, pid, "probabilistic_summary", analysis="wedge").code == "probabilistic.no_result"


def test_the_table_has_a_row_per_block_sampled_with_its_sample_and_its_values():
    workspace, pid = _workspace(tutorial_5(samples=6), compute=True)
    table = call(workspace, "results_table", project_id=pid, analysis="planar")
    keys = [c["key"] for c in table["columns"]]
    assert keys[:2] == ["id", "sample"] and "sampled:slope.face.dip" in keys
    assert len(table["rows"]) == 6
    dip = keys.index("sampled:slope.face.dip")
    data = workspace.get(pid).results["planar"].data
    assert table["rows"][0]["cells"][dip] == data["blocks"][0]["sampled"]["slope.face.dip"]
    assert table["columns"][dip]["header"] == "Slope face dip (°)"
    details = call(workspace, "result_details", project_id=pid, analysis="planar", block_id=2)
    assert next(i for i in details["items"] if i["key"] == "sample")["value"] == 2
    blocks = call(workspace, "toppling_blocks", project_id=pid, orientation_id=3)
    assert blocks["rows"]  # the blocks of the joint of sample 3, computed again


def test_the_sensitivity_analysis_is_refused_in_probabilistic():
    project = tutorial_5(samples=4)
    workspace, pid = _workspace(project.with_section("settings", replace(project.section("settings"),
                                                                          probabilistic=False)), compute=True)
    call(workspace, "settings_set", project_id=pid, probabilistic=True)
    said = _error(workspace, pid, "sensitivity_run", analysis="wedge",
                  variables=[{"variable": "slope.face.dip", "from": 60.0, "to": 70.0}])
    assert said.code == "probabilistic.only_deterministic"


def test_a_probabilistic_result_is_saved_and_opens_current():
    """RF-22, decision 1: the results of the samples are saved in the file and open current."""

    import shutil
    import tempfile
    from pathlib import Path

    workspace, pid = _workspace(tutorial_5(samples=5), compute=True)
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-012-"))
    try:
        path = folder / "tutorial5.ogrsb"
        call(workspace, "project_save", project_id=pid, path=str(path))
        other = Workspace(auto_compute=False)
        opened = call(other, "project_open", path=str(path))["project_id"]
        document = other.get(opened)
        assert document.out_of_date() == ()
        before = workspace.get(pid).results
        for key in ("wedge", "planar", "toppling"):
            assert document.results[key].data["probabilistic"]["summary"] == \
                before[key].data["probabilistic"]["summary"]
            assert len(document.results[key].data["probabilistic"]["values"]) == 5
    finally:
        shutil.rmtree(folder, ignore_errors=True)
