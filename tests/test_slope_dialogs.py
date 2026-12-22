# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 002, RF-13 to RF-20: «Slope > Geometry…» and «Slope > Properties…», off screen.

The dialogs are opened as the window opens them (``open()``, modal to the window, never ``exec()``)
and driven through their boxes; their values go through the API (RF-22)."""

from __future__ import annotations

from _gui import one_clock, program, qapp
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QFocusEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox
from shiboken6 import isValid

from ogr_ui import themes
from ogr_ui.i18n import set_language
from ogr_ui.testing import commands, menus
from ogr_suprablock.core.project.fingerprint import document_fingerprint
from ogr_suprablock.gui.slope_dialogs import FIGURE_KEYS, mark_of


def _geometry(window):
    window.do_slope_geometry()
    return window.slope_dialog


def _properties(window):
    window.do_slope_properties()
    return window.slope_dialog


def _button(dialog, which):
    return dialog.buttons.button(which)


def _closed(dialog) -> bool:
    """A dialog that deletes itself when it closes is closed when it is gone or hidden."""

    return not isValid(dialog) or not dialog.isVisible()


def _type(box, text: str) -> None:
    """Write ``text`` in a number box as the user does: select all and type."""

    box.lineEdit().selectAll()
    box.lineEdit().insert(text)
    qapp().processEvents()


# ------------------------------------------------------------ T6: the menu (RF-13, RF-15, RF-19)


def test_the_slope_menu_has_its_two_orders_and_the_search_finds_them():
    with program() as app:
        window = app.new_project()
        titles = [a.text() for a in window.menuBar().actions()]
        assert titles == ["File", "Edit", "View", "Analysis", "Slope", "Joints", "Loading", "Support", "Results",
                          "Window", "Help"]
        # the first two; spec 007 adds those of the phreatic surface after a separator
        assert [a.text() for a in window.menus["slope"].actions()][:2] == ["Geometry…", "Properties…"]
        assert menus.unreachable(window, window.actions_by_key) == []
        assert menus.silent_disabled(window, window.actions_by_key) == []
        assert "Geometry…" in commands.names(commands.find(window, "geometry"))
        set_language("es")
        window = app.new_project()
        assert [a.text() for a in window.menus["slope"].actions()][:2] == ["Geometría…", "Propiedades…"]
        assert "Geometría…" in commands.names(commands.find(window, "geometria"))


def test_a_slope_dialog_is_modal_to_its_window_and_keeps_it_busy():
    with program() as app:
        window = app.new_project()
        dialog = _geometry(window)
        assert dialog.isVisible() and dialog.windowModality() == Qt.WindowModality.WindowModal
        assert window.busy(), "the language does not rebuild a window with a dialog open"
        dialog.reject()
        qapp().processEvents()
        assert not window.busy()


# ------------------------------------------------------------ T7: the geometry (RF-13, RF-16, RF-17, RF-17b, RF-20)


def test_the_dialog_opens_with_the_values_of_the_project_in_its_units():
    with program() as app:
        window = app.new_project()
        editor = _geometry(window).editor
        assert editor.boxes["face.height"].text() == "15 m"
        assert editor.boxes["face.dip"].text() == "65°"
        assert editor.checks["face.use_default_length"].isChecked() is False
        window.slope_dialog.reject()
        window.apply_settings({"units": "imperial_psf"})
        editor = _geometry(window).editor
        assert editor.boxes["face.height"].text().startswith("49.2125") and editor.boxes["face.height"].text().endswith(" ft")
        assert abs(editor.values()["face"]["height"] - 15.0) < 1e-6, "the values stay internal"
        window.slope_dialog.reject()


def test_apply_keeps_the_dialog_open_and_ok_closes_each_a_named_step():
    with program() as app:
        window = app.new_project()
        dialog = _geometry(window)
        _type(dialog.editor.boxes["face.height"], "20")
        _button(dialog, QDialogButtonBox.StandardButton.Apply).click()
        qapp().processEvents()
        assert dialog.isVisible()
        assert window.document.project.section("slope").face.height == 20.0
        assert window.document.history.steps() == ["Slope geometry"]
        _button(dialog, QDialogButtonBox.StandardButton.Ok).click()  # nothing more changed: no step
        qapp().processEvents()
        assert _closed(dialog) and window.document.history.steps() == ["Slope geometry"]
        assert window.actions_by_key["undo"].text() == "Undo: Slope geometry"


def test_cancel_and_escape_change_nothing():
    with program() as app:
        window = app.new_project()
        before = document_fingerprint(window.document.project)
        dialog = _geometry(window)
        _type(dialog.editor.boxes["face.height"], "30")
        dialog.reject()
        dialog = _geometry(window)
        box = dialog.editor.boxes["upper_face.dip"]
        _type(box, "5")
        QTest.keyClick(box, Qt.Key.Key_Escape)  # the first Escape gives the box back its value
        assert box.text() == "0°" and dialog.isVisible()
        QTest.keyClick(box, Qt.Key.Key_Escape)  # the second closes the dialog, without applying
        qapp().processEvents()
        assert _closed(dialog)
        assert document_fingerprint(window.document.project) == before and window.document.history.steps() == []


def test_a_value_out_of_range_or_faces_that_make_no_slope_grey_apply_and_ok_with_the_reason():
    with program() as app:
        window = app.new_project()
        dialog = _geometry(window)
        editor = dialog.editor
        _type(editor.boxes["face.height"], "0")
        ok, apply = _button(dialog, QDialogButtonBox.StandardButton.Ok), _button(dialog,
                                                                                QDialogButtonBox.StandardButton.Apply)
        assert not ok.isEnabled() and not apply.isEnabled()
        assert ok.toolTip().startswith("Height: ") and "greater than 0" in ok.toolTip()
        _type(editor.boxes["face.height"], "15")
        assert ok.isEnabled()
        _type(editor.boxes["upper_face.dip"], "70")
        assert not ok.isEnabled() and "rises from the crest" in dialog.reason_label.text()
        dialog.accept()
        assert dialog.isVisible() and window.document.history.steps() == []
        _type(editor.boxes["upper_face.dip"], "10")
        assert ok.isEnabled()
        dialog.reject()


def test_the_overhang_says_where_the_slope_faces():
    with program() as app:
        window = app.new_project()
        editor = _geometry(window).editor
        assert editor.facing.text() == "The slope faces 185.00°; its face is at 65.00° in section"
        editor.checks["face.overhanging"].setChecked(True)
        assert editor.facing.text() == "The slope faces 5.00°; its face is at 115.00° in section"
        assert editor.figure.overhanging
        window.slope_dialog.reject()


def test_a_field_a_box_turns_off_says_why():
    with program() as app:
        window = app.new_project()
        editor = _geometry(window).editor
        assert not editor.boxes["tension_crack.distance"].isEnabled()
        assert "Tension crack exists" in editor.boxes["tension_crack.distance"].property("disabled_reason")
        editor.checks["tension_crack.exists"].setChecked(True)
        assert editor.boxes["tension_crack.distance"].isEnabled()
        assert not editor.boxes["tension_crack.minimum_area"].isEnabled()
        assert "Define minimum area" in editor.boxes["tension_crack.minimum_area"].toolTip()
        editor.checks["face.use_default_length"].setChecked(True)
        length = editor.boxes["face.length"]
        assert not length.isEnabled() and "Use default length" in length.statusTip()
        assert editor.values()["face"]["length"] == 25.0, "the length is kept beside its box"
        editor.checks["upper_face.use_default_bench_width"].setChecked(True)
        assert not editor.boxes["upper_face.bench_width"].isEnabled()
        window.slope_dialog.accept()
        qapp().processEvents()
        slope = window.document.project.section("slope")
        assert slope.face.use_default_length and slope.tension_crack.exists and slope.face.length == 25.0


def test_the_window_and_the_api_make_the_same_slope():
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace

    with one_clock():
        workspace = Workspace()
        pid = call(workspace, "project_new")["project_id"]
        call(workspace, "slope_geometry_set", project_id=pid, face={"height": 12.5}, origin=[1, 2, 3])
        with program() as app:
            window = app.new_project()
            dialog = _geometry(window)
            _type(dialog.editor.boxes["face.height"], "12.5")
            for axis, value in zip("xyz", ("1", "2", "3")):
                _type(dialog.editor.boxes[f"origin.{axis}"], value)
            dialog.accept()
            qapp().processEvents()
            assert document_fingerprint(window.document.project) == document_fingerprint(workspace.get(pid).project)
            assert window.document.history.steps() == workspace.get(pid).history.steps() == ["Slope geometry"]


# ------------------------------------------------------------ T8: the figure (RF-13, RF-14)


def test_every_field_has_its_mark_in_the_figure_and_each_mark_is_drawn():
    with program() as app:
        window = app.new_project()
        editor = _geometry(window).editor
        keys = set(editor.boxes) | set(editor.checks)
        marks = {mark_of(k.split(".")[0] if k.startswith("origin") else k) for k in keys}
        assert marks == set(FIGURE_KEYS), marks ^ set(FIGURE_KEYS)
        editor.checks["tension_crack.exists"].setChecked(True)
        editor.checks["face.overhanging"].setChecked(True)
        editor.figure.resize(420, 440)
        editor.figure.grab()  # paints
        assert set(editor.figure.labels) == set(FIGURE_KEYS), set(FIGURE_KEYS) - set(editor.figure.labels)
        window.slope_dialog.reject()


def test_the_pointer_or_the_focus_on_a_field_highlights_its_mark():
    with program() as app:
        window = app.new_project()
        editor = _geometry(window).editor
        height, dip = editor.boxes["face.height"], editor.boxes["upper_face.dip"]
        QApplication.sendEvent(dip, QFocusEvent(QEvent.Type.FocusIn, Qt.FocusReason.TabFocusReason))
        assert editor.figure.highlighted == "upper_face.dip"
        QApplication.sendEvent(height, QEvent(QEvent.Type.Enter))
        assert editor.figure.highlighted == "face.height"
        QApplication.sendEvent(height, QEvent(QEvent.Type.Leave))
        assert editor.figure.highlighted == "upper_face.dip", "back to the field with the focus"
        QApplication.sendEvent(editor.checks["tension_crack.use_minimum_area"], QEvent(QEvent.Type.Enter))
        assert editor.figure.highlighted == "tension_crack.minimum_area"
        window.slope_dialog.reject()


def test_the_figure_paints_in_both_themes():
    with program() as app:
        window = app.new_project()
        editor = _geometry(window).editor
        editor.figure.resize(420, 440)
        light = editor.figure.grab().toImage()
        app.change_theme("dark")
        editor.figure.update()
        dark = editor.figure.grab().toImage()
        assert light.pixelColor(5, 5) != dark.pixelColor(5, 5), "the background follows the theme"
        window.slope_dialog.reject()


# ------------------------------------------------------------ T9: the properties (RF-11, RF-15, RF-18, RF-20)


def test_the_properties_dialog_gives_the_unit_weight_in_the_units_of_the_project():
    with program() as app:
        window = app.new_project()
        dialog = _properties(window)
        box = dialog.editor.unit_weight
        assert box.text() == "26 kN/m³"
        _type(box, "0")
        assert not _button(dialog, QDialogButtonBox.StandardButton.Ok).isEnabled()
        assert "greater than 0" in dialog.reason_label.text()
        _type(box, "27")
        dialog.accept()
        qapp().processEvents()
        assert window.document.project.section("slope").material.unit_weight == 27.0
        assert window.document.history.steps() == ["Slope properties"]
        window.apply_settings({"units": "imperial_psf"})
        dialog = _properties(window)
        # 27 / 0.1570874638462 = 171.8788 lbs/ft³ (OGR-CoreBlock 012, from the foot and the pound)
        assert dialog.editor.unit_weight.text().startswith("171.8787") and dialog.editor.unit_weight.text().endswith(
            " lbs/ft³")
        dialog.reject()


# ------------------------------------------------------------ T10: Spanish, theme and size


def test_both_dialogs_read_in_spanish_take_a_decimal_point_and_fit_1366_by_768():
    with program() as app:
        for language in ("en", "es"):
            set_language(language)
            window = app.new_project()
            for opener in (_geometry, _properties):
                dialog = opener(window)
                qapp().processEvents()
                hint = dialog.sizeHint()
                assert hint.width() <= 1366 and hint.height() <= 728, (language, opener.__name__, hint)
                assert dialog.width() <= 1366 and dialog.height() <= 728
                dialog.reject()
                qapp().processEvents()
        dialog = _geometry(window)
        assert dialog.windowTitle() == "Geometría del talud"
        assert dialog.editor.facing.text().startswith("El talud mira a 185.00°")
        # the common box of OGR-GUI takes a decimal point in every language (spec 002, decision 19)
        _type(dialog.editor.boxes["face.height"], "12,5")
        assert dialog.editor.boxes["face.height"].text() != "12,5 m", "a comma is not taken"
        _type(dialog.editor.boxes["face.height"], "12.5")
        dialog.accept()
        qapp().processEvents()
        assert window.document.project.section("slope").face.height == 12.5
        assert window.actions_by_key["undo"].text() == "Deshacer: Geometría del talud"
        dialog = _properties(window)
        assert dialog.windowTitle() == "Propiedades del talud"
        dialog.reject()
        app.change_theme("dark")
        assert themes.current_theme(qapp()) == "dark"
        dialog = _geometry(window)
        dialog.editor.figure.grab()
        dialog.reject()
