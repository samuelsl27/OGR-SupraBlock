# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 007, RF-13, RF-18 to RF-21: the phreatic surface in the window (its table, its three orders in the menu
«Slope» and their state) and the note of the status bar without a surface, off screen."""

from __future__ import annotations

import math

from _gui import folder, program, qapp
from PySide6.QtWidgets import QDialogButtonBox

from ogr_ui.i18n import set_language
from ogr_ui.testing import commands, menus
from ogr_suprablock.gui.water_dialogs import read_points

ORDERS = ["Add Phreatic Surface…", "Edit Phreatic Surface…", "Delete Phreatic Surface"]


def _orders(window) -> list[str]:
    return [a.text() for a in window.menus["slope"].actions() if not a.isSeparator()]


def _ok(dialog):
    return dialog.buttons.button(QDialogButtonBox.StandardButton.Ok)


# ------------------------------------------------------------ T11: the orders and their state (RF-21)


def test_the_three_orders_are_in_the_slope_menu_and_the_search_finds_them():
    with program() as app:
        window = app.new_project()
        assert _orders(window) == ["Geometry…", "Properties…"] + ORDERS
        assert menus.unreachable(window, window.actions_by_key) == []
        assert menus.silent_disabled(window, window.actions_by_key) == []
        assert "Add Phreatic Surface…" in commands.names(commands.find(window, "phreatic"))
        set_language("es")
        window = app.new_project()
        assert _orders(window)[2:] == ["Añadir superficie freática…", "Editar superficie freática…",
                                       "Borrar superficie freática"]


def test_without_a_surface_edit_and_delete_are_off_and_with_one_add_is():
    """RF-21, B6: each order off says why."""

    with program() as app:
        window = app.new_project()
        actions = window.actions_by_key
        assert actions["phreatic_add"].isEnabled()
        for key in ("phreatic_edit", "phreatic_delete"):
            assert not actions[key].isEnabled() and "no phreatic surface" in actions[key].statusTip()
        window.run("phreatic_surface_set", points=[[-10.0, -5.0], [15.0, -5.0]], compute=False)
        window.changed()
        assert not actions["phreatic_add"].isEnabled() and "Edit Phreatic Surface" in actions["phreatic_add"].statusTip()
        assert actions["phreatic_edit"].isEnabled() and actions["phreatic_delete"].isEnabled()


# ------------------------------------------------------------ T11: the table (RF-18, RF-19)


def test_add_opens_two_points_at_the_elevation_of_the_groundwater_and_ok_puts_the_surface():
    """RF-18: from the toe of the slope to one height of the slope behind the crest, at the elevation of the
    groundwater; OK is one step «Phreatic surface». From spec 010 (RF-26) «Add» draws on the 2D section and «t»
    opens this table."""

    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    with program() as app:
        window = app.new_project()
        window.run("slope_properties_set", water={"groundwater": {"method": "water_surface", "elevation": -4.0}},
                   compute=False)
        window.do_phreatic_add()
        tab = window.views.active_tab()
        assert tab is not None and tab.section.drawing == []
        QTest.keyClick(tab.section, Qt.Key.Key_T)
        dialog = window.water_dialog
        toe = -15.0 / math.tan(math.radians(65.0))
        points = dialog.editor.points()
        # review R01-18, RF-3: the toe the program computes, with the decimals of the coordinates (2)
        assert len(points) == 2 and points[0][0] == round(toe, 2) and points[1] == (15.0, -4.0)
        assert points[0][1] == -4.0 and _ok(dialog).isEnabled()
        dialog.accept()
        qapp().processEvents()
        water = window.document.project.section("water")
        assert len(water.phreatic_surface) == 2 and window.document.history.steps()[-1] == "Phreatic surface"


def test_edit_takes_pasted_text_and_a_file_and_says_what_is_wrong():
    """RF-19, RF-3, B8: the table takes the points of a text (a header line is skipped) and of a CSV file; x that does
    not grow, one point, or a cell that is not a number grey OK with the reason."""

    assert read_points("x\tz\n-10\t-5\n15\t-5\n") == [(-10.0, -5.0), (15.0, -5.0)]
    assert read_points("-10;-5,5\n15;-5") == [(-10.0, -5.5), (15.0, -5.0)]
    assert read_points("x,z\n-10,-5\n15,-5") == [(-10.0, -5.0), (15.0, -5.0)]
    with program() as app:
        window = app.new_project()
        window.run("phreatic_surface_set", points=[[-10.0, -5.0], [15.0, -5.0]], compute=False)
        window.changed()
        window.do_phreatic_edit()
        dialog = window.water_dialog
        editor = dialog.editor
        assert editor.points() == [(-10.0, -5.0), (15.0, -5.0)]
        editor.take_text("0 1\n0 2\n")
        qapp().processEvents()
        assert not _ok(dialog).isEnabled() and "greater than" in editor.reason.text()
        editor.take_text("3 1\n")
        assert not _ok(dialog).isEnabled() and "two points" in editor.reason.text()
        editor.set_points([(0.0, 1.0), (5.0, 2.0)])
        editor.table.item(1, 0).setText("five")
        qapp().processEvents()
        assert not _ok(dialog).isEnabled() and "Row 2" in editor.reason.text()
        with folder() as where:
            path = where / "surface.csv"
            path.write_text("x,z\n-20,-8\n0,-6\n30,-6\n", encoding="utf-8")
            editor.import_from(str(path))
        assert editor.points() == [(-20.0, -8.0), (0.0, -6.0), (30.0, -6.0)] and _ok(dialog).isEnabled()
        editor.add_row()
        assert editor.points()[-1] == (31.0, -6.0)
        editor.table.selectRow(3)
        editor.delete_rows()
        dialog.accept()
        qapp().processEvents()
        assert window.document.project.section("water").phreatic_surface == ((-20.0, -8.0), (0.0, -6.0), (30.0, -6.0))


def test_delete_needs_no_confirmation_and_undo_brings_the_surface_back():
    """RF-20, B9."""

    with program() as app:
        window = app.new_project()
        window.run("phreatic_surface_set", points=[[-10.0, -5.0], [15.0, -5.0]], compute=False)
        window.changed()
        window.do_phreatic_delete()
        assert window.document.project.section("water").phreatic_surface == ()
        assert window.document.history.steps()[-1] == "Delete phreatic surface"
        window.do_undo()
        assert len(window.document.project.section("water").phreatic_surface) == 2


# ------------------------------------------------------------ T12: the status bar (RF-13)


def test_the_status_bar_says_the_surface_that_is_missing():
    with program() as app:
        window = app.new_project()
        window.run("slope_properties_set", water={"groundwater": {"method": "water_surface"}}, compute=False)
        window.changed()
        assert "Missing phreatic surface" in window.notes_label.text() and window.notes_label.isVisibleTo(window)
        window.run("phreatic_surface_set", points=[[-10.0, -5.0], [15.0, -5.0]], compute=False)
        window.changed()
        assert "phreatic" not in window.notes_label.text()
        set_language("es")
        window.run("phreatic_surface_delete", compute=False)
        window = app.new_project()
        window.run("slope_properties_set", water={"groundwater": {"method": "water_surface"}}, compute=False)
        window.changed()
        assert "Falta la superficie freática" in window.notes_label.text()
