# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 005, RF-2 to RF-6: the planar block of a joint on the slope.

The numbers are external (rule 1): the closed section of Hoek and Bray (1981, ch. 7) and the batch
results of the program of reference (its tutorials 1 and 5, 15 digits), whose name is not written
(rule 9).
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
from ogr_coreblock.geometry import block

from ogr_suprablock.core.messages import Said
from ogr_suprablock.core.planar.geometry import CRACK, FACE, JOINT, UPPER, planar_blocks, prepared, projected_joint
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Slope, SlopeFace, TensionCrack, UpperFace

#: tutorial 1 of the program of reference: slope 70/45 of 20 m and 50 m long, upper face 5/45, bench automatic
TUTORIAL_1 = Slope(face=SlopeFace(70.0, 45.0, 20.0, False, False, 50.0), upper_face=UpperFace(5.0, 45.0, True, 7.5))
#: the default project without its bench width
NO_BENCH = replace(Slope(), upper_face=replace(Slope().upper_face, use_default_bench_width=True))


def _cot(degrees):
    return 1.0 / math.tan(math.radians(degrees))


def _section(height, face, plane):
    """The area of the classic section with a horizontal upper face (Hoek and Bray 1981, ch. 7): ½ H² (cot ψp
    − cot ψf)."""

    return 0.5 * height ** 2 * (_cot(plane) - _cot(face))


def _shape(slope, dip, dip_direction, orientation="true_dip"):
    [shape] = planar_blocks(slope, slope_geometry(slope), [(1, dip, dip_direction)], orientation)
    return shape


def _measures(shape):
    result = block(shape.normals[None], shape.ds[None], shape.layout)
    assert result.valid[0]
    points = result.vertices[0].reshape(-1, 3)
    return result, points[np.isfinite(points).all(axis=1)]


def _close(value, expected, relative=1e-9):
    assert abs(value - expected) <= relative * max(abs(expected), 1.0), (value, expected)


def test_the_maximum_block_is_the_section_of_hoek_and_bray_along_the_length():
    """The default project without bench width: joint 3 (30/185) through the toe, 25 m long."""

    shape = _shape(NO_BENCH, 30.0, 185.0)
    result, points = _measures(shape)
    _close(float(result.volume[0]), _section(15.0, 65.0, 30.0) * 25.0)
    _close(shape.height, 15.0)
    _close(shape.maximum_height, 15.0)
    assert shape.scaled_by == "" and not shape.crack and shape.length == 25.0
    _close(float(points[:, 2].min()), -15.0)
    _close(shape.plane_angle, 30.0)


def test_with_true_dip_the_joint_goes_through_the_toe_where_it_is_lowest():
    """Tutorial 1, joint 4 (45/52): its trace on the face is inclined, and the block reaches the height of
    the slope at one end of its length only. Batch results of the reference: V 4091.79462268172 m³, areas of
    the slope face 810.377147183514 and of the upper face 539.484026122292 m², backbreak 14.1149651387813
    m, failure plane length (the largest distance between two of its points) 56.046558951813 m, failure
    plane angle 44.7856651603385°."""

    shape = _shape(TUTORIAL_1, 45.0, 52.0)
    result, points = _measures(shape)
    roles = shape.roles
    _close(float(result.volume[0]), 4091.79462268172)
    _close(float(result.face_area[0, roles.index(FACE)]), 810.377147183514)
    _close(float(result.face_area[0, roles.index(UPPER)]), 539.484026122292)
    _close(float(result.persistence[0, roles.index(JOINT)]), 56.046558951813)
    geometry = slope_geometry(TUTORIAL_1)
    _close(float(np.max(points @ np.array(geometry.back_vector))), 14.1149651387813)
    _close(shape.height, 20.0)
    _close(shape.plane_angle, 44.7856651603385)
    _close(float(points[:, 2].min()), -20.0)


