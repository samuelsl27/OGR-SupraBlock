# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The charts of the results without a window (spec 014, RF-3 to RF-16, RF-18; plan, «Las operaciones de la API dan la
gráfica entera»).

- :func:`chart_variables`: what can be plotted of the current result of a failure, with its unit, and whether a datum
  sampled can have its input distribution drawn (RF-8, RF-10);
- :func:`chart_histogram`, :func:`chart_scatter`, :func:`chart_cumulative`: the bars, points or steps of the rows that
  pass the filter applied (RF-5), the highlight (RF-4), the fitted and the input distributions, the regression, the
  statistics at the foot and the notes (RF-6, RF-7, RF-9 to RF-14); the scatter and the cumulative plots of the factor
  of safety give the range they show at first and how many values are beyond it (review R01-13, RF-2);
- :func:`chart_bench`: the curves of the bench design (RF-15, RF-16), the cells of the tables of spec 013;
- :func:`chart_table`, :func:`chart_export`: any chart, the sensitivity one too, as a table to copy or to write to CSV
  or Excel (RF-3).

A chart is a dict in the units of the project, with the texts in English unless the caller gives ``translate`` (the
window gives ``tr``) and the request that made it (``request``, internal units). It is computed with the internal
values; only the abscissae and the edges are converted (plan, «Se calcula en unidades internas»). Asking for a chart
changes nothing of the project. Spec 017 exposes these by MCP.
"""

from __future__ import annotations

import math
from typing import Callable, Mapping, Sequence

import numpy as np
from ogr_coreblock.units import Quantity
from ogr_coreblock.units.convert import from_internal
from ogr_coreblock.units.display import write

from ogr_suprablock.api import units as unit_systems
from ogr_suprablock.api.ops.results import NAMES, current_data, decimals_of
from ogr_suprablock.api.ops.sensitivity import unit_symbol
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.bench.aggregate import running_sum
from ogr_suprablock.core.charts.rules import SYMBOLS, matches, read_rule
from ogr_suprablock.core.charts.statistics import (CANDIDATES, chosen_fit, curve, empirical_cumulative, fs_view,
                                                   regression)
from ogr_suprablock.core.charts.variables import FS, SAMPLED, Variable, chart_variables as variables_of
from ogr_suprablock.core.charts.variables import values as values_of
from ogr_suprablock.core.charts.variables import variable as variable_of
from ogr_suprablock.core.messages import FieldError, Term, say
from ogr_suprablock.core.views.columns import context, rows as rows_of

Translate = Callable[[str], str]
FAILURES = ("wedge", "planar", "toppling")
#: the number of intervals: by default (the reference programs: OGR-CoreBlock 010, RF-18) and the most
DEFAULT_BINS = 30
MOST_BINS = 500
#: the charts of the bench design: against the bench face angle and against the backbreak cell (RF-15)
ANGLE_CHARTS = ("probability_of_failure", "probability_of_sliding", "normalized", "mean_volume",
                "cumulative_mean_volume", "minimum_width")
CELL_CHARTS = ("occurrence", "cumulative", "sliding", "failure")
#: those of the blocks generated, which say how many give no valid block (R02-24, RF-4)
OCCURRENCE_CHARTS = ("occurrence", "cumulative")
BENCH_CHARTS = ANGLE_CHARTS + CELL_CHARTS
#: those of the toppling (spec 013, decision 9)
TOPPLING_CHARTS = ANGLE_CHARTS[:3]
#: the column of each chart of the bench in the tables of ``bench_table`` (the cumulative mean volume, the one it adds up)
_ANGLE_COLUMN = {"probability_of_failure": 5, "probability_of_sliding": 6, "normalized": 7, "mean_volume": 8,
                 "cumulative_mean_volume": 8, "minimum_width": 11}
_CELL_COLUMN = {"occurrence": 2, "cumulative": 3, "sliding": 5, "failure": 6}
#: the names of the distributions (texts of the interface)
FIT_NAMES = {"normal": "Normal", "uniform": "Uniform", "triangular": "Triangular", "beta": "Beta",
             "exponential": "Exponential", "lognormal": "Lognormal", "gamma": "Gamma"}
#: the names of the charts of the bench design (texts of the interface)
BENCH_NAMES = {"probability_of_failure": "Total Probability of Failure",
               "probability_of_sliding": "Total Probability of Sliding",
               "normalized": "Normalized Frequency of Failed Blocks", "mean_volume": "Mean Volume of Failed Blocks",
               "cumulative_mean_volume": "Cumulative Mean Volume of Failed Blocks",
               "minimum_width": "Minimum Bench Width", "occurrence": "Cell Probability of Occurrence",
               "cumulative": "Cell Cumulative Probability of Occurrence", "sliding": "Cell Probability of Sliding",
               "failure": "Cell Probability of Failure"}
#: the texts of the charts (texts of the interface)
TEXTS = {
    "histogram": "Histogram of {variable} ({analysis})",
    "scatter": "{y} vs. {x} ({analysis})",
    "cumulative": "Cumulative Distribution of {variable} ({analysis})",
    # review R01-13, RF-3: the vertical axis first; the texts of before are the titles with the axes exchanged
    "bench_angle": "{chart} vs. Bench Face Angle ({analysis})",
    "bench_cell": "{chart} vs. Backbreak Cell ({analysis})",
    "bench_angle_swapped": "Bench Face Angle vs. {chart} ({analysis})",
    "bench_cell_swapped": "Backbreak Cell vs. {chart} ({analysis})",
    "minimum_width": "Minimum Bench Width at the Design Threshold of {threshold} % ({analysis})",
    "frequency": "Frequency",
    "relative": "Relative Frequency",
    "cumulative_axis": "Cumulative Probability",
    "sample": "Sample: mean = {mean}, std. dev. = {std}, min = {minimum}, max = {maximum}, n = {count}",
    "fit": "Best fit: {distribution} distribution, mean = {mean}, std. dev. = {std}, min = {minimum}, "
           "max = {maximum}, D = {statistic}",
    "no_fit": "Best fit: none of the candidates is defined for these values",
    "constant": "All the values are equal: no distribution is fitted",
    "probabilities": "Probability of failure = {failure}, probability of sliding = {sliding} (FS < {design}, whole "
                     "result)",
    "reliability": "Reliability index: normal = {normal}, lognormal = {lognormal}",
    "by_combination": "They count each pair of joints with its basal joint once per sample, with its least FS; the chart "
                      "takes every wedge",
    "filtered": "Filter «{name}» applied: {shown} of {total} blocks",
    "infinite": "Stable blocks (FS ∞) not drawn: {count} ({fraction} of the blocks)",
    "capped": "Factor of safety capped at {cap}: {count} values take the cap",
    # review R01-23, RF-3: a count of one in the singular
    "capped_one": "Factor of safety capped at {cap}: 1 value takes the cap",
    "filtered_one": "Filter «{name}» applied: {shown} of 1 block",
    "out_of_view": "Factors of safety above {upper} out of view: {count} of {total} («Full range of the factor of "
                   "safety» in «Change Chart Data…» shows them)",
    "missing": "Blocks without a value excluded: {count}",
    "and": " and ",
    "regression": "Regression: α = {alpha}, β = {beta}, r = {r}",
    "regression_name": "Regression line",  # review R02-25, RF-4: in the legend of the spreadsheet
    "no_regression": "Regression: not defined (all the abscissae are equal)",
    "points": "Points: {count}",
    "bench_width": "Bench width",
    # R02-28, RF-4
    "cumulative_mean_volume": "Cumulative mean volume of failed blocks ({unit})",
    "cumulative_mean_note": "Sum of the mean volumes of the angles up to each one: it depends on the interval between "
                            "angles",
    "angle_curve": "{angle}°",
    "unreliable": "Hollow marker: fewer than {count} valid blocks in the cell",
    "not_formed": "Blocks generated without a valid block: {angles}",  # R02-24, RF-4
    "not_formed_angle": "{angle}°: {count} of {generated} ({percent} %)",
    "not_applicable": "Points without value («not applicable»): {count}",
    "lower": "Lower limit ({unit})",
    "upper": "Upper limit ({unit})",
    "centre": "Centre ({unit})",
    "lower_plain": "Lower limit",
    "upper_plain": "Upper limit",
    "centre_plain": "Centre",
    "highlighted": "Highlighted",
    "fit_column": "Best fit",
    "input_column": "Input distribution",
    "id": "ID",
    "yes": "Yes",
    "no": "No",
    "curve": "Curve",
    "value": "Value",
    "stable": "∞ (stable)",
}

Request = dict


def _same(text: str) -> str:
    return text


def _quantity(name: str) -> Quantity:
    return Quantity[name.upper()] if name else Quantity.DIMENSIONLESS


class _Source:
    """The current result of a failure and the rows a chart takes: those that pass the filter applied (RF-5)."""

    def __init__(self, workspace: Workspace, project_id: str, analysis: str, translate: Translate) -> None:
        if analysis not in FAILURES:
            raise ApiError(say("field.choice", path="analysis", found=str(analysis), allowed=", ".join(FAILURES)))
        self.analysis = analysis
        self.translate = translate
        self.document = workspace.get(project_id)
        self.project = self.document.project
        self.data = current_data(self.document, analysis)
        self.units = self.project.units
        self.decimals = decimals_of(self.project)
        self.places = int(self.project.section("views").display["decimals"]["chart"])
        self.context = context(self.project)
        everything = rows_of(analysis, self.data)
        active = self.project.section("views").active_filter()
        self.rows = [r for r in everything if active is None or active.matches(analysis, r, self.context)]
        self.total = len(everything)
        self.filter = None
        if active is not None:
            self.filter = translate(active.name) if isinstance(active.name, Term) else active.name

    @property
    def probabilistic(self) -> bool:
        return "probabilistic" in self.data

    def variable(self, key: str, path: str) -> Variable:
        return variable_of(self.analysis, self.data, key, path)

    def values(self, var: Variable, cap: float | None) -> np.ndarray:
        return values_of(var, self.rows, self.context, cap)

    def label(self, var: Variable) -> str:
        unit = self.unit(var)
        name = var.render(self.translate)
        return f"{name} ({unit})" if unit else name

    def unit(self, var: Variable) -> str:
        return unit_symbol(self.units, var.quantity, var.power)

    def shown(self, values, var: Variable) -> np.ndarray:
        """Internal values in the unit of the project."""

        found = np.asarray(values, dtype=float)
        system = unit_systems.system(self.units)
        return np.asarray(from_internal(found, _quantity(var.quantity), system, var.power), dtype=float).reshape(
            found.shape)

    def number(self, value: float | None, places: int | None = None) -> str:
        if value is None or not math.isfinite(float(value)):
            return "—"
        return str(write(float(value), self.places if places is None else places, ""))

    def name(self) -> str:
        return self.translate(NAMES[self.analysis])

    def filter_note(self) -> list[str]:
        if self.filter is None:
            return []
        key = "filtered_one" if self.total == 1 else "filtered"  # review R01-23, RF-3
        return [self.translate(TEXTS[key]).format(name=self.filter, shown=len(self.rows), total=self.total)]


def _cap(cap) -> float | None:
    if cap is None:
        return None
    if isinstance(cap, bool) or not isinstance(cap, (int, float)) or not math.isfinite(float(cap)) or cap <= 0:
        raise FieldError("field.positive", "cap", found=str(cap))
    return float(cap)


def _bins(bins) -> int:
    if isinstance(bins, bool) or not isinstance(bins, int) or not 1 <= bins <= MOST_BINS:
        raise FieldError("charts.bins", "bins", most=MOST_BINS, found=str(bins))
    return int(bins)


def _candidates(candidates) -> tuple[str, ...]:
    if candidates is None:
        return CANDIDATES
    out = tuple(candidates)
    for i, key in enumerate(out):
        if key not in CANDIDATES:
            raise FieldError("field.choice", f"candidates[{i}]", found=str(key), allowed=", ".join(CANDIDATES))
    return out


def _highlight(source: _Source, highlight, cap: float | None) -> tuple[list, np.ndarray | None, str]:
    """The rules (checked), whether each row meets them all and the rules written with their units (RF-4)."""

    rules = [read_rule(given, f"highlight[{i}]") for i, given in enumerate(highlight or ())]
    if not rules:
        return [], None, ""
    columns, texts = {}, []
    for i, rule in enumerate(rules):
        var = source.variable(rule.variable, f"highlight[{i}].variable")
        columns[rule.variable] = source.values(var, cap)
        unit = source.unit(var)
        places = source.decimals.of(_quantity(var.quantity))
        low = source.number(float(source.shown(rule.value, var)), places)
        name = var.render(source.translate)
        if rule.operator == "range":
            high = source.number(float(source.shown(rule.upper, var)), places)
            text = f"{low} ≤ {name} ≤ {high}" + (f" {unit}" if unit else "")
        else:
            text = f"{name} {SYMBOLS[rule.operator]} {low}" + (f" {unit}" if unit else "")
        texts.append(text)
    mask = matches(rules, columns, len(source.rows))
    return [r.as_dict() for r in rules], mask, source.translate(TEXTS["and"]).join(texts)


def _notes(source: _Source, plotted: Sequence[np.ndarray], cap: float | None,
           before: Sequence[np.ndarray | None] = ()) -> list:
    """The notes at the foot: the filter, the stable blocks not drawn, the cap and the rows without value (RF-5 to
    RF-7). ``plotted`` the values drawn (one array, or two for a scatter plot) and ``before`` the factors before the
    cap."""

    translate = source.translate
    notes = source.filter_note()
    count = len(source.rows)
    stable = np.zeros(count, dtype=bool)
    missing = np.zeros(count, dtype=bool)
    for found in plotted:
        stable |= np.isinf(found)
        missing |= np.isnan(found)
    stable &= ~missing
    if stable.any():
        notes.append(translate(TEXTS["infinite"]).format(count=int(stable.sum()),
                                                          fraction=source.number(stable.sum() / count)))
    if cap is not None:
        taken = np.zeros(count, dtype=bool)
        for found in before:
            if found is not None:
                with np.errstate(invalid="ignore"):
                    taken |= ~np.isnan(found) & (found >= cap)
        count = int(taken.sum())
        if count:  # review R02-09: the dialogs propose the cap, and most charts have no factor that takes it
            notes.append(translate(TEXTS["capped_one" if count == 1 else "capped"]).format(cap=f"{cap:g}",
                                                                                           count=count))
    if missing.any():
        notes.append(translate(TEXTS["missing"]).format(count=int(missing.sum())))
    return notes


def _sample_line(source: _Source, values: np.ndarray, var: Variable) -> str:
    from ogr_coreblock.statistics import value_statistics

    found = value_statistics(values)
    shown = [float(source.shown(float(v), var)) if math.isfinite(float(v)) else None
             for v in (found.mean[0], found.std[0], found.minimum[0], found.maximum[0])]
    # the deviation is a difference: its conversion has no offset (none of the quantities has one)
    return source.translate(TEXTS["sample"]).format(mean=source.number(shown[0]), std=source.number(shown[1]),
                                                     minimum=source.number(shown[2]),
                                                     maximum=source.number(shown[3]),
                                                     count=int(found.finite_count[0]))


def _probability_lines(source: _Source, var: Variable, cap: float | None) -> list[str]:
    """RF-9: the probabilities and the reliability indices of the whole result (spec 012; decision 9)."""

    if var.key != FS or not source.probabilistic:
        return []
    from ogr_suprablock.core.probabilistic.summary import summary

    found = summary(source.data, source.analysis, cap)
    translate = source.translate
    counted = [translate(TEXTS["by_combination"])] if found["by_combination"] else []  # R03-03, RF-6
    return [translate(TEXTS["probabilities"]).format(failure=source.number(found["probability_of_failure"]),
                                                     sliding=source.number(found["probability_of_sliding"]),
                                                     design=f"{found['design_fs']:g}"),
            translate(TEXTS["reliability"]).format(normal=source.number(found["reliability_normal"]),
                                                   lognormal=source.number(found["reliability_lognormal"])), *counted]


def _plotted(source: _Source, key: str, cap, path: str = "variable") -> tuple[Variable, float | None, np.ndarray,
                                                                                np.ndarray | None]:
    var = source.variable(key, path)
    cap = _cap(cap)
    raw = source.values(var, None)
    capped = source.values(var, cap) if cap is not None and var.key == FS else raw
    return var, (cap if var.key == FS else None), capped, raw if cap is not None and var.key == FS else None


def _no_values(var: Variable, source: _Source) -> ApiError:
    return ApiError(say("charts.no_values", variable=var.render(source.translate)))


def _ids(source: _Source, keep: np.ndarray) -> list:
    """The id of the row of each value drawn (R02-20, RF-6), in the order of the values."""

    return [r.get("id") for r, k in zip(source.rows, keep) if k]


def _view(source: _Source, var: Variable, values: np.ndarray, full_range: bool) -> tuple[dict | None, list[str]]:
    """Review R01-13, RF-2 and RF-4: the range of the factor of safety ``values`` (those drawn: finite, capped if asked)
    shown at first, in the unit of the project, and the note of how many are beyond it; nothing for another variable,
    with ``full_range`` or with everything in view."""

    if var.key != FS or full_range:
        return None, []
    found = np.asarray(values, dtype=float)
    found = found[np.isfinite(found)]
    upper = fs_view(found, float(source.data.get("design_fs", 1.0) or 1.0))
    if upper is None:
        return None, []
    outside = int((found > upper).sum())
    view = {"lower": float(source.shown(float(np.min(found)), var)), "upper": float(source.shown(upper, var)),
            "outside": outside, "total": int(found.size)}
    note = source.translate(TEXTS["out_of_view"]).format(upper=source.number(view["upper"]), count=outside,
                                                         total=int(found.size))
    return view, [note]


def _input_variable(source: _Source, var: Variable):
    """The random variable of a datum sampled with a distribution (RF-10), or None."""

    if not var.sampled:
        return None
    from ogr_suprablock.core.probabilistic.variables import random_variables

    key = var.key[len(SAMPLED):]
    try:
        found, _ = random_variables(source.project)
    except Exception:  # noqa: BLE001  (a model whose distributions are not valid has no input to draw)
        return None
    item = next((v for v in found if v.key == key and len(v.columns) == 1 and v.distribution is not None), None)
    return item


def _equal(values: np.ndarray) -> bool:
    """Whether the finite ``values`` are all equal, to the last figures of a float: a constant variable has no fit
    (RF-8), and OGR-CoreBlock 010's ``best_fit`` does not say so for values equal but in the last digits."""

    low, high = float(np.min(values)), float(np.max(values))
    return high - low <= 1e-12 * max(abs(low), abs(high), 1.0)


