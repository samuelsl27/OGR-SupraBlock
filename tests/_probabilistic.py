# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The probabilistic model of tutorial 5 of the reference program (spec 012), for the tests.

From its file and its text (in `../Referencias/`, not named: rule 9): the slope of tutorial 1 (70/045, 20 m high and
50 m long, upper face 5/045, overall base 42°) with the bench width given, 10 m; the dip of the face normal, σ 3°,
±9°; the dip of the upper face triangular, ±2°; the joints 70/014, 65/220, 74/145 and 45/052 with the joint property
1 (Mohr-Coulomb, c 0, φ 40°, lognormal σ 2°, −2°/+4°), spacing 2 m and the joint property 2 as the base of toppling
(c 5 kPa lognormal σ 1, −2/+3; φ 32° lognormal σ 2°, −2°/+6°; waviness 2°); Fisher with its deviation: σ 7° the joint 2
and σ 4° the joint 4. The analysis by default: Latin Hypercube, 1000 samples, the seed 10116, design FS 1.
"""

from __future__ import annotations

from dataclasses import replace

import test_toppling_analysis as toppling_cases

from ogr_suprablock.core.joints.model import FISHER
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.project.model import default_project


def tutorial_5(samples: int = 1000, sampling: str = "latin_hypercube", **settings):
    slope = toppling_cases.TUTORIAL_1
    slope = replace(slope, upper_face=replace(slope.upper_face, use_default_bench_width=False, bench_width=10.0),
                    distributions={"face.dip": Distribution("normal", 3.0, 9.0, 9.0),
                                   "upper_face.dip": Distribution("triangular", 0.0, 2.0, 2.0)})
    joints = toppling_cases.TUTORIAL_1_JOINTS
    p1, p2 = joints.properties
    p1 = replace(p1, parameters={**p1.parameters, "mohr_coulomb": (0.0, 40.0, 0.0)},
                 distributions={"friction_angle": Distribution("lognormal", 2.0, 2.0, 4.0)})
    p2 = replace(p2, distributions={"cohesion": Distribution("lognormal", 1.0, 2.0, 3.0),
                                    "friction_angle": Distribution("lognormal", 2.0, 2.0, 6.0)})
    family = joints.families[0]
    rows = list(family.orientations)
    rows[1] = replace(rows[1], fisher=7.0)
    rows[3] = replace(rows[3], fisher=4.0)
    joints = replace(joints, properties=(p1, p2),
                     families=(replace(family, orientations=tuple(rows), statistics=FISHER),))
    project = default_project("metric_kpa").with_section("slope", slope).with_section("joints", joints)
    return project.with_section("settings", replace(project.section("settings"), probabilistic=True, samples=samples,
                                                    sampling=sampling, **settings))
