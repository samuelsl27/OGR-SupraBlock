# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 008, non-functional requirement: with 20 point loads, both pressures and a seismic load, the three analyses of
the default project and of tutorial 4 are computed again in less than the 400 ms of B2.

A timing test (C-001, RF-29): the runner runs it at the end, on its own."""

from __future__ import annotations

import time

from ogr_suprablock.core.loads.model import UPPER_FACE, FacePressure, Loads, PointLoad, Seismic
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project

from test_loads_validation import _project

TIMED = ("test_the_projects_with_20_point_loads_take_less_than_400_ms",)

#: 20 point loads, half on each face, both pressures and a seismic load
LOADS = Loads(slope_face=FacePressure(True, 225.0, 15.0, 30.0), upper_face=FacePressure(True, 0.0, 90.0, 20.0),
              seismic=Seismic(horizontal=0.1, vertical=0.05),
              point_loads=tuple(PointLoad(200.0 + i, 10.0 + i, 100.0 * (i + 1), UPPER_FACE if i % 2 else "slope_face",
                                          0.7 * i, 0.9 * i) for i in range(20)))


def _best_of_three(function) -> float:
    times = []
    for _ in range(3):
        began = time.perf_counter()
        function()
        times.append(time.perf_counter() - began)
    return min(times)


def test_the_projects_with_20_point_loads_take_less_than_400_ms():
    for project in (_project(LOADS), default_project("metric_kpa").with_section("loads", LOADS)):
        results = compute(project)
        assert all(r.error is None for r in results.values())
        spent = _best_of_three(lambda: compute(project))
        assert spent < 0.4, f"{spent * 1000:.0f} ms"
