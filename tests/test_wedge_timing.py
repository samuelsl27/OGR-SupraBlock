# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 004, non-functional requirement: 190 pairs (20 orientations) of tetrahedral wedges in less than
200 ms of calculation, inside the 400 ms of B2; with a basal joint, the 6 pairs of the default project in
less than 400 ms.

A timing test (C-001, RF-29): the runner runs it at the end, on its own."""

from __future__ import annotations

import time

from ogr_suprablock.core.joints.model import Orientation, default_joints, with_family
from ogr_suprablock.core.slope.model import Slope
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

TIMED = ("test_190_pairs_take_less_than_200_ms", "test_the_basal_wedges_of_the_default_project_take_less_than_400_ms")


def _best_of_three(function) -> float:
    times = []
    for _ in range(3):
        began = time.perf_counter()
        function()
        times.append(time.perf_counter() - began)
    return min(times)


def test_190_pairs_take_less_than_200_ms():
    orientations = tuple(Orientation(30.0 + 2.5 * i, (37.0 * i) % 360.0, "p1") for i in range(20))
    joints = with_family(default_joints(), 0, orientations=orientations)
    data = wedge_results(Slope(), joints)
    assert len(data["wedges"]) + len(data["skipped"]) == 190 and data["wedges"]
    spent = _best_of_three(lambda: wedge_results(Slope(), joints))
    assert spent < 0.2, f"{spent * 1000:.0f} ms"


def test_the_basal_wedges_of_the_default_project_take_less_than_400_ms():
    options = WedgeOptions(block_shape="basal_joint")
    assert wedge_results(Slope(), default_joints(), options)["wedges"]
    spent = _best_of_three(lambda: wedge_results(Slope(), default_joints(), options))
    assert spent < 0.4, f"{spent * 1000:.0f} ms"
