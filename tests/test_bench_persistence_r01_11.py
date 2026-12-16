# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-11 (spec 013, RF-22, RF-23): with the slope length given, the persistence of the planar block is the
largest dimension of its sliding plane. Small spacing reduces the section of the maximum block by the ratio P / D (the
plane moved parallel towards the crest, as the bench width moves it; the length along the crest stays); large spacing
does not form the placed block whose plane is longer than P. Per metre, and with the trace length, the length of the
plane in section (spec 013, decision 6). The dialog and the report say what it measures.

External criteria (rule 1): the 500 planar rows of the batch results of tutorial 6 of the reference program (not
named: rule 9; read by :func:`test_probabilistic_validation.batch`, skipped when `../Referencias/` is not there), by
their medians and sample by sample; the probability of failure published in step 3 of the same tutorial (large
spacing); the closed form of a prism whose plane strikes as the crest (its largest dimension is the diagonal
√(s² + L²)).
Not to be changed to make a change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import math
import statistics
from dataclasses import replace

import test_toppling_analysis as toppling_cases
from _gui import program
from _probabilistic import tutorial_5
from test_probabilistic_validation import batch
from test_report_r01_10 import _computed, _items, _report

from ogr_suprablock.core.bench.model import LARGE, SMALL, TRACE_LENGTH, Bench, JointLength, Persistence
from ogr_suprablock.core.bench.persistence import JointLimit
from ogr_suprablock.core.planar.analysis import options_of as planar_options
from ogr_suprablock.core.planar.analysis import planar_results
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.run import run
from ogr_suprablock.core.probabilistic.summary import summary
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import Material, Slope, SlopeFace, UpperFace

#: the processes of the probabilistic runs of these tests (as test_bench_validation)
PROCESSES = 4
#: the slope of the tests of spec 013 with its length given: a face of 60°, 15 m, 25 m long, a horizontal upper face
SLOPE = Slope(face=SlopeFace(60.0, 180.0, 15.0, False, False, 25.0), upper_face=UpperFace(0.0, 180.0, False, 7.5))
#: a plane of 45° striking as the crest: its face is a rectangle s × L, s = 15 / sin 45° in section
JOINTS = toppling_cases.toppling_joints(((45.0, 180.0),), 2.0, toppling_cases.prop("p1", 0.0, 35.0))
SECTION = 15.0 / math.sin(math.radians(45.0))


def _close(value, expected, relative=1e-9):
    assert abs(value - expected) <= relative * max(abs(expected), 1.0), (value, expected)


def _planar(limit=None, slope=SLOPE, joints=JOINTS):
    options = replace(planar_options(default_project("metric_kpa").section("settings")), persistence=limit)
    return planar_results(slope, joints, options)


def _small(length, which=None):
    return JointLimit(SMALL, which or "persistence", 0.5, (length, None))


# ------------------------------------------------------------ RF-1: the closed forms


def test_small_spacing_reduces_the_section_by_the_ratio_to_the_largest_dimension():
    [block] = _planar()["blocks"]
    largest = math.hypot(SECTION, 25.0)  # the diagonal of the rectangle of the plane
    _close(block["plane_length"], largest)
    [reduced] = _planar(_small(20.0))["blocks"]
    ratio = 20.0 / largest
    _close(reduced["areas"]["joint"] / reduced["slope_length"], SECTION * ratio)  # the section, by the ratio
    _close(reduced["slope_length"], 25.0)  # the length along the crest stays
    _close(reduced["volume"], block["volume"] * ratio ** 2)
    _close(reduced["height"], 15.0 * ratio)
    _close(reduced["fs"], block["fs"])
    # as in the reference, the plane reduced may stay longer than the persistence: here its diagonal
    _close(reduced["plane_length"], math.hypot(SECTION * ratio, 25.0))
    assert reduced["plane_length"] > 20.0 and reduced["scaled_by"] == "persistence"
    # a persistence longer than the plane leaves the block whole
    [whole] = _planar(_small(1.01 * largest))["blocks"]
    _close(whole["volume"], block["volume"])


def test_large_spacing_compares_the_largest_dimension_of_the_placed_block():
    placed_largest = math.hypot(0.5 * SECTION, 25.0)  # the block from mid-height of the face
    data = _planar(JointLimit(LARGE, "persistence", 0.5, (0.99 * placed_largest, None)))
    assert not data["blocks"] and data["skipped"][0]["reason"]["code"] == "bench.planar_short"
    [placed] = _planar(JointLimit(LARGE, "persistence", 0.5, (1.01 * placed_largest, None)))["blocks"]
    _close(placed["height"], 7.5)
    _close(placed["plane_length"], placed_largest)