def chart_variables(workspace: Workspace, project_id: str, analysis: str, translate: Translate | None = None) -> dict:
    """RF-8, RF-10: the variables of the current result of ``analysis`` that can be plotted, each with its key, its
    name, its unit and its quantity and, for a datum sampled, whether its input distribution can be drawn; whether the
    result is probabilistic and has a bench design, and the charts of the bench it can draw."""

    source = _Source(workspace, project_id, analysis, translate or _same)
    out = []
    for var in variables_of(analysis, source.data):
        item = {"key": var.key, "name": var.render(source.translate), "unit": source.unit(var),
                "quantity": var.quantity, "sampled": var.sampled, "input": False}
        if var.sampled:
            item["input"] = _input_variable(source, var) is not None
        out.append(item)
    return {"analysis": analysis, "probabilistic": source.probabilistic, "bench": "bench" in source.data,
            "bench_charts": list(TOPPLING_CHARTS if analysis == "toppling" else BENCH_CHARTS),
            "variables": out, "candidates": list(CANDIDATES), "most_bins": MOST_BINS}


# ------------------------------------------------------------ the histogram (RF-6 to RF-10, RF-13, RF-14)


def chart_histogram(workspace: Workspace, project_id: str, analysis: str, variable: str = FS,
                    bins: int = DEFAULT_BINS, relative: bool = False, fit: bool = False,
                    candidates: Sequence[str] | None = None, input_distribution: bool = False,
                    highlight: Sequence[Mapping] | None = None, cap: float | None = None,
                    translate: Translate | None = None) -> dict:
    """The histogram of ``variable`` of the rows of ``analysis`` that pass the filter (RF-5): ``bins`` intervals
    between the least and the greatest value, the frequency or the relative frequency, the rows highlighted by the
    rules of ``highlight`` in each interval (RF-4), the best fit among ``candidates`` (all by default) and the input
    distribution of a datum sampled as curves in the scale of the bars (RF-8, RF-10), the statistics and the
    probabilities at the foot (RF-9) and the notes (RF-6, RF-7). ``cap`` caps the factor of safety (RF-6)."""

    translate = translate or _same
    source = _Source(workspace, project_id, analysis, translate)
    bins = _bins(bins)
    chosen = _candidates(candidates)
    given = _cap(cap)
    var, cap, values, before = _plotted(source, variable, given)
    rules, mask, rules_text = _highlight(source, highlight, given)
    finite = np.isfinite(values)
    count = int(finite.sum())
    if not count:
        raise _no_values(var, source)
    # OGR-CoreBlock 010 (v0.1.5): a range NumPy cannot cut, as values equal but in the last digits, opens half a
    # unit on each side.
    from ogr_coreblock.statistics import histogram

    found = histogram(values[finite], bins=bins)
    edges = np.asarray(found.edges[0], dtype=float)
    counts = np.asarray(found.counts[0], dtype=float)
    heights = counts / count if relative else counts
    width = float(edges[1] - edges[0])
    scale = (1.0 if relative else float(count)) * width
    highlighted, highlight_count = None, None
    if mask is not None:
        picked = values[finite & mask]
        hits = np.histogram(picked, bins=edges)[0].astype(float)
        highlighted = (hits / count if relative else hits).tolist()
        highlight_count = int(picked.size)
    footer = [_sample_line(source, values, var)]
    fit_out, input_out = None, None
    constant = _equal(values[finite])
    if fit:
        best = None if constant else chosen_fit(values, chosen)
        if constant:
            footer.append(translate(TEXTS["constant"]))
        elif best is None:
            footer.append(translate(TEXTS["no_fit"]))
        else:
            x, y = curve(best.kind, best.params, edges[0], edges[-1], scale)
            fit_out = {"kind": best.kind, "name": translate(FIT_NAMES[best.kind]),
                       "x": source.shown(x, var).tolist(), "y": y}
            footer.append(translate(TEXTS["fit"]).format(
                distribution=translate(FIT_NAMES[best.kind]), mean=source.number(float(source.shown(best.mean, var))),
                std=source.number(float(source.shown(best.std, var))),
                minimum=source.number(float(source.shown(best.minimum, var))),
                maximum=source.number(float(source.shown(best.maximum, var))), statistic=source.number(best.statistic)))
    if input_distribution:
        item = _input_variable(source, var)
        if item is None:
            raise ApiError(say("charts.no_distribution", variable=var.render(translate)))
        params = item.distribution.params(item.mean)
        span = float(edges[-1] - edges[0]) or 1.0
        low = max(params[0] - params[2], float(edges[0]) - span)
        high = min(params[0] + params[3], float(edges[-1]) + span)
        if high > low:
            x, y = curve(item.distribution.kind, params, low, high, scale)
            input_out = {"kind": item.distribution.kind, "name": translate(FIT_NAMES.get(item.distribution.kind,
                                                                                         item.distribution.kind)),
                         "x": source.shown(x, var).tolist(), "y": y}
    footer += _probability_lines(source, var, cap)
    request = {"analysis": analysis, "variable": var.key, "bins": bins, "relative": bool(relative), "fit": bool(fit),
               "candidates": list(chosen), "input_distribution": bool(input_distribution), "highlight": rules,
               "cap": given}
    return {"kind": "histogram", "analysis": analysis, "units": source.units, "request": request,
            "title": translate(TEXTS["histogram"]).format(variable=var.render(translate), analysis=source.name()),
            "x_label": source.label(var), "y_label": translate(TEXTS["relative" if relative else "frequency"]),
            "x_unit": source.unit(var), "x_places": source.decimals.of(_quantity(var.quantity)),
            "places": source.places, "edges": source.shown(edges, var).tolist(), "heights": heights.tolist(),
            "counts": counts.astype(int).tolist(), "highlighted": highlighted, "highlight_count": highlight_count,
            "rules": rules_text, "fit": fit_out, "input": input_out,
            "design_fs": float(source.data.get("design_fs", 1.0) or 1.0) if var.key == FS else None,
            "values": source.shown(values[finite], var).tolist(), "ids": _ids(source, finite), "footer": footer,
            "notes": _notes(source, [values], cap, [before])}


