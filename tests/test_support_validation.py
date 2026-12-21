# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 009, «Validación numérica»: the support of the slope against external references (rule 1).

Each test says its source and its tolerance, fixed by the digits the source prints; the outputs of the batch
calculation of the program of reference, with 15 digits, at 1e-9 relative. The programs of reference and their files
are not named (rule 9): «the verification manual of wedges», «of planar sliding» and «of slopes» are those of the
programs of reference, in `../Referencias/Ejemplos/`, whose models and figures give the data, written here in numbers.
Every bolt and every shotcrete goes through the model of the support (``core.support``). The factor of safety is
homogeneous in the units: a case given in tonnes or MN is computed in those units. Not to be changed to make a change
pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
from ogr_coreblock.geometry import block

from ogr_suprablock.core.loads.model import UPPER_FACE, Loads, PointLoad, Seismic, SLOPE
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.support.layout import frame
from ogr_suprablock.core.support.model import (
    TREND_PLUNGE,
    BoltPattern,
    BoltProperty,
    Shotcrete,
    SpotBolt,
    Support,
    default_parameters,
)
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results
from ogr_suprablock.core.wedge.geometry import tetrahedral, upward

import test_planar_validation as planar_cases
import test_toppling_analysis as tutorial
import test_water_validation as water_cases
import test_wedge_validation as wedge_cases
from test_support_forces import simple

INF = math.inf
#: the pattern of tutorial 4 of the program of reference: a simple force of 100 kN, active, 20 m long, 225/15
TUTORIAL_4_BOLTS = (simple(100.0),)


def _pattern(spacing: float) -> Support:
    return Support(TUTORIAL_4_BOLTS, (BoltPattern("b1", 20.0, TREND_PLUNGE, 225.0, 15.0, horizontal_spacing=spacing,
                                                  vertical_spacing=spacing),))


def _tutorial_4(support=None, loads=None) -> dict:
    project = default_project("metric_kpa")
    for key, value in (("slope", tutorial.TUTORIAL_1), ("joints", tutorial.TUTORIAL_1_JOINTS),
                       ("support", support), ("loads", loads)):
        if value is not None:
            project = project.with_section(key, value)
    results = compute(project)
    assert all(r.error is None for r in results.values()), results
    return {key: r.data for key, r in results.items()}


def _close(value, expected, relative=1e-9):
    assert abs(value - expected) <= relative * abs(expected), (value, expected)


# ------------------------------------------------------------ tutorial 4


def test_tutorial_4_with_its_pattern_of_2_m():
    """The help of tutorial 4, §3.2: «the lowest Factor of Safety increased to 2.079 for Wedge Analysis, 1.015 for
    Planar Analysis and 2.093 for Toppling Analysis»; its figure of results gives each wedge (joints 1–3: 2.22, D
    3158.2 kN, R 7011.03 kN; 3–4: 2.079, 4715.43, 9803.09; 1–4: 2.432, 4072.99, 9904.42), ±0.0005 and ±0.005 kN
    (decisions 2, 3 and 5).

    The toppling, changed by R02-03 (RF-3, decision of the owner of 2026-12-21): each row of the pattern acts on the
    first block it enters, as in the batch results and the tables of blocks of the program of reference for its
    tutorial on support optimisation; here the toe then fails first from F = 1.5703 to 1.5916, and again from 2.0931
    (the 2.093 published, the same with the block under the head). The program of reference seems to step over that
    window: 1.5703 is the first failure (RF-14 of spec 006)."""

    data = _tutorial_4(_pattern(2.0))
    wedges = {tuple(w["joints"]): w for w in data["wedge"]["wedges"]}
    for joints, (fs, driving, resisting) in {(1, 3): (2.22, 3158.2, 7011.03), (3, 4): (2.079, 4715.43, 9803.09),
                                             (1, 4): (2.432, 4072.99, 9904.42)}.items():
        wedge = wedges[joints]
        assert abs(wedge["fs"] - fs) < 5e-4, (joints, wedge["fs"])
        assert abs(wedge["driving_force"] - driving) < 5e-3 and abs(wedge["resisting_force"] - resisting) < 5e-3
    assert [len(wedges[j]["support"]["bolts"]) for j in ((1, 3), (3, 4), (1, 4))] == [25, 69, 75]
    for key, expected in (("wedge", 2.079), ("planar", 1.015), ("toppling", 1.5703)):
        assert abs(data[key]["min_fs"] - expected) < 5e-4, (key, data[key]["min_fs"])


