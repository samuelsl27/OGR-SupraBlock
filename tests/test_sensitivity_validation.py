# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 011, «Validación numérica»: the sensitivity analysis against external references (rule 1).

Each test says its source and its tolerance. The programs of reference are not named (rule 9): «the verification
manual of planar sliding» is that of the programs of reference, and «tutorial 5» that of the help of the reference
program, in `../Referencias/`. Not to be changed to make a change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import math

import test_planar_validation as planar_cases
import test_toppling_analysis as toppling_cases
from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.sensitivity.sweep import Row, sweep
from ogr_suprablock.core.sensitivity.variables import Block
from ogr_suprablock.core.water.model import WATER_SURFACE, Groundwater, Water


def _project(slope, joints, water=None):
    project = default_project("metric_kpa").with_section("slope", slope).with_section("joints", joints)
    return project.with_section("water", water) if water is not None else project


def test_miller_the_factor_of_safety_against_the_height():
    """Miller (1988), problem 5 of the verification manual of planar sliding: slope 64°, upper face rising at 14°,
    γ 2.7 t/m³, plane at 50° with Barton-Bandis (JRC 7, JCS 10 000 t/m², φr 32°); the height from 3 to 30 m in 9
    intervals passes by the heights of its table: 1.519, 1.395, 1.253 and 1.158 at 3, 6, 15 and 30 m (±0.001, the
    three decimals printed)."""

    slope = planar_cases._slope(64.0, 30.0, upper=14.0, unit_weight=2.7)
    joints = planar_cases._miller_joints("jrc", 7.0, 11.0, 50.0)
    [curve] = sweep(_project(slope, joints), Block("planar", joint=1), [Row("slope.face.height", 3.0, 30.0)],
                    9)["curves"]
    assert curve["values"] == [3.0, 6.0, 9.0, 12.0, 15.0, 18.0, 21.0, 24.0, 27.0, 30.0]
    by_height = dict(zip(curve["values"], curve["fs"]))
    for height, expected in ((3.0, 1.519), (6.0, 1.395), (15.0, 1.253), (30.0, 1.158)):
        assert abs(by_height[height] - expected) < 1e-3, (height, by_height[height])
    assert all(a > b for a, b in zip(curve["fs"], curve["fs"][1:]))  # the figure of the manual: it falls with height


def test_priest_the_cohesion_and_the_friction_angle():
    """Priest (1993), problem 6 of the verification manual of planar sliding (t, m): slope 60° of 30 m, plane 30°, the
    vertical crack 8.66 m behind the crest, 25 % full (a phreatic surface from the toe to 3.75 m over the base of the
    crack), c 2 t/m², φ 30°, γ 2.5 and γw 0.981 t/m³. Its figure of the sensitivity, read at the ends of each curve:
    cohesion 0 → 4 t/m², FS 0.905 → 1.195; friction 28° → 36°, FS 0.977 → 1.283 (±0.02, a reading of a figure). The
    curves of the plane angle and of the crack filled are not compared (decision 6)."""

    slope = planar_cases._slope(60.0, 30.0, unit_weight=2.5, crack=(90.0, 180.0, 8.66))
    joints = planar_cases._joints(30.0, parameters=(2.0, 30.0, 0.0))
    toe = -30.0 / math.tan(math.radians(60.0))
    water = Water(groundwater=Groundwater(WATER_SURFACE, 0.0, 0.981, 1.0), phreatic_surface=((toe, -30.0), (8.66, -11.25)))
    data = sweep(_project(slope, joints, water), Block("planar", joint=1),
                 [Row("joint.1.cohesion", 0.0, 4.0), Row("joint.1.friction_angle", 28.0, 36.0)], 50)
    cohesion, friction = data["curves"]
    for curve, start, end in ((cohesion, 0.905, 1.195), (friction, 0.977, 1.283)):
        assert abs(curve["fs"][0] - start) < 0.02 and abs(curve["fs"][-1] - end) < 0.02, curve["fs"][::50]
    assert abs(cohesion["fs"][25] - 1.04898) < 5e-6 and abs(friction["fs"][12] - 1.0) < 0.05  # the mean: 1.049


def test_tutorial_5_the_cohesion_of_joint_4_in_the_wedge_of_joints_3_and_4():
    """Tutorial 5 of the reference program, its figure of the wedge (decision 2): the cohesion of joint 4 from 0 to
    10 kPa in 100 intervals, FS from 0.700207538209709 to 1.10646717590659 (the minimum and maximum of its axes, 1e-9),
    a straight line: the wedge rests on joint 4 alone."""

    [curve] = sweep(_project(TUTORIAL_1, TUTORIAL_1_JOINTS), Block("wedge", (3, 4)),
                    [Row("joint.4.cohesion", 0.0, 10.0)], 100)["curves"]
    first, last = curve["fs"][0], curve["fs"][-1]
    assert abs(first - 0.700207538209709) < 1e-9 * 0.7 and abs(last - 1.10646717590659) < 1e-9 * 1.1
    for i, fs in enumerate(curve["fs"]):
        assert abs(fs - (first + (last - first) * i / 100)) < 1e-9, i


def test_tutorial_5_the_slope_face_and_the_base_of_the_toppling():
    """Tutorial 5 of the reference program, its figure of the toppling: the dip of the slope face from 55° to 80° and
    the overall base inclination from 30° to 50°, in % of the range. The face gives 1.37819838153973 at 55° and
    0.689643797601471 at 80° (the maximum and minimum of its axes; 1e-6, the search of the factor of the toppling,
    spec 006); the base rises from 0.70 to 0.77; both curves pass by the factor of the model, 0.722227901726882, at
    60 % (70° and 42°)."""

    project = _project(toppling_cases.TUTORIAL_1, toppling_cases.TUTORIAL_1_JOINTS)
    face, base = sweep(project, Block("toppling", joint=2),
                       [Row("slope.face.dip", 55.0, 80.0), Row("slope.base.inclination", 30.0, 50.0)], 100)["curves"]
    assert abs(face["fs"][0] - 1.37819838153973) < 1e-6 * 1.38
    assert abs(face["fs"][-1] - 0.689643797601471) < 1e-6 and min(face["fs"]) == face["fs"][-1]
    assert max(face["fs"]) == face["fs"][0]
    assert abs(base["fs"][0] - 0.70) < 0.005 and abs(base["fs"][-1] - 0.775) < 0.005 and base["fs"][-1] > base["fs"][0]
    for curve in (face, base):
        assert abs(curve["fs"][60] - 0.722227901726882) < 1e-6 and all(s == "ok" for s in curve["states"])
