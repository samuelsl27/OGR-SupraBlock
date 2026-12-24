# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 014 in the window, off screen: the options and the figure (RF-2, RF-6, RF-14), the tab, the orders and the
controller (RF-1, RF-3, RF-5, RF-12, RF-15), the dialogs (RF-4, RF-8 to RF-12, RF-15) and the panel of the
sensitivity chart (RF-17)."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from _gui import answers, program, qapp, theme_put_back
from _probabilistic import tutorial_5
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QDialogButtonBox

from ogr_ui import themes
from ogr_ui.testing import commands, menus

from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS


def _probabilistic(window, samples=12):
    document = window.document
    document.edit("Tutorial 5", tutorial_5(samples=samples))
    window.changed()


def _tutorial_1(window):
    document = window.document
    document.edit("Tutorial 1", document.project.with_section("slope", TUTORIAL_1).with_section("joints",
                                                                                              TUTORIAL_1_JOINTS))
    window.changed()


def _histogram(**more):
    chart = {"kind": "histogram", "analysis": "wedge", "units": "metric_kpa", "title": "Histogram of X (Wedge)",
             "x_label": "Factor of Safety", "y_label": "Frequency", "x_unit": "", "x_places": 3, "places": 4,
             "edges": [0.5, 1.0, 1.5, 2.0], "heights": [3.0, 5.0, 2.0], "counts": [3, 5, 2], "highlighted": None,
             "highlight_count": None, "rules": "", "fit": None, "input": None, "design_fs": 1.0, "values": [],
             "footer": ["Sample: mean = 1.1, std. dev. = 0.4, min = 0.5, max = 2, n = 10"],
             "notes": ["Stable blocks (FS ∞) not drawn: 1 (0.0909 of the blocks)"],
             "request": {"analysis": "wedge", "variable": "fs", "relative": False}}
    chart.update(more)
    return chart


def _scatter(**more):
    chart = {"kind": "scatter", "analysis": "wedge", "units": "metric_kpa", "title": "FS vs. V (Wedge)",
             "x_label": "Wedge Volume (m³)", "y_label": "Factor of Safety", "x_unit": "m³", "y_unit": "",
             "x_places": 2, "y_places": 3, "places": 4, "x": [1.0, 2.0, 3.0], "y": [0.8, 1.2, 1.6], "ids": [4, 5, 6],
             "highlighted": [True, False, False], "highlight_count": 1, "rules": "Factor of Safety < 1.000",
             "regression": {"alpha": 0.4, "beta": 0.4, "r": 1.0, "x": [1.0, 3.0], "y": [0.8, 1.6]},
             "footer": ["Points: 3"], "notes": [], "request": {"analysis": "wedge"}}
    chart.update(more)
    return chart


def _figure(chart):
    from ogr_suprablock.gui.charts.figure import ChartFigure

    figure = ChartFigure()
    figure.resize(800, 600)
    figure.set_chart(chart)
    return figure


# ------------------------------------------------------------ T7: the options and the figure (RF-2, RF-6, RF-14)


def test_a_histogram_is_drawn_with_its_bars_its_design_line_and_its_foot():
    qapp()
    figure = _figure(_histogram())
    bars = figure.axes.patches
    assert [round(b.get_height(), 9) for b in bars] == [3.0, 5.0, 2.0]
    assert [round(b.get_x(), 9) for b in bars] == [0.5, 1.0, 1.5]
    design = [line for line in figure.axes.get_lines() if line.get_label() == "Design FS = 1"]
    assert design and design[0].get_linestyle() == "--" and list(design[0].get_xdata()) == [1.0, 1.0]
    assert "mean = 1.1" in figure.footer_text and "Stable blocks" in figure.footer_text  # RF-6, RF-9
    assert figure.tip_at(1.2, 1.0) == "Factor of Safety: 1.000 – 1.500 · Frequency: 5"
    assert figure.tip_at(1.2, 9.0) == ""  # over the bar
    assert not figure.image().isNull()