def test_a_joint_that_forms_no_planar_block_says_why():
    """RF-2: steeper than the face, or as steep as it (it does not daylight); as flat as the upper face or
    flatter (it does not meet it behind the crest)."""

    geometry = slope_geometry(Slope())
    shapes = planar_blocks(Slope(), geometry, [(1, 70.0, 185.0), (2, 65.0, 185.0), (3, 0.0, 185.0),
                                               (4, 30.0, 185.0)], "true_dip")
    assert [s.code for s in shapes[:3]] == ["planar.no_daylight", "planar.no_daylight", "planar.no_upper_face"]
    assert all(isinstance(s, Said) for s in shapes[:3]) and not isinstance(shapes[3], Said)
    assert shapes[0].fields["joint"] == 1 and shapes[2].fields["joint"] == 3
    rising = replace(Slope(), upper_face=UpperFace(10.0, 185.0, True, 7.5))  # rises behind the crest at 10°
    assert planar_blocks(rising, slope_geometry(rising), [(1, 8.0, 185.0)], "true_dip")[0].code == \
        "planar.no_upper_face"


def test_with_an_automatic_length_the_block_is_25_m_long():
    """Review R01-25, RF-2 (it changes decision 3 of the spec, which was 1 m): 25 m along the crest, the length the
    program of reference takes, whatever the length written, whether the joint is parallel to the crest or not."""

    slope = replace(NO_BENCH, face=replace(NO_BENCH.face, use_default_length=True, length=3.0))
    shape = _shape(slope, 30.0, 185.0)
    result, _ = _measures(shape)
    _close(float(result.volume[0]), _section(15.0, 65.0, 30.0) * 25.0)
    assert shape.length == 25.0
    inclined = _shape(replace(TUTORIAL_1, face=replace(TUTORIAL_1.face, use_default_length=True)), 45.0, 52.0)
    given = _shape(replace(TUTORIAL_1, face=replace(TUTORIAL_1.face, use_default_length=False, length=25.0)), 45.0,
                   52.0)
    _close(float(_measures(inclined)[0].volume[0]), float(_measures(given)[0].volume[0]))


def test_an_overhanging_face_forms_its_planar_block():
    """Face 65/185 overhanging (it faces 5°, at 115° in section), joint 30/5 through the toe, behind and
    under the crest: ½ H² (cot ψp + cot(180° − ψf)) along the 25 m."""

    slope = replace(NO_BENCH, face=replace(NO_BENCH.face, overhanging=True), upper_face=UpperFace(0.0, 5.0, True, 7.5))
    shape = _shape(slope, 30.0, 5.0)
    result, _ = _measures(shape)
    _close(float(result.volume[0]), 0.5 * 225.0 * (_cot(30.0) + _cot(65.0)) * 25.0)
    assert _shape(slope, 80.0, 5.0).__class__ is not Said  # every joint dipping outwards daylights


def test_a_slope_that_is_no_slope_forms_no_planar_block():
    """Spec 002, RF-17: faces that make no slope give every joint that reason."""

    slope = replace(Slope(), upper_face=UpperFace(65.0, 185.0, True, 7.5))  # parallel to the face
    geometry = slope_geometry(slope)
    assert geometry.problems
    [shape] = planar_blocks(slope, geometry, [(3, 30.0, 185.0)], "true_dip")
    assert shape.code == "slope.no_crest"


# ------------------------------------------------------------ the bench width and the crack (RF-3b, RF-4)


