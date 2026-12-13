# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 018, non-functional requirement: 10 orientations of some 40 blocks with cohesive joints and the block flexure
toppling in less than 400 ms, the time of B2 (as the block toppling, spec 006).

A timing test (C-001, RF-29): the runner runs it at the end, on its own."""

from __future__ import annotations

import time

from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results

from test_toppling_analysis import prop, toppling_joints

TIMED = ("test_10_orientations_of_40_cohesive_flexural_blocks_take_less_than_400_ms",)


def test_10_orientations_of_40_cohesive_flexural_blocks_take_less_than_400_ms():
    # the case of spec 006 on a straight base makes more blocks (47 to 68): a lower slope and joints of 62° to 64.25°
    # give 40 to 44, a group each
    slope = Slope(face=SlopeFace(56.6, 180.0, 68.0, False, False, 100.0), upper_face=UpperFace(4.0, 180.0, True, 7.5),
                  base=Base(35.8), material=Material(25.0, 40.0, 200.0, 50.0))
    joints = toppling_joints(tuple((62.0 + 0.25 * i, i * 3.0) for i in range(10)), 4.0, prop("p1", 20.0, 38.0))
    options = TopplingOptions(model="block_flexure")
    data = toppling_results(slope, joints, options)
    assert len(data["orientations"]) == 10 and all(40 <= o["block_count"] <= 44 for o in data["orientations"])
    times = []
    for _ in range(3):
        began = time.perf_counter()
        toppling_results(slope, joints, options)
        times.append(time.perf_counter() - began)
    assert min(times) < 0.400, min(times)
