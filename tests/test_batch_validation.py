# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017, «Validación numérica» (b), decisions 29 and 30: the files of results of the batch against those of the
tutorial 7 of the reference program (rule 1).

Its tutorial 7 computes by batch the projects of its tutorials 1, 3 and 4 (deterministic) and 5 and 6 (probabilistic)
and leaves their files of results, as text separated by commas, in `../Referencias/Ejemplos/` (third-party material,
never versioned: the tests that read them are skipped with the reason when they are not there; the program of
reference is not named, rule 9). The projects are built with the data the tests of specs 004–008, 012 and 013 already
transcribe, written to files and computed by ``batch_run``; then every column of its file is compared with ours, by
its title, each row by its joints. Not to be changed to make a change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import math
import os
import re
import shutil
import tempfile
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

from _batch import read_sections, save, tutorial_1, tutorial_3, tutorial_4
from _probabilistic import tutorial_5
from scipy import stats
from test_probabilistic_validation import batch as reference

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace

#: decision 29: the title of each column of the reference (without its unit) → the key of ours (spec 010)
WEDGE = {"Factor of Safety": "fs", "Wedge Volume": "volume", "Wedge Weight": "weight", "Wedge Height": "height",
         "Area (Joint 1)": "area_joint_1", "Area (Joint 2)": "area_joint_2", "Area (Slope Face)": "area_face",
         "Area (Upper Face)": "area_upper_face", "Slope Height": "slope_height", "Slope Angle": "slope_angle",
         "Unit Weight": "unit_weight", "Bench Width": "bench_width", "Backbreak Distance": "backbreak",
         "Force (Joint 1)": "force_joint_1", "Force (Joint 2)": "force_joint_2", "Stress (Joint 1)": "stress_joint_1",
         "Stress (Joint 2)": "stress_joint_2", "Strength (Joint 1)": "strength_joint_1",
         "Strength (Joint 2)": "strength_joint_2", "Driving Force": "driving_force",
         "Resisting Force": "resisting_force", "Required Support Pressure": "required_pressure",
         "Sliding Direction (Plunge)": "sliding_plunge", "Sliding Direction (Trend)": "sliding_trend",
         "Line Of Intersection (Plunge)": "intersection_plunge", "Line Of Intersection (Trend)": "intersection_trend",
         "Line Of Intersection (Length)": "intersection_length", "Trace Length (Joint 1)": "trace_joint_1",
         "Trace Length (Joint 2)": "trace_joint_2", "Persistence (Joint 1)": "persistence_joint_1",
         "Persistence (Joint 2)": "persistence_joint_2",
         "Intersection Angle Slope Face (J1/J2)": "angle_face_j1_j2",
         "Intersection Angle Upper Face (J1/J2)": "angle_upper_j1_j2",
         "Intersection Angle Slope Face (J1/Crest)": "angle_face_j1_crest",
         "Intersection Angle Upper Face (J1/Crest)": "angle_upper_j1_crest",
         "Intersection Angle Slope Face (J2/Crest)": "angle_face_j2_crest",
         "Intersection Angle Upper Face (J2/Crest)": "angle_upper_j2_crest",
         "Joint 1 Info": "joint_1", "Joint 2 Info": "joint_2", "Basal Joint Info": "basal_joint"}
PLANAR = {"Factor of Safety": "fs", "Wedge Volume": "volume", "Wedge Weight": "weight", "Wedge Height": "height",
          "Slope Height": "slope_height", "Area (Slope Face)": "area_face", "Area (Upper Face)": "area_upper_face",
          "Unit Weight": "unit_weight", "Failure Plane Angle": "plane_angle", "Upper Face Angle": "upper_angle",
          "Tension Crack Angle": "crack_angle", "Sliding Direction (Trend)": "sliding_trend",
          "Sliding Direction (Plunge)": "sliding_plunge", "Waviness": "waviness", "Bench Width": "bench_width",
          "Backbreak Distance": "backbreak", "Failure Plane Length": "plane_length", "Slope Length": "slope_length",
          "Tension Crack Length": "crack_length", "Normal Force": "normal_force", "Normal Stress": "normal_stress",
          "Shear Strength": "shear_strength", "Driving Force": "driving_force", "Resisting Force": "resisting_force",
          "Required Support Pressure": "required_pressure", "Joint Info": "joint"}
