# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 007, «Validación numérica»: the water of the slope against external references (rule 1).

Each test says its source and its tolerance, fixed by the digits the source prints; the outputs of the batch
calculation of the program of reference, with 15 digits, at 1e-9 relative. The programs of reference and their
files are not named (rule 9): «the verification manual of slopes», «of planar sliding» and «of toppling» are those
of the programs of reference, in `../Referencias/Ejemplos/`, whose installed models give the geometry, written here
in numbers. A load or a seismic force that a case needs (specs 008) is added to the active forces in the test, as
spec 006 added the force on the toe of Goodman and Bray. The factor of safety is homogeneous in the units: a case
given in tonnes or MN is computed in those units. Not to be changed to make a change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.water.model import (
    CUSTOM_PRESSURE,
    ELEVATION,
    WATER_SURFACE,
    CrackWater,
    Groundwater,
    Ponded,
    Water,
)
from ogr_suprablock.core.water.pressure import pressure_at
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

import test_planar_validation as planar_cases
import test_wedge_validation as wedge_cases
from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

#: tutorial 3 of the program of reference: the slope and joints of its tutorial 1, the phreatic surface at −5 m
#: (two points, (−10, −5) and (15, −5)) and the ponded water at −10 m, both 9.81 kN/m³, Hu 1
TUTORIAL_3_WATER = Water(Ponded(True, -10.0, 9.81), Groundwater(WATER_SURFACE, -5.0, 9.81, 1.0), CrackWater(True, 0.0),
                         ((-10.0, -5.0), (15.0, -5.0)))

#: the batch results of tutorial 3 (tutorial 7), the wedges by their joints: FS, driving and resisting force, the
#: normal force, normal stress and shear strength of joints 1 and 2, and the required support pressure
TUTORIAL_3_WEDGES = {
    (1, 3): (0.400800187757788, 3742.91356916195, 1500.16046128128, (575.412990439634, 1567.03818213256),
             (4.41492653240349, 23.517510185257), (3.09136483863098, 16.4671379116406), 23.0941257849184),
    (1, 4): (0.608162311450959, 7731.42527309832, 4701.96146489783, (0.0, 6715.09689387208),
             (0.0, 23.0636079727208), (0.0, 16.1493121608127), 12.1662693363565),
    (3, 4): (0.609270788922774, 8082.20368942448, 4924.25061809021, (0.0, 7032.55870492416),
             (0.0, 21.4775288219011), (0.0, 15.0387275832114), 13.3476015669619),
}
#: and its planar block (joint 4)
TUTORIAL_3_PLANAR = {"fs": 0.433547813691274, "normal_force": 44224.8065080713, "normal_stress": 38.389144921281,
                     "shear_strength": 26.880368659306, "driving_force": 71425.9002465375,
                     "resisting_force": 30966.5428928174, "required_pressure": 49.9265773897223}


def _close(value, expected, relative=1e-9, absolute=1e-9):
    assert abs(value - expected) <= max(relative * abs(expected), absolute), (value, expected)


def _tutorial_3_project(water=TUTORIAL_3_WATER):
    project = default_project("metric_kpa")
    for key, value in (("slope", TUTORIAL_1), ("joints", TUTORIAL_1_JOINTS), ("water", water)):
        project = project.with_section(key, value)
    return project


def test_tutorial_3_its_three_wedges_and_its_planar_block_to_15_digits():
    """The water of tutorial 3 through the host of the calculation: the three wedges and the planar block of its
    batch results, every column at 1e-9 relative (decision 8: the water is an active force)."""

    results = compute(_tutorial_3_project())
    wedges = {tuple(w["joints"]): w for w in results["wedge"].data["wedges"]}
    assert set(wedges) == set(TUTORIAL_3_WEDGES)
    for joints, (fs, driving, resisting, normal, stress, strength, pressure) in TUTORIAL_3_WEDGES.items():
        wedge = wedges[joints]
        for value, expected in ((wedge["fs"], fs), (wedge["driving_force"], driving),
                                (wedge["resisting_force"], resisting), (wedge["required_pressure"], pressure)):
            _close(value, expected)
        for face, n, s, t in zip(wedge["faces"], normal, stress, strength):
            _close(face["normal_force"], n)
            _close(face["normal_stress"], s)
            _close(face["shear_strength"], t)
    data = results["planar"].data
    [planar] = data["blocks"]
    for key, expected in TUTORIAL_3_PLANAR.items():
        _close(planar[key], expected)
    _close(planar["sliding"]["trend"], 53.184589399673)
    _close(planar["sliding"]["plunge"], 44.9938767216816)
    assert data["water"]["groundwater"]["method"] == "water_surface" and data["water"]["problems"] == []


