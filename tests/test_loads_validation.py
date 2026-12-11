# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 008, «Validación numérica»: the loads of the slope against external references (rule 1).

Each test says its source and its tolerance, fixed by the digits the source prints; the outputs of the batch
calculation of the program of reference, with 15 digits, at 1e-9 relative. The programs of reference and their files
are not named (rule 9): «the verification manual of slopes», «of planar sliding» and «of toppling» are those of the
programs of reference, in `../Referencias/Ejemplos/`, whose installed models give the geometry and the loads, written
here in numbers. Every load goes through the model of the loads (``core.loads``), not through the input ``active``.
The factor of safety is homogeneous in the units: a case given in tonnes or MN is computed in those units. Not to be
changed to make a change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

from dataclasses import replace

from ogr_suprablock.core.loads.model import (
    TREND_PLUNGE,
    UPPER_FACE,
    FacePressure,
    Loads,
    PointLoad,
    Seismic,
    SLOPE,
)
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results
from ogr_suprablock.core.water.model import CUSTOM_PRESSURE, WATER_SURFACE, Groundwater, Water
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

import test_planar_validation as planar_cases
import test_toppling_analysis as toppling_cases
import test_water_validation as water_cases
import test_wedge_validation as wedge_cases
from test_loads_toppling import ALONG_JOINTS, JOINTS_78, SLOPE_78
from test_toppling_analysis import prop, toppling_joints
from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

#: tutorial 4 of the program of reference: tutorial 1 with a seismic load of 0.1, horizontal in the direction of the
#: slope (its final model, computed in the batch of tutorial 7)
TUTORIAL_4 = Loads(seismic=Seismic(SLOPE, 0.1, 0.0))
#: its batch results: the wedges by their joints, the planar block and the toppling
TUTORIAL_4_WEDGES = {(1, 3): 0.921263628056504, (3, 4): 0.573689837401479, (1, 4): 0.57368983740148}
TUTORIAL_4_PLANAR, TUTORIAL_4_TOPPLING = 0.57368983740148, 0.701477790693149
#: the support of its section 5: a pressure of 30 kPa on the slope face, 225/15, active
TUTORIAL_4_PRESSURE = Loads(slope_face=FacePressure(True, 225.0, 15.0, 30.0))


def _close(value, expected, relative=1e-9):
    assert abs(value - expected) <= relative * abs(expected), (value, expected)


def _project(loads):
    project = default_project("metric_kpa")
    for key, value in (("slope", toppling_cases.TUTORIAL_1), ("joints", toppling_cases.TUTORIAL_1_JOINTS),
                       ("loads", loads)):
        project = project.with_section(key, value)
    return project


def _wedge(slope, joints, **options):
    data = wedge_results(slope, joints, WedgeOptions(**options))
    [wedge] = data["wedges"]
    return wedge


# ------------------------------------------------------------ tutorial 4


def test_tutorial_4_with_its_seismic_load_to_15_digits():
    """The batch results of tutorial 4 (seismic 0.1 in the direction of the slope; decision 3): the three wedges, the
    planar block (sliding 50.7297838101497/44.9929594232419) and the toppling, at 1e-9 relative."""

    results = compute(_project(TUTORIAL_4))
    wedges = {tuple(w["joints"]): w["fs"] for w in results["wedge"].data["wedges"]}
    assert set(wedges) == set(TUTORIAL_4_WEDGES)
    for joints, fs in TUTORIAL_4_WEDGES.items():
        _close(wedges[joints], fs)
    [planar] = results["planar"].data["blocks"]
    _close(planar["fs"], TUTORIAL_4_PLANAR)
    _close(planar["sliding"]["trend"], 50.7297838101497)
    _close(planar["sliding"]["plunge"], 44.9929594232419)
    _close(results["toppling"].data["min_fs"], TUTORIAL_4_TOPPLING)


def test_tutorial_4_with_a_pressure_of_30_kpa():
    """The help of tutorial 4, section 5: «The lowest Factor of Safety now increased to 2.146 for Wedge Analysis,
    1.064 for Planar Analysis and 1.264 for Toppling Analysis» (three decimals; decision 5 for the toppling)."""

    results = compute(_project(TUTORIAL_4_PRESSURE))
    for key, expected in (("wedge", 2.146), ("planar", 1.064), ("toppling", 1.264)):
        assert abs(results[key].data["min_fs"] - expected) < 5e-4, (key, results[key].data["min_fs"])


