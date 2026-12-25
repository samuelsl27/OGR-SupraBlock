# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R01-04: the angle of Barton-Bandis, φr + JRC · log₁₀(JCS/σn), limited to 70° (Barton and Choubey 1977; Hoek 2007,
ch. 4) by an option of the project settings, ticked by default; untick it to compute as Miller (1988) did.

External checks (rule 1): the closed form of a dry planar block without cohesion, FS = tan θ / tan ψ (Hoek and Bray
1981), and the equality with Mohr-Coulomb of c = 0 and φ = 70° when every joint is above 70°."""

from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path

from ogr_suprablock.core.joints.model import JointProperty, default_parameters
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.project.sections import SETTINGS

DATA = Path(__file__).resolve().parent / "data"


def _error(function, *args, **kwargs) -> FieldError:
    try:
        function(*args, **kwargs)
    except FieldError as error:
        return error
    raise AssertionError("accepted")


def _with_limit(project, on: bool):
    return project.with_section("settings", replace(project.section("settings"), barton_bandis_limit=on))


def _with_barton_bandis(project):
    """``project`` with its first joint property of Barton-Bandis."""

    joints = project.section("joints")
    first = replace(joints.properties[0], model="barton_bandis")
    return project.with_section("joints", replace(joints, properties=(first,) + joints.properties[1:]))


# ------------------------------------------------------------ the option and the file (RF-5)


def test_the_option_is_ticked_by_default_and_reads_back_by_its_path():
    settings = SETTINGS.default()
    assert settings.barton_bandis_limit is True
    written = SETTINGS.write(replace(settings, barton_bandis_limit=False))
    assert written["strength"] == {"barton_bandis_limit": False}
    assert SETTINGS.read(written, "model.settings").barton_bandis_limit is False
    written["strength"]["barton_bandis_limit"] = "yes"
    error = _error(SETTINGS.read, written, "model.settings")
    assert error.path == "model.settings.strength.barton_bandis_limit" and error.said.code == "field.type"


def test_every_earlier_file_opens_with_the_limit():
    """Plan, decision 2: a file of version 16 or earlier opens with the limit, the side this spec corrects."""

    from _fakes import UNIT_KEYS, analyses

    from ogr_suprablock.core.project import fileformat

    assert fileformat.CURRENT_VERSION == 30
    with analyses():  # the samples were written with no analysis registered
        for version in range(1, 17):
            loaded = fileformat.from_bytes((DATA / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
            assert loaded.converted_from == version, version
            assert loaded.project.section("settings").barton_bandis_limit is True, version
        current = (DATA / "format_v30.ogrsb").read_bytes()
        assert fileformat.from_bytes(current, UNIT_KEYS).converted_from is None
        sixteen = fileformat.from_bytes((DATA / "format_v16.ogrsb").read_bytes(), UNIT_KEYS)
        assert fileformat.to_bytes(sixteen.project, sixteen.results, "0.0.0", "0.0.0") == current


def test_the_fingerprint_takes_the_option_only_with_barton_bandis():
    """Plan, decision 3: without Barton-Bandis the option moves nothing and the fingerprint stays that of format 16; with
    it, the option is in the fingerprint."""

    project = default_project("metric_kpa")
    assert all(p.model != "barton_bandis" for p in project.section("joints").properties)
    assert model_fingerprint(_with_limit(project, False)) == model_fingerprint(project)
    rough = _with_barton_bandis(project)
    assert model_fingerprint(rough) != model_fingerprint(project)
    assert model_fingerprint(_with_limit(rough, False)) != model_fingerprint(rough)


def test_a_result_of_a_file_of_version_16_without_barton_bandis_stays_current():
    from _fakes import UNIT_KEYS

    from ogr_suprablock.core.project import fileformat
    from ogr_suprablock.core.project.compute import compute

    project = default_project("metric_kpa")
    results = compute(project, keys=("planar",))
    document = json.loads(fileformat.to_bytes(project, results, "0.0.0", "0.0.0"))
    document["format_version"] = 16
    del document["model"]["settings"]["strength"]
    loaded = fileformat.from_document(document, UNIT_KEYS)
    assert loaded.converted_from == 16 and loaded.project == project
    assert loaded.results["planar"].is_current(loaded.project)
    # with Barton-Bandis, a result of version 16 is out of date: its fingerprint, which had no option, was computed
    # without the limit, and the number may change
    from ogr_suprablock.core.project import fingerprint
    from ogr_suprablock.core.project.sections import SECTIONS

    rough = _with_barton_bandis(project)
    document = json.loads(fileformat.to_bytes(rough, compute(rough, keys=("planar",)), "0.0.0", "0.0.0"))
    document["format_version"] = 16
    del document["model"]["settings"]["strength"]
    document["results"]["planar"]["model_fingerprint"] = fingerprint._digest(
        {key: SECTIONS[key].fingerprint_data(value) for key, value in rough.sections.items()
         if not getattr(SECTIONS[key], "results_independent", False)})  # as version 16 wrote it
    loaded = fileformat.from_document(document, UNIT_KEYS)
    assert loaded.converted_from == 16 and loaded.project == rough
    assert not loaded.results["planar"].is_current(loaded.project)


# ------------------------------------------------------------ the limit in the three failures (RF-1, RF-3, RF-4)

#: the slope of the evidence of R01-04: planar 50°/35°, 20 m, JRC 20, φr 25°, γ 26 kN/m³
JCS_MPA = (5.0, 10.0, 20.0, 30.0, 50.0, 80.0, 100.0, 120.0, 130.0, 200.0, 300.0)


def _barton_bandis(key, jrc, jcs, residual, waviness=0.0):
    return JointProperty(key, key, "#e69f00", "barton_bandis",
                         {**default_parameters(), "barton_bandis": (jrc, jcs, residual)}, waviness)


def _mohr_coulomb_70(key):
    return JointProperty(key, key, "#e69f00", "mohr_coulomb",
                         {**default_parameters(), "mohr_coulomb": (0.0, 70.0, 0.0)})


def _planar(prop, limit=True):
    from test_planar_validation import _slope

    from ogr_suprablock.core.joints.model import Family, Joints, Orientation
    from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results

    family = Family("f1", "Set", "#e69f00", base_property=prop.key, orientations=(Orientation(35.0, 180.0, prop.key),))
    data = planar_results(_slope(50.0, 20.0), Joints((prop,), (family,)), PlanarOptions(barton_bandis_limit=limit))
    [block] = data["blocks"]
    assert data["barton_bandis_limit"] is limit
    return block


def _angle(jrc, jcs, residual, stress):
    return residual + jrc * math.log10(jcs / stress)


def test_the_planar_block_of_the_evidence_with_the_limit_is_the_closed_form():
    """RF-1, RF-4: FS = tan θ / tan ψ (Hoek and Bray 1981, dry, without cohesion), with θ at most 70° (3.9238 from
    JCS 20 MPa on) with the limit; without it, the angle as it is up to 90° (the FS of 146.6 at 120 MPa) and 70°
    from 90° on (Miller 1988; OGR-CoreBlock 005, RF-9)."""

    tan35 = math.tan(math.radians(35.0))
    for jcs in JCS_MPA:
        limited = _planar(_barton_bandis("p1", 20.0, jcs * 1000.0, 25.0))
        stress = limited["normal_stress"]
        theta = _angle(20.0, jcs * 1000.0, 25.0, stress)
        assert abs(limited["fs"] - math.tan(math.radians(min(theta, 70.0))) / tan35) < 1e-9, (jcs, limited["fs"])
        free = _planar(_barton_bandis("p1", 20.0, jcs * 1000.0, 25.0), limit=False)
        assert free["normal_stress"] == stress
        expected = math.tan(math.radians(theta if theta < 90.0 else 70.0)) / tan35
        assert abs(free["fs"] - expected) < 1e-9 * expected, (jcs, free["fs"])
    assert abs(_planar(_barton_bandis("p1", 20.0, 2e4, 25.0))["fs"] - 3.9238) < 5e-5
    assert abs(_planar(_barton_bandis("p1", 20.0, 1.2e5, 25.0), limit=False)["fs"] - 146.6) < 0.05


def test_the_waviness_is_added_outside_the_limit():
    """Reevaluation, point 4: the waviness is another roughness, added to the limited angle (OGR-CoreBlock 005)."""

    tan35 = math.tan(math.radians(35.0))
    block = _planar(_barton_bandis("p1", 20.0, 1e5, 25.0, waviness=5.0))
    expected = (math.tan(math.radians(70.0)) + math.tan(math.radians(5.0))) / tan35
    assert abs(block["fs"] - expected) < 1e-9


def _wedge(first, second, limit=True):
    from test_wedge_validation import _slope

    from ogr_suprablock.core.joints.model import Family, Joints, Orientation
    from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

    family = Family("f1", "Set", "#e69f00", base_property=first.key,
                    orientations=(Orientation(45.0, 125.0, first.key), Orientation(70.0, 225.0, second.key)))
    data = wedge_results(_slope((65.0, 185.0), (12.0, 185.0), 33.0), Joints((first, second), (family,)),
                         WedgeOptions(barton_bandis_limit=limit))
    [wedge] = data["wedges"]
    assert data["barton_bandis_limit"] is limit
    return wedge


def test_a_wedge_above_70_degrees_is_the_wedge_of_mohr_coulomb_of_70_degrees():
    """RF-1: with both joints above 70°, the limited joints are those of c = 0 and φ = 70° (spec 004, validated);
    without the limit the wedge is stronger."""

    rough = _barton_bandis("p1", 20.0, 2e4, 30.0), _barton_bandis("p2", 20.0, 2e4, 30.0)
    limited = _wedge(*rough)
    for face in limited["faces"]:  # 84° and 75.5°: limited, and below 90° without the limit
        assert 70.0 < _angle(20.0, 2e4, 30.0, face["normal_stress"]) < 90.0
    expected = _wedge(_mohr_coulomb_70("p1"), _mohr_coulomb_70("p2"))
    assert abs(limited["fs"] - expected["fs"]) < 1e-9 * expected["fs"], (limited["fs"], expected["fs"])
    assert _wedge(*rough, limit=False)["fs"] > limited["fs"] * 1.05


def _toppling(joint, base=None, limit=True):
    from test_toppling_analysis import toppling_joints
    from test_toppling_validation import _slope

    from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results

    data = toppling_results(_slope(92.5, 56.6, 4.0, 35.8), toppling_joints(((60.0, 0.0),), 10.0, joint, base),
                            TopplingOptions(barton_bandis_limit=limit))
    [toppling] = data["orientations"]
    assert data["barton_bandis_limit"] is limit
    return toppling


def test_toppling_above_70_degrees_is_the_toppling_of_mohr_coulomb_of_70_degrees():
    """RF-1: problem 6 of the manual of toppling with joints and base so rough that their angle passes 70° at every
    stress of the blocks: the toppling of c = 0 and φ = 70° (spec 006, validated); without the limit, stronger."""

    joint, base = _barton_bandis("p1", 10.0, 5e5, 45.0), _barton_bandis("p2", 10.0, 5e5, 45.0)
    limited = _toppling(joint, base)
    for block in limited["blocks"]:  # limited, and below 90° without the limit
        assert block["base_normal"] <= 0.0 or 70.0 < _angle(10.0, 5e5, 45.0, block["base_normal"] / 10.0) < 90.0
    expected = _toppling(_mohr_coulomb_70("p1"), _mohr_coulomb_70("p2"))
    assert abs(limited["fs"] - expected["fs"]) < 1e-9 * expected["fs"], (limited["fs"], expected["fs"])
    assert _toppling(joint, base, limit=False)["fs"] > limited["fs"] * 1.05


def _sweep(fs_of):
    """RF-3: the FS never goes down as JCS or JRC go up (the rest the same)."""

    for jrc in (5.0, 10.0, 20.0):
        found = [fs_of(jrc, jcs * 1000.0) for jcs in JCS_MPA]
        assert all(b >= a * (1.0 - 1e-9) for a, b in zip(found, found[1:])), (jrc, found)
    for jcs in (2e4, 1e5):
        found = [fs_of(jrc, jcs) for jrc in (0.0, 2.0, 5.0, 10.0, 15.0, 20.0)]
        assert all(b >= a * (1.0 - 1e-9) for a, b in zip(found, found[1:])), (jcs, found)


def test_with_the_limit_a_stronger_rock_never_gives_a_lower_factor_of_safety():
    _sweep(lambda jrc, jcs: _planar(_barton_bandis("p1", jrc, jcs, 25.0))["fs"])
    _sweep(lambda jrc, jcs: _wedge(_barton_bandis("p1", jrc, jcs, 25.0), _barton_bandis("p2", jrc, jcs, 25.0))["fs"])
    _sweep(lambda jrc, jcs: _toppling(_barton_bandis("p1", jrc, jcs, 20.0))["fs"])


def test_the_option_moves_the_number_and_reaches_every_failure():
    """Rule 7, and RF-1: ``options_of`` of the three failures takes it from the settings, so the sensitivity, the
    probabilistic analysis, the bench and the optimization, which build their options with it, take it too."""

    from ogr_suprablock.core.planar.analysis import options_of as planar
    from ogr_suprablock.core.toppling.analysis import options_of as toppling
    from ogr_suprablock.core.wedge.analysis import options_of as wedge

    for on in (True, False):
        settings = replace(SETTINGS.default(), barton_bandis_limit=on)
        assert planar(settings).barton_bandis_limit is on and wedge(settings).barton_bandis_limit is on
        assert toppling(settings).barton_bandis_limit is on
    rough = _barton_bandis("p1", 20.0, 1e5, 25.0)
    assert _planar(rough)["fs"] != _planar(rough, limit=False)["fs"]


def test_a_project_is_computed_with_the_option_of_its_settings():
    """RF-1: through the host of the calculation, as every analysis of the project computes it."""

    from ogr_suprablock.core.project.compute import compute

    project = _with_barton_bandis(default_project("metric_kpa"))
    joints = project.section("joints")
    first = replace(joints.properties[0], parameters={**joints.properties[0].parameters,
                                                       "barton_bandis": (20.0, 2e4, 25.0)})  # 78.6°
    project = project.with_section("joints", replace(joints, properties=(first,) + joints.properties[1:]))
    on = compute(project, keys=("planar",))["planar"].data
    off = compute(_with_limit(project, False), keys=("planar",))["planar"].data
    assert on["min_fs"] < off["min_fs"]


# ------------------------------------------------------------ what passes 70° (RF-2)


def test_each_failure_names_the_joints_whose_angle_passes_70_degrees():
    """RF-2: ``angle_above_70`` lists the joints of a block whose angle of Barton-Bandis passes 70°, limited or not,
    and none below 70° or of another model."""

    assert _planar(_barton_bandis("p1", 20.0, 2e4, 25.0))["angle_above_70"] == ["joint"]  # 73.9°
    assert _planar(_barton_bandis("p1", 20.0, 1e4, 25.0))["angle_above_70"] == []  # 67.9°
    assert _planar(_barton_bandis("p1", 20.0, 5e4, 25.0), limit=False)["angle_above_70"] == ["joint"]
    assert _planar(_mohr_coulomb_70("p1"))["angle_above_70"] == []
    rough = _barton_bandis("p2", 20.0, 2e4, 30.0)
    assert _wedge(_barton_bandis("p1", 20.0, 2e4, 30.0), rough)["angle_above_70"] == ["joint_1", "joint_2"]
    assert _wedge(_mohr_coulomb_70("p1"), rough, limit=False)["angle_above_70"] == ["joint_2"]
    # joint 1 at 105.9 kPa: 30 + 5 · log₁₀(2000 / 105.9) = 36.4°
    assert _wedge(_barton_bandis("p1", 5.0, 2e3, 30.0), _mohr_coulomb_70("p2"))["angle_above_70"] == []
    joint, base = _barton_bandis("p1", 10.0, 5e5, 45.0), _barton_bandis("p2", 10.0, 5e5, 45.0)
    assert _toppling(joint, base)["angle_above_70"] == ["joint", "base"]
    assert _toppling(_mohr_coulomb_70("p1"), base, limit=False)["angle_above_70"] == ["base"]
    assert _toppling(joint, _mohr_coulomb_70("p2"))["angle_above_70"] == ["joint"]
    assert _toppling(_mohr_coulomb_70("p1"))["angle_above_70"] == []


# ------------------------------------------------------------ said in the details and the report (RF-2)


def _rough_workspace(limit=True):
    """The default project with its planar block on a joint of Barton-Bandis at 78.6° (JRC 20, JCS 20 MPa, φr 25°),
    computed."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace

    workspace = Workspace(auto_compute=True)
    pid = call(workspace, "project_new")["project_id"]
    joints = call(workspace, "joints_get", project_id=pid)["joints"]
    prop = joints["properties"][0]
    prop["model"] = "barton_bandis"
    prop["parameters"]["barton_bandis"] = [20.0, 2e4, 25.0]
    call(workspace, "joint_properties_set", project_id=pid, properties=joints["properties"], compute=False)
    call(workspace, "settings_set", project_id=pid, barton_bandis_limit=limit, compute=True)
    return workspace, pid


