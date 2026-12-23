# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R02-23: what misled while a model was typed by hand. The length box that did not show the length computed with
(RF-1), the turn of a negative dip from the direction of a new project (RF-2), the upper face that stays behind the slope
face (RF-3), of what height «percent filled» is a percent (RF-4), from where the elevation of the ponded water is measured
(RF-5), the pressure of a joint that is not used (RF-6), the question about the phreatic surface that outlived its answer
(RF-7), the waviness kept with a new strength model (RF-8), where the dialogs open (RF-9) and the path of a folder written
in the batch (RF-10)."""

from __future__ import annotations

from _batch import save
from _gui import folder, program, qapp
from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QLabel, QStyle
from shiboken6 import isValid

from ogr_coreblock.strength import StrengthModel
from ogr_ui.i18n import set_language
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.water.model import CRACK_BASE, ELEVATION, MID_HEIGHT, PERCENT_FILLED, WATER_SURFACE
from ogr_suprablock.gui.dialog_place import placed

SURFACE = [[-10.0, -5.0], [15.0, -5.0]]


def _settle() -> None:
    for _ in range(4):
        qapp().processEvents()


def _type(box, text: str) -> None:
    box.lineEdit().selectAll()
    box.lineEdit().insert(text)
    _settle()


def _geometry(window):
    window.do_slope_geometry()
    _settle()
    return window.slope_dialog


def _water(window):
    window.do_slope_properties()
    dialog = window.slope_dialog
    dialog.editor.tabs.setCurrentWidget(dialog.editor.water)
    _settle()
    return dialog, dialog.editor.water


def _slope(window):
    return window.document.project.section("slope")


# ------------------------------------------------------------ RF-1: the automatic length


def test_rf1_the_grey_box_shows_the_length_computed_with_and_the_one_written_is_kept():
    with program() as app:
        window = app.new_project()
        dialog = _geometry(window)
        box, tick = dialog.editor.boxes["face.length"], dialog.editor.checks["face.use_default_length"]
        _type(box, "40")
        tick.setChecked(True)
        assert not box.isEnabled() and box.text() == "25 m"
        assert dialog.editor.values()["face"]["length"] == 40.0
        tick.setChecked(False)
        assert box.isEnabled() and box.text() == "40 m"
        tick.setChecked(True)
        dialog.accept()
        _settle()
        face = _slope(window).face
        assert face.use_default_length and face.length == 40.0
        dialog = _geometry(window)  # opened again: the same
        box, tick = dialog.editor.boxes["face.length"], dialog.editor.checks["face.use_default_length"]
        assert box.text() == "25 m"
        tick.setChecked(False)
        assert box.text() == "40 m"
        # a length badly written is not kept
        _type(box, "-3")
        tick.setChecked(True)
        assert box.text() == "25 m" and dialog.editor.values()["face"]["length"] == 40.0
        assert dialog.editor.invalid_reason() == ""
        dialog.reject()


def test_rf1_in_feet_it_is_25_ft():
    with program() as app:
        window = app.new_project()
        window.run("settings_set", units="imperial_psf", compute=False)
        window.changed()
        dialog = _geometry(window)
        dialog.editor.checks["face.use_default_length"].setChecked(True)
        assert dialog.editor.boxes["face.length"].text() == "25 ft"
        dialog.reject()


# ------------------------------------------------------------ RF-2, RF-3: the upper face


def test_rf2_the_button_names_the_plane_it_leaves_and_the_one_written():
    """The toppling of the review with the upper face at −20° towards 0°: with −20 written before the direction, the turn
    is from the 185° of a new project, and the button says so."""

    with program() as app:
        window = app.new_project()
        dialog = _geometry(window)
        editor = dialog.editor
        _type(editor.boxes["upper_face.dip"], "-20")
        assert editor.turn_button.text() == "Use 20.00° towards 5.00° (it is -20.00° towards 185.00°)"
        assert "write that direction first" in editor.turn_button.toolTip()
        _type(editor.boxes["upper_face.dip_direction"], "0")
        assert editor.turn_button.text() == "Use 20.00° towards 180.00° (it is -20.00° towards 0.00°)"
        editor.turn_button.click()
        assert editor.values()["upper_face"]["dip"] == 20.0
        assert editor.values()["upper_face"]["dip_direction"] == 180.0
        dialog.reject()


def test_rf3_the_upper_face_is_offered_the_new_direction_of_the_slope_and_never_turned_alone():
    """The first tutorial: the slope from 185° to 45°; the upper face stayed at 185° without a word."""

    with program() as app:
        window = app.new_project()
        dialog = _geometry(window)
        editor = dialog.editor
        face, upper = editor.boxes["face.dip_direction"], editor.boxes["upper_face.dip_direction"]
        button = editor.follow_button
        size = dialog.size()
        assert not button.isVisible()
        _type(face, "45")
        assert button.isVisible() and button.text() == "Turn to 45.00° too" and "185.00°" in button.toolTip()
        assert upper.internal_value() == 185.0 and dialog.size() == size
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        assert upper.internal_value() == 45.0 and not button.isVisible()
        _type(face, "60")  # and again from there
        assert button.text() == "Turn to 60.00° too" and button.isVisible()
        _type(upper, "50")  # another one given by hand: it is not the slope's
        assert not button.isVisible()
        dialog.accept()
        _settle()
        assert (_slope(window).face.dip_direction, _slope(window).upper_face.dip_direction) == (60.0, 50.0)
        dialog = _geometry(window)  # they differ on purpose: nothing is offered
        _type(dialog.editor.boxes["face.dip_direction"], "70")
        assert not dialog.editor.follow_button.isVisible()
        dialog.reject()


# ------------------------------------------------------------ RF-4, RF-5: the water of the slope


def test_rf4_the_percent_says_of_what_height_and_where_the_water_comes_to():
    """Priest (1993): a slope of 30 m at 60°, a plane at 30° and a vertical crack 8.66 m behind the crest. The base of the
    crack is (30 / tan 60° + 8.66) · tan 30° = 15 m over the toe, 15 m deep: filled to 25 %, the water is 3.75 m over it,
    at −11.25 m. Filled to a percent of the block (30 m), 50 % is −15 m."""

    with program() as app:
        app.open_example("planar_priest")
        window = app.windows()[-1]
        _settle()
        dialog, water = _water(window)
        note = water.surface_note.text()
        assert dialog.height() <= 728  # a screen of 1366 × 768 less its task bar
        size = dialog.size()
        assert note.startswith("Percent of the height of the tension crack of each block, from its base."), note
        assert "(Joint 1) the water reaches the elevation -11.25 m (crest 0)" in note, note
        assert "the toppling is computed dry" in note
        _type(water.boxes["groundwater.percent"], "100")
        assert "elevation 0 m" in water.surface_note.text() or "elevation 0.00 m" in water.surface_note.text()
        water.peak.setCurrentIndex(water.peak.findData(MID_HEIGHT))
        _type(water.boxes["groundwater.percent"], "50")
        note = water.surface_note.text()
        assert note.startswith("Percent of the height of each block, from its toe.") and "-15" in note, note
        _type(water.boxes["groundwater.percent"], "0")
        assert "reaches" not in water.surface_note.text() and dialog.size() == size
        dialog.reject()


def test_rf4_without_results_of_the_model_no_elevation_is_said():
    with program() as app:
        app.set_auto_compute(False)
        window = app.new_project()
        dialog, water = _water(window)
        water.method.setCurrentIndex(water.method.findData(PERCENT_FILLED))
        assert "of each block" in water.surface_note.text() and "reaches" not in water.surface_note.text()
        dialog.reject()


def test_rf5_the_elevation_of_the_ponded_water_says_the_toe_and_the_depth_over_it():
    with program() as app:
        window = app.new_project()
        window.run("slope_geometry_set", origin=[0.0, 0.0, 100.0], face={"height": 60.0}, compute=False)
        window.changed()
        dialog, water = _water(window)
        assert "over it" not in water.ponded_note.text()  # no water is applied yet
        water.ponded.setChecked(True)
        size = dialog.size()
        _type(water.boxes["ponded.elevation"], "-20")
        note = water.ponded_note.text()
        assert note.startswith("Measured from the crest (0); the toe is at -60") and "40" in note.split(":")[1], note
        _type(water.boxes["ponded.elevation"], "-61")
        assert water.ponded_note.text().endswith("the water does not reach it")
        assert dialog.size() == size
        dialog.reject()


# ------------------------------------------------------------ RF-6, RF-8: the joint properties


def _joint_properties(window):
    window.do_joint_properties()
    _settle()
    return window.joint_dialog


def test_rf6_the_page_of_the_joint_says_in_view_why_its_pressure_is_off_and_keeps_it():
    with program() as app:
        window = app.new_project()
        window.run("slope_properties_set", water={"groundwater": {"method": "custom_pressure"}}, compute=False)
        dialog = _joint_properties(window)
        page = dialog.editor.water_page
        _type(page.pressure, "12.5")
        page.apply.setChecked(False)
        assert "tick «Apply groundwater»" in page.note.text()
        page.apply.setChecked(True)
        dialog.accept()
        _settle()
        window.run("slope_properties_set", water={"groundwater": {"method": "dry"}}, compute=False)
        window.changed()
        dialog = _joint_properties(window)
        page = dialog.editor.water_page
        assert "«Dry»" in page.note.text() and "choose «Custom pressure»" in page.note.text()
        assert not page.pressure.isEnabled() and page.pressure.text() == "12.5 kPa"
        dialog.accept()
        _settle()
        assert window.document.project.section("joints").properties[0].water_pressure == 12.5


def test_rf8_a_new_strength_model_says_the_waviness_it_keeps():
    with program() as app:
        window = app.new_project()
        dialog = _joint_properties(window)
        editor, note = dialog.editor.editor, dialog.editor.waviness_note
        size = dialog.size()

        def model(which) -> None:
            editor.model_combo.setCurrentIndex(editor.model_combo.findData(which))
            _settle()

        start = editor.current().model
        other = StrengthModel.BARTON_BANDIS if start != StrengthModel.BARTON_BANDIS else StrengthModel.MOHR_COULOMB
        _type(editor.waviness, "0")
        model(other)
        assert note.text() == ""  # nothing to say without waviness
        model(start)
        _type(editor.waviness, "5")
        assert note.text() == ""  # nor with the model it had
        model(other)
        assert "5.00°" in note.text() and "is kept with the new model" in note.text(), note.text()
        assert editor.current().waviness == 5.0 and dialog.size() == size
        editor.list.setCurrentRow(1)
        _settle()
        assert note.text() == ""  # another property
        editor.list.setCurrentRow(0)
        _settle()
        assert "5.00°" in note.text()
        model(start)
        assert note.text() == ""
        dialog.reject()


# ------------------------------------------------------------ RF-7: the phreatic surface


def test_rf7_the_table_says_before_ok_that_the_method_does_not_use_the_surface():
    with program() as app:
        window = app.new_project()
        window.run("slope_properties_set", water={"groundwater": {"method": ELEVATION}}, compute=False)
        window._open_surface([tuple(p) for p in SURFACE])
        note = window.water_dialog.editor.method_note
        assert note.isVisible() and "«Elevation»" in note.text()
        window.water_dialog.reject()
        window.run("slope_properties_set", water={"groundwater": {"method": WATER_SURFACE}}, compute=False)
        window._open_surface([tuple(p) for p in SURFACE])
        assert not window.water_dialog.editor.method_note.isVisible()
        window.water_dialog.reject()


def test_rf7_the_question_goes_when_it_is_no_longer_true():
    """The third tutorial: the surface put with «Elevation», the method changed later in its dialog, and the question still
    there saying that the method was «Elevation»."""

    with program() as app:
        for undo in (False, True):
            window = app.new_project()
            window.run("slope_properties_set", water={"groundwater": {"method": ELEVATION}}, compute=False)
            assert window.apply_surface({"points": SURFACE})
            box = window.surface_question
            window.refresh()
            assert box.isVisible()  # still true
            if undo:
                window.do_undo()
            else:
                dialog, water = _water(window)
                water.method.setCurrentIndex(water.method.findData(WATER_SURFACE))
                dialog.accept()
            assert not isValid(box) or not box.isVisible(), undo
            _settle()
            assert len(window.document.project.section("water").phreatic_surface) == (0 if undo else 2)


# ------------------------------------------------------------ RF-9: where the dialogs open


def test_rf9_the_place_is_the_centre_of_the_window_inside_the_screen():
    screen = QRect(0, 0, 1920, 1040)
    window = QRect(300, 200, 1000, 700)
    assert placed(QSize(400, 300), window, screen, 30) == QRect(600, 400, 400, 300)
    assert placed(QSize(400, 1000), window, screen, 30) == QRect(600, 40, 400, 1000)  # higher than the window
    assert placed(QSize(400, 1040), window, screen, 30).top() == 30  # its title bar in view
    assert placed(QSize(400, 300), QRect(1800, 900, 1000, 700), screen, 30) == QRect(1520, 740, 400, 300)
    other = QRect(1920, 0, 1280, 1000)  # a second screen
    assert placed(QSize(1200, 300), QRect(1900, 0, 600, 400), other, 30).left() == 1920


def test_rf9_a_dialog_opens_in_the_same_place_whatever_other_windows_there_are():
    with program() as app:
        window = app.new_project()
        window.resize(1000, 700)
        _settle()
        openers = {"do_slope_geometry": "slope_dialog", "do_slope_properties": "slope_dialog",
                   "do_joint_properties": "joint_dialog", "do_project_settings": "settings_dialog",
                   "do_batch_compute": "batch_dialog"}
        for order, name in openers.items():
            seen = set()
            for other in (None, QLabel("x", None, Qt.WindowType.ToolTip), QDialog()):
                if other is not None:
                    other.move(5, 5)
                    other.show()
                getattr(window, order)()
                _settle()
                dialog = getattr(window, name)
                seen.add(dialog.geometry().getRect())
                area = window.screen().availableGeometry()  # smaller than the window offscreen: the screen rules
                title = dialog.style().pixelMetric(QStyle.PixelMetric.PM_TitleBarHeight, None, dialog)
                wanted = placed(dialog.size(), window.geometry(), area, title)
                away = dialog.pos() - wanted.topLeft()
                assert max(abs(away.x()), abs(away.y())) <= 2, (order, away)  # 2 px: the frame of the offscreen platform
                dialog.close()
                if other is not None:
                    other.close()
                    other.deleteLater()
                _settle()
            assert len(seen) == 1, (order, seen)


def test_rf9_a_dialog_the_user_moves_stays_where_it_is_put():
    with program() as app:
        window = app.new_project()
        dialog = _geometry(window)
        dialog.move(3, 4)
        dialog.resize(dialog.width() + 10, dialog.height())
        _settle()
        assert dialog.pos().toTuple() == (3, 4)
        dialog.reject()
        window.do_history()
        window.history_dialog.move(7, 8)
        window.do_history()  # asked again while in view
        assert window.history_dialog.pos().toTuple() == (7, 8)


# ------------------------------------------------------------ RF-10: the path written in the batch


def test_rf10_a_path_written_or_pasted_adds_its_folder_or_its_project():
    with program() as app, folder() as where:
        window = app.new_project()
        project = save(default_project("metric_kpa"), where / "slope.ogrsb")
        window.do_batch_compute()
        dialog = window.batch_dialog
        computed = []
        dialog.compute = lambda: computed.append(True)
        dialog.path.setText(str(where))
        QTest.keyClick(dialog.path, Qt.Key.Key_Return)
        assert dialog.paths() == [str(where.resolve())] and dialog.path.text() == ""
        assert not computed  # Enter adds; it does not compute
        dialog.path.setText(f'"{project}"')  # as the explorer copies it
        dialog.add_path_button.click()
        assert dialog.paths()[1:] == [str(project.resolve())]
        other = where / "notes.txt"
        other.write_text("x", encoding="utf-8")
        for bad in (str(where / "none"), str(other), "a\0b"):
            dialog.path.setText(bad)
            assert not dialog.add_path() and "not a folder nor a project" in dialog.path_reason.text(), bad
        dialog.path.setText(" ")
        assert not dialog.add_path() and dialog.path_reason.text() == "" and len(dialog.paths()) == 2
        dialog.close()


# ------------------------------------------------------------ in Spanish


def test_every_new_text_reads_in_spanish():
    with program() as app:
        set_language("es")
        window = app.new_project()
        dialog = _geometry(window)
        _type(dialog.editor.boxes["face.dip_direction"], "45")
        assert dialog.editor.follow_button.text() == "Girar también a 45.00°"
        dialog.reject()
        dialog, water = _water(window)
        assert water.ponded_note.text().startswith("Se mide desde la cresta (0); el pie está a -15")
        water.method.setCurrentIndex(water.method.findData(PERCENT_FILLED))
        assert "desde su pie" in water.surface_note.text() and "el agua llega a la cota" in water.surface_note.text()
        water.peak.setCurrentIndex(water.peak.findData(CRACK_BASE))
        assert "necesita una grieta" in water.surface_note.text()  # this slope has none: what mattered before still does
        dialog.reject()
        dialog = _joint_properties(window)
        assert "«Seco»" in dialog.editor.water_page.note.text()
        dialog.reject()
        window.do_batch_compute()
        window.batch_dialog.path.setText("nada")
        window.batch_dialog.add_path()
        assert window.batch_dialog.path_reason.text() == "No es una carpeta ni un proyecto (.ogrsb)"
        window.batch_dialog.close()