def test_tutorial_4_with_its_pattern_of_1_5_m():
    """The help of tutorial 4, §3.4: «The lowest Factor of Safety now increased to 3.781 for Wedge Analysis, 1.32 for
    Planar Analysis and 2.899 for Toppling Analysis» (±0.0005, ±0.005 for the planar)."""

    data = _tutorial_4(_pattern(1.5))
    assert abs(data["wedge"]["min_fs"] - 3.781) < 5e-4
    assert abs(data["planar"]["min_fs"] - 1.32) < 5e-3
    assert abs(data["toppling"]["min_fs"] - 2.899) < 5e-4


def test_tutorial_4_with_its_shotcrete():
    """The help of tutorial 4, §4: shotcrete of 0.2 m, 1000 kPa, 26 kN/m³: «increased the lowest Factor of Safety to
    2.15 for Wedge Analysis and to 0.837 for Planar Analysis» (±0.005, ±0.0005); not applied to the toppling."""

    data = _tutorial_4(Support(shotcrete=Shotcrete(True, 0.2, 1000.0, 26.0)))
    assert abs(data["wedge"]["min_fs"] - 2.15) < 5e-3 and abs(data["planar"]["min_fs"] - 0.837) < 5e-4
    assert data["toppling"]["min_fs"] == _tutorial_4()["toppling"]["min_fs"]


def test_tutorial_4_a_spot_bolt_equals_the_pressure_and_the_point_load():
    """The help of tutorial 4, §6: on the wedge whose slope face has 236.59 m², a simple bolt of 7097.7 kN, active,
    225/15, 20 m, gives 2.146 as the pressure of 30 kPa and the point load (spec 008; ±0.0005)."""

    spot = Support((simple(7097.7),), spot_bolts=(SpotBolt("b1", 20.0, TREND_PLUNGE, 225.0, 15.0, horizontal=-15.0,
                                                           vertical=3.0),))
    wedges = {tuple(w["joints"]): w for w in _tutorial_4(spot)["wedge"]["wedges"]}
    wedge = wedges[(3, 4)]
    assert abs(wedge["areas"]["face"] - 236.59) < 5e-3 and len(wedge["support"]["bolts"]) == 1
    assert abs(wedge["fs"] - 2.146) < 5e-4


def test_tutorial_4_with_its_seismic_load_the_forces_of_the_planar_block():
    """The batch results of tutorial 4 (tutorial 7; received from spec 005): the planar block of joint 4 with the
    seismic load of 0.1: N 67760.1288260842 kN, D 82703.4922023229 kN, R 47446.1529940852 kN and a required support
    pressure of 43.5073216597673 kPa (1e-9)."""

    data = _tutorial_4(loads=Loads(seismic=Seismic(SLOPE, 0.1, 0.0)))
    [planar] = data["planar"]["blocks"]
    _close(planar["normal_force"], 67760.1288260842)
    _close(planar["driving_force"], 82703.4922023229)
    _close(planar["resisting_force"], 47446.1529940852)
    _close(planar["required_pressure"], 43.5073216597673)


# ------------------------------------------------------------ the bolt model of the verification manuals

