# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-29: an upper face written with a negative dip, as the manuals of the program of reference give it (an
upper face that goes down away from the crest). This program writes it with its own dip direction: the dip positive
and the dip direction turned 180°. A negative dip is still refused, saying how to write it (RF-1b) and, in «Slope
geometry», offering to write it so (RF-1).

The validation is the published case of an upper face at −10° in section (a tutorial of planar sliding of the program
of reference, case C): written as 10° towards the opposite direction it gives the published factor of safety, weight
and volume, and those of the closed form of Hoek and Bray (1981, ch. 7) with the triangular section of the block.
"""

from __future__ import annotations

import json
import math
import shutil
import tempfile
from dataclasses import replace
from pathlib import Path

from _fakes import analyses

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.joints.model import Family, JointProperty, Joints, Orientation, default_parameters
from ogr_suprablock.core.messages import FieldError, ProjectError
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.slope.model import Material, Slope, SlopeFace, UpperFace, check_slope, turned_upper_face
from ogr_suprablock.i18n import spanish


def _upper(dip: float, dip_direction: float = 180.0) -> Slope:
    return replace(Slope(), upper_face=replace(Slope().upper_face, dip=dip, dip_direction=dip_direction))


def _error(slope: Slope) -> FieldError:
    try:
        check_slope(slope, "slope")
    except FieldError as error:
        return error
    raise AssertionError("accepted")


def _spanish(said) -> str:
    table = spanish()
    return said.render(lambda text: table.get(text, text))


# ------------------------------------------------------------ T1: the turn and the message (RF-1b)


def test_t1_the_turn_is_the_same_plane_with_the_dip_positive_and_the_direction_turned():
    assert turned_upper_face(-10.0, 180.0) == (10.0, 0.0)
    assert turned_upper_face(-20.0, 0.0) == (20.0, 180.0)
    assert turned_upper_face(-71.0, 350.0) == (71.0, 170.0)
    assert turned_upper_face(-90.0, 185.0) == (90.0, 5.0)
    # nothing to turn: a dip from 0°, below −90°, or a dip direction out of range
    for dip, direction in ((0.0, 180.0), (10.0, 180.0), (-90.5, 180.0), (-10.0, 360.5), (-10.0, -1.0),
                           (-10.0, math.nan)):
        assert turned_upper_face(dip, direction) is None, (dip, direction)
    # the turned plane is the same plane: the same unit normal up to its sign (dip δ towards α)
    def normal(dip, direction):
        d, a = math.radians(dip), math.radians(direction)
        return (math.sin(d) * math.sin(a), math.sin(d) * math.cos(a), math.cos(d))

    for dip, direction in ((-10.0, 180.0), (-35.0, 72.0), (-71.0, 350.0)):
        turned = normal(*turned_upper_face(dip, direction))
        assert all(abs(x - y) < 1e-12 for x, y in zip(normal(dip, direction), turned)), (dip, direction)


def test_t1_a_negative_dip_of_the_upper_face_is_refused_saying_how_it_is_written():
    error = _error(_upper(-10.0, 180.0))
    assert error.said.code == "field.upper_dip_negative" and error.path == "slope.upper_face.dip"
    english = error.said.english
    assert english.startswith("slope.upper_face.dip: the value must be from 0 to 90, not -10"), english
    assert "turned 180°: 10° towards 0°" in english, english
    assert "10° hacia 0°" in _spanish(error.said) and "girada 180°" in _spanish(error.said)
    assert "90° towards 5°" in _error(_upper(-90.0, 185.0)).said.english
    check_slope(_upper(0.0), "slope")  # 0° is a horizontal upper face
    # not a turned upper face: the message of always
    assert _error(_upper(-91.0)).said.code == "field.between"
    assert _error(_upper(-10.0, 400.0)).said.code == "field.between"
    assert _error(_upper(95.0)).said.code == "field.between"


def test_t1_the_api_and_a_file_say_it_too_and_leave_the_model_as_it_was():
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-r01-29-"))
    try:
        with analyses():
            workspace = Workspace()
            pid = call(workspace, "project_new")["project_id"]
            before = workspace.get(pid).project.section("slope")
            try:
                call(workspace, "slope_geometry_set", project_id=pid, upper_face={"dip": -10.0})
            except ProjectError as error:
                said = error.said
            else:
                raise AssertionError("accepted")
            # the default upper face dips towards 185°: turned, 5°
            assert said.code == "field.upper_dip_negative" and "10° towards 5°" in said.english, said.english
            assert workspace.get(pid).project.section("slope") == before
            assert workspace.get(pid).history.steps() == []
            # a file with it (as a script or another program could write it) does not open, saying the same
            call(workspace, "project_save", project_id=pid, path=str(folder / "negativo.ogrsb"))
            data = json.loads((folder / "negativo.ogrsb").read_text(encoding="utf-8"))
            data["model"]["slope"]["upper_face"]["dip"] = -20.0
            (folder / "negativo.ogrsb").write_text(json.dumps(data), encoding="utf-8")
            try:
                call(Workspace(), "project_open", path=str(folder / "negativo.ogrsb"))
            except ProjectError as error:
                said = error.said
            else:
                raise AssertionError("opened")
            assert said.code == "field.upper_dip_negative" and "20° towards 5°" in said.english, said.english
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _case_c(upper: UpperFace) -> dict:
    """Case C of the published tutorial: face 55° towards 180°, 40 m high, per metre (1 m long); a plane at 45°
    towards 180° with Mohr-Coulomb c = 200 kPa, φ = 25°; rock of 26 kN/m³; dry, no crack."""

    prop = JointProperty("p1", "P1", "#e69f00", "mohr_coulomb",
                         {**default_parameters(), "mohr_coulomb": (200.0, 25.0, 0.0)}, 0.0)
    family = Family("f1", "Set", "#e69f00", base_property="p1", orientations=(Orientation(45.0, 180.0, "p1"),))
    slope = Slope(face=SlopeFace(55.0, 180.0, 40.0, False, False, 1.0), upper_face=upper, material=Material(26.0))
    data = planar_results(slope, Joints((prop,), (family,)), PlanarOptions())
    assert len(data["blocks"]) == 1, data["skipped"]
    return data["blocks"][0]


def test_t1_the_published_case_with_the_upper_face_at_minus_10_degrees_written_turned():
    """The upper face at −10° in section (down away from the crest), written as the program offers it: 10° towards
    0°. Published: FS 3.032185281, W 5955.465569 kN/m, V 229.0563681 m³/m, plane 54.0264789 m, upper face 10.35144985
    m. Closed form: in the section, the toe at the origin, the crest at (H / tan 55°, H), the plane y = x tan 45° and
    the upper face y = H − (x − x_crest) tan 10°; the block is the triangle of the toe, the crest and the point where
    the plane meets the upper face, and FS = (c A + W cos ψ tan φ) / (W sin ψ) (Hoek and Bray 1981, ch. 7)."""

    dip, direction = turned_upper_face(-10.0, 180.0)
    block = _case_c(UpperFace(dip, direction, True, 7.5))
    height, crest = 40.0, 40.0 / math.tan(math.radians(55.0))
    slope_up = math.tan(math.radians(10.0))
    x = (height + crest * slope_up) / (1.0 + slope_up)  # the plane (y = x) meets the upper face
    area = 0.5 * x * (height - crest)
    weight, length = 26.0 * area, x * math.sqrt(2.0)
    psi, phi = math.radians(45.0), math.radians(25.0)
    closed = (200.0 * length + weight * math.cos(psi) * math.tan(phi)) / (weight * math.sin(psi))
    assert abs(block["fs"] - 3.032185281) < 1e-6 and abs(block["fs"] - closed) < 1e-9, (block["fs"], closed)
    assert abs(block["weight"] - 5955.465569) < 1e-5 and abs(block["weight"] - weight) < 1e-6
    assert abs(block["volume"] - 229.0563681) < 1e-6
    assert abs(block["areas"]["joint"] - 54.0264789) < 1e-6 and abs(block["areas"]["joint"] - length) < 1e-9
    assert abs(block["areas"]["upper_face"] - 10.35144985) < 1e-7
    # the same dip towards the face (an upper face that rises) is another block: the sign matters. Not in the FS (W
    # and the length of the plane both grow with x, so c L / W does not change), in the weight and the volume
    rising = _case_c(UpperFace(10.0, 180.0, True, 7.5))
    assert rising["volume"] > 229.0563681 + 20.0 and rising["weight"] > 5955.465569 + 500.0, rising["volume"]


# ------------------------------------------------------------ T2: the dialog says it and offers the turn (RF-1)


def _type(box, text: str) -> None:
    """Write ``text`` in a number box as the user does: select all and type."""

    from _gui import qapp

    box.lineEdit().selectAll()
    box.lineEdit().insert(text)
    qapp().processEvents()


def _leave(box) -> None:
    """The focus leaves the box (a click elsewhere)."""

    from _gui import qapp
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QFocusEvent
    from PySide6.QtWidgets import QApplication

    QApplication.sendEvent(box, QFocusEvent(QEvent.Type.FocusOut, Qt.FocusReason.MouseFocusReason))
    qapp().processEvents()


def test_t2_the_dialog_says_how_a_negative_dip_is_written_and_offers_the_turn():
    from _gui import program, qapp
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QDialogButtonBox

    with program() as app:
        window = app.new_project()
        window.do_slope_geometry()
        dialog = window.slope_dialog
        editor = dialog.editor
        dip, direction = editor.boxes["upper_face.dip"], editor.boxes["upper_face.dip_direction"]
        ok = dialog.buttons.button(QDialogButtonBox.StandardButton.Ok)
        button = editor.turn_button
        assert not button.isVisible() and button.focusPolicy() == Qt.FocusPolicy.NoFocus
        _type(direction, "180")
        _type(dip, "-10")
        said = dialog.reason_label.text()
        assert said.startswith("Upper face dip: Must be 0° or greater; an upper face that goes down away from the "
                               "crest is written with a positive dip and the dip direction turned 180°"), said
        assert said.endswith("10.00° towards 0.00°"), said
        assert not ok.isEnabled() and ok.toolTip() == said
        assert button.isVisible() and button.text() == "Use 10.00° towards 0.00° (it is -10.00° towards 180.00°)"
        # the focus leaves the box: what was written stays (RF-2, OGR-CoreBlock v0.1.18), and so does the offer
        _leave(dip)
        assert dip.lineEdit().text() == "-10°" and dip.invalid_reason() == "Must be 0° or greater"
        assert button.isVisible() and button.text() == "Use 10.00° towards 0.00° (it is -10.00° towards 180.00°)"
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        qapp().processEvents()
        assert (dip.internal_value(), direction.internal_value()) == (10.0, 0.0)
        assert dip.invalid_reason() == "" and ok.isEnabled() and not button.isVisible()
        assert not dialog.reason_label.isVisible()
        dialog.accept()
        qapp().processEvents()
        upper = window.document.project.section("slope").upper_face
        assert (upper.dip, upper.dip_direction) == (10.0, 0.0)
        assert window.document.history.steps() == ["Slope geometry"]


def test_t2_a_dip_from_0_or_out_of_the_turn_offers_nothing():
    from _gui import program

    with program() as app:
        window = app.new_project()
        window.do_slope_geometry()
        dialog = window.slope_dialog
        editor = dialog.editor
        dip = editor.boxes["upper_face.dip"]
        heights = {}
        for text, offered in (("-10", True), ("10", False), ("-5", True), ("-91", False), ("95", False),
                              ("-90", True), ("0", False)):
            _type(dip, text)
            assert editor.turn_button.isVisible() == offered, (text, editor.turn_button.isVisible())
            assert ("turned 180°" in dialog.reason_label.text()) == offered, (text, dialog.reason_label.text())
            heights[text] = editor.sizeHint().height()
        # the button has its room when hidden (R01-15): a bad dip with and without it, the same height
        assert heights["-10"] == heights["-91"] == heights["95"], heights
        # a dip direction out of its range: nothing to turn, the reason of that box
        _type(dip, "-10")
        _type(editor.boxes["upper_face.dip_direction"], "400")
        assert not editor.turn_button.isVisible()
        dialog.reject()


def test_t2_in_spanish():
    from _gui import program, qapp
    from ogr_ui.i18n import current_language, set_language

    before = current_language()
    try:
        with program() as app:
            set_language("es")
            window = app.new_project()
            window.do_slope_geometry()
            dialog = window.slope_dialog
            editor = dialog.editor
            _type(editor.boxes["upper_face.dip"], "-20")
            said = dialog.reason_label.text()
            assert said.startswith("Buzamiento de la cara superior: ") and "girada 180°: 20.00° hacia 5.00°" in said, \
                said
            assert editor.turn_button.text() == "Usar 20.00° hacia 5.00° (es -20.00° hacia 185.00°)"
            editor.turn_button.click()
            qapp().processEvents()
            dialog.accept()
            qapp().processEvents()
            upper = window.document.project.section("slope").upper_face
            assert (upper.dip, upper.dip_direction) == (20.0, 5.0)
    finally:
        set_language(before)  # rule 5


# ------------------------------------------------------------ RF-2: what was written stays (OGR-CoreBlock v0.1.18)


def test_rf2_a_number_out_of_range_stays_written_with_its_reason_after_leaving_the_box_or_enter():
    """The cases of the evidence: «-20» in the upper face dip at 4° (it went back to 4° with the error), «150» and
    Enter in a dip (it went back to 15°, the last value acceptable while typing)."""

    from _gui import program, qapp
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QDialogButtonBox

    with program() as app:
        window = app.new_project()
        window.do_slope_geometry()
        dialog = window.slope_dialog
        editor = dialog.editor
        dip = editor.boxes["upper_face.dip"]
        dip.set_internal(4.0)
        _type(dip, "-20")
        _leave(dip)
        assert dip.lineEdit().text() == "-20°" and dip.invalid_reason() == "Must be 0° or greater"
        assert "20.00° towards 5.00°" in dialog.reason_label.text()
        face = editor.boxes["face.dip"]
        _type(face, "150")
        QTest.keyClick(face.lineEdit(), Qt.Key.Key_Return)
        qapp().processEvents()
        assert face.lineEdit().text() == "150°" and face.invalid_reason() == "Must be 90° or less"
        assert not dialog.buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled()
        dialog.reject()
        qapp().processEvents()
        assert window.document.history.steps() == []


def test_rf2_a_number_out_of_range_in_a_joint_set_is_not_kept_when_another_set_is_chosen():
    """The joint sets store their boxes while they are edited: a number out of range is not stored, so choosing another
    set (whose boxes are valid) cannot apply it unseen."""

    from _gui import program, qapp

    with program() as app:
        window = app.new_project()
        window.do_joint_orientations()
        dialog = window.joint_dialog
        editor = dialog.editor
        editor.add_family()
        editor.list.setCurrentRow(0)
        qapp().processEvents()
        _type(editor.planar_limits, "-5")
        assert editor.planar_limits.invalid_reason() and editor.invalid_reason()
        editor.list.setCurrentRow(1)
        qapp().processEvents()
        assert [family.planar_lateral_limits for family in editor.families] == [20.0, 20.0]
        assert editor.invalid_reason() == ""
        dialog.reject()


def test_rf2_a_trend_out_of_range_is_not_kept_under_the_normal_of_the_face():
    """A pressure normal to its face shows the normal's trend and plunge and keeps those written (R01-25): one out of
    range is not kept, the stored one is."""

    from _gui import qapp

    from ogr_suprablock.gui.load_dialogs import PressureEditor
    from ogr_suprablock.core.loads.model import NORMAL

    with analyses():
        workspace = Workspace()
        pid = call(workspace, "project_new")["project_id"]
        got = call(workspace, "loads_get", project_id=pid)
    editor = PressureEditor(got["loads"], _units(), got["design"], normals=got.get("normal_directions"))
    try:
        face = "slope_face"
        stored = (editor.loads.slope_face.trend, editor.loads.slope_face.plunge)
        editor.apply[face].setChecked(True)
        _type(editor.boxes[f"{face}.plunge"], "95")
        assert editor.boxes[f"{face}.plunge"].invalid_reason()
        orientation = editor.choices[f"{face}.orientation"]
        orientation.setCurrentIndex(orientation.findData(NORMAL))
        qapp().processEvents()
        assert editor.kept[face] == stored, (editor.kept[face], stored)
        assert editor.invalid_reason() == "", editor.invalid_reason()
    finally:
        editor.deleteLater()
        qapp().processEvents()


def _units():
    from ogr_coreblock.ui.editors.model import Units

    from ogr_suprablock.api import units as unit_systems

    return Units(system=unit_systems.system(unit_systems.DEFAULT_UNITS))
