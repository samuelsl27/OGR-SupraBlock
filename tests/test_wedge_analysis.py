# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 004, RF-4, RF-5, RF-9 to RF-14: what the wedge analysis gives of each wedge, the critical one
and what forms none.

The numbers are those of the program of reference (rule 1): the default project (its table, analysis of
its interface) and its tutorial 1 (the results of its batch calculation, 15 digits): FS, volume, weight,
areas, normal forces, driving and resisting forces, required pressure, wedge height and bench width.
"""

from __future__ import annotations

import math
from dataclasses import replace

from ogr_suprablock.core.joints.model import default_joints, with_family
from ogr_suprablock.core.slope.model import Slope, SlopeFace, UpperFace
from ogr_suprablock.core.slope.section import with_group
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

TUTORIAL_1 = Slope(face=SlopeFace(70.0, 45.0, 20.0, False, False, 50.0), upper_face=UpperFace(5.0, 45.0, True, 7.5))


def _joints(orientations, joints=None):
    from ogr_suprablock.core.joints.model import Orientation

    joints = joints or default_joints()
    return with_family(joints, 0, orientations=tuple(Orientation(d, a, "p1") for d, a in orientations))


TUTORIAL_1_JOINTS = _joints(((70.0, 14.0), (65.0, 220.0), (74.0, 145.0), (45.0, 52.0)))


def _close(value, expected, relative=1e-6):
    assert abs(value - expected) <= relative * max(abs(expected), 1.0), (value, expected)


def test_the_default_project_gives_the_wedge_of_the_reference():
    """FS 0.989, V 245.6 m³, W 6385.71 kN, D 4212.42 kN, R 4164.35 kN, required pressure 0.44 kPa."""

    data = wedge_results(Slope(), default_joints())
    [wedge] = data["wedges"]
    assert wedge["id"] == 1 and wedge["joints"] == [1, 2] and wedge["basal"] is None
    assert abs(wedge["fs"] - 0.989) < 0.0005 and abs(wedge["volume"] - 245.6) < 0.05
    assert abs(wedge["weight"] - 6385.71) < 0.005
    assert abs(wedge["driving_force"] - 4212.42) < 0.005 and abs(wedge["resisting_force"] - 4164.35) < 0.005
    assert abs(wedge["required_pressure"] - 0.44) < 0.005
    assert wedge["mode"] == "sliding_two" and wedge["sliding_on"] == ["joint_1", "joint_2"]
    assert wedge["scaled_by"] == "bench_width" and wedge["bench_width"] == 7.5
    assert abs(wedge["backbreak"] - 7.5) < 1e-9
    assert data["critical"] == 1 and data["min_fs"] == wedge["fs"] and not data["over_design"]
    assert [s["joints"] for s in data["skipped"]] == [[1, 3], [1, 4], [2, 3], [2, 4], [3, 4]]
    assert data["skipped"][0]["reason"]["code"] == "wedge.no_daylight"


#: Tutorial 1, batch results: (joints, FS, V, W, D, R, p, height, areas J1/J2/face/upper, N1, N2, bench)
TUTORIAL_1_TABLE = (
    ((1, 3), 1.09639411375778, 191.878288357813, 4988.83549730313, 3922.79947435561, 4300.93425313561, 0.0,
     20.0, (130.3335, 66.6328, 97.1136, 29.8420), 3181.6987, 2960.6720, 6.5153),
    ((1, 4), 0.70020753820971, 418.170372062323, 10872.4296736204, 7687.96875019083, 5383.1736724043,
     9.25601342572764, 9.3595, (51.8417, 291.1555, 249.0052, 138.9730), 0.0, 7687.9688, 5.5378),
    ((3, 4), 0.700207538209709, 438.396449929903, 11398.3076981775, 8059.82066743212, 5643.54718795438,
     10.2127723092664, 9.5398, (29.8068, 327.4380, 236.5933, 142.9420), 0.0, 8059.8207, 6.1102),
)


def test_the_wedges_of_tutorial_1_are_those_of_its_batch_results():
    data = wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS)
    assert [w["joints"] for w in data["wedges"]] == [[1, 3], [1, 4], [3, 4]]
    for wedge, row in zip(data["wedges"], TUTORIAL_1_TABLE):
        joints, fs, volume, weight, driving, resisting, pressure, height, areas, n1, n2, bench = row
        assert wedge["joints"] == list(joints)
        for value, expected in ((wedge["fs"], fs), (wedge["volume"], volume), (wedge["weight"], weight),
                                (wedge["driving_force"], driving), (wedge["resisting_force"], resisting),
                                (wedge["required_pressure"], pressure)):
            _close(value, expected)
        assert abs(wedge["height"] - height) < 5e-5
        got = [wedge["areas"][r] for r in ("joint_1", "joint_2", "face", "upper_face")]
        assert all(abs(a - b) < 5e-5 for a, b in zip(got, areas)), (joints, got)
        assert abs(wedge["faces"][0]["normal_force"] - n1) < 5e-5 and abs(wedge["faces"][1]["normal_force"] - n2) < 5e-5
        assert abs(wedge["bench_width"] - bench) < 5e-5 and wedge["bench_width"] == wedge["backbreak"]
    # J1 & J4 slides on J4 alone, along its dip (45/52)
    assert data["wedges"][1]["mode"] == "sliding_one" and data["wedges"][1]["sliding_on"] == ["joint_2"]
    assert abs(data["wedges"][1]["sliding"]["trend"] - 52.0) < 1e-6
    assert abs(data["wedges"][1]["sliding"]["plunge"] - 45.0) < 1e-6
    # the first of the two equal FS is the critical one (RF-11)
    assert data["critical"] == 2 and data["min_fs"] == data["wedges"][1]["fs"]


def test_the_measures_of_a_wedge_are_given():
    """Tutorial 1, J1 & J3: traces 21.379 and 22.439 m, line of intersection 26.16 m long, sliding
    direction 51.84/76.40 (its batch results)."""

    wedge = wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS)["wedges"][0]
    assert abs(wedge["faces"][0]["trace_length"] - 21.379) < 5e-4
    assert abs(wedge["faces"][1]["trace_length"] - 22.439) < 5e-4
    assert abs(wedge["intersection"]["length"] - 26.16) < 5e-3
    assert abs(wedge["sliding"]["plunge"] - 51.84) < 5e-3 and abs(wedge["sliding"]["trend"] - 76.40) < 5e-3
    assert wedge["intersection"]["trend"] == wedge["sliding"]["trend"]
    for face in wedge["faces"]:
        assert face["persistence"] >= face["trace_length"] > 0.0
        assert face["normal_stress"] * face["area"] - face["normal_force"] < 1e-6 * face["normal_force"]
    angles = wedge["angles"]
    assert set(angles) == {"face_j1_j2", "face_j1_crest", "face_j2_crest", "upper_j1_j2", "upper_j1_crest",
                           "upper_j2_crest"}
    # the three angles of the triangle of the slope face add up to 180°
    assert abs(angles["face_j1_j2"] + angles["face_j1_crest"] + angles["face_j2_crest"] - 180.0) < 1e-9
    assert wedge["favourable"] == [] and wedge["socket"] is False and wedge["tension_crack"] is False


def test_a_wedge_that_cannot_move_is_stable_without_limit():
    """RF-13: with its weight alone a wedge of the slope always has a way to move; a force that presses it
    against both joints (where specs 007 and 008 add theirs) leaves none: no factor of safety but
    «stable without limit», FS ∞ and no pressure needed."""

    import numpy as np

    def pressing(shapes, result, rows):
        # the weight's pull along the line of intersection taken away, and three times the weight
        # pressing the wedge across both joints (along their outward normals)
        forces = []
        for shape, volume in zip(shapes, result.volume[rows]):
            weight = np.array([0.0, 0.0, -26.0 * volume])
            outward = shape.normals[0] / np.linalg.norm(shape.normals[0]) + shape.normals[1] / np.linalg.norm(
                shape.normals[1])
            line = np.cross(shape.normals[0], shape.normals[1])
            line /= np.linalg.norm(line)
            forces.append(-(weight @ line) * line + 3.0 * 26.0 * volume * outward / np.linalg.norm(outward))
        return np.array(forces)

    wedge = wedge_results(Slope(), default_joints(), WedgeOptions(active=pressing))["wedges"][0]
    assert wedge["mode"] == "stable" and math.isinf(wedge["fs"]) and wedge["required_pressure"] == 0.0
    assert wedge["sliding"] == {"trend": None, "plunge": None} and wedge["sliding_on"] == []


def test_cohesion_is_said_and_raises_the_factor_of_safety():
    joints = default_joints()
    prop = joints.properties[0]
    cohesive = replace(prop, parameters={**prop.parameters, "mohr_coulomb": (20.0, 35.0, 0.0)})
    joints = replace(joints, properties=(cohesive,))
    wedge = wedge_results(Slope(), joints)["wedges"][0]
    assert wedge["favourable"] == ["cohesion"] and wedge["fs"] > 0.989
    assert wedge_results(Slope(), default_joints())["wedges"][0]["favourable"] == []


def test_with_no_wedge_the_most_frequent_reason_is_given():
    data = wedge_results(Slope(), _joints(((45.0, 125.0), (30.0, 185.0), (60.0, 5.0))))
    assert data["wedges"] == [] and data["critical"] is None and data["min_fs"] is None
    assert data["reason"]["code"] == "wedge.no_daylight"


def test_a_slope_that_is_no_slope_forms_no_wedge():
    slope = with_group(Slope(), "upper_face", dip=80.0)
    data = wedge_results(slope, default_joints())
    assert data["wedges"] == [] and data["reason"]["code"] == "slope.not_a_slope"


def test_the_design_factor_of_safety_moves_the_required_pressure():
    """RF-12, rule 7: the pressure that takes the wedge to FS 1.5 is (1.5 D − R) / A_face.

    Rule 1: the reference program's case (default project, 0.44 kPa) is at design FS 1 only. With
    another design FS this formula has NO external reference case: the test checks that the option
    moves the number and that the formula is the one stated, not that it matches a published value.
    """

    one = wedge_results(Slope(), default_joints())["wedges"][0]
    wedge = wedge_results(Slope(), default_joints(), WedgeOptions(design_fs=1.5))["wedges"][0]
    face = wedge["areas"]["face"]
    _close(wedge["required_pressure"], (1.5 * wedge["driving_force"] - wedge["resisting_force"]) / face, 1e-12)
    assert wedge["required_pressure"] > one["required_pressure"]
    assert wedge_results(Slope(), default_joints(), WedgeOptions(design_fs=0.5))["wedges"][0]["required_pressure"] == 0.0


#: Tutorial 1, batch results: (joints, normal stress J1, J2 (kPa), shear strength J1, J2 (kPa)); a joint the
#: wedge leaves has neither
TUTORIAL_1_STRENGTH = (
    ((1, 3), 24.4119723214663, 44.432633693304, 17.0934470420575, 31.1120650545622),
    ((1, 4), 0.0, 26.4050244044487, 0.0, 18.4889971346063),
    ((3, 4), 0.0, 24.6148006646457, 0.0, 17.2354689769143),
)


def test_the_shear_strength_of_each_joint_is_a_stress():
    """RF-10 (change of 2026-12-08): the shear strength of each joint is τ(σn) of its property in kPa, as the
    batch results of the reference print it, not the resisting force on the joint."""

    data = wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS)
    for wedge, (joints, s1, s2, t1, t2) in zip(data["wedges"], TUTORIAL_1_STRENGTH):
        assert wedge["joints"] == list(joints)
        got = [(f["normal_stress"], f["shear_strength"]) for f in wedge["faces"]]
        for (stress, strength), (s, t) in zip(got, ((s1, t1), (s2, t2))):
            _close(stress, s)
            _close(strength, t)
        assert all("strength" not in f for f in wedge["faces"])