def test_the_highlight_and_the_curves_of_a_histogram():
    qapp()
    fit = {"kind": "normal", "name": "Normal", "x": [0.5, 1.25, 2.0], "y": [1.0, 4.0, 1.0]}
    figure = _figure(_histogram(highlighted=[2.0, 1.0, 0.0], highlight_count=3, rules="Factor of Safety < 1.200",
                                fit=fit))
    bars = figure.axes.patches
    assert len(bars) == 6 and bars[3].get_hatch() == "///" and bars[3].get_height() == 2.0  # B4: not the colour alone
    assert bars[0].get_facecolor() != bars[3].get_facecolor()
    assert "Highlighted (3)" in figure.legend_texts and "Best fit: Normal" in figure.legend_texts
    assert "Blocks (10)" in figure.legend_texts
    assert "Highlighted: Factor of Safety < 1.200" in figure.axes.get_title()
    empty = _figure(_histogram(highlighted=[0.0, 0.0, 0.0], highlight_count=0, rules="FS < 0"))
    assert "Highlighted: no block" in empty.legend_texts


def test_a_scatter_plot_its_highlight_and_its_regression():
    qapp()
    figure = _figure(_scatter())
    lines = figure.axes.get_lines()
    points, picked, line = lines[0], lines[1], lines[2]
    assert list(points.get_xdata()) == [1.0, 2.0, 3.0] and points.get_marker() == "o"
    assert list(picked.get_xdata()) == [1.0] and picked.get_marker() == "s"  # another marker (B4)
    assert list(line.get_xdata()) == [1.0, 3.0] and line.get_label() == "Regression line (r = 1.0000)"
    assert figure.tip_at(2.0, 1.2) == "Wedge Volume (m³) = 2.00 · Factor of Safety = 1.200 · ID 5"


def test_the_cumulative_and_the_bench_curves():
    qapp()
    cumulative = _figure({"kind": "cumulative", "title": "C", "x_label": "Factor of Safety",
                          "y_label": "Cumulative Probability", "x_places": 3, "places": 4, "edges": [0.5, 1.0, 1.5],
                          "cumulative": [0.0, 0.4, 1.0], "design_fs": 1.0, "footer": [], "notes": [],
                          "request": {}})
    assert list(cumulative.axes.get_lines()[0].get_ydata()) == [0.0, 0.4, 1.0]
    bench = _figure({"kind": "bench", "title": "B", "x_label": "Backbreak cell (m)", "y_label": "Probability",
                     "places": 4, "curves": [{"label": "60°", "x": [1.0, 2.0, 3.0], "y": [0.1, None, 0.3],
                                              "hollow": [False, False, True]},
                                             {"label": "70°", "x": [1.0, 2.0, 3.0], "y": [0.2, 0.3, 0.4],
                                              "hollow": [False, False, False]}],
                     "guide": {"label": "Bench width", "x": [1.0, 3.0], "y": [7.0, 7.0]}, "footer": [],
                     "notes": [], "request": {}})
    lines = bench.axes.get_lines()
    first = list(lines[0].get_ydata())
    assert first[0] == 0.1 and first[1] != first[1]  # a gap (NaN) where there is no value
    hollow = lines[1]
    assert list(hollow.get_xdata()) == [3.0] and hollow.get_markerfacecolor() != hollow.get_markeredgecolor()
    assert lines[2].get_marker() != lines[0].get_marker()  # each curve its marker (B4)
    assert lines[-1].get_label() == "Bench width" and lines[-1].get_linestyle() == "--"
    assert bench.tip_at(2.0, 0.3).startswith("70° · Backbreak cell (m) = 2.0000")


