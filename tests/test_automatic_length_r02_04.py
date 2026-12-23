# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R02-04: the automatic slope length is 25 units of length of the project (25 ft in an imperial one).

The external values (rule 1) are those of the program of reference, computed by batch with 15 figures: its planar
verification problem 2 (cases 1 to 3), in imperial units (tons, ft) with the automatic length, which it takes as
25 ft.
"""

from __future__ import annotations

from dataclasses import replace

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.planar.analysis import planar_results
from ogr_suprablock.core.slope.model import AUTOMATIC_LENGTH, Slope, analysis_length
from ogr_suprablock.core.slope.section import SLOPE

#: 25 ft in metres (OGR-CoreBlock 012: 1 ft = 0.3048 m)
FEET_25 = 7.62


def _automatic(slope: Slope = Slope(), length: float = 25.0) -> Slope:
    return replace(slope, face=replace(slope.face, use_default_length=True, length=3.0), automatic_length=length)


# ------------------------------------------------------------ T1: the datum of the slope and the file (RF-1)


def test_the_planar_failure_and_the_toppling_take_the_automatic_length_of_the_slope():
    """Plan, decision 1: with the box, the length the slope keeps (whatever the length written); without it, the one
    given."""

    from test_initial_values_r01_25 import TUTORIAL_1, _joints
    from test_toppling_analysis import prop, toppling_joints

    from ogr_suprablock.core.toppling.analysis import toppling_results

    assert AUTOMATIC_LENGTH == 25.0 and Slope().automatic_length == 25.0
    imperial = _automatic(TUTORIAL_1, FEET_25)
    assert analysis_length(imperial) == FEET_25
    assert analysis_length(replace(imperial, face=replace(imperial.face, use_default_length=False))) == 3.0
    planar = planar_results(imperial, _joints())
    assert planar["slope_length"] == FEET_25 and planar["blocks"][0]["slope_length"] == FEET_25
    toppling = toppling_results(imperial, toppling_joints(((70.0, 225.0),), 2.0, prop("p1")))
    assert toppling["slope_length"] == FEET_25


def test_the_fingerprint_takes_the_automatic_length_only_with_the_box():
    """Plan, decision 5: 25 m gives the fingerprint of R01-25 (saved results stay current in a metric project); another
    length another fingerprint; without the box, the automatic length is not in it."""

    metric = SLOPE.fingerprint_data(_automatic())
    assert metric["face"]["length"] == {"automatic": 25.0} and "automatic_length" not in metric
    assert SLOPE.fingerprint_data(_automatic(length=FEET_25))["face"]["length"] == {"automatic": FEET_25}
    given = Slope()
    assert SLOPE.fingerprint_data(replace(given, automatic_length=FEET_25)) == SLOPE.fingerprint_data(given)


def test_the_file_keeps_the_automatic_length_and_a_change_does_not_give_it():
    """Plan, decisions 3 and 4: written and read back; it must be positive and is not left out; a change of the slope
    that gives it is refused, saying that it follows the units."""

    written = SLOPE.write(_automatic(length=FEET_25))
    assert written["automatic_length"] == FEET_25
    assert SLOPE.read(written, "slope").automatic_length == FEET_25
    for wrong, code in ((0.0, "field.positive"), (float("nan"), "field.not_finite")):
        try:
            SLOPE.read({**written, "automatic_length": wrong}, "model.slope")
        except FieldError as error:
            assert error.said.code == code and error.path == "model.slope.automatic_length"
        else:
            raise AssertionError(wrong)
    try:
        SLOPE.read({k: v for k, v in written.items() if k != "automatic_length"}, "model.slope")
    except FieldError as error:
        assert error.said.code == "field.missing" and error.path == "model.slope.automatic_length"
    else:
        raise AssertionError("missing")
    try:
        SLOPE.merged(Slope(), {"automatic_length": 30.0}, "slope")
    except FieldError as error:
        assert error.said.code == "slope.automatic_length_given" and error.path == "slope.automatic_length"
        assert "follows the unit system" in error.said.english
    else:
        raise AssertionError("given")
    # a change of the face keeps it
    assert SLOPE.merged(_automatic(length=FEET_25), {"face": {"dip": 70.0}}, "slope").automatic_length == FEET_25


def test_a_file_of_version_21_opens_with_25_m_and_the_sample_of_the_current_version():
    """Plan, decision 3: the step 21 → 22 gives the automatic length those files computed with, 25 m, whatever their
    units; the sample of the current version is the one of version 21 converted."""

    import json

    from _fakes import UNIT_KEYS, analyses
    from _shared import ROOT

    from ogr_suprablock.core.project import fileformat

    data = ROOT / "tests" / "data"
    assert fileformat.CURRENT_VERSION == 24
    document = json.loads((data / "format_v21.ogrsb").read_text(encoding="utf-8"))
    document["units"] = "imperial_tons"
    document["model"]["slope"]["face"]["use_default_length"] = True
    with analyses():
        old = fileformat.from_document(document, UNIT_KEYS)
        assert old.converted_from == 21 and old.project.section("slope").automatic_length == 25.0
        twenty_one = fileformat.from_bytes((data / "format_v21.ogrsb").read_bytes(), UNIT_KEYS)
        current = (data / "format_v24.ogrsb").read_bytes()
        assert fileformat.from_bytes(current, UNIT_KEYS).converted_from is None
        assert fileformat.to_bytes(twenty_one.project, twenty_one.results, "0.0.0", "0.0.0") == current


# ------------------------------------------------------------ T2: the API (RF-1, RF-3, RF-4)

#: the planar verification problem 2 of the program of reference, in its units (ft, tons): a face 85/185 of 95 ft, the
#: upper face and the bench width automatic, the plane 45/185, γ = 0.18192 tons/ft³; per case, c (tons/ft²) and φ
VP_02 = {1: (0.0, 20.0), 2: (1.1025, 20.0), 3: (2.2051, 35.0)}
#: its results by batch (15 figures), the same in the three cases: volume (ft³), weight (tons), areas of the slope face
#: and of the upper face (ft²), length of the failure plane (its diagonal) and of the slope (ft), normal and driving
#: forces (tons)
VP_02_COMMON = {"volume": (102942.685145982, "volume"), "weight": (18727.333281757, "force"),
                "area_face": (2384.07211416545, "area"), "area_upper_face": (2167.21442412593, "area"),
                "plane_length": (136.656503687165, "length"), "slope_length": (25.0, "length"),
                "normal_force": (13242.2243570709, "force"), "driving_force": (13242.2243570709, "force")}
#: and per case: the factor of safety and the resisting force (tons)
VP_02_CASES = {1: (0.363970234266202, 4819.77550144871), 2: (0.643608286369512, 8522.80532617501),
               3: (1.25950900641198, 16678.7008426589)}
IMPERIAL = "imperial_tons"


def _internal(value: float, quantity: str, units: str = IMPERIAL) -> float:
    from ogr_coreblock.units import Quantity
    from ogr_coreblock.units.convert import to_internal

    from ogr_suprablock.api import units as unit_systems

    return float(to_internal(value, Quantity[quantity.upper()], unit_systems.system(units)))


def _vp_02(case: int, units: str = "metric_kpa", point_load=None):
    """The project of case ``case`` built in the core in the system ``units`` (metric by default: the API then changes
    it), with the planar failure only."""

    from test_random_variables_model_r01_31 import _with

    from ogr_suprablock.core.joints.model import Family, JointProperty, Joints, Orientation, default_parameters
    from ogr_suprablock.core.loads.model import Loads
    from ogr_suprablock.core.project.model import default_project
    from ogr_suprablock.core.slope.model import Material, SlopeFace, UpperFace

    cohesion, friction = VP_02[case]
    project = default_project(units)
    slope = Slope(face=SlopeFace(85.0, 185.0, _internal(95.0, "length"), False, True, 25.0),
                  upper_face=UpperFace(0.0, 185.0, True, 7.5), material=Material(_internal(0.18192, "unit_weight")))
    prop = JointProperty("p1", "P1", "#e69f00", "mohr_coulomb",
                         {**default_parameters(), "mohr_coulomb": (_internal(cohesion, "stress"), friction, 0.0)})
    family = Family("f1", "Set", "#e69f00", base_property="p1", orientations=(Orientation(45.0, 185.0, "p1"),))
    project = project.with_section("slope", slope).with_section("joints", Joints((prop,), (family,)))
    project = _with(project, "settings", analyses={"wedge": False, "planar": True, "toppling": False})
    if point_load is not None:
        project = project.with_section("loads", Loads(point_loads=(point_load,)))
    return project


def _opened(project, auto_compute: bool = True):
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project.document import Document

    workspace = Workspace(auto_compute=auto_compute)
    return workspace, workspace.add(Document(project))


def _planar_block(workspace, project_id) -> dict:
    [block] = workspace.get(project_id).results["planar"].data["blocks"]
    return block


def test_the_automatic_length_is_25_of_the_unit_of_length_of_each_system():
    """RF-1: 25 m in the three metric systems, 25 ft = 7.62 m in the three imperial ones."""

    from ogr_suprablock.api import units as unit_systems

    for key in unit_systems.UNIT_KEYS:
        expected = FEET_25 if key.startswith("imperial") else 25.0
        assert abs(unit_systems.automatic_length(key) - expected) < 1e-12, key
        fitted = unit_systems.fit_automatic_length(_vp_02(1, key))
        assert fitted.section("slope").automatic_length == unit_systems.automatic_length(key), key
    project = _vp_02(1)
    assert unit_systems.fit_automatic_length(project) is project  # metric: nothing to change
    assert unit_systems.short(FEET_25, "length", IMPERIAL) == "25 ft"
    assert unit_systems.short(25.0, "length", IMPERIAL) == "82.021 ft"
    assert unit_systems.short(25.0, "length", "metric_mpa") == "25 m"


def test_verification_problem_2_in_imperial_units_is_the_one_of_the_reference():
    """RF-1, validation: the three cases, built metric and changed to imperial units through the API, give the volume,
    weight, areas, lengths, forces and factor of safety of the program of reference, to 1e-9 (before, 2.28084 apart)."""

    from ogr_suprablock.api.ops import call

    for case, (fs, resisting) in VP_02_CASES.items():
        workspace, project_id = _opened(_vp_02(case))
        call(workspace, "settings_set", project_id=project_id, units=IMPERIAL)
        block = _planar_block(workspace, project_id)
        block = {**block, "area_face": block["areas"]["face"], "area_upper_face": block["areas"]["upper_face"]}
        expected = {key: _internal(value, quantity) for key, (value, quantity) in VP_02_COMMON.items()}
        expected["resisting_force"] = _internal(resisting, "force")
        for key, value in expected.items():
            assert abs(block[key] / value - 1.0) < 1e-9, (case, key, block[key], value)
        assert abs(block["fs"] / fs - 1.0) < 1e-9, (case, block["fs"], fs)


def test_with_a_point_load_the_unit_system_moves_the_factor_of_safety():
    """RF-3, rule 7: with a point load the factor of safety of an imperial project is that of a slope 25 ft long given,
    not that of 25 m; the change of units makes it in one step, which undo takes back, and says it."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.core.loads.model import PointLoad
    from ogr_suprablock.core.planar.analysis import compute as planar_compute

    load = PointLoad(5.0, 0.0, 20000.0, "upper_face")  # horizontal, into the slope
    workspace, project_id = _opened(_vp_02(2, point_load=load))
    call(workspace, "compute", project_id=project_id)
    metric = _planar_block(workspace, project_id)["fs"]
    changed = call(workspace, "settings_set", project_id=project_id, units=IMPERIAL)
    imperial = _planar_block(workspace, project_id)["fs"]
    project = workspace.get(project_id).project
    given = replace(project.section("slope"), face=replace(project.section("slope").face, use_default_length=False,
                                                           length=FEET_25))
    [block] = planar_compute(project.with_section("slope", given), lambda: False, None)["blocks"]
    assert abs(imperial - block["fs"]) < 1e-12 and abs(imperial - metric) > 0.05, (metric, imperial)
    said = changed["automatic_length"]
    assert said["code"] == "settings.automatic_length"
    assert said["fields"]["length"] == "25 ft" and said["fields"]["old"] == "25 m", said
    call(workspace, "undo", project_id=project_id)
    assert workspace.get(project_id).project.section("slope").automatic_length == 25.0
    assert workspace.get(project_id).project.units == "metric_kpa"


