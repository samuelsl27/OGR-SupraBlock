# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-25: the initial values that made extra work, and the automatic length that gave unsafe factors.

The external values (rule 1) are those of the program of reference, computed by hand with the automatic length ticked
in both programs: tutorial 1 of its wedge program, the planar block of joint 45/052 (its screens, three decimals).
"""

from __future__ import annotations

from dataclasses import replace

from ogr_suprablock.core.joints.model import Family, JointProperty, Joints, Orientation, default_parameters
from ogr_suprablock.core.loads.model import Loads, PointLoad
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import AUTOMATIC_LENGTH, Material, Slope, SlopeFace, UpperFace, analysis_length
from ogr_suprablock.core.slope.section import SlopeSection
from ogr_suprablock.core.toppling.analysis import toppling_results
from ogr_suprablock.core.water.model import CUSTOM_PRESSURE, Groundwater, Water

# ------------------------------------------------------------ T1: the automatic length (RF-2)

#: tutorial 1 of the wedge program of reference (its step 9: «Changing Input Data»), with the automatic length
TUTORIAL_1 = Slope(face=SlopeFace(65.0, 45.0, 20.0, False, True, 25.0), upper_face=UpperFace(10.0, 45.0, True, 7.5),
                   material=Material(27.0))
#: the water of its step 3 («Filled Fissures»: the mean pressure γw H / 6 on the joints, as the review mounted it)
WATER_3 = 35.60656857145643


def _joints(water: float = 0.0) -> Joints:
    prop = JointProperty("p1", "P1", "#e69f00", "mohr_coulomb", {**default_parameters(), "mohr_coulomb": (25.0, 30.0,
                                                                                                          0.0)},
                         water_pressure=water)
    family = Family("f1", "Set", "#e69f00", base_property="p1", orientations=(Orientation(45.0, 52.0, "p1"),))
    return Joints((prop,), (family,))


def _planar_fs(slope: Slope, step_3: bool = False) -> float:
    options = PlanarOptions()
    if step_3:  # its external force: 10 MN, 225/20, on the upper face
        options = PlanarOptions(water=Water(groundwater=Groundwater(CUSTOM_PRESSURE)),
                                loads=Loads(point_loads=(PointLoad(225.0, 20.0, 10000.0, "upper_face"),)))
    [block] = planar_results(slope, _joints(WATER_3 if step_3 else 0.0), options)["blocks"]
    return block["fs"]


def test_the_planar_block_of_tutorial_1_with_the_automatic_length_is_the_one_of_the_reference():
    """With the automatic length the program of reference gives 0.975 dry and 0.852 with the water of step 3 and the
    external force: a slope 25 m long. Per metre (1 m given) the block of this oblique joint is another one: 0.924, and
    3.007 with the force whole on one metre of slope, the unsafe side (the evidence of the spec)."""

    assert abs(_planar_fs(TUTORIAL_1) - 0.975) < 5e-4
    assert abs(_planar_fs(TUTORIAL_1, step_3=True) - 0.852) < 5e-4
    per_metre = replace(TUTORIAL_1, face=replace(TUTORIAL_1.face, use_default_length=False, length=1.0))
    assert abs(_planar_fs(per_metre) - 0.924) < 5e-4
    assert abs(_planar_fs(per_metre, step_3=True) - 3.007) < 5e-4


def test_the_automatic_length_is_25_m_for_the_planar_failure_and_the_toppling_and_none_for_the_wedge():
    """RF-2: whatever the length written beside the box; the wedge is not limited (the help of the reference)."""

    automatic = replace(TUTORIAL_1, face=replace(TUTORIAL_1.face, length=3.0))
    assert AUTOMATIC_LENGTH == 25.0 and analysis_length(automatic) == 25.0
    assert analysis_length(replace(automatic, face=replace(automatic.face, use_default_length=False))) == 3.0
    assert slope_geometry(automatic).length_limit is None
    planar = planar_results(automatic, _joints())
    assert planar["slope_length"] == 25.0 and planar["blocks"][0]["slope_length"] == 25.0
    from test_toppling_analysis import prop, toppling_joints

    toppling = toppling_results(automatic, toppling_joints(((70.0, 225.0),), 2.0, prop("p1")))
    assert toppling["slope_length"] == 25.0


def test_the_fingerprint_says_the_automatic_length():
    """Plan, decision 4: with the box the fingerprint changes (a result of an earlier version, per metre, is out of
    date) and does not depend on the length written; without it, it is the one it was."""

    section = SlopeSection()
    automatic = section.fingerprint_data(TUTORIAL_1)
    assert automatic["face"]["length"] == {"automatic": 25.0}
    other = section.fingerprint_data(replace(TUTORIAL_1, face=replace(TUTORIAL_1.face, length=3.0)))
    assert other == automatic
    given = section.fingerprint_data(replace(TUTORIAL_1, face=replace(TUTORIAL_1.face, use_default_length=False)))
    assert given["face"]["length"] == 25.0 and given["face"]["use_default_length"] is False


# ------------------------------------------------------------ T2: format 20 and the notice on opening (RF-1, RF-5)


def test_a_file_of_version_19_keeps_its_loads_and_says_when_the_automatic_length_changes():
    """Plan, decision 5: the pressures and point loads of a file of version 19 are by trend and plunge, and its
    fingerprint does not change; with the automatic length and the planar failure, opening says it."""

    import json

    from _fakes import UNIT_KEYS, analyses
    from _gui import folder
    from _shared import ROOT

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project import fileformat

    data = (ROOT / "tests" / "data" / "format_v19.ogrsb").read_bytes()
    with analyses():
        old = fileformat.from_bytes(data, UNIT_KEYS)
    assert old.converted_from == 19
    assert old.project.section("loads").slope_face.orientation == "trend_plunge"
    document = json.loads(data.decode("utf-8"))
    document["model"]["loads"]["point_loads"] = [{"trend": 225.0, "plunge": 20.0, "magnitude": 10.0, "face": "slope_face",
                                                  "height_below_crest": 2.0, "distance_from_crest": 0.0,
                                                  "action": "variable", "effect": "neutral", "distribution": None}]
    document["model"]["slope"]["face"]["use_default_length"] = True
    document["model"]["settings"]["analyses"] = {"wedge": True, "planar": True, "toppling": False}
    with folder() as where:
        path = where / "old.ogrsb"
        path.write_text(json.dumps(document), encoding="utf-8")
        workspace = Workspace(auto_compute=False)
        opened = call(workspace, "project_open", path=str(path))
        assert opened["automatic_length"]["code"] == "file.automatic_length"
        loads = workspace.get(opened["project_id"]).project.section("loads")
        assert loads.point_loads[0].orientation == "trend_plunge" and loads.point_loads[0].trend == 225.0
        document["model"]["slope"]["face"]["use_default_length"] = False
        path.write_text(json.dumps(document), encoding="utf-8")
        again = call(Workspace(auto_compute=False), "project_open", path=str(path))
        assert "automatic_length" not in again and "converted" in again


# ------------------------------------------------------------ T3: normal to the face (RF-1)


def _with_loads(loads, slope=None):
    from ogr_suprablock.core.project.model import default_project

    project = default_project("metric_kpa").with_section("loads", loads)
    return project if slope is None else project.with_section("slope", slope)


def test_a_load_normal_to_its_face_takes_the_direction_of_a_bolt_normal_to_it():
    """RF-1: with the face 65/185 the normal towards the rock is 5/25, the direction a bolt normal to the face takes (the
    initial one of the dialog of bolts of the reference); a pressure and a point load normal to the face act along it
    in the wedge, the planar failure and the toppling, as with 5/25 given."""

    from ogr_suprablock.core.loads.model import NORMAL, FacePressure
    from ogr_suprablock.core.planar.analysis import compute as planar_compute
    from ogr_suprablock.core.slope.geometry import normal_directions
    from ogr_suprablock.core.toppling.analysis import compute as toppling_compute
    from ogr_suprablock.core.wedge.analysis import compute as wedge_compute

    normals = normal_directions(Slope())
    assert abs(normals["slope_face"][0] - 5.0) < 1e-9 and abs(normals["slope_face"][1] - 25.0) < 1e-9
    assert abs(normals["upper_face"][1] - 90.0) < 1e-9  # the upper face is flat: straight down
    normal = Loads(slope_face=FacePressure(True, 0.0, 0.0, 30.0, orientation=NORMAL),
                   point_loads=(PointLoad(0.0, 0.0, 500.0, height_below_crest=5.0, orientation=NORMAL),))
    given = Loads(slope_face=FacePressure(True, 5.0, 25.0, 30.0),
                  point_loads=(PointLoad(5.0, 25.0, 500.0, height_below_crest=5.0),))
    dry = Loads()
    for compute in (wedge_compute, planar_compute, toppling_compute):
        fs = [compute(_with_loads(loads), lambda: False, lambda *a: None)["min_fs"] for loads in (normal, given, dry)]
        assert abs(fs[0] - fs[1]) < 1e-12 and abs(fs[0] - fs[2]) > 1e-6, (compute.__module__, fs)  # rule 7


def test_the_fingerprint_of_the_loads_leaves_out_what_does_not_move():
    """Plan, decision 7: by trend and plunge without the orientation (the fingerprint of before format 20), normal
    without the trend and plunge."""

    from ogr_suprablock.core.loads.model import NORMAL, FacePressure
    from ogr_suprablock.core.loads.section import LOADS

    given = LOADS.fingerprint_data(Loads(slope_face=FacePressure(True, 5.0, 25.0, 30.0)))
    assert "orientation" not in given["pressure"]["slope_face"] and given["pressure"]["slope_face"]["trend"] == 5.0
    one = LOADS.fingerprint_data(Loads(slope_face=FacePressure(True, 5.0, 25.0, 30.0, orientation=NORMAL)))
    other = LOADS.fingerprint_data(Loads(slope_face=FacePressure(True, 90.0, 0.0, 30.0, orientation=NORMAL)))
    assert one == other and "trend" not in one["pressure"]["slope_face"]


def test_new_loads_are_normal_and_the_api_gives_the_normals():
    """RF-1, RF-4: the pressures of a new project and a point load without direction are normal; one with a trend is by
    trend and plunge; ``loads_get`` and ``support_get`` give the normal of each face."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace

    workspace = Workspace(auto_compute=False)
    pid = call(workspace, "project_new")["project_id"]
    got = call(workspace, "loads_get", project_id=pid)
    assert got["loads"]["pressure"]["slope_face"]["orientation"] == "normal"
    assert [round(v, 9) for v in got["normal_directions"]["slope_face"]] == [5.0, 25.0]
    assert call(workspace, "support_get", project_id=pid)["normal_directions"] == got["normal_directions"]
    call(workspace, "point_loads_set", project_id=pid, loads=[{"magnitude": 10.0}, {"magnitude": 5.0, "trend": 90.0}])
    rows = workspace.get(pid).project.section("loads").point_loads
    assert [r.orientation for r in rows] == ["normal", "trend_plunge"]
    call(workspace, "pressure_loads_set", project_id=pid, upper_face={"apply": True, "pressure": 5.0, "plunge": 60.0})
    assert workspace.get(pid).project.section("loads").upper_face.orientation == "trend_plunge"


