# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 009, non-functional requirement: a pattern of 0.5 m on the slope face of the default project (some 1500
bolts) computes the three failures in less than the 400 ms of B2.

A timing test (C-001, RF-29): the runner runs it at the end, on its own."""

from __future__ import annotations

import time

from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.support.model import BoltPattern, Support

TIMED = ("test_a_pattern_of_half_a_metre_on_the_default_project_takes_less_than_400_ms",)


def test_a_pattern_of_half_a_metre_on_the_default_project_takes_less_than_400_ms():
    project = default_project("metric_kpa").with_section("support", Support(patterns=(BoltPattern(),)))
    results = compute(project)
    assert all(r.error is None for r in results.values())
    bolts = sum(len(w["support"]["bolts"]) for w in results["wedge"].data["wedges"])
    assert bolts > 100
    times = []
    for _ in range(3):
        began = time.perf_counter()
        compute(project)
        times.append(time.perf_counter() - began)
    assert min(times) < 0.400, times
