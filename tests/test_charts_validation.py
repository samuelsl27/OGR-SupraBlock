# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 014, «Validación numérica»: the charts against external references (rule 1).

Each test says its source and its tolerance. The program of reference is not named (rule 9): «tutorial 6» is that of
its help, and its «batch results» the text file its tutorial 7 leaves in `../Referencias/Ejemplos/` (third-party
material, never versioned: the tests that read it are skipped with the reason when it is not there). The regression by
hand and the identities of (a) and (d) are in `test_charts_core.py` and `test_charts_api.py`. Not to be changed to make
a change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import math
from dataclasses import replace

from test_probabilistic_validation import _factors, batch

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project


def _workspace_with(factors, generated):
    """A probabilistic result of the model whose wedges have the factors ``factors`` of ``generated`` blocks: the
    result of a small analysis with its rows replaced (the chart reads only the factor of each row and the count)."""

    project = default_project("metric_kpa")
    joints = project.section("joints")
    prop = replace(joints.properties[0], distributions={"friction_angle": Distribution("normal", 5.0, 15.0, 15.0)})
    project = project.with_section("joints", replace(joints, properties=(prop,) + tuple(joints.properties[1:])))
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=True, samples=5))
    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(project))
    call(workspace, "compute", project_id=pid)
    data = workspace.get(pid).results["wedge"].data
    template = data["wedges"][0]
    data["wedges"] = [{**template, "id": i + 1, "fs": f} for i, f in enumerate(factors)]
    data["probabilistic"]["generated"] = generated
    return workspace, pid


def _numbers(line: str, prefix: str) -> dict:
    out = {}
    for part in line[len(prefix):].split(","):
        name, _, value = part.partition("=")
        out[name.strip()] = float(value.split()[0]) if value.strip()[0] != "—" else None
    return out


def test_the_histogram_of_the_wedges_of_tutorial_6():
    """(b), (c): tutorial 6 by batch, its 1634 factors of the wedge of 500 samples × 6 pairs (capped at 100 by the
    reference), against its capture 162 (four decimals): with the cap of 100, «mean=1.3523 stdv=4.3512 min=0.5903
    max=100.0000», «Probability of sliding=0.6304 RI=-0.5857, best fit=Lognormal distribution», «Probability of
    Failure: 0.3433»; 30 intervals whose centres are 2.2471, 5.5608, 8.8744 … 98.3432 and 1621 blocks in the first."""

    factors = _factors(batch("Tutorial 6 - Bench and Persistence (final)")["wedge"])
    workspace, pid = _workspace_with(factors, 500 * 6)
    found = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", bins=30, cap=100.0, fit=True)
    sample = _numbers(found["footer"][0], "Sample: ")
    assert abs(sample["mean"] - 1.3523) < 5e-5 and abs(sample["std. dev."] - 4.3512) < 5e-5
    assert abs(sample["min"] - 0.5903) < 5e-5 and sample["max"] == 100.0 and sample["n"] == 1634
    assert found["fit"]["kind"] == "lognormal"
    probabilities = next(line for line in found["footer"] if line.startswith("Probability of failure"))
    assert "Probability of failure = 0.3433" in probabilities and "probability of sliding = 0.6304" in probabilities
    reliability = next(line for line in found["footer"] if line.startswith("Reliability index"))
    assert reliability.endswith("lognormal = -0.5857")
    edges = found["edges"]
    centres = [(a + b) / 2.0 for a, b in zip(edges, edges[1:])]
    assert len(centres) == 30
    for index, expected in ((0, 2.2471), (1, 5.5608), (2, 8.8744), (29, 98.3432)):
        assert abs(centres[index] - expected) < 5e-5, (index, centres[index])
    assert found["counts"][0] == 1621 and sum(found["counts"]) == 1634


