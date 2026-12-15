# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R01-02: the point where a bolt and a point load act on the toppling blocks, on the stepped outline of the blocks.

The numbers are external (rule 1): the batch results of the program of reference (15 digits), whose name is not
written (rule 9), for its toppling tutorial on slope design and its variations, and for problems 7 and 8 of its
verification manual of slopes; the closed forms of the outline in the frame of the base (Goodman and Bray 1976); and
the equivalence of a bolt and a point load of the same force on the same line (its help: «A line load is equivalent to
a rock bolt if the magnitude (per unit out-of-plane spacing), angle» and point are the same).
"""

from __future__ import annotations

import math

from ogr_suprablock.core.loads.model import UPPER_FACE, Loads, PointLoad
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.support.model import TREND_PLUNGE, SpotBolt, Support
from ogr_suprablock.core.views.section2d import toppling_section as section_2d
from ogr_suprablock.core.loads.toppling import point_position, toppling_loads
from ogr_suprablock.core.messages import Said
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results
from ogr_suprablock.core.toppling.geometry import toppling_section
from ogr_coreblock.design import NONE

from test_loads_toppling import ALONG_JOINTS, JOINTS_78, SLOPE_78
from test_toppling_analysis import prop, toppling_joints
from test_support_forces import simple
from test_toppling_geometry import GOODMAN_BRAY_2

#: the toppling tutorial on slope design of the program of reference: slope 83/180 of 93 m (1 m long, per metre),
#: horizontal upper face, overall base 50°, γ 27 kN/m³; joints 80/0 every 8 m (φ 33°) on a base of φ 40°
SLOPE_T3 = Slope(face=SlopeFace(83.0, 180.0, 93.0, False, False, 1.0), upper_face=UpperFace(0.0, 180.0, True, 7.5),
                 base=Base(50.0), material=Material(27.0))
JOINTS_T3 = toppling_joints(((80.0, 0.0),), 8.0, prop("p2", 0.0, 33.0), prop("p1", 0.0, 40.0))
#: its factor of safety without loads nor bolts (the tutorial publishes 0.444)
DRY_T3 = 0.444132300253928
#: into the slope, horizontal (the slope faces south)
INTO = (0.0, 0.0)


def _section(slope=SLOPE_T3, dip=80.0, spacing=8.0):
    section = toppling_section(slope, slope_geometry(slope), 1, dip, spacing, "equal_area")
    assert not isinstance(section, Said), section
    return section


def _fs(slope=SLOPE_T3, joints=JOINTS_T3, **options):
    return toppling_results(slope, joints, TopplingOptions(**options))["min_fs"]


def _close(value, expected, relative=1e-7):
    assert abs(value - expected) <= relative * abs(expected), (value, expected)


# ------------------------------------------------------------ T1: the stepped outline


def test_the_outline_climbs_from_the_toe_by_the_joints_and_the_tops_of_the_blocks():
    """From the toe: the front joint of block 1 up to its top, its top, the exposed part of the next joint up to the top
    of block 2, …; in front of the crest every piece rises and each one starts where the one before ends."""

    section = _section()
    pieces = section.outline()
    assert pieces[0][1] == (0.0, 0.0)
    for (_, _, end), (_, start, _) in zip(pieces, pieces[1:]):
        assert math.dist(end, start) < 1e-9
    a = math.radians(section.base_angle)
    for k in range(section.crest_block):
        riser, top = pieces[2 * k], pieces[2 * k + 1]
        assert riser[0] == top[0] == k
        # the riser lies on the front joint u = k·Δx, the top on v = top(k)
        for x, z in (riser[1], riser[2]):
            assert abs(x * math.cos(a) + z * math.sin(a) - k * section.spacing) < 1e-9
        for x, z in (top[1], top[2]):
            assert abs(-x * math.sin(a) + z * math.cos(a) - section.top(k)) < 1e-9


def test_behind_the_crest_a_block_shows_its_rear_joint_where_the_next_is_lower():
    """Where the tops step down (behind the crest of problem 7, the upper face at 4° and the joints at 60°), the
    exposed joint is the rear one of the taller block."""

    section = _section(SLOPE_78, 60.0, 10.0)
    falling = [(block, start, end) for block, start, end in section.outline() if end[1] < start[1] - 1e-9]
    assert falling
    a = math.radians(section.base_angle)
    for block, (x, z), _ in falling:
        assert abs(x * math.cos(a) + z * math.sin(a) - (block + 1) * section.spacing) < 1e-9


def test_a_block_lower_than_the_step_leaves_the_rock_of_the_step_in_the_outline():
    """Example 2 of Goodman and Bray: block 1 is lower than the step, so the step of the base shows above it."""

    section = toppling_section(GOODMAN_BRAY_2, slope_geometry(GOODMAN_BRAY_2), 1, 70.0, 10.0, "goodman_bray")
    rock = [piece for piece in section.outline() if piece[0] is None]
    assert len(rock) == 1
    _, start, end = rock[0]
    assert end[1] > start[1]
    block, x, z = section.outline_at_level(0.5 * (start[1] + end[1]))
    assert block is None


def test_the_outline_at_a_level_is_where_a_horizontal_line_from_outside_meets_it():
    """On the exposed joint of block k, x = (k·Δx − z sin α) / cos α; on its top, x = x₀ + (z − z₀) / tan α from its
    front top corner (x₀, z₀)."""

    section = _section()
    a = math.radians(section.base_angle)
    dx = section.spacing
    seen = set()
    for step in range(931):
        z = 0.1 * step
        block, x, level = section.outline_at_level(z)
        assert level == z
        u, v = x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)
        if abs(u - block * dx) < 1e-9:  # on its joint, under its top
            assert v <= section.top(block) + 1e-9
            assert abs(x - (block * dx - z * math.sin(a)) / math.cos(a)) < 1e-9
            seen.add("joint")
        else:  # on its top
            x0, z0 = section.to_section(block * dx, section.top(block))
            assert abs(v - section.top(block)) < 1e-9 and abs(x - (x0 + (z - z0) / math.tan(a))) < 1e-9
            seen.add("top")
    assert seen == {"joint", "top"}
    assert section.outline_at_level(1e4) is None


def test_the_outline_below_a_point_is_where_a_vertical_line_from_above_meets_it():
    section = _section(SLOPE_78, 60.0, 10.0)
    a = math.radians(section.base_angle)
    crest_x = section.height / math.tan(math.radians(section.face_angle))
    for d in (0.0, 7.0, 18.0, 62.0):
        block, x, z = section.outline_below(crest_x + d)
        assert x == crest_x + d
        x0, z0 = section.to_section(block * section.spacing, section.top(block))
        assert abs(z - (z0 + (x - x0) * math.tan(a))) < 1e-9
    assert section.outline_below(-1e4) is None and section.outline_below(1e4) is None


# ------------------------------------------------------------ T2: the point loads


def test_a_point_load_on_the_face_acts_on_the_outline_at_its_level():
    """RF-2: at h below the crest, the point of the outline at the level H − h, on the top of a block or on the exposed
    part of its joint; per metre, along its direction in the section."""

    section = _section()
    for h, where in ((79.1, "top"), (81.0, "joint")):
        load = PointLoad(*INTO, 800.0, height_below_crest=h)
        block, x, z = point_position(section, load)
        assert (block, x, z) == section.outline_at_level(93.0 - h)
        geometry = slope_geometry(SLOPE_T3)
        found = toppling_loads(Loads(point_loads=(load,)), section, [1.0] * len(section.heights),
                               geometry.back_vector, geometry.facing_vector, 1.0, NONE)
        [(i, force)] = [(i, f) for i, forces in enumerate(found.forces) for f in forces]
        assert i == block and (force.x, force.z) == (x, z) and abs(force.fx - 800.0) < 1e-9
        a = math.radians(section.base_angle)
        on_joint = abs(x * math.cos(a) + z * math.sin(a) - block * section.spacing) < 1e-9
        assert on_joint == (where == "joint")


def test_a_point_load_on_the_upper_face_acts_on_the_outline_below_it():
    """RF-4: d behind the crest, straight below that point."""

    section = _section(SLOPE_78, 60.0, 10.0)
    crest_x = section.height / math.tan(math.radians(section.face_angle))
    load = PointLoad(*ALONG_JOINTS, 9000.0, UPPER_FACE, 0.0, 18.0)
    assert point_position(section, load) == section.outline_below(crest_x + 18.0)


def test_a_point_load_off_the_outline_is_left_out():
    """RF-14 of spec 008: below the toe, behind the last block or on the rock of a step."""

    section = _section()
    assert point_position(section, PointLoad(height_below_crest=95.0)) is None
    assert point_position(section, PointLoad(face=UPPER_FACE, distance_from_crest=1e4)) is None
    rocky = toppling_section(GOODMAN_BRAY_2, slope_geometry(GOODMAN_BRAY_2), 1, 70.0, 10.0, "goodman_bray")
    _, start, end = next(p for p in rocky.outline() if p[0] is None)
    h = rocky.height - 0.5 * (start[1] + end[1])
    assert point_position(rocky, PointLoad(height_below_crest=h)) is None


#: the batch results of the program of reference for 800 kN on the face of the tutorial (h, trend, plunge): its step
#: «with a line load» (0.472 published), two magnitudes, and the load horizontal, at 45° and vertical
FACE_LOADS_T3 = (((800.0, 79.1, 0.0, 80.0), 0.471608484463325), ((400.0, 79.1, 0.0, 80.0), 0.45785079547755),
                 ((1600.0, 79.1, 0.0, 80.0), 0.499420661050832), ((800.0, 79.1, 0.0, 0.0), 0.510063668978194),
                 ((800.0, 79.1, 0.0, 45.0), 0.502304699703657), ((800.0, 79.1, 0.0, 90.0), 0.460494868573259))
#: and 800 kN, vertical, 2, 10 and 20 m behind the crest
UPPER_LOADS_T3 = ((2.0, 0.43966727620713), (10.0, 0.440739778378907), (20.0, 0.442860125156657))


def test_the_point_loads_of_the_tutorial_on_slope_design_as_the_program_of_reference():
    """RF-2, RF-4: to 1e-7 (the top of the block under the point gave 0.3 to 3.4 % apart)."""

    _close(_fs(), DRY_T3)
    for (magnitude, h, trend, plunge), expected in FACE_LOADS_T3:
        _close(_fs(loads=Loads(point_loads=(PointLoad(trend, plunge, magnitude, height_below_crest=h),))), expected)
    for d, expected in UPPER_LOADS_T3:
        load = PointLoad(0.0, 90.0, 800.0, UPPER_FACE, 0.0, d)
        _close(_fs(loads=Loads(point_loads=(load,))), expected)


def test_a_load_along_the_joints_on_an_exposed_joint_changes_nothing():
    """800 kN along the joints (80° down into the slope) on the exposed joint of a block passes through its lower
    corner and has no component along its base: the factor without it, as the program of reference gives for these
    eight heights (h 90 … 5 m, all on joints; the top of the block, as before, gave 0.3 to 5.6 % more)."""

    section = _section()
    dry = _fs()
    a = math.radians(section.base_angle)
    for h in (90.0, 85.0, 75.0, 60.0, 45.0, 30.0, 15.0, 5.0):
        load = PointLoad(0.0, 80.0, 800.0, height_below_crest=h)
        block, x, z = point_position(section, load)
        assert abs(x * math.cos(a) + z * math.sin(a) - block * section.spacing) < 1e-9
        _close(_fs(loads=Loads(point_loads=(load,))), dry, 1e-12)


def test_the_point_loads_of_problems_7b_8b_and_8d_as_the_program_of_reference():
    """Problems 7 and 8 of the verification manual of slopes, by the batch of the program of reference: five loads of
    6000 kN horizontal on the face (7b), the loads equivalent to 11 kPa on the face (8b) and to 90 kPa on the upper face
    (8d), along the joints."""

    seven = Loads(point_loads=tuple(PointLoad(180.0, 0.0, 6000.0, height_below_crest=h)
                                    for h in (90.0, 80.5, 71.5, 61.5, 52.5)))
    face = Loads(point_loads=tuple(PointLoad(*ALONG_JOINTS, 11000.0, height_below_crest=h)
                                   for h in (13.13, 22.46, 31.8, 41.15, 50.5, 59.8, 69.15, 78.5, 87.8)) +
                 tuple(PointLoad(*ALONG_JOINTS, 5500.0, height_below_crest=h) for h in (0.5, 5.0)))
    upper = Loads(point_loads=(PointLoad(*ALONG_JOINTS, 45000.0, UPPER_FACE),) +
                  tuple(PointLoad(*ALONG_JOINTS, 90000.0, UPPER_FACE, 0.0, d) for d in (62, 51, 40, 73, 29, 18, 7)))
    for loads, expected in ((seven, 1.03804551344595), (face, 1.0409900550956), (upper, 1.0123844482007)):
        _close(_fs(SLOPE_78, JOINTS_78, loads=loads), expected)


# ------------------------------------------------------------ T3: the bolts


def _bolt(level: float, length: float, plunge: float = 0.0) -> SpotBolt:
    """A spot bolt of the tutorial into the slope with its head on the face at ``level`` above the toe."""

    return SpotBolt("b1", length, TREND_PLUNGE, 0.0, plunge, horizontal=0.0,
                    vertical=(93.0 - level) / math.sin(math.radians(83.0)))


def _bolts(*bolts: SpotBolt) -> Support:
    return Support((simple(1000.0),), spot_bolts=bolts)


def test_a_bolt_acts_on_the_face_at_the_level_of_its_head_on_the_block_under_it():
    """RF-1: the head on the line of the face at its level, the force there along the bolt, on the block under the
    head along the base of the blocks; the top of the block, as before, is not its point."""

    data = toppling_results(SLOPE_T3, JOINTS_T3, TopplingOptions(support=_bolts(_bolt(12.0, 32.0))))
    [orientation] = data["orientations"]
    [(index, force)] = [(b["index"] - 1, f) for b in orientation["blocks"] for f in b["bolt_forces"]]
    x, z = force["point"]
    assert abs(z - 12.0) < 1e-9 and abs(x - 12.0 / math.tan(math.radians(83.0))) < 1e-9
    section = _section()
    a = math.radians(section.base_angle)
    assert index == int((x * math.cos(a) + z * math.sin(a)) // section.spacing)
    assert abs(force["force"][0] - 1000.0) < 1e-9 and abs(force["force"][1]) < 1e-9


#: the batch results of the program of reference for the tutorial with bolts of 1000 kN/m: its step with two (0.708
#: published), each alone, and the one at 12 m inclined 15° and 45° (60 m long)
BOLTS_T3 = ((((12.0, 32.0, 0.0), (39.0, 40.0, 0.0)), 0.70775061319649), (((12.0, 32.0, 0.0),), 0.515410327542435),
            (((39.0, 40.0, 0.0),), 0.551675566141103), (((12.0, 60.0, 15.0),), 0.515242572331059),
            (((12.0, 60.0, 45.0),), 0.500451572691466))


def test_the_bolts_of_the_tutorial_on_slope_design_as_the_program_of_reference():
    """RF-1: to 1e-7 (the top of the block gave 1.0 to 5.9 % more: 0.74958 for the two bolts, on the unsafe side)."""

    for bolts, expected in BOLTS_T3:
        _close(_fs(support=_bolts(*(_bolt(*b) for b in bolts))), expected)


def test_a_point_load_on_an_exposed_joint_is_the_bolt_of_the_program_of_reference_on_its_line():
    """RF-2: a horizontal point load of 1000 kN on the exposed joint of the block where the reference applies its bolt
    at the same level (12 and 39 m: the same line and block) gives the factor of that bolt."""

    section = _section()
    for level, expected in ((12.0, 0.515410327542435), (39.0, 0.551675566141103)):
        load = PointLoad(*INTO, 1000.0, height_below_crest=93.0 - level)
        block, x, z = point_position(section, load)
        a = math.radians(section.base_angle)
        assert abs(x * math.cos(a) + z * math.sin(a) - block * section.spacing) < 1e-9  # on the joint
        _close(_fs(loads=Loads(point_loads=(load,))), expected)


# ------------------------------------------------------------ T4: the section 2D


def test_the_section_draws_each_force_at_its_point():
    """RF-3: the bolt on the face at its level, the point load on the outline of the blocks at its level."""

    project = default_project("metric_kpa").with_section("slope", SLOPE_T3).with_section("joints", JOINTS_T3)
    project = project.with_section("support", _bolts(_bolt(12.0, 32.0)))
    project = project.with_section("loads", Loads(point_loads=(PointLoad(0.0, 80.0, 800.0, height_below_crest=79.1),)))
    results = {key: r.data for key, r in compute(project).items()}
    drawn = section_2d(project, results["toppling"]["orientations"][0])
    toe = drawn.toe
    bolts = [f for f in drawn.forces if f.kind == "support"]
    loads = [f for f in drawn.forces if f.kind == "external"]
    assert len(bolts) == 1 and len(loads) == 1
    x, z = bolts[0].point[0] - toe[0], bolts[0].point[1] - toe[1]
    assert abs(z - 12.0) < 1e-9 and abs(x - 12.0 / math.tan(math.radians(83.0))) < 1e-9
    _, lx, lz = _section().outline_at_level(13.9)
    assert abs(loads[0].point[0] - toe[0] - lx) < 1e-9 and abs(loads[0].point[1] - toe[1] - lz) < 1e-9
