# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 008, RF-4, RF-7 to RF-9, RF-11, RF-14 to RF-17, RF-21, RF-22: the menu «Loading» and its four dialogs, off
screen. The dialogs are opened as the window opens them and driven through their boxes; their values go through the
API (RF-23)."""

from __future__ import annotations

from _gui import program, qapp
from PySide6.QtWidgets import QDialogButtonBox

from ogr_suprablock.core.loads.model import DIRECTIONS, SLOPE_FACE, TREND_PLUNGE, UPPER_FACE, VECTOR, FacePressure
from ogr_suprablock.core.loads.model import Loads


def _type(box, text: str) -> None:
    box.lineEdit().selectAll()
    box.lineEdit().insert(text)
    qapp().processEvents()


def _ok(dialog) -> None:
    dialog.buttons.button(QDialogButtonBox.Ok).click()
    qapp().processEvents()


def _with_standard(window) -> None:
    from ogr_coreblock.design import STANDARDS

    standard = STANDARDS["eurocode_7_da1_c1"]
    window.run("settings_set", compute=False, design_standard={"name": standard.name, "predefined": True,
                                                                "factors": list(standard.factors)})


# ------------------------------------------------------------ T10: pressures, seismic, point of application


def test_the_menu_loading_has_its_four_actions_in_order():
    """RF-22, rule 3: the four dialogs in «Loading», in the command search by their English names."""

    with program() as app:
        window = app.new_project()
        texts = [a.text() for a in window.menus["loading"].actions() if not a.isSeparator()]
        assert texts == ["Pressure…", "Seismic…", "Point Loads…", "Point of Force Application…"]
        for key in ("pressure_loads", "seismic_load", "point_loads", "force_application"):
            assert window.actions_by_key[key].isEnabled()


def test_the_pressure_dialog_greys_what_is_not_used_and_applies_one_step():
    """RF-4, RF-15, B6: the data of an unticked face are off saying why; the class of a load is off without a
    standard; OK makes one step «Pressure loads»."""

    with program() as app:
        window = app.new_project()
        window.do_pressure_loads()
        dialog = window.load_dialog
        editor = dialog.editor
        assert not editor.boxes["slope_face.pressure"].isEnabled()
        assert editor.boxes["slope_face.pressure"].toolTip() == "Tick the face to give its pressure"
        editor.apply[SLOPE_FACE].setChecked(True)
        qapp().processEvents()
        assert editor.boxes["slope_face.pressure"].isEnabled()
        assert not editor.choices["slope_face.effect"].isEnabled()
        assert "design standard" in editor.choices["slope_face.effect"].toolTip()
        assert editor.findChild(type(dialog.reason_label), "toppling_note").text().startswith("The direction")
        # review R01-25, RF-1: a new pressure is normal to its face; by trend and plunge, they are asked
        assert editor.choices["slope_face.orientation"].currentData() == "normal"
        assert not editor.boxes["slope_face.trend"].isEnabled()
        orientation = editor.choices["slope_face.orientation"]
        orientation.setCurrentIndex(orientation.findData("trend_plunge"))
        _type(editor.boxes["slope_face.trend"], "225")
        _type(editor.boxes["slope_face.plunge"], "15")
        _type(editor.boxes["slope_face.pressure"], "30")
        editor.choices["slope_face.model"].setCurrentIndex(editor.choices["slope_face.model"].findData("passive"))
        _ok(dialog)
        loads = window.document.project.section("loads")
        assert loads.slope_face == FacePressure(True, 225.0, 15.0, 30.0, "passive")
        assert window.document.history.steps() == ["Pressure loads"]


def test_with_a_standard_the_class_of_a_load_is_asked():
    """RF-15: with a design standard the action and the effect are on."""

    with program() as app:
        window = app.new_project()
        _with_standard(window)
        window.do_pressure_loads()
        editor = window.load_dialog.editor
        editor.apply[UPPER_FACE].setChecked(True)
        qapp().processEvents()
        assert editor.choices["upper_face.action"].isEnabled() and editor.choices["upper_face.effect"].isEnabled()
        window.load_dialog.reject()


def test_a_bad_value_greys_ok_with_its_reason():
    """B8: a plunge out of range is said and OK is off."""

    with program() as app:
        window = app.new_project()
        window.do_pressure_loads()
        dialog = window.load_dialog
        dialog.editor.apply[SLOPE_FACE].setChecked(True)
        orientation = dialog.editor.choices["slope_face.orientation"]  # review R01-25: a new one is normal
        orientation.setCurrentIndex(orientation.findData("trend_plunge"))
        _type(dialog.editor.boxes["slope_face.plunge"], "100")
        assert not dialog.buttons.button(QDialogButtonBox.Ok).isEnabled()
        assert dialog.editor.invalid_reason().startswith("Plunge")
        dialog.reject()


def test_the_seismic_dialog_turns_on_the_data_of_its_way():
    """RF-7 to RF-9, B6: «slope direction» uses the two coefficients, «trend / plunge» the coefficient and the angles,
    «vector» the coefficient and the vector; OK makes one step «Seismic load». Review R01-25, RF-6: only those are
    shown, and the dialog keeps its size."""

    def shown(editor, dialog):
        return {k for k, b in editor.boxes.items() if b.isVisibleTo(dialog) and b.isEnabled()}

    with program() as app:
        window = app.new_project()
        window.do_seismic_load()
        dialog = window.load_dialog
        editor = dialog.editor
        assert [editor.direction.itemData(i) for i in range(editor.direction.count())] == list(DIRECTIONS)
        size = dialog.size()
        assert shown(editor, dialog) == {"horizontal", "vertical"}
        editor.direction.setCurrentIndex(editor.direction.findData(TREND_PLUNGE))
        qapp().processEvents()
        assert shown(editor, dialog) == {"coefficient", "trend", "plunge"}
        assert not editor.boxes["horizontal"].isVisibleTo(dialog) and dialog.size() == size
        _type(editor.boxes["coefficient"], "0.2")
        editor.direction.setCurrentIndex(editor.direction.findData(VECTOR))
        qapp().processEvents()
        assert shown(editor, dialog) == {"vector_coefficient", "vector_x", "vector_y", "vector_z"}
        assert editor.boxes["vector_coefficient"].internal_value() == 0.2 and dialog.size() == size
        editor.direction.setCurrentIndex(editor.direction.findData("slope"))
        _type(editor.boxes["horizontal"], "0.1")
        _type(editor.boxes["vertical"], "-0.05")
        _ok(dialog)
        seismic = window.document.project.section("loads").seismic
        assert (seismic.horizontal, seismic.vertical) == (0.1, -0.05)
        assert window.document.history.steps() == ["Seismic load"]


def test_the_point_of_application_dialog_keeps_its_ratio_between_half_and_one():
    """RF-16, with the block flexure toppling, the only one that uses the ratios (R01-41, RF-5)."""

    with program() as app:
        window = app.new_project()
        window.apply_settings({"toppling_model": "block_flexure"})
        qapp().processEvents()
        window.do_force_application()
        dialog = window.load_dialog
        assert dialog.editor.boxes["sliding"].isEnabled()
        _type(dialog.editor.boxes["sliding"], "0.4")
        assert not dialog.buttons.button(QDialogButtonBox.Ok).isEnabled()
        _type(dialog.editor.boxes["sliding"], "0.9")
        _ok(dialog)
        assert window.document.project.section("loads").application.sliding == 0.9
        assert window.document.history.steps()[-1] == "Point of force application"  # after the settings


# ------------------------------------------------------------ T11: the table of the point loads


def _table(window):
    window.do_point_loads()
    return window.load_dialog, window.load_dialog.editor


def test_the_table_adds_one_or_several_rows_deletes_and_applies():
    """RF-11, RF-21: add a row, add several, delete, OK as one step «Point loads»."""

    with program() as app:
        window = app.new_project()
        dialog, editor = _table(window)
        editor.add_rows(1)
        editor.count.setValue(3)
        editor.add_many_button.click()
        assert editor.table.rowCount() == 4
        editor.table.selectRow(3)
        editor.delete_rows()
        assert editor.table.rowCount() == 3
        editor.table.item(0, 2).setText("180")
        editor.table.cellWidget(0, 3).setCurrentIndex(editor.table.cellWidget(0, 3).findData(UPPER_FACE))
        qapp().processEvents()
        _ok(dialog)
        loads = window.document.project.section("loads").point_loads
        assert len(loads) == 3 and loads[0].magnitude == 180.0 and loads[0].face == UPPER_FACE
        assert window.document.history.steps() == ["Point loads"]


def test_copy_and_paste_carry_the_rows_with_their_face_and_class():
    """RF-11: what is copied pastes back the same, appended."""

    with program() as app:
        window = app.new_project()
        dialog, editor = _table(window)
        editor.take_text("Trend\tPlunge\tMagnitude\n168\t70\t180\tupper_face\t0\t3\tpermanent\tunfavourable\n"
                         "180;0;6000")
        assert editor.table.rowCount() == 2
        rows = editor.rows()
        assert rows[0]["face"] == "upper_face" and rows[0]["distance_from_crest"] == 3.0
        assert (rows[0]["action"], rows[0]["effect"]) == ("permanent", "unfavourable")
        assert rows[1]["magnitude"] == 6000.0 and rows[1]["face"] == "slope_face"
        text = editor.text_of_rows()
        editor.take_text(text)
        assert editor.rows()[2:] == rows
        dialog.reject()


def test_the_cell_the_face_does_not_use_is_off_and_a_point_below_the_toe_is_said():
    """B6, RF-14: the height below the crest only on the slope face, the distance only on the upper face; a height
    beyond that of the slope says the point is not on the slope face; a bad cell greys OK."""

    with program() as app:
        window = app.new_project()
        dialog, editor = _table(window)
        editor.add_rows(1)
        height, distance = editor.table.item(0, 4), editor.table.item(0, 5)
        assert height.flags() & height.flags().ItemIsEditable and not (distance.flags() & distance.flags().ItemIsEditable)
        editor.table.item(0, 4).setText("50")  # the default slope is 15 m high
        qapp().processEvents()
        assert editor.table.item(0, 9).text().startswith("Below the toe")  # the orientation before it (R01-25)
        orientation = editor.table.cellWidget(0, 8)  # a new row is normal to its face: by trend and plunge, written
        orientation.setCurrentIndex(orientation.findData("trend_plunge"))
        editor.table.item(0, 0).setText("east")
        qapp().processEvents()
        assert not dialog.buttons.button(QDialogButtonBox.Ok).isEnabled()
        assert editor.invalid_reason().startswith("Row 1")
        assert not editor.table.cellWidget(0, 6).isEnabled()
        dialog.reject()


# ------------------------------------------------------------ T12: the window


def test_the_window_says_the_upslope_toppling_in_its_status_bar():
    """RF-17, B5: the warning of the toppling in the notes of the status bar."""

    from test_loads_toppling import JOINTS_12, SLOPE_12

    with program() as app:
        window = app.new_project()
        document = window.document
        project = document.project.with_section("slope", SLOPE_12).with_section("joints", JOINTS_12)
        project = project.with_section("loads", Loads(slope_face=FacePressure(True, 180.0, -13.0, 500.0)))
        document.edit("Test", project)
        window.recompute()
        assert "The blocks of joint 1 may topple upslope" in window.notes_label.text()


def test_a_dialog_of_the_loads_or_of_the_phreatic_surface_keeps_the_window_busy():
    """Spec 001 («Casos límite»): a new language does not rebuild a window with one of these dialogs open (the one of
    the phreatic surface was not counted: a finding of spec 008, corrected with the owner's OK)."""

    with program() as app:
        window = app.new_project()
        # the table of the phreatic surface: from spec 010 «Add» draws on the section and «t» opens the table (RF-26)
        for open_it, name in ((window.do_seismic_load, "load_dialog"),
                              (lambda: window.open_surface_table([]), "water_dialog")):
            open_it()
            dialog = getattr(window, name)
            assert dialog.isVisible() and window.busy(), name
            dialog.reject()
            qapp().processEvents()
            assert not window.busy(), name