def test_a_change_of_units_says_the_length_only_when_it_moves_a_result():
    """RF-3: no message between two metric systems, without the box, or without the planar failure and the toppling
    (the length still follows the units); back to metric it says the old one in feet and in metres."""

    from test_random_variables_model_r01_31 import _with

    from ogr_suprablock.api.ops import call

    workspace, project_id = _opened(_vp_02(1), auto_compute=False)
    assert "automatic_length" not in call(workspace, "settings_set", project_id=project_id, units="metric_mpa")
    back = call(workspace, "settings_set", project_id=project_id, units=IMPERIAL)
    assert back["automatic_length"]["fields"]["old"] == "25 m"
    again = call(workspace, "settings_set", project_id=project_id, units="metric_kpa")
    assert again["automatic_length"]["fields"] == {"length": "25 m", "old": "25 ft (7.62 m)"}
    project = _vp_02(1)
    for other in (replace(project.section("slope"), face=replace(project.section("slope").face,
                                                                 use_default_length=False)), None):
        changed = project.with_section("slope", other) if other is not None else \
            _with(project, "settings", analyses={"wedge": True, "planar": False, "toppling": False})
        workspace, project_id = _opened(changed, auto_compute=False)
        assert "automatic_length" not in call(workspace, "settings_set", project_id=project_id, units=IMPERIAL)
        assert workspace.get(project_id).project.section("slope").automatic_length == FEET_25


