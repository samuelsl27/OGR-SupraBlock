# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-31, «Validación»: the new random and sensitivity variables against what the program of reference
publishes (rule 1).

The programs of reference are not named (rule 9): «tutorial 11 of planar sliding» and «tutorial 2 of toppling» are
those of their help, read in `../Referencias/`. Each test says its source and its tolerance. The factor of safety is
homogeneous in the units: tutorial 11 is given in tonnes and metres and computed in them (γ 2.6, γw 0.981 t/m³, the
bolt in t/m), as the tests of spec 009 do. Not to be changed to make a change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
from scipy import stats

from ogr_suprablock.core.joints.model import Family, JointProperty, Joints, Orientation, default_parameters
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.run import run
from ogr_suprablock.core.project.compute import ANALYSES
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.sensitivity.rows import Row
from ogr_suprablock.core.sensitivity.sweep import sweep
from ogr_suprablock.core.sensitivity.variables import Block, apply
from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.support.model import TREND_PLUNGE, BoltProperty, SpotBolt, Support
from ogr_suprablock.core.support.model import default_parameters as bolt_parameters
from ogr_suprablock.core.water.model import MID_HEIGHT, PERCENT_FILLED, Groundwater, Water

import test_planar_validation as planar_cases

SAMPLES = 1000
FORCE = "bolt.b1.tensile_capacity"


def _only(project, analysis: str):
    settings = project.section("settings")
    return project.with_section("settings", replace(settings, analyses={k: k == analysis for k in settings.analyses}))


# ------------------------------------------------------------ tutorial 11 of planar sliding (RF-2, RF-3)


def _tutorial_11(force: float = 200.0, distribution: Distribution | None = None):
    """Its initial file: the slope of 50° and 60 m, upper face 10°, plane 35°, c 0, φ 35°, γ 2.6 t/m³, per metre; the
    water at 50 % with the peak at mid-height (γw 0.981); an active simple bolt of ``force`` t/m. Its plunge is not
    shown: 40°, that of tutorial 4 of the same program, into the slope, which gives the normal and driving forces it
    publishes (the bolt adds 193.2 to N and takes 51.8 from D: 75° to the plane of 35°)."""

    project = default_project("metric_kpa")
    project = project.with_section("slope", planar_cases._slope(50.0, 60.0, upper=10.0, unit_weight=2.6))
    project = project.with_section("joints", planar_cases._joints(35.0, parameters=(0.0, 35.0, 0.0)))
    project = project.with_section("water", Water(groundwater=Groundwater(PERCENT_FILLED, 0.0, 0.981, 1.0, 50.0,
                                                                          MID_HEIGHT)))
    prop = BoltProperty("b1", "Bolt Property 1", "#0072b2", "simple_bolt_force",
                        {**bolt_parameters(), "simple_bolt_force": (force, 0.0, 0.0, 0.0, math.inf, 0.0)},
                        distributions={"tensile_capacity": distribution} if distribution else {})
    project = project.with_section("support", Support((prop,), spot_bolts=(
        SpotBolt("b1", 200.0, TREND_PLUNGE, 0.0, 40.0, horizontal=0.5, vertical=30.0),)))
    return _only(project, "planar")


def _planar_block(project) -> dict:
    [block] = ANALYSES["planar"].compute(project, lambda: False, None)["blocks"]
    return block


def _force_of_unit_factor() -> float:
    """The force at which the factor of the model is 1, by bisection on the deterministic model."""

    low, high = 300.0, 450.0
    project = _tutorial_11()
    for _ in range(60):
        middle = 0.5 * (low + high)
        if _planar_block(apply(project, FORCE, middle))["fs"] < 1.0:
            low = middle
        else:
            high = middle
    return 0.5 * (low + high)


def test_tutorial_11_its_initial_file():
    """§2, its figure of results: FS 0.907128, normal force 2265.79, driving 1748.95, resisting 1586.52 t/m (±5e-7,
    ±0.005)."""

    block = _planar_block(_tutorial_11())
    assert abs(block["fs"] - 0.907128) < 5e-7, block["fs"]
    for key, expected in (("normal_force", 2265.79), ("driving_force", 1748.95), ("resisting_force", 1586.52)):
        assert abs(block[key] - expected) < 5e-3, (key, block[key])


def test_tutorial_11_its_sensitivity_of_the_force_of_the_bolt():
    """§3: the sensitivity of the force from 150 to 400 (51 samples): «a value of 373.7 tonnes/m active bolt force
    corresponds to safety factor = 1.0» (its sampler, ±0.1); and every point is the model with that force."""

    project = _tutorial_11()
    found = sweep(project, Block("planar", joint=1), [Row(FORCE, 150.0, 400.0)], 50)
    [curve] = found["curves"]
    assert len(curve["values"]) == 51 and curve["states"] == ["ok"] * 51
    [crossing] = curve["crossings"]
    assert abs(crossing - 373.7) < 0.1, crossing
    assert abs(_force_of_unit_factor() - 373.7) < 0.1