def test_tutorial_4_a_point_load_equals_the_pressure_on_the_face():
    """The help of tutorial 4, section 6: the wedge whose slope face has 236.59 m² takes 30 kPa as 7097.7 kN, and «an
    External Point Load of 7097.7 kN … will also give us a Factor of Safety of 2.146» (RF-12)."""

    point = Loads(point_loads=(PointLoad(225.0, 15.0, 7097.7),))
    by_pressure = {tuple(w["joints"]): w for w in wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS,
                                                                 WedgeOptions(loads=TUTORIAL_4_PRESSURE))["wedges"]}
    by_point = {tuple(w["joints"]): w for w in wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS,
                                                              WedgeOptions(loads=point))["wedges"]}
    wedge = by_pressure[(3, 4)]
    assert abs(wedge["areas"]["face"] - 236.59) < 5e-3
    assert abs(wedge["fs"] - 2.146) < 5e-4 and abs(by_point[(3, 4)]["fs"] - 2.146) < 5e-4


# ------------------------------------------------------------ the wedges with seismic loads


def test_the_symmetric_wedges_of_kumsar_with_the_seismic_load_that_brings_them_to_one():
    """Problem 2 of the verification manual of slopes (Kovari and Fritz 1976; Kumsar, Aydan and Ulusay 2000): slope
    70/180 of 15 m, 25 m long, bench 7.5 m, joints (dip, 119) and (dip, 241), φ 35°; the seismic coefficient of each
    sample, horizontal in the direction of the slope, brings the FS to 1 (±0.0005: k is given to four decimals)."""

    slope = wedge_cases._slope((70.0, 180.0), (0.0, 180.0), 15.0, 25.0, 7.5)
    for dip, k in ((46.4, 0.2709), (48.8, 0.2483), (50.0, 0.2365), (51.1, 0.2255)):
        wedge = _wedge(slope, wedge_cases._joints((dip, 119.0), (dip, 241.0)), loads=Loads(seismic=Seismic(SLOPE, k)))
        assert abs(wedge["fs"] - 1.0) < 5e-4, (dip, wedge["fs"])


def test_the_wedge_of_dinar_with_its_earthquake():
    """Problem 4 (Kumsar et al. 2000): slope 75/337.5 of 15 m, 25 m long, bench 7.5 m, joints 75/248 and 75/33.5,
    φ 40.8°; k = 0.3303 along 320.75/0 (decision 4): FS 0.987 (±0.0005)."""

    slope = wedge_cases._slope((75.0, 337.5), (0.0, 337.5), 15.0, 25.0, 7.5)
    joints = wedge_cases._joints((75.0, 248.0), (75.0, 33.5), ((0.0, 40.8), (0.0, 40.8)))
    loads = Loads(seismic=Seismic(TREND_PLUNGE, coefficient=0.3303, trend=320.75, plunge=0.0))
    assert abs(_wedge(slope, joints, loads=loads)["fs"] - 0.987) < 5e-4


def test_the_wedge_of_mount_mayuyama_with_its_earthquake_and_water():
    """Problem 5, cases 1, 3 and 4 (Kumsar et al. 2000): slope 35/91 of 300 m, joints 41/30 and 41/150, φ 35°, γ 0.025
    MN/m³; the seismic load along 90/23.49 (k 0.325, 0.05 and 0.02) with the mean water pressure of spec 007 (0, 0.3537
    and 0.3414 MPa): FS 1.078, 0.968 and 1.066 (±0.0005)."""

    slope = wedge_cases._slope((35.0, 91.0), (0.0, 91.0), 300.0, unit_weight=0.025)
    joints = wedge_cases._joints((41.0, 30.0), (41.0, 150.0))
    custom = Water(groundwater=Groundwater(CUSTOM_PRESSURE))
    for k, pressure, expected in ((0.325, 0.0, 1.078), (0.05, 0.3537, 0.968), (0.02, 0.3414, 1.066)):
        loads = Loads(seismic=Seismic(TREND_PLUNGE, coefficient=k, trend=90.0, plunge=23.49))
        wedge = _wedge(slope, water_cases._custom(joints, pressure, pressure), water=custom, loads=loads)
        assert abs(wedge["fs"] - expected) < 5e-4, (k, wedge["fs"])


def test_the_wedge_of_priest_with_its_pylon():
    """Problem 6 (Priest 1993): slope 60/230 of 6.7978 m, upper face 5/225, joints 47/203 (c 10 kPa, φ 40°, 5 kPa) and
    52/287 (20 kPa, 35°, 15 kPa), γ 26 kN/m³, the pylon of 180 kN along 168/70 on the upper face: FS 1.497
    (±0.0005), sliding on both joints."""

    slope = wedge_cases._slope((60.0, 230.0), (5.0, 225.0), 6.7978, unit_weight=26.0)
    joints = water_cases._custom(wedge_cases._joints((47.0, 203.0), (52.0, 287.0), ((10.0, 40.0), (20.0, 35.0))),
                                 5.0, 15.0)
    loads = Loads(point_loads=(PointLoad(168.0, 70.0, 180.0, UPPER_FACE),))
    wedge = _wedge(slope, joints, water=water_cases.CUSTOM, loads=loads)
    assert abs(wedge["fs"] - 1.497) < 5e-4 and wedge["mode"] == "sliding_two"