def test_tutorial_3_by_elevation_and_with_the_surface_at_the_elevation():
    """The help of tutorial 3: by elevation at −5 m, the wedge of joints 1 and 3 goes from 1.096 dry to 0.237 and the
    planar block to 0.335; the phreatic surface at the same level gives the same (three decimals)."""

    dry = wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS)["wedges"][0]
    assert dry["joints"] == [1, 3] and abs(dry["fs"] - 1.096) < 5e-4
    by_elevation = Water(groundwater=Groundwater(ELEVATION, -5.0))
    by_surface = Water(groundwater=Groundwater(WATER_SURFACE), phreatic_surface=((-10.0, -5.0), (15.0, -5.0)))
    for water in (by_elevation, by_surface):
        wedge = wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS, WedgeOptions(water=water))["wedges"][0]
        planar = planar_results(TUTORIAL_1, TUTORIAL_1_JOINTS, PlanarOptions(water=water))["blocks"][0]
        assert abs(wedge["fs"] - 0.237) < 5e-4 and abs(planar["fs"] - 0.335) < 5e-4, (wedge["fs"], planar["fs"])
    one = wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS, WedgeOptions(water=by_elevation))
    other = wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS, WedgeOptions(water=by_surface))
    for a, b in zip(one["wedges"], other["wedges"]):
        _close(a["fs"], b["fs"], 1e-12)


def test_the_ponded_water_of_tutorial_3_stabilises_its_wedge_and_its_planar_block():
    """The help of tutorial 3: «the ponded water is acting as a stabilizing force on the blocks» (0.237 → 0.401,
    0.335 → 0.434): it is said favourable (B11, RF-26)."""

    results = compute(_tutorial_3_project())
    wedge = next(w for w in results["wedge"].data["wedges"] if w["joints"] == [1, 3])
    planar = results["planar"].data["blocks"][0]
    assert "ponded_water" in wedge["favourable"] and "ponded_water" in planar["favourable"]
    without = compute(_tutorial_3_project(replace(TUTORIAL_3_WATER, ponded=Ponded(False, -10.0, 9.81))))
    assert next(w for w in without["wedge"].data["wedges"] if w["joints"] == [1, 3])["fs"] < wedge["fs"]
    assert "ponded_water" not in without["planar"].data["blocks"][0]["favourable"]


# ------------------------------------------------------------ the wedges with a mean pressure per joint

def _custom(joints, *pressures):
    """The joints with the custom pressure (kPa or MPa, as the case) of each property, in order."""

    properties = tuple(replace(p, water_pressure=v) for p, v in zip(joints.properties, pressures))
    return replace(joints, properties=properties)


CUSTOM = Water(groundwater=Groundwater(CUSTOM_PRESSURE))


def _direction(trend, plunge):
    t, p = math.radians(trend), math.radians(plunge)
    return np.array([math.sin(t) * math.cos(p), math.cos(t) * math.cos(p), -math.sin(p)])