def test_the_details_of_a_block_say_where_the_angle_passes_70_degrees():
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.ops.results import angle_limit_text

    workspace, pid = _rough_workspace()
    details = call(workspace, "result_details", project_id=pid, analysis="planar")
    assert details["angle_above_70"] == ["joint"] and details["barton_bandis_limit"] is True
    assert details["angle_limit"] == "Barton-Bandis angle limited to 70° on: sliding plane"
    workspace, pid = _rough_workspace(limit=False)
    details = call(workspace, "result_details", project_id=pid, analysis="planar")
    assert details["angle_limit"] == "Barton-Bandis angle above 70° and not limited (70° from 90° on) on: sliding plane"
    assert angle_limit_text("wedge", ["joint_1", "basal"], True) == \
        "Barton-Bandis angle limited to 70° on: joint 1, basal joint"
    assert angle_limit_text("toppling", ["joint", "base"], True) == \
        "Barton-Bandis angle limited to 70° on: toppling joints, base of the blocks"
    assert angle_limit_text("planar", [], True) == ""
    # a project of Mohr-Coulomb says nothing
    from ogr_suprablock.api.workspace import Workspace

    workspace = Workspace(auto_compute=True)
    pid = call(workspace, "project_new")["project_id"]
    assert call(workspace, "result_details", project_id=pid, analysis="planar")["angle_limit"] == ""