# ------------------------------------------------------------ the planar blocks with seismic loads


def _planar_fs(slope, joints, water=None, loads=None):
    [block] = planar_results(slope, joints, PlanarOptions(water=water, loads=loads))["blocks"]
    return block["fs"]


def test_sau_mau_ping_with_its_seismic_load():
    """Hoek (2007), problem 1 of the verification manual of planar sliding (MN, MPa), with the water of spec 007 and
    k = 0.08 horizontal: FS 0.8184254 (±5e-7) without crack and 1.0654738 (±5e-6) with the crack 90 % full."""

    import math

    joints = planar_cases._joints(35.0, parameters=(0.1, 35.0, 0.0))
    slope = planar_cases._slope(50.0, 60.0, unit_weight=0.027)
    toe = -60.0 / math.tan(math.radians(50.0))
    middle = toe + 30.0 / math.tan(math.radians(35.0))
    water = Water(groundwater=Groundwater(WATER_SURFACE, 0.0, 0.01, 1.0), phreatic_surface=((toe, -60.0), (middle, 0.0)))
    seismic = Loads(seismic=Seismic(SLOPE, 0.08))
    assert abs(_planar_fs(slope, joints, water, seismic) - 0.8184254) < 5e-7
    slope = planar_cases._slope(50.0, 60.0, unit_weight=0.027, crack=(90.0, 180.0, 15.3357))
    wet, water = water_cases._hoek_and_bray(slope, joints, 90.0, lambda z: 0.9 * z, 0.01)
    assert abs(_planar_fs(slope, wet, water, seismic) - 1.0654738) < 5e-6


#: Sharma, Raghuvanshi and Sahai (1993), the Lakhwar slope, problem 4: the FS with k = 0.15 for H = 20 … 160 m, with
#: the crack full, half full and dry
LAKHWAR_SEISMIC = ((4.07428, 2.1353, 1.48897, 1.1658, 0.971904, 0.842639, 0.750306, 0.681056),
                   (4.28132, 2.30415, 1.64509, 1.31556, 1.11784, 0.98603, 0.891879, 0.821266),
                   (4.43549, 2.44525, 1.78184, 1.45013, 1.25111, 1.11842, 1.02365, 0.95257))


def test_the_lakhwar_slope_with_its_seismic_load():
    """The geometry of spec 005 (slope 58°, plane 53°, the crack of 134° at the crest), c 10 t/m², φ 40°, γ 2.75 and
    γw 1 t/m³, k = 0.15 horizontal; the water of spec 007: the 24 FS (±5e-6)."""

    joints = planar_cases._joints(53.0, parameters=(10.0, 40.0, 0.0))
    seismic = Loads(seismic=Seismic(SLOPE, 0.15))
    for fill, factors in zip((1.0, 0.5, 0.0), LAKHWAR_SEISMIC):
        for height, expected in zip(range(20, 161, 20), factors):
            slope = planar_cases._slope(58.0, float(height), unit_weight=2.75, crack=(46.0, 0.0, 0.0))
            if fill:
                wet, water = water_cases._hoek_and_bray(slope, joints, 46.0, lambda z, f=fill: f * z, 1.0)
            else:
                wet, water = joints, None
            assert abs(_planar_fs(slope, wet, water, seismic) - expected) < 5e-6, (fill, height)


def test_the_slope_of_kliche_with_an_external_force_and_its_earthquake():
    """Kliche (1999), problem 7 of the verification manual of planar sliding (t, m): slope 50° of 30 m, plane 35°, the
    vertical crack 9 m behind the crest 51 % full (Hoek and Bray, spec 007), c 7 t/m², φ 30°, γ 2.79 and γw 0.981
    t/m³, an external force of 37 t/m at 90° (vertical, downwards) and k = 0.1: FS 1.22233 (±5e-6)."""

    slope = planar_cases._slope(50.0, 30.0, unit_weight=2.79, crack=(90.0, 180.0, 9.0))
    joints = planar_cases._joints(35.0, parameters=(7.0, 30.0, 0.0))
    wet, water = water_cases._hoek_and_bray(slope, joints, 90.0, lambda z: 0.51 * z, 0.981)
    loads = Loads(point_loads=(PointLoad(0.0, 90.0, 37.0, UPPER_FACE),), seismic=Seismic(SLOPE, 0.1))
    assert abs(_planar_fs(slope, wet, water, loads) - 1.22233) < 5e-6


