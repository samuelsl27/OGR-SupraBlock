# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-13 (spec 014, RF-2, RF-3, RF-12): the charts of the factor of safety are read with an extreme value.

- The cumulative plot is the empirical distribution function of every value, in steps, over the blocks with a value
  (the stable without limit count and are not drawn); the intervals of before are an option (RF-1).
- The axis of the factor of safety of the cumulative and the scatter plots shows at first up to the outer fence of
  Tukey, Q3 + 3·IQR, never below twice the design factor of safety, and a note says how many are out of view (RF-2);
  «full range» shows them all (RF-4).
- The titles that name both axes say the vertical one first, also with the axes exchanged (RF-3).

Constructed data, exact; the external criteria (the batch results of tutorial 5 of the reference program) are in
`test_charts_validation.py`.
"""

from __future__ import annotations

import math

import numpy as np

from ogr_suprablock.core.charts.statistics import empirical_cumulative, fs_view

# ------------------------------------------------------------ the core (T1)


def test_the_empirical_cumulative_is_a_step_at_each_distinct_value():
    x, y = empirical_cumulative(np.array([2.0, 0.5, 1.0, 1.0, 3.0]))
    assert x == [0.5, 0.5, 1.0, 2.0, 3.0]
    assert y == [0.0, 0.2, 0.6, 0.8, 1.0]


def test_the_stable_without_limit_count_and_the_values_without_one_do_not():
    """RF-1: ∞ in the denominator, not drawn; NaN neither: so the curve below the design factor is failed / valid."""

    x, y = empirical_cumulative(np.array([0.8, 0.9, 1.5, math.inf, math.nan]))
    assert x == [0.8, 0.8, 0.9, 1.5]
    assert y == [0.0, 0.25, 0.5, 0.75]
    assert empirical_cumulative(np.array([math.inf, math.nan])) == ([], [])


def test_the_view_is_the_outer_fence_of_tukey():
    """RF-2: values 1, 2, …, 8 and one of 300: Q1 = 3 and Q3 = 7 (linear interpolation, the third and the seventh of
    nine), the fence 7 + 3 × 4 = 19; the value of 300 is out of view."""

    values = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 300.0])
    q1, q3 = np.percentile(values, [25, 75])
    assert (q1, q3) == (3.0, 7.0)
    assert fs_view(values, 1.0) == 7.0 + 3.0 * 4.0


def test_the_view_never_hides_twice_the_design_factor():
    """RF-2: all the values near 0.8 put the fence at 0.8; the view goes at least to 2 × FS_d."""

    values = np.array([0.8] * 10 + [5.0])
    assert fs_view(values, 1.0) == 2.0
    assert fs_view(values, 1.5) == 3.0
    assert fs_view(values, 3.0) is None  # 5 is below 2 × 3: everything in view


def test_no_view_with_few_values_or_all_inside():
    assert fs_view(np.array([0.5, 1.0, 300.0]), 1.0) is None  # fewer than four
    assert fs_view(np.array([0.9, 1.0, 1.1, 1.2, 1.3]), 1.0) is None  # nothing beyond
    assert fs_view(np.array([0.9, 1.0, 1.1, math.inf, math.nan, 1.2]), 1.0) is None  # only the finite ones count


# ------------------------------------------------------------ the API (T2)

#: twelve factors of a probabilistic result: seven below 1, one far out (300) and one stable without limit
FACTORS = [0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 0.99, 1.1, 1.2, 1.4, 300.0, math.inf]


def _with(factors=FACTORS):
    from test_charts_validation import _workspace_with

    return _workspace_with(list(factors), len(factors))


def _call(name, workspace, pid, **arguments):
    from ogr_suprablock.api.ops import call

    return call(workspace, name, project_id=pid, **arguments)


def test_the_cumulative_is_at_every_value_and_passes_by_the_probability_of_sliding():
    """RF-1: by default a step at each value; the proportion is over the twelve blocks with a value (the stable one
    counts, not drawn), so that just below FS = 1 the curve is 7/12, the probability of sliding of the summary."""

    from ogr_suprablock.core.probabilistic.summary import summary

    workspace, pid = _with()
    found = _call("chart_cumulative", workspace, pid, analysis="wedge")
    assert found["steps"] is True and found["request"]["bins"] is None
    assert found["edges"] == [0.6] + sorted(f for f in FACTORS if math.isfinite(f))
    assert found["cumulative"][0] == 0.0 and abs(found["cumulative"][-1] - 11 / 12) < 1e-12
    below = max(c for x, c in zip(found["edges"], found["cumulative"]) if x < 1.0)
    sliding = summary(workspace.get(pid).results["wedge"].data, "wedge")["probability_of_sliding"]
    assert abs(below - 7 / 12) < 1e-12 and abs(sliding - 7 / 12) < 1e-12
    assert any(note.startswith("Stable blocks (FS ∞) not drawn: 1") for note in found["notes"])


def test_the_intervals_are_an_option_over_the_same_blocks():
    """RF-1 (rule 7: the option moves the curve): with ``bins`` the curve of before, at the upper edge of each interval,
    over the blocks with a value too."""

    workspace, pid = _with()
    found = _call("chart_cumulative", workspace, pid, analysis="wedge", bins=4)
    assert found["steps"] is False and found["request"]["bins"] == 4
    assert len(found["edges"]) == len(found["cumulative"]) == 5
    assert found["cumulative"][1] == 10 / 12 and abs(found["cumulative"][-1] - 11 / 12) < 1e-12
    default = _call("chart_cumulative", workspace, pid, analysis="wedge")
    assert default["edges"] != found["edges"]


def test_the_cumulative_shows_the_zone_of_the_design_factor_and_says_what_is_beyond():
    """RF-2: Q1 = 0.825 and Q3 = 1.15 of the eleven finite factors (linear interpolation: the 3.5th and the 8.5th),
    the fence 1.15 + 3 × 0.325 = 2.125, above 2 × FS_d: the view goes up to it and leaves the 300 out, and the note
    says so."""

    workspace, pid = _with()
    found = _call("chart_cumulative", workspace, pid, analysis="wedge")
    finite = np.array([f for f in FACTORS if math.isfinite(f)])
    q1, q3 = np.percentile(finite, [25, 75])
    assert abs(q1 - 0.825) < 1e-12 and abs(q3 - 1.15) < 1e-12
    view = found["x_view"]
    assert abs(view["upper"] - 2.125) < 1e-12
    assert (view["lower"], view["outside"], view["total"]) == (0.6, 1, 11)
    note = "Factors of safety above 2.1250 out of view: 1 of 11 («Full range of the factor of safety» in «Change Chart " \
           "Data…» shows them)"
    assert note in found["notes"]


def test_the_full_range_shows_every_value():
    """RF-4 (rule 7): ``full_range`` takes the view and its note away; the curve is the same."""

    workspace, pid = _with()
    viewed = _call("chart_cumulative", workspace, pid, analysis="wedge")
    found = _call("chart_cumulative", workspace, pid, analysis="wedge", full_range=True)
    assert found["x_view"] is None and found["request"]["full_range"] is True
    assert not any("out of view" in note for note in found["notes"])
    assert found["cumulative"] == viewed["cumulative"]


def test_with_the_cap_the_capped_values_enter_the_fence():
    """The cap of 100 takes the 300 and the ∞: both above the view, two out of twelve."""

    workspace, pid = _with()
    found = _call("chart_cumulative", workspace, pid, analysis="wedge", cap=100.0)
    assert found["x_view"]["outside"] == 2 and found["x_view"]["total"] == 12
    assert found["cumulative"][-1] == 1.0


def test_another_variable_is_not_cut():
    workspace, pid = _with()
    found = _call("chart_cumulative", workspace, pid, analysis="wedge", variable="volume")
    assert found["x_view"] is None


def test_the_scatter_plot_cuts_the_axis_of_the_factor_of_safety_whichever_it_is():
    """RF-2: the factor of safety on the vertical axis by default, on the horizontal one when asked; the other axis is
    not cut. RF-3: the title says the vertical axis first, ``title_swapped`` the other one."""

    workspace, pid = _with()
    found = _call("chart_scatter", workspace, pid, analysis="wedge", x="volume")
    assert found["x_view"] is None and abs(found["y_view"]["upper"] - 2.125) < 1e-12 and found["y_view"]["outside"] == 1
    assert found["title"] == "Factor of Safety vs. Wedge Volume (Wedge)"
    assert found["title_swapped"] == "Wedge Volume vs. Factor of Safety (Wedge)"
    assert sum("out of view" in note for note in found["notes"]) == 1
    exchanged = _call("chart_scatter", workspace, pid, analysis="wedge", x="fs", y="volume")
    assert exchanged["y_view"] is None and abs(exchanged["x_view"]["upper"] - 2.125) < 1e-12
    whole = _call("chart_scatter", workspace, pid, analysis="wedge", x="volume", full_range=True)
    assert whole["y_view"] is None and whole["request"]["full_range"] is True


# ------------------------------------------------------------ the titles (T3)


def test_the_title_of_the_bench_says_the_chart_against_the_angle_or_the_cell():
    """RF-3: the vertical axis first; with the axes exchanged, the title of before."""

    from test_charts_api import _bench_workspace

    workspace, pid = _bench_workspace()
    angle = _call("chart_bench", workspace, pid, analysis="wedge", chart="probability_of_failure")
    assert angle["title"] == "Total Probability of Failure vs. Bench Face Angle (Wedge)"
    assert angle["title_swapped"] == "Bench Face Angle vs. Total Probability of Failure (Wedge)"
    cell = _call("chart_bench", workspace, pid, analysis="wedge", chart="occurrence")
    assert cell["title"] == "Cell Probability of Occurrence vs. Backbreak Cell (Wedge)"
    assert cell["title_swapped"] == "Backbreak Cell vs. Cell Probability of Occurrence (Wedge)"
    from ogr_suprablock.api.ops.charts import TEXTS
    from ogr_suprablock.i18n.es_charts import ES

    assert ES[TEXTS["bench_angle"]] == "{chart} frente al ángulo de cara de banco ({analysis})"
    assert ES[TEXTS["bench_cell"]] == "{chart} frente a la celda de retroexcavación ({analysis})"


def test_the_titles_of_the_sensitivity_say_the_factor_of_safety_first_or_second():
    from ogr_suprablock.api.ops.sensitivity import titles

    assert titles("Cohesion", "Wedge", lambda t: t) == ("Factor of Safety vs. Cohesion (Wedge)",
                                                        "Cohesion vs. Factor of Safety (Wedge)")
    assert titles(None, "Wedge", lambda t: t) == ("Factor of Safety vs. Percent of Range (Wedge)",
                                                  "Percent of Range vs. Factor of Safety (Wedge)")


# ------------------------------------------------------------ the figure (T4)


def _cumulative(**more):
    chart = {"kind": "cumulative", "title": "Cumulative Distribution of Factor of Safety (Wedge)",
             "x_label": "Factor of Safety", "y_label": "Cumulative Probability", "x_places": 3, "places": 4,
             "edges": [0.6, 0.6, 0.9, 1.5, 300.0], "cumulative": [0.0, 0.25, 0.5, 0.75, 1.0], "steps": True,
             "x_view": {"lower": 0.6, "upper": 2.0, "outside": 1, "total": 4}, "design_fs": 1.0, "footer": [],
             "notes": [], "request": {}}
    chart.update(more)
    return chart


def test_the_cumulative_is_drawn_in_steps_up_to_the_view():
    """RF-1, RF-2: the steps after each value, and the axis of the factor of safety from 0.6 to 2 with 5 % of margin;
    the 300 is out of view."""

    from _gui import qapp
    from test_charts_window import _figure

    qapp()
    figure = _figure(_cumulative())
    line = figure.axes.get_lines()[0]
    assert line.get_drawstyle() == "steps-post"
    low, high = figure.axes.get_xlim()
    assert abs(low - (0.6 - 0.07)) < 1e-9 and abs(high - (2.0 + 0.07)) < 1e-9
    whole = _figure(_cumulative(x_view=None, steps=False))
    assert whole.axes.get_xlim()[1] > 300.0 and whole.axes.get_lines()[0].get_drawstyle() == "default"


def test_a_limit_written_wins_and_zoom_all_goes_back_to_the_view():
    from _gui import qapp
    from test_charts_window import _figure

    from ogr_suprablock.gui.charts.options import ChartOptions

    qapp()
    figure = _figure(_cumulative())
    figure.set_options(ChartOptions(x_max=400.0))
    assert figure.axes.get_xlim()[1] == 400.0
    figure.zoom_all()
    assert abs(figure.axes.get_xlim()[1] - 2.07) < 1e-9


def test_with_the_axes_exchanged_the_view_and_the_title_follow():
    """RF-2, RF-3: the view of the factor of safety of a scatter plot goes to the axis it is drawn on, and the title is
    the swapped one; a logarithmic axis takes a margin by a factor."""

    from _gui import qapp
    from test_charts_window import _figure, _scatter

    from ogr_suprablock.gui.charts.options import ChartOptions

    qapp()
    chart = _scatter(title="Factor of Safety vs. Wedge Volume (Wedge)",
                     title_swapped="Wedge Volume vs. Factor of Safety (Wedge)",
                     y=[0.8, 1.2, 300.0], y_view={"lower": 0.8, "upper": 2.0, "outside": 1, "total": 3}, x_view=None)
    figure = _figure(chart)
    assert figure.axes.get_title() == "Factor of Safety vs. Wedge Volume (Wedge)\nHighlighted: Factor of Safety < 1.000"
    assert abs(figure.axes.get_ylim()[1] - 2.06) < 1e-9
    figure.set_options(ChartOptions(swap=True))
    assert figure.axes.get_title().startswith("Wedge Volume vs. Factor of Safety (Wedge)")
    assert abs(figure.axes.get_xlim()[1] - 2.06) < 1e-9
    figure.set_options(ChartOptions(swap=True, x_log=True))
    low, high = figure.axes.get_xlim()
    assert abs(low - 0.8 / 1.05) < 1e-9 and abs(high - 2.1) < 1e-9
    plain = _figure(_scatter())  # no swapped title: the title
    plain.set_options(ChartOptions(swap=True))
    assert plain.axes.get_title().startswith("FS vs. V (Wedge)")


def test_the_steps_go_along_the_vertical_axis_when_exchanged():
    from _gui import qapp
    from test_charts_window import _figure

    from ogr_suprablock.gui.charts.options import ChartOptions

    qapp()
    figure = _figure(_cumulative())
    figure.set_options(ChartOptions(swap=True))
    assert figure.axes.get_lines()[0].get_drawstyle() == "steps-pre"
    assert abs(figure.axes.get_ylim()[1] - 2.07) < 1e-9


def test_many_values_have_no_markers_and_say_why():
    from _gui import qapp
    from test_charts_window import _figure

    qapp()
    edges = [0.5 + i / 1000 for i in range(400)]
    figure = _figure(_cumulative(edges=edges, cumulative=[i / 400 for i in range(400)], x_view=None))
    assert figure.allowed().markers == "Not with more than 200 values: they would hide the curve"
    assert figure.axes.get_lines()[0].get_marker() in ("None", "", None)
    few = _figure(_cumulative())
    assert few.allowed().markers == "" and few.axes.get_lines()[0].get_marker() == "o"


def test_the_sensitivity_chart_takes_its_swapped_title():
    from _gui import qapp
    from test_sensitivity_window import _curve, _data

    from ogr_suprablock.gui.charts.options import ChartOptions
    from ogr_suprablock.gui.sensitivity.chart import SensitivityChart

    qapp()
    data = _data([_curve()])
    data.title_swapped = "X vs. Factor of Safety (Wedge)"
    chart = SensitivityChart()
    chart.set_data(data)
    assert chart.axes.get_title().startswith("Factor of Safety vs. X (Wedge)")
    chart.set_options(ChartOptions(swap=True))
    assert chart.axes.get_title().startswith("X vs. Factor of Safety (Wedge)")


# ------------------------------------------------------------ the dialog (T5)

_CHOICES = {"wedge": {"variables": [
    {"key": "fs", "name": "Factor of Safety", "unit": "", "quantity": "safety_factor", "sampled": False,
     "input": False},
    {"key": "volume", "name": "Wedge Volume", "unit": "m³", "quantity": "volume", "sampled": False, "input": False}]}}


def test_the_cumulative_dialog_asks_every_value_by_default():
    """RF-1, RF-4: no intervals and no full range by default; ticked, they reach the request; the number is grey
    without «Group in intervals» and says why."""

    from _gui import qapp

    from ogr_suprablock.gui.charts.dialogs import ChartEditor

    qapp()
    editor = ChartEditor("cumulative", _CHOICES, None)
    assert editor.values() == {"analysis": "wedge", "variable": "fs", "bins": None, "cap": 100.0, "full_range": False}
    assert not editor.bins.isEnabled() and editor.bins.toolTip() == "Only when grouped in intervals"
    editor.group.setChecked(True)
    editor.bins.setValue(12)
    editor.full_range.setChecked(True)
    assert editor.bins.isEnabled()
    assert editor.values() == {"analysis": "wedge", "variable": "fs", "bins": 12, "cap": 100.0, "full_range": True}
    again = ChartEditor("cumulative", _CHOICES, None, initial=editor.values())  # «Change Chart Data…»
    assert again.group.isChecked() and again.bins.value() == 12 and again.full_range.isChecked()


def test_the_full_range_is_grey_without_the_factor_of_safety():
    from _gui import qapp

    from ogr_suprablock.gui.charts.dialogs import ChartEditor

    qapp()
    editor = ChartEditor("scatter", _CHOICES, None)
    assert editor.full_range.isEnabled() and editor.values()["full_range"] is False
    editor.full_range.setChecked(True)
    assert editor.values()["full_range"] is True
    editor.y.setCurrentIndex(editor.y.findData("volume"))
    assert not editor.full_range.isEnabled() and not editor.full_range.isChecked()
    assert editor.full_range.toolTip() == "Only when the factor of safety is plotted"
    assert editor.values()["full_range"] is False
    histogram = ChartEditor("histogram", _CHOICES, None)
    assert "full_range" not in histogram.values() and histogram.values()["bins"] == 30


def test_the_window_draws_the_cumulative_of_every_value_and_its_view():
    """RF-1, RF-2 through the window: a probabilistic analysis computed, the cumulative plot asked as its dialog asks
    it by default is in steps and its foot says the view when there is one."""

    from _gui import program
    from test_charts_window import _probabilistic

    with program() as app:
        window = app.new_project()
        _probabilistic(window)
        dialog = window.open_chart_dialog("cumulative")
        request = dialog.editor.values()
        dialog.close()
        assert request["bins"] is None and request["full_range"] is False
        assert window.run_chart("cumulative", request)
        tab = window.views.active_chart()
        assert tab.result["steps"] is True
        assert tab.chart.axes.get_lines()[0].get_drawstyle() == "steps-post"
