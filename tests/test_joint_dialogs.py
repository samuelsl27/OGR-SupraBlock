# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 003, RF-1 to RF-5b, RF-7 to RF-9, RF-11, RF-17, RF-18, RF-20, RF-23: «Joints > Orientations…»,
«Joints > Properties…» and «Joints > Import Joints…», off screen.

The dialogs are opened as the window opens them (``open()``, modal to the window, never ``exec()``)
and driven through their widgets; their values go through the API (RF-22)."""

from __future__ import annotations

from _gui import program, qapp

from ogr_ui.i18n import set_language
from ogr_ui.testing import commands, menus


# ------------------------------------------------------------ T6: the menu (RF-23)


def test_the_joints_menu_has_its_three_orders_and_the_search_finds_them():
    with program() as app:
        window = app.new_project()
        assert [a.text() for a in window.menus["joints"].actions() if not a.isSeparator()] == [
            "Orientations…", "Properties…", "Joint Statistics…", "Import Joints…"]  # spec 012; R01-19
        assert menus.unreachable(window, window.actions_by_key) == []
        assert menus.silent_disabled(window, window.actions_by_key) == []
        assert "Orientations…" in commands.names(commands.find(window, "orientations"))
        set_language("es")
        window = app.new_project()
        assert [a.text() for a in window.menus["joints"].actions() if not a.isSeparator()] == [
            "Orientaciones…", "Propiedades…", "Estadística de juntas…", "Importar juntas…"]
        assert "Orientaciones…" in commands.names(commands.find(window, "orientaciones"))


def test_a_new_project_names_its_joints_in_the_language_of_the_window():
    with program() as app:
        window = app.new_project()
        joints = window.document.project.section("joints")
        assert joints.families[0].name == "Joint set 1" and joints.properties[0].name == "Joint property 1"
        set_language("es")
        window = app.new_project()
        joints = window.document.project.section("joints")
        assert joints.families[0].name == "Familia 1" and joints.properties[0].name == "Propiedad de junta 1"
        assert not window.document.modified
        qapp().processEvents()


# ------------------------------------------------------------ T7: the joint sets (RF-1 to RF-5b, RF-7)


def _orientations(window):
    window.do_joint_orientations()
    return window.joint_dialog


def _numbers(editor) -> list[str]:
    """The numbers the rows of the table show (RF-7: those of the joints in the project)."""

    from PySide6.QtCore import Qt

    model = editor.table.view.model()
    return [model.headerData(row, Qt.Orientation.Vertical, Qt.ItemDataRole.DisplayRole) for row in range(model.rowCount())]


def _button(dialog, which):
    from PySide6.QtWidgets import QDialogButtonBox

    return dialog.buttons.button(getattr(QDialogButtonBox.StandardButton, which))


def test_the_dialog_opens_with_the_joints_of_the_project_and_apply_makes_one_step():
    with program() as app:
        window = app.new_project()
        dialog = _orientations(window)
        editor = dialog.editor
        assert dialog.isVisible() and window.busy()
        assert editor.list.count() == 1 and editor.name.text() == "Joint set 1"
        assert [(r.dip, r.dip_direction, r.property) for r in editor.table.rows()] == [
            (45.0, 125.0, "p1"), (70.0, 225.0, "p1"), (30.0, 185.0, "p1"), (60.0, 5.0, "p1")]
        assert editor.planar_limits.internal_value() == 20.0 and editor.spacing.internal_value() == 2.4
        assert editor.toppling_limits.internal_value() == 30.0 and editor.base.currentData() == "p1"
        assert _numbers(editor) == ["1", "2", "3", "4"] and editor.numbers.isHidden()
        editor.planar_limits.set_internal(25.0)
        assert dialog.apply()
        qapp().processEvents()
        assert window.document.history.steps() == ["Joint orientations"]
        assert window.document.project.section("joints").families[0].planar_lateral_limits == 25.0
        assert dialog.isVisible()  # Apply keeps it open
        dialog.reject()
        qapp().processEvents()
        assert not window.busy() and window.document.history.steps() == ["Joint orientations"]


def test_cancel_changes_nothing():
    with program() as app:
        window = app.new_project()
        dialog = _orientations(window)
        dialog.editor.add_family()
        dialog.reject()
        qapp().processEvents()
        assert window.document.history.steps() == [] and len(window.document.project.section("joints").families) == 1


def test_a_new_set_has_its_name_colour_orientation_and_numbers_rf_3_rf_7():
    with program() as app:
        window = app.new_project()
        dialog = _orientations(window)
        editor = dialog.editor
        family = editor.add_family()
        assert editor.list.count() == 2 and editor.list.currentRow() == 1
        assert editor.name.text() == "Joint set 2" and family.colour != editor.families[0].colour
        assert [(r.dip, r.dip_direction, r.property) for r in editor.table.rows()] == [(40.0, 180.0, "p1")]
        # the table numbers its rows as the project does (OGR-CoreBlock v0.1.11, set_first_number): no label above it
        assert _numbers(editor) == ["5"] and editor.table.first_number() == 5 and editor.numbers.isHidden()
        editor.table.append_rows(2)
        assert _numbers(editor) == ["5", "6", "7"]
        editor.list.setCurrentRow(0)
        assert _numbers(editor) == ["1", "2", "3", "4"]
        dialog.accept()
        qapp().processEvents()
        families = window.document.project.section("joints").families
        assert [f.key for f in families] == ["f1", "f2"] and len(families[1].orientations) == 3


def test_the_last_set_in_the_analysis_is_not_excluded_nor_deleted_rf_5():
    with program() as app:
        window = app.new_project()
        editor = _orientations(window).editor
        assert not editor.include.isEnabled()
        assert editor.include.toolTip() == "At least one joint set must be in the analysis"
        delete = editor.actions_by_key["delete"]
        assert not delete.isEnabled() and delete.statusTip() == "A joint set is always needed"
        editor.add_family()
        editor.list.setCurrentRow(0)
        assert editor.include.isEnabled() and delete.isEnabled()
        editor.include.setChecked(False)
        assert editor.list.item(0).text() == "Joint set 1 (not in the analysis)"
        editor.list.setCurrentRow(1)
        assert not editor.include.isEnabled()
        assert not delete.isEnabled() and delete.statusTip() == "At least one joint set must be in the analysis"


def test_a_set_in_the_analysis_without_orientations_greys_ok_with_its_reason_rf_5b():
    with program() as app:
        window = app.new_project()
        dialog = _orientations(window)
        editor = dialog.editor
        editor.table.view.selectAll()
        editor.table.delete_rows()
        assert editor.table.rows() == ()
        reason = "«Joint set 1» is in the analysis and has no orientation: add one or take it out of the analysis"
        assert editor.invalid_reason() == reason
        assert not _button(dialog, "Ok").isEnabled() and _button(dialog, "Ok").toolTip() == reason
        assert _numbers(editor) == [] and editor.numbers.isHidden()
        editor.table.add_row()
        assert _button(dialog, "Ok").isEnabled()


def test_names_are_needed_and_unique():
    with program() as app:
        window = app.new_project()
        dialog = _orientations(window)
        editor = dialog.editor
        editor.add_family()
        editor.name.setText("Joint set 1")
        assert editor.invalid_reason() == "Another joint set is called «Joint set 1»"
        assert editor.name_reason.text() == "Another joint set is called «Joint set 1»"
        editor.name.setText("")
        assert editor.invalid_reason() == "Give the joint set a name"


def test_the_spacing_is_shown_in_the_units_of_the_project():
    with program() as app:
        window = app.new_project()
        window.apply_settings({"units": "imperial_psf"})
        editor = _orientations(window).editor
        assert abs(editor.spacing.value() - 2.4 / 0.3048) < 1e-6 and "ft" in editor.spacing.suffix()
        # the box shows 8 decimals in feet: untouched, the datum comes back as it was, and OK adds no step
        assert editor.values()["families"][0]["toppling"]["spacing"] == 2.4
        window.joint_dialog.accept()
        qapp().processEvents()
        assert window.document.history.steps() == ["Project settings"]


# ------------------------------------------------------------ T8: what each failure tries (RF-17)


def test_the_dialog_says_what_each_failure_tries_while_it_is_edited():
    with program() as app:
        window = app.new_project()
        editor = _orientations(window).editor
        assert editor.summary.text() == "Wedge: 6 pairs · Planar: 1 of 4 orientations · Toppling: 1 of 4 orientations"
        assert editor.details.topLevelItemCount() == 6 and not editor.details.isVisible()
        first = editor.details.topLevelItem(0)  # no wedge pair is left out: the planar come first
        assert [first.text(i) for i in range(3)] == [
            "Planar", "1", "Joint 1: its dip direction is 60° from 185°, beyond the lateral limits of ±20° of its set"]
        editor.planar_limits.lineEdit().selectAll()
        editor.planar_limits.lineEdit().insert("60")
        qapp().processEvents()
        assert editor.summary.text() == "Wedge: 6 pairs · Planar: 3 of 4 orientations · Toppling: 1 of 4 orientations"
        assert window.document.history.steps() == []  # nothing applied: it follows the dialog
        editor.add_family()
        assert editor.summary.text().startswith("Wedge: 4 pairs ·")  # across the two sets only (RF-13)
        editor.details_button.setChecked(True)
        assert not editor.details.isHidden()


def test_the_reasons_read_in_spanish():
    with program() as app:
        set_language("es")
        window = app.new_project()
        editor = _orientations(window).editor
        assert editor.summary.text() == "Cuña: 6 pares · Plana: 1 de 4 orientaciones · Vuelco: 1 de 4 orientaciones"
        assert editor.details.topLevelItem(0).text(2) == ("Junta 1: su dirección de buzamiento está a 60° de 185°, "
                                                          "fuera de los límites laterales de ±20° de su familia")


# ------------------------------------------------------------ T9: the properties (RF-8, RF-9, RF-11)


def _properties(window):
    window.do_joint_properties()
    return window.joint_dialog


def test_the_properties_open_with_the_one_of_the_project_and_a_change_is_one_step():
    from ogr_coreblock.strength import StrengthModel

    with program() as app:
        window = app.new_project()
        dialog = _properties(window)
        page = dialog.editor
        # review R01-25, RF-7: a new project brings two properties, the first one chosen
        assert page.editor.list.count() == 2 and page.editor.name.text() == "Joint property 1"
        assert "tan φ" in page.editor.formula.text()  # the formula beside the model (RF-9)
        friction = page.editor.parameter_boxes(StrengthModel.MOHR_COULOMB)[1]
        friction.lineEdit().selectAll()
        friction.lineEdit().insert("30")
        qapp().processEvents()
        dialog.accept()
        qapp().processEvents()
        prop = window.document.project.section("joints").properties[0]
        assert window.document.history.steps() == ["Joint properties"] and prop.values() == (0.0, 30.0, 0.0)


def test_a_property_in_use_says_who_uses_it_and_is_replaced_and_deleted_in_one_step_rf_11():
    with program() as app:
        window = app.new_project()
        dialog = _properties(window)
        page = dialog.editor
        # review R01-25, RF-7: the second property of a new project is there already, unused
        assert page.replace_action.isEnabled()
        page.editor.list.setCurrentRow(0)
        delete = page.editor.actions()["delete"]
        assert not delete.isEnabled()
        assert delete.statusTip() == ("Used by the joints 1, 2, 3, 4, B1 and by the base of toppling of «Joint set 1»: "
                                      "give them another one with «Replace and delete…»")
        assert page.replace_action.isEnabled()
        page.replace_with(page.editor.items()[1].key)
        assert [item.name for item in page.editor.items()] == ["Joint property 2"]
        assert page.values()["replacements"] == {"p1": "p2"}
        dialog.accept()
        qapp().processEvents()
        joints = window.document.project.section("joints")
        assert [p.key for p in joints.properties] == ["p2"] and joints.families[0].base_property == "p2"
        assert {o.property for o in joints.families[0].orientations} == {"p2"}
        assert {o.property for o in joints.basal_set().orientations} == {"p2"}  # spec 004
        assert window.document.history.steps() == ["Joint properties"]


def test_untouched_properties_in_imperial_units_add_no_step():
    with program() as app:
        window = app.new_project()
        window.apply_settings({"units": "imperial_ksf"})
        dialog = _properties(window)
        dialog.accept()
        qapp().processEvents()
        assert window.document.history.steps() == ["Project settings"]


# ------------------------------------------------------------ T10: the import (RF-18, RF-18b)

TABLE = "Dip;Dip direction;Set\n45;125;A\n45;125;A\n70;225;A\n30;185;B\n60;5;\nx;1;A\n"


def _table(folder, text: str = TABLE):
    path = folder / "joints.csv"
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_importing_from_the_menu_says_what_comes_and_is_one_step():
    from _gui import answers, folder

    with program() as app, folder() as where:
        window = app.new_project()
        with answers(joint_file=lambda w: _table(where)):
            window.do_joint_import()
        dialog = window.joint_dialog
        editor = dialog.editor
        assert window.busy() and editor.keep_sets.isChecked() and not editor.target.isEnabled()
        assert editor.target.toolTip() == "Untick «Keep the joint sets of the file» to choose a set"
        assert editor.report_label.text().splitlines() == [
            "4 orientations will come in 3 new joint sets.", "1 orientation already in its set is left out.",
            "Rows not read: 7."]
        dialog.accept()
        qapp().processEvents()
        joints = window.document.project.section("joints")
        assert window.document.history.steps() == ["Import joints"]
        assert [f.name for f in joints.families] == ["A", "B", "Unassigned joints"]


def test_importing_into_one_set_and_nothing_to_import_greys_ok():
    from _gui import answers, folder

    with program() as app, folder() as where:
        window = app.new_project()
        with answers(joint_file=lambda w: _table(where)):
            window.do_joint_import()
        dialog = window.joint_dialog
        editor = dialog.editor
        editor.keep_sets.setChecked(False)
        editor.target.setCurrentIndex(editor.target.findData("f1"))
        editor.replace.setCurrentIndex(editor.replace.findData(False))  # the four default planes are there
        assert editor.invalid_reason() == "Nothing would be imported with these options"
        assert not _button(dialog, "Ok").isEnabled()
        editor.planes.setCurrentIndex(editor.planes.findData("user"))
        assert editor.invalid_reason() == "The file has no user planes"
        assert not editor.terzaghi.isEnabled() and editor.terzaghi.toolTip() == "Only with the mean planes of the sets"
        dialog.reject()


def test_a_file_that_cannot_be_read_says_why_and_opens_nothing():
    from _gui import answers, folder, recorder

    with program() as app, folder() as where:
        window = app.new_project()
        told = recorder()
        with answers(joint_file=lambda w: _table(where, "nothing; here\n1;2;3\n"), tell_error=told):
            window.do_joint_import()
        assert len(told.told) == 1 and told.told[0].startswith("joints.csv: the columns are not those of an orientation")
        assert window.document.history.steps() == [] and not window.busy()


def test_importing_inside_the_orientations_changes_what_is_edited_not_the_project():
    from _gui import folder

    with program() as app, folder() as where:
        window = app.new_project()
        dialog = _orientations(window)
        editor = dialog.editor
        inner = editor.import_from(_table(where))
        inner.accept()
        qapp().processEvents()
        assert [f.name for f in editor.families] == ["A", "B", "Unassigned joints"]
        assert window.document.history.steps() == []
        assert editor.summary.text().startswith("Wedge: 5 pairs")  # A×B 2, A×U 2, B×U 1 (RF-13)


# ------------------------------------------------------------ T12: language, theme and size (rule 2, B8, B12)


def test_the_dialogs_read_in_spanish_in_both_themes_and_fit_1366_by_768():
    from _gui import answers, folder

    from PySide6.QtGui import QFontDatabase

    from ogr_ui import themes

    with program() as app, folder() as where:
        # off screen without a folder of fonts (QT_QPA_FONTDIR) Qt has only the icon fonts of OGR-GUI and
        # draws the text with one of them, three times wider: the size is measured only with a text font
        # (the captures of the UX list are made so)
        icons = ("icon", "awesome", "phosphor")
        fonts = any(not any(mark in family.lower() for mark in icons) for family in QFontDatabase.families())
        for language, theme in (("en", "light"), ("es", "light"), ("es", "dark")):
            set_language(language)
            app.change_theme(theme)
            window = app.new_project()
            window.resize(1366, 728)
            with answers(joint_file=lambda w: _table(where)):
                openers = (_orientations, _properties, lambda w: (w.do_joint_import(), w.joint_dialog)[1])
                for opener in openers:
                    dialog = opener(window)
                    qapp().processEvents()
                    hint = dialog.sizeHint()
                    if fonts:
                        assert hint.width() <= 1366 and hint.height() <= 728, (language, hint)
                        assert dialog.width() <= 1366 and dialog.height() <= 728, (language, dialog.size())
                    dialog.grab()
                    dialog.reject()
                    qapp().processEvents()
            window.joint_panel.grab()
        assert themes.current_theme(qapp()) == "dark"
        dialog = _orientations(window)
        assert dialog.windowTitle() == "Orientaciones de juntas"
        assert dialog.editor.include.text() == "Incluir la familia en el análisis"
        dialog.editor.planar_limits.lineEdit().selectAll()
        dialog.editor.planar_limits.lineEdit().insert("22.5")
        dialog.accept()
        qapp().processEvents()
        assert window.actions_by_key["undo"].text() == "Deshacer: Orientaciones de juntas"
        assert window.document.project.section("joints").families[0].planar_lateral_limits == 22.5
        dialog = _properties(window)
        assert dialog.windowTitle() == "Propiedades de junta"
        dialog.reject()