def test_the_bench_width_moves_the_joint_and_keeps_the_length():
    """The default project (its table: 555.5 m³, height 5.93 m): the backbreak of 18.986 m passes the bench
    width of 7.5 m; the joint moves parallel to itself until it is 7.5 m, a homothety of the section, and the
    25 m stay (decision 2 of the spec)."""

    shape = _shape(Slope(), 30.0, 185.0)
    result, points = _measures(shape)
    scale = 7.5 / (15.0 * (_cot(30.0) - _cot(65.0)))
    _close(shape.height, 15.0 * scale)
    _close(float(result.volume[0]), _section(15.0, 65.0, 30.0) * scale ** 2 * 25.0)
    assert abs(float(result.volume[0]) - 555.5) < 0.05 and abs(shape.height - 5.93) < 0.005
    assert shape.scaled_by == "bench_width" and abs(shape.scale - scale) < 1e-9 and shape.maximum_height == 15.0
    _close(float(np.max(points @ np.array(slope_geometry(Slope()).back_vector))), 7.5)
    wide = replace(Slope(), upper_face=replace(Slope().upper_face, bench_width=30.0))
    assert _shape(wide, 30.0, 185.0).scaled_by == "" and _shape(wide, 30.0, 185.0).height == 15.0


#: tutorial 5 of the program of reference, batch results, rows 1–3 (slope facing 45°, 20 m high and 50 m
#: long, bench width 10 m): the dip of the upper face (its angle in section), the joint (the sliding
#: direction), and V, height, areas of the face and the upper face and failure plane length. The dip of the
#: face of each sample is not printed: it is the one that gives the height (to 1e-14), and the other four
#: columns are checked with it.
TUTORIAL_5 = (
    (73.53248695333713, 4.49071653442371, (45.3199641642396, 55.214329667078),
     (1080.77681027912, 12.9872429707335, 345.97559568071, 256.255768584109, 51.8225857542709)),
    (71.26154362620943, 6.34578934822838, (47.2576176479019, 53.7675288187588),
     (1397.34554134073, 15.0377567076627, 452.311620241761, 286.59687563115, 52.6593106275399)),
    (64.84148686178165, 4.78449526554801, (43.0537058062611, 55.3512650261436),
     (1171.11850601265, 14.6984615071016, 404.041884420486, 249.680070605138, 52.3446445287146)),
)


def test_with_an_inclined_trace_the_bench_width_moves_the_joint_too():
    for face_dip, upper_dip, (dip, direction), expected in TUTORIAL_5:
        slope = Slope(face=SlopeFace(face_dip, 45.0, 20.0, False, False, 50.0),
                      upper_face=UpperFace(upper_dip, 45.0, False, 10.0))
        shape = _shape(slope, dip, direction)
        result, _ = _measures(shape)
        volume, height, face, upper, length = expected
        _close(shape.height, height, 1e-6)
        _close(float(result.volume[0]), volume, 1e-6)
        _close(float(result.face_area[0, shape.index(FACE)]), face, 1e-6)
        _close(float(result.face_area[0, shape.index(UPPER)]), upper, 1e-6)
        _close(float(result.persistence[0, shape.index(JOINT)]), length, 1e-6)
        assert shape.scaled_by == "bench_width"


def _with_crack(slope, dip, direction, distance, minimum=None):
    crack = TensionCrack(True, dip, direction, distance, minimum is not None, minimum or 0.01)
    return replace(slope, tension_crack=crack)


#: per metre: 1 m of slope given (the automatic length is 25 m since review R01-25)
SAU_MAU_PING = Slope(face=SlopeFace(50.0, 180.0, 60.0, False, False, 1.0), upper_face=UpperFace(0.0, 180.0, True, 7.5))


def test_the_crack_is_at_its_horizontal_distance_from_the_crest():
    """Sau Mau Ping (Hoek 2007, ch. 7, as the verification manual of planar sliding computes it), per metre:
    without crack W 28.6278 MN (at 0.027 MN/m³) and A 104.6068 m²; with the vertical crack
    15.3357 m behind the crest, W 24.8439 MN and A 80.1826 m² (4 decimals)."""

    plain = _shape(SAU_MAU_PING, 35.0, 180.0)
    result, _ = _measures(plain)
    assert abs(0.027 * float(result.volume[0]) - 28.6278) < 5e-5 and not plain.crack
    assert abs(float(result.face_area[0, plain.index(JOINT)]) - 104.6068) < 5e-5
    cut = _shape(_with_crack(SAU_MAU_PING, 90.0, 180.0, 15.3357), 35.0, 180.0)
    result, _ = _measures(cut)
    assert cut.crack and cut.roles[-1] == CRACK and abs(cut.crack_angle - 90.0) < 1e-9
    assert abs(0.027 * float(result.volume[0]) - 24.8439) < 5e-5
    # the manual computes A = (H − z) / sin ψp with z rounded to 14.0092 m: ±5e-5 m in z is ±8.7e-5 m² in A
    assert abs(float(result.face_area[0, cut.index(JOINT)]) - 80.1826) < 1e-4
    _close(cut.height, 60.0)