def test_the_report_says_it_for_the_critical_block_and_the_block_data():
    import html
    import re

    from ogr_suprablock.api.ops import call

    workspace, pid = _rough_workspace()
    found = call(workspace, "report_html", project_id=pid)["html"].split("<body>", 1)[1]
    text = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", found)))
    assert text.count("Barton-Bandis angle limited to 70° on: sliding plane") == 2  # the summary and the block data
    assert "Barton-Bandis angle limited to 70° Yes" in text  # the settings among the inputs (RF-5)


def test_the_panel_of_details_shows_the_sentence_only_when_there_is_one():
    from _gui import qapp

    from ogr_suprablock.gui.views.details import DetailsPanel

    qapp()
    panel = DetailsPanel()
    try:
        details = {"items": [], "favourable": [], "angle_limit": "Barton-Bandis angle limited to 70° on: joint 1"}
        panel.set_details(details)
        assert not panel.angle_limit.isHidden() and panel.angle_limit.text() == details["angle_limit"]
        panel.set_details({**details, "angle_limit": ""})
        assert panel.angle_limit.isHidden()
        panel.set_details(None)
        assert panel.angle_limit.isHidden()
    finally:
        panel.deleteLater()


# ------------------------------------------------------------ the API, the window and the defaults (RF-5)