# ------------------------------------------------------------ T5: the loads the standard cancels (RF-3)


def test_a_load_the_standard_makes_nil_is_said():
    """RF-3: with the Eurocode 7 (DA1, C1) a variable favourable pressure and point load have the partial factor 0
    (EN 1997-1, table A.3): said, in the warnings of the window too; neutral or without a standard, nothing."""

    from _gui import program, qapp
    from ogr_coreblock.design import NONE, STANDARDS

    from ogr_suprablock.core.loads.blocks import cancelled_loads
    from ogr_suprablock.core.loads.model import FacePressure

    ec7 = STANDARDS["eurocode_7_da1_c1"]
    loads = Loads(slope_face=FacePressure(True, 5.0, 25.0, 30.0, effect="favourable"),
                  point_loads=(PointLoad(0.0, 0.0, 10.0, effect="favourable"), PointLoad(0.0, 0.0, 10.0)))
    said = cancelled_loads(loads, ec7)
    assert [s.code for s in said] == ["loads.cancelled_slope_face", "loads.cancelled_point_load"]
    assert str(said[1].as_dict()["fields"]["number"]) == "1"
    assert cancelled_loads(loads, NONE) == []
    with program() as app:
        window = app.new_project()
        window.run("settings_set", compute=False, design_standard={"name": ec7.name, "predefined": True,
                                                                    "factors": list(ec7.factors)})
        window.run("pressure_loads_set", compute=False, slope_face={"apply": True, "pressure": 25.0,
                                                                    "effect": "favourable"})
        window.changed()
        qapp().processEvents()
        assert any("cancels the pressure on the slope face" in n for n in window.notes_label.notes)
        window.do_pressure_loads()
        note = window.load_dialog.editor.cancelled
        assert not note.isHidden() and "cancels the pressure" in note.text()
        effect = window.load_dialog.editor.choices["slope_face.effect"]
        effect.setCurrentIndex(effect.findData("unfavourable"))
        qapp().processEvents()
        assert note.isHidden()
        window.load_dialog.reject()