#: «?» is the Σ the text file lost (saved in Latin-1): «Σ Sliding Block Vol.»
TOPPLING = {"Factor of Safety": "fs", "? Sliding Block Vol.": "volume_sliding", "? Toppling Block Vol.": "volume_toppling",
            "? Flexural Bending Block Vol.": "volume_flexural", "? Shearing Block Vol.": "volume_shearing",
            "? Stable Block Vol.": "volume_stable", "? Failing Block Vol.": "volume_failing",
            "? Block Vol.": "volume", "? Failing Block Wt.": "weight_failing", "? Block Wt.": "weight",
            "Slope Height": "slope_height", "Unit Weight": "unit_weight", "Overall Base Inclination": "overall_base",
            "Joint Info": "joint"}
MAPS = {"wedge": WEDGE, "planar": PLANAR, "toppling": TOPPLING}
#: decision 29: what is not compared, and why. The «Slope Angle» of the planar block and of the toppling: the file of
#: the reference writes 0 with a face of 70° (spec 005, its test of tutorial 1). The forces, stresses and strengths of the
#: basal joint of a wedge that has none: 0 there, «N/A» here (decision 19; the reference's help says N/A).
NOT_COMPARED = {"planar": {"Slope Angle"}, "toppling": {"Slope Angle"},
                "wedge": {"Force (Basal)", "Stress (Basal)", "Strength (Basal)"}}
#: the line of intersection of a wedge: the reference writes its upward sense (plunge −51.84, trend 256.40), spec 004
#: the downward one (51.84, 76.40); the same line, compared as a line
LINE = ("intersection_plunge", "intersection_trend")
#: the columns the file of the reference writes 0 where the block-toppling model has no such block (spec 018): «N/A»
#: here (RF-14)
ZERO_IS_NOT_APPLICABLE = {"volume_flexural", "volume_shearing"}
#: the failures of a tutorial not compared, and why: the toppling of tutorial 3, which spec 007 found not reproducible
#: (its decision 2, an anomaly reported then: 0.705 here, 0.217 there; its wedges and planar block are at 15 digits)
NOT_REPRODUCED = {("Tutorial 3 - Water Pressure (final)", "toppling")}
TITLES = {"wedge": "Wedge Results", "planar": "Planar Results", "toppling": "Toppling Results"}
UNIT = re.compile(r" \((m|m2|m3|kN|kPa|kN/m3|.)\)$")
RELATIVE = 1e-6  # the tolerance of specs 004–006 (the file of the reference has 15 digits)


@contextmanager
def _folder():
    path = Path(tempfile.mkdtemp(prefix="ogr-suprablock-tutorial-7-"))
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def _ours(path: Path, folder: Path) -> tuple[dict, dict]:
    """The rows of each failure of our file of results of the project at ``path``, by the key of each column."""

    result = call(Workspace(), "batch_run", paths=[str(path)], output_folder=str(folder), kind="csv")
    [entry] = result["projects"]
    assert entry["state"] == "computed", entry
    tables = read_sections(Path(entry["results"]))
    workspace = Workspace()
    pid = call(workspace, "project_open", path=str(path))["project_id"]
    out = {}
    for analysis, title in TITLES.items():
        keys = [c["key"] for c in call(workspace, "results_table", project_id=pid, analysis=analysis,
                                       columns="all", filtered=False)["columns"]]
        header, rows = tables[title]
        assert len(header) == len(keys)
        out[analysis] = [dict(zip(keys, row)) for row in rows]
    return out, entry


def _number(text: str) -> float:
    return float(text)


def _compare(name: str, ours: dict, theirs: dict) -> list[str]:
    """Every column of each row of the reference against ours; the problems found."""

    problems = []
    for analysis, mapping in MAPS.items():
        if (name, analysis) in NOT_REPRODUCED:
            continue
        reference_rows = theirs[analysis]
        if analysis == "wedge":
            index = lambda r: (r.get("Joint 1 Info", r.get("joint_1")), r.get("Joint 2 Info", r.get("joint_2")))  # noqa: E731
        else:
            index = lambda r: r.get("Joint Info", r.get("joint"))  # noqa: E731
        by_joints = {(r["joint_1"], r["joint_2"]) if analysis == "wedge" else r["joint"]: r for r in ours[analysis]}
        assert len(by_joints) == len(ours[analysis]) == len(reference_rows), (name, analysis)
        for row in reference_rows:
            mine = by_joints[index(row)]
            for title, text in row.items():
                bare = UNIT.sub("", title)
                if bare == "ID" or bare in NOT_COMPARED.get(analysis, ()):
                    continue
                key = mapping[bare]
                got = mine[key]
                try:
                    expected = float(text)
                except ValueError:
                    if got != text:
                        problems.append(f"{name} {analysis} {index(row)} {bare}: {got!r} ≠ {text!r}")
                    continue
                if got == "N/A" and expected == 0.0 and key in ZERO_IS_NOT_APPLICABLE:
                    continue
                value = _number(got)
                if key in LINE and float(row[next(t for t in row if UNIT.sub("", t) == "Line Of Intersection (Plunge)")]) < 0:
                    # the other sense of the same line: plunge −p, trend t ± 180
                    value = -value if key == "intersection_plunge" else (value + 180.0) % 360.0
                if abs(value - expected) > RELATIVE * max(abs(expected), 1.0):
                    problems.append(f"{name} {analysis} {index(row)} {bare}: {value!r} ≠ {expected!r}")
    return problems