def test_the_wedges_of_priest_with_a_mean_water_pressure():
    """Priest (1993), problems 6 and 7 of the verification manual of slopes (the geometry is spec 004's). Problem 7:
    c/φ 15 kPa/32° and 5 kPa/40°, γ 25 kN/m³, 25 and 15 kPa: FS 0.849, sliding on joint 2, N2 0.79 MN, driving
    1.12 MN and resisting 0.95 MN. Problem 6: 10 kPa/40° and 20 kPa/35°, γ 26, 5 and 15 kPa, and the pylon, 180 kN
    along 168/70 (added to the active forces in the test: spec 008): FS 1.497 sliding on both, N1 0.41 and N2 0.25
    MN, driving 0.89 and resisting 1.34 MN (the printed decimals)."""

    slope = wedge_cases._slope((65.0, 134.0), (11.0, 122.0), 6.8471, unit_weight=25.0)
    joints = _custom(wedge_cases._joints((74.0, 65.0), (41.0, 186.0), ((15.0, 32.0), (5.0, 40.0))), 25.0, 15.0)
    [wedge] = wedge_results(slope, joints, WedgeOptions(water=CUSTOM))["wedges"]
    assert abs(wedge["fs"] - 0.849) < 5e-4 and wedge["mode"] == "sliding_one"
    assert abs(wedge["faces"][1]["normal_force"] / 1000.0 - 0.79) < 5e-3
    assert abs(wedge["driving_force"] / 1000.0 - 1.12) < 5e-3 and abs(wedge["resisting_force"] / 1000.0 - 0.95) < 5e-3
    assert abs(wedge["faces"][0]["water_pressure"] - 25.0) < 1e-9

    slope = wedge_cases._slope((60.0, 230.0), (5.0, 225.0), 6.7978, unit_weight=26.0)
    joints = _custom(wedge_cases._joints((47.0, 203.0), (52.0, 287.0), ((10.0, 40.0), (20.0, 35.0))), 5.0, 15.0)

    def pylon(shapes, result, rows):
        return np.tile(180.0 * _direction(168.0, 70.0), (len(rows), 1))

    [wedge] = wedge_results(slope, joints, WedgeOptions(water=CUSTOM, active=pylon))["wedges"]
    assert abs(wedge["fs"] - 1.497) < 5e-4 and wedge["mode"] == "sliding_two"
    normal = [f["normal_force"] / 1000.0 for f in wedge["faces"]]
    assert abs(normal[0] - 0.41) < 5e-3 and abs(normal[1] - 0.25) < 5e-3
    assert abs(wedge["driving_force"] / 1000.0 - 0.89) < 5e-3 and abs(wedge["resisting_force"] / 1000.0 - 1.34) < 5e-3


def test_the_wedge_of_mount_mayuyama_with_a_mean_water_pressure():
    """Problem 5 of the verification manual of slopes, case 2: slope 35/91 of 300 m, horizontal upper face, joints
    41/30 and 41/150 (φ 35°), γ 0.025 MN/m³ (the weight 98 870.95 MN it prints), 0.406 MPa on both joints: FS 0.961."""

    slope = wedge_cases._slope((35.0, 91.0), (0.0, 91.0), 300.0, unit_weight=0.025)
    joints = _custom(wedge_cases._joints((41.0, 30.0), (41.0, 150.0)), 0.406, 0.406)
    [wedge] = wedge_results(slope, joints, WedgeOptions(water=CUSTOM))["wedges"]
    assert abs(wedge["weight"] - 98870.95) < 5e-3
    assert abs(wedge["fs"] - 0.961) < 5e-4, wedge["fs"]


# ------------------------------------------------------------ the planar blocks with water


def _seismic(unit_weight, k, facing=(0.0, -1.0, 0.0)):
    """The pseudo-static force k · W, horizontal towards where the slope faces (spec 008), for the test."""

    def force(shapes, result, rows):
        return k * unit_weight * np.asarray(result.volume)[rows][:, None] * np.asarray(facing)[None, :]

    return force


def _planar_fs(slope, joints, water, active=None):
    data = planar_results(slope, joints, PlanarOptions(water=water, active=active))
    [block] = data["blocks"]
    return block["fs"]


def _crack_depth(slope, joints, dip):
    """The depth of the crack of the block, m: its length in the section (the area per metre) by the sine of its dip."""

    [block] = planar_results(slope, joints)["blocks"]
    return block["areas"]["tension_crack"] * math.sin(math.radians(dip))


def _hoek_and_bray(slope, joints, dip, depth_of_water, unit_weight_of_water):
    """The distributions of Hoek and Bray (1981), largest at the base of the crack and nil at the toe, as mean pressures
    (decision 5): γw zw / 2 on the plane and γw zw² / (2 z) on the crack; the planar failure takes no moment, so the
    mean gives its forces."""

    z = _crack_depth(slope, joints, dip)
    zw = depth_of_water(z)
    return (_custom(joints, unit_weight_of_water * zw / 2.0),
            Water(groundwater=Groundwater(CUSTOM_PRESSURE),
                  tension_crack=CrackWater(True, unit_weight_of_water * zw * zw / (2.0 * z))))


