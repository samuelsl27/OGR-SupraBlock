# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 003, RF-24, RF-7, RF-20 (B3): the panel of the joint orientations, off screen."""

from __future__ import annotations

from _gui import program, qapp
from PySide6.QtCore import Qt

from ogr_ui.i18n import set_language


def _texts(panel, column: int) -> list[str]:
    return [panel.table.item(row, column).text() for row in range(panel.table.rowCount())]


def test_the_panel_shows_every_orientation_with_its_number_and_set():
    with program() as app:
        window = app.new_project()
        panel = window.joint_panel
        assert not panel.isHidden() and window.actions_by_key["show_joint_panel"].isChecked()
        assert _texts(panel, 0) == ["1", "2", "3", "4"]
        assert _texts(panel, 1) == ["Joint set 1"] * 4
        assert _texts(panel, 2) == ["45", "70", "30", "60"] and _texts(panel, 3) == ["125", "225", "185", "5"]
        editable = panel.table.item(0, 2).flags() & Qt.ItemFlag.ItemIsEditable
        assert editable and not panel.table.item(0, 0).flags() & Qt.ItemFlag.ItemIsEditable


def test_a_change_in_the_panel_is_one_step_and_undo_brings_it_back():
    with program() as app:
        window = app.new_project()
        panel = window.joint_panel
        panel.apply(3, dip=35.0)
        qapp().processEvents()
        assert window.document.history.steps() == ["Joint orientation"]
        assert _texts(panel, 2)[2] == "35"
        window.do_undo()
        qapp().processEvents()
        assert _texts(panel, 2)[2] == "30"


def test_the_box_of_a_cell_applies_what_is_written():
    with program() as app:
        window = app.new_project()
        panel = window.joint_panel
        index = panel.table.model().index(1, 3)
        delegate = panel.table.itemDelegate()
        editor = delegate.createEditor(panel.table.viewport(), None, index)
        delegate.setEditorData(editor, index)
        assert editor.value() == 225.0 and editor.singleStep() == 1.0 and editor.maximum() == 360.0
        editor.stepBy(1)  # the arrow: one degree
        delegate.setModelData(editor, panel.table.model(), index)
        qapp().processEvents()
        assert window.document.project.section("joints").families[0].orientations[1].dip_direction == 226.0
        assert window.document.history.steps() == ["Joint orientation"]


def test_the_joints_of_a_set_out_of_the_analysis_are_grey_and_say_why():
    with program() as app:
        window = app.new_project()
        families = window.run("joints_get")["joints"]["families"]
        second = dict(families[0], key="new", name="Cross", included=False)
        window.run("joint_orientations_set", families=families + [second], compute=False)
        window.changed()
        panel = window.joint_panel
        assert _texts(panel, 0) == [str(n) for n in range(1, 9)]
        item = panel.table.item(5, 2)
        assert not item.flags() & Qt.ItemFlag.ItemIsEditable
        assert item.toolTip() == "Not in the analysis: its joints are not tried"


def test_the_panel_hides_and_shows_from_the_view_menu_and_reads_in_spanish():
    with program() as app:
        window = app.new_project()
        action = window.actions_by_key["show_joint_panel"]
        action.trigger()
        assert window.joint_panel.isHidden() and not action.isChecked()
        action.trigger()
        assert not window.joint_panel.isHidden()
        set_language("es")
        window = app.new_project()
        panel = window.joint_panel
        assert panel.windowTitle() == "Juntas" and _texts(panel, 1) == ["Familia 1"] * 4
        headers = [panel.table.horizontalHeaderItem(i).text() for i in range(4)]
        assert headers == ["Junta", "Familia", "Buzamiento (°)", "Dirección de buzamiento (°)"]