# ------------------------------------------------------------ T6: two properties (RF-7)


def test_a_new_project_brings_two_joint_properties_and_computes_as_before():
    """RF-7: «Joint property 1» and «2» (in the language of the window), the set and the base of the toppling on the
    first, as the reference (its captures 050 and 052); the factors of the default project do not change."""

    from _gui import program

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project.model import default_project

    workspace = Workspace(auto_compute=True)
    pid = call(workspace, "project_new")["project_id"]
    joints = workspace.get(pid).project.section("joints")
    assert [p.name for p in joints.properties] == ["Joint property 1", "Joint property 2"]
    assert joints.families[0].base_property == "p1" and {o.property for o in joints.families[0].orientations} == {"p1"}
    before = default_project("metric_kpa")  # one property, as the files converted take it
    assert len(before.section("joints").properties) == 1
    results = {key: found.data["min_fs"] for key, found in workspace.get(pid).results.items()}
    assert abs(results["wedge"] - 0.989) < 5e-4 and abs(results["planar"] - 1.213) < 5e-4
    assert abs(results["toppling"] - 0.85) < 5e-3  # the three of the reference (its capture 050)
    with program() as app:
        from ogr_ui.i18n import set_language

        set_language("es")
        try:
            window = app.new_project()
            names = [p.name for p in window.document.project.section("joints").properties]
        finally:
            set_language("en")
        assert names == ["Propiedad de junta 1", "Propiedad de junta 2"], names


