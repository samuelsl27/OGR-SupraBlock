# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 006, RF-4 to RF-10, RF-17, RF-18: the toppling blocks of a joint on the slope.

The numbers are external (rule 1): the batch results of the program of reference (its tutorial 1, 15
digits), whose name is not written (rule 9), the example slopes of Goodman and Bray (1976), the closed
forms of their generation, and the area of the section.
"""

from __future__ import annotations

import math
from dataclasses import replace

from ogr_suprablock.core.messages import Said
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Base, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.geometry import EQUAL_AREA, GOODMAN_BRAY, toppling_section

#: tutorial 1 of the program of reference: slope 70/45 of 20 m and 50 m long, upper face 5/45, overall base 42°
TUTORIAL_1 = Slope(face=SlopeFace(70.0, 45.0, 20.0, False, False, 50.0), upper_face=UpperFace(5.0, 45.0, True, 7.5),
                   base=Base(42.0))
#: example 1 of Goodman and Bray (1976): H 92.5 m, face 56.6°, upper face 4°, overall base 35.8° (joints 60°, 10 m)
GOODMAN_BRAY_1 = Slope(face=SlopeFace(56.6, 180.0, 92.5, False, False, 100.0),
                       upper_face=UpperFace(4.0, 180.0, True, 7.5), base=Base(35.8))
#: example 2 of Goodman and Bray (1976) as the manual of verification builds it: H 105.6 m, face 60°, upper face
#: horizontal, overall base 45° (joints 70°)
GOODMAN_BRAY_2 = Slope(face=SlopeFace(60.0, 180.0, 105.6, False, True, 25.0),
                       upper_face=UpperFace(0.0, 180.0, True, 7.5), base=Base(45.0))


def _tan(degrees):
    return math.tan(math.radians(degrees))


def _section(slope, dip, spacing, generation=EQUAL_AREA):
    return toppling_section(slope, slope_geometry(slope), 1, dip, spacing, generation)


def _close(value, expected, relative=1e-12):
    assert abs(value - expected) <= relative * max(abs(expected), 1.0), (value, expected)


# ------------------------------------------------------------ angles in section (RF-4)


def test_the_section_takes_the_true_dip_of_the_joint_and_the_angles_of_the_faces_in_section():
    """Tutorial 1, joint 2 (65/220, 5° off the direction opposite to the face): the base of the blocks is at
    90° − 65° (the true dip, decision 2), the face at 70°, the upper face at 5° and the overall base at 42°."""

    section = _section(TUTORIAL_1, 65.0, 2.0)
    assert section.joint_dip == 65.0 and section.base_angle == 25.0
    _close(section.face_angle, 70.0)
    _close(section.upper_angle, 5.0)
    assert section.overall_base == 42.0 and section.height == 20.0 and section.spacing == 2.0
    _close(section.step, 2.0 * _tan(42.0 - 25.0))


# ------------------------------------------------------------ equal area (RF-6, RF-7)


def test_with_equal_area_the_blocks_have_the_area_of_the_section_of_tutorial_1():
    """The batch results give 8496.1600302132 m³ in 50 m: the blocks fill the section between the surface and
    the stepped base. The first block cuts the face in its middle: a₁/2 = 2 tan 45° / 2 = 1 m, whose 2 m² are
    the 100 m³ that slide."""

    section = _section(TUTORIAL_1, 65.0, 2.0)
    assert len(section.heights) == 16
    _close(section.heights[0], 1.0)
    _close(sum(section.heights) * 2.0 * 50.0, 8496.1600302132, 1e-13)
    assert not section.bench_truncated


def test_with_equal_area_every_top_cuts_the_surface_in_the_middle_of_its_block():
    """Below the crest the heights grow by a₁ − b and behind it they fall by a₂ + b (Goodman and Bray 1976): the
    tops follow the face and the upper face."""

    section = _section(TUTORIAL_1, 65.0, 2.0)
    a1, a2, b = 2.0 * _tan(45.0), 2.0 * _tan(20.0), section.step
    steps = [h1 - h0 for h0, h1 in zip(section.heights, section.heights[1:])]
    for step in steps[:section.crest_block]:
        _close(step, a1 - b, 1e-12)
    for step in steps[section.crest_block + 1:]:
        _close(step, -(a2 + b), 1e-12)


# ------------------------------------------------------------ Goodman and Bray (RF-8)


def test_with_goodman_and_bray_example_1_has_its_16_blocks():
    """Example 1 (joints 60° every 10 m): y₁ = a₁ − b, then a₁ − b more up to the block of the crest, the
    tenth, and a₂ + b less behind it (Goodman and Bray 1976: 4, 8 … 40, 34 … 4 with their rounded a₁ = 5, b =
    1 and a₂ = 5)."""

    section = _section(GOODMAN_BRAY_1, 60.0, 10.0, GOODMAN_BRAY)
    a1, a2, b = 10.0 * _tan(26.6), 10.0 * _tan(26.0), 10.0 * _tan(5.8)
    expected = [n * (a1 - b) for n in range(1, 11)]
    expected += [expected[-1] - n * (a2 + b) for n in range(1, 7)]
    assert len(section.heights) == 16 and section.crest_block == 9
    for value, wanted in zip(section.heights, expected):
        _close(value, wanted, 1e-12)


def test_with_goodman_and_bray_example_2_has_14_blocks_and_13_with_a_spacing_of_10_4_m():
    """The manual of verification: «block 1 now stands alone with a total of 14 blocks … The 13 blocks model can
    be created by modifying the joint spacing to 10.4 m». The block of the crest is the one whose joints hold
    the crest (decision 3)."""

    assert len(_section(GOODMAN_BRAY_2, 70.0, 10.0, GOODMAN_BRAY).heights) == 14
    assert len(_section(GOODMAN_BRAY_2, 70.0, 10.4, GOODMAN_BRAY).heights) == 13


def test_the_generation_changes_the_blocks():
    """Rule 7: the same slope gives other blocks with each generation."""

    equal = _section(GOODMAN_BRAY_1, 60.0, 10.0, EQUAL_AREA).heights
    goodman = _section(GOODMAN_BRAY_1, 60.0, 10.0, GOODMAN_BRAY).heights
    _close(equal[0], 10.0 * _tan(26.6) / 2.0)
    assert equal != goodman


# ------------------------------------------------------------ bench width (RF-9)


def test_a_given_bench_width_stops_the_blocks_behind_the_first_that_reaches_it():
    """The default project (bench width 7.5 m): of its 11 blocks, the first that reaches 7.5 m behind the crest is the
    ninth (decision 4), at its rear top corner (R02-05) as where its joint meets the upper face."""

    slope = Slope()
    section = _section(slope, 60.0, 2.4)
    free = _section(replace(slope, upper_face=replace(slope.upper_face, use_default_bench_width=True)), 60.0, 2.4)
    assert len(free.heights) == 11 and not free.bench_truncated
    assert len(section.heights) == 9 and section.bench_truncated
    x, _ = section.surface_point(9 * 2.4)
    crest_x = section.height / _tan(section.face_angle)
    assert x - crest_x >= 7.5 > section.surface_point(8 * 2.4)[0] - crest_x


# ------------------------------------------------------------ why a joint forms none (RF-5)


def _reason(slope, dip, spacing=2.0):
    said = _section(slope, dip, spacing)
    assert isinstance(said, Said), said
    return said.code


def test_a_joint_that_forms_no_toppling_blocks_says_why_in_order():
    base = Slope()  # face 65°, overall base 36°, upper face 0°
    assert _reason(replace(base, base=Base(70.0)), 60.0) == "toppling.face_not_above_base"
    assert _reason(base, 50.0) == "toppling.blocks_not_below_base"  # base of the blocks 40° > 36°
    steep_upper = replace(base, upper_face=UpperFace(40.0, 185.0, True, 7.5), face=SlopeFace(80.0, 185.0, 15.0))
    assert _reason(steep_upper, 60.0) == "toppling.upper_not_below_base"
    into = replace(base, upper_face=UpperFace(70.0, 5.0, True, 7.5))  # dips 70° into the slope
    assert _reason(into, 60.0) == "toppling.upper_steeper_than_joint"
    said = _section(replace(base, base=Base(70.0)), 60.0, 2.0)
    assert said.fields["joint"] == 1 and said.fields["face"] == "65" and said.fields["base"] == "70"


def test_an_overhanging_face_past_the_normal_to_the_joint_forms_no_blocks():
    """The face 100° in section with joints at 80° (their normal at 10° + 90° = 100°)."""

    overhang = Slope(face=SlopeFace(80.0, 5.0, 15.0, True), upper_face=UpperFace(0.0, 185.0, True, 7.5),
                     base=Base(36.0))
    assert _reason(overhang, 80.0) == "toppling.face_beyond_joint_normal"
    assert not isinstance(_section(overhang, 60.0, 2.0), Said)  # 100° < 30° + 90°


def test_an_upper_face_that_dips_into_the_slope_less_than_the_joint_is_valid():
    """The problem 9 of the manual of verification: upper face −20° in section, joints 70°."""

    slope = Slope(face=SlopeFace(70.0, 0.0, 92.5, False, False, 100.0), upper_face=UpperFace(20.0, 180.0, True, 10.0),
                  base=Base(36.0))
    section = _section(slope, 70.0, 15.0)
    _close(section.upper_angle, -20.0)
    assert len(section.heights) == 8


def test_vertical_joints_make_horizontal_bases():
    section = _section(Slope(base=Base(20.0)), 90.0, 2.4)
    assert section.base_angle == 0.0 and len(section.heights) > 3


# ------------------------------------------------------------ types, corners and thrust points (RF-10, RF-17, RF-18)


def test_a_block_lower_than_the_step_stands_alone_and_the_toe_is_the_next():
    """Example 2 of Goodman and Bray: «block 1 now stands alone … and the failure of the slope depends on the
    equilibrium of block 2»."""

    section = _section(GOODMAN_BRAY_2, 70.0, 10.0, GOODMAN_BRAY)
    assert section.heights[0] < section.step
    groups, individual = section.groups()
    assert individual == [0] and groups == [(1, 13)]
    assert section.types() == ["individual", "toe"] + ["group"] * 12


def test_a_low_block_in_between_splits_the_blocks_into_two_groups():
    section = _section(TUTORIAL_1, 65.0, 2.0)
    heights = list(section.heights)
    heights[5] = section.step / 2.0
    split = replace(section, heights=tuple(heights))
    groups, individual = split.groups()
    assert groups == [(0, 5), (6, 15)] and individual == []
    assert split.types()[5] == "group" and split.types()[6] == "toe"


def test_the_corners_and_the_contacts_are_in_the_section_from_the_toe():
    """x horizontal into the slope from the toe, z up: the first block of tutorial 1 has its lower corner on
    the toe, its base at 25° and its top cuts the face in the middle; the crest is on the surface."""

    section = _section(TUTORIAL_1, 65.0, 2.0)
    corners = section.corners(0)
    _close(corners[0][0], 0.0)
    _close(corners[0][1], 0.0)
    _close(math.degrees(math.atan2(corners[1][1], corners[1][0])), 25.0)
    middle = ((corners[2][0] + corners[3][0]) / 2.0, (corners[2][1] + corners[3][1]) / 2.0)
    _close(math.degrees(math.atan2(middle[1], middle[0])), 70.0, 1e-12)
    crest = section.surface_point(section.crest_u)
    _close(crest[0], 20.0 / _tan(70.0))
    _close(crest[1], 20.0)
    # the contact of blocks 1 and 2 goes from the base of block 2 to the top of block 1
    assert section.upper_contact(0) == section.heights[0]
    _close(section.lower_contact(1), section.heights[0] - section.step)
    x, z = section.point(0, 1.0, 0.5)
    _close(x, 2.0 * math.cos(math.radians(25.0)) - 0.5 * math.sin(math.radians(25.0)))
