# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-05: with a given bench width, the toppling blocks stop behind the first whose rear top corner stands that far from
the crest or more, in a straight line (RF-1), and the last block counts and is drawn (RF-2).

The numbers are external (rule 1): the batch results of the program of reference (15 digits), whose name is not written
(rule 9), for tutorial 4 of its toppling program, three slopes of the reviews and one sample of its probabilistic
tutorial; and its table of the blocks of tutorial 4, exported by hand.
"""

from __future__ import annotations

import math
from dataclasses import replace

from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.analysis import BLOCK_FLEXURE, TopplingOptions, toppling_results
from ogr_suprablock.core.toppling.geometry import EQUAL_AREA, GENERATIONS, toppling_section
from ogr_suprablock.core.views.section2d import toppling_section as section_2d

from test_toppling_analysis import prop, toppling_joints


def _slope(face, height, upper, bench, base, unit_weight=26.0, length=25.0):
    return Slope(face=SlopeFace(face, 180.0, height, False, False, length),
                 upper_face=UpperFace(upper, 180.0, bench is None, 7.5 if bench is None else bench), base=Base(base),
                 material=Material(unit_weight))


#: tutorial 4: 65°/180 of 25 m, upper face 4°, bench 8 m, a joint 60/0 every 5 m (φ 25°) on a base of c 0.5 kPa, φ 35°
TUTORIAL_4 = _slope(65.0, 25.0, 4.0, 8.0, 40.0, 27.0)
TUTORIAL_4_JOINTS = toppling_joints(((60.0, 0.0),), 5.0, prop("p1", 0.0, 25.0), prop("p2", 0.5, 35.0))


def _section(slope, dip, spacing, generation=EQUAL_AREA, linear=False):
    return toppling_section(slope, slope_geometry(slope), 1, dip, spacing, generation, linear)


def _close(value, expected, relative=1e-9):
    assert abs(value - expected) <= relative * max(abs(expected), 1.0), (value, expected)


def _corner(section, i):
    """The rear top corner of block i from the crest: (behind it, above it)."""

    x, z = section.corners(i)[2]
    return x - section.height / math.tan(math.radians(section.face_angle)), z - section.height


def _tutorial_4():
    [toppling] = toppling_results(TUTORIAL_4, TUTORIAL_4_JOINTS)["orientations"]
    return toppling


def test_tutorial_4_has_the_seven_blocks_of_the_reference():
    """RF-1, RF-2: the joint behind block 6 meets the surface 8.22 m behind the crest, but its corner stands 7.78 m from
    it: a seventh block, stable, of 5.7 m. Its volume and weight count; the factor of safety does not change."""

    toppling = _tutorial_4()
    _close(toppling["fs"], 0.924287357202332, 1e-8)
    assert toppling["block_count"] == 7 and toppling["bench_truncated"]
    for block, height in zip(toppling["blocks"], (1.75, 4.37, 6.99, 9.61, 12.23, 9.02, 5.70)):
        assert abs(block["height"] - height) <= 0.005 + 1e-9, (block["height"], height)
    assert [b["mode"] for b in toppling["blocks"]] == ["sliding"] * 2 + ["toppling"] * 4 + ["stable"]
    volumes = toppling["volumes"]
    for key, expected in (("sliding", 765.055059819347), ("toppling", 4730.98576111289), ("stable", 712.675827300329),
                          ("failing", 5496.04082093223), ("total", 6208.71664823256)):
        _close(volumes[key], expected)
    _close(toppling["weights"]["total"], 27.0 * 6208.71664823256)
    assert abs(toppling["blocks"][6]["weight"] * 25.0 - 19242.25) < 0.01  # the table of the reference, for 25 m


def test_the_volumes_of_the_reference_with_other_bench_widths_and_spacings():
    """RF-1: benches of 6, 7.5, 15 and 25 m, joints every 2.4 and 2.5 m. The first two made one block less."""

    for slope, dip, spacing, blocks, volume in (
            (_slope(70.0, 30.0, 5.0, 6.0, 40.0, length=1.0), 60.0, 2.5, 13, 315.151641664932),
            (_slope(65.0, 15.0, 0.0, 7.5, 36.0), 68.0, 2.4, 9, 2639.70211938069),
            (_slope(50.0, 60.0, 10.0, 15.0, 36.0), 60.0, 2.4, 37, 23699.6676786822),
            (_slope(50.0, 60.0, 10.0, 25.0, 36.0), 60.0, 2.4, 41, 26051.1457549136)):
        section = _section(slope, dip, spacing)
        assert len(section.heights) == blocks and section.bench_truncated
        _close(sum(section.heights) * spacing * slope.face.length, volume)


def test_the_distance_is_the_straight_one_and_not_the_horizontal():
    """RF-1: one sample of the probabilistic tutorial (its face and upper face are printed; its joint is not). With a
    bench of 10 m its volume needs 13 blocks and a joint of 56.66°: the corner of the last one is 9.95 m behind the crest
    in horizontal and 10.08 m from it. Measured in horizontal, no dip of the joint gives that volume."""

    slope = Slope(face=SlopeFace(70.7649464400159, 45.0, 20.0, False, False, 50.0),
                  upper_face=UpperFace(6.46553461412796, 45.0, False, 10.0), base=Base(42.0))

    def volume(dip):
        section = _section(slope, dip, 2.0)
        return len(section.heights), sum(section.heights) * 2.0 * 50.0

    low, high = 56.5, 56.8
    assert volume(low)[0] == volume(high)[0] == 13
    for _ in range(60):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if (volume(middle)[1] - 7899.31700085786) * (volume(low)[1] - 7899.31700085786) > 0 \
            else (low, middle)
    _close(volume(low)[1], 7899.31700085786)
    section = _section(slope, low, 2.0)
    behind, above = _corner(section, 12)
    assert behind < 10.0 <= math.hypot(behind, above)


def test_every_generation_and_the_flexure_stop_at_the_same_corner():
    """RF-1: equal area, Goodman and Bray and the block flexure: the last block is the first whose corner reaches the
    bench width, and the blocks are those of the slope without it."""

    free = replace(TUTORIAL_4, upper_face=replace(TUTORIAL_4.upper_face, use_default_bench_width=True))
    for generation in GENERATIONS:
        for linear in (False, True):
            section = _section(TUTORIAL_4, 60.0, 2.0, generation, linear)
            whole = _section(free, 60.0, 2.0, generation, linear)
            count = len(section.heights)
            assert section.bench_truncated and count < len(whole.heights)
            assert section.heights == whole.heights[:count]
            reach = [math.hypot(*_corner(section, i)) for i in range(count) if _corner(section, i)[0] > 0.0]
            assert reach[-1] >= 8.0 and all(r < 8.0 for r in reach[:-1]), (generation, linear, reach)


def test_the_blocks_in_front_of_the_crest_never_stop_the_generation():
    """RF-1: they stand further from the crest than a narrow bench, but on the other side of it. A bench wider than the
    slope allows stops nothing. A block is in front of the crest when its rear joint meets the face (R03-01): the corner
    of the eleventh is 4 cm behind the crest in plan and 1.27 m below it, and with the rule of R02-05 it stopped there."""

    narrow = _section(_slope(65.0, 25.0, 4.0, 0.5, 40.0), 60.0, 2.0)
    corners = [_corner(narrow, i) for i in range(len(narrow.heights))]
    front = [c for i, c in enumerate(corners) if (i + 1) * 2.0 <= narrow.crest_u]
    assert len(front) == 11 and all(math.hypot(*c) > 0.5 for c in front)
    assert len(corners) == len(front) + 1 and math.hypot(*corners[-1]) >= 0.5 and narrow.bench_truncated
    wide, free = (_section(_slope(65.0, 25.0, 4.0, bench, 40.0), 60.0, 2.0) for bench in (500.0, None))
    assert wide.heights == free.heights and not wide.bench_truncated


def test_the_last_block_is_drawn_in_the_section():
    """RF-2: the 2D section draws the seven blocks, the last one stable and inside its extent."""

    project = default_project("metric_kpa").with_section("slope", TUTORIAL_4).with_section("joints", TUTORIAL_4_JOINTS)
    [row] = compute(project)["toppling"].data["orientations"]
    section = section_2d(project, row)
    assert [mode for mode, _ in section.blocks] == [b["mode"] for b in row["blocks"]] and len(section.blocks) == 7
    assert max(x for x, _ in section.blocks[-1][1]) < section.extent[2]


def test_the_block_flexure_counts_the_last_block_too():
    """RF-2: the volumes of the flexure add up the blocks of its section."""

    [toppling] = toppling_results(TUTORIAL_4, TUTORIAL_4_JOINTS, TopplingOptions(model=BLOCK_FLEXURE))["orientations"]
    section = _section(TUTORIAL_4, 60.0, 5.0, linear=True)
    assert toppling["block_count"] == len(section.heights)
    _close(toppling["volumes"]["total"], sum(section.heights) * 5.0 * 25.0)
