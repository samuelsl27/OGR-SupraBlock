# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012, «Validación numérica»: the probabilistic analysis against external references (rule 1).

Each test says its source and its tolerance. The program of reference is not named (rule 9): «tutorial 5» and
«tutorial 6» are those of its help, and their «batch results» the text files its tutorial 7 leaves in
`../Referencias/Ejemplos/` (third-party material, never versioned: the tests that read them are skipped with the reason
when they are not there). Not to be changed to make a change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import math
import unittest
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

from _probabilistic import tutorial_5
from scipy import stats

from ogr_suprablock.core.joints.model import default_joints, with_family
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.run import run
from ogr_suprablock.core.probabilistic.summary import summary
from ogr_suprablock.core.project.compute import ANALYSES
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import Slope, SlopeFace, UpperFace

REFERENCES = Path(__file__).resolve().parent.parent.parent / "Referencias"


@lru_cache(maxsize=None)
def batch(name: str) -> dict[str, list[dict]]:
    """The rows of each failure of the batch results ``name`` (tutorial 7), by the titles of its columns."""

    found = sorted(REFERENCES.rglob(f"{name} - Results.txt")) if REFERENCES.is_dir() else []
    if not found:
        raise unittest.SkipTest(f"the batch results {name!r} are not under {REFERENCES}")
    sections: dict[str, list[dict]] = {}
    head, current = None, None
    for line in found[0].read_text(encoding="latin-1").splitlines():
        if line.endswith("Analysis") and "," not in line:
            current, head = line.split()[0].lower(), None
            sections[current] = []
        elif current and line.strip():
            cells = line.split(",")
            if head is None:
                head = cells
            else:
                sections[current].append(dict(zip(head, cells)))
    return sections


def _factors(rows: list[dict]) -> list[float]:
    return [float(r["Factor of Safety"]) for r in rows]


def _data(factors: list[float], generated: int) -> dict:
    return {"design_fs": 1.0, "wedges": [{"fs": f} for f in factors], "probabilistic": {"generated": generated}}


# ------------------------------------------------------------ (b) the counts and the cap, exact


def test_the_counts_and_the_cap_of_the_wedges_of_tutorial_6():
    """Tutorial 6 by batch: its 1634 factors of the wedge, of 500 samples × 6 pairs generated, give its capture 162
    (four decimals): probability of failure 0.3433 and of sliding 0.6304; with the cap of 100 (RF-14): mean 1.3523,
    standard deviation 4.3512, minimum 0.5903, maximum 100 and the lognormal reliability index −0.5857."""

    factors = _factors(batch("Tutorial 6 - Bench and Persistence (final)")["wedge"])
    assert len(factors) == 1634
    found = summary(_data(factors, 500 * 6), "wedge", cap=100.0)
    assert abs(found["probability_of_failure"] - 0.3433) < 5e-5 and abs(found["probability_of_sliding"] - 0.6304) < 5e-5
    assert abs(found["mean"] - 1.3523) < 5e-5 and abs(found["std"] - 4.3512) < 5e-5
    assert abs(found["minimum"] - 0.5903) < 5e-5 and found["maximum"] == 100.0
    assert abs(found["reliability_lognormal"] - (-0.5857)) < 5e-5
    assert found["cap"] == 100.0


def test_the_counts_of_tutorial_5():
    """Tutorial 5 by batch (500 samples, Monte Carlo): failed over generated 1033/3000 (6 pairs), 471/2000 and 487/2000
    (4 joints)."""

    sections = batch("Tutorial 5 - Sensitivity&Probabilistic Analysis (final)")
    for analysis, generated, failed in (("wedge", 3000, 1033), ("planar", 2000, 471), ("toppling", 2000, 487)):
        found = summary(_data(_factors(sections[analysis]), generated), "wedge")
        assert found["failed"] == failed and abs(found["probability_of_failure"] - failed / generated) < 1e-15


# ------------------------------------------------------------ (c) the mean block of tutorial 5


def test_the_mean_block_of_tutorial_5():
    """RF-10: the last row of each failure of its batch results is the block of the means: wedges 1–3
    1.31387316799146, 1–4 and 3–4 0.83909963117728 (1e-9); planar 0.83909963117728 (1e-9); toppling
    0.820387948987517 (1e-6, the search of the factor of the toppling, spec 006)."""

    data = run(tutorial_5(samples=2), "wedge")["probabilistic"]["mean"]
    wedges = {tuple(w["joints"]): w["fs"] for w in data["wedges"]}
    for joints, expected in (((1, 3), 1.31387316799146), ((1, 4), 0.83909963117728), ((3, 4), 0.83909963117728)):
        assert abs(wedges[joints] - expected) < 1e-9, joints
    [planar] = run(tutorial_5(samples=2), "planar")["probabilistic"]["mean"]["blocks"]
    assert planar["joint"] == 4 and abs(planar["fs"] - 0.83909963117728) < 1e-9
    assert abs(planar["volume"] - 1638.73127643751) < 1e-6
    [toppling] = run(tutorial_5(samples=2), "toppling")["probabilistic"]["mean"]["orientations"]
    assert toppling["joint"] == 2 and abs(toppling["fs"] - 0.820387948987517) < 1e-6


