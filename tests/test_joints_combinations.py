# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 003, RF-7, RF-12, RF-13, RF-15 to RF-17 and «Validación numérica» (a), (b), (e): the numbers of
the joints and the combinations each failure tries.

The lateral limits are those of Goodman (1980) and Hudson and Harrison (1997): a plane slides when its
dip direction is within ±20° of that of the face; a joint topples when its dip direction is within ±30°
of the opposite one. The counts are made by hand; (b) is the tutorial of several joint sets of the
reference program, whose two planar and two toppling blocks are the candidates counted here.
"""

from __future__ import annotations

import time
from dataclasses import replace

from ogr_suprablock.core.joints.combinations import combinations
from ogr_suprablock.core.joints.model import Family, Joints, Orientation, default_joints, new_family, with_family
from ogr_suprablock.core.slope.model import Slope
from ogr_suprablock.core.slope.section import with_group

#: a timing test (C-001, RF-29): the runner runs it at the end, on its own
TIMED = ("test_4950_pairs_take_less_than_50_ms",)


def _tutorial_8() -> Joints:
    """The default joints and a second set: 45/175, 55/10, 65/220, 40/130, spacing 1.5 m."""

    base = default_joints()
    second = replace(new_family(base, "Joint set {n}"), toppling_spacing=1.5, orientations=tuple(
        Orientation(d, a, "p1") for d, a in ((45.0, 175.0), (55.0, 10.0), (65.0, 220.0), (40.0, 130.0))))
    return replace(base, families=base.families + (second,))


def test_a_the_default_project():
    result = combinations(Slope(), default_joints())
    assert [n.number for n in result.numbers] == [1, 2, 3, 4]
    assert result.wedge == ((1, 2), (1, 3), (1, 4), (2, 3), (2, 4), (3, 4))  # n(n−1)/2, RF-12
    assert result.wedge_skipped == ()
    assert result.reference == 185.0
    assert result.planar == (3,)
    assert [s.joints for s in result.planar_skipped] == [(1,), (2,), (4,)]
    assert [(t.joint, t.spacing, t.base_property) for t in result.toppling] == [(4, 2.4, "p1")]
    assert [s.joints for s in result.toppling_skipped] == [(1,), (2,), (3,)]
    reason = result.planar_skipped[0].reason
    assert reason.code == "combination.outside_limits"
    assert reason.english == "Joint 1: its dip direction is 60° from 185°, beyond the lateral limits of ±20° of its set"
    assert result.toppling_skipped[2].reason.english == ("Joint 3: its dip direction is 180° from 5°, beyond the "
                                                         "lateral limits of ±30° of its set")
    assert result.problems == ()


def test_b_two_sets_pair_only_across_sets():
    result = combinations(Slope(), _tutorial_8())
    assert len(result.wedge) == 16 and all(a <= 4 < b for a, b in result.wedge)  # RF-13
    assert result.planar == (3, 5)
    assert [t.joint for t in result.toppling] == [4, 6]
    assert [t.spacing for t in result.toppling] == [2.4, 1.5]


def test_e_the_limits_are_closed_and_measured_round_the_compass():
    base = default_joints()

    def planar(*orientations, limits=20.0, slope=Slope()):
        joints = with_family(base, 0, planar_lateral_limits=limits,
                             orientations=tuple(Orientation(40.0, a, "p1") for a in orientations))
        return combinations(slope, joints).planar

    assert planar(205.0, 165.0, 205.001, 164.999) == (1, 2)
    north = with_group(Slope(), "face", dip_direction=5.0)
    north = with_group(north, "upper_face", dip_direction=5.0)
    assert planar(355.0, 15.0, 340.0, limits=10.0, slope=north) == (1, 2)
    # an overhanging face 70/5 faces 185°: the planar measures from there, the toppling from 5°
    overhang = with_group(with_group(Slope(), "face", dip=70.0, dip_direction=5.0, overhanging=True),
                          "upper_face", dip_direction=185.0)
    result = combinations(overhang, default_joints())
    assert result.reference == 185.0 and result.planar == (3,) and [t.joint for t in result.toppling] == [4]


def test_parallel_joints_are_not_tried_as_a_wedge():
    joints = with_family(default_joints(), 0, orientations=(
        Orientation(45.0, 125.0, "p1"), Orientation(45.0, 125.0, "p1"), Orientation(70.0, 225.0, "p1")))
    result = combinations(Slope(), joints)
    assert result.wedge == ((1, 3), (2, 3))
    [skipped] = result.wedge_skipped
    assert skipped.joints == (1, 2) and skipped.reason.english == "Joints 1 and 2 are parallel: they make no wedge"


def test_an_excluded_set_is_not_tried_and_numbers_nothing_else():
    joints = _tutorial_8()
    first_out = with_family(joints, 0, included=False)
    result = combinations(Slope(), first_out)
    assert [n.number for n in result.numbers] == [1, 2, 3, 4, 5, 6, 7, 8]
    assert result.wedge == ((5, 6), (5, 7), (5, 8), (6, 7), (6, 8), (7, 8))  # one set left: its own pairs
    assert result.planar == (5,) and [t.joint for t in result.toppling] == [6]
    assert all(n not in (1, 2, 3, 4) for s in result.planar_skipped for n in s.joints)
    numbered = result.numbers[5]
    assert (numbered.family, numbered.row, numbered.dip, numbered.dip_direction) == ("f2", 1, 55.0, 10.0)


def test_a_slope_without_a_direction_tries_no_plane_and_says_why():
    flat = with_group(Slope(), "upper_face", dip=70.0)
    result = combinations(flat, default_joints())
    assert result.reference is None and result.planar == () and result.toppling == ()
    assert [p.code for p in result.problems] == ["slope.not_a_slope"]
    assert len(result.wedge) == 6


def test_each_setting_moves_the_combinations_rule_7():
    base = default_joints()
    wider = combinations(Slope(), with_family(base, 0, planar_lateral_limits=60.0))
    assert wider.planar == (1, 2, 3)  # 60° and 40° from the face: inside ±60°
    topple = combinations(Slope(), with_family(base, 0, toppling_lateral_limits=90.0))
    assert [t.joint for t in topple.toppling] == [4]  # 125° is 120° from 5°: still out
    spaced = combinations(Slope(), with_family(base, 0, toppling_spacing=1.0, base_property="p2"))
    assert [(t.spacing, t.base_property) for t in spaced.toppling] == [(1.0, "p2")]
    two = _tutorial_8()
    assert len(combinations(Slope(), two).wedge) == 16
    assert len(combinations(Slope(), with_family(two, 1, included=False)).wedge) == 6


def test_the_dict_for_the_api_is_json_with_english_reasons():
    import json

    data = combinations(Slope(), default_joints()).as_dict()
    json.dumps(data)
    assert data["numbers"][0] == {"number": 1, "family": "f1", "row": 0, "dip": 45.0, "dip_direction": 125.0,
                                  "property": "p1"}
    assert data["wedge"]["tested"][0] == [1, 2] and data["planar"]["tested"] == [3]
    assert data["toppling"]["tested"] == [{"joint": 4, "spacing": 2.4, "base_property": "p1"}]
    assert data["planar"]["skipped"][0]["reason"]["code"] == "combination.outside_limits"


def test_4950_pairs_take_less_than_50_ms():
    joints = with_family(default_joints(), 0, orientations=tuple(
        Orientation(30.0 + 0.5 * i, 3.6 * i, "p1") for i in range(100)))
    combinations(Slope(), joints)  # warm
    start = time.perf_counter()
    result = combinations(Slope(), joints)
    elapsed = time.perf_counter() - start
    assert len(result.wedge) + len(result.wedge_skipped) == 4950
    assert elapsed < 0.05, elapsed


def test_a_family_object_is_what_the_numbers_point_to():
    joints = _tutorial_8()
    result = combinations(Slope(), joints)
    assert isinstance(joints.family(result.numbers[4].family), Family)
