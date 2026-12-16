# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-18: a phreatic surface the method of the water does not use is said (RF-4) and the method that uses it
offered (RF-1); the drawing stops asking for points when it ends (RF-2); the coordinates proposed have the decimals of
the project (RF-3). The slope of the tutorial with water of the review: 20 m high, its face dipping 70°."""

from __future__ import annotations

import math
from dataclasses import replace

from _gui import program, qapp
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialogButtonBox

from ogr_ui.i18n import set_language
from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.water.model import (
    CUSTOM_PRESSURE,
    DRY,
    ELEVATION,
    PERCENT_FILLED,
    WATER_SURFACE,
    Groundwater,
    Water,
    water_problems,
)

SURFACE = ((-10.0, -5.0), (15.0, -5.0))
#: the slope of the tutorial: its toe 20 / tan 70° = 7.279404685 m in front of the crest
HEIGHT, FACE = 20.0, 70.0


def _codes(water: Water) -> list[str]:
    return [s.code for s in water_problems(water)]


def _window(app, method: str = ELEVATION):
    window = app.new_project()
    window.run("slope_geometry_set", face={"dip": FACE, "height": HEIGHT}, compute=False)
    window.run("slope_properties_set", water={"groundwater": {"method": method, "elevation": -4.0}}, compute=False)
    window.changed()
    return window


# ------------------------------------------------------------ T1: a surface the method does not use is said (RF-4)


def test_t1_the_water_says_a_surface_its_method_does_not_use():
    for method in (DRY, ELEVATION, CUSTOM_PRESSURE, PERCENT_FILLED):
        water = Water(groundwater=Groundwater(method), phreatic_surface=SURFACE)
        assert "water.surface_unused" in _codes(water), method
        assert "water.surface_unused" not in _codes(replace(water, phreatic_surface=())), method
    assert _codes(Water(groundwater=Groundwater(WATER_SURFACE), phreatic_surface=SURFACE)) == []
    assert _codes(Water(groundwater=Groundwater(WATER_SURFACE))) == ["water.no_surface"]


def test_t1_the_api_says_it():
    workspace = Workspace()
    pid = call(workspace, "project_new", compute=False)["project_id"]
    call(workspace, "slope_properties_set", project_id=pid, water={"groundwater": {"method": "elevation"}},
         compute=False)
    got = call(workspace, "phreatic_surface_set", project_id=pid, points=[list(p) for p in SURFACE], compute=False)
    assert [p["code"] for p in got["water"]["problems"]] == ["water.surface_unused"]
    call(workspace, "slope_properties_set", project_id=pid, water={"groundwater": {"method": "water_surface"}},
         compute=False)
    assert call(workspace, "water_get", project_id=pid)["problems"] == []


def test_t1_the_status_bar_and_the_page_of_water_say_it_in_both_languages():
    with program() as app:
        window = _window(app)
        assert "Missing" not in window.notes_label.text() and "not used" not in window.notes_label.text()
        window.run("phreatic_surface_set", points=[list(p) for p in SURFACE], compute=False)
        window.changed()
        assert "phreatic surface is not used" in window.notes_label.text()
        window.do_slope_properties()
        page = window.slope_dialog.editor.water
        note = page.surface_note.text()
        assert "Phreatic surface of 2 points" in note and "only the method «Water surface» uses it" in note
        page.method.setCurrentIndex(page.method.findData(WATER_SURFACE))
        qapp().processEvents()
        assert "edit it with" in page.surface_note.text()
        window.slope_dialog.reject()
        set_language("es")
        window = _window(app)
        window.run("phreatic_surface_set", points=[list(p) for p in SURFACE], compute=False)
        window.changed()
        assert "La superficie freática no se usa" in window.notes_label.text()
        window.do_slope_properties()
        note = window.slope_dialog.editor.water.surface_note.text()
        assert "solo la usa el método «Superficie freática»" in note
        window.slope_dialog.reject()


# ------------------------------------------------------------ T2: the drawing stops asking for points when it ends (RF-2)

ASK = "Click the points of the phreatic surface"


def _hover(window):
    return window.status_slot("hover")


def _asks(window) -> bool:
    slot = _hover(window)
    return ASK in slot.text() and slot.isVisibleTo(window)


def _start(window):
    window.do_phreatic_add()
    section = window.views.active_tab().section
    section.resize(800, 600)
    assert section.drawing == [] and _asks(window)
    return section


def _move(section, x: float, z: float) -> None:
    QTest.mouseMove(section, section.to_screen(x, z).toPoint())
    qapp().processEvents()


def test_t2_while_drawing_the_bar_gives_the_pointer_and_what_to_do_even_without_data_tips():
    with program() as app:
        window = _window(app, WATER_SURFACE)
        section = _start(window)
        _move(section, -3.0, -2.0)
        text = _hover(window).text()
        assert text.startswith("x = ") and ASK in text and _asks(window)
        window.run_views("display_options_set", display={"data_tips": "none"})
        _move(section, -2.0, -2.0)
        assert _asks(window)
        QTest.keyClick(section, Qt.Key.Key_Escape)
        assert section.drawing is None and not _hover(window).isVisibleTo(window)


def test_t2_the_bar_stops_asking_when_the_drawing_ends_in_any_way():
    with program() as app:
        window = _window(app, WATER_SURFACE)
        # «t», then OK of the table
        section = _start(window)
        _move(section, -3.0, -2.0)
        QTest.keyClick(section, Qt.Key.Key_T)
        assert section.drawing is None and not _asks(window)
        window.water_dialog.accept()
        qapp().processEvents()
        assert not _asks(window) and len(window.document.project.section("water").phreatic_surface) == 2
        window.run("phreatic_surface_delete", compute=False)
        window.changed()
        # «t», then Cancel
        section = _start(window)
        QTest.keyClick(section, Qt.Key.Key_T)
        window.water_dialog.reject()
        qapp().processEvents()
        assert not _asks(window)
        # Escape, Enter and a double click
        for finish in ("escape", "enter", "double"):
            section = _start(window)
            for x, z in ((-12.0, -6.0), (10.0, -4.0)):
                QTest.mouseClick(section, Qt.MouseButton.LeftButton, pos=section.to_screen(x, z).toPoint())
            if finish == "escape":
                QTest.keyClick(section, Qt.Key.Key_Escape)
            elif finish == "enter":
                QTest.keyClick(section, Qt.Key.Key_Return)
            else:
                QTest.mouseDClick(section, Qt.MouseButton.LeftButton, pos=section.to_screen(12.0, -4.0).toPoint())
            qapp().processEvents()
            assert section.drawing is None and not _asks(window), finish
            if window.document.project.section("water").phreatic_surface:
                window.run("phreatic_surface_delete", compute=False)
                window.changed()


def test_t2_a_tab_taken_away_while_it_draws_stops_asking():
    with program() as app:
        window = _window(app, WATER_SURFACE)
        section = _start(window)
        analysis = window.views.active_tab().analysis
        window.run("settings_set", analyses={analysis: False}, compute=False)
        window.changed()
        assert analysis not in window.views.tabs and not _asks(window) and not window.views.drawing()
        assert window.actions_by_key["phreatic_add"].isEnabled()


# ------------------------------------------------------------ T3: the coordinates proposed (RF-3)


def _cells(dialog) -> list[list[str]]:
    table = dialog.editor.table
    return [[table.item(r, c).text() for c in (0, 1)] for r in range(table.rowCount())]


def test_t3_the_toe_proposed_has_the_decimals_of_the_project():
    """Spec 007, RF-18: the two points at the elevation of the groundwater, from the toe of the slope, −H / tan(face)
    = −7.279404685 m, written −7.28; the elevation and the height, which the user gave, as they are."""

    toe = -HEIGHT / math.tan(math.radians(FACE))
    assert f"{toe:.10g}" == "-7.279404685"
    with program() as app:
        window = _window(app)
        window.run("slope_properties_set", water={"groundwater": {"elevation": -4.125}}, compute=False)
        section = _start(window)
        QTest.keyClick(section, Qt.Key.Key_T)
        assert _cells(window.water_dialog) == [["-7.28", "-4.125"], ["20", "-4.125"]]
        window.water_dialog.reject()
        # three decimals of coordinates, and in feet: −23.88268 ft written with two decimals of foot
        window.run_views("display_options_set", display={"decimals": {"coordinate": 3}})
        section = _start(window)
        QTest.keyClick(section, Qt.Key.Key_T)
        assert _cells(window.water_dialog)[0][0] == "-7.279"
        window.water_dialog.reject()
        window.run_views("display_options_set", display={"decimals": {"coordinate": 2}})
        window.run("settings_set", units="imperial_psf", compute=False)
        window.changed()
        section = _start(window)
        QTest.keyClick(section, Qt.Key.Key_T)
        assert _cells(window.water_dialog)[0][0] == f"{toe / 0.3048:.2f}" == "-23.88"
        window.water_dialog.reject()


def test_t3_the_points_clicked_are_rounded_and_the_points_typed_are_not():
    with program() as app:
        window = _window(app, WATER_SURFACE)
        section = _start(window)
        for x, z in ((-12.3456, -6.1234), (10.9876, -4.5678)):
            section.add_point(x, z)
        QTest.keyClick(section, Qt.Key.Key_T)
        assert window.water_dialog.editor.points() == [(-12.35, -6.12), (10.99, -4.57)]
        window.water_dialog.reject()
        section = _start(window)
        for x, z in ((-12.3456, -6.1234), (10.9876, -4.5678)):
            section.add_point(x, z)
        QTest.keyClick(section, Qt.Key.Key_Return)
        qapp().processEvents()
        assert window.document.project.section("water").phreatic_surface == ((-12.35, -6.12), (10.99, -4.57))
        window.do_phreatic_edit()
        dialog = window.water_dialog
        dialog.editor.take_text("-12.3456 -6.1234\n10.9876 -4.5678\n")
        dialog.accept()
        qapp().processEvents()
        assert window.document.project.section("water").phreatic_surface == ((-12.3456, -6.1234), (10.9876, -4.5678))


# ------------------------------------------------------------ T4: the method that uses the surface, offered (RF-1)


def _question(window):
    box = getattr(window, "surface_question", None)
    from shiboken6 import isValid

    return box if box is not None and isValid(box) and box.isVisible() else None


def _questions(window) -> int:
    from PySide6.QtWidgets import QMessageBox

    return sum(1 for b in window.findChildren(QMessageBox) if b.isVisible())


def _fs(window, key: str = "wedge") -> float:
    return call(window.app.workspace, "results_table", project_id=window.project_id, analysis=key)["min_fs"]


def test_t4_a_surface_drawn_with_another_method_offers_the_one_that_uses_it():
    with program() as app:
        window = _window(app)
        before = _fs(window)
        section = _start(window)
        for x, z in ((-12.0, -2.0), (25.0, -2.0)):
            section.add_point(x, z)
        QTest.keyClick(section, Qt.Key.Key_Return)
        qapp().processEvents()
        box = _question(window)
        assert box is not None and not box.isModal() and box.windowModality() == Qt.WindowModality.NonModal
        assert "«Elevation»" in box.text() and _questions(window) == 1
        assert window.document.project.section("water").groundwater.method == ELEVATION
        assert window.document.history.undo_name() == "Phreatic surface"
        assert box.defaultButton().text() == "Use «Water surface»"
        box.defaultButton().click()
        qapp().processEvents()
        water = window.document.project.section("water")
        assert water.groundwater.method == WATER_SURFACE and len(water.phreatic_surface) == 2
        assert window.document.history.undo_name() == "Slope properties"
        after = _fs(window)
        assert abs(after - before) > 1e-3  # rule 7: the surface now counts
        window.do_undo()
        qapp().processEvents()
        water = window.document.project.section("water")
        assert water.groundwater.method == ELEVATION and len(water.phreatic_surface) == 2
        assert _question(window) is None


def test_t4_keeping_the_method_changes_nothing_and_the_surface_method_asks_nothing():
    with program() as app:
        window = _window(app, DRY)
        window.apply_surface({"points": [list(p) for p in SURFACE]})
        qapp().processEvents()
        box = _question(window)
        assert box is not None and "«Dry»" in box.text()
        keep = next(b for b in box.buttons() if b is not box.defaultButton())
        assert keep.text() == "Keep «Dry»"
        steps = list(window.document.history.steps())
        keep.click()
        qapp().processEvents()
        assert list(window.document.history.steps()) == steps and _question(window) is None
        assert window.document.project.section("water").groundwater.method == DRY
        window = _window(app, WATER_SURFACE)
        window.apply_surface({"points": [list(p) for p in SURFACE]})
        qapp().processEvents()
        assert _question(window) is None


def test_t4_the_table_offers_it_once_when_it_closes_after_ok_or_apply():
    with program() as app:
        window = _window(app)
        window.do_phreatic_add()
        section = window.views.active_tab().section
        QTest.keyClick(section, Qt.Key.Key_T)
        dialog = window.water_dialog
        apply = dialog.buttons.button(QDialogButtonBox.StandardButton.Apply)
        apply.click()
        apply.click()
        qapp().processEvents()
        assert _question(window) is None  # not while the table is open
        dialog.reject()
        qapp().processEvents()
        assert _question(window) is not None and _questions(window) == 1
        _question(window).defaultButton().click()
        qapp().processEvents()
        assert window.document.project.section("water").groundwater.method == WATER_SURFACE
        # editing it with another method asks again; in Spanish
        window.run("slope_properties_set", water={"groundwater": {"method": "custom_pressure"}}, compute=False)
        window.changed()
        set_language("es")
        window.do_phreatic_edit()
        window.water_dialog.accept()
        qapp().processEvents()
        box = _question(window)
        assert box is not None and "«Presión por junta»" in box.text()
        assert box.defaultButton().text() == "Usar «Superficie freática»"
        box.close()
