# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 002, RF-3, RF-5 to RF-8, RF-12, RF-17, RF-17b: the geometry the data of the slope make.

Checked against hand calculation with published formulas (rule 1; spec 002, «Validación numérica»):
the strike of a plane is its dip direction − 90° and the apparent dip is tan ψ = tan δ cos(α − β)
(Hoek and Bray 1981, ch. 3); the line of intersection of two planes by the trend and plunge
equations of Hoek and Bray (1981, appendix 2), which do not use the cross product the code uses.
Tolerance 1e-6 relative (1e-9 absolute on what is zero)."""

from __future__ import annotations

import math
import random

import numpy as np

from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Slope
from ogr_suprablock.core.slope.section import with_group

TOL = 1e-6


def _close(a, b, what=""):
    a, b = np.asarray(a, float), np.asarray(b, float)
    assert np.allclose(a, b, rtol=TOL, atol=1e-9), (what, a.tolist(), b.tolist())


def _horizontal(azimuth: float, distance: float) -> np.ndarray:
    """A horizontal displacement of ``distance`` towards ``azimuth`` (x East, y North)."""

    a = math.radians(azimuth)
    return np.array([distance * math.sin(a), distance * math.cos(a), 0.0])


def _intersection_hoek_bray(dip_a, dd_a, dip_b, dd_b):
    """Trend and plunge of the line of intersection of two planes (Hoek and Bray 1981, app. 2):
    tan α_i = (tan ψa cos αa − tan ψb cos αb) / (tan ψb sin αb − tan ψa sin αa),
    tan ψ_i = tan ψa cos(αa − α_i), with α_i turned by 180° when the plunge comes out negative."""

    ta, tb = math.tan(math.radians(dip_a)), math.tan(math.radians(dip_b))
    aa, ab = math.radians(dd_a), math.radians(dd_b)
    trend = math.atan((ta * math.cos(aa) - tb * math.cos(ab)) / (tb * math.sin(ab) - ta * math.sin(aa)))
    plunge = math.atan(ta * math.cos(aa - trend))
    if plunge < 0:
        trend, plunge = trend + math.pi, -plunge
    return math.degrees(trend) % 360.0, math.degrees(plunge)


# ------------------------------------------------------------ T3: the geometry (RF-3, RF-5 to RF-8, RF-12)


def test_a_the_default_project():
    g = slope_geometry(Slope())
    assert g.problems == ()
    _close([g.crest_trend, g.crest_plunge], [95.0, 0.0], "crest")
    _close(g.crest, _horizontal(95.0, 1.0), "crest to the right of who looks at the face")
    _close(g.facing, 185.0, "facing")
    _close([g.face_angle, g.upper_angle], [65.0, 0.0], "angles in section")
    _close(g.base_elevation, -15.0)
    _close(g.toe, _horizontal(185.0, 15.0 / math.tan(math.radians(65.0))) + [0, 0, -15.0], "toe")
    _close(np.linalg.norm(np.array(g.toe)[:2]), 6.994614872324979, "toe, horizontal")
    _close(g.bench_point, _horizontal(5.0, 7.5), "bench point")
    _close(g.crest_ends, [_horizontal(95.0, -12.5), _horizontal(95.0, 12.5)], "ends of the crest")
    assert (g.length_limit, g.bench_limit) == (25.0, 7.5)


def test_b_the_bench_width_is_horizontal_on_an_inclined_upper_face():
    g = slope_geometry(with_group(Slope(), "upper_face", dip=15.0))
    _close(g.upper_angle, 15.0)
    point = np.array(g.bench_point)
    _close(point[:2], _horizontal(5.0, 7.5)[:2], "7.5 m in plan, perpendicular to the crest")
    _close(point[2], 7.5 * math.tan(math.radians(15.0)), "it rises 7.5 tan 15°")
    _close(point[2], 2.0096189432334194)
    _close(np.linalg.norm(point), 7.5 / math.cos(math.radians(15.0)), "on the upper face")
    _close(np.linalg.norm(point), 7.764571353075622)


def test_c_another_dip_direction_of_the_upper_face_inclines_the_crest():
    slope = with_group(Slope(), "upper_face", dip=10.0, dip_direction=215.0)
    g = slope_geometry(slope)
    assert g.problems == ()
    trend, plunge = _intersection_hoek_bray(65.0, 185.0, 10.0, 215.0)
    _close([g.crest_trend, g.crest_plunge], [trend, plunge], "crest by Hoek and Bray")
    assert plunge > 1.0  # the crest is not horizontal
    point = np.array(g.bench_point)
    crest_plan = np.array(g.crest)[:2] / np.linalg.norm(np.array(g.crest)[:2])
    _close(point[:2] @ crest_plan, 0.0, "the bench is measured perpendicular to the crest in plan")
    _close(np.linalg.norm(point[:2]), 7.5, "and in horizontal")
    normal_up = np.array([math.sin(math.radians(10)) * math.sin(math.radians(215)),
                          math.sin(math.radians(10)) * math.cos(math.radians(215)), math.cos(math.radians(10))])
    _close(point @ normal_up, 0.0, "the bench point is on the upper face")
    _close(g.bench_plane[0], np.append(-np.array(_horizontal(g.facing, 1.0))[:2], 0.0), "bench plane, vertical")


def test_d_an_overhanging_slope():
    slope = with_group(Slope(), "face", dip=70.0, dip_direction=5.0, overhanging=True)
    g = slope_geometry(slope)
    assert g.problems == ()
    _close(g.facing, 185.0)
    _close(g.face_angle, 110.0)
    _close(g.toe, _horizontal(5.0, 15.0 / math.tan(math.radians(70.0))) + [0, 0, -15.0], "toe behind the crest")
    _close(np.linalg.norm(np.array(g.toe)[:2]), 5.459554380815698)


def test_a_vertical_slope_has_its_toe_under_the_crest():
    g = slope_geometry(with_group(Slope(), "face", dip=90.0))
    assert g.problems == ()
    _close(g.face_angle, 90.0)
    _close(g.toe, [0.0, 0.0, -15.0])


def test_the_origin_moves_the_whole_slope():
    moved = slope_geometry(Slope(origin=(10.0, -20.0, 100.0)))
    here = slope_geometry(Slope())
    shift = np.array([10.0, -20.0, 100.0])
    _close(moved.toe, np.array(here.toe) + shift)
    _close(moved.bench_point, np.array(here.bench_point) + shift)
    _close(moved.base_elevation, 85.0)
    _close(moved.crest_ends, np.array(here.crest_ends) + shift)


def test_automatic_length_and_bench_width_give_no_limit():
    slope = with_group(with_group(Slope(), "face", use_default_length=True), "upper_face",
                       use_default_bench_width=True)
    g = slope_geometry(slope)
    assert g.length_limit is None and g.crest_ends is None
    assert g.bench_limit is None and g.bench_point is None and g.bench_plane is None
    assert set(g.half_spaces) == {"face", "upper_face", "base"}
    assert set(slope_geometry(Slope()).half_spaces) == {"face", "upper_face", "base", "bench"}


def test_the_half_spaces_hold_the_rock_under_the_crest():
    g = slope_geometry(Slope())
    inside = np.array(_horizontal(5.0, 3.0)) + [0, 0, -5.0]  # behind the crest, 5 m down
    outside = np.array(_horizontal(185.0, 3.0)) + [0, 0, -1.0]  # in front of the face
    for name, (normal, d) in g.half_spaces.items():
        assert np.dot(normal, inside) <= d + 1e-9, name
    assert any(np.dot(normal, outside) > d for normal, d in g.half_spaces.values())


# ------------------------------------------------------------ T4: problems (RF-17, RF-17b)


def test_parallel_or_coincident_faces_have_no_crest():
    for face, upper in (((40.0, 120.0), (40.0, 120.0)), ((0.0, 185.0), (0.0, 10.0))):
        slope = with_group(with_group(Slope(), "face", dip=face[0], dip_direction=face[1]), "upper_face",
                           dip=upper[0], dip_direction=upper[1])
        g = slope_geometry(slope)
        assert [p.code for p in g.problems] == ["slope.no_crest"], (face, upper)
        assert g.crest is None and g.toe is None


def test_an_upper_face_steeper_than_the_face_is_no_slope_with_or_without_overhang():
    for overhanging in (False, True):
        slope = with_group(with_group(Slope(), "upper_face", dip=70.0), "face", overhanging=overhanging)
        g = slope_geometry(slope)
        assert [p.code for p in g.problems] == ["slope.not_a_slope"]
        assert "rises from the crest" in g.problems[0].english


def test_the_overhang_never_changes_whether_the_faces_form_a_slope_only_where_it_looks():
    # spec 002, decision 18
    rng = random.Random(2026)
    for _ in range(2000):
        face = (rng.uniform(0, 90), rng.uniform(0, 360))
        upper = (rng.uniform(0, 90), rng.uniform(0, 360))
        slope = with_group(with_group(Slope(), "face", dip=face[0], dip_direction=face[1]), "upper_face",
                           dip=upper[0], dip_direction=upper[1])
        plain = slope_geometry(slope)
        over = slope_geometry(with_group(slope, "face", overhanging=True))
        assert [p.code for p in plain.problems] == [p.code for p in over.problems], (face, upper)
        if not plain.problems:
            turned = (over.facing - plain.facing) % 360.0
            assert abs(turned - 180.0) < 1e-6, (face, upper, plain.facing, over.facing)
    default = slope_geometry(Slope())
    flipped = slope_geometry(with_group(Slope(), "face", overhanging=True))
    _close([default.facing, default.face_angle], [185.0, 65.0])
    _close([flipped.facing, flipped.face_angle], [5.0, 115.0])


def test_the_default_project_has_no_problem_and_a_horizontal_face_is_no_slope():
    assert slope_geometry(Slope()).problems == ()
    g = slope_geometry(with_group(with_group(Slope(), "face", dip=0.0), "upper_face", dip=10.0))
    assert [p.code for p in g.problems] == ["slope.not_a_slope"]


# ------------------------------------------------------------ T11: rule 7, every box moves a number


def test_every_box_and_the_origin_move_a_number():
    from _fakes import analyses

    from ogr_suprablock.core.project.fingerprint import model_fingerprint
    from ogr_suprablock.core.project.model import default_project

    here = slope_geometry(Slope())
    over = slope_geometry(with_group(Slope(), "face", overhanging=True))
    assert (over.facing, over.toe) != (here.facing, here.toe), "overhanging: where the rock is"
    assert slope_geometry(with_group(Slope(), "face", use_default_length=True)).length_limit is None
    assert slope_geometry(with_group(Slope(), "upper_face", use_default_bench_width=True)).bench_limit is None
    assert slope_geometry(Slope(origin=(0.0, 0.0, 5.0))).toe != here.toe, "the origin"
    with analyses():
        project = default_project("metric_kpa")
        crack = with_group(project.section("slope"), "tension_crack", exists=True)
        prints = {model_fingerprint(project.with_section("slope", s)) for s in (
            project.section("slope"), crack, with_group(crack, "tension_crack", use_minimum_area=True))}
        assert len(prints) == 3, "the crack and its minimum area reach the failures (specs 004 and 005)"