def test_tutorial_7_the_deterministic_files_column_by_column():
    """Decision 29: tutorials 1 (dry), 3 (its water) and 4 (its seismic load): every column of the three wedges, the
    planar block and the toppling joint at 1e-6 relative, as the file of the reference writes them (15 digits); the
    toppling of tutorial 3 is not compared (spec 007, decision 2)."""

    cases = (("Tutorial 1 - Quick Start (final)", tutorial_1()), ("Tutorial 3 - Water Pressure (final)", tutorial_3()),
             ("Tutorial 4 – Support (final)", tutorial_4()))
    problems = []
    with _folder() as folder:
        for name, project in cases:
            theirs = reference(name)
            path = save(project, folder / f"{name.split(' - ')[0].split(' – ')[0]}.ogrsb")
            ours, _entry = _ours(path, folder / "out")
            problems += _compare(name, ours, theirs)
    assert not problems, "\n".join(problems)


# ------------------------------------------------------------ decision 30: the probabilistic ones


def _se(p: float, n: int) -> float:
    return math.sqrt(max(p * (1.0 - p), 1e-12) / n)


@contextmanager
def _processes(count: int):
    """The probabilistic pool limited to ``count`` processes, as the heavy tests of spec 012 do; given back after."""

    before = os.environ.get("OGR_SUPRABLOCK_WORKERS")
    os.environ["OGR_SUPRABLOCK_WORKERS"] = str(count)
    try:
        yield
    finally:
        if before is None:
            del os.environ["OGR_SUPRABLOCK_WORKERS"]
        else:
            os.environ["OGR_SUPRABLOCK_WORKERS"] = before


def _tutorial_6():
    """Its model (from the test of spec 013), with the bench design off: its file of results has the samples of the
    model, not the sweep of bench face angles."""

    from test_bench_validation import _tutorial_6 as bench_tutorial

    project = bench_tutorial(500)
    bench = project.section("bench")
    project = project.with_section("bench", replace(bench, design=replace(bench.design, active=False)))
    return project.with_section("settings", replace(project.section("settings"), sampling="monte_carlo"))


def test_tutorial_7_the_probabilistic_files_within_their_statistics():
    """Decision 30: tutorials 5 and 6 by batch with 500 samples of Monte Carlo, as their files: the probability of
    failure of each failure that our file gives (the rows with a factor below 1 over the blocks generated) against the
    one its rows give (without its last row, the block of the means), within 3 combined binomial standard errors (its
    generator is another); the factors of the planar blocks of tutorial 5, Kolmogorov-Smirnov of two samples at 0.01."""

    pairs = {"wedge": 6, "planar": 4, "toppling": 4}
    cases = (("Tutorial 5 - Sensitivity&Probabilistic Analysis (final)",
              tutorial_5(samples=500, sampling="monte_carlo")),
             ("Tutorial 6 - Bench and Persistence (final)", _tutorial_6()))
    with _folder() as folder, _processes(4):
        for name, project in cases:
            theirs = reference(name)
            path = save(project, folder / f"{name.split(' - ')[0]}.ogrsb")
            ours, entry = _ours(path, folder / "out")
            for analysis, rows in ours.items():
                generated = 500 * pairs[analysis]
                factors = [float(r["fs"]) for r in rows if r["fs"] not in ("N/A", "∞ (stable)")]
                p_ours = sum(f < 1.0 for f in factors) / generated
                assert abs(p_ours - entry["failures"][analysis]["probability_of_failure"]) < 1e-12, (name, analysis)
                reference_factors = [float(r["Factor of Safety"]) for r in theirs[analysis][:-1]
                                     if r["Factor of Safety"] not in ("N/A",)]
                p_theirs = sum(f < 1.0 for f in reference_factors) / generated
                error = 3.0 * math.hypot(_se(p_theirs, generated), _se(p_ours, generated))
                assert abs(p_ours - p_theirs) < error, (name, analysis, p_ours, p_theirs, error)
                if name.startswith("Tutorial 5") and analysis == "planar":
                    finite = [f for f in factors if math.isfinite(f)]
                    assert stats.ks_2samp(finite, reference_factors).pvalue > 0.01
