# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 013, RF-1 to RF-7, RF-17: the persistence of the joints in the geometry of the wedge and of the planar block,
in the calculation and among the random variables.

The closed forms (NFR e): the wedge (the planar block, in section) whose joints meet higher on the face is the maximum
one reduced about the crest, so its joint lengths scale with the ratio and its volume with the cube (the square of
its section for the planar block): with small spacing the ratio is min(1, P₁/J₁, P₂/J₂); with large spacing it is the
position, and the block is not formed when it passes the bench width or a joint is too short.
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import test_toppling_analysis as toppling_cases

from ogr_suprablock.core.bench.model import LARGE, SMALL, TRACE_LENGTH, Bench, Design, JointLength, Persistence
from ogr_suprablock.core.bench.persistence import JointLimit, limit_of, polygon_area
from ogr_suprablock.core.planar.analysis import options_of as planar_options
from ogr_suprablock.core.planar.analysis import planar_results
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.variables import random_variables, sample_project
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import Slope, SlopeFace, TensionCrack, UpperFace
from ogr_suprablock.core.wedge.analysis import options_of as wedge_options
from ogr_suprablock.core.wedge.analysis import wedge_results


def _close(value, expected, relative=1e-9):
    assert abs(value - expected) <= relative * max(abs(expected), 1.0), (value, expected)


def _wedges(limit=None, project=None):
    project = project or default_project("metric_kpa")
    options = replace(wedge_options(project.section("settings")), persistence=limit)
    return wedge_results(project.section("slope"), project.section("joints"), options)


def _the_wedge(limit=None, project=None):
    data = _wedges(limit, project)
    [wedge] = data["wedges"]
    return wedge, data


# ------------------------------------------------------------ T2: the wedge (RF-2, RF-4, RF-5)


def test_small_spacing_reduces_the_wedge_until_its_joint_fits():
    """The default slope's wedge (joints 1 and 2, already reduced by the bench width): with P₁ = 5 m, ratio × 5/J₁, the
    persistence of both faces 5 m (its line of intersection is the longest dimension of both) and the volume × the
    cube of the reduction."""

    wedge, _ = _the_wedge()
    j1 = wedge["faces"][0]["persistence"]
    reduced, _ = _the_wedge(JointLimit(SMALL, "persistence", 0.5, (5.0, None)))
    ratio = 5.0 / j1
    _close(reduced["scale"], wedge["scale"] * ratio)
    _close(reduced["faces"][0]["persistence"], 5.0)
    _close(reduced["volume"], wedge["volume"] * ratio ** 3)
    _close(reduced["fs"], wedge["fs"])  # no cohesion: the factor of safety does not depend on the size
    assert reduced["scaled_by"] == "persistence"
    # a joint longer than the wedge changes nothing
    same, _ = _the_wedge(JointLimit(SMALL, "persistence", 0.5, (100.0, 100.0)))
    _close(same["volume"], wedge["volume"])
    assert same["scaled_by"] == "bench_width"


def test_the_trace_length_is_the_longest_trace_of_the_joint():
    wedge, _ = _the_wedge()
    traces = [f["trace_length"] for f in wedge["faces"]]
    reduced, _ = _the_wedge(JointLimit(SMALL, TRACE_LENGTH, 0.5, (None, 2.0)))
    _close(reduced["faces"][1]["trace_length"], 2.0)
    _close(reduced["volume"], wedge["volume"] * (2.0 / traces[1]) ** 3)


def test_large_spacing_places_the_wedge_at_the_sampled_position():
    """The maximum wedge (without the bench width) reduced by the position: here 0.5, under the ratio of the bench
    width (0.987); at 0.995 it passes the bench width and is not formed; with a joint shorter than its length, too."""

    wedge, _ = _the_wedge()
    unlimited = wedge["volume"] / wedge["scale"] ** 3
    placed, _ = _the_wedge(JointLimit(LARGE, "persistence", 0.5, (None, None)))
    _close(placed["scale"], 0.5)
    _close(placed["volume"], unlimited * 0.125)
    assert placed["scaled_by"] == "position"
    data = _wedges(JointLimit(LARGE, "persistence", 0.995, (None, None)))
    assert not data["wedges"] and any(s["reason"]["code"] == "bench.exceeds" for s in data["skipped"])
    length = wedge["faces"][0]["persistence"] / wedge["scale"] * 0.5  # its joint 1 at the position 0.5
    data = _wedges(JointLimit(LARGE, "persistence", 0.5, (length * 0.99, None)))
    assert not data["wedges"] and any(s["reason"]["code"] == "bench.short" for s in data["skipped"])
    data = _wedges(JointLimit(LARGE, "persistence", 0.5, (length * 1.01, None)))
    assert len(data["wedges"]) == 1


