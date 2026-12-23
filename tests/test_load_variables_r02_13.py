# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R02-13: the pressures, the point loads, the seismic coefficients, the shotcrete and the bolt patterns as
variables of the sensitivity and of the probabilistic analyses.

External references (rule 1): tutorial 4 of wedges of the help of the program of reference (its factor without
pressure, with 10 kPa and the pressure of a factor of 1.5) and the closed solution of the probability of failure when
one normal variable makes the factor fall. The rest compares each point with the deterministic model that has the datum.
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import replace

from _fakes import UNIT_KEYS, analyses
from _gui import program
from _shared import ROOT
from scipy import stats

from ogr_coreblock.statistics import Distribution as Kind
from ogr_coreblock.ui.editors.model import DistributionValue
from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.loads.model import (
    SLOPE_FACE,
    TREND_PLUNGE,
    UPPER_FACE,
    VECTOR,
    FacePressure,
    Loads,
    PointLoad,
    Seismic,
)
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.run import run
from ogr_suprablock.core.probabilistic.variables import random_variables
from ogr_suprablock.core.project.compute import ANALYSES
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.sensitivity.rows import Row
from ogr_suprablock.core.sensitivity.sweep import sweep
from ogr_suprablock.core.sensitivity.variables import Block, find, propose, variable, variables
from ogr_suprablock.core.support.model import BoltPattern, Shotcrete, Support

WEDGE, PLANAR, TOPPLING = Block("wedge", (1, 2)), Block("planar", joint=3), Block("toppling", joint=4)
NORMAL = Distribution("normal", 0.02, 0.06, 0.06)
WRITTEN = {"kind": "normal", "std": 0.02, "relative_minimum": 0.06, "relative_maximum": 0.06}


def _project(loads=None, support=None, **settings):
    project = default_project("metric_kpa")
    joints = project.section("joints")
    project = project.with_section("joints", replace(joints, families=tuple(replace(f, included=True)
                                                                            for f in joints.families)))
    if loads is not None:
        project = project.with_section("loads", loads)
    if support is not None:
        project = project.with_section("support", support)
    return project.with_section("settings", replace(project.section("settings"), **settings)) if settings else project


def _loads() -> Loads:
    return Loads(slope_face=FacePressure(True, 5.0, 25.0, 10.0), upper_face=FacePressure(True, 185.0, 80.0, 20.0),
                 point_loads=(PointLoad(5.0, 25.0, 300.0, height_below_crest=5.0),
                              PointLoad(185.0, 60.0, 200.0, UPPER_FACE, distance_from_crest=1.0)))


def _pattern(**values) -> Support:
    """One pattern of simple bolts, 2 × 2 m, long enough to cross the blocks."""

    return Support(patterns=(BoltPattern(**{"length": 15.0, "horizontal_spacing": 2.0, "vertical_spacing": 2.0, **values}),))


def _new(project, block) -> list[str]:
    return [v.key for v in variables(project, block) if v.key.startswith(("loads.", "support."))
            and "application" not in v.key and "seismic" not in v.key]


def _fs(project, block) -> float | None:
    """The factor of ``block`` in the whole calculation of its failure, as the program computes it."""

    row = find(ANALYSES[block.analysis].compute(project, lambda: False, None), block)
    return row and row["fs"]


# ------------------------------------------------------------ T1: the pressures and the point loads (RF-1)


def test_rf1_the_loads_are_variables_in_the_three_failures():
    keys = ["loads.slope_face.pressure", "loads.upper_face.pressure", "loads.point_loads.0.magnitude",
            "loads.point_loads.1.magnitude"]
    for block in (WEDGE, PLANAR, TOPPLING):
        assert _new(_project(_loads()), block) == keys
        assert _new(_project(), block) == []  # a face not ticked is not used (rule 7)
    # ticked with 0 kPa it is one: how much pressure is needed
    empty = _project(Loads(slope_face=FacePressure(True), point_loads=(PointLoad(),)))
    pressure, load = (variable(empty, WEDGE, k) for k in (keys[0], keys[2]))
    assert pressure.quantity == "stress" and propose(pressure) == (0.0, 10.0) and not pressure.valid(-1.0)
    assert load.quantity == "force" and propose(load) == (0.0, 100.0)
    assert pressure.name.english == "Pressure on the slope face" and load.name.english == "Point load 1 · magnitude"