#: §2, problem 1 of the verification manual of wedges, table 2.1.5: (type, parameters [T, P, A, B, Lb, S] in kN, kN/m
#: and m, use shear, use the efficiency, FS); the «default capacity values»; the grouted dowel of 8 m bonded along its
#: last 8 m
TABLE_2_1_5 = (
    ("mechanically_anchored", (100.0, 100.0, 100.0, 0.0, INF, 10.0), False, False, 1.0140),
    ("mechanically_anchored", (100.0, 100.0, 100.0, 0.0, INF, 10.0), False, True, 1.0057),
    ("mechanically_anchored", (100.0, 100.0, 100.0, 0.0, INF, 10.0), True, False, 0.9905),
    ("grouted_dowel", (240.0, 100.0, 0.0, 340.0, INF, 20.0), False, False, 1.0497),
    ("grouted_dowel", (240.0, 100.0, 0.0, 340.0, INF, 20.0), False, True, 1.0297),
    ("grouted_dowel", (240.0, 100.0, 0.0, 340.0, INF, 20.0), True, False, 0.9924),
    ("grouted_dowel", (240.0, 100.0, 0.0, 340.0, 8.0, 20.0), False, False, 1.0140),
    ("grouted_dowel", (240.0, 100.0, 0.0, 340.0, 8.0, 20.0), False, True, 1.0057),
    ("cable_bolt", (200.0, 100.0, 0.0, 340.0, INF, 20.0), False, False, 1.0395),
    ("cable_bolt", (200.0, 100.0, 0.0, 340.0, INF, 20.0), False, True, 1.0229),
    ("cable_bolt", (200.0, 100.0, 0.0, 340.0, INF, 20.0), True, False, 0.9924),
    ("split_set", (100.0, 50.0, 0.0, 30.0, INF, 10.0), False, False, 1.0140),
    ("split_set", (100.0, 50.0, 0.0, 30.0, INF, 10.0), False, True, 1.0057),
    ("split_set", (100.0, 50.0, 0.0, 30.0, INF, 10.0), True, False, 0.9905),
    ("swellex", (100.0, 50.0, 0.0, 120.0, INF, 10.0), False, False, 1.0140),
    ("swellex", (100.0, 50.0, 0.0, 120.0, INF, 10.0), False, True, 1.0057),
    ("swellex", (100.0, 50.0, 0.0, 120.0, INF, 10.0), True, False, 0.9905),
    ("simple_bolt_force", (100.0, 0.0, 0.0, 0.0, INF, 0.0), False, False, 1.0140),
)


def _property(kind: str, parameters, shear: bool, efficiency: bool, active: bool) -> BoltProperty:
    return BoltProperty("b1", "Bolt", "#0072b2", kind, {**default_parameters(), kind: tuple(parameters)},
                        active=active, use_efficiency=efficiency, use_shear=shear)


def test_the_bolt_model_verification_of_the_wedges():
    """Verification manual of wedges, §2, problem 1 (MN; here kN, the same numbers ×1000): vertical slope face 90/180
    of 10 m, upper face 0/180, joints 45/125 and 70/225 (φ 35°, c 0), γ 0.027 MN/m³; a horizontal spot bolt of 17 m
    to the north with its head at (−5, 0, 6.5) from the lowest vertex of the wedge, passive: the 18 FS of its table
    2.1.5 to 4 decimals (±0.0001)."""

    slope = wedge_cases._slope((90.0, 180.0), (0.0, 180.0), 10.0, unit_weight=27.0)
    joints = wedge_cases._joints((45.0, 125.0), (70.0, 225.0))
    geometry = slope_geometry(slope)
    shape = tetrahedral(slope, geometry, 1, 2, upward(45.0, 125.0), upward(70.0, 225.0))
    measured = block(shape.normals[None], shape.ds[None], shape.layout)
    points = measured.vertices[0].reshape(-1, 3)
    points = points[np.isfinite(points).all(axis=1)]
    lowest = points[np.argmin(points[:, 2])]
    along, across = frame(geometry, slope.origin, "slope_face").coordinates(lowest + np.array([-5.0, 0.0, 6.5]))
    spot = SpotBolt("b1", 17.0, TREND_PLUNGE, 0.0, 0.0, horizontal=float(along), vertical=float(across))
    for kind, parameters, shear, efficiency, expected in TABLE_2_1_5:
        support = Support((_property(kind, parameters, shear, efficiency, False),), spot_bolts=(spot,))
        [wedge] = wedge_results(slope, joints, WedgeOptions(support=support))["wedges"]
        [bolt] = wedge["support"]["bolts"]
        assert bolt["deformation"] == "D"
        assert abs(wedge["fs"] - expected) <= 1e-4 + 1e-12, (kind, shear, efficiency, wedge["fs"], expected)


