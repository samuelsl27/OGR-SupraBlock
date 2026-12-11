# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 008, RF-5, RF-8 to RF-10, RF-12, RF-15, RF-19, RF-20: the forces of the loads on the blocks of the wedge and
the planar failure, and what they do to the factor of safety.

Closed forms of the equilibrium of a block (Hoek and Bray 1981) and EN 1997-1 (table A.3); the published numbers are
in ``test_loads_validation``. Rule 7: every datum of a load moves the factor of safety.
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
from ogr_coreblock.design import NONE, STANDARDS, DesignStandard

from ogr_suprablock.core.loads.blocks import load_factor, loads_on_blocks, seismic_factor
from ogr_suprablock.core.loads.model import (
    PASSIVE,
    SLOPE,
    TREND_PLUNGE,
    UPPER_FACE,
    VECTOR,
    Application,
    FacePressure,
    Loads,
    PointLoad,
    Seismic,
    direction,
)
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

ROLES = ("joint_1", "joint_2", "face", "upper_face")
#: two blocks: the second has no upper face
AREAS = np.array([[10.0, 20.0, 30.0, 40.0], [10.0, 20.0, 30.0, 0.0]])
WEIGHTS = np.array([100.0, 200.0])
FACING = np.array([0.0, -1.0, 0.0])
DA1 = STANDARDS["eurocode_7_da1_c1"]


def _user(**factors) -> DesignStandard:
    """A standard of the user: 1 everywhere but the factors given by slot."""

    values = [1.0] * 15
    for slot, value in factors.items():
        values[int(slot[1:])] = value
    return DesignStandard("mine", tuple(values))


def _wedges(loads, standard=NONE, **options):
    return wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS, WedgeOptions(standard=standard, loads=loads, **options))["wedges"]


def _planar(loads, standard=NONE):
    [block] = planar_results(TUTORIAL_1, TUTORIAL_1_JOINTS, PlanarOptions(standard=standard, loads=loads))["blocks"]
    return block


# ------------------------------------------------------------ T3: the forces on a batch of blocks


def test_a_pressure_is_p_times_the_area_of_its_face_and_none_without_the_face():
    """RF-5: p · A · d̂ through the centre of gravity, active or passive by its model; a block without that face takes
    nothing."""

    d = direction(225.0, 15.0)
    loads = Loads(slope_face=FacePressure(True, 225.0, 15.0, 30.0),
                  upper_face=FacePressure(True, 0.0, 90.0, 5.0, PASSIVE))
    found = loads_on_blocks(loads, FACING, ROLES, AREAS, WEIGHTS, NONE)
    assert np.allclose(found.pressure, [30.0 * 30.0 * d, 30.0 * 30.0 * d])
    assert np.allclose(found.passive, [[0.0, 0.0, -200.0], [0.0, 0.0, 0.0]])
    assert np.allclose(found.active, found.pressure)
    unticked = replace(loads, slope_face=replace(loads.slope_face, apply=False))
    assert np.allclose(loads_on_blocks(unticked, FACING, ROLES, AREAS, WEIGHTS, NONE).pressure, 0.0)


def test_a_point_load_acts_whole_on_every_block_with_its_face():
    """RF-12: F · d̂ on every block that has the face, whatever its position; active."""

    load = PointLoad(168.0, 70.0, 180.0, UPPER_FACE, 0.0, 33.0)
    found = loads_on_blocks(Loads(point_loads=(load, PointLoad(0.0, 0.0, 10.0))), FACING, ROLES, AREAS, WEIGHTS, NONE)
    d = direction(168.0, 70.0)
    assert np.allclose(found.point_loads, [180.0 * d + [0.0, 10.0, 0.0], [0.0, 10.0, 0.0]])
    assert np.allclose(found.active, found.point_loads)


def test_the_seismic_load_is_k_times_the_weight_in_each_way():
    """RF-8 to RF-10: k · W, horizontal out of the slope and vertical downwards, in a trend and plunge, along a vector;
    a negative coefficient the other way; a null vector, none."""

    for seismic, unit in ((Seismic(SLOPE, 0.1, 0.05), [0.0, -0.1, -0.05]),
                          (Seismic(SLOPE, -0.1), [0.0, 0.1, 0.0]),
                          (Seismic(TREND_PLUNGE, coefficient=0.2, trend=90.0, plunge=0.0), [0.2, 0.0, 0.0]),
                          (Seismic(VECTOR, coefficient=0.5, vector=(0.0, 0.0, 2.0)), [0.0, 0.0, 0.5]),
                          (Seismic(VECTOR, coefficient=0.5), [0.0, 0.0, 0.0])):
        found = loads_on_blocks(Loads(seismic=seismic), FACING, ROLES, AREAS, WEIGHTS, NONE)
        assert np.allclose(found.seismic, WEIGHTS[:, None] * np.array(unit)[None, :]), seismic