def _each_point_is_the_model(project, block, changes) -> None:
    """Every point of the curve of each datum is the factor of the whole model with it, and no curve is flat."""

    for key, start, stop, changed in changes:
        [curve] = sweep(project, block, [Row(key, start, stop)], 4)["curves"]
        assert curve["states"] == ["ok"] * 5, (block, key, curve["states"])
        for x, fs in zip(curve["values"], curve["fs"]):
            assert abs(fs - _fs(changed(project, x), block)) < 1e-9, (block, key, x)
        assert max(curve["fs"]) - min(curve["fs"]) > 1e-4, (block, key, curve["fs"])


def test_rf1_each_point_of_a_load_is_the_model_with_that_load():
    def pressure(face):
        return lambda project, x: project.with_section("loads", replace(
            project.section("loads"), **{face: replace(getattr(project.section("loads"), face), pressure=x)}))

    def load(index):
        def changed(project, x):
            loads = project.section("loads")
            points = tuple(replace(p, magnitude=x) if i == index else p for i, p in enumerate(loads.point_loads))
            return project.with_section("loads", replace(loads, point_loads=points))
        return changed

    for block in (WEDGE, PLANAR, TOPPLING):
        _each_point_is_the_model(_project(_loads()), block, [
            ("loads.slope_face.pressure", 0.0, 12.0, pressure(SLOPE_FACE)),
            ("loads.upper_face.pressure", 0.0, 40.0, pressure(UPPER_FACE)),
            ("loads.point_loads.0.magnitude", 0.0, 400.0, load(0)),
            ("loads.point_loads.1.magnitude", 0.0, 400.0, load(1))])


def test_tutorial_4_of_wedges_the_pressure_of_a_factor_of_1_5():
    """Its slope is 65/185 and 20 m high, the upper face 12/185, γ 26 kN/m³, joints 45/125 and 70/225 with φ 35°, and a
    pressure on the face by trend 5° and plunge 25°: 0.9886 without it, 1.197 with 10 kPa (±5e-5 and ±5e-4, the decimals printed) and 1.5, by its
    sensitivity from 0 to 50 kPa, with 0.023 MPa (±0.5 kPa, the decimals printed)."""

    project = _project(Loads(slope_face=FacePressure(True, 5.0, 25.0, 10.0)))
    slope = project.section("slope")
    project = project.with_section("slope", replace(
        slope, face=replace(slope.face, height=20.0, use_default_length=True),
        upper_face=replace(slope.upper_face, dip=12.0, use_default_bench_width=True)))
    [curve] = sweep(project, WEDGE, [Row("loads.slope_face.pressure", 0.0, 50.0)], 50)["curves"]
    assert abs(curve["fs"][0] - 0.9886) < 5e-5 and abs(curve["fs"][10] - 1.197) < 5e-4, curve["fs"][:11]
    project = project.with_section("settings", replace(project.section("settings"), design_fs=1.5))
    [curve] = sweep(project, WEDGE, [Row("loads.slope_face.pressure", 0.0, 50.0)], 50)["curves"]
    [crossing] = curve["crossings"]
    assert abs(crossing - 23.0) < 0.5, crossing


# ------------------------------------------------------------ T2: the shotcrete and the patterns (RF-1b to RF-1e)


def test_rf1b_rf1c_rf1d_the_support_that_acts():
    shotcrete = ["support.shotcrete.thickness", "support.shotcrete.strength"]
    pattern = [f"support.patterns.0.{k}" for k in ("length", "horizontal_spacing", "vertical_spacing")]
    support = replace(_pattern(), shotcrete=Shotcrete(True))
    for block in (WEDGE, PLANAR):
        assert _new(_project(support=support), block) == shotcrete + pattern
        assert _new(_project(support=Support(shotcrete=Shotcrete(False))), block) == []
    assert _new(_project(support=support), TOPPLING) == pattern  # the shotcrete is not applied to the toppling
    # the spacing of an optimized pattern is a result: only its length
    assert _new(_project(support=_pattern(optimize=True)), WEDGE) == pattern[:1]
    names = [v.name.english for v in variables(_project(support=support), WEDGE) if v.key in shotcrete + pattern]
    assert names == ["Shotcrete thickness", "Shotcrete shear strength", "Bolt pattern 1 · length",
                     "Bolt pattern 1 · horizontal spacing", "Bolt pattern 1 · vertical spacing"]