def test_a_crack_that_does_not_go_through_the_block_leaves_it_whole():
    """RF-4, as review R01-34 (RF-1) changes it: a crack through the crest flatter than the face (it goes through the
    air) and one beyond the outcrop of the joint before the bench width moves it (18.986 m; review R02-29) miss the
    block, which is the one without crack (until R01-34, no block: «the tension crack does not cut the block»)."""

    plain = _shape(Slope(), 30.0, 185.0)
    for slope in (_with_crack(Slope(), 50.0, 185.0, 0.0), _with_crack(Slope(), 90.0, 185.0, 19.0)):
        shape = _shape(slope, 30.0, 185.0)
        assert not shape.crack and shape.crack_outside and shape.roles == plain.roles
        assert np.array_equal(shape.normals, plain.normals) and np.array_equal(shape.ds, plain.ds)


def test_a_crack_of_less_area_than_the_minimum_is_ignored():
    """The vertical crack 0.1 m before the rear of the default block without bench width (18.986 m) is 0.1 tan 30°
    high and 25 m long: 1.443 m². With a minimum of 2 m² the block is the one without crack; with 1 m², it is cut.
    With the bench width of 7.5 m the crack cuts the block before it (review R02-29): the one ignored is 555.5 m³."""

    rear = float(np.max(_measures(_shape(NO_BENCH, 30.0, 185.0))[1] @ np.array(slope_geometry(Slope()).back_vector)))
    ignored = _shape(_with_crack(NO_BENCH, 90.0, 185.0, rear - 0.1, minimum=2.0), 30.0, 185.0)
    assert not ignored.crack and np.array_equal(ignored.ds, _shape(NO_BENCH, 30.0, 185.0).ds)
    limited = _shape(_with_crack(Slope(), 90.0, 185.0, 7.4, minimum=1000.0), 30.0, 185.0)
    assert not limited.crack and abs(float(_measures(limited)[0].volume[0]) - 555.5) < 0.05
    cut = _shape(_with_crack(NO_BENCH, 90.0, 185.0, rear - 0.1, minimum=1.0), 30.0, 185.0)
    result, _ = _measures(cut)
    assert cut.crack
    _close(float(result.face_area[0, cut.index(CRACK)]), 0.1 * math.tan(math.radians(30.0)) * 25.0)


def test_a_crack_leaning_into_the_rock_from_the_crest_is_admitted():
    """Lakhwar (Sharma et al. 1993): slope 58°, plane 53°, crack of 134° (46° dipping into the rock) at the
    crest; the crest stays on the crack and the rear vertex is cut away."""

    slope = Slope(face=SlopeFace(58.0, 180.0, 20.0, False, True, 25.0), upper_face=UpperFace(0.0, 180.0, True, 7.5))
    shape = _shape(_with_crack(slope, 46.0, 0.0, 0.0), 53.0, 180.0)
    assert shape.crack and abs(shape.crack_angle - 134.0) < 1e-9
    result, _ = _measures(shape)
    assert float(result.face_area[0, shape.index(UPPER)]) < 1e-9  # the upper face is no face of the block


# ------------------------------------------------------------ the apparent dip (RF-6)


