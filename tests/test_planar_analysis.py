# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 005, RF-1, RF-7 to RF-14: what the planar analysis gives of each block, the critical one and what
forms none.

The numbers are those of the program of reference (rule 1): the default project (its table and its
dialog of scale, analysis of its interface) and its tutorial 1 (the results of its batch calculation, 15
digits); the rest are closed forms of Hoek and Bray (1981, ch. 7) and EN 1997-1.
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
from ogr_coreblock.design import STANDARDS

from ogr_suprablock.core.joints.model import Orientation, default_joints, with_family
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.slope.model import Slope, UpperFace

from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS


def _close(value, expected, relative=1e-6):
    assert abs(value - expected) <= relative * max(abs(expected), 1.0), (value, expected)


def _with(orientations, joints=None):
    joints = joints or default_joints()
    return with_family(joints, 0, orientations=tuple(Orientation(d, a, "p1") for d, a in orientations))


def _tan(degrees):
    return math.tan(math.radians(degrees))


def test_the_default_project_gives_the_planar_block_of_the_reference():
    """Joint 3 (30/185) limited by the bench width: FS 1.213, V 555.5 m³, height 5.93 m, W 14 443.1 kN, D
    7221.55 kN, R 8758.26 kN, required pressure 0; its maximum persistence (the dialog of scale) 27.67 m.
    The other three joints are beyond the lateral limits (spec 003)."""

    data = planar_results(Slope(), default_joints())
    [planar] = data["blocks"]
    assert planar["id"] == 1 and planar["joint"] == 3 and planar["mode"] == "sliding_one"
    assert abs(planar["fs"] - 1.213) < 0.0005 and abs(planar["volume"] - 555.5) < 0.05
    assert abs(planar["height"] - 5.93) < 0.005 and abs(planar["weight"] - 14443.1) < 0.05
    assert abs(planar["driving_force"] - 7221.55) < 0.005 and abs(planar["resisting_force"] - 8758.26) < 0.005
    assert planar["required_pressure"] == 0.0 and abs(planar["plane_length"] - 27.67) < 0.005
    assert planar["scaled_by"] == "bench_width" and planar["bench_width"] == 7.5
    assert abs(planar["backbreak"] - 7.5) < 1e-9 and planar["slope_length"] == 25.0 and data["slope_length"] == 25.0
    assert data["critical"] == 1 and data["min_fs"] == planar["fs"] and not data["over_design"]
    assert data["orientation_definition"] == "true_dip"
    assert [(s["joint"], s["reason"]["code"]) for s in data["skipped"]] == [
        (1, "combination.outside_limits"), (2, "combination.outside_limits"), (4, "combination.outside_limits")]


#: Tutorial 1, batch results of the planar analysis (joint 4, 45/52): every column but «Slope Angle», which
#: the batch file prints as 0 (the face is 70°).
TUTORIAL_1_PLANAR = {
    "fs": 0.70020753820971, "volume": 4091.79462268172, "weight": 106386.660189725, "height": 20.0,
    "slope_height": 20.0, "unit_weight": 26.0, "bench_width": 14.1149651387813, "backbreak": 14.1149651387813,
    "plane_length": 56.046558951813, "slope_length": 50.0, "crack_length": 0.0, "waviness": 0.0,
    "normal_force": 75226.7288479433, "normal_stress": 65.3002245509101, "shear_strength": 45.723709477334,
    "driving_force": 75226.7288479433, "resisting_force": 52674.3226141877, "required_pressure": 27.8295190235028,
}


def test_the_planar_block_of_tutorial_1_is_that_of_its_batch_results():
    data = planar_results(TUTORIAL_1, TUTORIAL_1_JOINTS)
    [planar] = data["blocks"]
    assert planar["joint"] == 4
    for key, expected in TUTORIAL_1_PLANAR.items():
        _close(planar[key], expected)
    _close(planar["areas"]["face"], 810.377147183514)
    _close(planar["areas"]["upper_face"], 539.484026122292)
    assert planar["areas"]["tension_crack"] == 0.0
    _close(planar["angles"]["plane"], 44.7856651603385)
    _close(planar["angles"]["upper_face"], 4.99999999999999)
    assert planar["angles"]["tension_crack"] == 0.0 and abs(planar["angles"]["face"] - 70.0) < 1e-9
    _close(planar["sliding"]["trend"], 52.0)
    _close(planar["sliding"]["plunge"], 45.0)


def test_a_horizontal_joint_under_an_upper_face_that_falls_away_is_stable_without_limit():
    """RF-13: the upper face dips into the rock (10/5, −10° in section), so a horizontal joint meets it behind
    the crest; the weight is normal to the joint: no movement is possible, FS ∞, no pressure needed."""

    slope = replace(Slope(), upper_face=UpperFace(10.0, 5.0, False, 7.5))
    data = planar_results(slope, _with(((0.0, 185.0),)))
    [planar] = data["blocks"]
    assert planar["mode"] == "stable" and math.isinf(planar["fs"]) and planar["required_pressure"] == 0.0
    assert planar["sliding"] == {"trend": None, "plunge": None} and math.isinf(data["min_fs"])


