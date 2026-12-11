# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 006, RF-1, RF-20, RF-21: the toppling failure in the window, off screen: the page «Project Settings >
Toppling» and the status bar.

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


# ------------------------------------------------------------ T8: the page «Toppling» (RF-1)


def test_the_block_generation_opens_with_the_project_and_is_one_step():
    with program() as app:
        window = app.new_project()
        dialog = _settings(window)
        page = dialog.page("Toppling")
        combo = page.generation
        assert combo.currentData() == "equal_area" and combo.isEnabled()
        assert [combo.itemData(i) for i in range(combo.count())] == ["equal_area", "goodman_bray"]
        assert [combo.itemText(i) for i in range(combo.count())] == ["Equal area", "Goodman and Bray"]
        combo.setCurrentIndex(combo.findData("goodman_bray"))
        _accept(dialog)
        assert window.document.history.steps() == ["Project settings"]
        assert window.document.project.section("settings").block_generation == "goodman_bray"
        assert window.document.results["toppling"].data["generation"] == "goodman_bray"
        dialog = _settings(window)
        assert dialog.page("Toppling").generation.currentData() == "goodman_bray"
        dialog.reject()


def test_the_block_generation_is_grey_without_the_toppling_analysis_and_says_why():
    with program() as app:
        window = app.new_project()
        dialog = _settings(window)
        box = dialog.page("Analysis").boxes["toppling"]
        combo = dialog.page("Toppling").generation
        box.setChecked(False)
        assert not combo.isEnabled()
        assert combo.toolTip() == "Only the toppling analysis uses it: tick «Toppling» in «Analysis»"
        assert combo.property("disabled_reason") == combo.toolTip()
        box.setChecked(True)
        assert combo.isEnabled() and combo.property("disabled_reason") == ""
        dialog.reject()
        window.apply_settings({"analyses": {"toppling": False}})
        dialog = _settings(window)
        assert not dialog.page("Toppling").generation.isEnabled()  # it opens grey too
        dialog.reject()


def test_the_block_generation_is_kept_as_a_default_and_restored_to_the_factory():
    with program() as app:
        dialog = _settings(app.new_project())
        page = dialog.page("Toppling")
        page.generation.setCurrentIndex(page.generation.findData("goodman_bray"))
        dialog.make_default.trigger()
        dialog.reject()
        new = app.new_project()
        assert new.document.project.section("settings").block_generation == "goodman_bray"
        dialog = _settings(new)
        dialog.restore.trigger()
        assert dialog.page("Toppling").generation.currentData() == "equal_area"
        dialog.reject()
        assert app.new_project().document.project.section("settings").block_generation == "equal_area"


def test_the_defaults_kept_before_the_toppling_still_apply_with_the_toppling_active():
    """A default stored by a version that did not know the toppling keeps its values; the new analysis comes
    active."""

    import json

    from ogr_suprablock.gui import app as app_module

    with program() as app:
        stored = {"units": "imperial_psf", "settings": {"analyses": {"wedge": True, "planar": False}}}
        app._set(app_module.DEFAULTS_KEY, json.dumps(stored))
        settings = app.new_project().document.project.section("settings")
        assert dict(settings.analyses) == {"wedge": True, "planar": False, "toppling": True}


# ------------------------------------------------------------ T9: the status bar (RF-20, RF-21)


def test_the_status_bar_gives_the_minimum_fs_of_the_toppling_after_the_planar():
    with program() as app:
        window = app.new_project()
        slot = window.status_slots["toppling"]
        assert slot.text() == "Toppling FS: 0.850"
        assert slot.toolTip() == "Critical toppling joint: 4; blocks: 6 toppling, 2 sliding, 1 stable"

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
        assert slots[:3] == [window.status_slots["wedge"], window.status_slots["planar"], slot]


def test_with_no_toppling_block_the_status_bar_says_so_and_why():
    with program() as app:
        window = app.new_project()
        window.apply_slope("slope_geometry_set", {"base": {"inclination": 70.0}})
        slot = window.status_slots["toppling"]
        assert slot.text() == "Toppling: no toppling block is formed"
        assert slot.toolTip().startswith("Joint 1: its dip direction") and "lateral limits" in slot.toolTip()
        set_language("es")
        window.refresh()
        assert slot.text() == "Vuelco: no se forma ningún bloque de vuelco"
        assert "límites laterales" in slot.toolTip()


def test_the_status_bar_says_a_limit_and_the_standard():
    with program() as app:
        window = app.new_project()
        properties = window.run("joints_get")["joints"]["properties"]
        properties[0]["parameters"]["mohr_coulomb"] = [0.0, 0.0, 0.0]  # no friction: everything slides at 0.1
        window.apply_joints("joint_properties_set", {"properties": properties})
        slot = window.status_slots["toppling"]
        assert slot.text() == "Toppling FS: ≤ 0.100"
        assert "kept between 0.1 and 25" in slot.toolTip()
        properties[0]["parameters"]["mohr_coulomb"] = [0.0, 35.0, 0.0]
        window.apply_joints("joint_properties_set", {"properties": properties})
        window.apply_settings({"design_standard": {"name": "eurocode_7_da1_c2", "predefined": True,
                                                   "factors": list(STANDARDS["eurocode_7_da1_c2"].factors)}})
        assert slot.text().startswith("Toppling FS: 0.") and slot.text().endswith(" (over-design factor)")
        set_language("es")
        window.refresh()
        assert slot.text().startswith("FS vuelco: ") and slot.text().endswith(" (factor de sobredimensionamiento)")


# ------------------------------------------------------------ T10: language, theme and size


def test_the_toppling_page_and_the_status_bar_read_in_spanish_and_fit_in_both_themes():
    from PySide6.QtGui import QFontDatabase
    from PySide6.QtWidgets import QApplication

    from ogr_ui import themes

    # off screen without a folder of fonts Qt draws the text with an icon font, three times wider: the size
    # is measured only with a text font (as the tests of specs 003 to 005)
    fonts = any(not any(mark in family.lower() for mark in ("icon", "awesome", "phosphor"))
                for family in QFontDatabase.families())
    with program() as app:
        for theme in ("light", "dark"):
            app.change_theme(theme)
            set_language("es")
            window = app.new_project()
            window.apply_settings({"block_generation": "goodman_bray"})
            dialog = _settings(window)
            page = dialog.page("Toppling")
            assert page.generation.currentText() == "Goodman y Bray"
            assert dialog.page("Analysis").boxes["toppling"].text() == "Vuelco"
            assert not fonts or (dialog.sizeHint().width() <= 1366 and dialog.sizeHint().height() <= 728)
            dialog.page("Analysis").boxes["toppling"].setChecked(False)
            assert page.generation.toolTip() == "Solo la usa el análisis de vuelco: marca «Vuelco» en «Análisis»"
            dialog.reject()
            slots = [window.status_slots[k] for k in ("wedge", "planar", "toppling")]
            assert slots[2].text().startswith("FS vuelco: ")
            width = sum(s.sizeHint().width() for s in slots)
            assert not fonts or width < 1366 * 2 // 3, width  # the three minimum FS leave room for the rest
            assert themes.current_theme(QApplication.instance()) == theme
