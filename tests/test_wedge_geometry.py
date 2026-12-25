# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 004, RF-2 to RF-4, RF-2b, RF-8: the tetrahedral wedge of a pair of joints.

Checked against an independent construction (rule 1): the tetrahedron of Hoek and Bray (1981,
appendix 2) by its four vertices, P = 0 on the slope face, the points C₁ and C₂ where the traces of
the joints on the face meet the crest, H above P, and the rear vertex R where the two joints meet the
upper face, solved as a 3×3 system; its volume |det(C₁, C₂, R)| / 6. A cut by a plane takes off the
tetrahedron of R and the three points where the plane meets RP, RC₁ and RC₂. Against the program of
reference: the default project (245.6 m³) and its tutorial 1 (volumes to 15 digits, from the results
of its batch calculation). Tolerance 1e-9 relative on the construction, the printed digits on the
references.
"""

from __future__ import annotations

import numpy as np
from ogr_coreblock.geometry import block

from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Slope, SlopeFace, TensionCrack, UpperFace
from ogr_suprablock.core.slope.section import with_group
from ogr_suprablock.core.wedge.geometry import WedgeShape, tetrahedral, upward

DEFAULT = ((45.0, 125.0), (70.0, 225.0), (30.0, 185.0), (60.0, 5.0))
#: tutorial 1 of the program of reference: slope 70/45 of 20 m, length 50 m, upper face 5/45
TUTORIAL_1 = Slope(face=SlopeFace(70.0, 45.0, 20.0, False, False, 50.0), upper_face=UpperFace(5.0, 45.0, True, 7.5))
TUTORIAL_1_JOINTS = ((70.0, 14.0), (65.0, 220.0), (74.0, 145.0), (45.0, 52.0))


def _wedge(slope, joints, first, second):
    return tetrahedral(slope, slope_geometry(slope), first, second, upward(*joints[first - 1]),
                       upward(*joints[second - 1]))


def _volume(shape: WedgeShape) -> float:
    result = block(shape.normals, shape.ds, shape.layout)
    assert result.valid[0]
    return float(result.volume[0])


def _unlimited(slope: Slope) -> Slope:
    return with_group(with_group(slope, "face", use_default_length=True), "upper_face", use_default_bench_width=True)


def _hand_tetrahedron(slope: Slope, j1, j2, height=None):
    """P, C₁, C₂, R of the maximum wedge by hand, and its volume."""

    geometry = slope_geometry(slope)
    face, upper = np.array(geometry.face_normal), np.array(geometry.upper_normal)
    n1, n2 = upward(*j1), upward(*j2)
    height = slope.face.height if height is None else height

    def top(n):
        trace = np.cross(face, n)
        trace = trace if trace[2] > 0 else -trace
        return trace * height / trace[2]

    c1, c2 = top(n1), top(n2)
    rear = np.linalg.solve(np.array([n1, n2, upper]), np.array([0.0, 0.0, upper @ c1]))
    return np.zeros(3), c1, c2, rear, abs(np.linalg.det(np.array([c1, c2, rear]))) / 6.0


def test_the_maximum_wedge_is_the_tetrahedron_of_hoek_and_bray():
    slope = _unlimited(Slope())
    shape = _wedge(slope, DEFAULT, 1, 2)
    *_, volume = _hand_tetrahedron(slope, DEFAULT[0], DEFAULT[1])
    assert abs(_volume(shape) - volume) <= 1e-9 * volume and abs(volume - 255.256) < 0.001
    assert shape.code == 0 and shape.scale == 1.0 and shape.governs == "" and shape.height == 15.0
    assert shape.roles == ("joint_1", "joint_2", "face", "upper_face") and not shape.crack


def test_the_bench_width_scales_the_default_wedge_to_the_value_of_the_reference():
    """Default project: bench width 7.5 m; the rear vertex of the maximum wedge is 7.597 m behind the
    crest, so the wedge is scaled by 7.5 / 7.597: 245.6 m³ in the program of reference."""

    shape = _wedge(Slope(), DEFAULT, 1, 2)
    assert shape.governs == "bench_width" and abs(shape.scale - 7.5 / 7.59699058) < 1e-8
    assert abs(_volume(shape) - 245.6) < 0.05 and abs(shape.height - 15.0 * shape.scale) < 1e-12


def test_the_length_scales_the_wedges_of_tutorial_1():
    """Tutorial 1, results of its batch calculation: J1 & J4 418.170372062323 m³ and J3 & J4
    438.396449929903 m³, wedge heights 9.3595 and 9.5398 m; J1 & J3 is not limited (191.878288357813,
    20 m)."""

    for (first, second), volume, height, governs in (((1, 3), 191.878288357813, 20.0, ""),
                                                      ((1, 4), 418.170372062323, 9.3595, "length"),
                                                      ((3, 4), 438.396449929903, 9.5398, "length")):
        shape = _wedge(TUTORIAL_1, TUTORIAL_1_JOINTS, first, second)
        assert abs(_volume(shape) - volume) <= 1e-9 * volume, (first, second, _volume(shape))
        assert abs(shape.height - height) < 5e-5 and shape.governs == governs, (first, second)


def test_the_wedge_is_the_bounded_block_of_any_code():
    """Tutorial 1, J3 & J4: the wedge lies under joint 3 and over joint 4 (code 10 = 2)."""

    assert _wedge(TUTORIAL_1, TUTORIAL_1_JOINTS, 3, 4).code == 2
    assert _wedge(TUTORIAL_1, TUTORIAL_1_JOINTS, 1, 3).code == 0


def test_a_wedge_already_smaller_than_its_limits_is_not_changed():
    slope = with_group(with_group(Slope(), "face", length=100.0), "upper_face", bench_width=100.0)
    shape = _wedge(slope, DEFAULT, 1, 2)
    assert shape.scale == 1.0 and shape.governs == "" and abs(_volume(shape) - 255.256) < 0.001


def test_the_pairs_that_form_no_wedge_say_why():
    reasons = {pair: _wedge(Slope(), DEFAULT, *pair) for pair in ((1, 3), (1, 4), (2, 3), (2, 4), (3, 4))}
    assert {pair: said.code for pair, said in reasons.items()} == {
        (1, 3): "wedge.no_daylight", (1, 4): "wedge.no_daylight", (2, 3): "wedge.no_daylight",
        (2, 4): "wedge.no_daylight", (3, 4): "wedge.no_height"}
    assert reasons[(1, 3)].english == ("Joints 1 and 3 form no wedge: their line of intersection does not "
                                       "daylight on the slope face")


def test_the_height_is_measured_on_joint_2_when_the_trace_of_joint_1_does_not_climb():
    """Joint 1 striking along the horizontal crest (dip direction 185°, as the face): its trace on the
    face never reaches the crest and the height is taken on joint 2; through P, joint 1 then leaves
    the block open along the crest, so no wedge daylights. With both traces horizontal there is no
    height at all."""

    slope = _unlimited(Slope())
    assert _wedge(slope, ((30.0, 185.0), (70.0, 225.0)), 1, 2).code == "wedge.no_daylight"
    assert _wedge(slope, ((30.0, 185.0), (60.0, 5.0)), 1, 2).code == "wedge.no_height"


def test_the_wedge_is_centred_on_the_origin_along_the_crest():
    slope = with_group(Slope(), "face", height=15.0)
    slope = Slope(origin=(100.0, -50.0, 20.0), face=slope.face, upper_face=slope.upper_face)
    shape = _wedge(slope, DEFAULT, 1, 2)
    geometry = slope_geometry(slope)
    result = block(shape.normals, shape.ds, shape.layout)
    points = result.vertices[0].reshape(-1, 3)
    points = points[np.isfinite(points).all(axis=1)]
    along = (points - np.array(slope.origin)) @ np.array(geometry.crest)
    assert abs(along.max() + along.min()) < 1e-9
    assert abs(points[:, 2].max() - 20.0) < 1e-9  # its crest on the crest of the slope
    assert abs(_volume(shape) - 245.604) < 0.001


def test_an_overhanging_face_forms_its_wedge():
    """Slope face 80/005 overhanging (it looks to 185°) and horizontal upper face: the wedge is the
    tetrahedron by hand."""

    slope = _unlimited(with_group(Slope(), "face", dip=80.0, dip_direction=5.0, overhanging=True))
    shape = _wedge(slope, DEFAULT, 1, 2)
    *_, volume = _hand_tetrahedron(slope, DEFAULT[0], DEFAULT[1])
    assert isinstance(shape, WedgeShape) and abs(_volume(shape) - volume) <= 1e-9 * volume


def _crack(distance, dip=70.0, dip_direction=165.0, minimum=None):
    crack = TensionCrack(True, dip, dip_direction, distance, minimum is not None, minimum or 0.01)
    return Slope(tension_crack=crack)


def _cut_volume(slope: Slope, j1, j2, scale, distance, crack):
    """The volume the crack takes from the scaled wedge: the tetrahedron of R and the points where the
    crack meets RP, RC₁ and RC₂."""

    p, c1, c2, rear, _ = _hand_tetrahedron(slope, j1, j2)
    p, c2, rear = c1 + scale * (p - c1), c1 + scale * (c2 - c1), c1 + scale * (rear - c1)
    normal = upward(*crack)
    trace = (rear - c1) / np.linalg.norm(rear - c1)
    point = c1 + distance * trace

    def meet(a, b):
        t = normal @ (point - a) / (normal @ (b - a))
        return a + t * (b - a)

    x1, x2, x3 = meet(rear, p), meet(rear, c1), meet(rear, c2)
    return abs(np.linalg.det(np.array([x1 - rear, x2 - rear, x3 - rear]))) / 6.0


def test_the_tension_crack_cuts_the_rear_of_the_wedge_before_the_bench_width():
    """What the crack at 3 m leaves is inside the bench width, which does not scale it (review R02-29, RF-1)."""

    slope = _crack(3.0)
    shape = _wedge(slope, DEFAULT, 1, 2)
    plain = _wedge(with_group(Slope(), "upper_face", use_default_bench_width=True), DEFAULT, 1, 2)
    cut = _cut_volume(Slope(), DEFAULT[0], DEFAULT[1], plain.scale, 3.0, (70.0, 165.0))
    assert shape.crack and shape.roles[-1] == "tension_crack" and shape.scale == plain.scale
    assert abs(_volume(shape) - (_volume(plain) - cut)) <= 1e-9 * _volume(plain)


def test_a_crack_that_does_not_cut_the_wedge_leaves_it_whole_with_or_without_a_minimum_area():
    """The trace of joint 1 on the upper face of the default wedge is about 8.4 m: a crack 20 m back
    does not cut it, and the wedge is the one without crack (review R01-34, RF-1; until then, no block)."""

    for slope in (_crack(20.0), _crack(20.0, minimum=0.01)):
        shape = _wedge(slope, DEFAULT, 1, 2)
        assert not shape.crack and shape.crack_outside and abs(_volume(shape) - 245.604) < 0.001


def test_a_crack_of_less_area_than_the_minimum_is_ignored():
    shape = _wedge(_crack(3.0, minimum=1000.0), DEFAULT, 1, 2)
    assert not shape.crack and abs(_volume(shape) - 245.604) < 0.001
    assert _wedge(_crack(3.0, minimum=0.01), DEFAULT, 1, 2).crack


def test_a_crack_beyond_the_wedge_the_bench_width_leaves_cuts_the_maximum_wedge_which_is_reduced_with_it():
    """A crack 8.45 m back cuts the maximum wedge (its trace is about 8.6 m), though not the one the bench width of 7.5 m
    leaves: the wedge it cuts is reduced with it, by similarity (review R02-29, decision of 2026-12-25; from R01-34 to
    then, the wedge without crack)."""

    p, c1, c2, rear, _ = _hand_tetrahedron(Slope(), DEFAULT[0], DEFAULT[1])
    full = np.linalg.norm(rear - c1)
    scaled = full * _wedge(Slope(), DEFAULT, 1, 2).scale
    distance = 0.5 * (full + scaled)
    unlimited = with_group(_crack(distance), "upper_face", use_default_bench_width=True)
    whole = _wedge(unlimited, DEFAULT, 1, 2)
    shape = _wedge(_crack(distance), DEFAULT, 1, 2)
    assert whole.crack and shape.crack and not shape.crack_outside and shape.governs == "bench_width"
    assert shape.scale < 1.0 and abs(_volume(shape) - _volume(whole) * shape.scale ** 3) <= 1e-9 * _volume(whole)
