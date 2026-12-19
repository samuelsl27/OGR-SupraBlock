# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 006, RF-3, RF-11 to RF-20: the equilibrium of the toppling blocks, the factor of safety and what the
toppling analysis gives.

The numbers are those of the program of reference (rule 1): its tutorial 1 (the results of its batch
calculation, 15 digits) and its default project (the table of its interface); the problem 9d of its manual
of verification; the closed forms of a single block (Hoek and Bray 1981) and EN 1997-1. The name of the
program is not written (rule 9).
"""

from __future__ import annotations

import math
from dataclasses import replace

from ogr_coreblock.design import STANDARDS

from ogr_suprablock.core.joints.model import (
    PALETTE,
    Family,
    JointProperty,
    Joints,
    Orientation,
    default_basal,
    default_joints,
    default_parameters,
)
from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results
from ogr_suprablock.core.toppling.geometry import GOODMAN_BRAY

#: tutorial 1 of the program of reference: slope 70/45 of 20 m and 50 m long, upper face 5/45, overall base 42°
TUTORIAL_1 = Slope(face=SlopeFace(70.0, 45.0, 20.0, False, False, 50.0), upper_face=UpperFace(5.0, 45.0, True, 7.5),
                   base=Base(42.0))
#: the problem 9 of the manual of verification: H 92.5 m, face 70°, upper face −20° in section, base 36°
PROBLEM_9 = Slope(face=SlopeFace(70.0, 0.0, 92.5, False, False, 100.0), upper_face=UpperFace(20.0, 180.0, True, 10.0),
                  base=Base(36.0), material=Material(25.0))


def prop(key, cohesion=0.0, friction=35.0, tension=0.0, waviness=0.0, model="mohr_coulomb", barton_bandis=None):
    """A joint property of Mohr-Coulomb (or Barton-Bandis), parameters in kPa and degrees."""

    parameters = dict(default_parameters())
    parameters["mohr_coulomb"] = (cohesion, friction, tension)
    if barton_bandis is not None:
        parameters["barton_bandis"] = barton_bandis
    return JointProperty(key, key, PALETTE[0], model, parameters, waviness)


def toppling_joints(orientations, spacing, joint, base=None):
    """One set with these (dip, dip direction), the toppling ``spacing`` and its ``base`` property."""

    properties = (joint,) if base is None else (joint, base)
    family = Family("f1", "Joint set 1", PALETTE[0], toppling_spacing=spacing, base_property=(base or joint).key,
                    orientations=tuple(Orientation(d, a, joint.key) for d, a in orientations))
    return Joints(properties, (family,), default_basal(properties))


#: the joints of tutorial 1: joint 2 (65/220) topples on a base of «Joint property 2» (c 5 kPa, φ 32°, i 2°)
TUTORIAL_1_JOINTS = toppling_joints(((70.0, 14.0), (65.0, 220.0), (74.0, 145.0), (45.0, 52.0)), 2.0, prop("p1"),
                                    prop("p2", 5.0, 32.0, 0.0, 2.0))


def _close(value, expected, relative=1e-9):
    assert abs(value - expected) <= relative * max(abs(expected), 1.0), (value, expected)


def _tan(degrees):
    return math.tan(math.radians(degrees))


def _atan(value):
    return math.degrees(math.atan(value))


# ------------------------------------------------------------ the reference (RF-3, RF-11, RF-14, RF-16)


def test_the_toppling_of_tutorial_1_is_that_of_its_batch_results():
    """Joint 2: FS 0.722227901726882; the blocks that slide (the toe, at its limit), topple and stay, and the
    weights, in its 50 m (every column but «Slope Angle», which the batch file prints as 0)."""

    data = toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS)
    [toppling] = data["orientations"]
    assert toppling["joint"] == 2 and toppling["id"] == 1 and toppling["limited"] is None
    _close(toppling["fs"], 0.722227901726882, 1e-6)
    volumes = toppling["volumes"]
    _close(volumes["sliding"], 99.9999999999997)
    _close(volumes["toppling"], 7563.55557218213)
    _close(volumes["stable"], 832.604458031068)
    _close(volumes["failing"], 7663.55557218213)
    _close(volumes["total"], 8496.1600302132)
    _close(toppling["weights"]["failing"], 199252.444876735)
    _close(toppling["weights"]["total"], 220900.160785543)
    assert toppling["slope_height"] == 20.0 and toppling["unit_weight"] == 26.0
    assert toppling["angles"]["overall_base"] == 42.0 and toppling["slope_length"] == 50.0
    assert toppling["blocks"][0]["mode"] == "sliding" and toppling["blocks"][0]["type"] == "toe"
    assert data["critical"] == 1 and data["min_fs"] == toppling["fs"] and data["slope_length"] == 50.0
    assert [(s["joint"], s["reason"]["code"]) for s in data["skipped"]] == [
        (1, "combination.outside_limits"), (3, "combination.outside_limits"), (4, "combination.outside_limits")]


def test_the_default_project_gives_the_toppling_of_the_reference():
    """Joint 4 (60/5): FS 0.85; the bench width of 7.5 m stops its blocks (decision 4); the other three joints are
    beyond the lateral limits of toppling (spec 003)."""

    data = toppling_results(Slope(), default_joints())
    [toppling] = data["orientations"]
    assert toppling["joint"] == 4 and abs(toppling["fs"] - 0.85) < 0.005
    assert toppling["bench_truncated"] and toppling["block_count"] == 9 and toppling["toe_block"] == 1
    assert toppling["angles"]["base"] == 30.0 and toppling["spacing"] == 2.4
    assert [s["joint"] for s in data["skipped"]] == [1, 2, 3]


# ------------------------------------------------------------ the factor of safety (RF-11, RF-14, RF-15)


def test_with_cohesive_joints_the_factor_of_safety_is_the_first_at_which_the_toe_fails():
    """Problem 9d (c 40 kPa, φ 10°): the need of the toe jumps as the cohesion of a contact appears; it fails
    first at 0.618 (the manual of verification), and holds again a while before 0.627 (decision 5)."""

    data = toppling_results(PROBLEM_9, toppling_joints(((70.0, 180.0),), 15.0, prop("p1", 40.0, 10.0)))
    assert abs(data["min_fs"] - 0.618) < 0.0005


def test_the_weight_is_one_more_external_force():
    """RF-15: doubling the unit weight and lifting each block by its weight at its centre gives the same factor
    of safety: the entry of external forces adds forces and moments as the weight does."""

    def lift(number, section):
        forces = []
        for i, height in enumerate(section.heights):
            x, z = section.point(i, 0.5, height / 2.0)
            forces.append([(0.0, 26.0 * section.spacing * height, x, z)])
        return forces

    heavy = replace(TUTORIAL_1, material=Material(52.0))
    lifted = toppling_results(heavy, TUTORIAL_1_JOINTS, TopplingOptions(active=lift))["min_fs"]
    _close(lifted, toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS)["min_fs"], 1e-9)
    assert abs(toppling_results(heavy, TUTORIAL_1_JOINTS)["min_fs"] - lifted) > 1e-3  # the base is cohesive


def test_the_factor_of_safety_stops_at_its_limits_and_says_so():
    """Decision 5: 0.1 and 25, as the reference; the result says which."""

    slope = Slope(face=SlopeFace(60.0, 180.0, 10.0, False, False, 25.0), upper_face=UpperFace(0.0, 180.0, True, 7.5),
                  base=Base(30.0))
    high = toppling_results(slope, toppling_joints(((89.5, 0.0),), 2.0, prop("p1", 0.0, 45.0)))
    assert high["min_fs"] == 25.0 and high["limited"] == "upper"
    assert high["orientations"][0]["limited"] == "upper"
    low = toppling_results(slope, toppling_joints(((85.0, 0.0),), 2.0, prop("p1", 0.0, 0.0)))
    assert low["min_fs"] == 0.1 and low["limited"] == "lower"


def test_a_block_that_stands_alone_has_the_factor_of_a_single_block():
    """Example 2 of Goodman and Bray: the first block is lower than the step and stands alone; it does not
    topple (y/Δx < cot α) and slides at tan φ / tan α (Hoek and Bray 1981)."""

    slope = Slope(face=SlopeFace(60.0, 180.0, 105.6, False, False, 1.0), upper_face=UpperFace(0.0, 180.0, True, 7.5),
                  base=Base(45.0), material=Material(25.0))
    data = toppling_results(slope, toppling_joints(((70.0, 0.0),), 10.0, prop("p1", 0.0, 21.455)),
                            TopplingOptions(generation=GOODMAN_BRAY))
    alone = data["orientations"][0]["blocks"][0]
    assert alone["type"] == "individual" and data["orientations"][0]["toe_block"] == 2
    _close(alone["fs"], _tan(21.455) / _tan(20.0), 1e-12)
    assert data["slope_length"] == 1.0  # per metre: 1 m given since review R01-25


def test_the_tension_of_the_base_raises_the_factor_of_safety():
    """RF-13: the tensile strength of the base property resists toppling (a triangle, Alejano and Alonso 2005)."""

    def with_tension(tension):
        joints = toppling_joints(((65.0, 220.0),), 2.0, prop("p1"), prop("p2", 5.0, 32.0, tension, 2.0))
        return toppling_results(TUTORIAL_1, joints)["min_fs"]

    assert with_tension(0.0) < with_tension(20.0) < with_tension(100.0)


# ------------------------------------------------------------ settings that move the number (rule 7)


def test_the_generation_moves_the_number():
    equal = toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS)["min_fs"]
    goodman = toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS, TopplingOptions(generation=GOODMAN_BRAY))
    assert goodman["generation"] == GOODMAN_BRAY and abs(goodman["min_fs"] - equal) > 1e-3


def test_a_sliding_block_pushes_the_one_below_at_the_step_and_a_third_of_its_height():
    """RF-12, changed by R01-41 (RF-4): in problem 9d at its limit the blocks above the toe slide, and each pushes the
    one below at b + yₙ₊₁/3 above its base (b the step, yₙ₊₁ the height of the sliding block), within their contact; the
    ratio of the point of application is the block flexure toppling's only, and moves nothing here."""

    joints = toppling_joints(((70.0, 180.0),), 15.0, prop("p1", 40.0, 10.0))
    blocks = toppling_results(PROBLEM_9, joints)["orientations"][0]["blocks"]
    assert blocks[1]["mode"] == "sliding"
    step = 15.0 * _tan(36.0 - 20.0)
    expected = min(step + blocks[1]["height"] / 3.0, blocks[0]["height"])
    _close(blocks[0]["thrust_height"], expected, 1e-12)
    _close(blocks[0]["thrust_ratio"], expected / blocks[0]["height"], 1e-12)
    other = toppling_results(PROBLEM_9, joints, TopplingOptions(sliding_point=1.0))["orientations"][0]["blocks"]
    assert other[0]["thrust_height"] == blocks[0]["thrust_height"]
    assert other[0]["toppling_force"] == blocks[0]["toppling_force"]


