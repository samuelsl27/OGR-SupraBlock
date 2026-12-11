# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012, «Rendimiento» (decision 2): 1000 samples × 3 failures of tutorial 5 in less than 10 s, with the processes
in parallel (the pool started once before, as it stays started in the program).

A timing test (C-001, RF-29): the runner runs it at the end, on its own.
"""

from __future__ import annotations

import time

from _probabilistic import tutorial_5

from ogr_suprablock.core.probabilistic import pool
from ogr_suprablock.core.project.compute import compute

TIMED = ("test_1000_samples_of_the_three_failures_of_tutorial_5_take_less_than_10_s",)


def test_1000_samples_of_the_three_failures_of_tutorial_5_take_less_than_10_s():
    try:
        compute(tutorial_5(samples=pool.THRESHOLD), keys=("planar",))  # the pool started
        start = time.perf_counter()
        results = compute(tutorial_5())
        seconds = time.perf_counter() - start
    finally:
        pool.shutdown()
    assert all(r.error is None for r in results.values())
    assert seconds < 10.0, f"{seconds:.2f} s"
