# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-35 in the window, off screen: «Analysis > Critical Tension Crack…», off with its reason (RF-5), the search
in the background task and its dialog (RF-1, RF-4), and «Use This Distance» (RF-2). The numbers are validated in
``test_critical_crack.py`` (tutorial 2 of the planar program of reference: 19.74 m, FS 1.56838)."""

from __future__ import annotations

from _gui import program
from ogr_ui.testing import commands, menus

from test_critical_crack import _project

from ogr_suprablock.gui import main_window


def _tutorial_2(window, cohesion=100.0):
    """The tutorial 2 with its vertical crack 5 m behind the crest, computed, and its plane (joint 3) in view."""

    project = _project(cohesion=cohesion, distance=5.0)
    document = window.document
    document.edit("Tutorial 2", document.project.with_section("slope", project.section("slope")).with_section(
        "joints", project.section("joints")))
    window.changed()
    data = window.views.current("planar")
    window.views.choose("planar", next(b["id"] for b in data["blocks"] if b["joint"] == 3))


def _inline(_window, fn, _title=""):
    """The background task of ``ogr_ui.background``, run here."""

    return fn(lambda done, total: None)


def _search(window):
    before, main_window.run_task = main_window.run_task, _inline
    try:
        return window.do_critical_crack()
    finally:
        main_window.run_task = before  # rule 5


def test_the_order_is_in_the_analysis_menu_and_says_why_when_off():
    with program() as app:
        window = app.new_project()
        assert menus.unreachable(window, window.actions_by_key) == []
        assert menus.silent_disabled(window, window.actions_by_key) == []
        assert "Critical Tension Crack…" in commands.names(commands.find(window, "crack"))
        analysis = [a.data() for a in window.menus["analysis"].actions() if a.data()]
        assert analysis[analysis.index("sensitivity") + 1] == "critical_crack"
        action = window.actions_by_key["critical_crack"]
        # the default project has no crack
        assert not action.isEnabled() and "Tension crack exists" in action.statusTip()
        _tutorial_2(window)
        assert action.isEnabled(), action.statusTip()
        app.set_auto_compute(False)
        window.document.edit("crack", window.document.project.with_section("slope", _project(distance=6.0).section(
            "slope")))
        window.changed()
        assert not action.isEnabled() and "Compute first" in action.statusTip()
        window.recompute()
        window.refresh_actions()
        assert action.isEnabled()
        window.run("settings_set", probabilistic=True, compute=False)
        window.changed()
        assert not action.isEnabled() and action.statusTip() == "Only in a deterministic analysis"


def test_the_search_shows_the_distance_and_puts_it_in_the_model():
    with program() as app:
        window = app.new_project()
        _tutorial_2(window)
        steps = list(window.document.history.steps())
        dialog = _search(window)
        assert dialog is not None and dialog.isVisible()
        text = dialog.result.text()
        assert "Distance from crest: 19.75 m" in text and "Factor of safety: 1.568" in text, text
        assert "from 0.00 m to 47.24 m" in text, text
        assert "It now is 5.00 m" in dialog.note.text()
        assert dialog.use_button.isEnabled()
        assert window.document.history.steps() == steps  # the search changes nothing
        dialog.use_button.click()
        document = window.document
        distance = document.project.section("slope").tension_crack.distance
        assert abs(distance - 19.7467) < 1e-3 and document.history.undo_name() == "Slope geometry"
        row = next(b for b in window.views.current("planar")["blocks"] if b["joint"] == 3)
        assert abs(row["fs"] - 1.56838) < 1e-5
        window.do_undo()
        assert window.document.project.section("slope").tension_crack.distance == 5.0


def test_without_a_distance_to_use_the_dialog_says_why():
    """Without cohesion the factor of safety does not depend on the crack (RF-4): no distance, «Use This Distance» off
    with its reason."""

    with program() as app:
        window = app.new_project()
        _tutorial_2(window, cohesion=0.0)
        dialog = _search(window)
        assert "does not depend on the distance" in dialog.result.text()
        assert "Distance from crest" not in dialog.result.text()
        assert not dialog.use_button.isEnabled() and "no distance" in dialog.use_button.toolTip()
        dialog.close()


# ------------------------------------------------------------ T5: the minimum of each curve (RF-3)


def test_the_chart_marks_the_lowest_point_of_each_curve_and_says_it():
    """The figure of tutorial 2 (the crack from 0 to 47 m) never marked its minimum: now a hollow square at 20 m, and
    the legend says it; a curve without minimum (flat, or a sweep of before) has neither."""

    from _gui import qapp

    from ogr_suprablock.gui.sensitivity.chart import ChartData, Curve, SensitivityChart

    qapp()
    chart = SensitivityChart()
    chart.resize(800, 600)
    lowest = Curve("Tension crack distance", "m", [0.0, 20.0, 40.0], [1.6616, 1.5684, 1.6204], ["ok"] * 3, [], 0.0,
                   40.0, (20.0, 1.5684))
    chart.set_data(ChartData("Factor of Safety vs. Tension crack distance (Planar)", "Block 3: joint 3", [lowest], 1.0))
    assert chart.legend_texts == ["Tension crack distance; lowest FS 1.5684 at 20 m"]
    square = chart.axes.get_lines()[1]
    assert square.get_marker() == "s" and list(square.get_xdata()) == [20.0] and list(square.get_ydata()) == [1.5684]
    flat = Curve("Tension crack distance", "m", [0.0, 20.0], [1.0, 1.0], ["ok"] * 2, [], 0.0, 20.0)
    chart.set_data(ChartData("Factor of Safety vs. Tension crack distance (Planar)", "Block 3: joint 3", [flat], 1.0))
    assert chart.legend_texts == ["Tension crack distance"]
    assert [line.get_marker() for line in chart.axes.get_lines()].count("s") == 0


def test_the_sweep_of_the_window_marks_the_minimum_of_the_tutorial_2():
    with program() as app:
        window = app.new_project()
        _tutorial_2(window)
        row = window.views.viewed_row("planar")
        assert window.run_sensitivity({"analysis": "planar", "block_id": row["id"], "intervals": 47,
                                       "rows": [{"variable": "slope.tension_crack.distance", "from": 0.0,
                                                 "to": 47.0}]})
        chart = window.views.active_chart().chart
        assert chart.data.curves[0].minimum[0] == 20.0
        assert "lowest FS 1.5684 at 20 m" in chart.legend_texts[0], chart.legend_texts