def _apparent(dip, direction, towards):
    return math.degrees(math.atan(math.tan(math.radians(dip)) * math.cos(math.radians(direction - towards))))


def test_with_apparent_dip_the_planes_are_projected_on_the_direction_of_the_face():
    """Each plane becomes the one of its apparent dip in the dip direction of the face, tan ψ = tan δ cos(α − β)
    (Hoek and Bray 1981, ch. 3), dipping to the opposite direction when ψ is negative; the face stays."""

    slope = _with_crack(replace(TUTORIAL_1, upper_face=UpperFace(5.0, 52.0, True, 7.5)), 46.0, 225.0, 3.0)
    projected = prepared(slope, "apparent_dip")
    assert projected.face == slope.face
    _close(projected.upper_face.dip, _apparent(5.0, 52.0, 45.0))
    assert projected.upper_face.dip_direction == 45.0
    assert abs(projected.tension_crack.dip - 46.0) < 1e-9 and projected.tension_crack.dip_direction == 225.0
    dip, direction = projected_joint(slope, 45.0, 52.0, "apparent_dip")
    _close(dip, 44.7856651603385)
    assert direction == 45.0
    assert prepared(slope, "true_dip") is slope and projected_joint(slope, 45.0, 52.0, "true_dip") == (45.0, 52.0)


def test_a_joint_parallel_to_the_face_gives_the_same_block_with_true_and_apparent_dip():
    true = _measures(_shape(Slope(), 30.0, 185.0))[0]
    apparent = _measures(_shape(Slope(), 30.0, 185.0, "apparent_dip"))[0]
    _close(float(apparent.volume[0]), float(true.volume[0]), 1e-12)


def test_with_apparent_dip_tutorial_1_is_the_classic_section_extruded():
    """Tutorial 1, joint 45/52, apparent dip ψp = 44.7857° in the direction 45° of the face: the section of the
    planar theory of the program of reference (its equations 1 to 9: the plane from the toe meets the upper
    face of 5° at L = H (1 − cot ψf tan ψs) / (sin ψp − cos ψp tan ψs)) times the 50 m."""

    shape = _shape(TUTORIAL_1, 45.0, 52.0, "apparent_dip")
    psi_p, psi_f, psi_s, height = math.radians(44.7856651603385), math.radians(70.0), math.radians(5.0), 20.0
    length = height * (1.0 - math.tan(psi_s) / math.tan(psi_f)) / (math.sin(psi_p) - math.cos(psi_p) * math.tan(psi_s))
    crest = (height / math.tan(psi_f), height)
    rear = (length * math.cos(psi_p), length * math.sin(psi_p))
    area = 0.5 * abs(crest[0] * rear[1] - crest[1] * rear[0])
    result, _ = _measures(shape)
    _close(float(result.volume[0]), area * 50.0)
    _close(float(result.face_area[0, shape.index(JOINT)]), length * 50.0)
    _close(shape.plane_angle, 44.7856651603385)
    _close(shape.height, 20.0)


def test_a_crack_cuts_a_block_whose_joint_reaches_the_crest_inside_the_length():
    """With the true dip, joint 20/166 on the default slope (19° from the face): its trace on the upper face
    reaches the crest inside the 25 m, where the block ends in a point of the crest; that point stays in front
    of a crack 2 m behind the crest, which cuts the rest (RF-4)."""

    plain = _shape(Slope(), 20.0, 166.0)
    result, points = _measures(plain)
    assert float(np.min(points @ np.array(slope_geometry(Slope()).back_vector))) < 1e-9  # it reaches the crest
    cut = _shape(_with_crack(Slope(), 80.0, 185.0, 2.0), 20.0, 166.0)
    assert not isinstance(cut, Said) and cut.crack
    # the bench width measures what the crack leaves (review R02-29): less than the block without bench width
    whole, _ = _measures(_shape(NO_BENCH, 20.0, 166.0))
    assert 0.0 < float(_measures(cut)[0].volume[0]) < float(whole.volume[0])