def test_every_option_changes_the_drawing():
    """Rule 7: each option of the panel moves something of the drawing."""

    qapp()
    from ogr_suprablock.gui.charts.options import ChartOptions

    figure = _figure(_scatter())

    def drawn(**values):
        figure.set_options(ChartOptions(**values))
        ax = figure.axes
        return {"legend": ax.get_legend() is not None, "labels": len(ax.texts),
                "size": ax.get_lines()[0].get_markersize(), "grid": ax.xaxis.get_gridlines()[0].get_visible(),
                "colour": ax.get_lines()[0].get_color(), "xlim": tuple(ax.get_xlim()), "ylim": tuple(ax.get_ylim()),
                "xscale": ax.get_xscale(), "yscale": ax.get_yscale(), "x": list(ax.get_lines()[0].get_xdata()),
                "tip": figure.tip_at(2.0, 1.2)}

    base = drawn()
    assert drawn(legend=False)["legend"] != base["legend"]
    assert drawn(labels=True)["labels"] > base["labels"]
    assert drawn(marker_size=9)["size"] != base["size"]
    assert drawn(grid=False)["grid"] != base["grid"]
    assert drawn(palette="contrast")["colour"] != base["colour"]
    assert drawn(x_min=0.0, x_max=10.0)["xlim"] == (0.0, 10.0)
    assert drawn(y_min=0.0, y_max=5.0)["ylim"] == (0.0, 5.0)
    assert drawn(x_log=True)["xscale"] == "log" and drawn(y_log=True)["yscale"] == "log"
    reversed_x = drawn(x_reverse=True)["xlim"]
    assert reversed_x[0] > reversed_x[1]
    reversed_y = drawn(y_reverse=True)["ylim"]
    assert reversed_y[0] > reversed_y[1]
    assert drawn(swap=True)["x"] == [0.8, 1.2, 1.6]
    assert drawn(tips=False)["tip"] == "" and base["tip"]
    cumulative = _figure({"kind": "cumulative", "title": "C", "x_label": "X", "y_label": "Y", "x_places": 3,
                          "places": 4, "edges": [0.5, 1.0], "cumulative": [0.0, 1.0], "design_fs": None,
                          "footer": [], "notes": [], "request": {}})
    assert cumulative.axes.get_lines()[0].get_marker() == "o"
    cumulative.set_options(ChartOptions(markers=False))
    assert cumulative.axes.get_lines()[0].get_marker() in ("None", "", None)


def test_what_cannot_apply_is_grey_with_its_reason():
    qapp()
    from ogr_suprablock.gui.charts.options import ChartOptions, OptionsPanel

    figure = _figure(_scatter(x=[-1.0, 2.0, 3.0]))
    allowed = figure.allowed()
    assert allowed.x_log == "Not with values ≤ 0 on this axis" and allowed.y_log == ""
    assert allowed.markers == "Only in the charts of lines"
    figure.set_options(ChartOptions(x_log=True))
    assert figure.axes.get_xscale() == "linear"  # not applied
    many = _figure(_scatter(x=list(range(1, 302)), y=[1.0] * 301, ids=list(range(301)), highlighted=None,
                            regression=None))
    assert "more than 200" in many.allowed().labels
    panel = OptionsPanel()
    panel.set_allowed(allowed)
    assert not panel.x_log.isEnabled() and panel.x_log.toolTip() == "Not with values ≤ 0 on this axis"
    seen = []
    panel.changed.connect(seen.append)
    panel.x_min.setText("5")
    panel.x_max.setText("2")
    panel.x_max.editingFinished.emit()
    assert "must be less than its maximum" in panel.reason.text() and not panel.reason.isHidden()
    assert seen[-1].x_min is None and seen[-1].x_max is None  # not applied (casos límite)
    panel.x_max.setText("9")
    panel.x_max.editingFinished.emit()
    assert seen[-1].x_min == 5.0 and seen[-1].x_max == 9.0 and panel.reason.isHidden()
    panel.x_min.setText("abc")
    panel.x_min.editingFinished.emit()
    assert "is not a number" in panel.reason.text()


def test_the_figure_takes_the_colours_of_the_theme():
    qapp()
    figure = _figure(_histogram())
    light = figure.figure.get_facecolor()
    with theme_put_back():
        themes.apply_theme(qapp(), "dark")
        figure.redraw()
        assert figure.figure.get_facecolor() != light


# ------------------------------------------------------------ T8: the orders, the tab, the controller (RF-1, RF-3)