# ------------------------------------------------------------ T7: a spot bolt with a click (RF-8)


def test_the_place_of_a_spot_bolt_is_the_point_of_the_slope_the_line_of_sight_meets():
    """RF-8: on the slope face from the crest to the toe, on the upper face up to the bench width, within the length
    given; elsewhere none."""

    import numpy as np

    from ogr_suprablock.core.support.layout import frame, spot_on_slope

    slope = Slope()  # 65/185, 15 m high, 25 m long, bench 7.5 m
    geometry = slope_geometry(slope)
    face, upper = frame(geometry, np.zeros(3), "slope_face"), frame(geometry, np.zeros(3), "upper_face")
    found = spot_on_slope(slope, face.point(2.0, 5.0) + 10.0 * face.normal, -face.normal)
    assert found.face == "slope_face" and abs(found.horizontal - 2.0) < 1e-9 and abs(found.vertical - 5.0) < 1e-9
    found = spot_on_slope(slope, upper.point(-3.0, 4.0) + [0.0, 0.0, 10.0], np.array([0.0, 0.0, -1.0]))
    assert found.face == "upper_face" and abs(found.horizontal + 3.0) < 1e-9 and abs(found.vertical - 4.0) < 1e-9
    toe = 15.0 / np.sin(np.radians(65.0))
    for start, direction in ((face.point(0.0, toe + 1.0) + 10.0 * face.normal, -face.normal),  # below the toe
                             (upper.point(0.0, 8.0) + [0.0, 0.0, 10.0], [0.0, 0.0, -1.0]),  # beyond the bench
                             (face.point(13.0, 5.0) + 10.0 * face.normal, -face.normal),  # beyond the length
                             (face.point(0.0, 5.0) + 10.0 * face.normal, face.normal)):  # looking away
        assert spot_on_slope(slope, start, np.asarray(direction, dtype=float)) is None
    automatic = replace(slope, face=replace(slope.face, use_default_length=True),
                        upper_face=replace(slope.upper_face, use_default_bench_width=True))
    assert spot_on_slope(automatic, face.point(13.0, 5.0) + 10.0 * face.normal, -face.normal).face == "slope_face"
    assert spot_on_slope(automatic, upper.point(0.0, 8.0) + [0.0, 0.0, 10.0], np.array([0.0, 0.0, -1.0])) is not None


