# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-20: a double click on a scatter plot, a histogram or a cumulative plot shows the block nearest to it (RF-1 to
RF-6).

The reference is the program of reference, whose tutorial does it on a scatter plot of the failure plane angle and the
factor of safety of the planar failure of tutorial 5: here the point of least factor is the block of «Show Minimum FS
Block». The clicks are those of the mouse on the canvas, not calls to the handler."""

from __future__ import annotations

from _gui import program, qapp
from _probabilistic import tutorial_5
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from ogr_suprablock.api.ops import call
from ogr_suprablock.gui.charts.options import ChartOptions
from ogr_suprablock.gui.views.controller import least

FAILURES = ("wedge", "planar", "toppling")


def _window(app, samples=12):
    window = app.new_project()
    window.document.edit("Tutorial 5", tutorial_5(samples=samples))
    window.changed()
    return window


def _double_click(figure, x, y, button=Qt.MouseButton.LeftButton):
    """A double click of the mouse on the data (``x``, ``y``) of the axes as they are drawn."""

    px, py = figure.axes.transData.transform((x, y))
    canvas = figure.canvas
    ratio = canvas.device_pixel_ratio
    where = QPoint(round(px / ratio), round((canvas.figure.bbox.height - py) / ratio))
    QTest.mouseDClick(canvas, button, Qt.KeyboardModifier.NoModifier, where)


def _figure(chart, options=None):
    from ogr_suprablock.gui.charts.figure import ChartFigure

    figure = ChartFigure()
    figure.resize(800, 600)
    figure.show()
    qapp().processEvents()
    figure.set_chart(chart, options)
    figure.found = []
    figure.picked.connect(figure.found.append)
    return figure


def _scatter(xs=(1.0, 2.0, 3.0, 40.0), ys=(0.8, 1.2, 1.6, 2.0), ids=(4, 5, 6, 7)):
    return {"kind": "scatter", "title": "S", "x_label": "X", "y_label": "Y", "x_places": 2, "y_places": 3, "places": 4,
            "x": list(xs), "y": list(ys), "ids": list(ids), "footer": [], "notes": [], "request": {}}


def _histogram():
    return {"kind": "histogram", "title": "H", "x_label": "X", "y_label": "Frequency", "x_places": 3, "places": 4,
            "edges": [0.5, 1.0, 1.5, 2.0], "heights": [2.0, 0.0, 2.0], "counts": [2, 0, 2],
            "values": [1.9, 0.5, 2.0, 0.9], "ids": [11, 12, 13, 14], "design_fs": None, "footer": [], "notes": [],
            "request": {}}


def _cumulative(**more):
    chart = {"kind": "cumulative", "title": "C", "x_label": "X", "y_label": "Cumulative Probability", "x_places": 3,
             "places": 4, "steps": True, "edges": [1.0, 1.0, 1.001, 3.0], "cumulative": [0.0, 0.25, 0.75, 1.0],
             "values": [3.0, 1.001, 1.0, 1.001], "ids": [21, 22, 23, 24], "design_fs": None, "footer": [],
             "notes": [], "request": {}}
    chart.update(more)
    return chart


# ------------------------------------------------------------ T1: the API (RF-6)


def test_rf6_each_value_of_the_api_has_the_id_of_its_block():
    with program() as app:
        window = _window(app)
        for analysis in FAILURES:
            rows = {r["id"]: r for r in window.views.kept_rows(analysis)}
            for operation in ("chart_histogram", "chart_cumulative"):
                chart = call(app.workspace, operation, project_id=window.project_id, analysis=analysis, variable="fs")
                finite = {i for i, r in rows.items() if r["fs"] is not None and r["fs"] != float("inf")}
                assert len(chart["ids"]) == len(chart["values"]) and set(chart["ids"]) <= set(rows)
                assert len(set(chart["ids"])) == len(chart["ids"]) and set(chart["ids"]) <= finite
                assert all(rows[i]["fs"] == v for i, v in zip(chart["ids"], chart["values"]))
        capped = call(app.workspace, "chart_histogram", project_id=window.project_id, analysis="wedge", variable="fs",
                      cap=0.8)
        rows = {r["id"]: r for r in window.views.kept_rows("wedge")}
        assert max(capped["values"]) == 0.8
        assert all(min(rows[i]["fs"], 0.8) == v for i, v in zip(capped["ids"], capped["values"]))
        window.run_views("quick_filter_apply", fs=[None, 0.9])
        kept = {r["id"] for r in window.views.kept_rows("wedge")}
        chart = call(app.workspace, "chart_histogram", project_id=window.project_id, analysis="wedge", variable="fs")
        assert kept and set(chart["ids"]) == kept and len(kept) < len(rows)


# ------------------------------------------------------------ T2: the figure (RF-1, RF-2, RF-4)


def test_rf1_a_double_click_gives_the_nearest_point_however_the_axes_are():
    qapp()
    for options in ({}, {"swap": True}, {"x_reverse": True}, {"y_reverse": True}, {"x_log": True, "y_log": True},
                    {"swap": True, "x_log": True, "y_reverse": True}):
        figure = _figure(_scatter(), ChartOptions(**options))
        for x, y, expected in ((1.0, 0.8, 4), (2.0, 1.2, 5), (3.0, 1.6, 6), (40.0, 2.0, 7)):
            _double_click(figure, *((y, x) if options.get("swap") else (x, y)))
            assert figure.found[-1] == expected, (options, expected, figure.found)
        assert len(figure.found) == 4
        figure.close()


def test_rf1_the_distance_is_that_of_the_screen_and_has_no_limit():
    qapp()
    # x = 12 is nearer to 3 than to 40 on a linear axis (21.5 is half way) and to 40 on a logarithmic one (√120 = 10.95)
    figure = _figure(_scatter(ys=(1.0, 1.0, 1.0, 1.0)))
    _double_click(figure, 12.0, 1.0)
    figure.set_options(ChartOptions(x_log=True))
    _double_click(figure, 12.0, 1.0)
    assert figure.found == [6, 7]
    _double_click(figure, 1.0, figure.axes.get_ylim()[1] * 0.999)  # far from every point: the nearest all the same
    assert figure.found[-1] == 4
    figure.close()


def test_rf1_only_what_is_in_view_and_only_the_left_button_inside_the_axes():
    qapp()
    figure = _figure(_scatter(), ChartOptions(x_min=0.0, x_max=10.0))
    _double_click(figure, 9.9, 2.0)
    assert figure.found == [6]  # 7, at 40, is out of view
    _double_click(figure, 2.0, 1.2, Qt.MouseButton.RightButton)
    QTest.mouseDClick(figure.canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(2, 2))
    QTest.mouseClick(figure.canvas, Qt.MouseButton.LeftButton)
    assert figure.found == [6]
    figure.set_options(ChartOptions(x_min=10.0, x_max=20.0))
    _double_click(figure, 15.0, 1.2)
    assert figure.found == [6, None]  # none in view: said by the window
    figure.close()


def test_rf2_a_histogram_takes_the_nearest_value_whatever_the_height():
    qapp()
    figure = _figure(_histogram())
    for x, y, expected in ((0.5, 0.1, 12), (0.8, 1.9, 14), (1.3, 1.0, 14), (1.6, 0.2, 11), (1.99, 1.5, 13)):
        _double_click(figure, x, y)
        assert figure.found[-1] == expected, (x, figure.found)
    figure.set_options(ChartOptions(swap=True))
    _double_click(figure, 1.0, 0.8)
    assert figure.found[-1] == 14
    figure.close()


def test_rf2_the_height_tells_the_values_of_a_steep_cumulative_plot():
    qapp()
    figure = _figure(_cumulative())
    for y, expected in ((0.25, 23), (0.75, 22)):  # 1.0 and 1.001 are in the same pixel; 22 before 24 (RF-4)
        _double_click(figure, 1.0, y)
        assert figure.found[-1] == expected, figure.found
    _double_click(figure, 3.0, 1.0)
    assert figure.found[-1] == 21
    bins = _figure(_cumulative(steps=False, edges=[1.0, 2.0, 3.0], cumulative=[0.0, 0.75, 1.0]))
    _double_click(bins, 3.0, 1.0)
    assert bins.found == [21]
    figure.close()
    bins.close()


def test_rf4_the_first_of_the_blocks_of_one_point():
    qapp()
    figure = _figure(_scatter(xs=(2.0, 1.0, 1.0, 3.0), ys=(1.0, 0.8 * (1 + 1e-12), 0.8, 2.0)))
    _double_click(figure, 1.0, 0.8)
    assert figure.found == [5]
    figure.close()


def test_a_chart_of_the_bench_has_no_block():
    qapp()
    figure = _figure({"kind": "bench", "title": "B", "x_label": "X", "y_label": "Y", "places": 4,
                      "curves": [{"label": "60°", "x": [1.0, 2.0], "y": [0.1, 0.3], "hollow": [False, False]}],
                      "footer": [], "notes": [], "request": {}})
    _double_click(figure, 1.0, 0.1)
    assert figure.found == []
    figure.close()


# ------------------------------------------------------------ T3: the window (RF-3, RF-5)


def _shown(window, analysis):
    """The block of the table, the state, the title of the details and the status bar, which must agree."""

    views = window.views
    row = views.table.view.currentIndex().row()
    assert views.area.active_key() == analysis and views.state.active == analysis
    assert views.table.model.row_id(row) == views.table.model.viewed == views.state.viewed[analysis]
    assert analysis not in views._stale_tabs  # its section and its details are those of the block
    assert views.tabs[analysis].details.isVisible() and views.tabs[analysis].details_toggle.isChecked()
    assert str(views.state.viewed[analysis]) in window.status_slot("viewing").text()
    return views.state.viewed[analysis]


def test_rf3_the_least_factor_of_tutorial_5_is_the_minimum_fs_block():
    with program() as app:
        window = _window(app, samples=200)
        window.show()
        views = window.views
        views.activate("planar")
        window.do_show_min_fs()
        minimum = views.state.viewed["planar"]
        other = next(r["id"] for r in views.kept_rows("planar") if r["id"] != minimum)
        views.choose("planar", other)
        views.activate("wedge")
        assert window.run_chart("scatter", {"analysis": "planar", "x": "plane_angle", "y": "fs"})
        qapp().processEvents()
        chart = views.active_chart().result
        least = min(range(len(chart["y"])), key=chart["y"].__getitem__)
        _double_click(views.active_chart().chart, chart["x"][least], chart["y"][least])
        assert _shown(window, "planar") == minimum
        assert "planar" in views.state.chosen  # as a row of the table: it stays after a calculation
        window.changed()
        assert views.state.viewed["planar"] == minimum


def test_rf3_the_block_shown_has_the_values_of_the_point_in_the_three_failures():
    with program() as app:
        window = _window(app)
        window.show()
        views = window.views
        for analysis in FAILURES:
            assert window.run_chart("scatter", {"analysis": analysis, "x": "slope_angle", "y": "fs",
                                                "full_range": True})
            qapp().processEvents()
            tab = views.active_chart()
            index = max(range(len(tab.result["y"])), key=tab.result["y"].__getitem__)
            _double_click(tab.chart, tab.result["x"][index], tab.result["y"][index])
            shown = _shown(window, analysis)
            assert views.viewed_row(analysis)["fs"] == tab.result["y"][index]
            assert shown == tab.result["ids"][index]


def test_rf3_from_the_mean_block_and_again_on_the_block_in_view():
    with program() as app:
        window = _window(app)
        window.show()
        views = window.views
        views.activate("wedge")
        window.do_show_mean_fs()
        assert "wedge" in views.mean_mode
        assert window.run_chart("histogram", {"analysis": "wedge", "variable": "fs"})
        qapp().processEvents()
        for _again in range(2):
            views.area.show_key("chart:histogram:wedge")
            tab = views.active_chart()
            lowest = min(tab.result["values"])
            _double_click(tab.chart, lowest, 0.5)
            _shown(window, "wedge")
            assert "wedge" not in views.mean_mode
            assert views.state.viewed["wedge"] == least(views.kept_rows("wedge"))["id"]  # two are equal but in 1e-16


def test_rf3_tiled_the_chart_stays_open_beside_the_block():
    with program() as app:
        window = _window(app)
        window.show()
        assert window.run_chart("cumulative", {"analysis": "wedge", "variable": "fs"})
        window.views.area.tile(True)
        qapp().processEvents()
        tab = window.views.active_chart()
        _double_click(tab.chart, tab.result["edges"][0], 0.0)
        assert _shown(window, "wedge") and tab.isVisible() and window.views.tabs["wedge"].isVisible()


def test_rf5_a_chart_out_of_date_shows_no_block_and_says_why():
    with program() as app:
        window = _window(app)
        window.show()
        assert window.run_chart("histogram", {"analysis": "wedge", "variable": "fs"})
        qapp().processEvents()
        app.set_auto_compute(False)
        window.document.edit("Other", tutorial_5(samples=8))
        window.changed()
        tab = window.views.active_chart()
        assert tab.stale
        before = window.views.state.viewed.get("wedge")
        _double_click(tab.chart, tab.result["values"][0], 0.5)
        assert window.views.area.active_key() == "chart:histogram:wedge"
        assert window.views.state.viewed.get("wedge") == before
        assert window.statusBar().currentMessage().startswith("The chart is out of date")


def test_none_in_view_is_said_and_a_chart_reopened_in_another_language_still_picks():
    with program() as app:
        window = _window(app)
        window.show()
        assert window.run_chart("histogram", {"analysis": "planar", "variable": "fs"})
        app.change_language("es")
        qapp().processEvents()
        [new] = app.windows()
        new.views.area.show_key("chart:histogram:planar")
        qapp().processEvents()
        tab = new.views.active_chart()
        top = max(tab.result["values"])
        tab.chart.set_options(ChartOptions(x_min=top + 1.0, x_max=top + 2.0))
        _double_click(tab.chart, top + 1.5, 0.5)
        assert new.statusBar().currentMessage() == "Ningún bloque de la gráfica está a la vista"
        tab.chart.set_options(ChartOptions())
        _double_click(tab.chart, top, 0.5)
        _shown(new, "planar")
        assert new.views.viewed_row("planar")["fs"] == top


# ------------------------------------------------------------ T4: where it is said (RF-6)


def test_rf6_the_help_of_the_orders_says_the_double_click():
    with program() as app:
        window = _window(app)
        for key in ("histogram", "scatter_plot", "cumulative_plot"):
            assert "double-click" in window.actions_by_key[key].statusTip(), key
