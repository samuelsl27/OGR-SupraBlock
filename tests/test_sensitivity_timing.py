# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 011, «Rendimiento» (decision 3): one variable of 100 intervals of the wedge of tutorial 1 in less than 2.5 s.

A timing test (C-001, RF-29): the runner runs it at the end, on its own.
"""

from __future__ import annotations

import time

from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.sensitivity.sweep import Row, sweep
from ogr_suprablock.core.sensitivity.variables import Block

TIMED = ("test_one_variable_of_100_intervals_of_a_wedge_takes_less_than_2_5_s",)


def _best_of_three(run) -> float:
    best = float("inf")
    for _ in range(3):
        start = time.perf_counter()
        run()
        best = min(best, time.perf_counter() - start)
    return best


def test_one_variable_of_100_intervals_of_a_wedge_takes_less_than_2_5_s():
    project = default_project("metric_kpa").with_section("slope", TUTORIAL_1).with_section("joints", TUTORIAL_1_JOINTS)
    block = Block("wedge", (3, 4))
    for row in (Row("slope.face.dip", 60.0, 80.0), Row("joint.4.cohesion", 0.0, 10.0)):
        seconds = _best_of_three(lambda row=row: sweep(project, block, [row], 100))
        assert seconds < 2.5, (row.variable, f"{seconds:.2f} s")