def test_a_block_pushed_off_its_joint_separates_and_is_not_hidden():
    """RF-11: an active force (where specs 007 and 008 add theirs) of three times the weight upwards takes the
    block off the joint: the falling FS of OGR-CoreBlock 006, 0 without tension nor support, and it stays in
    the result («lifts» or «falls»: the block leaves the plane)."""

    def lifting(shapes, result, rows):
        return np.array([[0.0, 0.0, 3.0 * 26.0 * volume] for volume in result.volume[rows]])

    data = planar_results(Slope(), default_joints(), PlanarOptions(active=lifting))
    [planar] = data["blocks"]
    assert planar["mode"] in ("lifts", "falls") and planar["fs"] == 0.0 and planar["normal_force"] == 0.0
    assert data["critical"] == 1 and data["min_fs"] == 0.0


def test_the_critical_block_is_the_one_of_least_fs_and_of_the_lower_joint_in_a_tie():
    data = planar_results(Slope(), _with(((30.0, 185.0), (35.0, 190.0), (30.0, 185.0))))
    assert [b["joint"] for b in data["blocks"]] == [1, 2, 3] and [b["id"] for b in data["blocks"]] == [1, 2, 3]
    fs = [b["fs"] for b in data["blocks"]]
    assert fs[1] < fs[0] == fs[2] and data["critical"] == 2
    tie = planar_results(Slope(), _with(((30.0, 185.0), (30.0, 185.0))))
    assert tie["critical"] == 1


def test_with_no_planar_block_the_most_frequent_reason_is_given():
    """RF-14: joint 3 steeper than the face; the other three beyond the lateral limits."""

    data = planar_results(Slope(), _with(((45.0, 125.0), (70.0, 225.0), (70.0, 185.0), (60.0, 5.0))))
    assert data["blocks"] == [] and data["critical"] is None and data["min_fs"] is None
    assert data["reason"]["code"] == "combination.outside_limits"
    assert data["skipped"][2] == {"joint": 3, "reason": data["skipped"][2]["reason"]}
    assert data["skipped"][2]["reason"]["code"] == "planar.no_daylight"


def test_a_slope_that_is_no_slope_forms_no_planar_block():
    slope = replace(Slope(), upper_face=UpperFace(65.0, 185.0, True, 7.5))
    data = planar_results(slope, default_joints())
    assert data["blocks"] == [] and data["reason"]["code"] == "slope.no_crest" and data["problems"]


def test_cohesion_is_said_and_raises_the_factor_of_safety():
    """RF-13, B11; Hoek and Bray: FS = (c A + W cos ψ tan φ) / (W sin ψ)."""

    joints = default_joints()
    prop = joints.properties[0]
    joints = replace(joints, properties=(replace(prop, parameters={**prop.parameters,
                                                                    "mohr_coulomb": (20.0, 35.0, 0.0)}),))
    [planar] = planar_results(Slope(), joints)["blocks"]
    psi = math.radians(30.0)
    weight = planar["weight"]
    expected = (20.0 * planar["areas"]["joint"] + weight * math.cos(psi) * _tan(35.0)) / (weight * math.sin(psi))
    _close(planar["fs"], expected, 1e-9)
    assert planar["favourable"] == ["cohesion"]


def test_the_waviness_adds_to_the_strength():
    """RF-8 (Miller 1988; OGR-CoreBlock 005): τ = σn tan φ + σn tan i, so FS = (tan φ + tan i) / tan ψ."""

    joints = default_joints()
    joints = replace(joints, properties=(replace(joints.properties[0], waviness=5.0),))
    [planar] = planar_results(Slope(), joints)["blocks"]
    _close(planar["fs"], (_tan(35.0) + _tan(5.0)) / _tan(30.0), 1e-9)
    assert planar["waviness"] == 5.0


def test_the_design_standard_and_the_design_factor_of_safety_move_the_numbers():
    """Rule 7. With c = 0 the FS is proportional to tan φ: DA1-C2 (γφ′ = 1.25) divides it by 1.25, DA2 (γRe =
    1.1) by 1.1 (EN 1997-1); the pressure that takes tutorial 1 to FS 1.5 is (1.5 D − R) / A_face."""

    plain = planar_results(Slope(), default_joints())["blocks"][0]["fs"]
    for name, divisor in (("eurocode_7_da1_c2", 1.25), ("eurocode_7_da2", 1.1)):
        data = planar_results(Slope(), default_joints(), PlanarOptions(standard=STANDARDS[name]))
        _close(data["blocks"][0]["fs"], plain / divisor, 1e-9)
        assert data["over_design"]
    [planar] = planar_results(TUTORIAL_1, TUTORIAL_1_JOINTS, PlanarOptions(design_fs=1.5))["blocks"]
    _close(planar["required_pressure"],
           (1.5 * planar["driving_force"] - planar["resisting_force"]) / planar["areas"]["face"], 1e-12)
    assert planar["required_pressure"] > TUTORIAL_1_PLANAR["required_pressure"]


def test_the_orientation_definition_moves_the_number():
    """Rule 7, RF-5, RF-6: with the apparent dip the block of tutorial 1 slides at 44.7857° in the direction of
    the face, FS = tan φ / tan ψp (Hoek and Bray), not along its true dip of 45°."""

    data = planar_results(TUTORIAL_1, TUTORIAL_1_JOINTS, PlanarOptions(orientation="apparent_dip"))
    [planar] = data["blocks"]
    _close(planar["fs"], _tan(35.0) / _tan(44.7856651603385), 1e-9)
    _close(planar["sliding"]["trend"], 45.0)
    _close(planar["sliding"]["plunge"], 44.7856651603385)
    assert data["orientation_definition"] == "apparent_dip"
    assert abs(planar["fs"] - TUTORIAL_1_PLANAR["fs"]) > 1e-3