def test_with_the_trace_length_the_plane_is_measured_in_section():
    # review R01-25, RF-2: an automatic length is no longer per metre: its block is the one of 25 m given
    automatic = replace(SLOPE, face=replace(SLOPE.face, use_default_length=True, length=7.0))
    given = replace(SLOPE, face=replace(SLOPE.face, use_default_length=False, length=25.0))
    [reduced] = _planar(_small(10.0), automatic)["blocks"]
    [same] = _planar(_small(10.0), given)["blocks"]
    _close(reduced["slope_length"], 25.0)
    _close(reduced["areas"]["joint"], same["areas"]["joint"])
    [traced] = _planar(_small(10.0, TRACE_LENGTH))["blocks"]
    _close(traced["areas"]["joint"] / traced["slope_length"], 10.0)
    _close(traced["slope_length"], 25.0)


def test_a_planar_block_shorter_than_the_slope_is_reduced_about_its_corner():
    """A plane oblique to the crest (45/160) that leaves the slope through the upper face inside the length: moving it
    is a homothety, so its plane measures the persistence."""

    joints = toppling_cases.toppling_joints(((45.0, 160.0),), 2.0, toppling_cases.prop("p1", 0.0, 35.0))
    wide = replace(SLOPE, upper_face=replace(SLOPE.upper_face, bench_width=30.0))
    [block] = _planar(None, wide, joints)["blocks"]
    assert block["areas"]["joint"] < 0.5 * SECTION * 25.0  # not the whole rectangle: shorter than the slope
    [reduced] = _planar(_small(0.8 * block["plane_length"]), wide, joints)["blocks"]
    _close(reduced["plane_length"], 0.8 * block["plane_length"], 1e-6)
    _close(reduced["volume"], block["volume"] * 0.8 ** 3, 1e-6)


# ------------------------------------------------------------ RF-1: tutorial 6 of the reference


def _reference_rows() -> list[dict]:
    return batch("Tutorial 6 - Bench and Persistence (final)")["planar"]


def _row(row: dict, key: str) -> float:
    return float(next(v for k, v in row.items() if k.startswith(key)))


def _tutorial_6_slope(upper_dip: float) -> Slope:
    """Its slope (70/045, 20 m high, 50 m long, the bench width 7 m) with the upper face of a sample."""

    return Slope(face=SlopeFace(70.0, 45.0, 20.0, False, False, 50.0),
                 upper_face=UpperFace(upper_dip, 45.0, False, 7.0), material=Material(26.0))


def test_each_planar_sample_of_tutorial_6_is_the_block_of_the_reference():
    """Sample by sample: each row's plane (its sliding direction) on its slope (its upper face). The ratio of a row
    reduced is its backbreak over that of the maximum block (7 m, the bench width); the persistence it took is that
    ratio times the largest dimension of the plane of the maximum block, and falls in its distribution (exponential,
    20 to 35 m: one row reaches 36.1 m, 3 % over, by the rounding of the file). With it the block of the program has
    the volume, the backbreak and the largest dimension of the plane of the row; the rows not reduced, those of the
    maximum block."""

    rows = _reference_rows()
    assert len(rows) == 500
    taken = []
    for row in rows:
        slope = _tutorial_6_slope(_row(row, "Upper Face Angle"))
        joints = toppling_cases.toppling_joints(((_row(row, "Sliding Direction (Plunge)"),
                                                  _row(row, "Sliding Direction (Trend)")),), 2.0,
                                                toppling_cases.prop("p1", 0.0, 35.0))
        [maximum] = _planar(None, slope, joints)["blocks"]
        backbreak = _row(row, "Backbreak Distance")
        block = maximum
        if backbreak < maximum["backbreak"] - 1e-6:
            persistence = backbreak / maximum["backbreak"] * maximum["plane_length"]
            taken.append(persistence)
            [block] = _planar(_small(persistence), slope, joints)["blocks"]
        for key, column in (("volume", "Wedge Volume"), ("backbreak", "Backbreak Distance"),
                            ("plane_length", "Failure Plane Length"), ("height", "Wedge Height")):
            assert abs(block[key] / _row(row, column) - 1.0) <= 0.01, (row["ID"], key, block[key], _row(row, column))
    assert len(taken) == 462 and min(taken) >= 20.0 - 0.01 and max(taken) <= 35.0 * 1.05, (min(taken), max(taken))