def test_rf1b_rf1c_each_point_of_the_support_is_the_model_with_it():
    def pattern(name):
        return lambda project, x: project.with_section("support", replace(
            project.section("support"), patterns=(replace(project.section("support").patterns[0], **{name: x}),)))

    def shotcrete(name):
        return lambda project, x: project.with_section("support", replace(
            project.section("support"), shotcrete=replace(project.section("support").shotcrete, **{name: x})))

    patterns = [("support.patterns.0.length", 1.0, 15.0, pattern("length")),
                ("support.patterns.0.horizontal_spacing", 2.0, 6.0, pattern("horizontal_spacing")),
                ("support.patterns.0.vertical_spacing", 2.0, 6.0, pattern("vertical_spacing"))]
    for block in (WEDGE, PLANAR, TOPPLING):
        _each_point_is_the_model(_project(support=_pattern()), block, patterns)
    for block in (WEDGE, PLANAR):
        _each_point_is_the_model(_project(support=Support(shotcrete=Shotcrete(True, 0.05, 200.0))), block, [
            ("support.shotcrete.thickness", 0.0, 0.1, shotcrete("thickness")),
            ("support.shotcrete.strength", 0.0, 400.0, shotcrete("strength"))])


def test_rf1d_the_length_of_an_optimized_pattern_keeps_the_spacing_found():
    project = _project(support=_pattern(optimize=True), design_fs=1.5)
    from ogr_suprablock.core.support.optimize import resolved_support

    found, _ = resolved_support(project)
    [curve] = sweep(project, WEDGE, [Row("support.patterns.0.length", 5.0, 15.0)], 2)["curves"]
    fixed = replace(found, patterns=(replace(found.patterns[0], optimize=False),))
    for x, fs in zip(curve["values"], curve["fs"]):
        changed = replace(fixed, patterns=(replace(fixed.patterns[0], length=x),))
        assert abs(fs - _fs(project.with_section("support", changed), WEDGE)) < 1e-9


def test_rf1e_a_spacing_too_small_has_no_value_and_is_not_computed():
    """From 0 (which would be an endless pattern) up: that point has no value, the next ones do, and at once."""

    from ogr_suprablock.core.support.optimize import least_spacing

    project = _project(support=_pattern())
    least = least_spacing(project, SLOPE_FACE)
    assert 0.0 < least < 0.1
    started = time.perf_counter()
    [curve] = sweep(project, WEDGE, [Row("support.patterns.0.horizontal_spacing", 0.0, 2.0)], 2)["curves"]
    assert curve["states"] == ["invalid", "ok", "ok"] and curve["fs"][0] is None and curve["missing"] == 1
    assert time.perf_counter() - started < 30.0  # a bound for a hang, not a measure of speed


# ------------------------------------------------------------ T3: the random pressures and coefficients (RF-2, RF-2b, RF-4)


def _random(loads, **settings):
    return _project(loads, probabilistic=True, samples=1000, **settings)


def _keys(loads) -> list[str]:
    return [v.key for v in random_variables(_random(loads))[0]]


def test_rf2_the_random_loads_are_those_the_model_uses():
    every = tuple((k, NORMAL) for k in ("slope_face.pressure", "upper_face.pressure", "seismic.horizontal",
                                        "seismic.vertical", "seismic.coefficient"))
    ticked = FacePressure(True, pressure=10.0)
    assert _keys(Loads(slope_face=ticked, distributions=every)) == [
        "loads.slope_face.pressure", "loads.seismic.horizontal", "loads.seismic.vertical"]
    assert _keys(Loads(upper_face=ticked, seismic=Seismic(TREND_PLUNGE), distributions=every)) == [
        "loads.upper_face.pressure", "loads.seismic.coefficient"]
    assert _keys(Loads(seismic=Seismic(VECTOR), distributions=every)) == []  # the null vector: no force
    assert _keys(Loads(seismic=Seismic(VECTOR, vector=(1.0, 0.0, 0.0)), distributions=every)) == [
        "loads.seismic.coefficient"]