# ------------------------------------------------------------ the scatter plot (RF-4, RF-11, RF-13)


def chart_scatter(workspace: Workspace, project_id: str, analysis: str, x: str, y: str = FS,
                  regression_line: bool = False, highlight: Sequence[Mapping] | None = None,
                  cap: float | None = None, full_range: bool = False, translate: Translate | None = None) -> dict:
    """The scatter plot of ``y`` against ``x`` of the rows of ``analysis`` that pass the filter: the points finite in
    both, those highlighted by the rules (RF-4), and the least-squares line with α, β and r in the units of the project
    (RF-11). Rows without one of the values or stable without limit are left out and said (RF-6, RF-7). An axis of the
    factor of safety shows at first up to the outer fence of Tukey of its points, never below twice the design factor
    (``x_view``, ``y_view``), and a note says how many points are beyond it, unless ``full_range`` (review R01-13, RF-2,
    RF-4). The title says the vertical axis first; ``title_swapped``, the other one (RF-3)."""

    translate = translate or _same
    source = _Source(workspace, project_id, analysis, translate)
    var_x, cap_x, vx, before_x = _plotted(source, x, cap, "x")
    var_y, cap_y, vy, before_y = _plotted(source, y, cap, "y")
    rules, mask, rules_text = _highlight(source, highlight, _cap(cap))
    keep = np.isfinite(vx) & np.isfinite(vy)
    if not keep.any():
        raise _no_values(var_y if np.isfinite(vx).any() else var_x, source)
    sx, sy = source.shown(vx[keep], var_x), source.shown(vy[keep], var_y)
    ids = _ids(source, keep)
    footer = [translate(TEXTS["points"]).format(count=int(keep.sum()))]
    line = None
    if regression_line:
        found = regression(sx, sy)
        if found is None:
            footer.append(translate(TEXTS["no_regression"]))
        else:
            ends = [float(np.min(sx)), float(np.max(sx))]
            line = {"alpha": found.alpha, "beta": found.beta, "r": found.r, "x": ends,
                    "y": [found.alpha + found.beta * e for e in ends]}
            footer.append(translate(TEXTS["regression"]).format(alpha=source.number(found.alpha),
                                                                beta=source.number(found.beta),
                                                                r=source.number(found.r)))
    notes = _notes(source, [vx, vy], cap_x if cap_x is not None else cap_y, [before_x, before_y])
    x_view, x_note = _view(source, var_x, vx[keep], full_range)
    y_view, y_note = _view(source, var_y, vy[keep], full_range)
    notes += x_note + (y_note if y_note != x_note else [])
    request = {"analysis": analysis, "x": var_x.key, "y": var_y.key, "regression_line": bool(regression_line),
               "highlight": rules, "cap": _cap(cap), "full_range": bool(full_range)}
    return {"kind": "scatter", "analysis": analysis, "units": source.units, "request": request,
            "title": translate(TEXTS["scatter"]).format(x=var_x.render(translate), y=var_y.render(translate),
                                                        analysis=source.name()),
            "title_swapped": translate(TEXTS["scatter"]).format(x=var_y.render(translate), y=var_x.render(translate),
                                                                analysis=source.name()),
            "x_view": x_view, "y_view": y_view,
            "x_label": source.label(var_x), "y_label": source.label(var_y), "x_unit": source.unit(var_x),
            "y_unit": source.unit(var_y), "x_places": source.decimals.of(_quantity(var_x.quantity)),
            "y_places": source.decimals.of(_quantity(var_y.quantity)), "places": source.places,
            "x": sx.tolist(), "y": sy.tolist(), "ids": ids,
            "highlighted": mask[keep].tolist() if mask is not None else None,
            "highlight_count": int(mask[keep].sum()) if mask is not None else None, "rules": rules_text,
            "regression": line, "footer": footer, "notes": notes}


