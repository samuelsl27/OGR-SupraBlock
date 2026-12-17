# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-22, RF-2 and RF-3: the toppling with Barton-Bandis or the power curve evaluates the joints value by
value with ``JointStrength`` of OGR-CoreBlock (005, RF-20) and gives the number it gave when it asked the batch
function ``shear_force`` each time.

The way of before is kept here, in a test ``_Strength`` (decision 6 of the plan): the same design strength, with
``shear_force`` for every value. It is put in the module for the test and taken out at the end (rule 5). The external
validation of the toppling is that of ``test_toppling_validation`` and the flexure tests, which do not change."""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
from ogr_coreblock.design import NONE, STANDARDS
from ogr_coreblock.strength import shear_force

import ogr_suprablock.core.toppling.analysis as analysis
from ogr_suprablock.core.joints.model import default_basal
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.run import run
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results

from test_toppling_analysis import prop, toppling_joints

#: the slope of the c7 models of the review: 70/180, 30 m, upper face 5/180, base 40°, γ 26 kN/m³
C7 = Slope(face=SlopeFace(70.0, 180.0, 30.0, False, False, 1.0), upper_face=UpperFace(5.0, 180.0, True, 7.5),
           base=Base(40.0), material=Material(26.0))
#: the same slope 10 m high, with 7 blocks (9 in flexure): the way of before takes seconds, not tens of them
LOW = replace(C7, face=replace(C7.face, height=10.0))
#: Barton-Bandis JRC 20, JCS 50 MPa, φr 25°: the angle passes 70° at the lowest stresses
BARTON_BANDIS = (20.0, 50000.0, 25.0)
#: the power curve a 0.5, b 1, c 10 kPa, d 5 kPa (with cohesion and tension: the slowest of the review)
POWER = (0.5, 1.0, 10.0, 5.0)
FLEXURE = TopplingOptions(model="block_flexure")


def _barton_bandis(key="p1", parameters=BARTON_BANDIS, waviness=0.0):
    return prop(key, waviness=waviness, model="barton_bandis", barton_bandis=parameters)


def _power(key="p1", parameters=POWER, waviness=0.0):
    joint = prop(key, waviness=waviness)
    return replace(joint, model="power_curve", parameters={**joint.parameters, "power_curve": parameters})


def _joints(joint, base=None):
    return toppling_joints(((60.0, 0.0),), 2.5, joint, base)


class _BatchStrength(analysis._Strength):
    """The way of before (the R01-22 review, «Evidencia»): every value of Barton-Bandis and of the power curve asked
    to ``shear_force`` of OGR-CoreBlock with arrays of one element, divided by the factor of the standard."""

    def __init__(self, prop, standard, limit=None) -> None:
        super().__init__(prop, standard, limit)
        model = analysis.MODEL_KEYS[prop.model]
        values = list(prop.values()) + [0.0] * (analysis.PARAMETER_SLOTS - len(prop.values()))
        designed = analysis.design_joint(np.array([int(model)]), np.array([values], dtype=float),
                                         np.array([prop.waviness], dtype=float), standard)
        self._batch = (np.array([int(model)]), designed.params.reshape(1, analysis.PARAMETER_SLOTS),
                       designed.waviness.reshape(1))

    def _found(self, normal, length):
        return shear_force(*self._batch, np.array([normal]), np.array([length]), np.array([True]),
                           max_angle=self.limit)

    def shear(self, normal, length):
        if length <= 0.0:
            return 0.0
        if self.linear:
            return max(0.0, self.cohesion * length + normal * self.friction)
        if normal < 0.0:
            return 0.0
        return float(self._found(normal, length).shear[0]) / self.factor

    def above_70(self, normal, length):
        if self.linear or length <= 0.0 or normal <= 0.0:
            return False
        return bool(self._found(normal, length).beyond_angle_limit[0])


def _before(function):
    """What ``function()`` gives with the way of before; the module as it was afterwards (rule 5)."""

    kept = analysis._Strength
    analysis._Strength = _BatchStrength
    try:
        return function()
    finally:
        analysis._Strength = kept


def _same(found, expected, where="result", relative=1e-9):
    """``found`` and ``expected`` equal: their texts and flags exactly, their numbers to ``relative``."""

    if isinstance(expected, dict):
        assert isinstance(found, dict) and found.keys() == expected.keys(), where
        for key in expected:
            _same(found[key], expected[key], f"{where}.{key}", relative)
    elif isinstance(expected, (list, tuple)):
        assert isinstance(found, (list, tuple)) and len(found) == len(expected), where
        for i, (a, b) in enumerate(zip(found, expected)):
            _same(a, b, f"{where}[{i}]", relative)
    elif isinstance(expected, float) and not isinstance(expected, bool):
        if math.isnan(expected) or math.isinf(expected):
            assert found == expected or (math.isnan(found) and math.isnan(expected)), (where, found, expected)
        else:
            assert abs(found - expected) <= relative * max(abs(expected), 1.0), (where, found, expected)
    else:
        assert found == expected, (where, found, expected)


# ------------------------------------------------------------ the strength, value by value (RF-2)

#: normal forces (kN) on 2.5 m: tension, nothing, low stresses where the angle passes 70° and 90°, around JCS and
#: above it, and a large one
_NORMALS = (-50.0, -1e-9, 0.0, 1e-12, 1e-6, 0.01, 0.3, 2.0, 25.0, 140.0, 900.0, 7.5e3, 1.2e5, 1.249e5, 1.25e5,
            1.3e5, 4e5, 3e7)


def _strengths():
    """Each property as the toppling builds it: Barton-Bandis with and without the limit of 70° (R01-04), with
    waviness and with a standard, at JCS over 90° at the lowest stresses; the power curve with cohesion and tension,
    with b < 1 (where σn + d = 0 matters) and with b > 1."""

    eurocode = STANDARDS["eurocode_7_da1_c2"]  # divides c and tan φ (and the parameters of the other models)
    return [
        (_barton_bandis(), NONE, 70.0),
        (_barton_bandis(), NONE, None),
        (_barton_bandis(waviness=4.0), NONE, 70.0),
        (_barton_bandis(), eurocode, 70.0),
        (_barton_bandis(parameters=(20.0, 1e6, 30.0)), NONE, None),
        (_barton_bandis(parameters=(2.0, 30000.0, 28.0)), NONE, 70.0),
        (_power(), NONE, 70.0),
        (_power(parameters=(2.0, 0.6, 0.0, 10.0)), NONE, 70.0),
        (_power(parameters=(0.7, 0.75, 0.0, 0.0), waviness=3.0), eurocode, 70.0),
        (_power(parameters=(1.2, 1.3, 5.0, 0.0)), NONE, None),
    ]


def test_the_strength_of_each_value_is_that_of_the_batch_function():
    for joint, standard, limit in _strengths():
        now = analysis._Strength(joint, standard, limit)
        before = _BatchStrength(joint, standard, limit)
        assert (now.tension, now.cohesion, now.factor) == (before.tension, before.cohesion, before.factor)
        for length in (0.0, 2.5, 7.0):
            for normal in _NORMALS:
                found, expected = now.shear(normal, length), before.shear(normal, length)
                assert abs(found - expected) <= 1e-12 * max(abs(expected), 1e-300), (joint.model, normal, length)
                assert now.above_70(normal, length) == before.above_70(normal, length), (joint.model, normal, length)


def test_the_angle_above_70_is_found_with_barton_bandis_and_never_with_the_power_curve():
    """The two answers of ``above_70`` occur in the sweep: the comparison above is not empty."""

    rough = analysis._Strength(_barton_bandis(), NONE, 70.0)
    assert rough.above_70(0.3, 2.5) and not rough.above_70(7.5e3, 2.5)
    assert not rough.above_70(-1.0, 2.5) and not rough.above_70(0.3, 0.0)
    assert not any(analysis._Strength(_power(), NONE, 70.0).above_70(n, 2.5) for n in _NORMALS)


# ------------------------------------------------------------ the toppling, as before (RF-2)


def _cases():
    eurocode = STANDARDS["eurocode_7_da1_c2"]  # divides c and tan φ (and the parameters of the other models)
    rough, power = _barton_bandis(), _power()
    without_cohesion = _power(parameters=(0.7, 0.75, 0.0, 0.0), waviness=3.0)  # with c or d, ~2.5 s before
    base = _barton_bandis("p2", (10.0, 100000.0, 30.0), waviness=2.0)
    return [
        ("Barton-Bandis", _joints(rough), TopplingOptions()),
        ("Barton-Bandis without the limit", _joints(rough), TopplingOptions(barton_bandis_limit=False)),
        ("Barton-Bandis with a standard", _joints(rough), TopplingOptions(standard=eurocode)),
        ("Barton-Bandis on another base", _joints(rough, base), TopplingOptions()),
        ("power curve", _joints(without_cohesion), TopplingOptions()),
        ("power curve with a standard", _joints(without_cohesion), TopplingOptions(standard=eurocode)),
        ("Barton-Bandis, flexure", _joints(rough), FLEXURE),
        ("power curve, flexure", _joints(power), FLEXURE),
    ]


def test_the_toppling_gives_the_factor_of_safety_and_the_blocks_of_before():
    for name, joints, options in _cases():
        found = toppling_results(LOW, joints, options)
        expected = _before(lambda: toppling_results(LOW, joints, options))
        assert expected["orientations"], name  # a group that topples: there is something to compare
        _same(found, expected, name)


# ------------------------------------------------------------ the probabilistic analysis (RF-3)


def _probabilistic(samples):
    """The low c7 slope with Barton-Bandis, its JCS and JRC random (normal), the seed fixed."""

    joint = replace(_barton_bandis(), distributions={"jcs": Distribution("normal", 10000.0, 20000.0, 20000.0),
                                                     "jrc": Distribution("normal", 3.0, 6.0, 6.0)})
    project = default_project("metric_kpa").with_section("slope", LOW).with_section("joints", _joints(joint))
    settings = project.section("settings")
    return project.with_section("settings", replace(settings, probabilistic=True, samples=samples))


def test_the_probabilistic_toppling_gives_the_samples_and_the_factors_of_before():
    project = _probabilistic(10)
    found = run(project, "toppling", count=1)
    expected = _before(lambda: run(project, "toppling", count=1))
    assert [v["key"] for v in found["probabilistic"]["variables"]] == ["property.p1.jrc", "property.p1.jcs"]
    assert len(expected["orientations"]) == 10
    _same(found["probabilistic"]["values"], expected["probabilistic"]["values"], "values", 0.0)
    _same(found["orientations"], expected["orientations"], "orientations")
    _same(found["probabilistic"]["summary"], expected["probabilistic"]["summary"], "summary")


def test_the_module_keeps_its_strength_after_the_tests():
    """Rule 5: ``_before`` puts back the strength of the module, also when what it runs fails."""

    kept = analysis._Strength
    try:
        _before(lambda: 1 / 0)
    except ZeroDivisionError:
        pass
    assert analysis._Strength is kept and kept is not _BatchStrength
