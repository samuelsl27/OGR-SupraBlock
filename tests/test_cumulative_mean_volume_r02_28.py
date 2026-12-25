# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-28, RF-4: the cumulative mean volume of the failed blocks of the bench design (specs 013 and 014)."""

from __future__ import annotations

from test_bench_validation import PROCESSES, _tutorial_6
from test_charts_api import _bench_workspace, _error

from ogr_suprablock.api.ops import call
from ogr_suprablock.core.bench.aggregate import running_sum
from ogr_suprablock.core.bench.design import run_bench

#: the chart of the program of reference for the wedge of its tutorial 6 (m³), read to ±1 on 2026-12-25; the last one is
#: the maximum its panel gives, 574.4976
REFERENCE = {45: 10.5, 50: 42.0, 55: 104.5, 60: 182.0, 65: 260.5, 70: 334.0, 75: 401.5, 80: 463.5, 85: 521.0,
             90: 574.4976}


def test_the_running_sum_adds_the_means_in_order():
    assert running_sum([2.0, 3.5, 4.5]) == [2.0, 5.5, 10.0]
    assert running_sum([None, 3.0, None, 1.0]) == [0.0, 3.0, 3.0, 4.0]  # no block fails: nothing to add
    assert running_sum([]) == []


def test_tutorial_6_against_the_program_of_reference():
    """1000 samples of ours against its 500, drawn apart: within 3 % of its total at every angle. The mean of all the
    failed blocks together, the other reading of the name, would not go over 80 m³."""

    data = run_bench(_tutorial_6(), "wedge", count=PROCESSES)
    series = sorted((a for a in data["angles"] if a.get("in_series", True)), key=lambda a: a["angle"])
    found = dict(zip((round(a["angle"]) for a in series), running_sum([a["mean_volume"] for a in series])))
    assert set(found) == set(REFERENCE)
    for angle, expected in REFERENCE.items():
        assert abs(found[angle] - expected) <= 0.03 * REFERENCE[90], (angle, found[angle], expected)


def test_the_chart_is_the_sum_of_the_mean_volumes_of_the_table():
    workspace, pid = _bench_workspace()
    for analysis in ("wedge", "planar"):
        mean = call(workspace, "chart_bench", project_id=pid, analysis=analysis, chart="mean_volume")
        found = call(workspace, "chart_bench", project_id=pid, analysis=analysis, chart="cumulative_mean_volume")
        ys, means = found["curves"][0]["y"], mean["curves"][0]["y"]
        assert found["curves"][0]["x"] == mean["curves"][0]["x"] and len(ys) == 3
        assert ys == running_sum(means)
        assert found["title"].startswith("Cumulative Mean Volume of Failed Blocks vs. Bench Face Angle")
        assert found["y_label"] == "Cumulative mean volume of failed blocks (m³)"
        assert any("interval between angles" in note for note in found["notes"])
        assert not any("interval between angles" in note for note in mean["notes"])
        table = call(workspace, "chart_table", project_id=pid, chart=found)
        assert [row[-1] for row in table["values"]] == ys
    assert _error(workspace, pid, "chart_bench", analysis="toppling", chart="cumulative_mean_volume").code == \
        "charts.not_toppling"