def test_rf2_the_probability_of_failure_of_a_random_seismic_coefficient():
    """The horizontal coefficient Normal, mean 0.1, σ 0.02, ±0.06: the factor falls as it grows, so the probability is
    that of the truncated normal above the coefficient of FS = 1 (a closed solution); 1000 samples of Latin Hypercube
    give it within 1/N. The joint dips with the face and its friction puts that coefficient inside the distribution."""

    def with_friction(project, friction):
        joints = project.section("joints")
        [family] = joints.families
        alone = replace(family, orientations=(replace(family.orientations[2], dip_direction=185.0),))
        return project.with_section("joints", replace(joints, families=(alone,), properties=tuple(
            replace(p, parameters={**p.parameters, "mohr_coulomb": (0.0, friction, 0.0)}) for p in joints.properties)))

    def fs(coefficient):
        return _fs(with_friction(_project(Loads(seismic=Seismic(horizontal=coefficient))), 36.0), Block("planar", joint=1))

    assert fs(0.05) > fs(0.1) > fs(0.15)
    low, high = 0.0, 1.0
    for _ in range(60):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if fs(middle) > 1.0 else (low, middle)
    critical = 0.5 * (low + high)
    # the closed form of a pseudo-static block without cohesion on a plane of 30°: tan(φ − ψ)
    assert abs(critical - math.tan(math.radians(36.0 - 30.0))) < 1e-9
    closed = stats.truncnorm(-3.0, 3.0, loc=0.1, scale=0.02).sf(critical)
    assert 0.05 < closed < 0.95
    loads = Loads(seismic=Seismic(horizontal=0.1), distributions=(("seismic.horizontal", NORMAL),))
    data = run(with_friction(_random(loads), 36.0), "planar")
    found = data["probabilistic"]["summary"]
    assert found["generated"] == found["valid"] == 1000
    assert abs(found["probability_of_failure"] - closed) < 1.0 / 1000 + 1e-9, (found, closed)
    sampled = [row["sampled"]["loads.seismic.horizontal"] for row in data["blocks"]]
    assert 0.04 <= min(sampled) < max(sampled) <= 0.16


def test_rf2_a_random_pressure_changes_each_sample():
    """Each sample is the deterministic model with the pressure sampled."""

    loads = Loads(slope_face=FacePressure(True, 5.0, 25.0, 10.0),
                  distributions=(("slope_face.pressure", Distribution("uniform", 0.0, 5.0, 5.0)),))
    data = run(_random(loads), "wedge")
    rows = [row for row in data["wedges"] if row["joints"] == [1, 2]]
    assert len({row["fs"] for row in rows}) > 900
    for row in rows[:5]:
        pressure = row["sampled"]["loads.slope_face.pressure"]
        assert 5.0 <= pressure <= 15.0
        fixed = _project(Loads(slope_face=FacePressure(True, 5.0, 25.0, pressure)))
        assert abs(_fs(fixed, WEDGE) - row["fs"]) < 1e-9


def test_rf4_a_file_of_version_23_opens_without_them_and_with_its_results():
    from ogr_suprablock.core.project import fileformat

    data = ROOT / "tests" / "data"
    assert fileformat.CURRENT_VERSION == 24
    with analyses():
        old = fileformat.from_bytes((data / "format_v23.ogrsb").read_bytes(), UNIT_KEYS)
        current = (data / "format_v24.ogrsb").read_bytes()
        assert old.converted_from == 23 and fileformat.from_bytes(current, UNIT_KEYS).converted_from is None
        assert fileformat.to_bytes(old.project, old.results, "0.0.0", "0.0.0") == current
        document = json.loads(current)
        document["model"]["loads"]["distributions"] = {"seismic.horizontal": WRITTEN}
        given = fileformat.from_document(document, UNIT_KEYS)
        assert dict(given.project.section("loads").distributions) == {"seismic.horizontal": NORMAL}
    assert model_fingerprint(given.project) == model_fingerprint(old.project)  # deterministic: it makes no result old


# ------------------------------------------------------------ T4: the API (RF-3, RF-5)


def test_rf3_the_operations_take_the_distributions_and_keep_the_others():
    with analyses():
        workspace = Workspace()
        pid = call(workspace, "project_new")["project_id"]
        call(workspace, "pressure_loads_set", project_id=pid, slope_face={"apply": True, "pressure": 10.0},
             distributions={"slope_face.pressure": WRITTEN})
        call(workspace, "seismic_load_set", project_id=pid, horizontal=0.1, distributions={"seismic.horizontal": WRITTEN})
        loads = workspace.get(pid).project.section("loads")
        assert dict(loads.distributions) == {"slope_face.pressure": NORMAL, "seismic.horizontal": NORMAL}
        # without the argument they stay; with None, that one goes
        call(workspace, "pressure_loads_set", project_id=pid, slope_face={"pressure": 12.0})
        assert workspace.get(pid).project.section("loads").distributions == loads.distributions
        call(workspace, "pressure_loads_set", project_id=pid, distributions={"slope_face.pressure": None})
        assert dict(workspace.get(pid).project.section("loads").distributions) == {"seismic.horizontal": NORMAL}
        try:
            call(workspace, "seismic_load_set", project_id=pid, distributions={"seismic.trend": WRITTEN})
        except ProjectError:
            pass
        else:
            raise AssertionError("a distribution of the trend was accepted")


