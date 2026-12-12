# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 013, RF-10, RF-14, RF-15, RF-18: the calculation of the bench design inside the probabilistic analysis of each
failure: the series of angles and 90°, the angles the inter-ramp angle skips, one angle that is the probabilistic
analysis of that angle (NFR d), the second analysis, the toppling only swept, Cancel, and the same in series and in
parallel."""

from __future__ import annotations

import math
from dataclasses import replace

import test_toppling_analysis as toppling_cases

from ogr_suprablock.core.bench.design import run_bench
from ogr_suprablock.core.bench.model import INTER_RAMP, SMALL, Bench, Design, JointLength, Persistence
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.run import run
from ogr_suprablock.core.project.compute import CalculationCancelled, compute
from ogr_suprablock.core.project.model import default_project


def _project(samples=20, design=None, persistence=None):
    """The default slope (four joints, six pairs; bench width 7.5 m) with a friction that varies."""

    project = default_project("metric_kpa")
    joints = project.section("joints")
    prop = joints.properties[0]
    prop = replace(prop, distributions={"friction_angle": Distribution("normal", 5.0, 15.0, 15.0)})
    project = project.with_section("joints", replace(joints, properties=(prop,) + tuple(joints.properties[1:])))
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=True,
                                                       samples=samples))
    return project.with_section("bench", Bench(persistence or Persistence(), design or Design(active=True)))


def test_the_series_and_the_reference_at_90_degrees():
    data = run_bench(_project(design=Design(active=True, minimum=50.0, maximum=80.0, interval=10.0)), "wedge")
    assert [(a["angle"], a["in_series"]) for a in data["angles"]] == [(50.0, True), (60.0, True), (70.0, True),
                                                                      (80.0, True), (90.0, False)]
    assert data["reference_failed"] == data["angles"][-1]["failed"]
    assert all(a["generated"] == a["cells"]["second_generated"] == 20 * 6 for a in data["angles"])  # 6 pairs
    assert data["second"] and data["cells"] == 20 and data["threshold"] == 80.0


def test_the_inter_ramp_angle_skips_the_angles_it_leaves_without_bench():
    data = run_bench(_project(design=Design(active=True, option=INTER_RAMP, inter_ramp=60.0)), "wedge")
    skipped = [a["angle"] for a in data["angles"] if a["skipped"] is not None]
    assert skipped == [45.0, 50.0, 55.0, 60.0]
    assert data["angles"][0]["skipped"]["code"] == "bench.no_bench"
    computed = [a for a in data["angles"] if a["skipped"] is None]
    assert all(abs(a["bench_width"] - 15.0 * (1 / math.tan(math.radians(60.0)) - 1 / math.tan(math.radians(a["angle"]))))
               < 1e-9 for a in computed)


def test_one_angle_is_the_probabilistic_analysis_of_that_angle():
    """NFR (d): the bench of the face's own angle and bench width counts what the probabilistic analysis counts, with
    the same persistence (here small spacing, 6 m)."""

    persistence = Persistence(True, "persistence", SMALL, JointLength(True, 6.0, Distribution("uniform", 0, 2, 2)))
    project = _project(design=Design(active=True, minimum=65.0, maximum=65.0, bench_width=7.5), persistence=persistence)
    data = run(project, "wedge")
    [item, _vertical] = data["bench"]["angles"]
    summary = data["probabilistic"]["summary"]
    assert (item["generated"], item["valid"], item["failed"]) == (summary["generated"], summary["valid"],
                                                                  summary["failed"])
    assert item["probability_of_failure"] == summary["probability_of_failure"]


def test_the_persistence_infinite_with_small_spacing_is_the_analysis_without_it():
    """NFR (d): small spacing and infinite joints build the maximum blocks."""

    plain = _project(design=Design(active=False))
    infinite = plain.with_section("bench", Bench(Persistence(True, "persistence", SMALL)))
    a = run(plain, "wedge")["probabilistic"]["summary"]
    b = run(infinite, "wedge")["probabilistic"]["summary"]
    assert (a["generated"], a["valid"], a["failed"]) == (b["generated"], b["valid"], b["failed"])


def test_the_toppling_is_only_swept():
    project = default_project("metric_kpa").with_section("slope", toppling_cases.TUTORIAL_1)
    project = project.with_section("joints", toppling_cases.TUTORIAL_1_JOINTS)
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=True, samples=3))
    project = project.with_section("bench", Bench(design=Design(active=True, minimum=70.0, maximum=90.0,
                                                                interval=20.0)))
    data = run_bench(project, "toppling")
    assert not data["second"] and [a["angle"] for a in data["angles"]] == [70.0, 90.0]
    assert all(a["cells"] is None and a["minimum_width"] is None for a in data["angles"])


def test_the_host_puts_the_bench_in_the_result_and_cancel_stops_it():
    project = _project(design=Design(active=True, minimum=80.0, maximum=90.0, interval=10.0))
    result = compute(project, keys=("wedge",))["wedge"]
    assert result.error is None and [a["angle"] for a in result.data["bench"]["angles"]] == [80.0, 90.0]
    calls = []

    def progress(done, total):
        calls.append((done, total))

    run_bench(project, "wedge", progress=progress)
    assert calls[-1] == (80, 80)  # 2 angles × 2 analyses × 20 samples
    try:
        run_bench(project, "wedge", cancelled=lambda: bool(calls.append(None)) or len(calls) > 90)
    except CalculationCancelled:
        pass
    else:
        raise AssertionError("not cancelled")


def test_in_parallel_the_bench_is_the_one_in_series():
    project = _project(samples=200, design=Design(active=True, minimum=70.0, maximum=90.0, interval=20.0))
    assert run_bench(project, "wedge", count=1) == run_bench(project, "wedge", count=3)