def test_without_a_limit_the_wedge_is_that_of_spec_004():
    wedge, _ = _the_wedge()
    assert wedge["scaled_by"] == "bench_width" and wedge["crest_length"] > 0.0


# ------------------------------------------------------------ T3: the planar block (RF-2, RF-4, RF-5)

#: a plane of 45° striking as the crest under a face of 60°, 15 m, automatic length (25 m since review R01-25): its
#: plane is 15/sin 45° long in section
PLANAR_SLOPE = Slope(face=SlopeFace(60.0, 180.0, 15.0, False, True, 25.0),
                     upper_face=UpperFace(0.0, 180.0, False, 7.5))
PLANAR_JOINTS = toppling_cases.toppling_joints(((45.0, 180.0),), 2.0, toppling_cases.prop("p1", 0.0, 35.0))


def _planar(limit=None, slope=PLANAR_SLOPE):
    project = default_project("metric_kpa")
    options = replace(planar_options(project.section("settings")), persistence=limit)
    return planar_results(slope, PLANAR_JOINTS, options)


def _section(block):
    return block["areas"]["joint"] / block["slope_length"]


def test_the_planar_joint_is_measured_in_section():
    [block] = _planar()["blocks"]
    _close(_section(block), 15.0 / math.sin(math.radians(45.0)))
    _close(block["backbreak"], 15.0 * (1.0 - 1.0 / math.tan(math.radians(60.0))))


def test_small_spacing_moves_the_plane_until_it_fits():
    # in section: by the trace length (since review R01-25 the automatic length is 25 m and the persistence of the plane
    # is its largest dimension, R01-11; the trace length keeps the length of the plane in section)
    [block] = _planar()["blocks"]
    [reduced] = _planar(JointLimit(SMALL, TRACE_LENGTH, 0.5, (10.0, None)))["blocks"]
    ratio = 10.0 / _section(block)
    _close(_section(reduced), 10.0)
    _close(reduced["volume"], block["volume"] * ratio ** 2)
    _close(reduced["height"], 15.0 * ratio)
    _close(reduced["fs"], block["fs"])
    assert reduced["scaled_by"] == "persistence"
    # joint 2 does not count in the planar failure (decision 6)
    [same] = _planar(JointLimit(SMALL, TRACE_LENGTH, 0.5, (None, 1.0)))["blocks"]
    _close(same["volume"], block["volume"])


def test_large_spacing_places_the_planar_block():
    [block] = _planar()["blocks"]
    [placed] = _planar(JointLimit(LARGE, "persistence", 0.5, (None, None)))["blocks"]
    _close(placed["volume"], block["volume"] * 0.25)
    _close(placed["height"], 7.5)
    assert placed["scaled_by"] == "position"
    narrow = replace(PLANAR_SLOPE, upper_face=replace(PLANAR_SLOPE.upper_face, bench_width=3.0))
    data = _planar(JointLimit(LARGE, "persistence", 0.5, (None, None)), narrow)
    assert not data["blocks"] and data["skipped"][0]["reason"]["code"] == "bench.planar_exceeds"
    length = 0.5 * _section(block)  # in section: by the trace length (R01-25, as above)
    data = _planar(JointLimit(LARGE, TRACE_LENGTH, 0.5, (0.99 * length, None)))
    assert not data["blocks"] and data["skipped"][0]["reason"]["code"] == "bench.planar_short"
    assert len(_planar(JointLimit(LARGE, TRACE_LENGTH, 0.5, (1.01 * length, None)))["blocks"]) == 1


def test_the_area_of_a_polygon():
    square = np.array([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0], [2.0, 0.0, 3.0], [0.0, 0.0, 3.0]])
    _close(polygon_area(square[[0, 2, 1, 3]], np.array([0.0, 1.0, 0.0])), 6.0)


# ------------------------------------------------------------ T4: the calculation (RF-1, RF-6, RF-7)

SHORT = Bench(Persistence(True, "persistence", SMALL, JointLength(True, 5.0, None)))