# ------------------------------------------------------------ the toppling with loads


def _toppling_fs(loads, slope=SLOPE_78, joints=JOINTS_78):
    data = toppling_results(slope, joints, TopplingOptions(loads=loads))
    [orientation] = data["orientations"]
    return orientation["fs"], orientation


def test_the_toppling_with_point_loads_of_problem_7():
    """Problem 7 of the verification manual of slopes: the slope of problem 1 (H 92.5 m, face 56.6°, upper face 4°,
    base 36°, 100 m long, joints 60° every 10 m, φ 38.15°) with five point loads of 6000 kN horizontal into the slope
    at 90, 80.5, 71.5, 61.5 and 52.5 m below the crest: FS 1.04 (±0.005)."""

    loads = Loads(point_loads=tuple(PointLoad(180.0, 0.0, 6000.0, height_below_crest=h)
                                    for h in (90.0, 80.5, 71.5, 61.5, 52.5)))
    fs, orientation = _toppling_fs(loads)
    assert abs(fs - 1.04) < 5e-3 and orientation["ignored_point_loads"] == []


def test_the_toppling_with_pressures_and_their_equivalent_point_loads_of_problem_8():
    """Problem 8: 11 kPa on the slope face (8a) and its point loads, 11 000 kN at the tops of the blocks and two of
    5500 kN on the crest block (8b): FS 1.04; 90 kPa on the upper face (8c) and its point loads, 90 000 kN every 11 m
    behind the crest and 45 000 kN at it (8d): FS 1.01 (±0.005); all along the joints, 180/60."""

    face = Loads(slope_face=FacePressure(True, *ALONG_JOINTS, 11.0))
    face_points = Loads(point_loads=tuple(PointLoad(*ALONG_JOINTS, 11000.0, height_below_crest=h)
                                          for h in (13.13, 22.46, 31.8, 41.15, 50.5, 59.8, 69.15, 78.5, 87.8)) +
                        tuple(PointLoad(*ALONG_JOINTS, 5500.0, height_below_crest=h) for h in (0.5, 5.0)))
    upper = Loads(upper_face=FacePressure(True, *ALONG_JOINTS, 90.0))
    upper_points = Loads(point_loads=(PointLoad(*ALONG_JOINTS, 45000.0, UPPER_FACE),) +
                         tuple(PointLoad(*ALONG_JOINTS, 90000.0, UPPER_FACE, 0.0, d) for d in (62, 51, 40, 73, 29, 18, 7)))
    for loads, expected in ((face, 1.04), (face_points, 1.04), (upper, 1.01), (upper_points, 1.01)):
        fs, orientation = _toppling_fs(loads)
        assert abs(fs - expected) < 5e-3, (expected, fs)
        assert not orientation["upslope_toppling"]


def test_the_toppling_with_the_seismic_load_of_problem_10():
    """Problem 10: H 92.5 m, face 35°, base 26°, joints 70° every 20 m, φ 30°, γ 25 kN/m³, automatic length, a
    horizontal seismic load of 0.4: FS 0.643 (±0.0005)."""

    slope = Slope(face=SlopeFace(35.0, 180.0, 92.5, False, True, 25.0), upper_face=UpperFace(0.0, 180.0, True, 7.5),
                  base=Base(26.0), material=Material(25.0))
    joints = toppling_joints(((70.0, 0.0),), 20.0, prop("p1", 0.0, 30.0))
    fs, _ = _toppling_fs(Loads(seismic=Seismic(SLOPE, 0.4)), slope, joints)
    assert abs(fs - 0.643) < 5e-4


def test_the_upslope_toppling_of_problem_12_and_none_in_problems_7_and_8():
    """Problem 12: «The slope is stable in terms of downslope failure (factor of safety exceeding 25) but is unstable
    in terms of toppling upslope» with 500 kPa on the face along −13° into the slope; the loads of problems 7 and 8
    leave the blocks in place (decision 1)."""

    from test_loads_toppling import JOINTS_12, SLOPE_12

    fs, orientation = _toppling_fs(Loads(slope_face=FacePressure(True, 180.0, -13.0, 500.0)), SLOPE_12, JOINTS_12)
    assert fs == 25.0 and orientation["upslope_toppling"]
    loads = Loads(point_loads=tuple(PointLoad(180.0, 0.0, 6000.0, height_below_crest=h)
                                    for h in (90.0, 80.5, 71.5, 61.5, 52.5)))
    assert not _toppling_fs(loads)[1]["upslope_toppling"]
    assert not _toppling_fs(replace(loads, point_loads=()))[1]["upslope_toppling"]