def test_rf5_the_new_names_are_in_spanish():
    from ogr_ui.i18n import current_language, set_language, tr

    project = _project(_loads(), replace(_pattern(), shotcrete=Shotcrete(True)))
    before = current_language()
    try:
        set_language("es")
        names = [v.name.render(tr) for v in variables(project, WEDGE) if v.key.startswith(("loads.", "support."))]
    finally:
        set_language(before)
    assert names == ["Presión en la cara del talud", "Presión en la cara superior", "Carga puntual 1 · magnitud",
                     "Carga puntual 2 · magnitud", "Espesor de la gunita", "Resistencia a corte de la gunita",
                     "Malla de bulones 1 · longitud", "Malla de bulones 1 · espaciado horizontal",
                     "Malla de bulones 1 · espaciado vertical"]


# ------------------------------------------------------------ T5: the dialogs (RF-3)


def _probabilistic(window, on: bool) -> None:
    document = window.document
    project = document.project
    document.edit("Settings", project.with_section("settings", replace(project.section("settings"), probabilistic=on)))
    window.changed()


def _give(button, value) -> float:
    """Gives ``value`` in the dialog of ``button``; the mean it shows."""

    dialog = button.open_dialog()
    mean = dialog.editor.mean.internal_value()
    dialog.editor.set_value(value)
    dialog.apply()
    return mean


def test_rf3_the_pressures_have_their_distribution_only_in_probabilistic():
    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        window.do_pressure_loads()
        assert window.load_dialog.editor.distributions == {} and "distributions" not in window.load_dialog.editor.values()
        window.load_dialog.reject()
        document = window.document
        document.edit("Loads", document.project.with_section("loads", Loads(slope_face=FacePressure(True, 5.0, 25.0, 10.0))))
        _probabilistic(window, True)
        window.do_pressure_loads()
        editor = window.load_dialog.editor
        slope, upper = editor.distributions["slope_face.pressure"], editor.distributions["upper_face.pressure"]
        assert slope.isEnabled() and not upper.isEnabled()  # as its box: the face is not ticked
        assert _give(slope, DistributionValue(Kind.NORMAL, 10.0, 2.0, 6.0, 6.0)) == 10.0
        assert slope.text() == "Normal, σ = 2" and editor.invalid_reason() == ""
        window.load_dialog.apply()
        kept = (("slope_face.pressure", Distribution("normal", 2.0, 6.0, 6.0)),)
        assert window.document.project.section("loads").distributions == kept
        assert window.document.history.steps()[-1] == "Pressure loads"
        window.load_dialog.reject()
        # deterministic: not shown, and applying the dialog does not take it away
        _probabilistic(window, False)
        window.do_pressure_loads()
        editor = window.load_dialog.editor
        editor.boxes["slope_face.pressure"].setValue(15.0)
        window.load_dialog.apply()
        loads = window.document.project.section("loads")
        assert loads.slope_face.pressure == 15.0 and loads.distributions == kept
        window.load_dialog.reject()


def test_rf3_the_seismic_coefficients_have_theirs_and_one_is_in_two_pages():
    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        _probabilistic(window, True)
        window.do_seismic_load()
        editor = window.load_dialog.editor
        assert set(editor.distributions) == {"seismic.horizontal", "seismic.vertical", "seismic.coefficient"}
        from ogr_suprablock.gui.probabilistic.distribution import DistributionButton

        first, second = (b for b in editor.findChildren(DistributionButton) if b.key == "seismic.coefficient")
        for one, other, std in ((first, second, 0.01), (second, first, 0.02)):
            _give(one, DistributionValue(Kind.NORMAL, 0.0, std, 0.06, 0.06))
            assert one.text() == other.text() == f"Normal, σ = {std}"
            assert editor.values()["distributions"]["seismic.coefficient"]["std"] == std
        _give(editor.distributions["seismic.horizontal"], DistributionValue(Kind.NORMAL, 0.0, 0.02, 0.06, 0.06))
        window.load_dialog.apply()
        assert dict(window.document.project.section("loads").distributions) == {"seismic.horizontal": NORMAL,
                                                                                "seismic.coefficient": NORMAL}
        window.load_dialog.reject()
