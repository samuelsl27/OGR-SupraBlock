# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-31, T1 to T4: the distribution of the spacing of a joint set and the parameters of a bolt property as
variables of the sensitivity and of the probabilistic analysis; the model, the file of version 21, the fingerprints
and the statistics a caller who does not give them keeps."""

from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path

import numpy as np
from _fakes import UNIT_KEYS, analyses

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.joints.section import JOINTS
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.variables import (
    draw,
    random_variables,
    sample_problem,
    sample_project,
)
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.compute import ANALYSES
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.sensitivity.rows import Row
from ogr_suprablock.core.sensitivity.sweep import evaluate, sweep
from ogr_suprablock.core.sensitivity.variables import Block, apply, variables
from ogr_suprablock.core.support.model import (
    BoltPattern,
    BoltProperty,
    SpotBolt,
    Support,
    bolt_variables,
    default_parameters,
    with_bolt_value,
)
from ogr_suprablock.core.support.section import SUPPORT

DATA = Path(__file__).resolve().parent / "data"
NORMAL = Distribution("normal", 0.5, 1.5, 1.5)
CAPACITY = Distribution("normal", 20.0, 60.0, 60.0)


def _with(project, key, **values):
    return project.with_section(key, replace(project.section(key), **values))


def _spacing(project, distribution=NORMAL, index=0):
    joints = project.section("joints")
    families = list(joints.families)
    families[index] = replace(families[index], spacing_stats=distribution)
    return project.with_section("joints", replace(joints, families=tuple(families)))


def _bolted(project, distributions=(("tensile_capacity", CAPACITY),), kind="mechanically_anchored"):
    """``project`` with the bolt property b1 of ``kind`` with ``distributions`` and a spot bolt that uses it."""

    support = project.section("support")
    prop = replace(support.bolt_properties[0], kind=kind, distributions=dict(distributions))
    return project.with_section("support", replace(support, bolt_properties=(prop,),
                                                   spot_bolts=(SpotBolt("b1", 20.0, vertical=5.0),)))


def _probabilistic(project, **settings):
    return _with(project, "settings", probabilistic=True, **settings)


def _keys(project):
    return [v.key for v in random_variables(project)[0]]


# ------------------------------------------------------------ T1: the model and the file (RF-1, RF-3, RF-5)


def test_t1_the_distributions_go_to_the_file_and_come_back():
    with analyses():
        project = _bolted(_spacing(default_project("metric_kpa")),
                          (("tensile_capacity", CAPACITY), ("bonded_length", NORMAL)))
        data = fileformat.to_bytes(project, {}, "0.0.0", "0.0.0")
        loaded = fileformat.from_bytes(data, UNIT_KEYS)
    assert loaded.converted_from is None and loaded.project == project
    assert loaded.project.section("joints").families[0].spacing_stats == NORMAL
    assert dict(loaded.project.section("support").bolt_properties[0].distributions) == {
        "tensile_capacity": CAPACITY, "bonded_length": NORMAL}
    written = SUPPORT.write(project.section("support"))["bolt_properties"][0]["statistics"]
    assert written == {"distributions": {
        "bonded_length": {"kind": "normal", "std": 0.5, "relative_minimum": 1.5, "relative_maximum": 1.5},
        "tensile_capacity": {"kind": "normal", "std": 20.0, "relative_minimum": 60.0, "relative_maximum": 60.0}}}
    assert JOINTS.write_family(project.section("joints").families[0])["toppling"]["spacing_distribution"] == {
        "kind": "normal", "std": 0.5, "relative_minimum": 1.5, "relative_maximum": 1.5}


def test_t1_a_file_of_version_20_opens_without_them_and_its_results_stay_current():
    """RF-5: the sample of version 20 opens converted, without any distribution, as the model of the current sample
    (version 23 since R02-11); and a probabilistic project with its results, written as version 20 wrote it (without
    the new keys), opens with its results current: the fingerprint is the one it was written with."""

    from ogr_suprablock.core.project.compute import compute

    with analyses():
        old = fileformat.from_bytes((DATA / "format_v20.ogrsb").read_bytes(), UNIT_KEYS)
        current = fileformat.from_bytes((DATA / "format_v26.ogrsb").read_bytes(), UNIT_KEYS)
    assert old.converted_from == 20 and current.converted_from is None
    assert all(f.spacing_stats is None for f in old.project.section("joints").families)
    assert all(not p.distributions for p in old.project.section("support").bolt_properties)
    assert old.project == current.project
    project = _probabilistic(_bolted(default_project("metric_kpa"), ()), samples=3)
    project = _with(project, "settings", analyses={"wedge": False, "planar": True, "toppling": False})
    document = fileformat.parse(fileformat.to_bytes(project, compute(project), "0.0.0", "0.0.0"))
    document["format_version"] = 20
    for family in document["model"]["joints"]["families"]:
        del family["toppling"]["spacing_distribution"]
    for prop in document["model"]["support"]["bolt_properties"]:
        del prop["statistics"]
    loaded = fileformat.from_document(document, UNIT_KEYS)
    assert loaded.converted_from == 20 and loaded.project == project
    assert loaded.results["planar"].model_fingerprint == model_fingerprint(loaded.project)


def test_t1_the_fingerprint_takes_them_only_when_probabilistic_and_only_when_given():
    """Plan, decision 9: deterministic, the distributions do not count; probabilistic, they count, and without any the
    fingerprint is that of format 20 (the same dictionary as before: no new key)."""

    from ogr_suprablock.core.probabilistic.variables import fingerprint_data

    project = default_project("metric_kpa")
    given = _bolted(_spacing(project))
    plain = _bolted(project, ())
    assert model_fingerprint(given) == model_fingerprint(plain)
    assert model_fingerprint(_probabilistic(given)) != model_fingerprint(_probabilistic(plain))
    assert model_fingerprint(_probabilistic(_spacing(plain))) != model_fingerprint(_probabilistic(plain))
    assert model_fingerprint(_probabilistic(_bolted(project))) != model_fingerprint(_probabilistic(plain))
    found = fingerprint_data(_probabilistic(plain))
    assert "bolts" not in found and all("spacing" not in f for f in found["families"].values())


def test_t1_a_bad_distribution_is_refused_by_its_path():
    with analyses():
        good = fileformat.parse(fileformat.to_bytes(_bolted(default_project("metric_kpa")), {}, "0", "0"))
    cases = (
        (lambda m: m["joints"]["families"][0]["toppling"].update(spacing_distribution={"kind": "nope", "std": 1.0,
                                                                                      "relative_minimum": 0.0,
                                                                                      "relative_maximum": 0.0}),
         "model.joints.families[0].toppling.spacing_distribution.kind"),
        (lambda m: m["support"]["bolt_properties"][0]["statistics"]["distributions"].update(colour={}),
         "model.support.bolt_properties[0].statistics.distributions.colour"),
        (lambda m: m["support"]["bolt_properties"][0]["statistics"]["distributions"]["tensile_capacity"].update(
            std=-1.0), "model.support.bolt_properties[0].statistics.distributions.tensile_capacity.std"),
    )
    for change, path in cases:
        import copy

        document = copy.deepcopy(good)
        change(document["model"])
        try:
            with analyses():
                fileformat.from_document(document, UNIT_KEYS)
        except FieldError as error:
            assert error.path == path, (error.path, path)
        else:
            raise AssertionError(path)


def test_t1_who_changes_the_sets_or_the_properties_without_their_statistics_keeps_them():
    """Plan, decision 10: the common editor of bolt properties and a caller of the API that knows nothing of the
    statistics do not wipe them."""

    with analyses():
        workspace = Workspace()
        pid = call(workspace, "project_new")["project_id"]
        document = workspace.get(pid)
        document.edit("test", _bolted(_spacing(document.project)))
        sets = call(workspace, "joints_get", project_id=pid)["joints"]["families"]
        for item in sets:
            del item["toppling"]["spacing_distribution"]
            item["toppling"]["lateral_limits"] = 25.0
        call(workspace, "joint_orientations_set", project_id=pid, families=sets)
        family = workspace.get(pid).project.section("joints").families[0]
        assert family.spacing_stats == NORMAL and family.toppling_lateral_limits == 25.0
        properties = call(workspace, "support_get", project_id=pid)["support"]["bolt_properties"]
        for item in properties:
            del item["statistics"]
            item["name"] = "Renamed"
        call(workspace, "bolt_properties_set", project_id=pid, properties=properties)
        prop = workspace.get(pid).project.section("support").bolt_properties[0]
        assert prop.name == "Renamed" and dict(prop.distributions) == {"tensile_capacity": CAPACITY}
        # given, they are taken: here, none
        properties[0]["statistics"] = {"distributions": {}}
        call(workspace, "bolt_properties_set", project_id=pid, properties=properties)
        assert not workspace.get(pid).project.section("support").bolt_properties[0].distributions


# ------------------------------------------------------------ T2: the parameters that are variables (RF-2, RF-3)


def _prop(kind, use_shear=False, **parameters):
    values = dict(default_parameters())
    if parameters:
        values[kind] = parameters["values"]
    return BoltProperty("b1", "Bolt", "#0072b2", kind, values, use_shear=use_shear)


def test_t2_each_type_gives_its_parameters_with_their_quantities():
    """The help of the program of reference on the bolts in a probabilistic analysis: the capacities of the type, the
    bonded length of a grouted dowel, the shear capacity when used; none of a user-defined bolt."""

    def found(prop):
        return [(v.key, v.quantity, v.value) for v in bolt_variables(prop)]

    assert found(_prop("simple_bolt_force")) == [("tensile_capacity", "force", 100.0)]
    assert found(_prop("simple_bolt_force", True)) == [("tensile_capacity", "force", 100.0)]  # no shear of its own
    assert found(_prop("mechanically_anchored")) == [("tensile_capacity", "force", 100.0),
                                                     ("plate_capacity", "force", 100.0),
                                                     ("anchor_capacity", "force", 100.0)]
    assert found(_prop("mechanically_anchored", True))[-1] == ("shear_capacity", "force", 10.0)
    # bonded along the whole length: no mean for the bonded length
    assert [k for k, _q, _v in found(_prop("grouted_dowel"))] == ["tensile_capacity", "plate_capacity",
                                                                  "bond_strength"]
    dowel = found(_prop("grouted_dowel", values=(240.0, 100.0, 0.0, 340.0, 8.0, 20.0)))
    assert dowel[2:] == [("bond_strength", "force_per_length", 340.0), ("bonded_length", "length", 8.0)]
    for kind in ("cable_bolt", "split_set", "swellex"):
        assert [k for k, _q, _v in found(_prop(kind))] == ["tensile_capacity", "plate_capacity", "bond_strength"]
    assert found(_prop("user_defined")) == [] and found(_prop("user_defined", True)) == []


def test_t2_a_value_reaches_every_bolt_of_its_property_and_nothing_else():
    other = replace(_prop("mechanically_anchored"), key="b2")
    support = Support((_prop("mechanically_anchored"), other),
                      (BoltPattern("b1"),), (SpotBolt("b1"), SpotBolt("b2")))
    changed = with_bolt_value(support, "b1", "plate_capacity", 55.0)
    assert changed.bolt_properties[0].values().tolist() == [100.0, 55.0, 100.0, 0.0, math.inf, 10.0]
    assert changed.bolt_properties[1] == other and changed.patterns == support.patterns
    # the other types keep theirs (as the parameters of the seven)
    assert changed.bolt_properties[0].parameters["grouted_dowel"] == support.bolt_properties[0].parameters[
        "grouted_dowel"]
    assert [p.key for p in Support((_prop("simple_bolt_force"), other), spot_bolts=(SpotBolt("b2"),))
            .used_properties()] == ["b2"]


# ------------------------------------------------------------ T3: the random variables (RF-1, RF-3)


def test_t3_the_new_columns_only_when_their_data_are_used():
    project = _probabilistic(default_project("metric_kpa"))
    assert _keys(project) == []
    spaced = _spacing(project)
    assert _keys(spaced) == ["spacing.f1"]
    assert _keys(_with(spaced, "settings", analyses={"wedge": True, "planar": True, "toppling": False})) == []
    first = spaced.section("joints").families[0]
    second = replace(first, key="f2", name="Joint set 2", spacing_stats=None)
    assert _keys(_with(spaced, "joints", families=(first, second))) == ["spacing.f1"]
    assert _keys(_with(spaced, "joints", families=(replace(first, included=False), second))) == []
    # a distribution without spread draws nothing
    assert _keys(_spacing(project, Distribution("normal", 0.5, 0.0, 0.0))) == []
    bolted = _bolted(project, (("tensile_capacity", CAPACITY), ("bond_strength", CAPACITY)))
    assert _keys(bolted) == ["bolt.b1.tensile_capacity"]  # the bond strength is not of a mechanical bolt
    unused = _with(bolted, "support", spot_bolts=())
    assert _keys(unused) == []
    [variable] = random_variables(bolted)[0]
    assert variable.columns[0].quantity == "force" and variable.mean == 100.0
    assert variable.columns[0].name.english == "Bolt property «Bolt property 1» · tensile capacity"
    [spacing] = random_variables(spaced)[0]
    assert spacing.columns[0].quantity == "length" and spacing.mean == 2.4
    assert spacing.columns[0].name.english == "Joint set «Joint set 1» · spacing"


def test_t3_each_value_reaches_its_datum_in_the_model_of_a_sample():
    project = _bolted(_spacing(_probabilistic(default_project("metric_kpa"))))
    sample = sample_project(project, ("spacing.f1", "bolt.b1.tensile_capacity"), (3.1, 140.0))
    assert sample.section("joints").families[0].toppling_spacing == 3.1
    assert sample.section("support").bolt_properties[0].values()[0] == 140.0
    assert project.section("joints").families[0].toppling_spacing == 2.4  # the project given never changes
    assert sample_problem(sample) is None
    bad = sample_project(project, ("bolt.b1.tensile_capacity",), (-1.0,))
    assert sample_problem(bad).code == "field.not_negative"
    assert sample_problem(sample_project(project, ("spacing.f1",), (0.0,))).code == "field.positive"


def test_t3_the_samples_draw_the_truncated_normal_and_each_factor_is_that_of_its_model():
    """The values of the spacing within mean ± the relative limits; the factor of the toppling of each sample, that of
    the deterministic model with the spacing of the sample (the number of blocks changes from one to the next)."""

    from ogr_suprablock.core.probabilistic.run import run

    project = _spacing(_probabilistic(default_project("metric_kpa"), samples=12),
                       Distribution("normal", 0.8, 2.0, 2.0))
    samples = draw(project)
    column = samples.values[:, samples.names.index("spacing.f1")]
    assert column.min() >= 0.4 - 1e-12 and column.max() <= 4.4 + 1e-12 and np.std(column) > 0.3
    data = run(project, "toppling")
    rows = data["orientations"]
    assert rows, data
    counts = set()
    for row in rows[:12]:
        spacing = row["sampled"]["spacing.f1"]
        model = sample_project(project, ("spacing.f1",), (spacing,))
        deterministic = ANALYSES["toppling"].compute(model, lambda: False, None)
        same = next(r for r in deterministic["orientations"] if r["joint"] == row["joint"])
        assert same["fs"] == row["fs"] or (math.isnan(same["fs"]) and math.isnan(row["fs"]))
        counts.add(len(same["blocks"]))
    assert len(counts) > 1  # the number of blocks changes with the spacing


# ------------------------------------------------------------ T4: the sensitivity (RF-2)


def _planar_bolted():
    """A dry planar block of 35° under a slope of 50°, per metre, with a simple active bolt of 200 kN at 40° into the
    slope on its face (tutorial 11 of planar sliding of the program of reference, without its water)."""

    import test_planar_validation as planar_cases

    project = default_project("metric_kpa")
    project = project.with_section("slope", planar_cases._slope(50.0, 60.0, upper=10.0, unit_weight=26.0))
    project = project.with_section("joints", planar_cases._joints(35.0, parameters=(0.0, 35.0, 0.0)))
    prop = BoltProperty("b1", "Bolt property 1", "#0072b2", "simple_bolt_force",
                        {**default_parameters(), "simple_bolt_force": (200.0, 0.0, 0.0, 0.0, math.inf, 0.0)})
    return project.with_section("support", Support((prop,), spot_bolts=(
        SpotBolt("b1", 200.0, "trend_plunge", 0.0, 40.0, horizontal=0.5, vertical=30.0),)))


def test_t4_the_variables_of_the_bolts_in_the_three_analyses_and_only_with_bolts():
    project = _bolted(default_project("metric_kpa"))
    for analysis in ("wedge", "planar", "toppling"):
        block = Block(analysis, (1, 2)) if analysis == "wedge" else Block(analysis, joint=1)
        keys = [v.key for v in variables(project, block)]
        assert keys[-3:] == ["bolt.b1.tensile_capacity", "bolt.b1.plate_capacity", "bolt.b1.anchor_capacity"], keys
        assert not any(v.key.startswith("bolt.") for v in variables(default_project("metric_kpa"), block))
    [force] = [v for v in variables(_planar_bolted(), Block("planar", joint=1)) if v.key.startswith("bolt.")]
    assert force.name.english == "Bolt property «Bolt property 1» · force" and force.current == 200.0
    assert force.quantity == "force" and not force.valid(-1.0) and force.valid(0.0)


def test_t4_each_point_is_the_model_with_the_datum_changed_and_the_curve_moves():
    """Each point of the sweep gives the factor of the deterministic model with the force changed (rule 7: it moves the
    number, and the force acts on the block)."""

    from ogr_suprablock.core.support.optimize import resolved_support

    project = _planar_bolted()
    block = Block("planar", joint=1)
    found = sweep(project, block, [Row("bolt.b1.tensile_capacity", 100.0, 400.0)], 6)
    [curve] = found["curves"]
    assert curve["states"] == ["ok"] * 7
    for value, fs in zip(curve["values"], curve["fs"]):
        model = apply(project, "bolt.b1.tensile_capacity", value)
        [row] = ANALYSES["planar"].compute(model, lambda: False, None)["blocks"]
        assert abs(row["fs"] - fs) < 1e-12, (value, row["fs"], fs)
        support, _ = resolved_support(model, lambda: False)
        assert evaluate(model, block, support)[0] == fs
    assert all(b > a for a, b in zip(curve["fs"], curve["fs"][1:]))  # an active force: the factor grows with it


# ------------------------------------------------------------ T6: the API and the report (RF-6)


def test_t6_the_report_gives_the_new_variables_with_their_units():
    """R01-10's table of the random variables: the spacing in m and the force in kN, with their distribution, in
    English and in Spanish."""

    from test_report_r01_10 import _numbers, _report, _table_after

    from ogr_suprablock.core.project.document import Document

    project = _bolted(_spacing(_probabilistic(default_project("metric_kpa"), samples=5)))
    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(project))
    rows = _table_after(_report(workspace, pid)["html"], "Random Variables")
    assert rows is not None
    by_name = {r[0]: r for r in rows[1:]}
    spacing = by_name["Joint set «Joint set 1» · spacing"]
    assert _numbers(spacing[2]) == [2.4] and "m" in spacing[2] and _numbers(spacing[3]) == [0.5], spacing
    assert _numbers(spacing[6]) == [0.9] and _numbers(spacing[7]) == [3.9], spacing
    force = by_name["Bolt property «Bolt property 1» · tensile capacity"]
    assert _numbers(force[2]) == [100.0] and "kN" in force[2] and _numbers(force[3]) == [20.0], force
    spanish = _table_after(_report(workspace, pid, "es")["html"], "Variables aleatorias")
    names = [r[0] for r in spanish[1:]]
    assert "Familia «Joint set 1» · espaciado" in names, names
    assert "Propiedad de bulón «Bolt property 1» · capacidad a tracción" in names, names
    got = call(workspace, "random_variables", project_id=pid)
    assert [(v["key"], v["columns"][0]["quantity"], v["mean"]) for v in got["variables"]] == [
        ("spacing.f1", "length", 2.4), ("bolt.b1.tensile_capacity", "force", 100.0)]


def test_t6_support_get_gives_the_statistics():
    with analyses():
        workspace = Workspace()
        pid = call(workspace, "project_new")["project_id"]
        document = workspace.get(pid)
        document.edit("test", _bolted(document.project))
        got = call(workspace, "support_get", project_id=pid)["support"]["bolt_properties"][0]["statistics"]
    assert got == {"distributions": {"tensile_capacity": {"kind": "normal", "std": 20.0, "relative_minimum": 60.0,
                                                          "relative_maximum": 60.0}}}
