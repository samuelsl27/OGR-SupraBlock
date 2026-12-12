# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 014, RF-3 to RF-16, RF-18: the charts by the API: the variables, the histogram, the scatter and the cumulative
plots of the rows that pass the filter, their notes, statistics and highlights, the charts of the bench design, and the
table and the export of any chart."""

from __future__ import annotations

import csv
import io
import math
import tempfile
import zipfile
from dataclasses import replace
from pathlib import Path

import numpy as np

from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project


def _workspace(project=None, compute=True):
    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(project or default_project("metric_kpa")))
    if compute:
        call(workspace, "compute", project_id=pid)
    return workspace, pid


def _tutorial_1():
    """The slope and the joints of tutorial 1 of the reference (spec 006): three wedges, one planar block."""

    import test_toppling_analysis as toppling_cases

    return default_project("metric_kpa").with_section("slope", toppling_cases.TUTORIAL_1).with_section(
        "joints", toppling_cases.TUTORIAL_1_JOINTS)


def _probabilistic(samples=20):
    project = default_project("metric_kpa")
    joints = project.section("joints")
    prop = replace(joints.properties[0], distributions={"friction_angle": Distribution("normal", 5.0, 15.0, 15.0)})
    project = project.with_section("joints", replace(joints, properties=(prop,) + tuple(joints.properties[1:])))
    return project.with_section("settings", replace(project.section("settings"), probabilistic=True, samples=samples))


def _error(workspace, project_id, name, **arguments):
    try:
        call(workspace, name, project_id=project_id, **arguments)
    except ProjectError as error:
        return error.said
    raise AssertionError(f"{name} should have been refused")


def _rows(workspace, pid, analysis="wedge"):
    data = workspace.get(pid).results[analysis].data
    return data[{"wedge": "wedges", "planar": "blocks", "toppling": "orientations"}[analysis]]


def test_the_operations_are_in_the_api():
    assert {"chart_variables", "chart_histogram", "chart_scatter", "chart_cumulative", "chart_bench", "chart_table",
            "chart_export"} <= set(OPERATIONS)


def test_the_variables_with_their_units():
    workspace, pid = _workspace()
    found = call(workspace, "chart_variables", project_id=pid, analysis="wedge")
    by_key = {v["key"]: v for v in found["variables"]}
    assert by_key["fs"]["unit"] == "" and by_key["volume"]["unit"] == "m³" and by_key["weight"]["unit"] == "kN"
    assert "id" not in by_key and "joint_1" not in by_key and not found["probabilistic"] and not found["bench"]
    assert found["bench_charts"][0] == "probability_of_failure" and len(found["candidates"]) == 7
    toppling = call(workspace, "chart_variables", project_id=pid, analysis="toppling")
    assert toppling["bench_charts"] == ["probability_of_failure", "probability_of_sliding", "normalized"]


def test_no_chart_without_a_result_of_the_model():
    workspace, pid = _workspace(compute=False)
    assert _error(workspace, pid, "chart_histogram", analysis="wedge").code == "views.no_result"
    assert _error(workspace, pid, "chart_histogram", analysis="slope").code == "field.choice"


# ------------------------------------------------------------ the histogram (RF-5 to RF-10, RF-13, RF-14)


def test_a_deterministic_histogram_of_the_combinations():
    workspace, pid = _workspace(_tutorial_1())
    found = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", variable="volume", bins=5)
    rows = _rows(workspace, pid)
    volumes = [r["volume"] for r in rows]
    assert found["kind"] == "histogram" and len(found["heights"]) == 5 and len(found["edges"]) == 6
    assert sum(found["heights"]) == len(rows) and found["edges"][0] == min(volumes)
    assert abs(found["edges"][-1] - max(volumes)) < 1e-9
    assert found["title"] == "Histogram of Wedge Volume (Wedge)" and found["x_label"] == "Wedge Volume (m³)"
    assert found["y_label"] == "Frequency" and found["design_fs"] is None
    assert found["footer"][0].startswith("Sample: mean = ") and f"n = {len(rows)}" in found["footer"][0]
    assert len(found["footer"]) == 1  # no probabilities in a deterministic result (RF-9)
    relative = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", variable="volume", bins=5,
                    relative=True)
    assert abs(sum(relative["heights"]) - 1.0) < 1e-12 and relative["y_label"] == "Relative Frequency"
    assert _error(workspace, pid, "chart_histogram", analysis="wedge", bins=0).code == "charts.bins"
    assert _error(workspace, pid, "chart_histogram", analysis="wedge", variable="joint_1").code == \
        "charts.unknown_variable"


def test_the_units_of_the_project():
    workspace, pid = _workspace(default_project("imperial_psf"))
    found = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", variable="volume", bins=3)
    rows = _rows(workspace, pid)
    assert found["x_label"] == "Wedge Volume (ft³)"
    middle = (found["edges"][0] + found["edges"][-1]) / 2.0  # one wedge: one unit (m³) about its value
    assert len(rows) == 1 and abs(middle - rows[0]["volume"] / 0.3048 ** 3) < 1e-6


def test_the_filter_applied_and_its_note():
    workspace, pid = _workspace(_probabilistic())
    rows = _rows(workspace, pid)
    every = call(workspace, "chart_histogram", project_id=pid, analysis="wedge")
    assert not any("Filter" in n for n in every["notes"])
    limit = sorted(r["fs"] for r in rows)[len(rows) // 2]
    call(workspace, "quick_filter_apply", project_id=pid, fs=[None, limit])
    found = call(workspace, "chart_histogram", project_id=pid, analysis="wedge")
    shown = sum(1 for r in rows if r["fs"] <= limit)
    assert sum(found["heights"]) == shown < len(rows)
    assert any(f"{shown} of {len(rows)} blocks" in n for n in found["notes"])


def test_the_stable_blocks_are_said_and_the_cap_takes_them():
    workspace, pid = _workspace(_probabilistic())
    data = workspace.get(pid).results["wedge"].data
    rows = data["wedges"]
    rows[0]["fs"], rows[1]["fs"] = math.inf, 250.0  # a stable block and a large factor
    found = call(workspace, "chart_histogram", project_id=pid, analysis="wedge")
    assert sum(found["heights"]) == len(rows) - 1
    assert any(n.startswith("Stable blocks (FS ∞) not drawn: 1 (") for n in found["notes"])
    capped = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", cap=100.0)
    assert sum(capped["heights"]) == len(rows) and capped["edges"][-1] == 100.0
    assert any(n == "Factor of safety capped at 100: 2 values take the cap" for n in capped["notes"])
    assert not any(n.startswith("Stable") for n in capped["notes"]) and capped["request"]["cap"] == 100.0
    assert _error(workspace, pid, "chart_histogram", analysis="wedge", cap=0).code == "field.positive"


def test_a_value_the_rows_lack_is_said():
    workspace, pid = _workspace(_tutorial_1())
    rows = _rows(workspace, pid)
    rows[0]["sliding"] = {"trend": None, "plunge": None}
    found = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", variable="sliding_trend")
    assert "Blocks without a value excluded: 1" in found["notes"] and sum(found["heights"]) == len(rows) - 1


def test_a_constant_variable_has_one_bar_and_no_fit():
    workspace, pid = _workspace()
    found = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", variable="unit_weight", bins=10,
                 fit=True)
    assert max(found["heights"]) == len(_rows(workspace, pid)) and found["fit"] is None
    assert "All the values are equal: no distribution is fitted" in found["footer"]


def test_the_fit_and_the_probabilities_of_a_probabilistic_result():
    workspace, pid = _workspace(_probabilistic())
    data = workspace.get(pid).results["wedge"].data
    found = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", fit=True,
                 candidates=["normal", "uniform"])
    assert found["fit"]["kind"] in ("normal", "uniform") and found["fit"]["name"] in ("Normal", "Uniform")
    assert any(line.startswith("Best fit: ") and "D = " in line for line in found["footer"])
    summary = data["probabilistic"]["summary"]
    probabilities = next(line for line in found["footer"] if line.startswith("Probability of failure"))
    assert f"{summary['probability_of_failure']:.4f}" in probabilities and "whole result" in probabilities
    assert any(line.startswith("Reliability index: normal = ") for line in found["footer"])
    assert found["design_fs"] == 1.0
    assert _error(workspace, pid, "chart_histogram", analysis="wedge", fit=True, candidates=["weibull"]).code == \
        "field.choice"


def test_the_probabilities_are_those_of_the_whole_result():
    workspace, pid = _workspace(_probabilistic())
    every = call(workspace, "chart_histogram", project_id=pid, analysis="wedge")
    call(workspace, "quick_filter_apply", project_id=pid, fs=[None, 1.0])
    filtered = call(workspace, "chart_histogram", project_id=pid, analysis="wedge")
    assert every["footer"][1] == filtered["footer"][1]  # decision 9: the filter does not apply to them
    assert every["footer"][0] != filtered["footer"][0]


def test_the_input_distribution_of_a_datum_sampled():
    workspace, pid = _workspace(_probabilistic())
    variables = call(workspace, "chart_variables", project_id=pid, analysis="wedge")["variables"]
    sampled = next(v for v in variables if v["sampled"])
    assert sampled["input"] and sampled["unit"] == "°"
    found = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", variable=sampled["key"],
                 input_distribution=True, bins=5)
    assert found["input"]["kind"] == "normal" and len(found["input"]["x"]) > 10
    assert max(found["input"]["y"]) > 0
    said = _error(workspace, pid, "chart_histogram", analysis="wedge", variable="fs", input_distribution=True)
    assert said.code == "charts.no_distribution"


def test_the_highlight_of_the_rows_that_meet_the_rules():
    workspace, pid = _workspace()
    rows = _rows(workspace, pid)
    rules = [{"variable": "fs", "operator": "<", "value": 1.0}]
    found = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", variable="volume", bins=4,
                 highlight=rules)
    expected = sum(1 for r in rows if r["fs"] < 1.0)
    assert found["highlight_count"] == expected and sum(found["highlighted"]) == expected
    assert found["rules"] == "Factor of Safety < 1.000"
    assert all(h <= c for h, c in zip(found["highlighted"], found["heights"]))
    none = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", variable="volume",
                highlight=[{"variable": "fs", "operator": "<", "value": -1.0}])
    assert none["highlight_count"] == 0
    both = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", variable="volume",
                highlight=rules + [{"variable": "volume", "operator": "range", "value": 0.0, "upper": 1e9}])
    assert both["highlight_count"] == expected and " and " in both["rules"] and "≤ Wedge Volume ≤" in both["rules"]
    said = _error(workspace, pid, "chart_histogram", analysis="wedge", highlight=[{"variable": "x", "operator": "<",
                                                                                  "value": 1}])
    assert said.code == "charts.unknown_variable" and "highlight[0].variable" in said.english


def test_asking_for_a_chart_changes_nothing():
    workspace, pid = _workspace()
    document = workspace.get(pid)
    before = (document.project, document.history.steps(), document.results["wedge"].data)
    call(workspace, "chart_histogram", project_id=pid, analysis="wedge", fit=True)
    call(workspace, "chart_scatter", project_id=pid, analysis="wedge", x="volume", regression_line=True)
    assert (document.project, document.history.steps(), document.results["wedge"].data) == before
    assert document.state_of("wedge").name == "CURRENT"


# ------------------------------------------------------------ the scatter and the cumulative plots (RF-11, RF-12)


def test_the_scatter_plot_and_its_regression():
    workspace, pid = _workspace(_tutorial_1())
    rows = _rows(workspace, pid)
    found = call(workspace, "chart_scatter", project_id=pid, analysis="wedge", x="volume", y="weight",
                 regression_line=True)
    assert found["kind"] == "scatter" and len(found["x"]) == len(rows) == len(found["ids"])
    assert found["title"] == "Wedge Weight vs. Wedge Volume (Wedge)"
    line = found["regression"]
    # the weight is the volume times the unit weight: a line through the origin of slope γ, r = 1
    gamma = workspace.get(pid).project.section("slope").material.unit_weight
    assert abs(line["beta"] - gamma) < 1e-6 * gamma and abs(line["alpha"]) < 1e-6 * gamma and abs(line["r"] - 1) < 1e-9
    assert any(t.startswith("Regression: α = ") for t in found["footer"])
    highlighted = call(workspace, "chart_scatter", project_id=pid, analysis="wedge", x="volume",
                       highlight=[{"variable": "fs", "operator": "<", "value": 1.0}])
    assert highlighted["highlight_count"] == sum(1 for r in rows if r["fs"] < 1.0)
    assert highlighted["y_label"] == "Factor of Safety" and highlighted["regression"] is None


def test_the_scatter_plot_leaves_out_the_rows_without_both_values():
    workspace, pid = _workspace(_tutorial_1())
    rows = _rows(workspace, pid)
    rows[0]["fs"] = math.inf
    rows[1]["sliding"] = {"trend": None, "plunge": None}
    found = call(workspace, "chart_scatter", project_id=pid, analysis="wedge", x="sliding_trend")
    assert len(found["x"]) == len(rows) - 2
    assert any(n.startswith("Stable blocks (FS ∞) not drawn: 1") for n in found["notes"])
    assert "Blocks without a value excluded: 1" in found["notes"]


def test_the_cumulative_plot_only_of_a_probabilistic_result():
    workspace, pid = _workspace()
    said = _error(workspace, pid, "chart_cumulative", analysis="wedge")
    assert said.code == "charts.only_probabilistic"
    workspace, pid = _workspace(_probabilistic())
    found = call(workspace, "chart_cumulative", project_id=pid, analysis="wedge", bins=10)
    assert found["cumulative"][0] == 0.0 and abs(found["cumulative"][-1] - 1.0) < 1e-12
    assert len(found["cumulative"]) == len(found["edges"]) == 11
    assert all(b >= a for a, b in zip(found["cumulative"], found["cumulative"][1:]))
    assert found["footer"][0].startswith("Sample: ") and found["footer"][1].startswith("Probability of failure")
    assert found["title"] == "Cumulative Distribution of Factor of Safety (Wedge)"


# ------------------------------------------------------------ the bench design (RF-15, RF-16)


def _bench_workspace():
    workspace, pid = _workspace(_probabilistic(), compute=False)
    call(workspace, "bench_set", project_id=pid, design={"active": True, "minimum": 60.0, "maximum": 80.0,
                                                         "interval": 10.0, "cells": 4}, compute=True)
    return workspace, pid


def test_the_charts_of_the_bench_are_the_cells_of_its_tables():
    workspace, pid = _bench_workspace()
    table = call(workspace, "bench_table", project_id=pid, analysis="wedge")
    for chart, column in (("probability_of_failure", 5), ("probability_of_sliding", 6), ("normalized", 7),
                          ("mean_volume", 8), ("minimum_width", 11)):
        found = call(workspace, "chart_bench", project_id=pid, analysis="wedge", chart=chart)
        curve = found["curves"][0]
        assert curve["x"] == [60.0, 70.0, 80.0] == [row[0] for row in table["values"]]
        assert curve["y"] == [row[column] for row in table["values"]]
        assert found["y_label"] == table["header"][column] and found["x_label"] == table["header"][0]
    width = call(workspace, "chart_bench", project_id=pid, analysis="wedge", chart="minimum_width")
    assert width["guide"]["y"] == [7.0, 7.0, 7.0] and "80 %" in width["title"]
    for chart, column in (("occurrence", 2), ("cumulative", 3), ("sliding", 5), ("failure", 6)):
        found = call(workspace, "chart_bench", project_id=pid, analysis="wedge", chart=chart)
        assert [c["label"] for c in found["curves"]] == ["60°", "70°", "80°"]
        for angle, curve in zip((60.0, 70.0, 80.0), found["curves"]):
            cells = call(workspace, "bench_table", project_id=pid, analysis="wedge", angle=angle)["cells"]
            assert curve["x"] == [row[0] for row in cells["values"]]
            assert curve["y"] == [row[column] for row in cells["values"]]


def test_the_bench_of_the_toppling_and_without_bench():
    workspace, pid = _bench_workspace()
    found = call(workspace, "chart_bench", project_id=pid, analysis="toppling", chart="probability_of_failure")
    assert len(found["curves"][0]["x"]) == 3
    assert _error(workspace, pid, "chart_bench", analysis="toppling", chart="minimum_width").code == \
        "charts.not_toppling"
    assert _error(workspace, pid, "chart_bench", analysis="wedge", chart="volume").code == "field.choice"
    plain, ppid = _workspace()
    assert _error(plain, ppid, "chart_bench", analysis="wedge").code == "bench.no_result"


# ------------------------------------------------------------ the table and the export (RF-3)


def test_the_table_of_each_chart():
    workspace, pid = _workspace(_probabilistic())
    histogram = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", bins=4, fit=True,
                     highlight=[{"variable": "fs", "operator": "<", "value": 1.0}])
    table = call(workspace, "chart_table", project_id=pid, chart=histogram)
    assert table["header"][:4] == ["Lower limit", "Upper limit", "Centre", "Frequency"]
    assert table["header"][4] == "Highlighted" and table["header"][5].startswith("Best fit: ")
    assert len(table["values"]) == 4 and [row[3] for row in table["values"]] == histogram["heights"]
    scatter = call(workspace, "chart_scatter", project_id=pid, analysis="wedge", x="volume")
    table = call(workspace, "chart_table", project_id=pid, chart=scatter)
    assert table["header"] == ["ID", "Wedge Volume (m³)", "Factor of Safety"] and len(table["values"]) == 20
    assert [row[1] for row in table["values"]] == scatter["x"] and table["texts"][0][0] == str(scatter["ids"][0])


def test_the_table_of_the_sensitivity_is_the_same():
    workspace, pid = _workspace()
    first = call(workspace, "sensitivity_variables", project_id=pid, analysis="wedge")["variables"][0]
    sweep = call(workspace, "sensitivity_run", project_id=pid, analysis="wedge", intervals=4,
                 variables=[{"variable": first["variable"], "from": first["proposed"][0], "to": first["proposed"][1]}])
    assert call(workspace, "chart_table", project_id=pid, chart=sweep) == \
        call(workspace, "sensitivity_table", project_id=pid, chart=sweep)


def test_the_export_to_csv_and_to_excel():
    workspace, pid = _workspace()
    scatter = call(workspace, "chart_scatter", project_id=pid, analysis="wedge", x="volume")
    with tempfile.TemporaryDirectory() as folder:
        done = call(workspace, "chart_export", project_id=pid, chart=scatter, path=str(Path(folder) / "chart.csv"))
        text = (Path(folder) / "chart.csv").read_bytes().decode("utf-8-sig")
        read = list(csv.reader(io.StringIO(text)))
        assert read[0] == ["ID", "Wedge Volume (m³)", "Factor of Safety"] and len(read) == done["rows"] + 1
        assert float(read[1][1]) == scatter["x"][0]
        call(workspace, "chart_export", project_id=pid, chart=scatter, path=str(Path(folder) / "chart.xlsx"))
        with zipfile.ZipFile(Path(folder) / "chart.xlsx") as archive:
            sheet = archive.read("xl/worksheets/sheet1.xml").decode("utf-8")
        assert "Wedge Volume (m³)" in sheet and repr(float(scatter["x"][0])) in sheet


def test_the_statistics_at_the_foot_are_those_of_the_values_exported():
    """NFR (a): the mean, deviation, minimum and maximum written at the foot are those of the values of the export."""

    from ogr_coreblock.statistics import value_statistics

    workspace, pid = _workspace(_probabilistic())
    histogram = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", variable="weight")
    scatter = call(workspace, "chart_scatter", project_id=pid, analysis="wedge", x="volume", y="weight")
    exported = np.array([row[2] for row in call(workspace, "chart_table", project_id=pid, chart=scatter)["values"]])
    found = value_statistics(exported)
    expected = "Sample: mean = {:.4f}, std. dev. = {:.4f}, min = {:.4f}, max = {:.4f}, n = {}".format(
        found.mean[0], found.std[0], found.minimum[0], found.maximum[0], int(found.finite_count[0]))
    written = histogram["footer"][0]
    numbers = [float(p.split("=")[1].strip()) for p in written[len("Sample: "):].split(",")]
    assert np.allclose(numbers[:4], [found.mean[0], found.std[0], found.minimum[0], found.maximum[0]],
                       rtol=0, atol=5e-5 * max(1.0, abs(found.maximum[0])))
    assert int(numbers[4]) == int(found.finite_count[0]) and len(expected) > 0
    stats = value_statistics(np.array(histogram["values"]))
    assert abs(stats.mean[0] - found.mean[0]) <= 1e-9 * abs(found.mean[0])