# ------------------------------------------------------------ (d) tutorial 5 whole, and (g) its distributions


@lru_cache(maxsize=None)
def _tutorial_5(analysis: str) -> dict:
    return run(tutorial_5(), analysis)


def test_the_probabilities_of_failure_of_tutorial_5():
    """Tutorial 5, its text: with 1000 samples of Latin Hypercube, probabilities of failure of about 0.342 (wedge),
    0.236 (planar) and 0.243 (toppling); within 3 binomial standard errors with n = 1000 samples (its generator is
    another)."""

    for analysis, expected in (("wedge", 0.342), ("planar", 0.236), ("toppling", 0.243)):
        found = _tutorial_5(analysis)["probabilistic"]["summary"]
        error = 3.0 * math.sqrt(expected * (1.0 - expected) / 1000.0)
        assert abs(found["probability_of_failure"] - expected) < error, (analysis, found["probability_of_failure"])
        assert found["generated"] == 1000 * (6 if analysis == "wedge" else 4)


def test_the_distributions_of_tutorial_5_against_its_batch_results():
    """NFR (g), decision 13: the dip of the upper face, the plunge of sliding and the factor of the planar blocks of
    our 1000 samples against its 499 (without its mean block, the last row), Kolmogorov-Smirnov of two samples at the
    level 0.01."""

    rows = batch("Tutorial 5 - Sensitivity&Probabilistic Analysis (final)")["planar"][:-1]
    assert len(rows) == 499
    ours = _tutorial_5("planar")["blocks"]
    pairs = ((lambda r: r["sampled"]["slope.upper_face.dip"], "Upper Face Angle"),
             (lambda r: r["sliding"]["plunge"], "Sliding Direction (Plunge)"),
             (lambda r: r["fs"], "Factor of Safety"))
    for read, title in pairs:
        # the titles end with their unit, the degree written in an encoding the file does not say
        theirs = [float(next(v for k, v in r.items() if k.startswith(title))) for r in rows]
        test = stats.ks_2samp([read(r) for r in ours], theirs)
        assert test.pvalue > 0.01, (title, test)


# ------------------------------------------------------------ (f) a closed solution


def test_a_dry_plane_without_cohesion_against_the_truncated_normal():
    """NFR (f), decision 12: FS = tan φ/tan ψ, so P(FS < 1) = P(φ < ψ); φ normal of mean 38°, σ 3°, ±9°, and ψ 35°:
    (Φ(−1) − Φ(−3))/(Φ(3) − Φ(−3)) = 0.157731…; 2000 samples of Latin Hypercube, ±0.001 (the error of one stratified
    monotone variable is below 1/N)."""

    slope = Slope(face=SlopeFace(60.0, 180.0, 20.0, False, False, 50.0), upper_face=UpperFace(0.0, 180.0, False, 20.0))
    joints = default_joints()
    prop = replace(joints.properties[0], parameters={**joints.properties[0].parameters, "mohr_coulomb": (0.0, 38.0, 0)},
                   distributions={"friction_angle": Distribution("normal", 3.0, 9.0, 9.0)})
    joints = with_family(replace(joints, properties=(prop,)), 0,
                         orientations=(replace(joints.families[0].orientations[0], dip=35.0, dip_direction=180.0),))
    project = default_project("metric_kpa").with_section("slope", slope).with_section("joints", joints)
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=True, samples=2000))
    deterministic = ANALYSES["planar"].compute(project, lambda: False, None)["blocks"][0]
    assert abs(deterministic["fs"] - math.tan(math.radians(38.0)) / math.tan(math.radians(35.0))) < 1e-12
    found = run(project, "planar")["probabilistic"]["summary"]
    phi = stats.norm.cdf
    expected = (phi(-1.0) - phi(-3.0)) / (phi(3.0) - phi(-3.0))
    assert found["generated"] == 2000 and found["valid"] == 2000
    assert abs(found["probability_of_failure"] - expected) < 1e-3, (found["probability_of_failure"], expected)
