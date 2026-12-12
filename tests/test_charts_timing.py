# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 014, «Rendimiento»: the histogram of 30 000 values in less than 300 ms and the scatter plot of 30 000 points in
less than 500 ms, from the request to the API to the chart drawn.

A timing test (C-001, RF-29): the runner runs it at the end, on its own.
"""

from __future__ import annotations

import time

import numpy as np
from _gui import qapp
from test_charts_validation import _workspace_with

from ogr_suprablock.api.ops import call

TIMED = ("test_a_histogram_of_30000_values_takes_less_than_300_ms",
         "test_a_scatter_plot_of_30000_points_takes_less_than_500_ms")


def _best_of_three(run) -> float:
    best = float("inf")
    for _ in range(3):
        start = time.perf_counter()
        run()
        best = min(best, time.perf_counter() - start)
    return best


def _workspace():
    rng = np.random.default_rng(10116)
    workspace, pid = _workspace_with(list(rng.lognormal(0.2, 0.4, 30000)), 30000)
    data = workspace.get(pid).results["wedge"].data
    for row, volume in zip(data["wedges"], rng.uniform(1.0, 100.0, 30000)):
        row["volume"] = float(volume)
    return workspace, pid


def test_a_histogram_of_30000_values_takes_less_than_300_ms():
    qapp()
    from ogr_suprablock.gui.charts.figure import ChartFigure

    workspace, pid = _workspace()
    figure = ChartFigure()
    figure.resize(1000, 700)

    def run():
        chart = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", bins=30, fit=True,
                     highlight=[{"variable": "fs", "operator": "<", "value": 1.0}])
        figure.set_chart(chart)

    run()  # matplotlib loads its fonts once
    seconds = _best_of_three(run)
    assert seconds < 0.3, f"{seconds * 1000:.0f} ms"


def test_a_scatter_plot_of_30000_points_takes_less_than_500_ms():
    qapp()
    from ogr_suprablock.gui.charts.figure import ChartFigure

    workspace, pid = _workspace()
    figure = ChartFigure()
    figure.resize(1000, 700)

    def run():
        chart = call(workspace, "chart_scatter", project_id=pid, analysis="wedge", x="volume", regression_line=True,
                     highlight=[{"variable": "fs", "operator": "<", "value": 1.0}])
        figure.set_chart(chart)

    run()
    seconds = _best_of_three(run)
    assert seconds < 0.5, f"{seconds * 1000:.0f} ms"
    assert figure.tip_at(50.0, 1.2) is not None