def test_the_api_reads_and_changes_the_option_in_one_step_that_undoes():
    from ogr_suprablock.api.ops import call

    workspace, pid = _rough_workspace()
    assert call(workspace, "settings_get", project_id=pid)["barton_bandis_limit"] is True
    limited = workspace.get(pid).results["planar"].data["min_fs"]
    steps = len(workspace.get(pid).history.steps())
    call(workspace, "settings_set", project_id=pid, barton_bandis_limit=False, compute=True)
    assert call(workspace, "settings_get", project_id=pid)["barton_bandis_limit"] is False
    assert workspace.get(pid).history.steps()[steps:] == ["Project settings"]
    assert workspace.get(pid).results["planar"].data["min_fs"] > limited * 1.05  # 78.6°: rule 7
    call(workspace, "undo", project_id=pid)
    assert call(workspace, "settings_get", project_id=pid)["barton_bandis_limit"] is True


def test_the_box_of_the_dialog_and_the_defaults_of_the_user():
    """«Analysis > Project Settings…», page «Analysis»: the box gives the option, «Restore original program defaults»
    ticks it, and «Make current settings the default» keeps it for the next project."""

    from _gui import program

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.gui.project_settings import AnalysisPage, ProjectSettingsDialog

    with program() as app:
        window = app.new_project()
        settings = call(app.workspace, "settings_get", project_id=window.project_id)
        dialog = ProjectSettingsDialog(window, settings, app.save_user_defaults, app.forget_user_defaults)
        try:
            page = next(p for p in dialog.pages if isinstance(p, AnalysisPage))
            assert page.barton_bandis.isChecked() and page.barton_bandis.isEnabled()
            assert page.barton_bandis_note.text()
            page.barton_bandis.setChecked(False)
            assert dialog.values()["barton_bandis_limit"] is False
            app.save_user_defaults(dialog.values())
            assert app.user_defaults()["settings"]["strength"] == {"barton_bandis_limit": False}
            fresh = app.new_project()
            assert fresh.document.project.section("settings").barton_bandis_limit is False
            dialog.restore_factory()
            assert page.barton_bandis.isChecked()
            window.apply_settings({**dialog.values(), "barton_bandis_limit": False})
            assert window.document.project.section("settings").barton_bandis_limit is False
        finally:
            dialog.deleteLater()


