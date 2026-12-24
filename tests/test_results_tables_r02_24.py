# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-24: the forces on the upper face of a toppling block, the export of everything, the dialog of the columns, the
stretches of a sensitivity curve, its legend inside the chart and the blocks not formed in the charts of the cells.

The forces are those of the tables the program of reference exports of the same two problems (rule 1); the blocks not
formed, those of its chart of tutorial 6.
"""

from __future__ import annotations

import csv
import math
import re
from dataclasses import replace
from functools import lru_cache

from ogr_suprablock.core.views.columns import COLUMNS, toppling_block_rows

ABOVE = ("above_toppling", "above_sliding", "above_flexural", "above_shearing", "above_force", "above_shear")

#: example 2 of Goodman and Bray (1976), the slope 25 m long: for each block from the toe, Pn,t; Pn,s; Pn; Qn in kN
GOODMAN_BRAY = ((0.0, 0.0, 0.0, 0.0), (-26644.28, 8293.11, 8293.11, 4150.41), (20732.79, 18078.94, 20732.79, 10376.02),
                (34665.18, 18748.59, 34665.18, 17348.69), (39481.38, 14215.2, 39481.38, 19759.03),
                (39094.56, 5688.64, 39094.56, 19565.44), (34714.55, -4745.7, 34714.55, 17373.4),
                (26840.95, -16190.47, 26840.95, 13432.94), (15718.35, -29828.82, 15718.35, 7866.48),
                (1669.18, -24157.84, 1669.18, 835.36), *((0.0, 0.0, 0.0, 0.0),) * 4)
#: problem 1a of block flexure toppling, the slope 100 m long: Pn,t; Pn,s; Pn,f; Pn,sh; Pn; Qn in kN (0 where the kind of
#: the block above has not that need)
FLEXURE_1A = ((0, 0, 51037.01, -155577.05, 51037.01, 32475.08), (377842.37, 475942.3, 0, 0, 475942.3, 222763.91),
              (0, 0, 479709.8, -97995.54, 479709.8, 249546.74), (548123.18, 594264.05, 0, 0, 594264.05, 319342.33),
              (0, 0, 544974.37, -103418.91, 544974.37, 325525.81), (606696.85, 630768.72, 0, 0, 630768.72, 384155.42),
              (0, 0, 528421.86, -199383.38, 528421.86, 369739.54), (540582.55, 549698.24, 0, 0, 549698.24, 403320.16),
              (0, 0, 394294.21, -372310.85, 394294.21, 368304.93), (264062.85, 362419.08, 0, 0, 362419.08, 373102.09),
              (0, 0, 164331.35, -483866.65, 164331.35, 267504.32), (90420.14, 170077.51, 0, 0, 170077.51, 241044.7),
              (0, 0, 32109.6, -516891.32, 32109.6, 158788.35), (-8786.6, 77848.1, 0, 0, 77848.1, 147855.68),
              (0, 0, 0, 0, 0, 88940.73), (0, 0, 0, 0, 0, 60250.17), (0, 0, 0, 0, 0, 31559.61), (0, 0, 0, 0, 0, 2869.06),
              (0, 0, 0, 0, 0, 0))
#: tutorial 6, wedge: the first point of its chart of occurrence, at a backbreak of 0, 500 samples of 6 pairs of joints. Its
#: points are 7/19 m apart, and that one has the blocks not formed and those with a backbreak under 7/19 m: at 45° the
#: rest, 0.054, are fewer than those that fail, 0.056
FIRST_POINT = {45: 0.945667, 50: 0.743, 55: 0.675, 60: 0.503, 65: 0.495, 70: 0.485, 75: 0.472, 80: 0.458, 85: 0.444,
              90: 0.431}


def _columns(blocks, keys):
    read = {c.key: c.read for c in COLUMNS["toppling_blocks"]}
    return [[read[k](row, {}) for k in keys] for row in toppling_block_rows(blocks)]


def _call(name, workspace, pid, **arguments):
    from ogr_suprablock.api.ops import call

    return call(workspace, name, project_id=pid, **arguments)


def _workspace(slope, joints, compute=True, **settings):
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project.document import Document
    from ogr_suprablock.core.project.model import default_project

    project = default_project("metric_kpa").with_section("slope", slope).with_section("joints", joints)
    if settings:
        project = project.with_section("settings", replace(project.section("settings"), **settings))
    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(project))
    if compute:
        _call("compute", workspace, pid)
    return workspace, pid


# ------------------------------------------------------------ RF-1: the forces on the upper face


def test_the_forces_from_above_are_those_of_the_program_of_reference_block_toppling():
    from ogr_suprablock.core.toppling.geometry import GOODMAN_BRAY as GENERATION
    from ogr_suprablock.core.toppling.analysis import toppling_results
    from test_toppling_modes_r02_06 import CASES

    _name, slope, joints, options = next(c for c in CASES if c[0] == "Goodman and Bray 2")
    slope = replace(slope, material=replace(slope.material, unit_weight=26.0))
    blocks = toppling_results(slope, joints, replace(options, generation=GENERATION))["orientations"][0]["blocks"]
    assert len(blocks) == len(GOODMAN_BRAY)
    found = _columns(blocks, ("above_toppling", "above_sliding", "above_force", "above_shear"))
    for i, (got, expected) in enumerate(zip(found, GOODMAN_BRAY)):
        for value, wanted in zip(got, expected):
            assert abs(25.0 * value - wanted) <= 0.1, (i + 1, 25.0 * value, wanted)
    assert all(row == [None, None] for row in _columns(blocks, ("above_flexural", "above_shearing")))


def test_the_forces_from_above_are_those_of_the_program_of_reference_block_flexure():
    from ogr_suprablock.core.toppling.analysis import toppling_results
    from test_flexure_reference import PROBLEMS, _at, _problem

    with _at(PROBLEMS["1a"][-1]):
        blocks = toppling_results(*_problem("1a"))["orientations"][0]["blocks"]
    assert len(blocks) == len(FLEXURE_1A)
    for i, (got, expected) in enumerate(zip(_columns(blocks, ABOVE), FLEXURE_1A)):
        for value, wanted in zip(got, expected):
            assert abs(100.0 * (value or 0.0) - wanted) <= 0.1, (i + 1, got, expected)
        if i + 1 < len(blocks):  # empty, not 0, where the kind of the block above has not that need
            assert (got[0] is None) is (blocks[i + 1]["column"] == "flexural"), i + 1


def test_a_block_that_nothing_leans_on_takes_no_force():
    """The one above a toe or a lone block is not of its group: its numbers are not copied from the next row."""

    block = {"type": "group", "column": None, "normal_force": 5.0, "joint_shear": 2.0, "toppling_force": 5.0,
             "sliding_force": 1.0, "flexural_force": None, "shearing_force": None}
    blocks = [{**block, "type": "toe"}, block, {**block, "type": "toe"}, {**block, "type": "individual"}]
    found = _columns(blocks, ("above_force", "above_shear", "above_toppling"))
    assert found == [[5.0, 2.0, 5.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]


def test_the_table_and_its_file_say_the_face_of_each_force_in_both_languages():
    from _gui import folder

    from ogr_suprablock.gui.report.translate import report_translator
    from test_toppling_modes_r02_06 import CASES

    _name, slope, joints, _options = next(c for c in CASES if c[0] == "Goodman and Bray 2")
    workspace, pid = _workspace(slope, joints)
    table = _call("toppling_blocks", workspace, pid)
    notes = {c["key"]: c["note"] for c in table["columns"]}
    assert notes["normal_force"].startswith("Pn-1:") and notes["above_force"].startswith("Pn:")
    assert notes["joint_shear"].startswith("Qn-1:") and notes["above_shear"].startswith("Qn:")
    assert "(Pn)" in notes["thrust_height"]
    spanish = _call("toppling_blocks", workspace, pid, translate=report_translator("es"))
    headers = {c["key"]: c["header"] for c in spanish["columns"]}
    assert headers["above_force"] == "Fuerza del bloque de encima (kN/m)"
    assert headers["above_toppling"] == "Fuerza de encima (vuelco) (kN/m)"
    with folder() as where:
        _call("toppling_blocks_export", workspace, pid, path=str(where / "blocks.csv"))
        header = (where / "blocks.csv").read_text(encoding="utf-8-sig").splitlines()[0]
    assert "Force from the Block Above (kN/m)" in header and "Shear on the Joint Above (kN/m)" in header


# ------------------------------------------------------------ RF-2, RF-2b, RF-5: the export and the dialog


def _tutorial_1(window):
    from test_views_window import _tutorial_1 as put

    put(window)


def test_export_all_rows_and_columns_writes_them_and_leaves_the_table_as_it_was():
    from _gui import answers, folder, program

    with program() as app, folder() as where:
        window = app.new_project()
        _tutorial_1(window)
        window.views.table.filters.boxes["fs"][1].setText("0.9")
        window.views.table.filters.apply()
        before = window.document.project.section("views")
        steps = window.document.history.undo_name()
        with answers(table_file=lambda w, name: str(where / "every.csv")):
            window.actions_by_key["export_all_columns"].trigger()
        with open(where / "every.csv", encoding="utf-8-sig", newline="") as found:
            rows = list(csv.reader(found))
        assert len(rows) == 4 and len(before.columns["wedge"]) < len(COLUMNS["wedge"])
        assert len(rows[0]) >= len(COLUMNS["wedge"]) and len(set(rows[0])) == len(rows[0])  # each once
        assert window.document.project.section("views") == before and window.document.history.undo_name() == steps


def test_show_all_marks_the_columns_of_the_list_and_with_a_search_those_found():
    from _gui import qapp

    from ogr_suprablock.core.views.columns import ANALYSES, default_columns
    from ogr_suprablock.gui.views.columns_dialog import ColumnsEditor

    qapp()
    before = {a: list(default_columns(a)) for a in ANALYSES}
    editor = ColumnsEditor(before)
    told = []
    editor.changed.connect(lambda: told.append(1))
    editor.search.setText("water")
    editor.show_all.click()
    names = {c.key: c.title for c in COLUMNS["wedge"]}
    got = editor.values()["wedge"]
    assert {k for k, title in names.items() if "water" in title.lower()} <= set(got)
    assert all("water" in names[k].lower() for k in set(got) - set(before["wedge"])) and len(told) == 1
    editor.search.clear()
    editor.show_all.click()
    assert set(editor.values()["wedge"]) == set(names)
    assert editor.values()["planar"] == before["planar"]


def test_the_dialog_shows_twelve_columns_fits_in_768_px_and_says_they_are_saved():
    from _gui import program
    from PySide6.QtWidgets import QApplication

    with program() as app:
        window = app.new_project()
        window.do_table_columns()
        dialog = window.views_dialog
        QApplication.processEvents()
        editor = dialog.editor
        assert editor.list.viewport().height() >= 12 * editor.list.sizeHintForRow(0)
        assert dialog.height() <= 768 - 80  # the title bar and the taskbar
        assert "saved with the project" in editor.note.text() and "modified" in editor.note.text()
        # what the note says (RF-5): applying them modifies the project, and Undo brings them back
        columns = list(window.document.project.section("views").columns["wedge"])
        editor.show_all.click()
        assert dialog.apply()
        assert len(window.document.project.section("views").columns["wedge"]) == len(COLUMNS["wedge"])
        assert window.document.modified
        window.actions_by_key["undo"].trigger()
        assert list(window.document.project.section("views").columns["wedge"]) == columns


# ------------------------------------------------------------ RF-3: the stretches at the design factor of safety


def test_consecutive_points_at_the_design_factor_are_a_stretch():
    from ogr_suprablock.core.sensitivity.sweep import crossings, stretches

    e = 2e-16
    xs = [0.0, 1.0, 2.0, 3.0, 4.0]
    assert stretches(xs, [1 + e, 1 - e, 1.0, 1 - e, 1 + e], 1.0) == [[0.0, 4.0]]  # the last figure is no crossing
    assert stretches(xs, [0.8, 1.2, 1.0, 1.0, 0.9], 1.0) == [[0.5, 0.5], [2.0, 3.0]]
    assert stretches(xs, [1.0, 1.0, None, 1.0, 1.0], 1.0) == [[0.0, 1.0], [3.0, 4.0]]  # a gap cuts it
    assert stretches(xs, [0.9, 1.0, 1.1, 1.2, 1.3], 1.0) == [[1.0, 1.0]]
    assert stretches(xs, [0.9, 0.99999, 1.0001, 1.2, 1.3], 1.0)[0][0] not in xs  # near is not at
    assert crossings(xs, [1 + e, 1 - e, 1.0, 1 - e, 1 + e], 1.0) == [0.0, 4.0]


def _flat():
    """A planar slope 60 m high whose joint dips its angle of friction (35°, no cohesion): the factor of safety is 1
    whatever the dip of the face (tan φ / tan ψ)."""

    from ogr_suprablock.core.slope.model import Material, Slope, SlopeFace, UpperFace
    from test_toppling_analysis import prop, toppling_joints

    slope = Slope(face=SlopeFace(50.0, 180.0, 60.0, False, True, 60.0), upper_face=UpperFace(10.0, 180.0, True, 7.5),
                  material=Material(26.0))
    return _workspace(slope, toppling_joints(((35.0, 180.0),), 10.0, prop("p1", 0.0, 35.0)))


def _sweep(workspace, pid, start, stop):
    return _call("sensitivity_run", workspace, pid, analysis="planar", intervals=100,
                 variables=[{"variable": "slope.face.dip", "from": start, "to": stop}])


def test_a_curve_along_the_design_factor_is_one_stretch():
    workspace, pid = _flat()
    [curve] = _sweep(workspace, pid, 45.0, 55.0)["curves"]
    assert all(abs(fs - 1.0) <= 1e-12 for fs in curve["fs"])
    assert curve["stretches"] == [[45.0, 55.0]] and curve["crossings"] == [45.0, 55.0]


def test_the_legend_and_the_chart_say_the_stretch_from_the_lowest_value_to_the_highest():
    from _gui import program

    with program() as app:
        window = app.new_project()
        workspace, pid = _flat()
        for start, stop in ((45.0, 55.0), (55.0, 45.0)):
            result = _sweep(workspace, pid, start, stop)
            data = window.views.chart_data(result)
            assert data.curves[0].stretches == [(45.0, 55.0)] and data.curves[0].crossings == []
            chart = _chart(data, 800)
            assert chart.legend_texts[0].endswith("; FS = 1 from 45 ° to 55 °"), chart.legend_texts
            ends = [line for line in chart.axes.get_lines() if line.get_markersize() == 9]
            assert len(ends) == 1 and sorted(ends[0].get_xdata()) == [45.0, 55.0]  # its two ends, not a circle each


# ------------------------------------------------------------ RF-3b: the legend inside the chart


def _resize(canvas, width, height=420):
    """The canvas at that size: a widget not shown is told so only when it is shown."""

    from PySide6.QtCore import QSize
    from PySide6.QtGui import QResizeEvent
    from PySide6.QtWidgets import QApplication

    before = canvas.size()
    canvas.resize(width, height)
    QApplication.sendEvent(canvas, QResizeEvent(QSize(width, height), before))
    assert canvas.get_width_height()[0] == width


def _chart(data, width):
    from _gui import qapp

    from ogr_suprablock.gui.sensitivity.chart import SensitivityChart

    qapp()
    chart = SensitivityChart()
    _resize(chart.canvas, width)
    chart.set_data(data)
    return chart


def _inside(chart) -> bool:
    chart.canvas.draw()
    box = chart.axes.get_legend().get_window_extent()
    axes = chart.axes.bbox
    return box.x0 >= axes.x0 - 1.0 and box.x1 <= axes.x1 + 1.0


def test_the_legend_fits_in_the_chart_at_any_width_and_when_it_changes():
    from ogr_suprablock.gui.sensitivity.chart import ChartData, Curve

    crossings = [45.3 + 0.37 * i for i in range(12)]
    curve = Curve("Slope face dip", "°", [45.0, 50.0, 55.0], [1.0, 1.1, 0.9], ["ok"] * 3, crossings, 45.0, 55.0)
    data = ChartData("Factor of Safety vs. Slope face dip", "Block 1", [curve], 1.0)
    whole = None
    for width in (380, 640, 1200):
        chart = _chart(data, width)
        assert _inside(chart), width
        assert "\n" not in chart.legend_texts[0]  # the entry itself is whole
        shown = chart.axes.get_legend().get_texts()[0].get_text()
        assert shown.replace("\n", " ") == chart.legend_texts[0]  # nothing is lost
        whole = chart
    lines = shown.count("\n")
    _resize(whole.canvas, 420)
    assert _inside(whole)
    assert whole.axes.get_legend().get_texts()[0].get_text().count("\n") > lines


def test_a_line_ends_between_data_before_values_and_before_words():
    from ogr_suprablock.gui.charts.wrapping import wrapped

    assert wrapped("one two; three, four five", 15, len) == "one two;\nthree,\nfour five"
    assert wrapped("one two", 80, len) == "one two"
    assert wrapped("unbreakable word", 4, len) == "unbreakable\nword"  # whole: nothing is hidden
    assert wrapped("a b\nc d", 3, len) == "a b\nc d"


# ------------------------------------------------------------ RF-4: the blocks generated without a valid block


@lru_cache(maxsize=1)
def _tutorial_6():
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project.document import Document
    from test_bench_validation import _tutorial_6 as model

    workspace = Workspace(auto_compute=False)
    project = model(1000)
    bench = project.section("bench")
    # the cells of the chart of reference: 7/19 m
    project = project.with_section("bench", replace(bench, design=replace(bench.design, cells=19)))
    pid = workspace.add(Document(project))
    _call("compute", workspace, pid)
    return workspace, pid


def test_the_blocks_not_formed_and_the_first_cell_are_the_first_point_of_the_chart_of_reference():
    """Tutorial 6, wedge: 1000 samples of 6 pairs against its 500, within 3 combined standard errors at each angle."""

    workspace, pid = _tutorial_6()
    found = _call("chart_bench", workspace, pid, analysis="wedge", chart="cumulative", zero_cell=True)
    curves = {round(float(c["label"].rstrip("°"))): c for c in found["curves"]}
    assert set(curves) == set(FIRST_POINT)
    for angle, expected in FIRST_POINT.items():
        curve = curves[angle]
        tolerance = 3.0 * math.sqrt(expected * (1.0 - expected) * (1.0 / 3000.0 + 1.0 / 6000.0))
        assert curve["x"][0] == 0.0 and abs(curve["y"][1] - expected) <= tolerance, (angle, curve["y"][:2], expected)


def test_the_note_says_them_at_each_angle_in_both_languages():
    from ogr_suprablock.gui.report.translate import report_translator

    workspace, pid = _tutorial_6()
    rows = _call("bench_table", workspace, pid, analysis="wedge")["values"]
    for chart in ("occurrence", "cumulative"):
        [note] = [n for n in _call("chart_bench", workspace, pid, analysis="wedge", chart=chart)["notes"]
                  if n.startswith("Blocks generated without a valid block: ")]
        said = re.findall(r"(\d+)°: (\d+) of (\d+) \(([\d.]+) %\)", note)
        assert [(float(a), int(n), int(g)) for a, n, g, _p in said] == [(r[0], r[2] - r[3], r[2]) for r in rows]
        assert all(abs(float(p) - 100.0 * int(n) / int(g)) <= 0.05 + 1e-9 for _a, n, g, p in said)
    spanish = _call("chart_bench", workspace, pid, analysis="wedge", chart="occurrence", translate=report_translator("es"))
    assert any(n.startswith("Bloques generados sin bloque válido: 45°: ") for n in spanish["notes"])
    other = _call("chart_bench", workspace, pid, analysis="wedge", chart="failure")
    assert not any("without a valid block" in n for n in other["notes"])


def test_the_point_at_zero_is_an_option_that_reaches_the_table_and_the_cumulative_ends_at_one():
    from ogr_suprablock.api.workspace import ApiError

    workspace, pid = _tutorial_6()
    for chart in ("occurrence", "cumulative"):
        plain = _call("chart_bench", workspace, pid, analysis="wedge", chart=chart)
        asked = _call("chart_bench", workspace, pid, analysis="wedge", chart=chart, zero_cell=True)
        assert plain["request"]["zero_cell"] is False and asked["request"]["zero_cell"] is True
        for before, after in zip(plain["curves"], asked["curves"]):
            assert after["x"] == [0.0, *before["x"]] and len(after["hollow"]) == len(after["x"])
            share = after["y"][0]
            if chart == "cumulative":
                assert abs(after["y"][-1] - 1.0) <= 1e-12
                assert all(abs(b - a - share) <= 1e-12 for a, b in zip(before["y"], after["y"][1:]))
            else:
                assert after["y"][1:] == before["y"] and abs(sum(after["y"]) - 1.0) <= 1e-12
        table = _call("chart_table", workspace, pid, chart=asked)
        rows = _call("chart_table", workspace, pid, chart=plain)
        assert len(table["values"]) > len(rows["values"])
    try:
        _call("chart_bench", workspace, pid, analysis="wedge", chart="failure", zero_cell=True)
        raise AssertionError("no error")
    except ApiError as error:
        assert "occurrence" in str(error)


def test_the_dialog_offers_it_only_where_it_applies():
    from _gui import qapp

    from ogr_suprablock.gui.charts.dialogs import ChartEditor
    from test_charts_view_r01_13 import _CHOICES

    qapp()
    editor = ChartEditor("bench", _CHOICES, None)
    assert not editor.zero_cell.isEnabled() and editor.zero_cell.toolTip().startswith("Only in the charts of occurrence")
    editor.chart.setCurrentIndex(editor.chart.findData("cumulative"))
    assert editor.zero_cell.isEnabled() and editor.zero_cell.toolTip() == ""
    editor.zero_cell.setChecked(True)
    assert editor.values() == {"analysis": "wedge", "chart": "cumulative", "zero_cell": True}
    again = ChartEditor("bench", _CHOICES, None, initial=editor.values())  # «Change Chart Data…»
    assert again.zero_cell.isChecked()
    again.chart.setCurrentIndex(again.chart.findData("failure"))
    assert again.values()["zero_cell"] is False


def test_the_note_is_above_the_edge_and_below_the_axis():
    """Ten angles do not fit in a line: the axes leave the room the lines take."""

    from _gui import qapp

    from ogr_suprablock.gui.charts.figure import ChartFigure

    qapp()
    workspace, pid = _tutorial_6()
    figure = ChartFigure()
    _resize(figure.canvas, 640)
    figure.set_chart(_call("chart_bench", workspace, pid, analysis="wedge", chart="occurrence"))
    for width in (640, 900):
        _resize(figure.canvas, width)
        figure.canvas.draw()
        note = figure._footer.get_window_extent()
        label = figure.axes.xaxis.label.get_window_extent()
        assert note.x0 >= 0.0 and note.x1 <= figure.figure.bbox.width and note.y0 >= 0.0
        assert note.y1 <= label.y0, (width, note, label)