def test_sau_mau_ping_with_water_and_seismic_loading():
    """Hoek (2007), «A slope stability problem in Hong Kong», problem 1 of the verification manual of planar sliding
    (MN, MPa): H 60 m, slope 50°, plane 35°, c 0.1 MPa, φ 35°, γ 0.027 and γw 0.01 MN/m³, k 0.08. Without a crack,
    the water at mid-height of the plane (a phreatic surface from the toe to the vertical of the mid-point of the plane
    at the crest's level): FS 0.8184254 (±5e-7). With the crack 15.3357 m behind the crest and 90 % of water: FS
    1.0654738 (±5e-6: the data of the manual are rounded; decision 12)."""

    joints = planar_cases._joints(35.0, parameters=(0.1, 35.0, 0.0))
    slope = planar_cases._slope(50.0, 60.0, unit_weight=0.027)
    toe = -60.0 / math.tan(math.radians(50.0))
    middle = toe + 30.0 / math.tan(math.radians(35.0))
    water = Water(groundwater=Groundwater(WATER_SURFACE, 0.0, 0.01, 1.0), phreatic_surface=((toe, -60.0), (middle, 0.0)))
    assert abs(_planar_fs(slope, joints, water, _seismic(0.027, 0.08)) - 0.8184254) < 5e-7
    slope = planar_cases._slope(50.0, 60.0, unit_weight=0.027, crack=(90.0, 180.0, 15.3357))
    joints, water = _hoek_and_bray(slope, joints, 90.0, lambda z: 0.9 * z, 0.01)
    assert abs(_planar_fs(slope, joints, water, _seismic(0.027, 0.08)) - 1.0654738) < 5e-6


def test_the_slope_of_priest_with_a_quarter_of_the_crack_full():
    """Priest (1993), problem 6 of the verification manual of planar sliding (t, m): slope 60° of 30 m, plane 30°, the
    vertical crack 8.66 m behind the crest (15 m deep), 25 % full: a phreatic surface from the toe to 3.75 m over the
    base of the crack; c 2 t/m², φ 30°, γ 2.5, γw 0.981 t/m³: FS 1.04898 (±5e-6)."""

    slope = planar_cases._slope(60.0, 30.0, unit_weight=2.5, crack=(90.0, 180.0, 8.66))
    joints = planar_cases._joints(30.0, parameters=(2.0, 30.0, 0.0))
    toe = -30.0 / math.tan(math.radians(60.0))
    water = Water(groundwater=Groundwater(WATER_SURFACE, 0.0, 0.981, 1.0), phreatic_surface=((toe, -30.0), (8.66, -11.25)))
    assert abs(_planar_fs(slope, joints, water) - 1.04898) < 5e-6


#: Sharma, Raghuvanshi and Anbalagan (1995), problem 2 of the verification manual of planar sliding: for each crack
#: angle, by bench angle (0, 10, 15, 20, 25, 30°), the percent of the crack full and the FS
SHARMA_1995 = {
    70.0: ((74, 62, 58, 53, 49, 46), (1.57049, 1.56472, 1.55308, 1.55761, 1.55549, 1.54370)),
    80.0: ((87, 73, 68, 63, 58, 54), (1.58310, 1.57812, 1.56995, 1.56679, 1.56812, 1.56231)),
    90.0: ((100, 84, 77, 71, 66, 61), (1.58612, 1.58148, 1.58373, 1.58382, 1.57957, 1.57849)),
}


def test_the_18_slopes_of_sharma_raghuvanshi_and_anbalagan():
    """The geometry of spec 005 (the crack 15.33576 m behind the crest), c 12 t/m², φ 45°, γ 2.6 and γw 1 t/m³, the
    crack full to the percent of the table of the manual (14 m of water, rounded to the unit): the 18 FS (±5e-6)."""

    joints = planar_cases._joints(35.0, parameters=(12.0, 45.0, 0.0))
    for crack, (percents, factors) in SHARMA_1995.items():
        for bench, percent, expected in zip(planar_cases.BENCH_ANGLES, percents, factors):
            slope = planar_cases._slope(50.0, 60.0, upper=bench, unit_weight=2.6, crack=(crack, 180.0, 15.33576))
            wet, water = _hoek_and_bray(slope, joints, crack, lambda z, p=percent: p / 100.0 * z, 1.0)
            assert abs(_planar_fs(slope, wet, water) - expected) < 5e-6, (crack, bench)


