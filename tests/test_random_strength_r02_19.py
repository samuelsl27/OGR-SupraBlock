# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R02-19: the shear strength of a joint property as a random variable of the probabilistic analysis.

External references (rule 1): the tutorial of the probabilistic analysis of wedges of the help of the program of
reference (its two joints with lognormal strength and a coefficient of variation of 0.25), and the closed solution of a
planar block, whose factor of safety is proportional to the strength: P(FS < 1) = P(k < 1 / FS of the mean values), k
lognormal or gamma of mean 1. The toppling is compared with the model that has c and tan φ multiplied.
"""

from __future__ import annotations

import json
import math
from dataclasses import replace

import numpy as np
from _fakes import UNIT_KEYS, analyses
from _shared import ROOT
from scipy import stats

from ogr_coreblock.design import NONE, STANDARDS, design_joint
from ogr_coreblock.strength import StrengthModel, shear_force
from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.joints.model import FISHER, STRENGTH, Orientation, default_joints
from ogr_suprablock.core.joints.section import JOINTS
from ogr_suprablock.core.joints.strength import design_strength
from ogr_suprablock.core.messages import FieldError, ProjectError
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.run import run, sample_model
from ogr_suprablock.core.probabilistic.variables import random_variables
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.compute import ANALYSES
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import Slope, SlopeFace, TensionCrack, UpperFace

DATA = ROOT / "tests" / "data"
CV = 0.25
KEY = "property.p1.strength"
NORMAL = Distribution("normal", 1.0, 3.0, 3.0)
NEW_JOINT = {"random": "parameters", "strength": {"distribution": "lognormal", "cv": 0.25}}


def _property(model="mohr_coulomb", values=None, random=STRENGTH, **changes):
    prop = default_joints().properties[0]
    if values is not None:
        changes["parameters"] = {**prop.parameters, model: values}
    return replace(prop, model=model, random=random, **changes)


def _project(prop, orientations=((45.0, 185.0),), slope=None, samples=1000, **settings):
    joints = default_joints()
    family = replace(joints.families[0], included=True, orientations=tuple(
        Orientation(dip, direction, "p1") for dip, direction in orientations))
    project = default_project("metric_kpa").with_section("joints", replace(joints, properties=(prop,), families=(family,)))
    if slope is not None:
        project = project.with_section("slope", slope)
    return project.with_section("settings", replace(project.section("settings"), probabilistic=True, samples=samples,
                                                    **settings))


def _mean(project, analysis="planar") -> dict:
    data = ANALYSES[analysis].compute(project, lambda: False, None)
    return data["blocks" if analysis == "planar" else "orientations"][0]


def _below(distribution: str, value: float) -> float:
    """P(k < value), k of mean 1 and deviation CV, from the definition of each distribution."""

    if distribution == "lognormal":
        s = math.sqrt(math.log(1.0 + CV * CV))
        return stats.norm.cdf((math.log(value) + 0.5 * s * s) / s)
    return stats.gamma.cdf(value, 1.0 / CV**2, scale=CV**2)


# ------------------------------------------------------------ T1: the model, the file and the fingerprint (RF-1, RF-5)


def test_rf1_the_property_is_read_and_written_and_checked():
    joints = default_joints()
    assert joints.properties[0].random == "parameters" and joints.properties[0].strength_cv == 0.25
    given = replace(joints, properties=(_property(strength_distribution="gamma", strength_cv=0.3),))
    written = JOINTS.write(given)
    assert written["properties"][0]["statistics"]["random"] == "strength"
    assert written["properties"][0]["statistics"]["strength"] == {"distribution": "gamma", "cv": 0.3}
    assert JOINTS.read(json.loads(json.dumps(written)), "model.joints") == given
    # the factor of a sample is never in the file
    assert JOINTS.write_property(_property(strength_multiplier=2.0)) == JOINTS.write_property(_property())
    for path, value in ((("random",), "both"), (("strength", "distribution"), "normal"), (("strength", "cv"), 0.0),
                        (("strength", "cv"), 1.01), (("strength", "cv"), None)):
        wrong = json.loads(json.dumps(written))
        place = wrong["properties"][0]["statistics"]
        for key in path[:-1]:
            place = place[key]
        place[path[-1]] = value
        try:
            JOINTS.read(wrong, "model.joints")
        except FieldError as error:
            assert ".".join(path) in str(error), (path, error)
        else:
            raise AssertionError((path, value))


def test_rf5_a_file_of_version_26_opens_with_the_parameters_and_its_results():
    assert fileformat.CURRENT_VERSION == 27
    with analyses():
        old = fileformat.from_bytes((DATA / "format_v26.ogrsb").read_bytes(), UNIT_KEYS)
        assert old.converted_from == 26
        assert all(p.random == "parameters" for p in old.project.section("joints").properties)
        current = (DATA / "format_v27.ogrsb").read_bytes()
        assert fileformat.from_bytes(current, UNIT_KEYS).converted_from is None
        assert fileformat.to_bytes(old.project, old.results, "0.0.0", "0.0.0") == current


def test_rf5_the_fingerprint_takes_it_only_when_it_is_used():
    of = lambda prop, **settings: model_fingerprint(_project(prop, **settings))  # noqa: E731
    parameters = _property(random="parameters")
    assert of(parameters) == of(replace(parameters, strength_cv=0.3, strength_distribution="gamma"))
    strength = _property()
    different = {of(parameters), of(strength), of(replace(strength, strength_cv=0.3)),
                 of(replace(strength, strength_distribution="gamma"))}
    assert len(different) == 4
    # a deterministic analysis has no random variable: choosing it makes no result old
    fixed = [_project(p) for p in (parameters, strength)]
    fixed = [p.with_section("settings", replace(p.section("settings"), probabilistic=False)) for p in fixed]
    assert model_fingerprint(fixed[0]) == model_fingerprint(fixed[1])


# ------------------------------------------------------------ T2: the strength with the factor (RF-3, RF-4)


MODELS = ((StrengthModel.MOHR_COULOMB, (12.0, 33.0, 5.0, 0.0)), (StrengthModel.BARTON_BANDIS, (9.0, 40000.0, 28.0, 0.0)),
          (StrengthModel.POWER_CURVE, (0.9, 0.8, 4.0, 2.0)))


def _shear(model, designed, normal, area=2.0):
    found = shear_force(np.array([int(model)]), designed.params, designed.waviness, np.array([normal * area]),
                        np.array([area]), np.array([True]))
    return float(found.shear[0]) / area / float(designed.strength_factor[0]), float(found.tensile[0])


def test_rf3_the_factor_multiplies_the_criterion_and_nothing_else():
    """τ = k · τ(σn) + σn tan i, with each model and with a design standard, whose partial factors divide the strength of
    the sample; the tensile strength does not change, and neither does σn tan i."""

    names = ["none", *STANDARDS]
    for model, params in MODELS:
        for name in names:
            standard = NONE if name == "none" else STANDARDS[name]
            one = lambda waviness, k: design_strength(  # noqa: E731
                np.array([int(model)]), np.array([params]), np.array([waviness]), [k], standard)
            for normal in (20.0, 150.0):
                for k in (0.4, 1.7):
                    flat, tensile = _shear(model, one(0.0, 1.0), normal)
                    wavy, _ = _shear(model, one(3.0, 1.0), normal)
                    assert abs(_shear(model, one(0.0, k), normal)[0] - k * flat) < 1e-9 * flat, (model, name, k)
                    found, with_k = _shear(model, one(3.0, k), normal)
                    assert abs(found - (k * flat + wavy - flat)) < 1e-9 * wavy, (model, name, k)
                    assert abs(with_k - tensile) < 1e-9, (model, name, k)


def test_rf3_a_factor_of_1_is_the_core_to_the_bit():
    for model, params in MODELS:
        given = (np.array([int(model)]), np.array([params]), np.array([3.0]))
        ours, core = design_strength(*given, [1.0], NONE), design_joint(*given, NONE)
        assert all(np.array_equal(a, b) for a, b in zip(ours, core))


def test_rf3_the_toppling_of_a_sample_is_the_model_with_c_and_tan_multiplied():
    from test_toppling_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

    def toppling(change):
        joints = replace(TUTORIAL_1_JOINTS, properties=tuple(change(p) for p in TUTORIAL_1_JOINTS.properties))
        project = default_project("metric_kpa").with_section("slope", TUTORIAL_1).with_section("joints", joints)
        return [row["fs"] for row in ANALYSES["toppling"].compute(project, lambda: False, None)["orientations"]]

    def multiplied(prop, k):
        c, phi, tension = prop.parameters["mohr_coulomb"]
        phi = math.degrees(math.atan(k * math.tan(math.radians(phi))))
        return replace(prop, waviness=0.0, parameters={**prop.parameters, "mohr_coulomb": (k * c, phi, tension)})

    mean = toppling(lambda p: multiplied(p, 1.0))
    for k in (0.7, 1.4):
        expected = toppling(lambda p: multiplied(p, k))
        found = toppling(lambda p: replace(p, waviness=0.0, strength_multiplier=k))
        assert len(found) == len(expected) > 0 and expected != mean
        assert all(abs(a - b) < 1e-9 for a, b in zip(found, expected)), (k, found, expected)
    # and the two other models move it too
    for model in ("barton_bandis", "power_curve"):
        fs = [toppling(lambda p: replace(p, model=model, strength_multiplier=k))[0] for k in (0.8, 1.0, 1.2)]
        assert fs[0] < fs[1] < fs[2], (model, fs)


# ------------------------------------------------------------ T3: the variable and the sample (RF-2, RF-3)


def test_rf2_the_strength_takes_the_place_of_the_parameters():
    distributions = {"cohesion": NORMAL, "friction_angle": NORMAL, "waviness": NORMAL}
    prop = _property(values=(10.0, 35.0, 0.0), waviness=4.0, distributions=distributions, correlate=True, random="parameters")
    found, correlations = random_variables(_project(prop))
    assert [v.key for v in found] == ["property.p1.cohesion", "property.p1.friction_angle", "property.p1.waviness"]
    assert len(correlations) == 1
    found, correlations = random_variables(_project(replace(prop, random=STRENGTH)))
    assert [v.key for v in found] == [KEY, "property.p1.waviness"] and not correlations
    assert found[0].mean == 1.0 and found[0].distribution.std == CV
    assert found[0].columns[0].name.english == "Joint property «Joint property 1» · shear strength factor"
    # the property keeps its distributions for when it goes back to the parameters
    assert dict(replace(prop, random=STRENGTH).distributions) == dict(prop.distributions)
    # one that no joint uses is not sampled
    unused = _project(prop)
    joints = unused.section("joints")
    joints = replace(joints, properties=(replace(prop, random="parameters", distributions=()),
                                         replace(prop, key="p9", name="other", random=STRENGTH)))
    assert not random_variables(unused.with_section("joints", joints))[0]


def test_rf3_the_probability_of_failure_of_a_plane_is_the_closed_one():
    """10 000 samples: the strength has the mean of the envelope and the coefficient of variation asked (2 %), each
    factor of safety is that of the mean values times the factor, and the probability of failure is the closed one."""

    for model, values in (("mohr_coulomb", (12.0, 42.0, 0.0)), ("barton_bandis", (7.0, 40000.0, 27.0)),
                          ("power_curve", (1.5, 0.92, 3.0, 0.0))):
        for distribution in ("lognormal", "gamma") if model == "mohr_coulomb" else ("lognormal",):
            project = _project(_property(model, values, strength_distribution=distribution), samples=10_000)
            mean = _mean(project)
            closed = _below(distribution, 1.0 / mean["fs"])
            assert 0.05 < closed < 0.6, (model, mean["fs"])
            data = run(project, "planar")
            rows = data["blocks"]
            assert len(rows) == 10_000
            tau = np.array([row["shear_strength"] for row in rows])
            assert abs(tau.mean() / mean["shear_strength"] - 1.0) < 0.02, (model, tau.mean())
            assert abs(tau.std() / tau.mean() / CV - 1.0) < 0.02, (model, distribution, tau.std() / tau.mean())
            assert all(abs(row["fs"] - row["sampled"][KEY] * mean["fs"]) < 1e-9 for row in rows)
            found = data["probabilistic"]["summary"]["probability_of_failure"]
            assert abs(found - closed) < 0.01, (model, distribution, found, closed)


def test_rf3_the_waviness_keeps_its_part_and_its_distribution():
    prop = _property(values=(6.0, 38.0, 0.0), waviness=4.0, distributions={"waviness": NORMAL})
    project = _project(prop, samples=200)
    flat = _mean(_project(replace(prop, waviness=0.0)))
    for row in run(project, "planar")["blocks"]:
        k, angle = row["sampled"][KEY], row["sampled"]["property.p1.waviness"]
        added = row["normal_force"] * math.tan(math.radians(angle)) / row["driving_force"]
        assert row["waviness"] == angle and abs(row["fs"] - (k * flat["fs"] + added)) < 1e-9


def test_rf4_with_a_design_standard_the_factors_apply_to_the_strength_of_the_sample():
    prop = _property(values=(6.0, 45.0, 0.0))
    standard = STANDARDS["eurocode_7_da1_c2"]
    plain, designed = _mean(_project(prop)), _mean(_project(prop, design_standard=standard))
    assert designed["fs"] < plain["fs"]
    for row in run(_project(prop, samples=200, design_standard=standard), "planar")["blocks"]:
        assert abs(row["fs"] - row["sampled"][KEY] * designed["fs"]) < 1e-9


def _tutorial(**changes):
    """The wedges of the tutorial of the reference: slope 65/185, 20 m high and 60 m long, upper face 12/185, 26 kN/m³;
    joints 45/105 (c 20 kPa, φ 20°) and 70/235 (c 0, φ 30°), Fisher with σ 7°; both strengths lognormal with a
    coefficient of variation of 0.25. Its tension crack, 70/165, is placed so that the wedge of the whole height ends at
    the bench width, 15 m: here it is given by its distance, that of the volume published for the mean values."""

    joints = default_joints()
    first = _property(values=(20.0, 20.0, 0.0), strength_cv=CV)
    second = replace(first, key="p2", name="Joint property 2",
                     parameters={**first.parameters, "mohr_coulomb": (0.0, 30.0, 0.0)})
    family = replace(joints.families[0], included=True, statistics=FISHER, orientations=(
        Orientation(45.0, 105.0, "p1", fisher=7.0), Orientation(70.0, 235.0, "p2", fisher=7.0)))
    slope = Slope(face=SlopeFace(65.0, 185.0, 20.0, False, False, 60.0), upper_face=UpperFace(12.0, 185.0, False, 500.0),
                  tension_crack=TensionCrack(True, 70.0, 165.0, 11.35634207972))
    project = default_project("metric_kpa").with_section("slope", slope)
    project = project.with_section("joints", replace(joints, properties=(first, second), families=(family,)))
    return project.with_section("settings", replace(project.section("settings"), probabilistic=True, **changes))


def test_rf3_the_wedges_of_the_tutorial_of_the_reference():
    """Published: the mean wedge, FS 1.3660, 1525.546 m³, 39.664 MN, driving 20.545 MN, resisting 28.065 MN, normal
    forces 31.646 and 19.429 MN; with 10 000 samples of Latin Hypercube, a probability of failure of 0.0911 and a mean
    factor of 1.424. The crack of each sample moves there and not here, and its orientation is fixed here."""

    data = run(_tutorial(samples=10_000), "wedge")
    found = data["probabilistic"]
    [mean] = found["mean"]["wedges"]
    assert abs(mean["fs"] - 1.3660) < 5e-5 and abs(mean["volume"] - 1525.546) < 1e-3
    for value, published in ((mean["weight"], 39_664.0), (mean["driving_force"], 20_545.0),
                             (mean["resisting_force"], 28_065.0)):
        assert abs(value - published) < 0.5, (value, published)
    for role, published in (("joint_1", 266.461), ("joint_2", 280.623), ("tension_crack", 51.188)):
        assert abs(mean["areas"][role] - published) < 1e-3, role
    summary = found["summary"]
    assert summary["valid"] == 10_000
    assert abs(summary["probability_of_failure"] - 0.0911) < 0.01, summary["probability_of_failure"]
    assert abs(summary["mean"] / 1.424 - 1.0) < 0.01, summary["mean"]
    # two properties, two factors, independent
    names = [v["key"] for v in found["variables"]]
    assert names[:2] == [KEY, "property.p2.strength"]
    values = np.array(found["values"])
    assert abs(np.corrcoef(values[:, 0], values[:, 1])[0, 1]) < 0.05
    # and it moves the number: with the parameters fixed, the same wedges fail less
    fixed = _tutorial(samples=1000)
    joints = fixed.section("joints")
    fixed = fixed.with_section("joints", replace(joints, properties=tuple(
        replace(p, random="parameters") for p in joints.properties)))
    assert run(fixed, "wedge")["probabilistic"]["summary"]["probability_of_failure"] < 0.0911 - 0.02


def test_rf3_a_sample_seen_again_has_its_factor():
    project = _project(_property(values=(6.0, 40.0, 0.0)), samples=20)
    data = run(project, "planar")
    for row in data["blocks"][:4]:
        model = sample_model(project, data, row["sample"])
        assert model.section("joints").properties[0].strength_multiplier == row["sampled"][KEY]
        assert _mean(model)["fs"] == row["fs"]


# ------------------------------------------------------------ T4: the API, the report and the charts (RF-6)


def _workspace(project):
    workspace = Workspace(auto_compute=False)
    return workspace, workspace.add(Document(project))


def test_rf6_the_api_gives_the_variable_and_keeps_what_it_is_not_given():
    workspace, pid = _workspace(_project(_property(random="parameters")))
    prop = call(workspace, "joints_get", project_id=pid)["joints"]["properties"][0]
    assert {k: prop["statistics"][k] for k in NEW_JOINT} == NEW_JOINT
    changed = {**prop, "statistics": {**prop["statistics"], "random": "strength",
                                      "strength": {"distribution": "gamma", "cv": 0.3}}}
    call(workspace, "joint_properties_set", project_id=pid, properties=[changed])
    [variable] = call(workspace, "random_variables", project_id=pid)["variables"]
    assert variable["key"] == KEY and variable["mean"] == 1.0
    # a caller that knows only the distributions, or no statistics, does not take it away
    old = {k: v for k, v in changed["statistics"].items() if k in ("distributions", "correlate", "correlation")}
    without = {k: v for k, v in changed.items() if k != "statistics"}
    for given in ({**changed, "statistics": old}, without):
        call(workspace, "joint_properties_set", project_id=pid, properties=[given])
        kept = workspace.get(pid).project.section("joints").properties[0]
        assert (kept.random, kept.strength_distribution, kept.strength_cv) == ("strength", "gamma", 0.3)
    wrong = {**changed, "statistics": {**changed["statistics"], "strength": {"distribution": "gamma", "cv": 2.0}}}
    try:
        call(workspace, "joint_properties_set", project_id=pid, properties=[wrong])
    except ProjectError as error:
        assert "strength.cv" in str(error)
    else:
        raise AssertionError("a coefficient of variation of 2 was accepted")


def test_rf6_the_report_has_its_row_without_limits():
    from test_report_r01_10 import _numbers, _report, _table_after

    workspace, pid = _workspace(_project(_property(strength_cv=0.3), samples=5))
    for language, title, name, kind in (
            ("en", "Random Variables", "Joint property «Joint property 1» · shear strength factor", "Lognormal"),
            ("es", "Variables aleatorias", "Propiedad de junta «Joint property 1» · factor de la resistencia a corte",
             "Lognormal")):
        row = _table_after(_report(workspace, pid, language)["html"], title)[1]
        assert row[:2] == [name, kind], row
        assert _numbers(row[2]) == [1.0] and _numbers(row[3]) == [0.3] and set(row[4:]) == {"—"}, row


def test_rf6_the_histogram_of_the_factor_has_its_distribution():
    workspace, pid = _workspace(_project(_property(), samples=500))
    call(workspace, "compute", project_id=pid)
    keys = {v["key"]: v for v in call(workspace, "chart_variables", project_id=pid, analysis="planar")["variables"]}
    [key] = [k for k in keys if k.endswith(KEY)]
    assert keys[key]["input"]
    found = call(workspace, "chart_histogram", project_id=pid, analysis="planar", variable=key, bins=20,
                 input_distribution=True)
    assert found["input"]["kind"] == "lognormal" and "shear strength factor" in found["title"]
    # the curve is the density of the lognormal of mean 1 in the scale of the bars
    s = math.sqrt(math.log(1.0 + CV * CV))
    scale = 500 * (found["edges"][1] - found["edges"][0])
    x, y = np.array(found["input"]["x"]), np.array(found["input"]["y"])
    expected = scale * stats.lognorm.pdf(x, s, scale=math.exp(-0.5 * s * s))
    assert len(x) > 10 and np.allclose(y, expected, atol=1e-6 * expected.max())


# ------------------------------------------------------------ T5: the window (RF-1, RF-2, RF-6)


def _open(window, project):
    window.document.edit("Test", project)
    window.changed()


def test_rf1_the_page_of_the_property_and_what_it_turns_off():
    from _gui import program

    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        window.do_joint_properties()
        assert window.joint_dialog.editor.strength_page is None  # deterministic: nothing is random
        window.joint_dialog.reject()
        prop = _property(values=(10.0, 35.0, 0.0), random="parameters", correlate=True,
                         distributions={"cohesion": NORMAL, "friction_angle": NORMAL})
        _open(window, _project(prop))
        window.do_joint_properties()
        dialog = window.joint_dialog
        page, editor = dialog.editor.strength_page, dialog.editor.editor
        buttons = editor.distribution_buttons(StrengthModel.MOHR_COULOMB)
        assert not page.cv.isEnabled() and "shear strength is random" in page.cv.toolTip()
        assert not page.distribution.isEnabled()
        assert all(b.isEnabled() for b in buttons) and editor.correlation.isEnabled()
        page.random.setCurrentIndex(page.random.findData("strength"))
        assert page.cv.isEnabled() and page.distribution.isEnabled() and page.cv.toolTip() == ""
        assert not any(b.isEnabled() for b in buttons) and "Random Variables" in buttons[0].toolTip()
        assert not editor.correlate.isEnabled() and not editor.correlation.isEnabled()
        page.distribution.setCurrentIndex(page.distribution.findData("gamma"))
        page.cv.setValue(0.3)
        assert dialog.editor.invalid_reason() == ""
        dialog.apply()
        kept = window.document.project.section("joints").properties[0]
        assert (kept.random, kept.strength_distribution, kept.strength_cv) == ("strength", "gamma", 0.3)
        assert dict(kept.distributions) == dict(prop.distributions) and kept.correlate  # kept for later
        page.random.setCurrentIndex(page.random.findData("parameters"))
        assert all(b.isEnabled() for b in buttons) and "Random Variables" not in buttons[0].toolTip()
        assert editor.correlate.isEnabled() and editor.correlation.isEnabled()
        dialog.reject()
        # the dialog of a deterministic analysis does not take it away
        project = window.document.project
        _open(window, project.with_section("settings", replace(project.section("settings"), probabilistic=False)))
        window.do_joint_properties()
        window.joint_dialog.editor.editor.waviness.setValue(2.0)
        window.joint_dialog.apply()
        after = window.document.project.section("joints").properties[0]
        assert after.waviness == 2.0 and (after.random, after.strength_cv) == ("strength", 0.3)
        window.joint_dialog.reject()


def test_rf1_each_property_shows_its_own():
    from _gui import program

    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        project = _project(_property())
        joints = project.section("joints")
        other = _property(random="parameters", key="p2", name="Second")
        _open(window, project.with_section("joints", replace(joints, properties=(joints.properties[0], other))))
        window.do_joint_properties()
        page, editor = window.joint_dialog.editor.strength_page, window.joint_dialog.editor.editor
        for row, random in ((0, "strength"), (1, "parameters"), (0, "strength")):
            editor.list.setCurrentRow(row)
            button = editor.distribution_buttons(StrengthModel.MOHR_COULOMB)[0]
            assert page.random.currentData() == random and button.isEnabled() == (random == "parameters"), row
        window.joint_dialog.reject()


def test_rf6_the_joint_statistics_say_it_and_leave_only_the_waviness():
    from _gui import program

    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        prop = _property(distributions={"friction_angle": NORMAL})
        _open(window, _project(prop))
        window.refresh_actions()
        window.do_joint_statistics()
        dialog = window.joint_statistics_dialog
        from PySide6.QtWidgets import QLabel

        assert dialog.editor.table.rowCount() == 1
        assert any("The shear strength of «Joint property 1» is random" in label.text()
                   for label in dialog.editor.findChildren(QLabel))
        written = dialog.editor.values()["properties"][0]["statistics"]
        assert written["random"] == "strength" and "friction_angle" in written["distributions"]
        dialog.reject()


def test_rf6_the_page_in_spanish():
    from _gui import program
    from ogr_ui.i18n import set_language

    with program() as app:
        set_language("es")
        window = app.new_project()
        app.set_auto_compute(False)
        _open(window, _project(_property()))
        window.do_joint_properties()
        page = window.joint_dialog.editor.strength_page
        assert page.title() == "Variables aleatorias"
        assert [page.random.itemText(i) for i in range(2)] == ["Parámetros del modelo de resistencia",
                                                               "La resistencia a corte"]
        window.joint_dialog.reject()