def test_every_order_is_in_a_menu_says_why_when_off_and_the_search_finds_it():
    with program() as app:
        window = app.new_project()
        assert menus.unreachable(window, window.actions_by_key) == []
        assert menus.silent_disabled(window, window.actions_by_key) == []
        for name in ("Histogram…", "Scatter Plot…", "Cumulative Plot…", "Bench Design Chart…"):
            assert name in commands.names(commands.find(window, name[:6]))
        actions = window.actions_by_key
        assert actions["histogram"].isEnabled() and actions["scatter_plot"].isEnabled()
        assert not actions["cumulative_plot"].isEnabled()  # RF-12: deterministic
        assert actions["cumulative_plot"].statusTip().startswith("Only in a probabilistic analysis")
        assert not actions["bench_chart"].isEnabled() and actions["chart_options"].isChecked()
        app.set_auto_compute(False)
        _tutorial_1(window)
        assert not actions["histogram"].isEnabled() and "Compute first" in actions["histogram"].statusTip()


def test_a_histogram_opens_in_its_tab_and_a_new_one_takes_its_place():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        assert window.run_chart("histogram", {"analysis": "wedge", "variable": "fs", "bins": 5})
        views = window.views
        key = "chart:histogram:wedge"
        assert views.area.active_key() == key and views.area.windows[key].windowTitle() == "Histogram (wedge)"
        tab = views.active_chart()
        assert tab.result["title"] == "Histogram of Factor of Safety (Wedge)" and len(tab.result["heights"]) == 5
        assert all(window.actions_by_key[k].isEnabled() for k in ("copy_chart_data", "close_chart", "zoom_chart"))
        assert window.run_chart("histogram", {"analysis": "wedge", "variable": "volume", "bins": 3})
        assert [k for k in views.area.keys() if k.startswith("chart:")] == [key]
        assert len(views.active_chart().result["heights"]) == 3
        assert window.run_chart("scatter", {"analysis": "wedge", "x": "volume", "y": "fs"})
        assert views.area.windows["chart:scatter:wedge"].windowTitle() == "Scatter (wedge)"
        assert not window.run_chart("histogram", {"analysis": "wedge", "variable": "nothing"})
        assert "no variable" in window.statusBar().currentMessage()


def test_the_orders_of_a_chart_of_the_results():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        assert window.run_chart("scatter", {"analysis": "wedge", "x": "volume", "y": "fs"})
        window.do_copy_chart_data()
        text = QGuiApplication.clipboard().text().splitlines()
        assert text[0] == "ID\tWedge Volume (m³)\tFactor of Safety" and len(text) == 4
        window.do_copy_chart_image()
        assert not QGuiApplication.clipboard().image().isNull()
        window.do_copy_view()
        assert not QGuiApplication.clipboard().image().isNull()
        tab = window.views.active_chart()
        tab.panel.x_min.setText("0")
        tab.panel.x_min.editingFinished.emit()
        assert tab.chart.options.x_min == 0.0
        window.do_zoom_chart()
        assert tab.chart.options.x_min is None
        folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-charts-"))
        try:
            path = str(folder / "chart.csv")
            with answers(table_file=lambda _window, _name: path):
                window.do_export_chart_data()
            assert Path(path).read_bytes().decode("utf-8-sig").startswith("ID,Wedge Volume (m³),Factor of Safety")
        finally:
            shutil.rmtree(folder, ignore_errors=True)
        window.do_change_chart_data()
        editor = window.chart_dialog.editor
        assert editor.kind == "scatter" and editor.values()["x"] == "volume"
        window.chart_dialog.close()
        window.actions_by_key["chart_options"].trigger()
        assert tab.panel.isHidden() and not window.views.state.chart_panel
        window.actions_by_key["chart_options"].trigger()
        assert not tab.panel.isHidden()
        window.do_close_chart()
        assert "chart:scatter:wedge" not in window.views.area.keys() and window.views.state.plots == {}