# ------------------------------------------------------------ the cumulative plot (RF-9, RF-12, RF-14)


def chart_cumulative(workspace: Workspace, project_id: str, analysis: str, variable: str = FS,
                     bins: int | None = None, cap: float | None = None, full_range: bool = False,
                     translate: Translate | None = None) -> dict:
    """RF-12 and review R01-13: the cumulative probability of ``variable`` of a probabilistic result. Without ``bins``,
    at each of its values, in steps (``steps``: the empirical distribution function, RF-1); with ``bins``, at the upper
    edge of each of so many intervals between the least and the greatest value (0 at the first edge). The proportion is
    over the rows with a value: those stable without limit count and are not drawn (RF-6), so that the curve just below
    the design factor of safety is the probability of sliding. The statistics at the foot (RF-9); for the factor of
    safety, the range shown at first (``x_view``: up to the outer fence of Tukey, never below twice the design factor)
    and a note of how many are beyond it, unless ``full_range`` (RF-2, RF-4)."""

    translate = translate or _same
    source = _Source(workspace, project_id, analysis, translate)
    if not source.probabilistic:
        raise ApiError(say("charts.only_probabilistic", analysis=Term(NAMES[analysis])))
    bins = None if bins is None else _bins(bins)
    var, cap, values, before = _plotted(source, variable, cap)
    finite = np.isfinite(values)
    if not finite.any():
        raise _no_values(var, source)
    if bins is None:  # review R01-13, RF-1: every value
        xs, cumulative = empirical_cumulative(values)
        edges = np.asarray(xs, dtype=float)
    else:
        # OGR-CoreBlock 010 (v0.1.5): a range NumPy cannot cut, as values equal but in the last digits, opens half a
        # unit on each side.
        from ogr_coreblock.statistics import histogram

        found = histogram(values[finite], bins=bins)
        edges = np.asarray(found.edges[0], dtype=float)
        # over the rows with a value, as the steps (review R01-13, plan, decision 2)
        total = float((~np.isnan(values)).sum())
        cumulative = [0.0] + [float(v) / total for v in np.cumsum(np.asarray(found.counts[0], dtype=float))]
    footer = [_sample_line(source, values, var)] + _probability_lines(source, var, cap)
    view, view_note = _view(source, var, values, full_range)
    request = {"analysis": analysis, "variable": var.key, "bins": bins, "cap": cap, "full_range": bool(full_range)}
    return {"kind": "cumulative", "analysis": analysis, "units": source.units, "request": request,
            "steps": bins is None, "x_view": view,
            "title": translate(TEXTS["cumulative"]).format(variable=var.render(translate), analysis=source.name()),
            "x_label": source.label(var), "y_label": translate(TEXTS["cumulative_axis"]), "x_unit": source.unit(var),
            "x_places": source.decimals.of(_quantity(var.quantity)), "places": source.places,
            "edges": source.shown(edges, var).tolist(), "cumulative": cumulative,
            "design_fs": float(source.data.get("design_fs", 1.0) or 1.0) if var.key == FS else None,
            "values": source.shown(values[finite], var).tolist(), "ids": _ids(source, finite), "footer": footer,
            "notes": _notes(source, [values], cap, [before]) + view_note}