def _probabilistic(project, samples=3):
    return project.with_section("settings", replace(project.section("settings"), probabilistic=True, samples=samples))


def test_the_persistence_acts_only_in_a_probabilistic_analysis():
    project = default_project("metric_kpa").with_section("bench", SHORT)
    [wedge] = compute(project, keys=("wedge",))["wedge"].data["wedges"]
    assert wedge["scaled_by"] == "bench_width"  # deterministic: kept, not applied (RF-1)
    data = compute(_probabilistic(project), keys=("wedge",))["wedge"].data
    assert data["wedges"] and all(w["scaled_by"] == "persistence" for w in data["wedges"])
    _close(data["probabilistic"]["mean"]["wedges"][0]["faces"][0]["persistence"], 5.0)


def test_with_a_tension_crack_the_wedge_and_the_planar_failure_say_why_they_fail():
    project = _probabilistic(default_project("metric_kpa").with_section("bench", SHORT))
    slope = project.section("slope")
    cracked = project.with_section("slope", replace(slope, tension_crack=TensionCrack(exists=True, distance=2.0)))
    results = compute(cracked, keys=("wedge", "planar"))
    for key in ("wedge", "planar"):
        assert results[key].error is not None and "tension crack" in results[key].error.english, key


def test_the_toppling_takes_no_persistence():
    """RF-7: the toppling of tutorial 1 gives the same factor with the persistence on."""

    project = default_project("metric_kpa").with_section("slope", toppling_cases.TUTORIAL_1)
    project = _probabilistic(project.with_section("joints", toppling_cases.TUTORIAL_1_JOINTS), 2)
    plain = compute(project, keys=("toppling",))["toppling"].data
    short = compute(project.with_section("bench", SHORT), keys=("toppling",))["toppling"].data
    assert [r["fs"] for r in plain["orientations"]] == [r["fs"] for r in short["orientations"]]


# ------------------------------------------------------------ T5: the random variables (RF-3, RF-4, RF-17)


def _keys(project):
    return [v.key for v in random_variables(project)[0]]


def test_the_lengths_and_the_position_are_random_variables_when_they_count():
    exponential = Distribution("exponential", 0.0, 5.0, 10.0)
    on = Persistence(True, "persistence", LARGE, JointLength(True, 25.0, exponential), JointLength(True, 25.0, None))
    project = _probabilistic(default_project("metric_kpa").with_section("bench", Bench(on)))
    assert _keys(project) == ["persistence.joint_1", "persistence.position"]
    small = project.with_section("bench", Bench(replace(on, spacing=SMALL)))
    assert _keys(small) == ["persistence.joint_1"]
    off = project.with_section("bench", Bench(replace(on, active=False)))
    assert _keys(off) == []
    [position] = [v for v in random_variables(project)[0] if v.key == "persistence.position"]
    assert position.columns[0].name.code == "bench.position_name"
    model = sample_project(project, ("persistence.joint_1", "persistence.position"), (31.5, 0.25))
    found = model.section("bench").persistence
    assert found.joint_1.mean == 31.5 and found.position == 0.25 and found.joint_2.mean == 25.0
    assert limit_of(model).joints == (31.5, 25.0) and limit_of(model).position == 0.25


def test_the_bench_design_does_not_sample_the_dip_of_the_face():
    project = _probabilistic(default_project("metric_kpa"))
    slope = project.section("slope")
    project = project.with_section("slope", replace(slope, distributions={"face.dip": Distribution("normal", 3, 9, 9)}))
    assert _keys(project) == ["slope.face.dip"]
    designed = project.with_section("bench", Bench(design=Design(active=True)))
    assert _keys(designed) == []  # the persistence unticked does not act, not even its spacing (R01-37)
    assert designed.section("slope").distributions == project.section("slope").distributions  # kept (decision 10)


def test_the_persistence_enters_the_fingerprint_only_when_it_acts():
    project = default_project("metric_kpa")
    probabilistic = _probabilistic(project)
    for base, moves in ((project, False), (probabilistic, True)):
        changed = base.with_section("bench", SHORT)
        assert (model_fingerprint(changed) != model_fingerprint(base)) is moves
    inactive = probabilistic.with_section("bench", Bench(design=Design(cells=5)))
    assert model_fingerprint(inactive) == model_fingerprint(probabilistic)
