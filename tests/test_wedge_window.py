# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spec 004, RF-1, RF-5, RF-11, RF-13, RF-16 to RF-18: the wedge in the window, off screen: the design
factor of safety and the pages «Wedge» and «Design standard» of «Project Settings», the basal joint set in
«Joints > Orientations…» and the status bar.

The dialogs are opened as the window opens them (``open()``, never ``exec()``) and driven through their
widgets; their values go through the API."""

from __future__ import annotations

from _gui import program, qapp

from ogr_ui import themes
from ogr_ui.i18n import set_language


def _settings(window):
    window.do_project_settings()
    return window.settings_dialog


def _orientations(window):
    window.do_joint_orientations()
    return window.joint_dialog


def _accept(dialog):
    dialog.accept()
    qapp().processEvents()


# ------------------------------------------------------------ T9: design FS and «Wedge» (RF-1, RF-16)


def test_the_settings_have_the_pages_of_the_wedge_and_open_with_the_project():
    with program() as app:
        window = app.new_project()
        dialog = _settings(window)
        assert [p.title for p in dialog.pages] == ["Units", "Analysis", "Wedge", "Toppling", "Statistics",
                                                   "Design standard"]  # 006, 012
        analysis, wedge = dialog.page("Analysis"), dialog.page("Wedge")
        assert analysis.design_fs.internal_value() == 1.0 and list(analysis.boxes) == ["wedge", "planar", "toppling"]  # 005, 006
        assert wedge.shape.currentData() == "wedge" and not wedge.sockets.isChecked()
        dialog.reject()


def test_the_design_factor_of_safety_is_one_step_and_a_bad_one_says_why():
    with program() as app:
        window = app.new_project()
        dialog = _settings(window)
        box = dialog.page("Analysis").design_fs
        box.lineEdit().selectAll()
        box.lineEdit().insert("0")
        qapp().processEvents()
        assert not dialog.ok.isEnabled() and dialog.ok.toolTip().startswith("Design factor of safety: ")
        box.lineEdit().selectAll()
        box.lineEdit().insert("1.5")
        qapp().processEvents()
        assert dialog.ok.isEnabled()
        _accept(dialog)
        assert window.document.history.steps() == ["Project settings"]
        assert window.document.project.section("settings").design_fs == 1.5
        wedge = window.document.results["wedge"].data
        assert wedge["design_fs"] == 1.5 and wedge["wedges"][0]["required_pressure"] > 0.44
        dialog = _settings(window)
        _accept(dialog)  # nothing changed: the untouched box gives back 1.5 to the bit, and no step
        assert window.document.history.steps() == ["Project settings"]


def test_the_socket_box_is_off_without_a_basal_joint_and_says_why():
    with program() as app:
        window = app.new_project()
        dialog = _settings(window)
        page = dialog.page("Wedge")
        assert not page.sockets.isEnabled() and "Only with a basal joint" in page.sockets.toolTip()
        assert not page.note.isVisibleTo(page)
        page.shape.setCurrentIndex(page.shape.findData("basal_joint"))
        assert page.sockets.isEnabled() and page.sockets.toolTip() == "" and page.note.isVisibleTo(page)
        page.sockets.setChecked(True)
        _accept(dialog)
        settings = window.document.project.section("settings")
        assert settings.block_shape == "basal_joint" and settings.socket_wedges
        assert window.document.results["wedge"].data["block_shape"] == "basal_joint"


# ------------------------------------------------------------ T10: «Design standard» (RF-17)


def test_choosing_a_standard_divides_the_factor_of_safety_and_says_it_is_over_design():
    with program() as app:
        window = app.new_project()
        plain = window.document.results["wedge"].data["min_fs"]
        dialog = _settings(window)
        editor = dialog.page("Design standard").editor
        assert editor.current().name == "none"
        editor.list.setCurrentRow([s.name for s in editor._all()].index("eurocode_7_da2"))
        _accept(dialog)
        settings = window.document.project.section("settings")
        assert settings.design_standard.name == "eurocode_7_da2"
        data = window.document.results["wedge"].data
        assert abs(data["min_fs"] - plain / 1.1) < 1e-9 and data["over_design"]
        slot = window.status_slots["wedge"]
        assert slot.text() == "Wedge FS: 0.899 (over-design factor)" and "over-design factor" in slot.toolTip()


def test_a_standard_of_the_user_is_kept_in_the_project():
    with program() as app:
        window = app.new_project()
        dialog = _settings(window)
        editor = dialog.page("Design standard").editor
        added = editor.add()
        assert editor.current() == added and dialog.ok.isEnabled()
        _accept(dialog)
        settings = window.document.project.section("settings")
        assert [s.name for s in settings.user_standards] == [added.name] and settings.design_standard.name == added.name
        dialog = _settings(window)
        editor = dialog.page("Design standard").editor
        assert editor.current().name == added.name
        editor.name.setText("")
        qapp().processEvents()
        assert not dialog.ok.isEnabled() and dialog.ok.toolTip() == "Give the standard a name"
        dialog.reject()


# ------------------------------------------------------------ T11: the basal joint set (RF-18)


def test_the_basal_joint_set_is_shown_only_with_a_basal_joint():
    with program() as app:
        window = app.new_project()
        dialog = _orientations(window)
        assert dialog.editor.list.count() == 1
        dialog.reject()
        window.apply_settings({"wedge_shape": "basal_joint"})
        dialog = _orientations(window)
        editor = dialog.editor
        assert editor.list.count() == 2 and editor.list.item(1).text() == "Basal joint set"
        editor.list.setCurrentRow(1)
        assert editor.on_basal() and editor.name.text() == "Basal joint set" and not editor.name.isEnabled()
        assert [(r.dip, r.dip_direction) for r in editor.table.rows()] == [(40.0, 180.0)]
        # its numbers carry the B, which the header of the table cannot: the label says them, the rows count from 1
        assert editor.numbers.text() == "Basal joint B1" and not editor.numbers.isHidden()
        assert editor.table.first_number() == 1
        for key, reason in (("delete", "never deleted"), ("move_up", "always the last"), ("move_down", "always the last")):
            action = editor.actions_by_key[key]
            assert not action.isEnabled() and reason in action.statusTip(), key
        assert not editor.include.isEnabled() and "always in the analysis" in editor.include.toolTip()
        assert not editor.planar_group.isEnabled() and not editor.toppling_group.isEnabled()
        editor.list.setCurrentRow(0)
        assert editor.name.isEnabled() and editor.planar_group.isEnabled() and editor.numbers.isHidden()
        dialog.reject()


def test_a_change_of_the_basal_joint_set_is_one_step_and_moves_the_result():
    with program() as app:
        window = app.new_project()
        window.apply_settings({"wedge_shape": "basal_joint"})
        before = window.document.results["wedge"].data
        dialog = _orientations(window)
        editor = dialog.editor
        editor.list.setCurrentRow(1)
        editor.table.append_rows(1)
        assert editor.numbers.text() == "Basal joints B1–B2"
        _accept(dialog)
        assert window.document.history.steps()[-1] == "Joint orientations"
        assert len(window.document.project.section("joints").basal_set().orientations) == 2
        after = window.document.results["wedge"].data
        # R03-03: a wedge the basal joint does not touch says in its codes which basal joints give it
        tried = {row for w in after["wedges"] for row, _ in w["block_codes"]} | {s["basal"] for s in after["skipped"]}
        assert after != before and tried == {1, 2}
        # the sets of spec 003 did not change
        assert len(window.document.project.section("joints").families[0].orientations) == 4


# ------------------------------------------------------------ T12: the status bar (RF-5, RF-11, RF-13)


def test_the_status_bar_gives_the_minimum_fs_of_the_wedges():
    with program() as app:
        window = app.new_project()
        slot = window.status_slots["wedge"]
        assert slot.isVisible() or slot.isVisibleTo(window)
        assert slot.text() == "Wedge FS: 0.989" and slot.toolTip() == "Critical wedge: joints 1, 2"
        set_language("es")
        window = app.new_project()
        assert window.status_slots["wedge"].text() == "FS cuña: 0.989"


def test_with_no_wedge_the_status_bar_says_so_and_why():
    with program() as app:
        window = app.new_project()
        got = window.run("joints_get")["joints"]
        families = got["families"]
        families[0]["orientations"] = [o for i, o in enumerate(families[0]["orientations"]) if i != 1]
        window.apply_joints("joint_orientations_set", {"families": families})
        slot = window.status_slots["wedge"]
        assert slot.text() == "Wedge: no wedge is formed"
        assert slot.toolTip().startswith("Joints 1 and ") and "does not daylight" in slot.toolTip()
        set_language("es")
        window = app.new_project()
        window.apply_joints("joint_orientations_set", {"families": families})
        assert window.status_slots["wedge"].text() == "Cuña: no se forma ninguna cuña"
        assert "no aflora en la cara del talud" in window.status_slots["wedge"].toolTip()


def test_a_result_out_of_date_is_not_shown():
    with program() as app:
        app.set_auto_compute(False)
        try:
            window = app.new_project()
            window.recompute()
            assert window.status_slots["wedge"].isVisibleTo(window)
            window.apply_settings({"design_fs": 1.2})
            assert not window.status_slots["wedge"].isVisibleTo(window)
        finally:
            app.set_auto_compute(True)


# ------------------------------------------------------------ T13: language, theme and size


def test_the_pages_and_the_basal_joint_set_read_in_spanish_and_fit_in_both_themes():
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtWidgets import QApplication

    # off screen without a folder of fonts Qt draws the text with an icon font, three times wider: the
    # size is measured only with a text font (as the tests of spec 003)
    fonts = any(not any(mark in family.lower() for mark in ("icon", "awesome", "phosphor"))
                for family in QFontDatabase.families())
    with program() as app:
        for theme in ("light", "dark"):
            app.change_theme(theme)
            set_language("es")
            window = app.new_project()
            window.apply_settings({"wedge_shape": "basal_joint"})
            dialog = _settings(window)
            assert [dialog.tree.topLevelItem(i).text(0) for i in range(dialog.tree.topLevelItemCount())] == [
                "Unidades", "Análisis", "Cuña", "Vuelco", "Estadística", "Norma de diseño"]  # 006, 012
            page = dialog.page("Wedge")
            assert page.sockets.text() == "Incluir cuñas de encaje" and page.shape.currentText() == "Junta basal"
            assert not fonts or (dialog.sizeHint().width() <= 1366 and dialog.sizeHint().height() <= 728)
            dialog.reject()
            dialog = _orientations(window)
            assert dialog.editor.list.item(1).text() == "Familia basal"
            hint = dialog.sizeHint()
            assert not fonts or (hint.width() <= 1366 and hint.height() <= 728), hint
            dialog.reject()
            assert themes.current_theme(QApplication.instance()) == theme
