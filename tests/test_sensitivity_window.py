# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 011 in the window, off screen: the chart (RF-8 to RF-11), the dialog (RF-3, RF-6, RF-15) and the orders, the tab
and the background task (RF-1, RF-12 to RF-14)."""

from __future__ import annotations

import math
import shutil
import tempfile
from pathlib import Path

from _gui import answers, program, qapp, theme_put_back
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialogButtonBox

from ogr_ui import themes
from ogr_ui.testing import commands, menus

from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

COHESION = {"variable": "joint.4.cohesion", "from": 0.0, "to": 10.0}


def _tutorial_1(window):
    document = window.document
    document.edit("Tutorial 1", document.project.with_section("slope", TUTORIAL_1).with_section("joints",
                                                                                              TUTORIAL_1_JOINTS))
    window.changed()


def _wedge_3_4(window):
    """The wedge of joints 3 and 4 in view (tutorial 5, decision 2)."""

    window.views.choose("wedge", 3)
    return window.views.viewed_row("wedge")


def _run(window, rows, intervals=10):
    _wedge_3_4(window)
    return window.run_sensitivity({"analysis": "wedge", "block_id": 3, "intervals": intervals, "rows": rows})


# ------------------------------------------------------------ T8: the chart (RF-8 to RF-11)


def _data(curves, design=1.0):
    from ogr_suprablock.gui.sensitivity.chart import ChartData

    return ChartData("Factor of Safety vs. X (Wedge)", "Block 3: joints 3 and 4", curves, design)


def _curve(label="Joint 4 (45/052) · cohesion", unit="kPa", values=(0.0, 5.0, 10.0), fs=(0.7, 0.9, 1.1),
           states=("ok", "ok", "ok"), crossings=()):
    from ogr_suprablock.gui.sensitivity.chart import Curve

    return Curve(label, unit, list(values), list(fs), list(states), list(crossings), values[0], values[-1])


def test_one_curve_is_drawn_against_its_unit_with_the_design_line_and_its_crossing():
    qapp()
    from ogr_suprablock.gui.sensitivity.chart import SensitivityChart

    chart = SensitivityChart()
    chart.resize(800, 600)
    chart.set_data(_data([_curve(crossings=[7.5])]))
    assert chart.x_label() == "Joint 4 (45/052) · cohesion (kPa)"
    assert chart.legend_texts == ["Joint 4 (45/052) · cohesion; FS = 1 at 7.5 kPa"]
    lines = chart.axes.get_lines()
    assert list(lines[0].get_xdata()) == [0.0, 5.0, 10.0] and list(lines[0].get_ydata()) == [0.7, 0.9, 1.1]
    assert lines[0].get_marker() == "o"
    crossing, design = lines[1], lines[2]
    assert list(crossing.get_xdata()) == [7.5] and list(crossing.get_ydata()) == [1.0]
    assert list(design.get_ydata()) == [1.0, 1.0] and design.get_linestyle() == "--"
    assert design.get_label() == "Design FS = 1"
    assert "Block 3" in chart.axes.get_title()
    tip = chart.tip_at(5.0, 0.9)
    assert tip == "Joint 4 (45/052) · cohesion = 5 kPa · FS 0.9"
    assert chart.tip_at(2.5, 1.5) == ""  # far from every point
    image = chart.image()
    assert not image.isNull() and image.width() > 100


def test_several_curves_are_in_percent_of_their_range_with_their_own_marker():
    qapp()
    from ogr_suprablock.gui.sensitivity.chart import SensitivityChart

    chart = SensitivityChart()
    chart.set_data(_data([_curve(), _curve("Slope face dip", "°", (80.0, 67.5, 55.0), (0.69, 1.0, 1.38))]))
    assert chart.x_label() == "Percent of Range (%)"
    first, second = chart.axes.get_lines()[:2]
    assert list(second.get_xdata()) == [0.0, 50.0, 100.0]  # «from» is 0 %, whatever its sense
    assert first.get_marker() != second.get_marker() and first.get_color() != second.get_color()  # B4
    assert chart.legend_texts[1].startswith("Slope face dip (°)")


def test_a_gap_cuts_the_curve_and_a_stable_point_is_out_of_the_scale():
    """RF-10, RF-11: no line across a point without block; a stable one is a triangle on the top edge."""

    qapp()
    from ogr_suprablock.gui.sensitivity.chart import SensitivityChart

    chart = SensitivityChart()
    curve = _curve(values=(0.0, 1.0, 2.0, 3.0, 4.0), fs=(1.0, None, 1.2, None, 1.3),
                   states=("ok", "none", "ok", "stable", "ok"))
    chart.set_data(_data([curve]))
    line = chart.axes.get_lines()[0]
    ys = list(line.get_ydata())
    assert math.isnan(ys[1]) and math.isnan(ys[3]) and ys[2] == 1.2
    stable = chart.axes.get_lines()[1]
    assert list(stable.get_xdata()) == [3.0] and stable.get_marker() == "^"
    assert stable.get_transform() != chart.axes.transData  # on the edge of the axes, not at a number
    assert chart.legend_texts == ["Joint 4 (45/052) · cohesion; points without block: 1; stable points (∞): 1"]


def test_the_chart_takes_the_colours_of_the_theme():
    qapp()
    from ogr_suprablock.gui.sensitivity.chart import SensitivityChart

    chart = SensitivityChart()
    chart.set_data(_data([_curve()]))
    light = chart.figure.get_facecolor()
    with theme_put_back():
        themes.apply_theme(qapp(), "dark")
        chart.redraw()
        assert chart.figure.get_facecolor() != light


# ------------------------------------------------------------ T9: the dialog (RF-3, RF-6, RF-15)


def test_the_dialog_offers_the_failures_the_block_and_the_variables_with_their_proposal():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        _wedge_3_4(window)
        dialog = window.open_sensitivity_dialog("wedge")
        editor = dialog.editor
        assert [editor.failure.itemData(i) for i in range(editor.failure.count())] == ["wedge", "planar", "toppling"]
        assert editor.block.text() == "Block 3: joints 3 and 4"
        assert editor.intervals.value() == 100 and editor.intervals.minimum() == 1 and editor.intervals.maximum() == 1000
        # B8: a number box selects on entering. The focus is given for real, once the dialog is active: a focus event
        # sent by hand raced the activation of the dialog, whose focus went to its first box and took the selection
        dialog.activateWindow()
        assert QTest.qWaitForWindowActive(dialog)
        editor.intervals.setFocus(Qt.FocusReason.MouseFocusReason)  # Tab selects in Qt by itself
        QTest.qWait(20)
        assert editor.intervals.lineEdit().selectedText() == "100"
        assert editor.values()["rows"] == [{"variable": "slope.face.dip", "from": 60.0, "to": 80.0}]
        combo = editor.table.cellWidget(0, 0)
        combo.setCurrentIndex(combo.findData("joint.4.cohesion"))
        assert editor.values()["rows"] == [COHESION] and editor.values()["block_id"] == 3
        assert combo.currentText() == "Joint 4 (45/052) · cohesion (kPa)"
        assert editor.table.cellWidget(0, 3).text() == "0.00 kPa"
        assert editor.invalid_reason() == ""
        editor.table.cellWidget(0, 2).setValue(0.0)  # «to» = «from»
        assert "must be different" in editor.invalid_reason()
        assert not dialog.buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled()
        editor.delete_row()
        assert editor.table.rowCount() == 0 and editor.invalid_reason() == "Add at least one variable"
        editor.failure.setCurrentIndex(editor.failure.findData("toppling"))
        assert editor.analysis == "toppling" and editor.table.rowCount() == 1
        dialog.close()


def test_the_dialog_shows_the_units_of_the_project_and_brings_back_the_last_rows():
    with program() as app:
        window = app.new_project()
        window.apply_settings({"units": "metric_mpa"})
        _tutorial_1(window)
        assert _run(window, [COHESION, {"variable": "slope.face.dip", "from": 65.0, "to": 75.0}], 4)
        dialog = window.open_sensitivity_dialog("wedge")
        editor = dialog.editor
        assert editor.intervals.value() == 4 and editor.table.rowCount() == 2
        box = editor.table.cellWidget(0, 2)
        assert abs(box.value() - 0.01) < 1e-12 and box.suffix().strip() == "MPa"  # 10 kPa in MPa
        assert editor.values()["rows"][0] == COHESION
        dialog.close()


# ------------------------------------------------------------ T10: the orders, the tab, the task (RF-1, RF-8, RF-12–RF-14)


def test_every_order_is_in_a_menu_says_why_when_off_and_the_search_finds_it():
    with program() as app:
        window = app.new_project()
        assert menus.unreachable(window, window.actions_by_key) == []
        assert menus.silent_disabled(window, window.actions_by_key) == []
        assert "Sensitivity Analysis…" in commands.names(commands.find(window, "sensitiv"))
        assert "Copy Chart Data" in commands.names(commands.find(window, "chart"))
        analysis = [a.data() for a in window.menus["analysis"].actions() if a.data()]
        # spec 013 adds its two; spec 015 the scaling after the sensitivity and the mode filter at the end; review R01-35
        # the critical tension crack after the sensitivity
        assert analysis[-6:] == ["sensitivity", "critical_crack", "scale_block", "persistence_analysis", "bench_design",
                                 "mode_filter"]
        assert window.actions_by_key["sensitivity"].isEnabled()  # the default project, computed, has its block
        for key in ("change_chart_data", "copy_chart_data", "copy_chart_image", "export_chart_data", "zoom_chart",
                    "close_chart"):
            assert not window.actions_by_key[key].isEnabled()
            assert window.actions_by_key[key].statusTip() == "Only in the tab of a chart"
        app.set_auto_compute(False)
        _tutorial_1(window)
        action = window.actions_by_key["sensitivity"]
        assert not action.isEnabled() and "Compute first" in action.statusTip()


def test_the_sweep_opens_its_tab_and_changes_neither_the_model_nor_its_results():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        document = window.document
        results = dict(document.results)
        assert _run(window, [COHESION], 100)
        views = window.views
        assert views.area.active_key() == "sensitivity:wedge"
        assert views.area.windows["sensitivity:wedge"].windowTitle() == "Sensitivity (wedge)"
        tab = views.active_chart()
        assert tab.chart.data.title == "Factor of Safety vs. Joint 4 (45/052) · cohesion (Wedge)"
        assert tab.chart.data.subtitle == "Block 3: joints 3 and 4" and not tab.chart.data.stale
        curve = tab.chart.data.curves[0]
        assert abs(curve.fs[0] - 0.700207538209709) < 1e-9 and abs(curve.fs[-1] - 1.10646717590659) < 1e-9
        assert not document.out_of_date() and document.results == results  # RF-13
        assert document.history.undo_name() == "Sensitivity analysis"  # RF-15
        assert all(window.actions_by_key[k].isEnabled() for k in ("copy_chart_data", "close_chart"))
        # a second one of the same failure takes the place of the first
        assert _run(window, [{"variable": "slope.face.dip", "from": 60.0, "to": 80.0}], 4)
        assert [k for k in views.area.keys() if k.startswith("sensitivity")] == ["sensitivity:wedge"]
        assert views.active_chart().chart.data.curves[0].label == "Slope face dip"


def test_the_orders_of_the_chart():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        assert _run(window, [COHESION], 2)
        window.do_copy_chart_data()
        text = QGuiApplication.clipboard().text().splitlines()
        assert text[0] == "Percent of Range (%)\tJoint 4 (45/052) · cohesion (kPa)\tFactor of Safety: Joint 4 (45/052) · " \
            "cohesion"
        assert len(text) == 4 and text[1].split("\t")[-1] == "0.700"
        window.do_copy_chart_image()
        assert not QGuiApplication.clipboard().image().isNull()
        window.do_copy_view()  # «Copy to Clipboard» of the menu «View» copies the chart in view too
        assert not QGuiApplication.clipboard().image().isNull()
        window.do_zoom_chart()
        folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-sensitivity-"))
        try:
            path = str(folder / "chart.csv")
            with answers(table_file=lambda _window, _name: path):
                window.do_export_chart_data()
            assert Path(path).read_bytes().decode("utf-8-sig").startswith("Percent of Range (%),")
        finally:
            shutil.rmtree(folder, ignore_errors=True)
        window.do_change_chart_data()
        dialog = window.sensitivity_dialog
        assert dialog.editor.values()["rows"] == [COHESION] and dialog.editor.intervals.value() == 2
        dialog.close()
        window.do_close_chart()
        assert "sensitivity:wedge" not in window.views.area.keys() and window.views.state.charts == {}
        assert not window.actions_by_key["copy_chart_data"].isEnabled()


def test_a_chart_of_a_model_that_has_changed_says_it():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        assert _run(window, [COHESION], 2)
        app.set_auto_compute(False)
        document = window.document
        slope = document.project.section("slope")
        from dataclasses import replace

        document.edit("Heavier", document.project.with_section("slope", replace(slope, material=replace(
            slope.material, unit_weight=27.0))))
        window.changed()
        tab = window.views.charts["wedge"]
        assert tab.chart.data.stale and "out of date" in tab.chart.axes.get_title() and not tab.note.isHidden()


def test_the_chart_stays_open_in_the_new_language():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        assert _run(window, [COHESION], 2)
        app.change_language("es")
        qapp().processEvents()
        [new] = app.windows()
        assert new.views.area.windows["sensitivity:wedge"].windowTitle() == "Sensibilidad (cuña)"
        data = new.views.charts["wedge"].chart.data
        assert data.curves[0].label == "Junta 4 (45/052) · cohesión"
        assert data.title == "Factor de seguridad frente a Junta 4 (45/052) · cohesión (Cuña)"
        assert new.actions_by_key["sensitivity"].text() == "Análisis de sensibilidad…"


def test_a_cancelled_sweep_opens_no_chart_and_changes_nothing():
    """RF-12: the sweep runs in the task of ``ogr_ui.background`` with its progress; Cancel raises from that progress
    (as the thread of the task does) and nothing is published. Here the task runs inline, its Cancel pressed at the
    third point."""

    from ogr_ui.background import TaskCancelled

    from ogr_suprablock.gui import main_window

    seen = []

    def cancelled_at_the_third_point(_window, fn, _title=""):
        def progress(done, total):
            seen.append((done, total))
            if done >= 3:
                raise TaskCancelled()

        return fn(progress)

    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        steps = list(window.document.history.steps())
        before, main_window.run_task = main_window.run_task, cancelled_at_the_third_point
        try:
            assert not _run(window, [COHESION], 10)
        finally:
            main_window.run_task = before  # rule 5
        assert seen[:3] == [(1, 11), (2, 11), (3, 11)]
        assert window.views.charts == {} and "sensitivity:wedge" not in window.views.area.keys()
        assert window.document.history.steps() == steps
        assert "cancelled" in window.statusBar().currentMessage()


def test_the_decimals_of_the_charts_move_the_numbers_of_the_chart():
    """The decimals «Charts» of the display options (spec 010, RF-23) write the numbers of the chart (rule 7)."""

    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        assert _run(window, [COHESION], 10)
        chart = window.views.charts["wedge"].chart
        # 4 decimals by default; review R01-35, RF-3: the lowest point too (the straight line of tutorial 5 starts there)
        assert chart.legend_texts == ["Joint 4 (45/052) · cohesion; lowest FS 0.7002 at 0 kPa; FS = 1 at 7.3793 kPa"]
        window.run_views("display_options_set", display={"decimals": {"chart": 2}})
        assert chart.legend_texts == ["Joint 4 (45/052) · cohesion; lowest FS 0.7 at 0 kPa; FS = 1 at 7.38 kPa"]
        assert chart.tip_at(5.0, chart.data.curves[0].fs[5]).endswith("· FS 0.9")
