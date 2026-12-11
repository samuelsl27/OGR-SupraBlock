# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 007, non-functional requirement: with a phreatic surface of 50 points and ponded water, the three analyses of
the default project and of tutorial 3 are computed again in less than the 400 ms of B2, and so are 190 pairs of wedges
(each face cut by the points of the surface, decision 9).

A timing test (C-001, RF-29): the runner runs it at the end, on its own."""

from __future__ import annotations

import math
import time

from ogr_suprablock.core.joints.model import Orientation, default_joints, with_family
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import Slope
from ogr_suprablock.core.water.model import WATER_SURFACE, CrackWater, Groundwater, Ponded, Water
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

from test_water_validation import _tutorial_3_project

TIMED = ("test_the_projects_with_a_surface_of_50_points_take_less_than_400_ms",
         "test_190_pairs_with_a_surface_of_50_points_take_less_than_400_ms")

#: a wavy surface of 50 points around −5 m, from 30 m in front of the crest to 29 m behind it
SURFACE = tuple((-30.0 + 1.2 * i, -5.0 + 0.8 * math.sin(i / 3.0)) for i in range(50))
WATER = Water(Ponded(True, -10.0, 9.81), Groundwater(WATER_SURFACE), CrackWater(), SURFACE)


def _best_of_three(function) -> float:
    times = []
    for _ in range(3):
        began = time.perf_counter()
        function()
        times.append(time.perf_counter() - began)
    return min(times)


def test_the_projects_with_a_surface_of_50_points_take_less_than_400_ms():
    for project in (_tutorial_3_project(WATER), default_project("metric_kpa").with_section("water", WATER)):
        results = compute(project)
        assert all(r.error is None for r in results.values())
        spent = _best_of_three(lambda: compute(project))
        assert spent < 0.4, f"{spent * 1000:.0f} ms"


def test_190_pairs_with_a_surface_of_50_points_take_less_than_400_ms():
    orientations = tuple(Orientation(30.0 + 2.5 * i, (37.0 * i) % 360.0, "p1") for i in range(20))
    joints = with_family(default_joints(), 0, orientations=orientations)
    assert wedge_results(Slope(), joints, WedgeOptions(water=WATER))["wedges"]
    spent = _best_of_three(lambda: wedge_results(Slope(), joints, WedgeOptions(water=WATER)))
    assert spent < 0.4, f"{spent * 1000:.0f} ms"