def test_a_click_in_a_3d_view_places_a_spot_bolt_there():
    """RF-8, rule 3: «Support > Place Spot Bolt», a left click on the slope face of a 3D view (the pixel of a known
    point, with the projection of OGR-CoreBlock 015), the bolt there, normal to the face, one step of the history;
    a click off the slope adds nothing and says so; Esc leaves."""

    import numpy as np
    from _gui import program, qapp
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    from test_views_camera import _shown, three_d

    from ogr_coreblock.ui.view3d.camera import project

    from ogr_suprablock.core.support.layout import frame

    with program() as app:
        window = _shown(app.new_project())
        with three_d(window) as views:
            pane = views.all.panes["wedge"]
            canvas = pane.view.canvas
            key, _view, rect = canvas.panels()[0]
            face = frame(slope_geometry(Slope()), np.zeros(3), "slope_face")
            target = face.point(1.0, 6.0)
            pixel, _depth = project(canvas.camera(key), target, rect.width(), rect.height())
            spot = QPoint(int(round(rect.left() + pixel[0, 0])), int(round(rect.top() + pixel[0, 1])))
            window.actions_by_key["place_spot_bolt"].trigger()
            assert pane.pick is not None and window.actions_by_key["place_spot_bolt"].isChecked()
            QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, spot)
            qapp().processEvents()
            [bolt] = window.document.project.section("support").spot_bolts
            assert bolt.face == "slope_face" and bolt.orientation == "normal"
            size = max(rect.width(), rect.height())
            camera = canvas.camera(key)
            tolerance = 3.0 * (camera.scale * 2.0 / rect.height() if camera.parallel else 0.5)
            assert abs(bolt.horizontal - 1.0) < tolerance and abs(bolt.vertical - 6.0) < tolerance, (bolt, size)
            assert window.document.history.steps()[-1] == "Spot bolts"
            assert pane.pick is None and not window.actions_by_key["place_spot_bolt"].isChecked()
            assert "Spot bolt 1 placed on the slope face" in window.statusBar().currentMessage()
            # off the slope: the corner of the panel looks at the sky
            window.actions_by_key["place_spot_bolt"].trigger()
            QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                             QPoint(int(rect.left()) + 2, int(rect.top()) + 2))
            qapp().processEvents()
            assert len(window.document.project.section("support").spot_bolts) == 1
            assert window.statusBar().currentMessage().startswith("That is not the slope face")
            QTest.keyClick(window, Qt.Key.Key_Escape)
            qapp().processEvents()
            assert pane.pick is None and not window.actions_by_key["place_spot_bolt"].isChecked()


# ------------------------------------------------------------ T4: what the normal uses, in the dialogs (RF-4)


