# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 007, RF-13, RF-22, RF-23: the pages «Water Parameters» of «Slope > Properties…» and of «Joints >
Properties…», off screen. The dialogs are opened as the window opens them and driven through their boxes; their
values go through the API (RF-27)."""

from __future__ import annotations

from _gui import program, qapp
from PySide6.QtWidgets import QDialogButtonBox

from ogr_ui.i18n import set_language
from ogr_suprablock.core.water.model import CUSTOM_PRESSURE, ELEVATION, METHODS, WATER_SURFACE


def _properties(window):
    window.do_slope_properties()
    return window.slope_dialog


def _type(box, text: str) -> None:
    box.lineEdit().selectAll()
    box.lineEdit().insert(text)
    qapp().processEvents()


def _method(editor, key: str) -> None:
    editor.method.setCurrentIndex(editor.method.findData(key))
    qapp().processEvents()


# ------------------------------------------------------------ T9: the water of the slope


def test_the_page_opens_with_the_water_of_the_project_and_the_methods_in_order():
    """RF-1, RF-22: the page «Water Parameters» beside «Material Strength», dry by default, the four methods with their
    key in the data of the list, the boxes in the units of the project."""

    with program() as app:
        window = app.new_project()
        dialog = _properties(window)
        tabs = dialog.editor.tabs
        assert [tabs.tabText(i) for i in range(tabs.count())] == ["Material Strength", "Water Parameters"]
        water = dialog.editor.water
        assert [water.method.itemData(i) for i in range(water.method.count())] == list(METHODS)
        assert [water.method.itemText(i) for i in range(4)] == ["Dry", "Elevation", "Water surface", "Custom pressure"]
        assert water.method_key() == "dry" and not water.ponded.isChecked() and water.crack_apply.isChecked()
        assert water.boxes["groundwater.unit_weight"].text() == "9.81 kN/m³"
        assert water.boxes["groundwater.elevation"].text() == "0 m"
        dialog.reject()


def test_the_data_a_method_does_not_use_are_off_and_say_why():
    """B6, RF-22: the elevation only with «Elevation»; γw and Hu with «Elevation» and «Water surface»; the ponded water
    with its box; the pressure of the crack only with «Custom pressure»; without a crack, its water is off."""

    with program() as app:
        window = app.new_project()
        dialog = _properties(window)
        water = dialog.editor.water
        boxes = water.boxes
        assert not boxes["groundwater.elevation"].isEnabled() and boxes["groundwater.elevation"].toolTip()
        assert not boxes["ponded.elevation"].isEnabled() and "Apply ponded water" in boxes["ponded.elevation"].toolTip()
        assert not water.crack_apply.isEnabled() and "no tension crack" in water.crack_apply.toolTip()
        _method(water, ELEVATION)
        assert boxes["groundwater.elevation"].isEnabled() and boxes["groundwater.hu"].isEnabled()
        _method(water, WATER_SURFACE)
        assert not boxes["groundwater.elevation"].isEnabled() and boxes["groundwater.unit_weight"].isEnabled()
        assert "Missing phreatic surface" in water.surface_note.text() and water.surface_note.isVisible() is not None
        _method(water, CUSTOM_PRESSURE)
        assert not boxes["groundwater.hu"].isEnabled() and "Elevation" in boxes["groundwater.hu"].toolTip()
        water.ponded.setChecked(True)
        qapp().processEvents()
        assert boxes["ponded.elevation"].isEnabled() and boxes["ponded.unit_weight"].isEnabled()
        dialog.reject()


def test_a_value_out_of_range_greys_ok_with_the_reason():
    """RF-3, B8: Hu of 1.5 or a unit weight of 0 are refused while they are written."""

    with program() as app:
        window = app.new_project()
        dialog = _properties(window)
        water = dialog.editor.water
        _method(water, ELEVATION)
        _type(water.boxes["groundwater.hu"], "1.5")
        assert not dialog.buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled()
        assert dialog.reason_label.text().startswith("Hu:")
        _type(water.boxes["groundwater.hu"], "0.5")
        assert dialog.buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled()
        dialog.reject()


def test_ok_makes_one_step_with_the_material_and_the_water():
    """RF-22: the material and the water in one step «Slope properties», read back by the core; the window and the API
    make the same water (RF-27)."""

    with program() as app:
        window = app.new_project()
        dialog = _properties(window)
        water = dialog.editor.water
        _type(dialog.editor.unit_weight, "25")
        _method(water, ELEVATION)
        _type(water.boxes["groundwater.elevation"], "-5")
        _type(water.boxes["groundwater.hu"], "0.8")
        water.ponded.setChecked(True)
        _type(water.boxes["ponded.elevation"], "-10")
        dialog.accept()
        qapp().processEvents()
        project = window.document.project
        model = project.section("water")
        assert window.document.history.steps() == ["Slope properties"]
        assert project.section("slope").material.unit_weight == 25.0
        assert (model.groundwater.method, model.groundwater.elevation, model.groundwater.hu) == (ELEVATION, -5.0, 0.8)
        assert model.ponded.apply and model.ponded.elevation == -10.0
        dialog = _properties(window)
        assert dialog.editor.water.method_key() == ELEVATION and dialog.editor.water.ponded.isChecked()
        dialog.reject()


def test_the_page_reads_in_spanish():
    with program() as app:
        set_language("es")
        window = app.new_project()
        dialog = _properties(window)
        tabs = dialog.editor.tabs
        assert [tabs.tabText(i) for i in range(tabs.count())] == ["Resistencia del material", "Parámetros de agua"]
        assert dialog.editor.water.method.itemText(2) == "Superficie freática"
        hint = dialog.sizeHint()
        assert hint.width() <= 1366 and hint.height() <= 728
        dialog.reject()


# ------------------------------------------------------------ T10: the water of a joint property


def _joint_properties(window):
    window.do_joint_properties()
    return window.joint_dialog


def test_a_joint_property_has_its_page_of_water_and_its_box_reaches_the_model():
    """RF-23: «Water Parameters» beside the strength of each property; «Apply groundwater» unticked is one step «Joint
    properties»; the pressure is off, saying why, unless the method of the project is «Custom pressure»."""

    with program() as app:
        window = app.new_project()
        dialog = _joint_properties(window)
        page = dialog.editor.water_page
        tabs = dialog.editor.editor.tabs
        assert "Water Parameters" in [tabs.tabText(i) for i in range(tabs.count())]
        assert page.apply.isChecked() and not page.pressure.isEnabled()
        assert "Custom pressure" in page.pressure.toolTip()
        page.apply.setChecked(False)
        qapp().processEvents()
        dialog.accept()
        qapp().processEvents()
        prop = window.document.project.section("joints").properties[0]
        assert window.document.history.steps() == ["Joint properties"] and prop.apply_water is False


def test_with_custom_pressure_the_pressure_of_the_property_is_given():
    with program() as app:
        window = app.new_project()
        window.run("slope_properties_set", water={"groundwater": {"method": "custom_pressure"}}, compute=False)
        dialog = _joint_properties(window)
        page = dialog.editor.water_page
        assert page.pressure.isEnabled() and page.pressure.text() == "0 kPa"
        _type(page.pressure, "-3")
        assert not dialog.buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled()
        _type(page.pressure, "12.5")
        dialog.accept()
        qapp().processEvents()
        prop = window.document.project.section("joints").properties[0]
        assert prop.water_pressure == 12.5 and prop.apply_water is True
        dialog = _joint_properties(window)
        assert dialog.editor.water_page.pressure.text() == "12.5 kPa"
        dialog.reject()
