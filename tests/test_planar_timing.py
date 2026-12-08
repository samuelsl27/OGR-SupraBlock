# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 005, non-functional requirement: 20 planar orientations in less than 100 ms of calculation, inside
the 400 ms of B2, with true and with apparent dip, the bench width and a tension crack.

A timing test (C-001, RF-29): the runner runs it at the end, on its own."""

from __future__ import annotations

import time
from dataclasses import replace

from ogr_suprablock.core.joints.model import Family, Orientation, default_joints
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.slope.model import Slope, TensionCrack

TIMED = ("test_20_planar_orientations_take_less_than_100_ms",)


def _best_of_three(function) -> float:
    times = []
    for _ in range(3):
        began = time.perf_counter()
        function()
        times.append(time.perf_counter() - began)
    return min(times)


def test_20_planar_orientations_take_less_than_100_ms():
    joints = default_joints()
    # 20 orientations within the lateral limits of ±20° of the face (185°), dipping 20° to 39°
    orientations = tuple(Orientation(20.0 + i, 166.0 + 2.0 * i, "p1") for i in range(20))
    family = replace(joints.families[0], planar_lateral_limits=20.0, orientations=orientations)
    joints = replace(joints, families=(family,) + tuple(f for f in joints.families[1:] if isinstance(f, Family)))
    slope = replace(Slope(), tension_crack=TensionCrack(True, 80.0, 185.0, 2.0))
    for orientation in ("true_dip", "apparent_dip"):
        options = PlanarOptions(orientation=orientation)
        data = planar_results(slope, joints, options)
        assert len(data["blocks"]) == 20, data["skipped"][:2]
        spent = _best_of_three(lambda: planar_results(slope, joints, options))
        assert spent < 0.1, f"{orientation}: {spent * 1000:.0f} ms"
