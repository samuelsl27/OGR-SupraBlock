# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 018, RF-1, RF-3, RF-4, RF-12, RF-13: the block flexure toppling in the window, off screen: the model in
«Project Settings > Toppling», the intact rock in «Slope Properties», the two ratios in «Point of Force Application»,
the colours, letters and legend of the new modes, the status bar and the new columns.

The dialogs are opened as the window opens them (``open()``, never ``exec()``) and driven through their widgets; their
values go through the API."""

from __future__ import annotations

from _gui import program, qapp

from ogr_ui.i18n import set_language

GREY = "Only the block flexure toppling uses it: choose it in «Project Settings > Toppling»"


def _type(box, text: str) -> None:
    box.lineEdit().selectAll()
    box.lineEdit().insert(text)
    qapp().processEvents()


def _flexure(window) -> None:
    window.apply_settings({"toppling_model": "block_flexure"})
    qapp().processEvents()


# ------------------------------------------------------------ the model (RF-1)


def test_the_settings_page_offers_the_model():
    with program() as app:
        window = app.new_project()
        window.do_project_settings()
        dialog = window.settings_dialog
        page = dialog.page("Toppling")
        combo = page.model
        assert [combo.itemData(i) for i in range(combo.count())] == ["block", "block_flexure"]
        assert [combo.itemText(i) for i in range(combo.count())] == ["Block toppling", "Block flexure toppling"]
        assert combo.currentData() == "block" and combo.isEnabled()
        box = dialog.page("Analysis").boxes["toppling"]
        box.setChecked(False)
        assert not combo.isEnabled()
        assert combo.property("disabled_reason") == "Only the toppling analysis uses it: tick «Toppling» in «Analysis»"
        box.setChecked(True)
        combo.setCurrentIndex(combo.findData("block_flexure"))
        dialog.accept()
        qapp().processEvents()
        assert window.document.history.steps() == ["Project settings"]
        assert window.document.project.section("settings").toppling_model == "block_flexure"
        assert window.document.results["toppling"].data["model"] == "block_flexure"
        # a default of the user, and the factory one
        window.do_project_settings()
        dialog = window.settings_dialog
        assert dialog.page("Toppling").model.currentData() == "block_flexure"
        dialog.make_default.trigger()
        dialog.reject()
        new = app.new_project()
        assert new.document.project.section("settings").toppling_model == "block_flexure"
        new.do_project_settings()
        dialog = new.settings_dialog
        dialog.restore.trigger()
        assert dialog.page("Toppling").model.currentData() == "block"
        dialog.reject()
        assert app.new_project().document.project.section("settings").toppling_model == "block"


# ------------------------------------------------------------ the intact rock (RF-3)


def test_the_slope_properties_ask_the_rock_strength():
    with program() as app:
        window = app.new_project()
        window.do_slope_properties()
        editor = window.slope_dialog.editor
        assert set(editor.rock) == {"rock_friction_angle", "rock_cohesion", "rock_tensile_strength"}
        assert [editor.rock[k].internal_value() for k in ("rock_friction_angle", "rock_cohesion",
                                                           "rock_tensile_strength")] == [38.0, 0.0, 0.0]
        assert all(not box.isEnabled() and box.property("disabled_reason") == GREY for box in editor.rock.values())
        assert editor.rock_note.text() == GREY
        window.slope_dialog.reject()
        _flexure(window)
        window.do_slope_properties()
        editor = window.slope_dialog.editor
        assert all(box.isEnabled() for box in editor.rock.values()) and not editor.rock_note.isVisibleTo(editor)
        _type(editor.rock["rock_cohesion"], "-5")
        assert editor.invalid_reason().startswith("Cohesion:")
        _type(editor.rock["rock_cohesion"], "250")
        _type(editor.rock["rock_tensile_strength"], "30")
        assert editor.invalid_reason() == ""
        window.slope_dialog.accept()
        qapp().processEvents()
        material = window.document.project.section("slope").material
        assert (material.rock_cohesion, material.rock_tensile_strength, material.rock_friction_angle) == \
            (250.0, 30.0, 38.0)
        assert window.document.history.steps()[-1] == "Slope properties"


def test_with_a_probabilistic_analysis_the_rock_has_its_distributions():
    with program() as app:
        window = app.new_project()
        window.apply_settings({"probabilistic": True, "toppling_model": "block_flexure"})
        window.do_slope_properties()
        editor = window.slope_dialog.editor
        assert {"material.rock_friction_angle", "material.rock_cohesion",
                "material.rock_tensile_strength"} <= set(editor.distributions)
        window.slope_dialog.reject()


# ------------------------------------------------------------ the ratios (RF-4)


def test_the_point_of_application_has_the_shearing_and_flexural_ratios():
    with program() as app:
        window = app.new_project()
        window.do_force_application()
        editor = window.load_dialog.editor
        assert [editor.boxes[k].internal_value() for k in ("sliding", "shearing", "flexural")] == [0.75, 0.75, 0.9]
        assert editor.boxes["sliding"].isEnabled()
        for key in ("shearing", "flexural"):
            assert not editor.boxes[key].isEnabled() and editor.boxes[key].property("disabled_reason") == GREY
        window.load_dialog.reject()
        _flexure(window)
        window.do_force_application()
        editor = window.load_dialog.editor
        assert all(editor.boxes[k].isEnabled() for k in ("sliding", "shearing", "flexural"))
        _type(editor.boxes["flexural"], "1.2")
        assert editor.invalid_reason() != ""
        _type(editor.boxes["flexural"], "0.8")
        _type(editor.boxes["shearing"], "0.6")
        assert editor.invalid_reason() == ""
        window.load_dialog.accept()
        qapp().processEvents()
        application = window.document.project.section("loads").application
        assert (application.sliding, application.shearing, application.flexural) == (0.75, 0.6, 0.8)


# ------------------------------------------------------------ the views and the status bar (RF-12, RF-13)


def test_the_new_modes_have_their_colours_letters_and_names_in_both_languages():
    from ogr_suprablock.core.views.model import COLOURS
    from ogr_suprablock.gui.views.common import MODE_COLOURS, mode_letter, mode_name

    assert COLOURS[MODE_COLOURS["flexural"]] == "#a9a9a9" and COLOURS[MODE_COLOURS["shearing"]] == "#606060"
    assert [mode_letter(m) for m in ("flexural", "shearing")] == ["Fl", "Sh"]
    assert [mode_name(m) for m in ("flexural", "shearing")] == ["Flexural bending", "Shearing"]
    set_language("es")
    try:
        assert [mode_letter(m) for m in ("flexural", "shearing")] == ["F", "C"]
        assert [mode_name(m) for m in ("flexural", "shearing")] == ["Flexión", "Corte"]
    finally:
        set_language("en")


def test_the_legend_and_the_status_bar_name_the_modes_of_the_flexure():
    with program() as app:
        window = app.new_project()
        window.views.legend.set_legend(window.document.project.section("views").display, True, False, None, True,
                                       True)
        names = [row[2] for row in window.views.legend.toppling.rows]
        assert names == ["Stable", "Toppling", "Sliding", "Flexural bending", "Shearing"]
        window.views.legend.set_legend(window.document.project.section("views").display, True, False, None, True)
        assert [row[2] for row in window.views.legend.toppling.rows] == ["Stable", "Toppling", "Sliding"]
        _flexure(window)
        tip = window.status_slots["toppling"].toolTip()
        assert "bending" in tip and "shearing" in tip and tip.startswith("Critical toppling joint: 4; blocks:")


def test_the_toppling_table_and_the_details_have_the_new_columns():
    from ogr_suprablock.core.views.columns import COLUMNS, column, value

    keys = [c.key for c in COLUMNS["toppling"]]
    assert keys.index("volume_flexural") == keys.index("volume_stable") + 1
    assert keys.index("volume_shearing") == keys.index("volume_flexural") + 1
    assert column("toppling", "volume_flexural").title == "Flexural Bending Block Volume"
    assert column("toppling", "volume_shearing").title == "Shearing Block Volume"
    details = [c.key for c in COLUMNS["toppling_blocks"]]
    assert {"column", "flexural_force", "shearing_force"} <= set(details)
    row = {"column": "flexural", "flexural_force": 12.5, "shearing_force": -3.0}
    assert value(column("toppling_blocks", "column"), row).english() == "Flexural column"
    assert value(column("toppling_blocks", "flexural_force"), row) == 12.5
    assert value(column("toppling_blocks", "column"), {"column": None}) is None
