# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 004, «Validación numérica»: the wedges of the slope against external references (rule 1).

Each test says its source and its tolerance, fixed by the digits the source prints. The programs of
reference are not named (rule 9). The factor of safety is homogeneous in the unit of force: a case
given in tonnes or MN is computed in that unit. Not to be changed to make a change pass (AGENTS.md,
«No hagas»). The default project and tutorial 1 are in ``test_wedge_analysis``.
"""

from __future__ import annotations

from dataclasses import replace

from ogr_suprablock.core.joints.model import Family, JointProperty, Joints, Orientation, default_parameters
from ogr_suprablock.core.slope.model import Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.wedge.analysis import wedge_results


def _slope(face, upper, height, length=None, bench=None, unit_weight=26.0):
    return Slope(face=SlopeFace(face[0], face[1], height, False, length is None, length or 25.0),
                 upper_face=UpperFace(upper[0], upper[1], bench is None, bench or 7.5),
                 material=Material(unit_weight))


def _joints(first, second, strength=((0.0, 35.0), (0.0, 35.0))):
    """Two joints, each with its Mohr-Coulomb property (c, φ)."""

    properties = []
    for index, (cohesion, friction) in enumerate(strength, start=1):
        parameters = {**default_parameters(), "mohr_coulomb": (cohesion, friction, 0.0)}
        properties.append(JointProperty(f"p{index}", f"P{index}", "#e69f00", parameters=parameters))
    family = Family("f1", "Set", "#e69f00", base_property="p1",
                    orientations=(Orientation(*first, "p1"), Orientation(*second, "p2")))
    return Joints(tuple(properties), (family,))


def _wedge(slope, joints):
    data = wedge_results(slope, joints)
    assert len(data["wedges"]) == 1, data["skipped"]
    return data["wedges"][0]


def test_the_classic_example_of_hoek_and_bray():
    """Hoek and Bray (1981) as ORWA computes it (`../Referencias/Bibliografia/Otros_programas/ORWA/`):
    J1 45/105 (c = 2 t/m², φ = 20°), J2 70/235 (c = 5 t/m², φ = 30°), upper face 12/195, slope face
    65/185, H = 33 m, γ = 2.6 t/m³: V 8262.8 m³ (±0.05), slides along the intersection with FS 1.751
    (±0.0005), in tonnes."""

    wedge = _wedge(_slope((65.0, 185.0), (12.0, 195.0), 33.0, unit_weight=2.6),
                   _joints((45.0, 105.0), (70.0, 235.0), ((2.0, 20.0), (5.0, 30.0))))
    assert abs(wedge["volume"] - 8262.8) < 0.05 and wedge["mode"] == "sliding_two"
    assert abs(wedge["fs"] - 1.751) < 0.0005, wedge["fs"]
    assert wedge["favourable"] == ["cohesion"]


def test_the_default_wedge_of_the_wedge_program():
    """The default model of the program of reference for wedges (its tutorial of support): slope 65/185
    of 33 m, upper face 12/185, joints 45/125 and 70/225 (c = 0, φ = 35°), γ = 0.026 MN/m³, lengths
    automatic: weight 80.258 MN (±0.0005) and FS 0.9886 (±0.00005)."""

    wedge = _wedge(_slope((65.0, 185.0), (12.0, 185.0), 33.0, unit_weight=0.026), _joints((45.0, 125.0), (70.0, 225.0)))
    assert abs(wedge["weight"] - 80.258) < 0.0005 and abs(wedge["fs"] - 0.9886) < 0.00005


def test_the_wedges_of_priest():
    """Verification manual of the wedge program, problems 6 and 7 (Priest 1993), the geometry: volume
    and the areas of joint 1, joint 2, the slope face and the upper face, printed to 3 decimals
    (±0.0005). Problem 6: slope 60/230, upper face 5/225, H 6.7978 m, J1 47/203, J2 52/287: 45.201 m³;
    41.147, 20.428, 38.955, 21.242 m². Problem 7: slope 65/134, upper face 11/122, H 6.8471 m, J1 74/65,
    J2 41/186: 81.741 m³; 34.393, 56.613, 30.012, 40.263 m². (Their factors of safety, with water and a
    load, are of specs 007 and 008.)"""

    for face, upper, height, j1, j2, volume, areas in (
            ((60.0, 230.0), (5.0, 225.0), 6.7978, (47.0, 203.0), (52.0, 287.0), 45.201,
             (41.147, 20.428, 38.955, 21.242)),
            ((65.0, 134.0), (11.0, 122.0), 6.8471, (74.0, 65.0), (41.0, 186.0), 81.741,
             (34.393, 56.613, 30.012, 40.263))):
        wedge = _wedge(_slope(face, upper, height), _joints(j1, j2))
        assert abs(wedge["volume"] - volume) < 0.0005, wedge["volume"]
        got = [wedge["areas"][r] for r in ("joint_1", "joint_2", "face", "upper_face")]
        assert all(abs(a - b) < 0.0005 for a, b in zip(got, areas)), got


def test_the_symmetric_wedges_of_kovari_and_fritz():
    """Verification manual of the slope program, problem 1 (Kovari and Fritz 1976): slope 70/180 of
    15 m, length 25 m, horizontal upper face, symmetric joints (dip, 141) and (dip, 219) with φ: the plunge
    of the line of intersection (3 decimals, ±0.0005°) and FS ≈ 1 (±0.01, read from a figure)."""

    for dip, friction, plunge in ((42.7, 33.0, 35.645), (45.0, 35.0, 37.852), (47.5, 37.0, 40.301)):
        wedge = _wedge(_slope((70.0, 180.0), (0.0, 180.0), 15.0, length=25.0),
                       _joints((dip, 141.0), (dip, 219.0), ((0.0, friction), (0.0, friction))))
        assert abs(wedge["intersection"]["plunge"] - plunge) < 0.0005 and abs(wedge["intersection"]["trend"] - 180.0) < 1e-9
        assert abs(wedge["fs"] - 1.0) < 0.01, wedge["fs"]


def test_the_static_wedges_of_kumsar_aydan_and_ulusay():
    """Verification manual of the slope program, problems 2–4 (Kumsar, Aydan and Ulusay 2000), static,
    with the slope of each model (4 decimals of the wedge program, ±0.00005): T30, slope 70/180 of 15 m,
    length 25 m and bench 7.5 m, joints 50/119 and 50/241, φ = 35°, FS 1.6325; Ankara castle, slope 70/160
    of 15 m, joints 45/195 and 70/105, φ = 30°, FS 0.7123; Dinar, slope 75/337.5 of 15 m, length 25 m,
    bench 7.5 m, joints 75/248 and 75/33.5, φ = 40.8°, FS 2.0203."""

    for slope, joints, friction, fs in (
            (_slope((70.0, 180.0), (0.0, 180.0), 15.0, 25.0, 7.5), ((50.0, 119.0), (50.0, 241.0)), 35.0, 1.6325),
            (_slope((70.0, 160.0), (0.0, 160.0), 15.0), ((45.0, 195.0), (70.0, 105.0)), 30.0, 0.7123),
            (_slope((75.0, 337.5), (0.0, 337.5), 15.0, 25.0, 7.5), ((75.0, 248.0), (75.0, 33.5)), 40.8, 2.0203)):
        wedge = _wedge(slope, _joints(*joints, ((0.0, friction), (0.0, friction))))
        assert abs(wedge["fs"] - fs) < 0.00005, (joints, wedge["fs"])


def test_the_default_project_with_the_unit_weight_of_the_reference_in_mn():
    """The weight is the unit weight times the volume: the default project in MN/m³ (0.026) gives
    6.38571 MN (the 6385.71 kN of the reference, ±5e-6)."""

    from ogr_suprablock.core.joints.model import default_joints

    slope = replace(Slope(), material=Material(0.026))
    assert abs(wedge_results(slope, default_joints())["wedges"][0]["weight"] - 6.38571) < 5e-6
