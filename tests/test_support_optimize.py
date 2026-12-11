# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 009, RF-15 to RF-18: the optimization of the spacing of a bolt pattern on the project of tutorial 4: the search
of decision 7 against the factors of safety computed spacing by spacing, not found, reached without bolts, several
patterns, Cancel and rule 7."""

from __future__ import annotations

from dataclasses import replace

from ogr_suprablock.core.project.compute import CalculationCancelled, compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.support.model import RECTANGLE, TREND_PLUNGE, BoltPattern, Support
from ogr_suprablock.core.support.optimize import _least_fs, optimizing, resolved_support

import test_toppling_analysis as tutorial
from test_support_forces import simple

#: the pattern of tutorial 4 (simple force of 100 kN, active, 20 m, 225/15), optimized with an interval of 0.5 m
PATTERN = BoltPattern("b1", 20.0, TREND_PLUNGE, 225.0, 15.0, optimize=True)


def _project(design: float = 1.0, pattern: BoltPattern = PATTERN, force: float = 100.0):
    project = default_project("metric_kpa").with_section("slope", tutorial.TUTORIAL_1)
    project = project.with_section("joints", tutorial.TUTORIAL_1_JOINTS)
    project = project.with_section("support", Support((simple(force),), (pattern,)))
    return project.with_section("settings", replace(project.section("settings"), design_fs=design))


def _reached(least: dict, design: float) -> bool:
    return all(fs is None or fs >= design for fs in least.values())


def test_the_spacing_is_the_last_one_reached_from_the_interval_up():
    """RF-15, decision 7: Sh = k · Δ from k = 1 while every failure reaches the design factor; the last that does. The
    factors of each spacing computed one by one say which: with FS 1, 2 m (the 2.079 / 1.015 / 2.093 of tutorial 4),
    and the next, 2.5 m, has the planar block under 1."""

    for design in (1.0, 2.0):
        project = _project(design)
        support, said = resolved_support(project)
        k = 1
        while _reached(_least_fs(project, project.section("support").with_spacing((k + 1) * 0.5, (k + 1) * 0.5)),
                       design):
            k += 1
        assert said["found"] and not said["without_bolts"] and said["reason"] is None
        assert said["horizontal_spacing"] == said["vertical_spacing"] == k * 0.5, (design, said)
        assert support.patterns[0].horizontal_spacing == k * 0.5
        assert _reached(said["least_fs"], design)
    assert resolved_support(_project(1.0))[1]["horizontal_spacing"] == 2.0


def test_a_rectangle_keeps_its_ratio_and_the_ratio_moves_the_spacing():
    """RF-15, rule 7: Sv = Sh / r; the ratio and the interval change what is found."""

    square = resolved_support(_project(1.0))[1]
    rectangle = resolved_support(_project(1.0, replace(PATTERN, layout=RECTANGLE, ratio=2.0)))[1]
    assert rectangle["vertical_spacing"] == rectangle["horizontal_spacing"] / 2.0
    assert rectangle["horizontal_spacing"] != square["horizontal_spacing"]
    # a square pattern ignores the ratio (it is 1)
    assert resolved_support(_project(1.0, replace(PATTERN, ratio=2.0)))[1] == square
    finer = resolved_support(_project(1.0, replace(PATTERN, interval=0.3)))[1]
    assert finer["horizontal_spacing"] != square["horizontal_spacing"]


def test_when_no_spacing_reaches_the_design_factor_the_least_is_applied_and_said():
    """RF-17: the least spacing (the interval), with the factor of safety it reaches."""

    support, said = resolved_support(_project(50.0))
    assert not said["found"] and said["horizontal_spacing"] == 0.5 and support.patterns[0].horizontal_spacing == 0.5
    assert said["reason"]["code"] == "support.not_found" and "0.5 × 0.5" in said["reason"]["message"]


def test_when_the_design_factor_is_reached_without_bolts_the_largest_spacing_is_applied_and_said():
    """RF-17: the largest spacing searched, the largest dimension of the face (its 50 m of length)."""

    support, said = resolved_support(_project(0.5))
    assert said["found"] and said["without_bolts"] and said["horizontal_spacing"] == 50.0
    assert said["reason"]["code"] == "support.without_bolts"


def test_only_a_single_pattern_is_optimized():
    """RF-18: with two patterns the spacings are as given and the result says why."""

    project = _project(1.0)
    two = project.with_section("support", replace(project.section("support"),
                                                  patterns=(PATTERN, replace(PATTERN, optimize=False))))
    support, said = resolved_support(two)
    assert support == two.section("support") and said["reason"]["code"] == "support.optimize_many"
    assert not optimizing(two) and optimizing(project)
    plain = project.with_section("support", Support((simple(100.0),), (replace(PATTERN, optimize=False),)))
    assert resolved_support(plain) == (plain.section("support"), None)


def test_the_optimization_can_be_cancelled_and_every_failure_carries_it():
    """RF-16: the search stops with Cancel; the three failures of the host give the same optimization, found once."""

    project = _project(1.5, force=101.0)  # a model not searched yet
    try:
        resolved_support(project, cancelled=lambda: True)
    except CalculationCancelled:
        pass
    else:
        raise AssertionError("not cancelled")
    steps = []
    results = compute(project, progress=lambda done, total: steps.append((done, total)))
    found = {key: result.data["optimization"] for key, result in results.items()}
    assert found["wedge"] == found["planar"] == found["toppling"] and found["wedge"]["found"]
    assert steps and all(0 < done <= total for done, total in steps)
    applied = found["wedge"]["horizontal_spacing"]
    assert results["wedge"].data["support"]["patterns"][0]["horizontal_spacing"] == applied