#: Froldi (1996), problem 3 of the verification manual of planar sliding: z/H, the distance of the crack from the
#: crest (m) and the FS for c = 1, 0.8, 0.6, 0.4, 0.2 and 0 t/m²
FROLDI_1996 = (
    (0.05, 0.99277, (2.88437, 2.46605, 2.04773, 1.62941, 1.21109, 0.792763)),
    (0.1, 0.92136, (2.75449, 2.35571, 1.95693, 1.55815, 1.15937, 0.760587)),
    (0.15, 0.84996, (2.63054, 2.24995, 1.86936, 1.48878, 1.10819, 0.727601)),
    (0.2, 0.77855, (2.51112, 2.14757, 1.78402, 1.42046, 1.05691, 0.693355)),
    (0.25, 0.70714, (2.39489, 2.04738, 1.69988, 1.35237, 1.00486, 0.657346)),
    (0.3, 0.63573, (2.28048, 1.94818, 1.61588, 1.28358, 0.951284, 0.618984)),
    (0.35, 0.56433, (2.16646, 1.84868, 1.5309, 1.21312, 0.895342, 0.577563)),
    (0.4, 0.49292, (2.05122, 1.74741, 1.44361, 1.13981, 0.83601, 0.532208)),
    (0.45, 0.42151, (1.93292, 1.64269, 1.35247, 1.06225, 0.772028, 0.481805)),
    (0.5, 0.35010, (1.8093, 1.53242, 1.25554, 0.97866, 0.701779, 0.424898)),
    (0.55, 0.27870, (1.6775, 1.41391, 1.15031, 0.886717, 0.623121, 0.359526)),
    (0.6, 0.20729, (1.53368, 1.28354, 1.03339, 0.783252, 0.533111, 0.28297)),
    (0.65, 0.13588, (1.37245, 1.13623, 0.900003, 0.663777, 0.427551, 0.191326)),
    (0.7, 0.06447, (1.18595, 0.964518, 0.743079, 0.521641, 0.300202, 0.078763)),
)


def test_the_84_factors_of_froldi():
    """H 1 m, slope 70°, plane 35°, the vertical crack full (100 %), γ 2.6 and γw 1 t/m³, φ 30°: the 84 FS of the table
    (±2e-5: its distances are given to five decimals)."""

    worst = 0.0
    for depth, distance, factors in FROLDI_1996:
        slope = planar_cases._slope(70.0, 1.0, unit_weight=2.6, crack=(90.0, 180.0, distance))
        for cohesion, expected in zip((1.0, 0.8, 0.6, 0.4, 0.2, 0.0), factors):
            joints = planar_cases._joints(35.0, parameters=(cohesion, 30.0, 0.0))
            wet, water = _hoek_and_bray(slope, joints, 90.0, lambda z: z, 1.0)
            worst = max(worst, abs(_planar_fs(slope, wet, water) - expected))
    assert worst < 2e-5, worst


#: Sharma, Raghuvanshi and Sahai (1993), the Lakhwar slope, problem 4: FS without seismic loading for H = 20 … 160 m,
#: with the crack full and half full
LAKHWAR = ((4.64392, 2.49203, 1.77473, 1.41608, 1.20089, 1.05743, 0.954959, 0.878106),
           (4.88666, 2.68763, 1.95463, 1.58812, 1.36822, 1.22162, 1.1169, 1.03836))


def test_the_lakhwar_slope_with_its_crack_full_and_half_full():
    """The geometry of spec 005 (slope 58°, plane 53°, the crack of 134° at the crest), c 10 t/m², φ 40°, γ 2.75 and
    γw 1 t/m³: the 16 FS (±5e-6)."""

    joints = planar_cases._joints(53.0, parameters=(10.0, 40.0, 0.0))
    for fill, factors in zip((1.0, 0.5), LAKHWAR):
        for height, expected in zip(range(20, 161, 20), factors):
            slope = planar_cases._slope(58.0, float(height), unit_weight=2.75, crack=(46.0, 0.0, 0.0))
            wet, water = _hoek_and_bray(slope, joints, 46.0, lambda z, f=fill: f * z, 1.0)
            assert abs(_planar_fs(slope, wet, water) - expected) < 5e-6, (fill, height)


def test_the_contours_of_tutorial_3_reach_15_m_of_water_at_the_toe():
    """Capture 181 of the analysis of the interface of the program of reference: the water contours of tutorial 3 go
    from 0 to 147.15 kPa, 15 m of water under the surface at −5 m, at the toe (RF-24)."""

    geometry = slope_geometry(TUTORIAL_1)
    got = pressure_at(TUTORIAL_3_WATER, TUTORIAL_1, geometry, np.array([geometry.toe, TUTORIAL_1.origin]))
    assert np.allclose(got["groundwater"], [147.15, 0.0]) and np.allclose(got["ponded"], [98.1, 0.0])