def test_without_the_cap_the_statistics_are_those_of_the_finite_factors():
    """(c), without the cap: the infinite factors are counted apart and the statistics are those of the finite ones
    (constructed data, exact)."""

    finite = [0.5, 0.8, 1.2, 1.6, 2.4, 3.1]
    workspace, pid = _workspace_with(finite + [math.inf, math.inf], 10)
    found = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", bins=6)
    mean = sum(finite) / 6
    std = math.sqrt(sum((v - mean) ** 2 for v in finite) / 5)
    sample = _numbers(found["footer"][0], "Sample: ")
    assert abs(sample["mean"] - round(mean, 4)) < 1e-12 and abs(sample["std. dev."] - round(std, 4)) < 1e-12
    assert sample["min"] == 0.5 and sample["max"] == 3.1 and sample["n"] == 6 and sum(found["counts"]) == 6
    assert "Stable blocks (FS ∞) not drawn: 2 (0.2500 of the blocks)" in found["notes"]
    probabilities = next(line for line in found["footer"] if line.startswith("Probability of failure"))
    assert "Probability of failure = 0.2000" in probabilities and "probability of sliding = 0.2500" in probabilities


# ------------------------------------------------------------ review R01-13: the cumulative of tutorial 5


TUTORIAL_5 = "Tutorial 5 - Sensitivity&Probabilistic Analysis (final)"


def _quartile(ordered: list[float], fraction: float) -> float:
    """The quantile ``fraction`` of ``ordered`` by linear interpolation between the order statistics at (n − 1)·p
    (Hyndman and Fan 1996, definition 7), written by hand."""

    position = (len(ordered) - 1) * fraction
    low = int(math.floor(position))
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (position - low) * (ordered[high] - ordered[low])


def _just_below(chart: dict, x: float) -> float:
    return max(c for e, c in zip(chart["edges"], chart["cumulative"]) if e < x)


def test_the_cumulative_of_the_planar_blocks_of_tutorial_5_passes_by_its_probability_of_sliding():
    """Review R01-13, RF-1: tutorial 5 by batch, its 500 factors of the planar block, against its capture 055 (four
    decimals): «Probability of sliding=0.9420». The curve of every value, just below FS = 1, is that probability; all
    of them are below twice the design factor: no view (RF-2)."""

    factors = _factors(batch(TUTORIAL_5)["planar"])
    assert len(factors) == 500
    workspace, pid = _workspace_with(factors, 500)
    found = call(workspace, "chart_cumulative", project_id=pid, analysis="wedge")
    assert found["steps"] is True and abs(_just_below(found, 1.0) - 0.9420) < 5e-5
    assert found["x_view"] is None and not any("out of view" in note for note in found["notes"])


def test_the_cumulative_of_the_wedges_of_tutorial_5_is_read_at_the_design_factor():
    """Review R01-13, RF-1, RF-2: tutorial 5 by batch, its 1629 factors of the wedge (capped at 100 by the reference),
    1033 of them below 1. The curve of every value passes by 1033/1629 just below FS = 1 (with 30 intervals from 0.62
    to 100 its first point after 0 is already at 3.9); the view goes up to the outer fence of Tukey of those factors,
    the quartiles by hand, and the note says how many are beyond it."""

    factors = _factors(batch(TUTORIAL_5)["wedge"])
    assert len(factors) == 1629 and sum(f < 1.0 for f in factors) == 1033
    workspace, pid = _workspace_with(factors, 1629)
    found = call(workspace, "chart_cumulative", project_id=pid, analysis="wedge")
    assert abs(_just_below(found, 1.0) - 1033 / 1629) < 1e-12
    ordered = sorted(factors)
    q1, q3 = _quartile(ordered, 0.25), _quartile(ordered, 0.75)
    fence = q3 + 3.0 * (q3 - q1)
    outside = sum(f > fence for f in factors)
    assert 2.0 < fence < 3.0 and outside == 20
    view = found["x_view"]
    assert abs(view["upper"] - fence) < 1e-12 and view["outside"] == outside and view["total"] == 1629
    assert f"Factors of safety above {fence:.4f} out of view: 20 of 1629" in " ".join(found["notes"])
    grouped = call(workspace, "chart_cumulative", project_id=pid, analysis="wedge", bins=30)
    assert grouped["edges"][1] > 3.0  # the intervals of before: FS = 1 is inside the first one