def test_a_chart_is_computed_again_or_says_it_is_out_of_date():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        assert window.run_chart("histogram", {"analysis": "wedge", "variable": "volume", "bins": 4})
        tab = window.views.plots["chart:histogram:wedge"]
        before = list(tab.result["edges"])
        document = window.document
        slope = document.project.section("slope")
        from dataclasses import replace

        document.edit("Higher", document.project.with_section("slope", replace(slope, face=replace(
            slope.face, height=slope.face.height * 1.5))))
        window.changed()  # computed again (auto compute): the chart follows
        assert tab.result["edges"] != before and not tab.stale and tab.note.isHidden()
        app.set_auto_compute(False)
        document.edit("Lower", document.project.with_section("slope", slope))
        window.changed()
        assert tab.stale.startswith("Out of date: ") and not tab.note.isHidden()
        assert "Out of date" in tab.chart.axes.get_title()


def test_the_filter_is_said_and_the_charts_stay_open_in_the_new_language():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        window.run_views("quick_filter_apply", fs=[None, 0.9])
        assert window.run_chart("histogram", {"analysis": "wedge", "variable": "fs", "bins": 4})
        tab = window.views.active_chart()
        assert any("Filter" in n for n in tab.result["notes"])  # RF-5
        tab.panel.palette.setCurrentIndex(tab.panel.palette.findData("greys"))
        app.change_language("es")
        qapp().processEvents()
        [new] = app.windows()
        key = "chart:histogram:wedge"
        assert new.views.area.windows[key].windowTitle() == "Histograma (cuña)"
        found = new.views.plots[key]
        assert found.result["title"] == "Histograma de Factor de seguridad (Cuña)"
        assert found.options.palette == "greys"  # the options of the chart, kept
        assert new.actions_by_key["histogram"].text() == "Histograma…"


def test_the_cumulative_and_the_bench_in_a_probabilistic_analysis():
    with program() as app:
        window = app.new_project()
        _probabilistic(window)
        actions = window.actions_by_key
        assert actions["cumulative_plot"].isEnabled()
        assert not actions["bench_chart"].isEnabled() and "bench design" in actions["bench_chart"].statusTip()
        assert window.run_chart("cumulative", {"analysis": "wedge", "variable": "fs", "bins": 10})
        assert window.views.area.windows["chart:cumulative:wedge"].windowTitle() == "Cumulative (wedge)"
        assert window.views.active_chart().result["cumulative"][-1] == 1.0


# ------------------------------------------------------------ T9: the dialogs (RF-4, RF-8 to RF-12, RF-15)


def test_the_histogram_dialog_gives_its_request():
    with program() as app:
        window = app.new_project()
        _probabilistic(window)
        dialog = window.open_chart_dialog("histogram")
        editor = dialog.editor
        assert [editor.failure.itemData(i) for i in range(editor.failure.count())] == ["wedge", "planar", "toppling"]
        assert editor.values() == {"analysis": "wedge", "variable": "fs", "bins": 30, "cap": 100.0, "relative": False,
                                   "fit": False, "candidates": ["normal", "uniform", "triangular", "beta",
                                                                "exponential", "lognormal", "gamma"],
                                   "input_distribution": False, "highlight": []}
        assert editor.cap_box.isEnabled() and not editor.input.isEnabled()
        assert "sampled with a distribution" in editor.input.toolTip()
        sampled = next(i for i in range(editor.variable.count()) if editor.variable.itemData(i).startswith("sampled:")
                       and "friction" in editor.variable.itemText(i))
        editor.variable.setCurrentIndex(sampled)
        assert editor.input.isEnabled() and not editor.cap_box.isEnabled()
        assert editor.cap_box.toolTip() == "Only when the factor of safety is plotted"
        editor.fit.setChecked(True)
        for box in editor.candidates.values():
            box.setChecked(False)
        assert editor.invalid_reason() == "Choose at least one candidate distribution"
        assert not dialog.buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled()
        editor.candidates["lognormal"].setChecked(True)
        editor.input.setChecked(True)
        editor.highlight.setChecked(True)
        assert editor.invalid_reason().startswith("Add at least one rule")
        row = editor.add_rule("fs", "range", 0.5, 1.0)
        assert editor.table.cellWidget(row, 3).isEnabled()
        values = editor.values()
        assert values["highlight"] == [{"variable": "fs", "operator": "range", "value": 0.5, "upper": 1.0}]
        assert values["candidates"] == ["lognormal"] and values["input_distribution"] and values["fit"]
        editor.table.cellWidget(row, 3).set_internal(0.2)
        assert "upper value cannot be less" in editor.invalid_reason()
        editor.table.cellWidget(row, 3).set_internal(2.0)
        assert editor.invalid_reason() == ""
        dialog.buttons.button(QDialogButtonBox.StandardButton.Ok).click()
        tab = window.views.active_chart()
        assert tab.kind == "histogram" and tab.result["input"]["kind"] and tab.result["highlight_count"] is not None


