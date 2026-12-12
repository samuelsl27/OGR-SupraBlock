# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 013, «Rendimiento»: the bench design of tutorial 6 (10 bench face angles × 500 samples × 3 failures, with the
two analyses of the wedge and of the planar failure) in less than 60 s, with the processes in parallel (the pool started
once before, as it stays started in the program).

A timing test (C-001, RF-29): the runner runs it at the end, on its own.
"""

from __future__ import annotations

import time
from dataclasses import replace

from test_bench_validation import _tutorial_6

from ogr_suprablock.core.probabilistic import pool
from ogr_suprablock.core.project.compute import compute

TIMED = ("test_the_bench_design_of_tutorial_6_takes_less_than_60_s",)


def test_the_bench_design_of_tutorial_6_takes_less_than_60_s():
    project = _tutorial_6(500)
    project = project.with_section("settings", replace(project.section("settings"), sampling="monte_carlo"))
    try:
        compute(_tutorial_6(pool.THRESHOLD), keys=("planar",))  # the pool started
        start = time.perf_counter()
        results = compute(project)
        seconds = time.perf_counter() - start
    finally:
        pool.shutdown()
    assert all(r.error is None and "bench" in r.data for r in results.values())
    assert seconds < 60.0, f"{seconds:.2f} s"
