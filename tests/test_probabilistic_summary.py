# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012, RF-11, RF-13, RF-14, RF-17: the summary of the blocks of a probabilistic analysis (the counts and the
statistics are OGR-CoreBlock 010's; here, which factor each block has and what is reported)."""

from __future__ import annotations

import math
import statistics

from ogr_suprablock.core.probabilistic.summary import summary


def _data(factors, generated, design=1.0, analysis="wedges", limited=()):
    rows = [{"fs": f, "limited": "upper" if i in limited else None} for i, f in enumerate(factors)]
    return {"design_fs": design, analysis: rows, "probabilistic": {"generated": generated}}


def test_the_counts_and_the_probabilities():
    data = _data([0.8, 0.9, 1.2, math.inf, 2.0], generated=8)
    found = summary(data, "wedge")
    assert (found["generated"], found["valid"], found["invalid"], found["failed"], found["stable"],
            found["infinite"], found["finite"]) == (8, 5, 3, 2, 3, 1, 4)
    assert found["probability_of_failure"] == 2 / 8 and found["probability_of_sliding"] == 2 / 5
    assert found["infinite_fraction"] == 1 / 8 and found["cap"] is None


def test_the_statistics_are_of_the_finite_factors_only():
    """RF-13 (B11): the infinitely stable block counts as stable and stays out of the mean and the deviation."""

    finite = [0.8, 0.9, 1.2, 2.0]
    found = summary(_data(finite + [math.inf], generated=5), "wedge")
    assert abs(found["mean"] - statistics.mean(finite)) < 1e-15
    assert abs(found["std"] - statistics.stdev(finite)) < 1e-15  # n − 1 (Hoek 2007, ch. 8)
    assert found["minimum"] == 0.8 and found["maximum"] == 2.0


def test_a_toppling_joint_at_the_top_of_its_search_counts_as_infinite():
    found = summary(_data([0.7, 10.0], generated=2, analysis="orientations", limited=(1,)), "toppling")
    assert found["infinite"] == 1 and found["finite"] == 1 and found["mean"] == 0.7 and found["failed"] == 1


def test_the_reliability_indices_with_the_design_factor():
    """RF-17, decision 4: β = (μ − FS_d)/σ and β_LN = ln((μ/FS_d)/√(1 + V²))/√(ln(1 + V²)), V = σ/μ."""

    finite = [0.8, 0.9, 1.2, 2.0]
    mean, std = statistics.mean(finite), statistics.stdev(finite)
    for design in (1.0, 1.5):
        found = summary(_data(finite, generated=4, design=design), "wedge")
        v2 = (std / mean) ** 2
        assert abs(found["reliability_normal"] - (mean - design) / std) < 1e-12
        expected = math.log((mean / design) / math.sqrt(1.0 + v2)) / math.sqrt(math.log(1.0 + v2))
        assert abs(found["reliability_lognormal"] - expected) < 1e-12
        assert found["failed"] == sum(f < design for f in finite)


def test_with_a_cap_the_capped_factors_enter_the_statistics():
    """RF-14: only when asked, the cap written; the probabilities do not change."""

    data = _data([0.8, 0.9, 1.2, math.inf, 300.0], generated=6)
    plain = summary(data, "wedge")
    capped = summary(data, "wedge", cap=100.0)
    values = [0.8, 0.9, 1.2, 100.0, 100.0]
    assert capped["cap"] == 100.0 and abs(capped["mean"] - statistics.mean(values)) < 1e-12
    assert abs(capped["std"] - statistics.stdev(values)) < 1e-12 and capped["maximum"] == 100.0
    assert capped["probability_of_failure"] == plain["probability_of_failure"]
    assert plain["maximum"] == 300.0


def test_without_valid_blocks_the_statistics_are_not_defined():
    found = summary(_data([], generated=6), "wedge")
    assert found["valid"] == 0 and found["probability_of_failure"] == 0.0
    assert found["probability_of_sliding"] is None and found["mean"] is None and found["reliability_normal"] is None
    stable = summary(_data([math.inf, math.inf], generated=2), "wedge")
    assert stable["probability_of_failure"] == 0.0 and stable["mean"] is None and stable["infinite"] == 2
