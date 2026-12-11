# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 005, RF-14, RF-15, RF-17: the planar failure in the window, off screen: the orientation definition
in «Project Settings > Analysis» and the status bar.

The dialogs are opened as the window opens them (``open()``, never ``exec()``) and driven through their
widgets; their values go through the API."""

from __future__ import annotations

from _gui import program, qapp

from ogr_coreblock.design import STANDARDS
from ogr_ui.i18n import set_language


def _settings(window):
    window.do_project_settings()
    return window.settings_dialog


def _accept(dialog):
    dialog.accept()
    qapp().processEvents()


# ------------------------------------------------------------ T8: the orientation definition (RF-17)


def test_the_orientation_definition_opens_with_the_project_and_is_one_step():
    with program() as app:
        window = app.new_project()
        dialog = _settings(window)
        page = dialog.page("Analysis")
        combo = page.orientation
        assert combo.currentData() == "true_dip" and combo.isEnabled()
        assert [combo.itemData(i) for i in range(combo.count())] == ["true_dip", "apparent_dip"]
        assert [combo.itemText(i) for i in range(combo.count())] == ["Use true dip", "Use apparent dip"]
        combo.setCurrentIndex(combo.findData("apparent_dip"))
        _accept(dialog)
        assert window.document.history.steps() == ["Project settings"]
        assert window.document.project.section("settings").orientation_definition == "apparent_dip"
        assert window.document.results["planar"].data["orientation_definition"] == "apparent_dip"
        dialog = _settings(window)
        assert dialog.page("Analysis").orientation.currentData() == "apparent_dip"
        dialog.reject()


def test_the_orientation_definition_is_grey_without_the_planar_analysis_and_says_why():
    with program() as app:
        window = app.new_project()
        dialog = _settings(window)
        page = dialog.page("Analysis")
        page.boxes["planar"].setChecked(False)
        assert not page.orientation.isEnabled()
        assert page.orientation.toolTip() == "Only the planar analysis uses it: tick «Planar»"
        assert page.orientation.property("disabled_reason") == page.orientation.toolTip()
        page.boxes["planar"].setChecked(True)
        assert page.orientation.isEnabled() and page.orientation.property("disabled_reason") == ""
        dialog.reject()


def test_the_orientation_definition_is_kept_as_a_default_and_restored_to_the_factory():
    with program() as app:
        dialog = _settings(app.new_project())
        page = dialog.page("Analysis")
        page.orientation.setCurrentIndex(page.orientation.findData("apparent_dip"))
        dialog.make_default.trigger()
        dialog.reject()
        new = app.new_project()
        assert new.document.project.section("settings").orientation_definition == "apparent_dip"
        dialog = _settings(new)
        dialog.restore.trigger()
        assert dialog.page("Analysis").orientation.currentData() == "true_dip"
        dialog.reject()
        assert app.new_project().document.project.section("settings").orientation_definition == "true_dip"


# ------------------------------------------------------------ T9: the status bar (RF-14, RF-15)


def test_the_status_bar_gives_the_minimum_fs_of_the_planar_blocks_after_that_of_the_wedges():
    with program() as app:
        window = app.new_project()
        slot = window.status_slots["planar"]
        assert slot.text() == "Planar FS: 1.213" and slot.toolTip() == "Critical planar block: joint 3"
        assert window.status_slots["wedge"].text() == "Wedge FS: 0.989"
        def widgets(layout):
            for i in range(layout.count()):
                item = layout.itemAt(i)
                if item.widget() is not None:
                    yield item.widget()
                elif item.layout() is not None:
                    yield from widgets(item.layout())

        # each with its icon before it since spec 010 (RF-22)
        texts = [v for k, v in window.status_slots.items() if not k.endswith("_icon")]
        slots = [w for w in widgets(window.statusBar().layout()) if w in texts]
        assert slots[:2] == [window.status_slots["wedge"], slot]


def test_with_no_planar_block_the_status_bar_says_so_and_why():
    with program() as app:
        window = app.new_project()
        families = window.run("joints_get")["joints"]["families"]
        families[0]["orientations"][2]["dip"] = 70.0  # joint 3 steeper than the face; the others beyond the limits
        window.apply_joints("joint_orientations_set", {"families": families})
        slot = window.status_slots["planar"]
        assert slot.text() == "Planar: no planar block is formed"
        assert slot.toolTip().startswith("Joint 1: its dip direction") and "lateral limits" in slot.toolTip()
        set_language("es")
        window = app.new_project()
        window.apply_joints("joint_orientations_set", {"families": families})
        assert window.status_slots["planar"].text() == "Plana: no se forma ningún bloque plano"
        assert "límites laterales" in window.status_slots["planar"].toolTip()


def test_the_status_bar_says_the_apparent_dip_and_the_standard():
    with program() as app:
        window = app.new_project()
        window.apply_settings({"orientation_definition": "apparent_dip"})
        slot = window.status_slots["planar"]
        assert slot.text() == "Planar FS: 1.213 (2D equivalent)"  # joint 3 strikes as the face: the same block
        assert slot.toolTip().startswith("Critical planar block: joint 3\n") and "equivalent 2D block" in slot.toolTip()
        window.apply_settings({"design_standard": {"name": "eurocode_7_da2", "predefined": True,
                                                   "factors": list(STANDARDS["eurocode_7_da2"].factors)}})
        assert slot.text() == "Planar FS: 1.103 (2D equivalent) (over-design factor)"  # 1.2128 / 1.1
        assert "over-design factor" in slot.toolTip()
        set_language("es")
        window.refresh()
        # (the decimal comma comes with the language of the program, «change_language», not with set_language)
        assert slot.text().startswith("FS plana: 1") and slot.text().endswith(
            " (2D equivalente) (factor de sobredimensionamiento)")


def test_a_planar_block_stable_without_limit_is_said_so():
    with program() as app:
        window = app.new_project()
        # the upper face dips into the rock, so a horizontal joint 3 meets it behind the crest (RF-13)
        window.apply_slope("slope_geometry_set", {"upper_face": {"dip": 10.0, "dip_direction": 5.0}})
        families = window.run("joints_get")["joints"]["families"]
        families[0]["orientations"][2]["dip"] = 0.0
        window.apply_joints("joint_orientations_set", {"families": families})
        assert window.status_slots["planar"].text() == "Planar: stable without limit"
        set_language("es")
        window.refresh()
        assert window.status_slots["planar"].text() == "Plana: estable sin límite"


# ------------------------------------------------------------ T10: language, theme and size


def test_the_analysis_page_and_the_status_bar_read_in_spanish_and_fit_in_both_themes():
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtWidgets import QApplication

    from ogr_ui import themes

    # off screen without a folder of fonts Qt draws the text with an icon font, three times wider: the size
    # is measured only with a text font (as the tests of specs 003 and 004)
    fonts = any(not any(mark in family.lower() for mark in ("icon", "awesome", "phosphor"))
                for family in QFontDatabase.families())
    with program() as app:
        for theme in ("light", "dark"):
            app.change_theme(theme)
            set_language("es")
            window = app.new_project()
            window.apply_settings({"orientation_definition": "apparent_dip"})
            dialog = _settings(window)
            page = dialog.page("Analysis")
            assert page.orientation.currentText() == "Buzamiento aparente"
            assert [page.boxes[k].text() for k in ("wedge", "planar")] == ["Cuña", "Plana"]
            assert not fonts or (dialog.sizeHint().width() <= 1366 and dialog.sizeHint().height() <= 728)
            page.boxes["planar"].setChecked(False)
            assert page.orientation.toolTip() == "Solo la usa el análisis plano: marca «Plana»"
            dialog.reject()
            slots = [window.status_slots[k] for k in ("wedge", "planar")]
            assert slots[1].text().startswith("FS plana: ") and slots[1].text().endswith(" (2D equivalente)")
            width = sum(s.sizeHint().width() for s in slots)
            assert not fonts or width < 1366 // 2, width  # the two minimum FS leave room for the rest of the bar
            assert themes.current_theme(QApplication.instance()) == theme
