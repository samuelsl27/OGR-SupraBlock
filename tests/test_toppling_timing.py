# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 006, non-functional requirement: the default project and tutorial 1 in less than 50 ms; 10 toppling
orientations of some 40 blocks with cohesive joints (the search with jumps, decision 5) in less than 400 ms,
the time of B2 (decision 9).

A timing test (C-001, RF-29): the runner runs it at the end, on its own."""

from __future__ import annotations

import time

from ogr_suprablock.core.joints.model import default_joints
from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.analysis import toppling_results

from test_toppling_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS, prop, toppling_joints

TIMED = ("test_the_default_project_and_tutorial_1_take_less_than_50_ms",
         "test_10_orientations_of_40_cohesive_blocks_take_less_than_400_ms")


def _best_of_three(function) -> float:
    times = []
    for _ in range(3):
        began = time.perf_counter()
        function()
        times.append(time.perf_counter() - began)
    return min(times)


def test_the_default_project_and_tutorial_1_take_less_than_50_ms():
    assert _best_of_three(lambda: toppling_results(Slope(), default_joints())) < 0.050
    assert _best_of_three(lambda: toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS)) < 0.050


def test_10_orientations_of_40_cohesive_blocks_take_less_than_400_ms():
    slope = Slope(face=SlopeFace(56.6, 180.0, 92.5, False, False, 100.0), upper_face=UpperFace(4.0, 180.0, True, 7.5),
                  base=Base(35.8), material=Material(25.0))
    joints = toppling_joints(tuple((58.0 + i, i * 3.0) for i in range(10)), 4.0, prop("p1", 20.0, 38.0))
    data = toppling_results(slope, joints)
    assert len(data["orientations"]) == 10 and all(o["block_count"] >= 40 for o in data["orientations"])
    assert _best_of_three(lambda: toppling_results(slope, joints)) < 0.400