def test_a_new_project_in_imperial_units_takes_25_ft():
    """RF-1: the unit system the user made the default gives the new project its automatic length."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace

    workspace = Workspace(auto_compute=False)
    imperial = call(workspace, "project_new", defaults={"units": IMPERIAL})["project_id"]
    assert workspace.get(imperial).project.section("slope").automatic_length == FEET_25
    metric = call(workspace, "project_new")["project_id"]
    assert workspace.get(metric).project.section("slope").automatic_length == 25.0
    got = call(workspace, "slope_get", project_id=imperial)
    assert got["slope"]["automatic_length"] == FEET_25


def test_opening_a_file_gives_it_the_length_of_its_units_and_says_when_it_changes():
    """RF-4: a file of version 21 in imperial units with the box and the planar failure opens with 25 ft and says it
    (before, 25 m); a metric one opens without a word and with its results current; one before format 20 in imperial
    units says the notice of R01-25 with 25 ft; a file of format 22 edited by hand is fitted too."""

    import json

    from _gui import folder
    from _shared import ROOT

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project import fileformat
    from ogr_suprablock.core.project.compute import compute, versions

    project = _vp_02(2)
    metric = fileformat.parse(fileformat.to_bytes(project, compute(project), *versions()))
    old = json.loads(json.dumps(metric))
    old["format_version"] = 21
    del old["model"]["slope"]["automatic_length"]
    with folder() as where:
        def opened(document, name):
            path = where / name
            path.write_text(json.dumps(document), encoding="utf-8")
            workspace = Workspace(auto_compute=False)
            summary = call(workspace, "project_open", path=str(path))
            return summary, workspace.get(summary["project_id"])

        summary, document = opened(old, "metric.ogrsb")
        assert "automatic_length" not in summary and document.project.section("slope").automatic_length == 25.0
        assert not document.out_of_date()  # its results stay current
        imperial = {**old, "units": IMPERIAL}
        summary, document = opened(imperial, "imperial.ogrsb")
        said = summary["automatic_length"]
        assert said["code"] == "file.automatic_length_units"
        assert said["fields"] == {"length": "25 ft", "old": "82.021 ft (25 m)"}
        assert document.project.section("slope").automatic_length == FEET_25 and document.out_of_date() == ("planar",)
        hand = {**metric, "units": IMPERIAL}  # format 22, 25 m kept in an imperial file
        assert opened(hand, "hand.ogrsb")[0]["automatic_length"]["code"] == "file.automatic_length_units"
        nineteen = json.loads((ROOT / "tests" / "data" / "format_v19.ogrsb").read_text(encoding="utf-8"))
        nineteen["units"] = IMPERIAL
        nineteen["model"]["slope"]["face"]["use_default_length"] = True
        nineteen["model"]["settings"]["analyses"] = {"wedge": False, "planar": True, "toppling": False}
        summary, document = opened(nineteen, "nineteen.ogrsb")
        assert summary["automatic_length"]["code"] == "file.automatic_length"
        assert summary["automatic_length"]["fields"] == {"length": "25 ft"}


# ------------------------------------------------------------ T3: what is shown (RF-2, RF-3)


def test_the_slope_dialog_says_the_length_in_the_units_of_the_project():
    """RF-2: «25 ft» under the box in an imperial project, «25 m» in a metric one; in Spanish too."""

    from _gui import program
    from ogr_ui.i18n import set_language
    from PySide6.QtWidgets import QLabel

    from ogr_suprablock.api.ops import call

    with program() as app:
        window = app.new_project()
        call(app.workspace, "settings_set", project_id=window.project_id, units=IMPERIAL)
        window.do_slope_geometry()
        text = window.slope_dialog.findChild(QLabel, "automatic_length").text()
        assert "take 25 ft of slope" in text and "wedges are not limited" in text, text
        window.slope_dialog.reject()
        set_language("es")
        window.do_slope_geometry()
        text = window.slope_dialog.findChild(QLabel, "automatic_length").text()
        assert text == "Con la longitud automática la plana y el vuelco toman 25 ft de talud; las cuñas no se limitan"
        window.slope_dialog.reject()
        metric = app.new_project()
        metric.do_slope_geometry()
        assert "toman 25 m de talud" in metric.slope_dialog.findChild(QLabel, "automatic_length").text()
        metric.slope_dialog.reject()


def test_the_report_says_the_length_in_the_units_of_the_project():
    """RF-2: the row of the slope length of the report, in English and Spanish."""

    from test_report_r01_10 import _computed, _items, _report

    from ogr_suprablock.api import units as unit_systems
    from ogr_suprablock.core.project.model import default_project

    project = default_project(IMPERIAL)
    slope = project.section("slope")
    project = unit_systems.fit_automatic_length(
        project.with_section("slope", replace(slope, face=replace(slope.face, use_default_length=True))))
    workspace, pid = _computed(project)
    for language, label, start in (("en", "Slope length", "Automatic: 25 ft in the planar failure and the toppling"),
                                   ("es", "Longitud del talud", "Automática: 25 ft en la plana y el vuelco")):
        rows = {}
        for kind, value in _items(_report(workspace, pid, language)["html"]):
            if kind == "table":
                rows.update({r[0]: r[1] for r in value if len(r) == 2})
        assert rows[label].startswith(start), rows[label]


def test_accepting_imperial_units_says_the_new_length_in_the_status_bar():
    """RF-3: «Project Settings» accepted with imperial units, the automatic length and the planar failure on: the status
    bar says the length now and before."""

    from _gui import program

    with program() as app:
        window = app.new_project()
        window.run("slope_geometry_set", face={"use_default_length": True}, compute=False)
        assert "planar" in window.active_analyses()
        window.apply_settings({"units": IMPERIAL})
        text = window.statusBar().currentMessage()
        assert "now computed with 25 ft of slope" in text and "no longer with 25 m" in text, text
        assert window.document.project.section("slope").automatic_length == FEET_25
