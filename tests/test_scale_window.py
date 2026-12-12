# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015 in the window, off screen: the two orders and their grey (RF-1, RF-7, RF-14), the dialog of the filter and
its effect on the model (RF-1, RF-6), the status bar (RF-3), the dialog of the scaling with its rows and «Maximize»
(RF-7 to RF-9, RF-13), the table with the blocks excluded and the message of RF-5 (RF-4, RF-5), in English and
Spanish."""

from __future__ import annotations

from dataclasses import replace

from _gui import program, qapp
from PySide6.QtWidgets import QLabel

from ogr_ui.i18n import set_language
from ogr_ui.testing import menus

from ogr_suprablock.core.bench.model import Bench, Persistence
from ogr_suprablock.core.modes.model import ModeFilter


def _filter_editor(window):
    from ogr_suprablock.gui.scale.filter_dialog import ModeFilterEditor

    dialog = window.do_mode_filter()
    return dialog, dialog.findChild(ModeFilterEditor)


def _scale_editor(window):
    from ogr_suprablock.gui.scale.scale_dialog import ScaleEditor

    dialog = window.do_scale_block()
    return dialog, dialog.findChild(ScaleEditor)


def test_the_orders_are_in_the_menu_and_say_why_they_are_grey():
    """RF-1, RF-7, RF-14 and B6: «Scale Block…» only for the wedge or the planar view, and not while the persistence
    acts; «Failure Mode Filter…» always."""

    with program() as app:
        window = app.new_project()
        texts = menus.menu_texts(window)
        assert {"Scale Block…", "Failure Mode Filter…"} <= texts
        assert window.actions_by_key["mode_filter"].isEnabled()
        window.views.activate("wedge")
        assert window.actions_by_key["scale_block"].isEnabled()
        window.views.activate("toppling")
        action = window.actions_by_key["scale_block"]
        assert not action.isEnabled() and "wedge" in action.statusTip()
        window.views.activate("planar")
        assert action.isEnabled()
        project = window.document.project
        project = project.with_section("settings", replace(project.section("settings"), probabilistic=True))
        window.document.edit("Persistence", project.with_section("bench", Bench(Persistence(active=True))))
        window.changed()
        assert not action.isEnabled() and "persistence" in action.statusTip()
        assert menus.silent_disabled(window, window.actions_by_key) == []


def test_the_filter_dialog_applies_one_step_and_the_status_bar_says_it():
    """RF-1, RF-3, RF-6: the options grey until «Apply» is ticked, the basal ones without a basal joint; one step of the
    history; the status bar names what it excludes; «Select All»; the note of the toppling."""

    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        dialog, editor = _filter_editor(window)
        assert not editor.options["joint_1"].isEnabled() and "Apply" in editor.options["joint_1"].property(
            "disabled_reason")
        editor.applied.setChecked(True)
        assert editor.options["joint_1"].isEnabled() and not editor.options["basal"].isEnabled()
        assert "basal" in editor.options["basal"].property("disabled_reason")
        assert "infinite factor of safety" in editor.options["stable"].toolTip()  # B11
        assert "toppling has no failure mode filter" in " ".join(w.text() for w in editor.findChildren(QLabel))
        editor.options["both"].setChecked(False)
        editor.options["upslope"].setChecked(False)
        dialog.accept()
        assert window.document.project.section("mode_filter") == ModeFilter(applied=True, both=False, upslope=False)
        assert window.document.history.steps()[-1] == "Mode filter"
        slot = window.status_slot("mode_filter")
        assert not slot.isHidden() and "sliding on joints 1 and 2" in slot.text() and "upslope" in slot.text()
        dialog, editor = _filter_editor(window)
        editor.select_all.click()
        assert all(box.isChecked() for box in editor.options.values())
        dialog.accept()
        assert window.status_slot("mode_filter").isHidden()  # applied with all ticked: not said («Casos límite»)


def test_the_scale_dialog_scales_the_block_and_maximize_brings_it_back():
    """RF-7, RF-8, RF-13: the rows of the wedge with the current values of the block in view, the crack and basal rows
    grey; ticking a trace length and applying scales the wedge in one step; «Maximize» clears it."""

    with program() as app:
        window = app.new_project()
        window.views.activate("wedge")
        dialog, editor = _scale_editor(window)
        assert list(editor.ticks) == ["trace_length.joint_1", "trace_length.joint_2", "trace_length.tension_crack",
                                      "trace_length.basal", "persistence.joint_1", "persistence.joint_2",
                                      "persistence.tension_crack", "persistence.basal", "volume", "weight"]
        assert editor.currents["trace_length.joint_1"].text().startswith("20.95")
        assert not editor.ticks["trace_length.tension_crack"].isEnabled()
        assert "tension crack" in editor.ticks["trace_length.tension_crack"].property("disabled_reason")
        assert not editor.boxes["volume"].isEnabled()  # until it is ticked
        assert not editor.maximize_button.isEnabled()
        editor.ticks["trace_length.joint_1"].setChecked(True)
        editor.boxes["trace_length.joint_1"].set_internal(10.0)
        assert editor.invalid_reason() == ""
        dialog.apply()
        assert window.document.project.section("scale").wedge.active() == {"trace_length.joint_1": 10.0}
        assert window.document.history.steps()[-1] == "Scale block"
        wedge = window.views.current("wedge")["wedges"][0]
        assert wedge["scaling_by"] == "trace_length.joint_1" and wedge["scaling"] < 0.5
        assert editor.currents["trace_length.joint_1"].text().startswith("10.00")  # the dialog follows the result
        assert editor.maximize_button.isEnabled()
        editor.maximize_button.click()
        assert window.document.project.section("scale").wedge.active() == {}
        assert window.views.current("wedge")["wedges"][0]["scaling"] == 1.0
        dialog.reject()


def test_the_scale_dialog_of_the_planar_failure():
    """RF-9: the persistence of the plane and of the crack (grey without one), the volume and the weight."""

    with program() as app:
        window = app.new_project()
        window.views.activate("planar")
        dialog, editor = _scale_editor(window)
        assert list(editor.ticks) == ["persistence.joint", "persistence.tension_crack", "volume", "weight"]
        assert editor.ticks["persistence.joint"].text().startswith("Failure plane [30/185]")
        assert not editor.ticks["persistence.tension_crack"].isEnabled()
        editor.ticks["volume"].setChecked(True)
        editor.boxes["volume"].set_internal(0.0)
        assert editor.invalid_reason() != ""  # 0 is refused in line («Casos límite»)
        dialog.reject()


def test_the_table_shows_the_blocks_excluded_and_the_view_says_the_filter():
    """RF-4, RF-5: the box appears only when the filter leaves blocks out; the excluded row in italics with its mode,
    not chosen for the views; the message of the table and of the view is that of the filter."""

    with program() as app:
        window = app.new_project()
        window.views.activate("planar")
        table = window.views.table
        assert table.show_excluded.isHidden()
        window.apply_mode_filter({"applied": True, "joint_1": False})
        window.views.activate("planar")
        assert not table.show_excluded.isHidden()
        assert table.message.text() == "The mode filter excludes every block"
        assert window.views._message("planar") == "The mode filter excludes every block"
        assert window.views._title("planar") == "Planar: the mode filter excludes every block"
        assert window.status_slot("planar").text() == "Planar: the mode filter excludes every block"
        assert table.model.rowCount() == 0
        table.show_excluded.setChecked(True)
        assert table.model.rowCount() == 1 and table.model.is_excluded(0)
        model = table.model
        index = model.index(0, model.columnCount() - 1)
        from PySide6.QtCore import Qt

        assert model.data(index) == "Sliding on joint 1 only"
        assert model.data(index, Qt.ItemDataRole.FontRole).italic()
        chosen = []
        table.chosen.connect(chosen.append)
        table.view.selectRow(0)
        assert chosen == []


def test_the_dialogs_read_in_spanish():
    """Rule 2: the dialogs of the filter and of the scaling in Spanish."""

    with program() as app:
        app.new_project()
        app.change_language("es")
        try:
            [window] = app.windows()
            window.views.activate("wedge")
            dialog, editor = _filter_editor(window)
            assert editor.applied.text() == "Aplicar el filtro de modos"
            assert dialog.windowTitle() == "Filtro de modos de rotura"
            dialog.reject()
            dialog, editor = _scale_editor(window)
            assert dialog.windowTitle() == "Escalar bloque: cuña"
            assert editor.maximize_button.text() == "Bloque máximo"
            dialog.reject()
            qapp().processEvents()
        finally:
            app.change_language("en")
            set_language("en")