def test_the_class_of_a_load_takes_the_factor_of_the_standard():
    """RF-15 (EN 1997-1, table A.3, DA1-C1): permanent unfavourable 1.35, favourable 1; variable unfavourable 1.5,
    favourable 0; neutral 1; the seismic coefficient takes the factor of the standard (2 in one of the user)."""

    assert [load_factor(a, e, DA1) for a, e in (("permanent", "unfavourable"), ("permanent", "favourable"),
                                                ("variable", "unfavourable"), ("variable", "favourable"),
                                                ("variable", "neutral"))] == [1.35, 1.0, 1.5, 0.0, 1.0]
    assert load_factor("variable", "unfavourable", NONE) == 1.0
    assert seismic_factor(NONE) == 1.0 and seismic_factor(_user(f12=2.0)) == 2.0
    load = PointLoad(0.0, 0.0, 10.0, action="permanent", effect="unfavourable")
    found = loads_on_blocks(Loads(point_loads=(load,), seismic=Seismic(SLOPE, 0.1)), FACING, ROLES, AREAS, WEIGHTS,
                            _user(f0=1.35, f12=2.0))
    assert np.allclose(found.point_loads[0], [0.0, 13.5, 0.0]) and np.allclose(found.seismic[0], [0.0, -20.0, 0.0])


# ------------------------------------------------------------ T4: the loads in the wedge and the planar failure


def test_without_loads_nothing_changes():
    """The default loads leave the results of specs 004 and 005 as they were."""

    assert [w["fs"] for w in _wedges(Loads())] == [w["fs"] for w in _wedges(None)]
    assert _planar(Loads())["fs"] == _planar(None)["fs"]
    wedge = _wedges(Loads())[0]
    assert wedge["loads"] == {"pressure": [0.0] * 3, "passive": [0.0] * 3, "point_loads": [0.0] * 3,
                              "seismic": [0.0] * 3}


def test_every_datum_of_a_load_moves_the_factor_of_safety():
    """Rule 7: the box, trend, plunge, value and model of each pressure, the magnitude and the direction of a point
    load and its face, each coefficient and each way of the seismic load, and the class of a load with a standard."""

    def fs(loads, standard=NONE):
        return [w["fs"] for w in _wedges(loads, standard)] + [_planar(loads, standard)["fs"]]

    pressure = FacePressure(True, 225.0, 15.0, 30.0)
    base = Loads(slope_face=pressure)
    reference = fs(base)
    for changed in (replace(pressure, apply=False), replace(pressure, trend=200.0), replace(pressure, plunge=40.0),
                    replace(pressure, pressure=20.0), replace(pressure, model=PASSIVE)):
        assert fs(replace(base, slope_face=changed)) != reference, changed
    upper = Loads(upper_face=FacePressure(True, 225.0, 15.0, 30.0))
    assert fs(upper) != fs(Loads())
    point = PointLoad(225.0, 15.0, 1000.0)
    for changed in (replace(point, magnitude=500.0), replace(point, trend=200.0), replace(point, plunge=40.0)):
        assert fs(Loads(point_loads=(changed,))) != fs(Loads(point_loads=(point,)))
    seismic = Seismic(SLOPE, 0.1, 0.05)
    for changed in (replace(seismic, horizontal=0.2), replace(seismic, vertical=-0.05),
                    Seismic(TREND_PLUNGE, coefficient=0.1, trend=45.0, plunge=10.0),
                    Seismic(TREND_PLUNGE, coefficient=0.1, trend=80.0, plunge=10.0),
                    Seismic(TREND_PLUNGE, coefficient=0.1, trend=45.0, plunge=30.0),
                    Seismic(VECTOR, coefficient=0.1, vector=(1.0, 1.0, 0.0))):
        assert fs(Loads(seismic=changed)) != fs(Loads(seismic=seismic)), changed
    vector = Seismic(VECTOR, coefficient=0.1, vector=(1.0, 0.0, 0.0))
    assert fs(Loads(seismic=vector)) != fs(Loads(seismic=replace(vector, coefficient=0.2)))
    classed = Loads(point_loads=(replace(point, action="permanent", effect="unfavourable"),))
    assert fs(classed, DA1) != fs(Loads(point_loads=(replace(point, effect="favourable"),)), DA1)
    assert fs(classed, DA1) != fs(replace(classed, point_loads=(replace(classed.point_loads[0], action="variable"),)),
                                  DA1)