# ------------------------------------------------------------ the bench design (RF-15, RF-16)


def chart_bench(workspace: Workspace, project_id: str, analysis: str, chart: str = "probability_of_failure",
                zero_cell: bool = False, translate: Translate | None = None) -> dict:
    """RF-15, RF-16: a chart of the bench design of ``analysis``: against the bench face angle (one curve), or against
    the backbreak cell (a curve per angle). Each point is the cell of ``bench_table`` (spec 013): None («not
    applicable») leaves a gap; a cell with fewer valid blocks than reliable in the second analysis is hollow; the
    minimum bench width has the bench width of each angle and the threshold in its title. The filter of the results
    does not apply (spec 010, RF-14)."""

    # R02-24, RF-4: the occurrence and its cumulative say how many of the blocks generated give no valid block at each
    # angle; with ``zero_cell`` their curves start with them, at a backbreak of 0 (RF-4b)
    # review R01-13, RF-3: the title says the chart against the angle or the cell; ``title_swapped``, the other way

    from ogr_suprablock.api.ops.bench import bench_table

    translate = translate or _same
    if analysis not in FAILURES:
        raise ApiError(say("field.choice", path="analysis", found=str(analysis), allowed=", ".join(FAILURES)))
    if chart not in BENCH_CHARTS:
        raise FieldError("field.choice", "chart", found=str(chart), allowed=", ".join(BENCH_CHARTS))
    if analysis == "toppling" and chart not in TOPPLING_CHARTS:
        raise ApiError(say("charts.not_toppling"))
    if zero_cell and chart not in OCCURRENCE_CHARTS:
        raise ApiError(say("charts.no_zero_cell", path="zero_cell"))
    table = bench_table(workspace, project_id, analysis, translate=translate)
    if not table["angles"]:
        raise ApiError(say("charts.no_bench_angle"))
    name = translate(NAMES[analysis])
    places = int(workspace.get(project_id).project.section("views").display["decimals"]["chart"])
    curves, guide, notes = [], None, []
    if chart in ANGLE_CHARTS:
        column = _ANGLE_COLUMN[chart]
        xs = [float(row[0]) for row in table["values"]]
        ys = [row[column] for row in table["values"]]
        curves.append({"label": translate(BENCH_NAMES[chart]), "x": xs, "y": ys, "hollow": [False] * len(xs)})
        y_label = table["header"][column]
        x_label = table["header"][0]
        if chart == "cumulative_mean_volume":  # R02-28, RF-4
            curves[0]["y"] = running_sum(ys)
            y_label = translate(TEXTS["cumulative_mean_volume"]).format(unit=unit_symbol(table["units"], "volume"))
            notes.append(translate(TEXTS["cumulative_mean_note"]))
        if chart == "minimum_width":
            guide = {"label": translate(TEXTS["bench_width"]), "x": xs, "y": [float(row[1]) for row in table["values"]]}
            title = swapped = translate(TEXTS["minimum_width"]).format(threshold=f"{table['threshold']:g}",
                                                                       analysis=name)
        else:
            title = translate(TEXTS["bench_angle"]).format(chart=translate(BENCH_NAMES[chart]), analysis=name)
            swapped = translate(TEXTS["bench_angle_swapped"]).format(chart=translate(BENCH_NAMES[chart]),
                                                                     analysis=name)
    else:
        column = _CELL_COLUMN[chart]
        hollow_note = False
        y_label = x_label = ""
        # the columns «Blocks generated» and «Valid blocks» of the table by angle
        formed = {float(row[0]): (int(row[2]), int(row[3])) for row in table["values"]}
        missing = []
        for angle in table["angles"]:
            cells = bench_table(workspace, project_id, analysis, angle=angle, translate=translate)["cells"]
            x_label, y_label = cells["header"][0], cells["header"][column]
            xs = [float(row[0]) for row in cells["values"]]
            ys = [row[column] for row in cells["values"]]
            hollow = [False] * len(xs)
            if chart in ("sliding", "failure"):
                hollow = [row[4] is not None and row[4] < cells["reliable"] and row[column] is not None
                          for row in cells["values"]]
                hollow_note = hollow_note or any(hollow)
            if chart in OCCURRENCE_CHARTS:
                generated, valid = formed[float(angle)]
                share = (generated - valid) / generated if generated else 0.0
                missing.append(translate(TEXTS["not_formed_angle"]).format(
                    angle=f"{angle:g}", count=generated - valid, generated=generated, percent=f"{100.0 * share:.1f}"))
                if zero_cell:
                    xs = [0.0, *xs]
                    ys = [share, *((y + share for y in ys) if chart == "cumulative" else ys)]
                    hollow = [False, *hollow]
            curves.append({"label": translate(TEXTS["angle_curve"]).format(angle=f"{angle:g}"), "x": xs, "y": ys,
                           "hollow": hollow})
        if missing:
            notes.append(translate(TEXTS["not_formed"]).format(angles="; ".join(missing)))
        if hollow_note:
            notes.append(translate(TEXTS["unreliable"]).format(count=cells["reliable"]))
        title = translate(TEXTS["bench_cell"]).format(chart=translate(BENCH_NAMES[chart]), analysis=name)
        swapped = translate(TEXTS["bench_cell_swapped"]).format(chart=translate(BENCH_NAMES[chart]), analysis=name)
    gaps = sum(v is None for c in curves for v in c["y"])
    if gaps:
        notes.append(translate(TEXTS["not_applicable"]).format(count=gaps))
    if table.get("second_note") and chart in ("sliding", "failure"):
        notes.append(table["second_note"])
    return {"kind": "bench", "analysis": analysis, "units": table["units"],
            "request": {"analysis": analysis, "chart": chart, "zero_cell": bool(zero_cell)}, "title": title,
            "title_swapped": swapped,
            "x_label": x_label,
            "y_label": y_label, "places": places, "curves": curves, "guide": guide,
            "threshold": table["threshold"], "footer": [], "notes": notes}