#: §2.2, problem 2 of the verification manual of planar sliding: (type, parameters, active, use shear, use the
#: efficiency, FS); the default capacities (MN there, kN here), the grouted dowel bonded along all of it or its last 8 m
PLANAR_BOLTS = (
    ("mechanically_anchored", (100.0, 100.0, 100.0, 0.0, INF, 10.0),
     ((False, False, False, 0.5221), (False, False, True, 0.4958), (False, True, False, 0.4940),
      (True, False, False, 0.5190), (True, False, True, 0.4953), (True, True, False, 0.4921))),
    ("grouted_dowel", (240.0, 100.0, 0.0, 340.0, INF, 20.0),
     ((False, False, False, 0.5667), (False, False, True, 0.5036), (False, True, False, 0.4977),
      (True, False, False, 0.5599), (True, False, True, 0.5022), (True, True, False, 0.4939))),
    ("grouted_dowel", (240.0, 100.0, 0.0, 340.0, 8.0, 20.0),
     ((False, False, False, 0.5221), (False, False, True, 0.4958), (True, False, False, 0.5190),
      (True, False, True, 0.4953))),
    ("cable_bolt", (200.0, 100.0, 0.0, 340.0, INF, 20.0),
     ((False, False, False, 0.5539), (False, False, True, 0.5013), (False, True, False, 0.4977),
      (True, False, False, 0.5482), (True, False, True, 0.5002), (True, True, False, 0.4939))),
    ("split_set", (100.0, 50.0, 0.0, 30.0, INF, 10.0),
     ((False, False, False, 0.5221), (False, False, True, 0.4958), (False, True, False, 0.4940),
      (True, False, False, 0.5190), (True, False, True, 0.4953), (True, True, False, 0.4921))),
    ("swellex", (100.0, 50.0, 0.0, 120.0, INF, 10.0),
     ((False, False, False, 0.5221), (False, False, True, 0.4958), (False, True, False, 0.4940),
      (True, False, False, 0.5190), (True, False, True, 0.4953), (True, True, False, 0.4921))),
    ("simple_bolt_force", (100.0, 0.0, 0.0, 0.0, INF, 0.0), ((False, False, False, 0.5221), (True, False, False, 0.5190))),
)


def test_the_bolt_model_verification_of_planar_sliding():
    """Verification manual of planar sliding, §2.2, problem 2 (MN): slope 65° of 33 m, plane 55°, upper face 0°, φ 35°,
    c 0, γ 0.026 MN/m³, per metre: FS 0.4903 without support; a spot bolt plunging 25° into the slope, 36 m long, «It
    doesn't matter where the bolt is located»: the 36 FS of its table (±0.0001)."""

    slope = planar_cases._slope(65.0, 33.0)
    joints = planar_cases._joints(55.0)
    [bare] = planar_results(slope, joints)["blocks"]
    assert abs(bare["fs"] - 0.4903) < 1e-4
    spot = SpotBolt("b1", 36.0, TREND_PLUNGE, 0.0, 25.0, horizontal=0.0, vertical=10.0)
    count = 0
    for kind, parameters, rows in PLANAR_BOLTS:
        for active, shear, efficiency, expected in rows:
            support = Support((_property(kind, parameters, shear, efficiency, active),), spot_bolts=(spot,))
            [found] = planar_results(slope, joints, PlanarOptions(support=support))["blocks"]
            assert len(found["support"]["bolts"]) == 1
            assert abs(found["fs"] - expected) <= 1e-4 + 1e-12, (kind, active, shear, efficiency, found["fs"])
            count += 1
    assert count == 36


def test_the_reinforced_slope_of_kliche():
    """Kliche (1999), problem 7 of the verification manual of planar sliding (t, m): slope 50° of 30 m, plane 35°, the
    vertical crack 9 m behind the crest 51 % full, c 7 t/m², φ 30°, γ 2.79 and γw 0.981 t/m³, an external force of
    37 t/m vertical and k = 0.1 (spec 008: FS 1.22233); an active bolt of 111 t/m at 30° below the horizontal, 30 m:
    FS 1.50059 (±5e-6)."""

    slope = planar_cases._slope(50.0, 30.0, unit_weight=2.79, crack=(90.0, 180.0, 9.0))
    joints = planar_cases._joints(35.0, parameters=(7.0, 30.0, 0.0))
    wet, water = water_cases._hoek_and_bray(slope, joints, 90.0, lambda z: 0.51 * z, 0.981)
    loads = Loads(point_loads=(PointLoad(0.0, 90.0, 37.0, UPPER_FACE),), seismic=Seismic(SLOPE, 0.1))
    bolt = Support((simple(111.0),), spot_bolts=(SpotBolt("b1", 30.0, TREND_PLUNGE, 0.0, 30.0, vertical=15.0),))
    fs = {}
    for name, support in (("bare", None), ("bolt", bolt)):
        [found] = planar_results(slope, wet, PlanarOptions(water=water, loads=loads, support=support))["blocks"]
        fs[name] = found["fs"]
    assert abs(fs["bare"] - 1.22233) < 5e-6 and abs(fs["bolt"] - 1.50059) < 5e-6, fs