def test_the_dialogs_show_off_the_direction_the_normal_takes_and_start_from_it():
    """RF-4: the pressure, a point load and a spot bolt normal to their face show, off, the trend and plunge they take
    (the face 50/180 of the evidence: 0/40, where the dialog of bolts showed 5/25); by trend and plunge, they start
    from them; while normal, the trend and plunge written stay (the fingerprint of the bolt does not change)."""

    from _gui import program, qapp

    from ogr_suprablock.core.project.fingerprint import model_fingerprint

    with program() as app:
        window = app.new_project()
        window.run("slope_geometry_set", compute=False, face={"dip": 50.0, "dip_direction": 180.0},
                   upper_face={"dip_direction": 180.0})
        window.do_pressure_loads()
        editor = window.load_dialog.editor
        editor.apply["slope_face"].setChecked(True)
        qapp().processEvents()
        trend, plunge = editor.boxes["slope_face.trend"], editor.boxes["slope_face.plunge"]
        assert not trend.isEnabled() and "Normal to the face" in trend.toolTip()
        assert abs(trend.internal_value() - 0.0) < 1e-6 and abs(plunge.internal_value() - 40.0) < 1e-6
        assert editor.values()["slope_face"]["trend"] == 0.0 and editor.values()["slope_face"]["plunge"] == 0.0
        orientation = editor.choices["slope_face.orientation"]
        orientation.setCurrentIndex(orientation.findData("trend_plunge"))
        qapp().processEvents()
        assert trend.isEnabled() and abs(editor.values()["slope_face"]["plunge"] - 40.0) < 1e-6
        window.load_dialog.reject()

        window.do_point_loads()
        table = window.load_dialog.editor
        table.add_rows(1)
        qapp().processEvents()
        assert table.table.cellWidget(0, 8).currentData() == "normal"
        assert abs(float(table.table.item(0, 1).text()) - 40.0) < 1e-6
        assert not (table.table.item(0, 1).flags() & table.table.item(0, 1).flags().ItemIsEditable)
        assert table.rows()[0]["plunge"] == 0.0  # what it keeps
        table.take_text("10\t20\t30\n")  # six columns or fewer: by trend and plunge, as given
        assert table.rows()[1]["orientation"] == "trend_plunge" and table.rows()[1]["plunge"] == 20.0
        window.load_dialog.reject()

        window.run("spot_bolts_set", compute=False, bolts=[{"face": "slope_face", "vertical": 3.0}])
        before = model_fingerprint(window.document.project)
        window.do_spot_bolts()
        dialog = window.support_dialog
        bolts = dialog.editor
        assert not bolts.trend.isEnabled() and abs(bolts.plunge.internal_value() - 40.0) < 1e-6
        assert abs(bolts.trend.internal_value()) < 1e-6
        dialog.buttons.button(dialog.buttons.StandardButton.Ok).click()
        qapp().processEvents()
        assert model_fingerprint(window.document.project) == before


# ------------------------------------------------------------ T8: the 25 m said (RF-2)


def test_the_slope_dialog_and_the_report_say_the_25_m():
    """RF-2: under the box, and in the row of the slope length of the report."""

    from _gui import program
    from PySide6.QtWidgets import QLabel
    from test_report_r01_10 import _computed, _items, _report

    from ogr_suprablock.core.project.model import default_project

    with program() as app:
        window = app.new_project()
        window.do_slope_geometry()
        label = window.slope_dialog.findChild(QLabel, "automatic_length")
        assert "25 m" in label.text() and "wedges are not limited" in label.text()
        window.slope_dialog.reject()
    project = default_project("metric_kpa")
    slope = project.section("slope")
    project = project.with_section("slope", replace(slope, face=replace(slope.face, use_default_length=True)))
    workspace, pid = _computed(project)
    rows = {}
    for kind, value in _items(_report(workspace, pid, "en")["html"]):
        if kind == "table":
            rows.update({r[0]: r[1] for r in value if len(r) == 2})
    assert rows["Slope length"].startswith("Automatic: 25 m in the planar failure and the toppling"), rows["Slope length"]