def test_the_scatter_cumulative_and_bench_dialogs():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        assert window.open_chart_dialog("cumulative") is None  # deterministic: nothing to choose (RF-12)
        dialog = window.open_chart_dialog("scatter")
        editor = dialog.editor
        assert editor.values()["x"] == "volume" and editor.values()["y"] == "fs" and editor.cap_box.isEnabled()
        editor.regression.setChecked(True)
        dialog.buttons.button(QDialogButtonBox.StandardButton.Ok).click()
        assert window.views.active_chart().result["regression"] is not None
        window.do_change_chart_data()
        assert window.chart_dialog.editor.regression.isChecked()  # «Change Chart Data…» with what it asked
        window.chart_dialog.close()
        from ogr_suprablock.gui.charts.dialogs import ChartEditor

        choices = {"toppling": {"variables": [{"key": "fs", "name": "Factor of Safety", "unit": "",
                                               "quantity": "safety_factor", "sampled": False, "input": False}],
                                "bench_charts": ["probability_of_failure", "probability_of_sliding", "normalized"]}}
        bench = ChartEditor("bench", choices, None)
        model = bench.chart.model()
        assert model.item(0).isEnabled() and not model.item(4).isEnabled()  # RF-15: the toppling has three
        assert "Not in the toppling" in model.item(4).toolTip()
        assert bench.values() == {"analysis": "toppling", "chart": "probability_of_failure",
                                  "zero_cell": False}  # R02-24


# ------------------------------------------------------------ T10: the sensitivity chart with the panel (RF-17)


def test_the_sensitivity_chart_has_the_panel_of_options():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        window.views.choose("wedge", 3)
        assert window.run_sensitivity({"analysis": "wedge", "block_id": 3, "intervals": 4,
                                       "rows": [{"variable": "joint.4.cohesion", "from": 0.0, "to": 10.0}]})
        tab = window.views.active_chart()
        assert tab.panel is not None and not tab.panel.isHidden()
        colour = tab.chart.axes.get_lines()[0].get_color()
        tab.panel.palette.setCurrentIndex(tab.panel.palette.findData("contrast"))
        assert tab.chart.axes.get_lines()[0].get_color() != colour  # rule 7
        tab.panel.swap.setChecked(True)
        assert tab.chart.axes.get_xlabel() == "Factor of Safety"
        tab.panel.legend.setChecked(False)
        assert tab.chart.axes.get_legend() is None
        window.do_copy_chart_data()  # its orders as before (spec 011, RF-14)
        assert QGuiApplication.clipboard().text().startswith("Percent of Range (%)")
        window.actions_by_key["chart_options"].trigger()
        assert tab.panel.isHidden()


def test_the_windows_go_with_all_they_own_before_the_cleanup_of_the_runner():
    """A chart tab has a toolbar that overflows, whose menu Qt owns with a bare pointer: the windows of a test are
    deleted with all they own when it ends, so the runner's cleanup, which deletes every top-level widget in any
    order, finds none of them (``_gui.delete_windows``; it crashed the process now and then)."""

    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        assert window.run_chart("histogram", {"analysis": "wedge", "variable": "volume", "bins": 4})
        tab = window.views.plots["chart:histogram:wedge"]
        tab.bar.setFixedWidth(60)  # the bar of the chart overflows, as in a narrow window
        qapp().processEvents()
        assert any(type(w).__name__ == "QMenu" and w.parent() is not None
                   and w.parent().objectName() == "qt_toolbar_ext_button" for w in qapp().topLevelWidgets())
    assert qapp().topLevelWidgets() == []