def test_a_passive_pressure_gives_less_than_an_active_one():
    """The help of the reference: «Passive Support will always give a lower Factor of Safety than Active support»
    (RF-5): the same pressure, as a support."""

    active = Loads(slope_face=FacePressure(True, 225.0, 15.0, 30.0))
    passive = Loads(slope_face=FacePressure(True, 225.0, 15.0, 30.0, PASSIVE))
    for a, p in zip(_wedges(active), _wedges(passive)):
        assert p["fs"] < a["fs"]
    assert _planar(passive)["fs"] < _planar(active)["fs"]
    wedge = _wedges(passive)[0]
    assert wedge["loads"]["pressure"] == [0.0] * 3 and wedge["loads"]["passive"] != [0.0] * 3


def test_a_vertical_seismic_load_on_a_plane_without_friction_divides_its_factor():
    """Closed form (Hoek and Bray 1981, ch. 7): a planar block of cohesion only, FS = c A / (W sin ψ); a vertical
    seismic load k downwards makes the weight (1 + k) W: FS / (1 + k)."""

    from test_planar_validation import _joints, _slope

    slope, joints = _slope(50.0, 60.0), _joints(35.0, parameters=(100.0, 0.0, 0.0))
    [dry] = planar_results(slope, joints)["blocks"]
    [shaken] = planar_results(slope, joints, PlanarOptions(loads=Loads(seismic=Seismic(SLOPE, 0.0, 0.25))))["blocks"]
    assert abs(shaken["fs"] - dry["fs"] / 1.25) < 1e-12 * dry["fs"]


def test_a_partial_factor_of_two_is_the_load_doubled():
    """RF-15: a standard of the user with the unfavourable variable factor 2 (and the seismic one 2) gives what the
    load doubled gives without a standard."""

    point = PointLoad(225.0, 15.0, 3000.0, action="variable", effect="unfavourable")
    doubled = replace(point, magnitude=6000.0)
    mine = _user(f2=2.0)
    assert [w["fs"] for w in _wedges(Loads(point_loads=(point,)), mine)] == \
        [w["fs"] for w in _wedges(Loads(point_loads=(doubled,)))]
    seismic = Seismic(SLOPE, 0.05)
    got = _planar(Loads(seismic=seismic), _user(f12=2.0))["fs"]
    assert abs(got - _planar(Loads(seismic=replace(seismic, horizontal=0.1)))["fs"]) < 1e-12


def test_the_loads_that_push_against_the_movement_are_said_favourable():
    """RF-20 (B11): a pressure pushing into the slope is favourable; a seismic load out of it is not."""

    support = Loads(slope_face=FacePressure(True, 225.0, 15.0, 30.0), seismic=Seismic(SLOPE, 0.1))
    for wedge in _wedges(support):
        assert "pressure" in wedge["favourable"] and "seismic" not in wedge["favourable"]
    planar = _planar(support)
    assert "pressure" in planar["favourable"] and "seismic" not in planar["favourable"]
    pushing = Loads(point_loads=(PointLoad(45.0, 0.0, 100.0),))
    assert "point_loads" not in _planar(pushing)["favourable"]


def test_the_host_of_the_calculation_takes_the_loads_of_the_project():
    """RF-19: the results through the project say the loads they were computed with."""

    loads = Loads(seismic=Seismic(SLOPE, 0.1), application=Application(0.8))
    project = default_project("metric_kpa").with_section("loads", loads)
    results = compute(project)
    for key in ("wedge", "planar", "toppling"):
        assert results[key].data["loads"]["seismic"]["horizontal"] == 0.1, key
    assert results["wedge"].data["wedges"][0]["fs"] < compute(default_project("metric_kpa"))["wedge"].data["min_fs"]
    assert math.isfinite(results["planar"].data["min_fs"])
