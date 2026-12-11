# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 011, RF-2, RF-7, RF-9 to RF-11, RF-13: the sweep of a sensitivity analysis.

Each point of a curve is the model with the datum changed, computed by the analyses of specs 004–009 for the block
of the same joints: it must be the direct calculation of that model (identity, 1e-9; rule 1: the analyses are
validated against the reference in their own specs). The restriction to one block (``only``) gives the same block as
the whole calculation.
"""

from __future__ import annotations

from dataclasses import replace

import test_toppling_analysis as toppling_cases
from test_toppling_analysis import TUTORIAL_1 as TOPPLING_SLOPE
from test_toppling_analysis import TUTORIAL_1_JOINTS as TOPPLING_JOINTS
from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

from ogr_suprablock.core.joints.model import Orientation, default_joints, with_family
from ogr_suprablock.core.loads.model import Loads, Seismic
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.project.compute import CalculationCancelled, compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.sensitivity.sweep import Row, crossings, sweep, values
from ogr_suprablock.core.sensitivity.variables import Block, apply, find
from ogr_suprablock.core.slope.model import Slope, UpperFace
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results
from ogr_suprablock.core.water.model import ELEVATION, Groundwater, Water
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results


def _same(a, b, tolerance=1e-12):
    assert a == b or abs(a - b) <= tolerance * max(1.0, abs(b)), (a, b)  # ∞ of a stable block is ∞


# ------------------------------------------------------------ T1: only the combination of the block (RF-2, RF-7)


def test_each_wedge_is_the_same_computed_alone():
    every = wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS)["wedges"]
    assert len(every) == 3
    for wedge in every:
        pair = tuple(wedge["joints"])
        [alone] = wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS, WedgeOptions(only=(pair,)))["wedges"]
        assert tuple(alone["joints"]) == pair
        for key in ("fs", "volume", "weight", "driving_force", "resisting_force", "required_pressure"):
            _same(alone[key], wedge[key])


def test_each_wedge_with_a_basal_joint_is_the_same_computed_alone():
    slope = replace(TUTORIAL_1, face=replace(TUTORIAL_1.face, use_default_length=False),
                    upper_face=replace(TUTORIAL_1.upper_face, use_default_bench_width=False))
    options = WedgeOptions(block_shape="basal_joint")
    every = wedge_results(slope, TUTORIAL_1_JOINTS, options)["wedges"]
    assert every
    for wedge in every:
        pair = tuple(wedge["joints"])
        alone = wedge_results(slope, TUTORIAL_1_JOINTS, replace(options, only=(pair,)))["wedges"]
        [same] = [w for w in alone if w["basal"] == wedge["basal"]]
        _same(same["fs"], wedge["fs"])
        _same(same["volume"], wedge["volume"])


def test_each_planar_block_and_toppling_joint_is_the_same_computed_alone():
    [block] = planar_results(TUTORIAL_1, TUTORIAL_1_JOINTS)["blocks"]
    [alone] = planar_results(TUTORIAL_1, TUTORIAL_1_JOINTS, PlanarOptions(only=(block["joint"],)))["blocks"]
    _same(alone["fs"], block["fs"])
    assert planar_results(TUTORIAL_1, TUTORIAL_1_JOINTS, PlanarOptions(only=(99,)))["blocks"] == []
    every = toppling_results(TOPPLING_SLOPE, TOPPLING_JOINTS)["orientations"]
    assert every
    for orientation in every:
        [alone] = toppling_results(TOPPLING_SLOPE, TOPPLING_JOINTS,
                                   TopplingOptions(only=(orientation["joint"],)))["orientations"]
        assert alone["joint"] == orientation["joint"]
        _same(alone["fs"], orientation["fs"])
        assert alone["block_count"] == orientation["block_count"]


# ------------------------------------------------------------ T4: the sweep (RF-7, RF-9 to RF-11, RF-13)

def _tutorial_1(**sections):
    project = default_project("metric_kpa").with_section("slope", TUTORIAL_1).with_section("joints", TUTORIAL_1_JOINTS)
    for key, value in sections.items():
        project = project.with_section(key, value)
    return project


def _toppling_1():
    return default_project("metric_kpa").with_section("slope", toppling_cases.TUTORIAL_1).with_section(
        "joints", toppling_cases.TUTORIAL_1_JOINTS)


def _direct(project, block):
    """The factor of safety of ``block`` by the whole calculation of its analysis (spec 001)."""

    result = compute(project, keys=(block.analysis,))[block.analysis]
    row = find(result.data, block)
    return None if row is None else row["fs"]


def _identical(project, block, rows, intervals=2):
    data = sweep(project, block, rows, intervals)
    for curve in data["curves"]:
        for x, fs, state in zip(curve["values"], curve["fs"], curve["states"]):
            direct = _direct(apply(project, curve["variable"], x), block)
            assert state == "ok", (curve["variable"], x, state)
            assert abs(fs - direct) <= 1e-9 * abs(direct), (curve["variable"], x, fs, direct)
    return data


def test_the_values_are_the_intervals_plus_one_both_ends_exact():
    assert values(0.0, 10.0, 4) == [0.0, 2.5, 5.0, 7.5, 10.0]
    assert values(80.0, 55.0, 5) == [80.0, 75.0, 70.0, 65.0, 60.0, 55.0]  # «from» > «to»: that sense (casos límite)
    assert values(0.1, 0.7, 3)[-1] == 0.7 and len(values(0.0, 1.0, 1000)) == 1001


def test_each_point_of_a_wedge_is_the_direct_calculation():
    water = Water(groundwater=Groundwater(ELEVATION, -5.0))
    project = _tutorial_1(water=water, loads=Loads(seismic=Seismic(horizontal=0.05)))
    data = _identical(project, Block("wedge", (3, 4)), [
        Row("slope.face.dip", 65.0, 75.0), Row("joint.4.cohesion", 0.0, 10.0),
        Row("water.groundwater.elevation", -10.0, 0.0), Row("loads.seismic.horizontal", 0.0, 0.1),
        Row("slope.material.unit_weight", 20.0, 30.0)])
    assert data["analysis"] == "wedge" and data["block"] == {"joints": [3, 4], "basal": None, "joint": None}
    assert data["intervals"] == 2 and len(data["curves"]) == 5 and data["design_fs"] == 1.0
    curve = data["curves"][1]
    assert curve["label"] == "Joint 4 (45/052) · cohesion" and curve["quantity"] == "stress"
    assert curve["current"] == 0.0 and curve["from"] == 0.0 and curve["to"] == 10.0


def test_each_point_of_a_planar_block_and_of_a_toppling_joint_is_the_direct_calculation():
    _identical(_tutorial_1(), Block("planar", joint=4), [Row("joint.4.friction_angle", 30.0, 40.0),
                                                         Row("slope.face.height", 10.0, 30.0)])
    _identical(_toppling_1(), Block("toppling", joint=2), [
        Row("slope.base.inclination", 30.0, 50.0), Row("base.2.cohesion", 0.0, 10.0),
        Row("joint.2.spacing", 1.5, 3.0), Row("loads.application.sliding", 0.5, 1.0)])


def test_a_point_without_block_or_out_of_range_has_no_value():
    """RF-10: joint 4 turned beyond the ±20° of the lateral limits makes no planar block; the friction angle at 90° is
    outside its range [0°, 90°)."""

    data = sweep(_tutorial_1(), Block("planar", joint=4), [Row("joint.4.dip_direction", 40.0, 80.0),
                                                            Row("joint.4.friction_angle", 80.0, 90.0)], 4)
    turned, friction = data["curves"]
    assert turned["states"] == ["ok", "ok", "ok", "none", "none"] and turned["fs"][3:] == [None, None]
    assert turned["missing"] == 2 and turned["stable"] == 0
    assert friction["states"][-1] == "invalid" and friction["fs"][-1] is None and friction["missing"] == 1


def test_a_block_stable_without_limit_is_out_of_the_scale():
    """RF-11: a horizontal joint under an upper face that falls away (spec 005, RF-13) is stable without limit; the
    toppling joint of tutorial 1 at 89° reaches the upper limit of the search (spec 006)."""

    slope = replace(Slope(), upper_face=UpperFace(10.0, 5.0, False, 7.5))
    joints = with_family(default_joints(), 0, orientations=(Orientation(0.0, 185.0, "p1"),))
    project = default_project("metric_kpa").with_section("slope", slope).with_section("joints", joints)
    [curve] = sweep(project, Block("planar", joint=1), [Row("joint.1.dip", 0.0, 20.0)], 2)["curves"]
    assert curve["states"][0] == "stable" and curve["fs"][0] is None and curve["stable"] == 1
    [curve] = sweep(_toppling_1(), Block("toppling", joint=2), [Row("joint.2.dip", 85.0, 89.0)], 1)["curves"]
    assert curve["states"] == ["ok", "stable"]


def test_the_crossings_of_the_design_factor_of_safety():
    """RF-9: linear between two points with a value, never across a gap."""

    assert crossings([0.0, 1.0, 2.0], [0.8, 1.2, 0.9], 1.0) == [0.5, 1.0 + 2.0 / 3.0]
    assert crossings([0.0, 1.0, 2.0, 3.0], [0.8, None, 1.2, 1.0], 1.0) == [3.0]
    assert crossings([0.0, 1.0], [1.0, 1.0], 1.0) == [0.0, 1.0]
    [curve] = sweep(_tutorial_1(), Block("wedge", (3, 4)), [Row("joint.4.cohesion", 0.0, 10.0)], 10)["curves"]
    [x] = curve["crossings"]
    i = int(x)  # the FS of this wedge is a straight line of the cohesion of joint 4 (it rests on joint 4 alone)
    a, b = curve["fs"][i], curve["fs"][i + 1]
    assert abs(x - (i + (1.0 - a) / (b - a))) < 1e-12 and 7.0 < x < 8.0


def test_the_sweep_changes_nothing_and_the_results_stay_current():
    project = _tutorial_1()
    results = compute(project)
    before = repr(project)
    sweep(project, Block("wedge", (3, 4)), [Row("joint.4.cohesion", 0.0, 10.0), Row("slope.face.dip", 60.0, 80.0)], 3)
    assert repr(project) == before and all(r.is_current(project) for r in results.values())


def test_the_sweep_says_its_progress_and_stops_when_cancelled():
    seen = []
    sweep(_tutorial_1(), Block("wedge", (3, 4)), [Row("joint.4.cohesion", 0.0, 10.0), Row("slope.face.dip", 60.0, 70.0)],
          2, progress=lambda done, total: seen.append((done, total)))
    assert seen == [(n, 6) for n in range(1, 7)]
    calls = []

    def cancelled():
        calls.append(1)
        return len(calls) > 2

    try:
        sweep(_tutorial_1(), Block("wedge", (3, 4)), [Row("joint.4.cohesion", 0.0, 10.0)], 10, cancelled=cancelled)
    except CalculationCancelled:
        pass
    else:
        raise AssertionError("a cancelled sweep must stop")


def test_a_bad_sweep_is_refused_by_its_path():
    project = _tutorial_1()
    block = Block("wedge", (3, 4))
    for rows, intervals, path in (([Row("joint.4.cohesion", 0.0, 10.0)], 0, "intervals"),
                                  ([Row("joint.4.cohesion", 0.0, 10.0)], 1001, "intervals"),
                                  ([Row("joint.4.cohesion", 0.0, 10.0)], 2.5, "intervals"),
                                  ([], 10, "rows"),
                                  ([Row("joint.4.cohesion", 5.0, 5.0)], 10, "rows[0]"),
                                  ([Row("joint.4.cohesion", 0.0, float("nan"))], 10, "rows[0].to"),
                                  ([Row("joint.1.cohesion", 0.0, 10.0)], 10, "rows[0].variable")):
        try:
            sweep(project, block, rows, intervals)
        except FieldError as error:
            assert error.path == path, (error.path, path)
        else:
            raise AssertionError(path)
