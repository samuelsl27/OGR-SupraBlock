# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-17: the bonded length of a grouted dowel as a percentage of the length of each bolt (RF-1), the place of a pattern
with a click in a 3D view (RF-2) and the data of a bolt with a double click on it (RF-3).

The numbers are external (rule 1): the equations of the help of the program of reference for a grouted bolt, F1 = B·La,
F2 = T, F3 = P + B·Lw, solved by hand with T 240 kN, P 100 kN and B 340 kN/m. With 40 %, a bolt of 10 m has 4 m of bond:
stripping until 100 + 340·(x − 6) = 240, tensile until 340·(10 − x) = 240; one of 15 m has 6 m: until
100 + 340·(x − 9) = 240 and 340·(15 − x) = 240.
"""

from __future__ import annotations

import json
from dataclasses import replace

import numpy as np

from _fakes import UNIT_KEYS, analyses
from _gui import program, qapp
from _shared import ROOT
from test_force_diagrams_r02_11 import _grouted, _project

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.support.diagram import BoltDrawing
from ogr_suprablock.core.support.model import (
    TREND_PLUNGE,
    BoltPattern,
    Support,
    bolt_variables,
    check_support,
)

T, P, B = 240.0, 100.0, 340.0
KINDS = (("wedge", "wedges"), ("planar", "blocks"), ("toppling", "orientations"))


def _percent(percent=40.0, bond=1.0):
    """The dowel in % (the length in m kept beside it must do nothing)."""

    return replace(_grouted(bond=bond), bonded_percent=percent)


def _patterns(first="b1", second="b1"):
    return tuple(BoltPattern(key, length, TREND_PLUNGE, 225.0, 15.0, horizontal_spacing=2.0, vertical_spacing=4.0,
                             vertical_offset=offset) for key, length, offset in ((first, 20.0, 0.0), (second, 15.0, 2.0)))


# ------------------------------------------------------------ RF-1, RF-1b: the numbers


def test_rf1_the_diagram_of_40_per_cent_is_that_of_4_m_at_10_m_and_of_6_m_at_15_m():
    drawing = BoltDrawing(_project(Support((_percent(),), _patterns())))
    for length, bond in ((10.0, 4.0), (15.0, 6.0)):
        assert abs(drawing.bonded("b1", length) - bond) < 1e-12
        ends = [piece.points[-1][0] for piece in drawing.pieces("b1", length)]
        for expected in (length - bond + (T - P) / B, length - T / B):
            assert min(abs(e - expected) for e in ends) < 1e-5, (length, expected, ends)


def test_rf1b_the_three_failures_take_the_percentage_of_each_length():
    """A property at 40 % with bolts of 20 and 15 m gives what two properties of 8 and 6 m give, and not what one of 8 m
    does."""

    def results(support):
        found = compute(_project(support))
        return {a: [row.get("fs") for row in found[a].data[rows]] for a, rows in KINDS}

    percent = results(Support((_percent(),), _patterns()))
    metres = results(Support((_grouted(bond=8.0), _grouted("b2", 6.0)), _patterns("b1", "b2")))
    other = results(Support((_grouted(bond=8.0),), _patterns()))
    for analysis, _rows in KINDS:
        assert percent[analysis], analysis
        for a, b in zip(percent[analysis], metres[analysis], strict=True):
            assert a == b or abs(a - b) < 1e-9, (analysis, a, b)
    assert percent["wedge"] != other["wedge"] or percent["planar"] != other["planar"]


def test_rf1_the_range_and_who_uses_it():
    for bad in (0.0, -1.0, 100.5, float("nan")):
        try:
            check_support(Support((_percent(bad),)))
        except FieldError as error:
            assert "bonded_percent" in error.said.fields["path"], error.said
        else:
            raise AssertionError(bad)
    check_support(Support((_percent(100.0),)))
    cable = replace(_percent(), kind="cable_bolt")  # bonded along its whole length: the percentage is of no use to it
    drawing = BoltDrawing(_project(Support((cable,), _patterns())))
    assert drawing.bonded("b1", 10.0) == 10.0


def test_rf1c_in_per_cent_it_is_no_variable_and_its_distribution_stays():
    metres = replace(_grouted(), distributions=(("bonded_length", _distribution()),))
    percent = replace(metres, bonded_percent=40.0)
    keys = {v.key for v in bolt_variables(metres)}
    assert keys - {v.key for v in bolt_variables(percent)} == {"bonded_length"}
    assert percent.distributions == metres.distributions


def _distribution():
    from test_random_variables_model_r01_31 import CAPACITY

    return CAPACITY


# ------------------------------------------------------------ RF-1d: the file


def test_rf1d_a_file_of_version_27_opens_in_metres_with_its_results():
    data = ROOT / "tests" / "data"
    assert fileformat.CURRENT_VERSION == 29
    with analyses():
        old = fileformat.from_bytes((data / "format_v27.ogrsb").read_bytes(), UNIT_KEYS)
        current = (data / "format_v29.ogrsb").read_bytes()
        assert old.converted_from == 27
        assert fileformat.to_bytes(old.project, old.results, "0.0.0", "0.0.0") == current
        properties = old.project.section("support").bolt_properties
        assert properties and all(p.bonded_percent is None for p in properties)
        document = json.loads(current)
        document["model"]["support"]["bolt_properties"][0]["bonded_percent"] = 40.0
        given = fileformat.from_bytes(json.dumps(document).encode(), UNIT_KEYS).project
    assert given.section("support").bolt_properties[0].bonded_percent == 40.0
    before = _project(Support((_grouted(),), _patterns()))
    after = _project(Support((_percent(bond=8.0),), _patterns()))
    assert model_fingerprint(before) != model_fingerprint(after)


def test_rf1d_the_fingerprint_without_it_is_that_of_version_27():
    from ogr_suprablock.core.support.section import SUPPORT

    for percent, there in ((None, False), (40.0, True)):
        data = SUPPORT.fingerprint_data(Support((replace(_grouted(), bonded_percent=percent),)))
        assert ("bonded_percent" in json.dumps(data, default=str)) is there


# ------------------------------------------------------------ RF-1b: the API and the report


def test_rf1_the_api_keeps_it_when_it_is_not_given_and_metres_given_win():
    workspace = Workspace(auto_compute=False)
    pid = call(workspace, "project_new")["project_id"]

    def put(**changes):
        prop = {**call(workspace, "support_get", project_id=pid)["support"]["bolt_properties"][0], **changes}
        prop = {k: v for k, v in prop.items() if v is not ...}
        call(workspace, "bolt_properties_set", project_id=pid, properties=[prop])
        return workspace.get(pid).project.section("support").bolt_properties[0]

    assert put(kind="grouted_dowel", bonded_percent=40.0).bonded_percent == 40.0
    assert put(name="Other", bonded_percent=...).bonded_percent == 40.0
    parameters = call(workspace, "support_get", project_id=pid)["support"]["bolt_properties"][0]["parameters"]
    longer = {**parameters, "grouted_dowel": [*parameters["grouted_dowel"][:4], 3.0, parameters["grouted_dowel"][5]]}
    assert put(parameters=longer, bonded_percent=...).bonded_percent is None
    try:
        put(bonded_percent=120.0)
    except (ApiError, FieldError):
        pass
    else:
        raise AssertionError("120 % was taken")


def test_rf1b_the_report_says_the_percentage():
    from ogr_suprablock.api.report.context import Context
    from ogr_suprablock.api.report.inputs import bolt_properties
    from ogr_suprablock.core.project.document import Document

    workspace = Workspace(auto_compute=False)
    for percent, there in ((40.0, True), (None, False)):
        pid = workspace.add(Document(_project(Support((_percent(percent),), _patterns()))))
        assert ("40 % of the bolt length" in bolt_properties(Context(workspace, pid))) is there


# ------------------------------------------------------------ RF-1: the dialog


def test_rf1_the_dialog_gives_it_and_its_diagram_follows():
    with program() as app:
        window = app.new_project()
        window.run("bolt_properties_set", compute=False, properties=[
            {**window.run("support_get")["support"]["bolt_properties"][0], "kind": "grouted_dowel"}])
        window.do_bolt_properties()
        dialog = window.support_dialog
        editor = dialog.editor.editor
        metres = editor.parameter_rows["bonded_length"].box
        assert not editor.percent_check.isChecked() and not editor.percent.isEnabled() and editor.percent.toolTip()
        editor.whole_length.setChecked(True)
        editor.percent_check.setChecked(True)
        assert not editor.whole_length.isChecked() and editor.percent.isEnabled()
        assert not metres.isEnabled() and "%" in metres.toolTip()
        editor.percent.setValue(40.0)
        x, by_percent, _failure = editor.diagram()
        assert dialog.editor.values()["properties"][0]["bonded_percent"] == 40.0
        editor.percent.setValue(0.0)
        assert dialog.editor.invalid_reason()
        editor.percent.setValue(40.0)
        assert not dialog.editor.invalid_reason()
        editor.percent_check.setChecked(False)
        metres.setValue(6.0)  # 40 % of the 15 m of the diagram
        assert np.allclose(editor.diagram()[1], by_percent) and np.max(by_percent) > 0.0
        editor.percent_check.setChecked(True)
        editor.percent.setValue(40.0)
        editor.whole_length.setChecked(True)
        assert not editor.percent_check.isChecked()
        editor.percent_check.setChecked(True)
        editor.percent.setValue(25.0)
        editor.kind_combo.setCurrentIndex(0)
        assert editor.bonded_ways.isHidden()
        editor.kind_combo.setCurrentIndex(editor.kind_combo.findData(editor.current().kind.__class__.GROUTED))
        assert not editor.bonded_ways.isHidden() and editor.percent_check.isChecked()
        dialog.accept()
        assert window.document.project.section("support").bolt_properties[0].bonded_percent == 25.0
        window.do_bolt_properties()
        editor = window.support_dialog.editor.editor
        assert editor.percent_check.isChecked() and editor.percent.internal_value() == 25.0
        window.support_dialog.reject()


def test_rf1_the_percentage_does_not_widen_the_dialog():
    """Its box is as wide as the picture of the bolt over it: the diagram stays whole beside it."""

    import unittest

    from ogr_ui.i18n import set_language
    from ogr_ui.testing.columns import interface_fonts

    with interface_fonts() as fonts:
        if not fonts:
            raise unittest.SkipTest("no text font off screen: the sizes would say nothing")
        with program() as app:
            try:
                for language in ("en", "es"):
                    set_language(language)
                    window = app.new_project()
                    window.do_bolt_properties()
                    editor = window.support_dialog.editor.editor
                    grouted = type(editor.current().kind).GROUTED
                    editor.kind_combo.setCurrentIndex(editor.kind_combo.findData(grouted))
                    qapp().processEvents()
                    assert editor.bonded_ways.minimumSizeHint().width() <= editor.picture.sizeHint().width() + 4, (
                        language, editor.bonded_ways.minimumSizeHint(), editor.picture.sizeHint())
                    window.support_dialog.reject()
            finally:
                set_language("en")


# ------------------------------------------------------------ RF-2: the place of a pattern with a click


def _pixel(canvas, points):
    """The pixels of the canvas of ``points`` in its first panel."""

    from PySide6.QtCore import QPoint
    from ogr_coreblock.ui.view3d.camera import project

    key, _view, rect = canvas.panels()[0]
    pixels, _depth = project(canvas.camera(key), np.atleast_2d(points), rect.width(), rect.height())
    return [QPoint(int(round(rect.left() + x)), int(round(rect.top() + y))) for x, y in pixels]


def _click(canvas, where, double=False):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    (QTest.mouseDClick if double else QTest.mouseClick)(canvas, Qt.MouseButton.LeftButton,
                                                        Qt.KeyboardModifier.NoModifier, where)
    qapp().processEvents()


def test_rf2_a_click_gives_the_place_of_the_pattern_and_esc_leaves_it_as_it_was():
    from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtTest import QTest
    from test_views_camera import _shown, three_d

    from ogr_suprablock.core.slope.geometry import slope_geometry
    from ogr_suprablock.core.support.layout import frame, sources

    with program() as app:
        window = _shown(app.new_project())
        with three_d(window) as views:
            pane = views.all.panes["wedge"]
            canvas = pane.view.canvas
            slope = window.document.project.section("slope")
            geometry = slope_geometry(slope)
            face = frame(geometry, np.asarray(slope.origin, dtype=float), "slope_face")
            [spot] = _pixel(canvas, face.point(1.0, 6.0))
            before = window.document.project
            window.do_bolt_patterns()
            dialog = window.support_dialog
            editor = dialog.editor
            assert not editor.location_button.isEnabled()  # there is no pattern yet
            editor.add()
            editor.boxes["horizontal_spacing"].setValue(3.0)
            place = dialog.pos()

            editor.location_button.click()
            qapp().processEvents()
            assert dialog.isHidden() and pane.pick is not None and window.busy()
            assert not window.menuBar().isEnabled() and not window.toolbar.isEnabled()
            _click(canvas, QPoint(3, 3))  # the sky
            assert dialog.isHidden() and window.statusBar().currentMessage().startswith("That is not the slope face")
            window.activateWindow()
            QTest.keyClick(window, Qt.Key.Key_Escape)
            qapp().processEvents()
            assert dialog.isVisible() and pane.pick is None and window.menuBar().isEnabled()
            assert editor.items[0]["vertical_offset"] == editor._new()["vertical_offset"]
            assert editor.items[0]["horizontal_spacing"] == 3.0 and dialog.pos() == place

            editor.location_button.click()
            _click(canvas, spot)
            local = QPointF(spot)  # clicked twice: the second one, as the system sends it, opens nothing
            qapp().sendEvent(canvas, QMouseEvent(QEvent.Type.MouseButtonDblClick, local, canvas.mapToGlobal(local),
                                                 Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton,
                                                 Qt.KeyboardModifier.NoModifier))
            assert dialog.isVisible() and window.support_dialog is dialog and window.views.area.active_key() == "all"
            item = editor.items[0]
            assert item["face"] == "slope_face" and editor.face.currentData() == "slope_face"
            assert abs(item["horizontal_offset"] - 1.0) < 0.5 and abs(item["vertical_offset"] - 6.0) < 0.5, item
            assert item["vertical_offset"] == round(item["vertical_offset"], 3)
            assert window.document.project is before  # RF-2c: nothing yet
            dialog.accept()
            qapp().processEvents()
            project = window.document.project
            [source] = sources(project.section("support"), geometry)
            heads = source.heads(face, (-20.0, 20.0), (0.0, 16.0))
            assert min(np.linalg.norm(heads - face.point(1.0, 6.0), axis=1)) < 0.7
            assert abs(min((h - face.origin) @ face.away for h in heads) - item["vertical_offset"]) < 1e-9


def test_rf2_while_it_waits_the_shortcuts_change_nothing():
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from test_views_camera import _shown

    with program() as app:
        window = _shown(app.new_project())
        window.run("spot_bolts_set", compute=False, bolts=[{"face": "slope_face", "vertical": 3.0}])
        window.changed()
        project = window.document.project
        window.do_bolt_patterns()
        window.support_dialog.editor.add()
        window.support_dialog.editor.location_button.click()
        QTest.keyClick(window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        qapp().processEvents()
        assert window.document.project is project
        window.leave_pattern_location()
        window.support_dialog.reject()
        QTest.keyClick(window, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        qapp().processEvents()
        assert window.document.project is not project


# ------------------------------------------------------------ RF-3: a double click on a bolt


def test_rf3_a_double_click_on_a_bolt_opens_its_pattern_or_its_spot_bolt():
    from test_views_camera import _edit, _shown, three_d

    support = Support((_grouted(),), _patterns())
    with program() as app:
        window = _shown(app.new_project())
        _edit(window, _project(support))
        with three_d(window) as views:
            for analysis in ("wedge", "toppling"):
                pane = views.all.panes[analysis]
                view = pane.view
                layers = [s for s in view.data().segments if s.key.endswith(":bolts")]
                assert layers and all(not s.pickable and len(s.sources) == len(s.starts) for s in layers), analysis
                assert {x for s in layers for x in s.sources} <= {"pattern:1", "pattern:2"}
                for layer in layers:
                    for source, tip in zip(layer.sources, layer.tips):
                        assert tip.startswith(f"Pattern {source[-1]} — Grouted, ") and "double-click" in tip
                # some bolt is in front: at a point of it, the view says which it is
                seen = {}
                for layer in layers:
                    for t in (0.0, 0.02, 0.5, 0.98):
                        points = layer.starts + t * (layer.ends - layer.starts)
                        for source, pixel in zip(layer.sources, _pixel(view.canvas, points)):
                            if pane.bolt_at(pixel) == source:
                                seen.setdefault(source, pixel)
                assert seen, analysis
                for source, pixel in seen.items():
                    _click(view.canvas, pixel, double=True)
                    dialog = window.support_dialog
                    assert dialog.isVisible() and views.area.active_key() == "all"
                    assert dialog.windowTitle() == "Bolt Patterns"
                    assert dialog.editor.list.currentRow() == int(source[-1]) - 1
                    dialog.reject()
                    qapp().processEvents()
            window.edit_bolt("pattern:9")  # of a result older than the model: the dialog, with its first row
            assert window.support_dialog.isVisible()
            window.support_dialog.reject()
            # off every bolt, the tab of the failure as before
            from PySide6.QtCore import QPoint

            pane = views.all.panes["wedge"]
            assert pane.bolt_at(QPoint(3, 3)) == ""
            _click(pane.view.canvas, QPoint(3, 3), double=True)
            assert views.area.active_key() == "wedge"


def test_rf3_a_spot_bolt_opens_the_spot_bolts():
    from test_views_camera import _shown

    with program() as app:
        window = _shown(app.new_project())
        window.run("spot_bolts_set", compute=False, bolts=[{"face": "slope_face", "vertical": v} for v in (3.0, 5.0)])
        window.changed()
        window.views.all.panes["wedge"].bolt_opened.emit("spot_bolt:2")
        assert window.support_dialog.windowTitle() == "Spot Bolts"
        assert window.support_dialog.editor.list.currentRow() == 1
        window.support_dialog.reject()
