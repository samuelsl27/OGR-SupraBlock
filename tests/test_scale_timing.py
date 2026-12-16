# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015, non-functional requirement: applying the mode filter or the scaling in a deterministic analysis keeps the
400 ms of B2: the wedges of 190 pairs (20 orientations) and the planar blocks of the 20 joints, scaled and filtered,
the shapes computed again each time (no cache); and the planar blocks per metre, scaled by scan.

A timing test (C-001, RF-29): the runner runs it at the end, on its own."""

from __future__ import annotations

import time
from dataclasses import replace

from ogr_suprablock.core.joints.model import Orientation, default_joints, with_family
from ogr_suprablock.core.modes.model import ModeFilter
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.slope.model import Slope
from ogr_suprablock.core.wedge import analysis as wedge_analysis
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

TIMED = ("test_190_wedges_and_20_planar_blocks_scaled_and_filtered_take_less_than_400_ms",)


def _best_of_three(function) -> float:
    times = []
    for _ in range(3):
        wedge_analysis._SHAPES.clear()  # the shapes are scaled again each time
        began = time.perf_counter()
        function()
        times.append(time.perf_counter() - began)
    return min(times)


def test_190_wedges_and_20_planar_blocks_scaled_and_filtered_take_less_than_400_ms():
    orientations = tuple(Orientation(30.0 + 2.5 * i, (37.0 * i) % 360.0, "p1") for i in range(20))
    joints = with_family(default_joints(), 0, orientations=orientations)
    slope = Slope()
    flt = ModeFilter(applied=True, joint_2=False, upslope=False)
    wedge = WedgeOptions(mode_filter=flt, scale={"volume": 50.0, "trace_length.joint_1": 8.0})
    planar = PlanarOptions(mode_filter=flt, scale={"persistence.joint": 15.0, "weight": 2000.0})
    data = wedge_results(slope, joints, wedge)
    assert any(w["scaling"] < 1.0 for w in data["wedges"]) and data["excluded"]
    assert any(b["scaling"] < 1.0 for b in planar_results(slope, joints, planar)["blocks"])

    def both():
        wedge_results(slope, joints, wedge)
        planar_results(slope, joints, planar)

    spent = _best_of_three(both)
    assert spent < 0.4, f"{spent * 1000:.0f} ms"
    metre = replace(slope, face=replace(slope.face, use_default_length=False, length=1.0))
    spent = _best_of_three(lambda: planar_results(metre, joints, planar))
    assert spent < 0.4, f"per metre: {spent * 1000:.0f} ms"
