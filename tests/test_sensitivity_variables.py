# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 011, RF-2, RF-4 to RF-7, RF-16: the variables of a block, how a value is put in the model and the range
proposed.

The lists follow RF-4 and RF-5 and the model of specs 002, 003, 007 and 008; a variable of a joint changes only that
joint (decision 1); the ranges are those of the models.
"""

from __future__ import annotations

import math
from dataclasses import replace

from ogr_suprablock.core.loads.model import TREND_PLUNGE, Loads, Seismic
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.sensitivity.variables import (
    Block,
    apply,
    block_of,
    find,
    propose,
    variable,
    variables,
)
from ogr_suprablock.core.slope.model import TensionCrack
from ogr_suprablock.core.water.model import (
    CUSTOM_PRESSURE,
    ELEVATION,
    WATER_SURFACE,
    CrackWater,
    Groundwater,
    Ponded,
    Water,
)

SLOPE = ["slope.face.dip", "slope.face.dip_direction", "slope.face.height", "slope.face.length",
         "slope.upper_face.dip", "slope.upper_face.dip_direction", "slope.upper_face.bench_width"]
MOHR_COULOMB = ["waviness", "cohesion", "friction_angle", "tensile_strength"]


def _joint(number, extra=()):
    return [f"joint.{number}.dip", f"joint.{number}.dip_direction"] + [f"joint.{number}.{k}" for k in MOHR_COULOMB] + \
        list(extra)


def _keys(project, block):
    return [v.key for v in variables(project, block)]


def _with(project, key, value):
    return project.with_section(key, value)


# ------------------------------------------------------------ T2: the catalogue (RF-2, RF-4, RF-5, RF-16)


def test_the_block_is_its_joints():
    assert block_of("wedge", {"id": 3, "joints": [3, 4], "basal": None}) == Block("wedge", (3, 4))
    assert block_of("wedge", {"id": 1, "joints": [1, 2], "basal": 2}) == Block("wedge", (1, 2), 2)
    assert block_of("planar", {"id": 1, "joint": 3}) == Block("planar", joint=3)
    data = {"orientations": [{"id": 1, "joint": 2, "fs": 0.7}, {"id": 2, "joint": 4, "fs": 1.2}]}
    assert find(data, Block("toppling", joint=4))["id"] == 2
    assert find(data, Block("toppling", joint=1)) is None
    assert Block("wedge", (3, 4)).numbers() == (3, 4) and Block("planar", joint=3).numbers() == (3,)


def test_the_wedge_of_the_default_project_has_the_variables_of_rf_4():
    project = default_project("metric_kpa")
    assert _keys(project, Block("wedge", (1, 2))) == SLOPE + _joint(1) + _joint(2) + ["slope.material.unit_weight"]
    found = {v.key: v for v in variables(project, Block("wedge", (1, 2)))}
    dip = found["slope.face.dip"]
    assert dip.current == 65.0 and dip.quantity == "angle" and (dip.rule.low, dip.rule.high) == (0.0, 90.0)
    assert dip.name.english == "Slope face dip"
    cohesion = found["joint.1.cohesion"]
    assert cohesion.name.english == "Joint 1 (45/125) · cohesion"
    assert cohesion.quantity == "stress" and cohesion.current == 0.0 and cohesion.rule.high == math.inf
    friction = found["joint.2.friction_angle"]
    assert friction.name.english == "Joint 2 (70/225) · friction angle" and friction.current == 35.0
    assert not friction.valid(90.0) and friction.valid(89.9)  # φ < 90° (OGR-CoreBlock 005)
    assert found["slope.material.unit_weight"].quantity == "unit_weight"
    assert found["slope.face.height"].quantity == "length"
    data = found["joint.1.cohesion"].as_dict()
    assert data["variable"] == "joint.1.cohesion" and data["low"] == 0.0 and data["high"] is None
    assert data["name"]["message"] == "Joint 1 (45/125) · cohesion" and data["proposed"] == [0.0, 10.0]


def test_automatic_length_and_bench_width_and_the_crack_come_and_go():
    project = default_project("metric_kpa")
    slope = project.section("slope")
    slope = replace(slope, face=replace(slope.face, use_default_length=True),
                    upper_face=replace(slope.upper_face, use_default_bench_width=True),
                    tension_crack=TensionCrack(True, 70.0, 165.0, 2.0))
    keys = _keys(_with(project, "slope", slope), Block("planar", joint=3))
    assert "slope.face.length" not in keys and "slope.upper_face.bench_width" not in keys
    assert keys[-4:] == ["slope.tension_crack.distance", "slope.tension_crack.dip", "slope.tension_crack.dip_direction",
                         "slope.material.unit_weight"]
    toppling = _keys(_with(project, "slope", slope), Block("toppling", joint=4))
    assert not any(k.startswith("slope.tension_crack") for k in toppling)  # the toppling has no tension crack


def test_the_water_gives_its_variables_by_method():
    project = default_project("metric_kpa")
    block = Block("wedge", (1, 2))

    def water_keys(water, slope=None):
        changed = _with(project, "water", water)
        if slope is not None:
            changed = _with(changed, "slope", slope)
        return [k for k in _keys(changed, block) if k.startswith("water.") or k.endswith("water_pressure")]

    assert water_keys(Water()) == []
    assert water_keys(Water(groundwater=Groundwater(ELEVATION, 5.0))) == ["water.groundwater.elevation",
                                                                          "water.groundwater.hu"]
    assert water_keys(Water(groundwater=Groundwater(WATER_SURFACE))) == []  # no surface: dry (spec 007, RF-13)
    assert water_keys(Water(groundwater=Groundwater(WATER_SURFACE), phreatic_surface=((-10.0, -15.0), (10.0, -2.0)))) \
        == ["water.groundwater.hu"]
    assert water_keys(Water(ponded=Ponded(True, -10.0))) == ["water.ponded.elevation"]
    cracked = replace(project.section("slope"), tension_crack=TensionCrack(True, 70.0, 165.0, 2.0))
    assert water_keys(Water(groundwater=Groundwater(CUSTOM_PRESSURE)), cracked) == [
        "joint.1.water_pressure", "joint.2.water_pressure", "water.tension_crack.pressure"]
    assert water_keys(Water(groundwater=Groundwater(CUSTOM_PRESSURE), tension_crack=CrackWater(False)), cracked) == [
        "joint.1.water_pressure", "joint.2.water_pressure"]
    found = variable(_with(project, "water", Water(groundwater=Groundwater(ELEVATION, 5.0))), block,
                     "water.groundwater.hu")
    assert found.quantity == "" and (found.rule.low, found.rule.high) == (0.0, 1.0)
    assert found.name.english == "Groundwater Hu"


def test_the_seismic_load_gives_its_coefficients():
    project = default_project("metric_kpa")
    block = Block("planar", joint=3)
    slope_direction = _with(project, "loads", Loads(seismic=Seismic(horizontal=0.1)))
    assert _keys(slope_direction, block)[-3:] == ["loads.seismic.horizontal", "loads.seismic.vertical",
                                                  "slope.material.unit_weight"]
    by_trend = _with(project, "loads", Loads(seismic=Seismic(TREND_PLUNGE, coefficient=0.2, trend=185.0)))
    assert _keys(by_trend, block)[-2:] == ["loads.seismic.coefficient", "slope.material.unit_weight"]


def _flexure(project):
    return project.with_section("settings", replace(project.section("settings"), toppling_model="block_flexure"))


def test_the_toppling_joint_has_its_spacing_its_base_and_the_point_of_application():
    project = default_project("metric_kpa")
    keys = _keys(project, Block("toppling", joint=4))
    base = [f"base.4.{k}" for k in MOHR_COULOMB]
    # R01-41, RF-5: the ratio of a sliding block only with the block flexure toppling, the only one that uses it
    assert keys == SLOPE + ["slope.base.inclination"] + _joint(4, ["joint.4.spacing"]) + base + \
        ["slope.material.unit_weight"]
    found = {v.key: v for v in variables(_flexure(project), Block("toppling", joint=4))}
    assert found["joint.4.spacing"].current == 2.4 and found["joint.4.spacing"].quantity == "length"
    assert found["base.4.cohesion"].name.english == "Base of joint 4 · cohesion"
    assert not found["slope.base.inclination"].valid(0.0) and not found["slope.base.inclination"].valid(90.0)
    ratio = found["loads.application.sliding"]
    assert ratio.current == 0.75 and (ratio.rule.low, ratio.rule.high) == (0.5, 1.0)


def test_the_wedge_with_a_basal_joint_has_its_basal_orientation():
    project = default_project("metric_kpa")
    keys = _keys(project, Block("wedge", (1, 2), 1))
    assert keys[-7:] == ["basal.1.dip", "basal.1.dip_direction", "basal.1.waviness", "basal.1.cohesion",
                         "basal.1.friction_angle", "basal.1.tensile_strength", "slope.material.unit_weight"]
    assert variable(project, Block("wedge", (1, 2), 1), "basal.1.dip").name.english == "Basal joint B1 (40/180) · dip"


def test_a_barton_bandis_joint_has_its_parameters():
    project = default_project("metric_kpa")
    joints = project.section("joints")
    joints = replace(joints, properties=(replace(joints.properties[0], model="barton_bandis"),))
    keys = _keys(_with(project, "joints", joints), Block("planar", joint=3))
    assert [k for k in keys if k.startswith("joint.")] == [
        "joint.3.dip", "joint.3.dip_direction", "joint.3.waviness", "joint.3.jrc", "joint.3.jcs",
        "joint.3.residual_friction_angle"]
    jcs = variable(_with(project, "joints", joints), Block("planar", joint=3), "joint.3.jcs")
    assert jcs.name.english == "Joint 3 (30/185) · JCS" and not jcs.valid(0.0)


def test_the_a_of_the_power_curve_converts_with_its_power():
    project = default_project("metric_kpa")
    joints = project.section("joints")
    joints = replace(joints, properties=(replace(joints.properties[0], model="power_curve"),))
    found = variable(_with(project, "joints", joints), Block("planar", joint=3), "joint.3.a")
    assert found.quantity == "stress" and found.power == 0.0  # b = 1: kPa^0 (OGR-CoreBlock 005 defaults)


# ------------------------------------------------------------ T3: putting a value in the model (RF-7)


def test_a_datum_of_the_slope_the_water_and_the_loads_changes_alone():
    project = default_project("metric_kpa")
    changed = apply(project, "slope.face.dip", 60.0)
    assert changed.section("slope").face.dip == 60.0
    assert replace(changed.section("slope"), face=project.section("slope").face) == project.section("slope")
    assert changed.section("joints") == project.section("joints")
    assert apply(project, "water.groundwater.hu", 0.5).section("water").groundwater.hu == 0.5
    assert apply(project, "loads.seismic.horizontal", 0.1).section("loads").seismic.horizontal == 0.1
    assert apply(project, "loads.application.sliding", 0.9).section("loads").application.sliding == 0.9
    assert project.section("slope").face.dip == 65.0  # the project itself does not change (RF-13)
    try:
        apply(project, "nowhere.at.all", 1.0)
    except KeyError:
        pass
    else:
        raise AssertionError("an unknown key must be refused")


def test_a_variable_of_a_joint_changes_only_that_joint():
    """Decision 1: joints 1 and 2 share «Joint property 1»; the cohesion of joint 1 is given to a copy of it."""

    project = default_project("metric_kpa")
    changed = apply(project, "joint.1.cohesion", 5.0).section("joints")
    first, second = changed.families[0].orientations[:2]
    assert first.property != "p1" and second.property == "p1"
    assert changed.property(first.property).values() == (5.0, 35.0, 0.0)
    assert changed.property("p1").values() == (0.0, 35.0, 0.0)
    waviness = apply(project, "joint.2.waviness", 7.0).section("joints")
    assert waviness.property(waviness.families[0].orientations[1].property).waviness == 7.0
    turned = apply(project, "joint.3.dip_direction", 190.0).section("joints")
    assert turned.families[0].orientations[2].dip_direction == 190.0
    assert turned.families[0].orientations[2].property == "p1"
    wet = apply(project, "joint.1.water_pressure", 20.0).section("joints")
    assert wet.property(wet.families[0].orientations[0].property).water_pressure == 20.0


def test_the_spacing_and_the_base_of_toppling_are_those_of_the_set_of_the_joint():
    project = default_project("metric_kpa")
    spaced = apply(project, "joint.4.spacing", 3.0).section("joints")
    assert spaced.families[0].toppling_spacing == 3.0
    based = apply(project, "base.4.cohesion", 8.0).section("joints")
    family = based.families[0]
    assert family.base_property != "p1" and based.property(family.base_property).values() == (8.0, 35.0, 0.0)
    assert all(o.property == "p1" for o in family.orientations)


def test_the_basal_orientation_and_its_property():
    project = default_project("metric_kpa")
    joints = apply(project, "basal.1.dip", 30.0).section("joints")
    assert joints.basal_set().orientations[0].dip == 30.0
    joints = apply(project, "basal.1.friction_angle", 30.0).section("joints")
    basal = joints.basal_set().orientations[0]
    assert basal.property != "p1" and joints.property(basal.property).values() == (0.0, 30.0, 0.0)


def test_the_range_proposed_around_the_value():
    """RF-6: ±10° for an angle, ±50 % for another quantity, from 0 the range of its quantity, within its range."""

    project = default_project("metric_kpa")
    wedge = {v.key: v for v in variables(project, Block("wedge", (1, 2)))}
    assert propose(wedge["slope.face.dip"]) == (55.0, 75.0)
    assert propose(wedge["slope.upper_face.dip"]) == (0.0, 10.0)  # −10° is outside [0, 90]
    assert propose(wedge["joint.1.cohesion"]) == (0.0, 10.0)
    assert propose(wedge["joint.1.friction_angle"]) == (25.0, 45.0)
    assert propose(wedge["slope.material.unit_weight"]) == (13.0, 39.0)
    assert propose(wedge["slope.face.height"]) == (7.5, 22.5)
    assert propose(wedge["joint.1.dip_direction"]) == (115.0, 135.0)
    wet = _with(project, "water", Water(groundwater=Groundwater(ELEVATION, 0.0)))
    found = {v.key: v for v in variables(wet, Block("wedge", (1, 2)))}
    assert propose(found["water.groundwater.elevation"]) == (-5.0, 5.0)
    assert propose(found["water.groundwater.hu"]) == (0.5, 1.0)
    shaking = _with(project, "loads", Loads(seismic=Seismic(horizontal=0.1)))
    found = {v.key: v for v in variables(shaking, Block("planar", joint=3))}
    low, high = propose(found["loads.seismic.horizontal"])
    assert abs(low - 0.05) < 1e-12 and abs(high - 0.15) < 1e-12
    assert propose(found["loads.seismic.vertical"]) == (0.0, 0.1)
    toppling = {v.key: v for v in variables(_flexure(project), Block("toppling", joint=4))}  # R01-41, RF-5
    assert propose(toppling["joint.4.dip_direction"]) == (0.0, 15.0)
    assert propose(toppling["loads.application.sliding"]) == (0.5, 1.0)