def test_the_medians_of_the_planar_blocks_of_tutorial_6():
    """The spec's validation: the model of tutorial 6 (small spacing, exponential of mean 25 m between 20 and 35 m,
    the bench width 7 m, the dip of the face without distribution), 500 samples of Monte Carlo: the medians of volume,
    height and largest dimension of the plane within 10 % of those of its 500 rows (148.2 m³, 5.95 m, 30.26 m; the
    program gave 608.8 m³, 9.87 m and 50.95 m before R01-11); its probability of failure does not change (the joint
    has no cohesion)."""

    rows = _reference_rows()
    project = tutorial_5(500, "monte_carlo")
    slope = project.section("slope")
    slope = replace(slope, upper_face=replace(slope.upper_face, bench_width=7.0),
                    distributions={k: v for k, v in slope.distributions if k != "face.dip"})
    length = JointLength(True, 25.0, Distribution("exponential", 0.0, 5.0, 10.0))
    project = project.with_section("slope", slope).with_section("bench", Bench(Persistence(True, "persistence", SMALL,
                                                                                              length, length)))
    data = run(project, "planar", count=PROCESSES)
    blocks = data["blocks"]
    for key, column in (("volume", "Wedge Volume"), ("height", "Wedge Height"),
                        ("plane_length", "Failure Plane Length")):
        found = statistics.median(b[key] for b in blocks)
        expected = statistics.median(_row(r, column) for r in rows)
        assert abs(found / expected - 1.0) < 0.10, (key, found, expected)
    reference = sum(1 for r in rows if _row(r, "Factor of Safety") < 1.0) / (500 * 4)
    found = summary(data, "planar")["probability_of_failure"]
    assert abs(found - reference) <= 3.0 * math.sqrt(2.0 * reference * (1.0 - reference) / 2000), (found, reference)


def test_large_spacing_of_tutorial_6_gives_its_published_probability():
    """Step 3 of tutorial 6 (its help): the model of tutorial 5 (the bench width 10 m) with the persistence of both
    joints exponential of mean 40 m between 20 and 80 m and large spacing, 500 samples of Monte Carlo: the probability
    of failure of the planar block 0.106 within 3 combined binomial standard errors (500 × 4 generated in each); the
    program gave 0.1685 before R01-11."""

    project = tutorial_5(500, "monte_carlo")
    length = JointLength(True, 40.0, Distribution("exponential", 0.0, 20.0, 40.0))
    project = project.with_section("bench", Bench(Persistence(True, "persistence", LARGE, length, length)))
    found = summary(run(project, "planar", count=PROCESSES), "planar")["probability_of_failure"]
    tolerance = 3.0 * math.sqrt(2.0 * 0.106 * (1.0 - 0.106) / 2000)
    assert abs(found - 0.106) <= tolerance, found


# ------------------------------------------------------------ RF-2: the dialog and the report


def test_the_dialog_says_what_the_persistence_measures_in_the_planar_failure():
    from ogr_ui.i18n import set_language
    from PySide6.QtWidgets import QLabel

    from ogr_suprablock.gui.bench.dialog import BenchEditor

    for language, largest, section in (("en", "largest dimension", "in section"),
                                       ("es", "mayor dimensión", "en la sección")):
        set_language(language)
        try:
            with program() as app:
                window = app.new_project()
                editor = window.open_bench_dialog("persistence").findChild(BenchEditor)
                notes = " ".join(label.text() for label in editor.findChildren(QLabel))
                assert largest in notes and section in notes, notes
        finally:
            set_language("en")


def _settings_rows(project, language="en") -> dict[str, str]:
    workspace, pid = _computed(project)
    found = _report(workspace, pid, language)["html"]
    rows = {}
    for kind, value in _items(found):
        if kind == "table":
            rows.update({r[0]: r[1] for r in value if len(r) == 2})
    return rows


def _with_persistence(spacing: str, automatic: bool = False, planar: bool = True, which: str = "persistence"):
    project = tutorial_5(4, "monte_carlo")
    length = JointLength(True, 25.0)
    project = project.with_section("bench", Bench(Persistence(True, which, spacing, length, length)))
    if automatic:
        slope = project.section("slope")
        project = project.with_section("slope", replace(slope, face=replace(slope.face, use_default_length=True)))
    if not planar:
        settings = project.section("settings")
        project = project.with_section("settings", replace(settings, analyses={**settings.analyses, "planar": False}))
    return project


def test_the_report_says_what_the_persistence_measures_in_the_planar_failure():
    name = "Persistence in the planar failure"
    small = _settings_rows(_with_persistence(SMALL))[name]
    assert "largest dimension" in small and "section" in small and "length along the crest stays" in small, small
    large = _settings_rows(_with_persistence(LARGE))[name]
    assert "largest dimension" in large and "not formed" in large, large
    # review R01-25: with an automatic length too (25 m); by the trace length, in section
    automatic = _settings_rows(_with_persistence(SMALL, automatic=True))[name]
    assert "largest dimension" in automatic, automatic
    traced = _settings_rows(_with_persistence(SMALL, which=TRACE_LENGTH))[name]
    assert "in section" in traced and "largest" not in traced, traced
    spanish = _settings_rows(_with_persistence(SMALL), "es")["Persistencia en la rotura plana"]
    assert "mayor dimensión" in spanish, spanish
    # without persistence, or without the planar failure, no row
    assert name not in _settings_rows(tutorial_5(4, "monte_carlo"))
    assert name not in _settings_rows(_with_persistence(SMALL, planar=False))
