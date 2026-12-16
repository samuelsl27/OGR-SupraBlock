# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 005, «Validación numérica»: the planar blocks of the slope against external references (rule 1).

Each test says its source and its tolerance, fixed by the digits the source prints. The programs of
reference are not named (rule 9): «the verification manual of planar sliding» and «that of slopes» are
those of the programs of reference, in `../Referencias/Ejemplos/`. The factor of safety is homogeneous in
the units: a case given in tonnes and metres, in MN and MPa or in tonnes and feet is computed in those
units. These are dry cases per metre: a slope length of 1 m given (decision 3; since review R01-25, RF-2, the
automatic length is 25 m, so a case per metre gives 1 m, as the examples of the program of reference do); those with water,
seismic or support are of specs 007 to 009. Not to be changed to make a change pass (AGENTS.md, «No
hagas»). The default project and tutorials 1 and 5 are in ``test_planar_analysis`` and
``test_planar_geometry``; the block stable without limit in ``test_planar_analysis``.
"""

from __future__ import annotations

import math

import numpy as np

from ogr_suprablock.core.joints.model import Family, JointProperty, Joints, Orientation, default_parameters
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.slope.model import Material, Slope, SlopeFace, TensionCrack, UpperFace


def _slope(face, height, plane_direction=180.0, upper=0.0, unit_weight=26.0, crack=None):
    """A slope facing ``plane_direction`` with its face of ``face`` degrees, ``height`` high, an upper face
    rising behind the crest at ``upper`` degrees, 1 m long (per metre), automatic bench width, and a crack (dip, dip
    direction, distance) or none."""

    tension = TensionCrack(True, crack[0], crack[1], crack[2]) if crack else TensionCrack()
    return Slope(face=SlopeFace(face, plane_direction, height, False, False, 1.0),
                 upper_face=UpperFace(upper, plane_direction, True, 7.5), tension_crack=tension,
                 material=Material(unit_weight))


def _joints(plane, model="mohr_coulomb", parameters=(0.0, 35.0, 0.0), waviness=0.0, direction=180.0):
    prop = JointProperty("p1", "P1", "#e69f00", model, {**default_parameters(), model: tuple(parameters)}, waviness)
    family = Family("f1", "Set", "#e69f00", base_property="p1", orientations=(Orientation(plane, direction, "p1"),))
    return Joints((prop,), (family,))


def _block(slope, joints, options=PlanarOptions()):
    data = planar_results(slope, joints, options)
    assert len(data["blocks"]) == 1, data["skipped"]
    assert data["slope_length"] == 1.0  # per metre (review R01-25)
    return data["blocks"][0]


def _hoek(cohesion, area, weight, plane, friction):
    """Hoek and Bray (1981, ch. 7), dry, no crack force: FS = (c A + W cos ψp tan φ) / (W sin ψp)."""

    psi, phi = math.radians(plane), math.radians(friction)
    return (cohesion * area + weight * math.cos(psi) * math.tan(phi)) / (weight * math.sin(psi))


def test_sau_mau_ping_dry():
    """Hoek (2007), *Practical Rock Engineering*, ch. 7, as the verification manual of planar sliding computes
    it (problem 1), in MN and MPa: H 60 m, slope 50°, plane 35°, γ 0.027 MN/m³, c 0.1 MPa, φ 35°. Per metre
    W 28.6278 MN and A 104.6068 m² without crack; W 24.8439 MN and A 80.1826 m² with the vertical crack
    15.3357 m behind the crest. Their FS dry by Hoek's formula with those printed values (±1e-4: the four
    decimals)."""

    joints = _joints(35.0, parameters=(0.1, 35.0, 0.0))
    for crack, weight, area in ((None, 28.6278, 104.6068), ((90.0, 180.0, 15.3357), 24.8439, 80.1826)):
        planar = _block(_slope(50.0, 60.0, unit_weight=0.027, crack=crack), joints)
        assert abs(planar["weight"] - weight) < 5e-5 and abs(planar["areas"]["joint"] - area) < 1e-4
        assert abs(planar["fs"] - _hoek(0.1, area, weight, 35.0, 35.0)) < 1e-4, planar["fs"]
        assert planar["favourable"] == ["cohesion"]


#: Sharma, Raghuvanshi and Anbalagan (1995), as the verification manual of planar sliding computes it
#: (problem 2): the weight per metre (t) for each bench angle and crack angle.
SHARMA_1995 = {
    70.0: (2267.76, 2268.91, 2265.85, 2259.95, 2250.62, 2236.97),
    80.0: (2341.05, 2373.24, 2388.45, 2403.29, 2417.85, 2432.20),
    90.0: (2392.38, 2446.29, 2474.30, 2503.66, 2534.95, 2568.90),
}
BENCH_ANGLES = (0.0, 10.0, 15.0, 20.0, 25.0, 30.0)


def test_the_weights_of_sharma_raghuvanshi_and_anbalagan():
    """H 60 m, slope 50°, plane 35°, γ 2.6 t/m³, the crack 15.33576 m behind the crest (horizontally:
    decision 4), dipping 70°, 80° or 90° towards the face, and the bench rising behind the crest at 0° to
    30°: the 18 weights to 0.01 t (±0.005 t)."""

    joints = _joints(35.0)
    for crack_angle, weights in SHARMA_1995.items():
        for bench, expected in zip(BENCH_ANGLES, weights):
            planar = _block(_slope(50.0, 60.0, upper=bench, unit_weight=2.6, crack=(crack_angle, 180.0, 15.33576)),
                            joints)
            assert planar["tension_crack"]
            assert abs(planar["weight"] - expected) < 0.005, (crack_angle, bench, planar["weight"])


#: Sharma, Raghuvanshi and Sahai (1993), the Lakhwar slope, as the verification manual of planar sliding
#: computes it (problem 4): FS dry and without seismic loading for H = 20, 40 … 160 m.
LAKHWAR = (5.06271, 2.84751, 2.10911, 1.73991, 1.51839, 1.37071, 1.26522, 1.18611)


def test_the_lakhwar_slope_dry():
    """Slope 58°, plane 53°, crack of 134° at the crest (46° dipping into the rock), c 10 t/m², φ 40°, γ 2.75
    t/m³: the 8 FS to 6 digits (±5e-6)."""

    joints = _joints(53.0, parameters=(10.0, 40.0, 0.0))
    for height, expected in zip(range(20, 161, 20), LAKHWAR):
        planar = _block(_slope(58.0, float(height), unit_weight=2.75, crack=(46.0, 0.0, 0.0)), joints)
        assert planar["tension_crack"] and abs(planar["angles"]["tension_crack"] - 134.0) < 1e-9
        assert abs(planar["fs"] - expected) < 5e-6, (height, planar["fs"])


def test_cedar_bluff():
    """Watts and West (1985), the verification manuals of planar sliding (problem 8) and of slopes (planar,
    problem 2), in tonnes and feet: slope 85°, H 95 ft, plane 45°, horizontal upper face, γ 0.18192 t/ft³;
    (c, φ) = (0, 20°), (1.1025 t/ft², 20°), (2.2051 t/ft², 35°): FS 0.364, 0.644, 1.260 (±0.0005)."""

    for cohesion, friction, expected in ((0.0, 20.0, 0.364), (1.1025, 20.0, 0.644), (2.2051, 35.0, 1.260)):
        planar = _block(_slope(85.0, 95.0, unit_weight=0.18192), _joints(45.0, parameters=(cohesion, friction, 0.0)))
        assert abs(planar["fs"] - expected) < 0.0005, (cohesion, planar["fs"])


#: Miller (1988), the 96 planar cases of the verification manuals of planar sliding (problem 5) and of
#: slopes (planar, problem 1): for each set (JRC, waviness) and strength, the FS at 35° and 50° for the
#: heights 30, 15, 6 and 3 m. Miller computed Barton-Bandis without the limit of 70° (four of JRC 11 reach 70.0° to
#: 77.7°): the project option of R01-04 unticked, as the source.
MILLER_OPTIONS = PlanarOptions(barton_bandis_limit=False)
MILLER = {
    (3.0, 3.0): {
        "power": ((1.269, 0.863), (1.414, 0.963), (1.634, 1.118), (1.828, 1.256)),
        "linear 2": ((1.268, 0.813), (1.343, 0.926), (1.567, 1.263), (1.942, 1.824)),
        "linear 3": ((1.204, 0.924), (1.441, 1.281), (2.154, 2.351), (3.343, 4.134)),
        "jrc": ((1.209, 0.741), (1.248, 0.765), (1.301, 0.798), (1.343, 0.824)),
    },
    (7.0, 11.0): {
        "power": ((1.471, 0.982), (1.616, 1.083), (1.837, 1.237), (2.031, 1.375)),
        "linear 2": ((1.471, 0.932), (1.546, 1.045), (1.770, 1.382), (2.144, 1.943)),
        "linear 3": ((1.406, 1.043), (1.644, 1.400), (2.357, 2.470), (3.545, 4.253)),
        "jrc": ((1.778, 1.158), (1.919, 1.253), (2.127, 1.395), (2.306, 1.519)),
    },
    (11.0, 20.0): {
        "power": ((1.714, 1.125), (1.858, 1.225), (2.079, 1.379), (2.273, 1.518)),
        "linear 2": ((1.713, 1.075), (1.788, 1.187), (2.012, 1.524), (2.387, 2.086)),
        "linear 3": ((1.649, 1.186), (1.886, 1.542), (2.599, 2.612), (3.788, 4.395)),
        "jrc": ((2.711, 1.948), (3.138, 2.307), (3.904, 3.003), (4.736, 3.848)),
    },
}


def _miller_joints(name, jrc, waviness, plane):
    """The strengths of the case in t/m²: the power curve τ = 0.017 + 1.340 σn^0.836, the lines 0.938 +
    0.783 σn and 2.978 + 0.624 σn (with the waviness of the set) and Barton-Bandis with JCS 10 000 t/m²,
    φr 32° and the JRC of the set (no waviness)."""

    if name == "power":
        return _joints(plane, "power_curve", (1.340, 0.836, 0.017, 0.0), waviness)
    if name == "linear 2":
        return _joints(plane, parameters=(0.938, math.degrees(math.atan(0.783)), 0.0), waviness=waviness)
    if name == "linear 3":
        return _joints(plane, parameters=(2.978, math.degrees(math.atan(0.624)), 0.0), waviness=waviness)
    return _joints(plane, "barton_bandis", (jrc, 10000.0, 32.0))


def test_the_96_cases_of_miller():
    """Slope 64°, upper face rising at 14°, no crack, γ 2.7 t/m³, heights 30/15/6/3 m, planes of 35° and 50°:
    the 96 FS through the planar analysis, ±0.001 (three decimals printed). The waviness adds σn tan i
    whatever the model (RF-8)."""

    got, expected = [], []
    for (jrc, waviness), table in MILLER.items():
        for name, rows in table.items():
            for height, pair in zip((30.0, 15.0, 6.0, 3.0), rows):
                for plane, fs in zip((35.0, 50.0), pair):
                    planar = _block(_slope(64.0, height, upper=14.0, unit_weight=2.7),
                                    _miller_joints(name, jrc, waviness, plane), MILLER_OPTIONS)
                    got.append(planar["fs"])
                    expected.append(fs)
    assert len(got) == 96
    assert np.abs(np.array(got) - np.array(expected)).max() < 1e-3


def test_the_first_case_of_miller_in_detail():
    """The same manuals, H 30 m, ψ 35°, JRC 3: W 1558.66 t/m, plane length 71.3487 m, σn 17.895 t/m², τ
    15.1448 t/m² (the length in section is the area of the plane per metre)."""

    planar = _block(_slope(64.0, 30.0, upper=14.0, unit_weight=2.7), _miller_joints("jrc", 3.0, 3.0, 35.0),
                    MILLER_OPTIONS)
    assert abs(planar["weight"] - 1558.66) < 5e-3 and abs(planar["areas"]["joint"] - 71.3487) < 5e-5
    assert abs(planar["normal_stress"] - 17.895) < 5e-4 and abs(planar["shear_strength"] - 15.1448) < 1e-4
