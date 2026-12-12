# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 014, RF-4, RF-6 to RF-11, RF-13: the core of the charts without Qt: the variables of a result and their values,
the rules that highlight data, the regression and the choice of the fitted distribution."""

from __future__ import annotations

import math
from dataclasses import replace
from functools import lru_cache

import numpy as np

from ogr_suprablock.core.charts.rules import Rule, matches, read_rule
from ogr_suprablock.core.charts.statistics import CANDIDATES, chosen_fit, curve, regression
from ogr_suprablock.core.charts.variables import FS, chart_variables, values, variable
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.project.compute import ANALYSES
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.views.columns import COLUMNS


@lru_cache(maxsize=None)
def _deterministic(analysis: str) -> dict:
    return ANALYSES[analysis].compute(default_project("metric_kpa"), lambda: False, None)


@lru_cache(maxsize=None)
def _probabilistic() -> dict:
    from ogr_suprablock.core.probabilistic.run import run

    project = default_project("metric_kpa")
    joints = project.section("joints")
    prop = replace(joints.properties[0], distributions={"friction_angle": Distribution("normal", 5.0, 15.0, 15.0)})
    project = project.with_section("joints", replace(joints, properties=(prop,) + tuple(joints.properties[1:])))
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=True, samples=20))
    return run(project, "wedge", count=1)


def _error(function, *arguments, **named) -> FieldError:
    try:
        function(*arguments, **named)
    except FieldError as error:
        return error
    raise AssertionError("it should have been refused")


# ------------------------------------------------------------ the variables and their values (RF-6 to RF-8, RF-13)


def test_the_variables_are_the_numeric_columns_of_the_table():
    for analysis in ("wedge", "planar", "toppling"):
        found = chart_variables(analysis, _deterministic(analysis))
        keys = [v.key for v in found]
        expected = [c.key for c in COLUMNS[analysis] if c.quantity not in ("id", "text")]
        assert keys == expected and FS in keys and "id" not in keys
        assert all(v.quantity not in ("id", "text") for v in found)
    assert variable("wedge", None, "volume").title == "Wedge Volume"


def test_a_probabilistic_result_adds_the_data_sampled():
    data = _probabilistic()
    found = chart_variables("wedge", data)
    sampled = [v for v in found if v.sampled]
    assert len(sampled) == len(data["probabilistic"]["variables"]) >= 1
    first = sampled[0]
    assert first.key == "sampled:" + data["probabilistic"]["variables"][0]["key"] and first.quantity == "angle"
    assert "friction angle" in first.render()
    rows = data["wedges"]
    read = values(first, rows)
    assert np.all(np.isfinite(read)) and read[0] == rows[0]["sampled"][data["probabilistic"]["variables"][0]["key"]]


def test_a_value_the_row_lacks_is_nan_and_a_stable_factor_is_infinite():
    rows = [{"fs": 1.5, "faces": [{"role": "joint_1", "normal_force": 3.0}]},
            {"fs": math.inf, "faces": []}, {"fs": None, "faces": []}]
    fs = values(variable("wedge", None, FS), rows)
    assert fs[0] == 1.5 and math.isinf(fs[1]) and math.isinf(fs[2])
    basal = values(variable("wedge", None, "force_basal"), rows)
    assert basal.tolist() == [0.0, 0.0, 0.0]  # a wedge without basal joint writes 0, as the table (spec 010)
    sliding = values(variable("wedge", None, "sliding_trend"), [{"sliding": {"trend": None}}, {"sliding": {"trend": 9.0}}])
    assert math.isnan(sliding[0]) and sliding[1] == 9.0


def test_the_toppling_at_its_limit_is_stable():
    rows = [{"fs": 2.0, "limited": "upper"}, {"fs": 0.8, "limited": None}]
    fs = values(variable("toppling", None, FS), rows)
    assert math.isinf(fs[0]) and fs[1] == 0.8


def test_the_cap_takes_the_infinite_and_the_large_factors():
    rows = [{"fs": 0.5}, {"fs": 250.0}, {"fs": math.inf}]
    fs = values(variable("wedge", None, FS), rows, cap=100.0)
    assert fs.tolist() == [0.5, 100.0, 100.0]
    volume = values(variable("wedge", None, "volume"), [{"volume": 250.0}], cap=100.0)
    assert volume.tolist() == [250.0]  # the cap is of the factor of safety only


def test_an_unknown_variable_is_named_by_its_path():
    error = _error(variable, "planar", None, "nothing", "chart.variable")
    assert error.said.code == "charts.unknown_variable" and "chart.variable" in error.said.english


# ------------------------------------------------------------ the rules (RF-4)


def test_each_operator_and_the_range():
    column = {"fs": np.array([0.5, 1.0, 1.5, np.nan, np.inf])}
    def hit(operator, value, upper=None):
        return matches([Rule("fs", operator, value, upper)], column, 5).tolist()
    assert hit("<", 1.0) == [True, False, False, False, False]
    assert hit("<=", 1.0) == [True, True, False, False, False]
    assert hit(">", 1.0) == [False, False, True, False, True]
    assert hit(">=", 1.0) == [False, True, True, False, True]
    assert hit("range", 0.8, 1.5) == [False, True, True, False, False]


def test_several_rules_must_all_hold():
    columns = {"fs": np.array([0.5, 0.7, 1.5]), "volume": np.array([20.0, 5.0, 30.0])}
    rules = [Rule("fs", "<", 1.0), Rule("volume", ">", 10.0)]
    assert matches(rules, columns, 3).tolist() == [True, False, False]
    assert matches([], columns, 3).tolist() == [True, True, True]


def test_a_rule_is_read_and_checked_by_its_path():
    rule = read_rule({"variable": "fs", "operator": "range", "value": 0.5, "upper": 1.0}, "highlight[0]")
    assert rule == Rule("fs", "range", 0.5, 1.0)
    assert _error(read_rule, {"variable": "fs", "operator": "=", "value": 1}, "highlight[0]").path == \
        "highlight[0].operator"
    assert _error(read_rule, {"variable": "fs", "operator": "<", "value": "x"}, "highlight[1]").path == \
        "highlight[1].value"
    error = _error(read_rule, {"variable": "fs", "operator": "range", "value": 2.0, "upper": 1.0}, "highlight[2]")
    assert error.said.code == "charts.range" and error.path == "highlight[2].upper"
    assert _error(read_rule, {"variable": "", "operator": "<", "value": 1}, "h").path == "h.variable"


# ------------------------------------------------------------ the regression (RF-11; NFR e)


def test_the_regression_of_five_points_by_hand():
    """Least squares by hand: x̄ 3, ȳ 4, Sxx 10, Syy 10, Sxy 9 → β 0.9, α 1.3, r 0.9."""

    found = regression(np.array([1.0, 2.0, 3.0, 4.0, 5.0, np.nan]), np.array([2.0, 3.0, 5.0, 4.0, 6.0, 1.0]))
    assert abs(found.beta - 0.9) < 1e-12 and abs(found.alpha - 1.3) < 1e-12 and abs(found.r - 0.9) < 1e-12
    assert found.count == 5


def test_no_line_with_equal_abscissae_and_no_r_with_equal_ordinates():
    assert regression(np.array([2.0, 2.0, 2.0]), np.array([1.0, 2.0, 3.0])) is None
    assert regression(np.array([1.0]), np.array([1.0])) is None
    flat = regression(np.array([1.0, 2.0, 3.0]), np.array([4.0, 4.0, 4.0]))
    assert flat.beta == 0.0 and flat.alpha == 4.0 and flat.r is None


# ------------------------------------------------------------ the fit (RF-8, RF-9)


def test_the_fit_takes_the_least_statistic_of_the_candidates_asked():
    rng = np.random.default_rng(10116)
    sample = rng.lognormal(0.2, 0.3, 2000)
    every = chosen_fit(sample)
    assert every.kind == "lognormal" and every.statistic < 0.05
    assert abs(every.mean - sample.mean()) < 1e-12 and abs(every.minimum - sample.min()) < 1e-12
    only = chosen_fit(sample, ("uniform", "normal"))
    assert only.kind in ("uniform", "normal") and only.statistic > every.statistic
    assert chosen_fit(sample, ()) is None
    assert chosen_fit(np.array([2.0, 2.0, np.inf])) is None  # all equal: no distribution
    assert chosen_fit(np.array([np.nan])) is None
    assert chosen_fit(-sample, ("exponential", "lognormal", "gamma")) is None  # only positive, negative values
    assert tuple(CANDIDATES)[0] == "normal" and len(CANDIDATES) == 7


def test_the_area_under_a_curve_is_that_of_the_bars():
    """The density times the number of values and the width of an interval has the area of the bars (n × width
    × 1/width per unit…): its integral over the whole support is n × width."""

    params = (10.0, 2.0, 8.0, 8.0)  # a normal of mean 10 and σ 2, truncated far
    x, y = curve("normal", params, 2.0, 18.0, 500 * 0.5, points=2001)
    area = np.trapezoid(y, x) if hasattr(np, "trapezoid") else np.trapz(y, x)
    assert abs(area - 500 * 0.5) / (500 * 0.5) < 1e-3