# ------------------------------------------------------------ the table of a chart (RF-3)


def _column_texts(values: Sequence, places: int, translate: Translate) -> list[str]:
    out = []
    for v in values:
        if v is None:
            out.append("")
        elif isinstance(v, str):
            out.append(v)
        elif isinstance(v, float) and math.isinf(v):
            out.append(translate(TEXTS["stable"]))
        else:
            out.append(str(write(float(v), places, "")))
    return out


def _with_unit(text: str, unit: str) -> str:
    return f"{text} ({unit})" if unit else text


def chart_table(workspace: Workspace, project_id: str, chart: Mapping, translate: Translate | None = None) -> dict:
    """RF-3: a chart (what ``chart_*`` or ``sensitivity_run`` gave) as a table in the units of the project: ``header``
    with the units, ``values`` (numbers; None where there is none) and ``texts`` with the decimals of the display
    options."""

    translate = translate or _same
    kind = chart.get("kind")
    if kind is None:  # a sweep of the sensitivity analysis (spec 011)
        from ogr_suprablock.api.ops.sensitivity import sensitivity_table

        return sensitivity_table(workspace, project_id, chart, translate)
    places = int(chart.get("places", 4))
    columns: list[tuple[str, list, int]] = []
    if kind == "histogram":
        unit, x_places = chart["x_unit"], int(chart["x_places"])
        edges = chart["edges"]
        centres = [(a + b) / 2.0 for a, b in zip(edges, edges[1:])]
        columns += [(translate(TEXTS["lower" if unit else "lower_plain"]).format(unit=unit), edges[:-1], x_places),
                    (translate(TEXTS["upper" if unit else "upper_plain"]).format(unit=unit), edges[1:], x_places),
                    (translate(TEXTS["centre" if unit else "centre_plain"]).format(unit=unit), centres, x_places),
                    (chart["y_label"], chart["heights"], 0 if not chart["request"]["relative"] else places)]
        if chart.get("highlighted") is not None:
            columns.append((translate(TEXTS["highlighted"]), chart["highlighted"],
                            0 if not chart["request"]["relative"] else places))
        for key, title in (("fit", "fit_column"), ("input", "input_column")):
            if chart.get(key):
                columns.append((f"{translate(TEXTS[title])}: {chart[key]['name']}",
                                [float(np.interp(c, chart[key]["x"], chart[key]["y"], left=0.0, right=0.0))
                                 for c in centres], places))
    elif kind == "scatter":
        columns += [(translate(TEXTS["id"]), chart["ids"], 0), (chart["x_label"], chart["x"], int(chart["x_places"])),
                    (chart["y_label"], chart["y"], int(chart["y_places"]))]
        if chart.get("highlighted") is not None:
            columns.append((translate(TEXTS["highlighted"]),
                            [translate(TEXTS["yes" if h else "no"]) for h in chart["highlighted"]], 0))
    elif kind == "cumulative":
        columns += [(_with_unit(translate(TEXTS["value"]), chart["x_unit"]), chart["edges"], int(chart["x_places"])),
                    (chart["y_label"], chart["cumulative"], places)]
    elif kind == "bench":
        curves = list(chart["curves"]) + ([chart["guide"]] if chart.get("guide") else [])
        same_x = all(c["x"] == curves[0]["x"] for c in curves)
        if same_x:
            columns.append((chart["x_label"], curves[0]["x"], places))
            for c in curves:
                columns.append((c["label"] if len(curves) > 1 else chart["y_label"], c["y"], places))
        else:
            labels, xs, ys = [], [], []
            for c in curves:
                labels += [c["label"]] * len(c["x"])
                xs += c["x"]
                ys += c["y"]
            columns += [(translate(TEXTS["curve"]), labels, 0), (chart["x_label"], xs, places),
                        (chart["y_label"], ys, places)]
    else:
        raise FieldError("field.choice", "chart.kind", found=str(kind), allowed="histogram, scatter, cumulative, bench")
    header = [c[0] for c in columns]
    count = len(columns[0][1])
    values = [[c[1][i] for c in columns] for i in range(count)]
    texts_by_column = [_column_texts(c[1], c[2], translate) for c in columns]
    texts = [[t[i] for t in texts_by_column] for i in range(count)]
    for row_texts, row_values in zip(texts, values):
        for j, v in enumerate(row_values):
            if isinstance(v, int) and not isinstance(v, bool):
                row_texts[j] = str(v)
    return {"header": header, "values": values, "texts": texts, "units": chart.get("units")}


def chart_export(workspace: Workspace, project_id: str, chart: Mapping, path: str, kind: str | None = None,
                 translate: Translate | None = None) -> dict:
    """RF-3: the table of a chart to CSV or to Excel (by ``kind`` or by the suffix of ``path``), the whole values in
    the units of the project and the units in the header; in Excel, with the chart itself beside the table (review
    R02-25, RF-4)."""

    table = chart_table(workspace, project_id, chart, translate)
    cells = [[t if isinstance(v, float) and math.isinf(v) else v for v, t in zip(vs, ts)]
             for vs, ts in zip(table["values"], table["texts"])]
    # imported when used: not at start (spec 001, «Rendimiento»)
    from ogr_suprablock.api.chart_xml import native_chart
    from ogr_suprablock.api.export import write_table

    written = write_table(path, table["header"], cells, kind, "Chart",
                          native_chart(chart, table["header"], cells, translate or _same))
    return {"path": str(written), "rows": len(cells), "columns": len(table["header"])}
