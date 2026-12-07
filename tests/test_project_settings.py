# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-5, RF-23 to RF-27: «Project Settings» and «Defaults…»."""

from __future__ import annotations

from _fakes import PLANAR, WEDGE, analyses
from _gui import program, qapp
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from ogr_ui.i18n import set_language
from ogr_suprablock.api import units


def _dialog(window):
    window.do_project_settings()
    return window.settings_dialog


def test_without_analyses_there_is_no_analysis_page():
    with analyses():
        with program() as app:
            dialog = _dialog(app.new_project())
            assert [p.title for p in dialog.pages] == ["Units"]
            dialog.reject()


def test_the_units_page_lists_the_six_systems_and_what_they_give():
    with program() as app:
        dialog = _dialog(app.new_project())
        page = dialog.page("Units")
        assert [page.system.itemData(i) for i in range(page.system.count())] == list(units.UNIT_KEYS)
        assert page.system.currentData() == "metric_kpa" and "Length: m" in page.units.text()
        page.system.setCurrentIndex(page.system.findData("imperial_psf"))
        assert "Length: ft" in page.units.text() and "Stress: psf" in page.units.text()
        dialog.reject()


def test_unticking_every_analysis_is_not_accepted_and_says_why():
    with analyses(WEDGE, PLANAR):
        with program() as app:
            window = app.new_project()
            dialog = _dialog(window)
            page = dialog.page("Analysis")
            assert [b.text() for b in page.boxes.values()] == ["Wedge", "Planar"]
            for box in page.boxes.values():
                box.setChecked(False)
            assert not dialog.ok.isEnabled() and "at least one analysis must be active" in dialog.ok.toolTip()
            assert "at least one analysis" in page.warning.text()
            dialog.accept()
            assert dialog.isVisible() and window.document.history.steps() == []
            page.boxes["planar"].setChecked(True)
            dialog.accept()
            qapp().processEvents()
            assert window.document.history.steps() == ["Project settings"]
            assert dict(window.document.project.section("settings").analyses) == {"wedge": False, "planar": True}
            assert window.notes_label.text() == "Wedge: analysis disabled in the project settings"


def test_accepting_makes_one_step_and_changes_what_is_written():
    with program() as app:
        window = app.new_project()
        dialog = _dialog(window)
        page = dialog.page("Units")
        page.system.setCurrentIndex(page.system.findData("imperial_tons"))
        dialog.accept()
        qapp().processEvents()
        assert window.document.history.steps() == ["Project settings"]
        assert units.write(15.0, "length", window.document.project.units) == "49.21 ft"
        dialog = _dialog(window)
        dialog.accept()  # nothing changed: no step
        qapp().processEvents()
        assert window.document.history.steps() == ["Project settings"]


def test_escape_in_an_open_list_closes_only_the_list():
    with program() as app:
        dialog = _dialog(app.new_project())
        combo = dialog.page("Units").system
        combo.showPopup()
        qapp().processEvents()
        popup = combo.view()
        assert popup.isVisible()
        QTest.keyClick(popup, Qt.Key.Key_Escape)
        qapp().processEvents()
        assert not popup.isVisible() and dialog.isVisible()
        dialog.reject()


def test_the_dialog_fits_1366_by_768_in_english_and_in_spanish():
    with analyses(WEDGE, PLANAR):
        with program() as app:
            for language in ("en", "es"):
                set_language(language)
                dialog = _dialog(app.new_project())
                hint = dialog.sizeHint()
                assert hint.width() <= 1366 and hint.height() <= 728, (language, hint)
                assert dialog.width() <= 1366 and dialog.height() <= 728
                dialog.reject()


def test_defaults_are_used_by_a_new_project_and_restored_to_the_factory():
    with analyses(WEDGE, PLANAR):
        with program() as app:
            dialog = _dialog(app.new_project())
            page = dialog.page("Units")
            page.system.setCurrentIndex(page.system.findData("imperial_psf"))
            dialog.page("Analysis").boxes["wedge"].setChecked(False)
            dialog.make_default.trigger()
            dialog.reject()
            new = app.new_project()
            assert new.document.project.units == "imperial_psf"
            assert dict(new.document.project.section("settings").analyses) == {"wedge": False, "planar": True}
            dialog = _dialog(new)
            dialog.restore.trigger()
            assert dialog.page("Units").system.currentData() == "metric_kpa"
            assert all(b.isChecked() for b in dialog.page("Analysis").boxes.values())
            dialog.reject()
            assert app.user_defaults() is None
            assert app.new_project().document.project.units == "metric_kpa"