def test_the_editor_of_properties_draws_with_the_limit_of_the_project():
    """«Joints > Joint Properties…»: the curve and the tangent of the editor (OGR-CoreBlock, ``max_angle``) take the
    limit the project computes with, when it opens and when the option changes with the dialog open (an agent); rule
    7: at σn = 20 kPa the angle of the rough joint is 25° + 20·log₁₀(10³) = 85°, and the limit makes it 70°."""

    from _gui import program

    with program() as app:
        window = app.new_project()
        joints = window.run("joints_get")["joints"]
        prop = joints["properties"][0]
        prop["model"] = "barton_bandis"
        prop["parameters"]["barton_bandis"] = [20.0, 2e4, 25.0]
        window.run("joint_properties_set", properties=joints["properties"])
        window.changed()
        window.do_joint_properties()
        dialog = window.joint_dialog
        try:
            editor = dialog.editor.editor
            assert editor.max_angle() == 70.0
            editor.probe(20.0)
            limited = editor.readout.text()
            window.run("settings_set", barton_bandis_limit=False)
            window.changed()
            assert editor.max_angle() is None
            free = editor.readout.text()
            assert "φᵢ" in limited and limited != free, (limited, free)  # rule 7: the option moves the tangent
        finally:
            dialog.reject()
        window.do_joint_properties()  # opened again: without the limit
        try:
            assert window.joint_dialog.editor.editor.max_angle() is None
        finally:
            window.joint_dialog.reject()
