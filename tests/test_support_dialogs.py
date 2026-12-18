# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 009, RF-4, RF-7, RF-9, RF-10, RF-12, RF-14 to RF-18, RF-23: the menu «Support», its four dialogs, the box of
the force couple and the status bar, off screen. The dialogs are opened as the window opens them and driven through
their widgets; their values go through the API (RF-24)."""

from __future__ import annotations

from _gui import program, qapp
from PySide6.QtWidgets import QDialogButtonBox

from ogr_suprablock.gui.project_settings import ProjectSettingsDialog


def _type(box, text: str) -> None:
    box.lineEdit().selectAll()
    box.lineEdit().insert(text)
    qapp().processEvents()


def _ok(dialog) -> None:
    dialog.buttons.button(QDialogButtonBox.Ok).click()
    qapp().processEvents()


def test_the_menu_support_has_its_four_actions_in_order():
    """RF-23, rule 3: the four dialogs in «Support», in the command search by their English names; and, after the
    spot bolts, placing one with a click (review R01-25, RF-8); after the properties, their statistics (review R01-31,
    RF-4: grey but in a probabilistic analysis)."""

    with program() as app:
        window = app.new_project()
        texts = [a.text() for a in window.menus["support"].actions() if not a.isSeparator()]
        assert texts == ["Bolt Properties…", "Bolt Statistics…", "Bolt Patterns…", "Spot Bolts…", "Place Spot Bolt",
                         "Shotcrete…"]
        for key in ("bolt_properties", "bolt_patterns", "spot_bolts", "place_spot_bolt", "shotcrete"):
            assert window.actions_by_key[key].isEnabled()
        assert not window.actions_by_key["bolt_statistics"].isEnabled()


def test_the_bolt_properties_are_edited_with_the_common_editor_and_one_in_use_says_who():
    """RF-4: the editor of OGR-CoreBlock 016b over the properties of the project; one in use cannot be deleted and says
    who uses it; OK makes one step «Bolt properties»."""

    with program() as app:
        window = app.new_project()
        window.run("bolt_patterns_set", compute=False, patterns=[{}])
        window.do_bolt_properties()
        dialog = window.support_dialog
        page = dialog.editor
        editor = page.editor
        assert [item.key for item in editor.values()] == ["b1"]
        assert "bolt patterns 1" in " ".join(editor.kind_reason_texts().values())
        editor.add()
        qapp().processEvents()
        _ok(dialog)
        support = window.document.project.section("support")
        assert len(support.bolt_properties) == 2 and window.document.history.steps()[-1] == "Bolt properties"


def test_the_shotcrete_is_grey_until_its_box_is_ticked_and_says_it_is_not_for_the_toppling():
    """RF-10, RF-12, B6: its data off saying why without the box; the note of the toppling; one step «Shotcrete»."""

    with program() as app:
        window = app.new_project()
        window.do_shotcrete()
        dialog = window.support_dialog
        page = dialog.editor
        assert not page.editor.isEnabled() and "Tick" in page.editor.toolTip()
        assert page.note.text().startswith("Shotcrete is not applied to the toppling")
        page.apply.setChecked(True)
        qapp().processEvents()
        assert page.editor.isEnabled()
        _type(page.editor.thickness, "0.2")
        _ok(dialog)
        shotcrete = window.document.project.section("support").shotcrete
        assert shotcrete.apply and shotcrete.thickness == 0.2
        assert window.document.history.steps() == ["Shotcrete"]


def test_a_pattern_is_added_edited_and_its_greys_say_why():
    """RF-5, RF-7, RF-15, RF-18, B6: add a pattern; the trend and plunge are off with the normal orientation; the
    spacings off while optimizing; the ratio off with the square; with two patterns the optimization is off; a bad
    datum keeps OK off with its reason."""

    with program() as app:
        window = app.new_project()
        window.do_bolt_patterns()
        dialog = window.support_dialog
        editor = dialog.editor
        assert not editor.detail.isEnabled()
        editor.add()
        qapp().processEvents()
        assert editor.detail.isEnabled() and not editor.trend.isEnabled()
        assert "Normal to the face" in editor.trend.toolTip()
        editor.orientation.setCurrentIndex(editor.orientation.findData("trend_plunge"))
        qapp().processEvents()
        assert editor.trend.isEnabled()
        _type(editor.trend, "225")
        _type(editor.plunge, "15")
        _type(editor.boxes["horizontal_spacing"], "2")
        _type(editor.boxes["vertical_spacing"], "0")
        assert dialog.buttons.button(QDialogButtonBox.Ok).isEnabled() is False
        _type(editor.boxes["vertical_spacing"], "2")
        assert not editor.boxes["interval"].isEnabled()
        editor.optimize.setChecked(True)
        qapp().processEvents()
        assert not editor.boxes["horizontal_spacing"].isEnabled() and editor.boxes["interval"].isEnabled()
        assert not editor.boxes["ratio"].isEnabled() and "square" in editor.boxes["ratio"].toolTip()
        editor.optimize.setChecked(False)
        editor.add()
        qapp().processEvents()
        assert not editor.optimize.isEnabled() and "Only one" in editor.optimize.toolTip()
        editor.delete()
        qapp().processEvents()
        _ok(dialog)
        [pattern] = window.document.project.section("support").patterns
        assert (pattern.trend, pattern.plunge, pattern.horizontal_spacing, pattern.vertical_spacing) == \
            (225.0, 15.0, 2.0, 2.0)
        assert window.document.history.steps() == ["Bolt patterns"]


def test_a_spot_bolt_is_added_with_its_position():
    """RF-9: the list of the spot bolts and the form of the one chosen; one step «Spot bolts»."""

    with program() as app:
        window = app.new_project()
        window.do_spot_bolts()
        dialog = window.support_dialog
        editor = dialog.editor
        editor.add()
        qapp().processEvents()
        _type(editor.boxes["horizontal"], "-3")
        _type(editor.boxes["vertical"], "4.5")
        _ok(dialog)
        [spot] = window.document.project.section("support").spot_bolts
        assert (spot.horizontal, spot.vertical) == (-3.0, 4.5)
        assert window.document.history.steps() == ["Spot bolts"]


def test_the_box_of_the_force_couple_is_grey_without_bolts():
    """RF-14, rule 7: «Internal bolts act as a force couple» does nothing without bolts: grey saying why; with bolts it
    is on and «Project settings» keeps it."""

    with program() as app:
        window = app.new_project()
        settings = {**window.run("settings_get"), "has_bolts": False}
        dialog = ProjectSettingsDialog(window, settings, lambda values: None, lambda: None)
        page = dialog.page("Toppling")
        assert not page.couple.isEnabled() and "Support" in page.couple.toolTip()
        dialog.deleteLater()
        window.run("spot_bolts_set", compute=False, bolts=[{}])
        window.do_project_settings()
        dialog = window.settings_dialog
        page = dialog.page("Toppling")
        assert page.couple.isEnabled()
        page.couple.setChecked(True)
        dialog.accept()
        qapp().processEvents()
        assert window.document.project.section("settings").bolt_force_couple


def test_the_status_bar_shows_the_optimized_spacing():
    """RF-16: «Bolt pattern spacing: Sh × Sv m» while a pattern is optimized; the search runs in the background with
    the others of the window (here it is quick)."""

    with program() as app:
        window = app.new_project()
        window.run("bolt_patterns_set", compute=False, patterns=[{"optimize": True}])
        window.recompute()
        qapp().processEvents()
        slot = window.status_slot("support")
        assert slot.isVisible() or slot.text().startswith("Bolt pattern spacing:")
        assert slot.text().startswith("Bolt pattern spacing:") and slot.text().endswith(" m")