def test_the_design_standard_divides_the_strength_and_says_over_design():
    """EN 1997-1 DA1-C2: tan φ, the waviness and c divided by 1.25, the weight as it is: the factor is that of
    the properties so divided, and an over-design factor (spec 004, RF-17)."""

    designed = toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS, TopplingOptions(standard=STANDARDS["eurocode_7_da1_c2"]))
    by_hand = toppling_joints(((70.0, 14.0), (65.0, 220.0), (74.0, 145.0), (45.0, 52.0)), 2.0,
                              prop("p1", 0.0, _atan(_tan(35.0) / 1.25)),
                              prop("p2", 5.0 / 1.25, _atan(_tan(32.0) / 1.25), 0.0, _atan(_tan(2.0) / 1.25)))
    _close(designed["min_fs"], toppling_results(TUTORIAL_1, by_hand)["min_fs"], 1e-9)
    assert designed["over_design"] and designed["min_fs"] < toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS)["min_fs"]


# ------------------------------------------------------------ what is given (RF-17 to RF-20)


def test_each_block_gives_its_detail_and_the_thrust_line_its_points():
    data = toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS)["orientations"][0]
    blocks = data["blocks"]
    assert [b["index"] for b in blocks] == list(range(1, 17))
    first = blocks[0]
    _close(first["height"], 1.0)
    _close(first["area"], 2.0)
    _close(first["weight"], 52.0)
    for block in blocks:
        assert len(block["corners"]) == 4 and block["base_tension"] in (True, False)
        assert set(block) >= {"fs", "mode", "toppling_force", "sliding_force", "normal_force", "thrust_height",
                              "thrust_ratio", "joint_shear", "base_normal", "base_shear", "type"}
    pushed = [b for b in blocks[:-1] if b["normal_force"] > 0.0]
    assert len(data["thrust_line"]) == len(pushed)
    assert blocks[2]["mode"] == "toppling" and blocks[-1]["mode"] == "stable"


def test_with_no_toppling_block_the_most_frequent_reason_is_given():
    data = toppling_results(replace(Slope(), base=Base(70.0)), default_joints())
    assert data["orientations"] == [] and data["min_fs"] is None and data["critical"] is None
    assert data["reason"]["code"] == "combination.outside_limits"
    assert [s["reason"]["code"] for s in data["skipped"]].count("toppling.face_not_above_base") == 1


def test_a_slope_that_is_no_slope_forms_no_toppling_block():
    slope = replace(Slope(), upper_face=replace(Slope().upper_face, dip=80.0))
    data = toppling_results(slope, default_joints())
    assert data["orientations"] == [] and data["reason"]["code"] == "slope.not_a_slope"


def test_the_critical_joint_is_the_one_of_least_fs_and_of_the_lower_joint_in_a_tie():
    joints = toppling_joints(((60.0, 5.0), (60.0, 5.0), (70.0, 5.0)), 2.4, prop("p1"))
    data = toppling_results(Slope(), joints)
    assert [o["joint"] for o in data["orientations"]] == [1, 2, 3]
    assert data["orientations"][0]["fs"] == data["orientations"][1]["fs"] and data["critical"] == 1