def test_tutorial_11_its_probabilistic_analysis():
    """§4: the force Normal, mean 300, σ 50, relative limits 150; «The probability of failure is 0.9308», the factor
    0.9602 on average with σ 0.02649 (its histogram, 5000 samples). Here 1000 of Latin Hypercube: the factor grows
    with the force alone, so the probability is that of the truncated normal below the force of FS = 1 (a closed
    solution, within 1/N for one stratified variable), and within 0.003 of the published one; the mean and σ within
    0.0005."""

    project = _tutorial_11(300.0, Distribution("normal", 50.0, 150.0, 150.0))
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=True,
                                                       samples=SAMPLES))
    found = run(project, "planar")["probabilistic"]["summary"]
    assert found["generated"] == SAMPLES and found["valid"] == SAMPLES
    phi = stats.norm.cdf
    critical = (_force_of_unit_factor() - 300.0) / 50.0
    closed = (phi(critical) - phi(-3.0)) / (phi(3.0) - phi(-3.0))
    assert abs(found["probability_of_failure"] - closed) < 1.0 / SAMPLES + 1e-9, (found, closed)
    assert abs(found["probability_of_failure"] - 0.9308) < 0.003, found["probability_of_failure"]
    assert abs(found["mean"] - 0.9602) < 5e-4 and abs(found["std"] - 0.02649) < 5e-4, (found["mean"], found["std"])


# ------------------------------------------------------------ tutorial 2 of toppling (RF-1)


def _tutorial_2():
    """Its file: slope 70° of 90 m, upper face 0°, overall base 40°, γ 27 kN/m³, per metre, dry; toppling joints 70°
    into the slope, spacing 10 m, φ 25° (Normal, σ 3°, ±9°), the base φ 38° (Normal, σ 2°, ±6°), the dip Normal (σ 5°,
    ±15°) and the spacing Normal (σ 0.5 m, ±1.5 m); block toppling, blocks of equal area, the point of application
    0.75; 5000 samples of Latin Hypercube."""

    project = default_project("metric_kpa")
    slope = Slope(face=SlopeFace(70.0, 180.0, 90.0, False, False, 1.0), upper_face=UpperFace(0.0, 180.0, True, 7.5),
                  base=Base(40.0), material=Material(27.0))

    def prop(key, friction, deviation):
        return JointProperty(key, key, "#e69f00", "mohr_coulomb",
                             {**default_parameters(), "mohr_coulomb": (0.0, friction, 0.0)},
                             distributions={"friction_angle": Distribution("normal", deviation, 3 * deviation,
                                                                           3 * deviation)})

    family = Family("f1", "Joint Set 1", "#e69f00", toppling_spacing=10.0, base_property="p1",
                    orientations=(Orientation(70.0, 0.0, "p2", Distribution("normal", 5.0, 15.0, 15.0)),),
                    spacing_stats=Distribution("normal", 0.5, 1.5, 1.5))
    project = project.with_section("slope", slope).with_section(
        "joints", Joints((prop("p1", 38.0, 2.0), prop("p2", 25.0, 3.0)), (family,)))
    project = _only(project, "toppling")
    return project.with_section("settings", replace(project.section("settings"), probabilistic=True,
                                                    samples=SAMPLES))


def test_tutorial_2_of_toppling_with_the_spacing_random():
    """Its §6: «the probability of failure is 0.91» (0.9104 in its histogram, 5000 samples), the mean factor 0.894194
    with σ 0.943518, the factor of the mean slope 0.624; its histogram of the spacing sampled, Normal, mean 10, σ
    0.493358, from 8.50385 to 11.493. Here 1000 samples: the probability within three binomial standard errors, the
    mean within three of its own; the mean slope ±0.0005; the spacing with the mean and σ of the truncated normal,
    0.5 · 0.98657 (±0.005) and within its limits."""

    data = run(_tutorial_2(), "toppling")
    found = data["probabilistic"]["summary"]
    assert found["generated"] == SAMPLES and found["valid"] == SAMPLES, found
    error = 3.0 * math.sqrt(0.9104 * (1.0 - 0.9104) / SAMPLES)
    assert abs(found["probability_of_failure"] - 0.9104) < error, found["probability_of_failure"]
    assert abs(found["mean"] - 0.894194) < 3.0 * 0.943518 / math.sqrt(SAMPLES), found["mean"]
    [mean] = data["probabilistic"]["mean"]["orientations"]
    assert abs(mean["fs"] - 0.624) < 5e-4, mean["fs"]
    spacing = np.array([row["sampled"]["spacing.f1"] for row in data["orientations"]])
    assert len(spacing) == SAMPLES
    truncated = stats.truncnorm(-3.0, 3.0, loc=10.0, scale=0.5)
    assert abs(truncated.std() - 0.493358) < 5e-4  # the σ it publishes is that of the truncated normal
    assert abs(spacing.mean() - 10.0) < 5e-3 and abs(spacing.std() - truncated.std()) < 5e-3, (spacing.mean(),
                                                                                                spacing.std())
    assert 8.5 - 1e-9 <= spacing.min() and spacing.max() <= 11.5 + 1e-9
