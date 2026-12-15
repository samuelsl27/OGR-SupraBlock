# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 013, «Validación numérica» (a) to (c): the bench design against external references (rule 1); and R01-37: the
tutorial (b) with the persistence analysis unticked, as the program of reference computes it.

The programs of reference are not named (rule 9): «tutorial 6» is that of the integrated one (its file and capture
164), «the wedge tutorial 10» and «the planar tutorial 6» those of its wedge and planar programs (their help, with every
datum, in `../Referencias/`). Their values are read from their charts: each test says the reading and its margin. Not
to be changed to make a change pass (AGENTS.md, «No hagas»).

They compute in a few processes (:data:`PROCESSES`): the runner runs several test files at once, and each pool of
processes of its own (spec 012) would take the memory of the machine.

The tutorials (b) and (c) leave out the blocks under a minimum weight (1 kN; 1 kN per metre): the specs 004–005 have no
minimum size, so the test counts those blocks as not formed before adding up (spec 013, «Fuera de alcance»).
"""

from __future__ import annotations

import math
from dataclasses import replace

import test_toppling_analysis as toppling_cases
from _probabilistic import tutorial_5

from ogr_suprablock.core.bench.aggregate import angle_summary, finish
from ogr_suprablock.core.bench.design import _rows_and_generated, angled, run_bench
from ogr_suprablock.core.bench.model import SMALL, Bench, Design, JointLength, Persistence
from ogr_suprablock.core.joints.model import DIP_DIP_DIRECTION, FISHER
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.variables import draw
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import Material, Slope, SlopeFace, UpperFace


#: the processes of the pool of these tests
PROCESSES = 4


def _se(p: float, n: int) -> float:
    return math.sqrt(max(p * (1.0 - p), 1e-12) / n)


# ------------------------------------------------------------ (a) tutorial 6 of the integrated program


def _tutorial_6(samples: int = 1000):
    """The model of tutorial 5 with the bench width of 7 m and the dip of the face without distribution (its final
    file), small spacing and the persistence of both joints exponential of mean 25 m between 20 and 35 m, and the bench
    design 45° to 90° by 5° with the bench width of 7 m."""

    project = tutorial_5(samples)
    slope = project.section("slope")
    slope = replace(slope, upper_face=replace(slope.upper_face, bench_width=7.0),
                    distributions={k: v for k, v in slope.distributions if k != "face.dip"})
    length = JointLength(True, 25.0, Distribution("exponential", 0.0, 5.0, 10.0))
    bench = Bench(Persistence(True, "persistence", SMALL, length, length), Design(active=True))
    return project.with_section("slope", slope).with_section("bench", bench)


#: capture 164 and the help of tutorial 6: the total probability of failure of the wedge and of the planar block
TUTORIAL_6_WEDGE = {45: 0.057, 50: 0.263, 55: 0.312, 60: 0.321, 65: 0.330, 70: 0.344, 75: 0.358, 80: 0.373, 85: 0.384,
                    90: 0.394}
#: 45° and 50° are not compared: the chart is not coherent with its own samples (decision 3)
TUTORIAL_6_PLANAR = {55: 0.224, 60: 0.233, 65: 0.234, 70: 0.234, 75: 0.234, 80: 0.234, 85: 0.234, 90: 0.234}


def test_the_bench_design_of_tutorial_6():
    """(a) 1000 samples of Latin Hypercube against its 500 of Monte Carlo × the pairs (6 in the wedge, 4 joints in the
    planar failure): within 3 combined binomial standard errors at every angle."""

    project = _tutorial_6()
    for analysis, reference, pairs in (("wedge", TUTORIAL_6_WEDGE, 6), ("planar", TUTORIAL_6_PLANAR, 4)):
        data = run_bench(project, analysis, count=PROCESSES)
        found = {round(a["angle"]): a for a in data["angles"]}
        for angle, expected in reference.items():
            item = found[angle]
            assert item["generated"] == 1000 * pairs
            tolerance = 3.0 * math.sqrt(_se(expected, 1000 * pairs) ** 2 + _se(expected, 500 * pairs) ** 2)
            assert abs(item["probability_of_failure"] - expected) <= tolerance, (analysis, angle,
                                                                               item["probability_of_failure"])


# ------------------------------------------------------------ (b) tutorial 10 of the wedge program


def _wedge_tutorial_10(samples: int):
    """Slope 60/190, 15 m, upper face horizontal, bench width 7 m, unit weight 26 kN/m³; joints 60/110 and 75/230,
    Fisher σ 10°; Mohr-Coulomb c 0, φ 32° normal σ 2° ±6°, waviness 5° uniform ±5°; Latin Hypercube."""

    slope = Slope(face=SlopeFace(60.0, 190.0, 15.0, False, True, 50.0), upper_face=UpperFace(0.0, 190.0, False, 7.0),
                  material=Material(26.0))
    prop = toppling_cases.prop("p1", 0.0, 32.0, 0.0, 5.0)
    prop = replace(prop, distributions={"friction_angle": Distribution("normal", 2.0, 6.0, 6.0),
                                        "waviness": Distribution("uniform", 0.0, 5.0, 5.0)})
    joints = toppling_cases.toppling_joints(((60.0, 110.0), (75.0, 230.0)), 2.0, prop)
    family = joints.families[0]
    family = replace(family, orientations=tuple(replace(o, fisher=10.0) for o in family.orientations),
                     statistics=FISHER)
    joints = replace(joints, families=(family,))
    project = default_project("metric_kpa").with_section("slope", slope).with_section("joints", joints)
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=True,
                                                       samples=samples))
    # small spacing and infinite joints: the maximum wedges (its first analysis)
    return project.with_section("bench", Bench(Persistence(True, "persistence", SMALL), Design(active=True)))


def _first_analysis(project, analysis: str, angle: float, minimum_weight: float, design: Design) -> dict:
    """The results of one angle with the blocks under ``minimum_weight`` left out (they count as generated)."""

    model = angled(project, angle, design.bench_width)
    rows, generated = _rows_and_generated(model, analysis, draw(project), lambda: False, None, PROCESSES)
    rows = [r for r in rows if r["weight"] >= minimum_weight]
    return angle_summary(analysis, angle, design.bench_width, design, 1.0, rows, generated)


#: its chart of the total probability of failure (read to ±0.005)
WEDGE_10_FAILURE = {40: 0.0, 45: 0.0, 50: 0.014, 55: 0.10, 60: 0.265, 65: 0.40, 70: 0.463, 75: 0.485, 80: 0.489,
                    85: 0.491, 90: 0.491}
#: its chart of the minimum bench width for the threshold of 80 % (m, read to ±0.1)
WEDGE_10_WIDTH = {60: 6.65, 65: 9.1, 70: 11.8, 75: 14.3, 80: 15.2, 85: 15.5, 90: 15.7}


def test_the_bench_design_of_the_wedge_tutorial_10():
    """(b) 4000 samples against its 10 000: the probability within 3 combined standard errors and the reading; the
    minimum bench width (backbreak and spill of Gibson et al. 2006 at 80 %) within 0.4 m from 60° to 90°."""

    project = _wedge_tutorial_10(4000)
    design = project.section("bench").design
    for angle, expected in WEDGE_10_FAILURE.items():
        item = _first_analysis(project, "wedge", float(angle), 1.0, design)
        tolerance = 3.0 * math.sqrt(_se(expected, 4000) ** 2 + _se(expected, 10000) ** 2) + 0.005
        assert abs(item["probability_of_failure"] - expected) <= tolerance, (angle, item["probability_of_failure"])
        if angle in WEDGE_10_WIDTH:
            assert abs(item["minimum_width"] - WEDGE_10_WIDTH[angle]) <= 0.4, (angle, item["minimum_width"])


def test_the_wedge_tutorial_10_with_the_persistence_off():
    """R01-37: the tutorial as the program of reference computes it with the persistence analysis unticked (its
    default spacing, large, is not applied): its chart within the margin of (b), no fall from 45° to 90° (it rises to
    90°, says its text; its chart is flat from 75°, so within 0.01, the noise of the plateau, where the defect fell by
    0.09), the angle of normalized frequency 0.2 at 55° (its text: 20 % of failures admitted, Carvalho 2002), and at
    90° the probabilistic analysis of that angle (spec 013, NFR d). 2000 samples, half those of (b): the tolerance
    grows with them."""

    from ogr_suprablock.core.probabilistic.run import run

    project = _wedge_tutorial_10(2000)
    design = replace(project.section("bench").design, minimum=40.0)
    project = project.with_section("bench", Bench(Persistence(), design))
    samples = draw(project)
    assert "persistence.position" not in samples.names
    items = []
    for angle, expected in WEDGE_10_FAILURE.items():
        model = angled(project, float(angle), design.bench_width)
        rows, generated = _rows_and_generated(model, "wedge", samples, lambda: False, None, PROCESSES)
        item = angle_summary("wedge", float(angle), design.bench_width, design, 1.0,
                             [r for r in rows if r["weight"] >= 1.0], generated)
        tolerance = 3.0 * math.sqrt(_se(expected, 2000) ** 2 + _se(expected, 10000) ** 2) + 0.005
        assert abs(item["probability_of_failure"] - expected) <= tolerance, (angle, item["probability_of_failure"])
        items.append(item)
    curve = [i["probability_of_failure"] for i in items if i["angle"] >= 45.0]
    assert all(b >= a - 0.01 for a, b in zip(curve, curve[1:])), curve
    assert abs(finish(items, design)["normalized_angle"] - 55.0) <= 2.5
    # 90°: every wedge of the bench (no minimum weight) is that of the probabilistic analysis of the face at 90°
    slope = project.section("slope")
    vertical = project.with_section("slope", replace(slope, face=replace(slope.face, dip=90.0))).with_section(
        "bench", Bench())
    summary = run(vertical, "wedge", count=PROCESSES)["probabilistic"]["summary"]
    assert (generated, len(rows)) == (summary["generated"], summary["valid"])
    assert angle_summary("wedge", 90.0, design.bench_width, design, 1.0, rows, generated)[
        "probability_of_failure"] == summary["probability_of_failure"]


# ------------------------------------------------------------ (c) tutorial 6 of the planar program


def _planar_tutorial_6(samples: int):
    """Slope of 60°, 15 m, per metre, upper face horizontal, bench width 7 m; the plane 55° normal σ 10° ±30°;
    Mohr-Coulomb c 0, φ 35° normal σ 3° ±9°, waviness 10° uniform ±5°; Latin Hypercube."""

    slope = Slope(face=SlopeFace(60.0, 180.0, 15.0, False, True, 1.0), upper_face=UpperFace(0.0, 180.0, False, 7.0),
                  material=Material(26.0))
    prop = toppling_cases.prop("p1", 0.0, 35.0, 0.0, 10.0)
    prop = replace(prop, distributions={"friction_angle": Distribution("normal", 3.0, 9.0, 9.0),
                                        "waviness": Distribution("uniform", 0.0, 5.0, 5.0)})
    joints = toppling_cases.toppling_joints(((55.0, 180.0),), 2.0, prop)
    family = joints.families[0]
    family = replace(family, orientations=tuple(replace(o, dip_stats=Distribution("normal", 10.0, 30.0, 30.0))
                                                for o in family.orientations), statistics=DIP_DIP_DIRECTION)
    project = default_project("metric_kpa").with_section("slope", slope)
    project = project.with_section("joints", replace(joints, families=(family,)))
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=True,
                                                       samples=samples))
    return project.with_section("bench", Bench(Persistence(True, "persistence", SMALL), Design(active=True)))


#: its text: 0.6004 at 60°; its chart of the minimum bench width at 80 % (m, read to ±0.1) from 75° to 90°
PLANAR_6_WIDTH = {75: 16.2, 80: 16.7, 85: 17.1, 90: 17.3}


def test_the_bench_design_of_the_planar_tutorial_6():
    """(c) 6000 samples against its 100 000: the probability at 60° within 3 combined standard errors; the minimum
    bench width (backbreak and the triangle of decision 12) within 0.4 m from 75° to 90°."""

    project = _planar_tutorial_6(6000)
    design = project.section("bench").design
    item = _first_analysis(project, "planar", 60.0, 1.0, design)
    tolerance = 3.0 * math.sqrt(_se(0.6004, 6000) ** 2 + _se(0.6004, 100000) ** 2)
    assert abs(item["probability_of_failure"] - 0.6004) <= tolerance, item["probability_of_failure"]
    for angle, expected in PLANAR_6_WIDTH.items():
        item = _first_analysis(project, "planar", float(angle), 1.0, design)
        assert abs(item["minimum_width"] - expected) <= 0.4, (angle, item["minimum_width"])
