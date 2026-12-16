# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015, «Validación numérica» (rule 1): the scaling of the blocks against external references.

Each test says its source and its tolerance, fixed by the digits the source prints. The programs of reference are not
named (rule 9). Not to be changed to make a change pass (AGENTS.md, «No hagas»). The identities of the counts of the
mode filter (NFR f) are in ``test_mode_filter``.
"""

from __future__ import annotations

from dataclasses import replace

import test_water_validation as water_cases
import test_wedge_validation as wedge_cases

from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

PROJECT = default_project("metric_kpa")
SLOPE, JOINTS = PROJECT.section("slope"), PROJECT.section("joints")


def _one(data, key):
    assert len(data[key]) == 1, data["skipped"]
    return data[key][0]


def test_a_limit_equal_to_the_current_value_changes_nothing():
    """NFR (a), identity: each limit at the current value of the block leaves it as it is (volume and factor of safety
    to 1e-9)."""

    wedge = _one(wedge_results(SLOPE, JOINTS), "wedges")
    faces = {f["role"]: f for f in wedge["faces"]}
    limits = {"trace_length.joint_1": faces["joint_1"]["trace_length"],
              "trace_length.joint_2": faces["joint_2"]["trace_length"],
              "persistence.joint_1": faces["joint_1"]["persistence"],
              "persistence.joint_2": faces["joint_2"]["persistence"], "volume": wedge["volume"],
              "weight": wedge["weight"]}
    for key, limit in limits.items():
        same = _one(wedge_results(SLOPE, JOINTS, WedgeOptions(scale={key: limit})), "wedges")
        assert same["scaling"] == 1.0 and abs(same["volume"] - wedge["volume"]) <= 1e-9 * wedge["volume"], key
        assert abs(same["fs"] - wedge["fs"]) <= 1e-9 * wedge["fs"], key
    block = _one(planar_results(SLOPE, JOINTS), "blocks")
    for key, limit in {"persistence.joint": block["plane_length"], "volume": block["volume"],
                       "weight": block["weight"]}.items():
        same = _one(planar_results(SLOPE, JOINTS, PlanarOptions(scale={key: limit})), "blocks")
        assert same["scaling"] == 1.0 and abs(same["volume"] - block["volume"]) <= 1e-9 * block["volume"], key


def test_the_homothety_of_a_cohesive_wedge():
    """NFR (b), Hoek and Bray (1981): the normal and driving forces go with the weight (s³) and the cohesion with the
    areas (s²), so with a volume limit V = V₀ s³ and FS(s) − FS_φ = (FS(1) − FS_φ) / s, FS_φ that of the same wedge
    without cohesion (to 1e-9)."""

    slope = wedge_cases._slope((65.0, 185.0), (12.0, 195.0), 33.0, unit_weight=26.0)
    cohesive = wedge_cases._joints((45.0, 105.0), (70.0, 235.0), ((20.0, 20.0), (50.0, 30.0)))
    frictional = wedge_cases._joints((45.0, 105.0), (70.0, 235.0), ((0.0, 20.0), (0.0, 30.0)))
    whole = _one(wedge_results(slope, cohesive), "wedges")
    whole_phi = _one(wedge_results(slope, frictional), "wedges")
    assert whole["mode"] == whole_phi["mode"] == "sliding_two"
    for s in (0.8, 0.5, 0.2):
        limits = {"volume": whole["volume"] * s ** 3}
        scaled = _one(wedge_results(slope, cohesive, WedgeOptions(scale=limits)), "wedges")
        scaled_phi = _one(wedge_results(slope, frictional, WedgeOptions(scale=limits)), "wedges")
        assert abs(scaled["scaling"] - s) < 1e-9 and abs(scaled["volume"] - limits["volume"]) < 1e-9 * whole["volume"]
        assert abs(scaled_phi["fs"] - whole_phi["fs"]) < 1e-9, s
        expected = whole_phi["fs"] + (whole["fs"] - whole_phi["fs"]) / s
        assert abs(scaled["fs"] - expected) < 1e-9 * expected, (s, scaled["fs"], expected)
        assert all(abs(scaled["areas"][r] - whole["areas"][r] * s * s) < 1e-9 * whole["areas"][r]
                   for r in ("joint_1", "joint_2", "face", "upper_face"))


def test_the_wedge_of_priest_scaled_to_its_volume():
    """NFR (c), Priest (1993), problem 7 of the verification manual of wedges in slopes: the wedge of a slope 20 m high
    scaled to 81.741 m³ is that of 6.8471 m: its areas of joint 1, joint 2, the slope face and the upper face 34.393,
    56.613, 30.012 and 40.263 m² (±0.0005), and with c/φ 15 kPa/32° and 5 kPa/40°, γ 25 kN/m³ and the water pressures
    25 and 15 kPa, FS 0.849 sliding on joint 2 (±5e-4)."""

    slope = wedge_cases._slope((65.0, 134.0), (11.0, 122.0), 20.0, unit_weight=25.0)
    joints = water_cases._custom(wedge_cases._joints((74.0, 65.0), (41.0, 186.0), ((15.0, 32.0), (5.0, 40.0))),
                                 25.0, 15.0)
    wedge = _one(wedge_results(slope, joints, WedgeOptions(water=water_cases.CUSTOM, scale={"volume": 81.741})),
                 "wedges")
    assert wedge["scaling"] < 0.5 and wedge["scaling_by"] == "volume"
    got = [wedge["areas"][r] for r in ("joint_1", "joint_2", "face", "upper_face")]
    assert all(abs(a - b) < 0.0005 for a, b in zip(got, (34.393, 56.613, 30.012, 40.263))), got
    assert abs(wedge["fs"] - 0.849) < 5e-4 and wedge["mode"] == "sliding_one", wedge["fs"]
    assert wedge["sliding_on"] == ["joint_2"]


def test_the_current_values_of_the_default_project_are_those_of_the_reference():
    """NFR (d): the dialog of the program of reference for the default project, the wedge (the figure of its help
    «Scale Block»): trace lengths 20.95 and 16.34 m, persistences 22.45 and 22.45 m, volume 245.6 m³, weight
    6385.71 kN; the planar block (capture 122): persistence of the failure plane 27.67 m, volume 555.5 m³, weight
    14 443.1 kN (half a unit of the last digit)."""

    wedge = _one(wedge_results(SLOPE, JOINTS), "wedges")
    faces = {f["role"]: f for f in wedge["faces"]}
    for got, expected, half in ((faces["joint_1"]["trace_length"], 20.95, 0.005),
                                (faces["joint_2"]["trace_length"], 16.34, 0.005),
                                (faces["joint_1"]["persistence"], 22.45, 0.005),
                                (faces["joint_2"]["persistence"], 22.45, 0.005), (wedge["volume"], 245.6, 0.05),
                                (wedge["weight"], 6385.71, 0.005)):
        assert abs(got - expected) <= half, (got, expected)
    block = _one(planar_results(SLOPE, JOINTS), "blocks")
    for got, expected, half in ((block["plane_length"], 27.67, 0.005), (block["volume"], 555.5, 0.05),
                                (block["weight"], 14443.1, 0.05)):
        assert abs(got - expected) <= half, (got, expected)


def test_the_whole_planar_block_and_its_section():
    """NFR (e), decision 3: with the given length, a limit P of the persistence of the plane gives s = P / 27.67,
    V = 555.5 s³ and the length 25 s (1e-9). Review R01-25, RF-2: an automatic length is that block 25 m long, no
    longer one per metre whose section alone was scaled: the same scaling."""

    block = _one(planar_results(SLOPE, JOINTS), "blocks")
    for limit in (25.0, 20.0, 10.0):
        scaled = _one(planar_results(SLOPE, JOINTS, PlanarOptions(scale={"persistence.joint": limit})), "blocks")
        s = limit / block["plane_length"]
        assert abs(scaled["scaling"] - s) < 1e-9 and abs(scaled["slope_length"] - 25.0 * s) < 1e-9
        assert abs(scaled["volume"] - block["volume"] * s ** 3) < 1e-9 * block["volume"]
    automatic = replace(SLOPE, face=replace(SLOPE.face, use_default_length=True, length=7.0))
    for limit in (25.0, 10.0):
        options = PlanarOptions(scale={"persistence.joint": limit})
        given = _one(planar_results(SLOPE, JOINTS, options), "blocks")
        scaled = _one(planar_results(automatic, JOINTS, options), "blocks")
        assert abs(scaled["scaling"] - given["scaling"]) < 1e-9 and abs(scaled["volume"] - given["volume"]) < 1e-9 * \
            given["volume"] and abs(scaled["slope_length"] - given["slope_length"]) < 1e-9
