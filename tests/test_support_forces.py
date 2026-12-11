# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 009, RF-8, RF-10, RF-11, RF-19 to RF-21: the bolts and the shotcrete on the blocks of the wedge and the planar
failure, with closed solutions and against the point loads of spec 008; rule 7 (each datum moves the number)."""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
from ogr_coreblock.design import STANDARDS, DesignStandard, Factor
from ogr_coreblock.geometry import BlockLayout, FaceKind, block

from ogr_suprablock.core.loads.model import Loads, PointLoad
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.support.blocks import shotcrete_on_blocks
from ogr_suprablock.core.support.model import (
    TREND_PLUNGE,
    UPPER_FACE,
    BoltPattern,
    BoltProperty,
    Shotcrete,
    SpotBolt,
    Support,
    default_parameters,
)
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS


def simple(force: float, active: bool = True, key: str = "b1") -> BoltProperty:
    """A property «simple bolt force» of ``force`` kN."""

    return BoltProperty(key, "Simple", "#0072b2", "simple_bolt_force", active=active,
                        parameters={**default_parameters(), "simple_bolt_force": (force, 0.0, 0.0, 0.0, math.inf, 0.0)})


#: a spot bolt 225/15 of 20 m on the slope face of tutorial 4, 3 m down the face on the wedge of joints 3 and 4
SPOT = SpotBolt("b1", 20.0, TREND_PLUNGE, 225.0, 15.0, horizontal=-15.0, vertical=3.0)
#: the pattern of tutorial 4, 2 × 2 m, 20 m, 225/15
PATTERN = BoltPattern("b1", 20.0, TREND_PLUNGE, 225.0, 15.0, horizontal_spacing=2.0, vertical_spacing=2.0)


def _wedges(support=None, loads=None, standard=None) -> dict:
    options = WedgeOptions(support=support, loads=loads)
    if standard is not None:
        options = replace(options, standard=standard)
    return {tuple(w["joints"]): w for w in wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS, options)["wedges"]}


def _planar(support=None) -> dict:
    [found] = planar_results(TUTORIAL_1, TUTORIAL_1_JOINTS, PlanarOptions(support=support))["blocks"]
    return found


def test_an_active_simple_bolt_is_a_point_load_of_its_force():
    """RF-8, the help («Bolts vs. Point Loads»): an active bolt of a simple force F has the effect of a point load of F
    in its direction (spec 008), on the wedge it acts on."""

    bolted = _wedges(Support((simple(1500.0),), spot_bolts=(SPOT,)))[(3, 4)]
    loaded = _wedges(loads=Loads(point_loads=(PointLoad(225.0, 15.0, 1500.0),)))[(3, 4)]
    [bolt] = bolted["support"]["bolts"]
    assert bolt["source"] == "spot_bolt:1" and bolt["failure"] == "simple_force" and bolt["active"]
    assert abs(bolt["magnitude"] - 1500.0) < 1e-9 and bolt["anchored"] > 0.0 and bolt["inside"] > 0.0
    assert abs(bolted["fs"] - loaded["fs"]) < 1e-12
    assert np.allclose(bolted["support"]["active"], bolt["force"])
    assert "active_bolts" not in bolted["favourable"] or bolted["fs"] > 0.0


def test_a_passive_bolt_gives_a_lower_factor_of_safety_than_an_active_one():
    """The help, «Active and Passive Bolt Models»: «In general, Passive support will always give a lower Factor of
    Safety than Active support» (above 1: R / (D − T) > (R + T) / D when R > D); the passive one is favourable (B11,
    RF-20)."""

    active = _wedges(Support((simple(6000.0),), spot_bolts=(SPOT,)))[(3, 4)]
    passive = _wedges(Support((simple(6000.0, active=False),), spot_bolts=(SPOT,)))[(3, 4)]
    assert active["fs"] > 1.0
    assert passive["fs"] < active["fs"] and passive["fs"] > _wedges()[(3, 4)]["fs"]
    assert "passive_support" in passive["favourable"] and np.any(passive["support"]["passive"])


def test_a_bolt_that_does_not_reach_a_joint_or_misses_the_block_does_nothing():
    """RF-8 and its edge cases: a bolt shorter than the block ends inside it; one off the face misses it."""

    base = _wedges()[(3, 4)]["fs"]
    short = _wedges(Support((simple(1500.0),), spot_bolts=(replace(SPOT, length=0.5),)))[(3, 4)]
    away = _wedges(Support((simple(1500.0),), spot_bolts=(replace(SPOT, horizontal=1000.0),)))[(3, 4)]
    for found in (short, away):
        assert found["support"]["bolts"] == [] and found["fs"] == base


def test_a_bolt_across_the_sliding_direction_has_no_efficiency():
    """OGR-CoreBlock 008 (Windsor 1996): the wedge of joints 3 and 4 slides on joint 4 (45/52) along its dip; a bolt
    normal to that joint (232/45) is at right angles to the movement: mode E; with the cosine efficiency it gives
    nothing, without it its whole tension (table 1 of the help)."""

    wedge = _wedges()[(3, 4)]
    assert wedge["mode"] == "sliding_one" and wedge["sliding"] == {"trend": 52.0, "plunge": 45.0}
    prop = BoltProperty("b1", "Anchored", "#0072b2", active=False)
    found = {}
    for efficiency in (True, False):
        support = Support((replace(prop, use_efficiency=efficiency),),
                          spot_bolts=(replace(SPOT, trend=232.0, plunge=45.0, length=60.0),))
        [found[efficiency]] = _wedges(support)[(3, 4)]["support"]["bolts"]
    assert found[True]["deformation"] == found[False]["deformation"] == "E"
    assert found[True]["efficiency"] == 0.0 and found[True]["magnitude"] == 0.0
    assert abs(found[False]["magnitude"] - 100.0) < 1e-9 and found[False]["failure"] == "tensile"


def test_the_design_standard_divides_the_capacities_of_the_bolts_and_the_shotcrete():
    """RF-21 (OGR-CoreBlock 009): the tensile capacity of a bolt by γa of the anchorage (1.1 in DA1-C1), the shear
    strength of the shotcrete by its factor."""

    standard = STANDARDS["eurocode_7_da1_c1"]
    [bolt] = _wedges(Support((simple(1100.0),), spot_bolts=(SPOT,)), standard=standard)[(3, 4)]["support"]["bolts"]
    assert abs(bolt["magnitude"] - 1100.0 / standard.factors[Factor.ANCHORAGE_TENSILE_AND_PLATE]) < 1e-9
    factors = list(STANDARDS["none"].factors)
    factors[Factor.SHOTCRETE_SHEAR_STRENGTH] = 2.0
    mine = DesignStandard("Shotcrete halved", tuple(factors))
    shot = Support(shotcrete=Shotcrete(True, 0.2))
    plain = _wedges(shot)[(3, 4)]["support"]["shotcrete"]
    halved = _wedges(shot, standard=mine)[(3, 4)]["support"]["shotcrete"]
    assert np.allclose(np.array(halved["force"]) * 2.0, plain["force"]) and halved["weight"] == plain["weight"]


def test_the_shotcrete_is_the_traces_of_the_joints_times_its_thickness_and_strength():
    """RF-11 (the help, «Shotcrete Implementation»): (Σ traces) · t · τ normal to the face and into the rock, passive;
    its weight γ · t · A joins that of the block; on the planar block, the trace of the sliding plane (decision 6)."""

    support = Support(shotcrete=Shotcrete(True, 0.2, 1000.0, 26.0))
    wedge = _wedges(support)[(3, 4)]
    shot = wedge["support"]["shotcrete"]
    face = wedge["areas"]["face"]
    assert abs(shot["area"] - face) < 1e-9 and abs(shot["weight"] - 26.0 * 0.2 * face) < 1e-9
    assert abs(np.linalg.norm(shot["force"]) - shot["traces"] * 0.2 * 1000.0) < 1e-6
    assert "shotcrete" in wedge["favourable"]
    planar = _planar(support)
    # the trace of joint 4 (45/52) on the face (70/45) across the 50 m of the slope: 50 / |t̂ · ĉ|
    from ogr_suprablock.core.slope.geometry import slope_geometry
    from ogr_suprablock.core.wedge.geometry import upward

    trace = np.cross(upward(70.0, 45.0), upward(45.0, 52.0))
    crest = np.asarray(slope_geometry(TUTORIAL_1).crest)
    expected = 50.0 / abs(trace @ crest / np.linalg.norm(trace))
    assert abs(planar["support"]["shotcrete"]["traces"] - expected) < 1e-9
    assert planar["weight"] == _planar()["weight"]  # the rock; the shotcrete is apart


def test_shotcrete_on_a_face_with_no_joint_gives_only_its_weight():
    """Edge case: a block whose face meets no joint (here a box cut by planes without strength) takes no force from
    the shotcrete, but its weight."""

    normals = np.array([[0.0, -1.0, 0.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, 1.0],
                        [0.0, 0.0, -1.0]])
    ds = np.array([0.0, 2.0, 1.0, 1.0, 1.0, 1.0])
    kinds = [FaceKind.FREE, FaceKind.CLIP, FaceKind.CLIP, FaceKind.CLIP, FaceKind.FREE, FaceKind.CLIP]
    result = block(normals[None], ds[None], BlockLayout(tuple(kinds)))
    roles = ("face", "rear", "east", "west", "upper_face", "bottom")
    found = shotcrete_on_blocks(Support(shotcrete=Shotcrete(True, 0.1, 1000.0, 25.0)), roles, kinds, result,
                                STANDARDS["none"])
    assert found.traces[0] == 0.0 and np.allclose(found.force[0], 0.0)
    assert abs(found.weight[0] - 25.0 * 0.1 * 4.0) < 1e-9 and abs(found.area[0] - 4.0) < 1e-9


def test_each_datum_of_the_support_moves_the_number():
    """Rule 7: the spacings, the offsets, the length, the orientation and face, the model of the property and the
    data of the shotcrete each move a factor of safety."""

    base = Support((simple(100.0),), (PATTERN,))

    def fs(support) -> tuple:
        return tuple(round(w["fs"], 12) for w in _wedges(support).values()) + (round(_planar(support)["fs"], 12),)

    reference = fs(base)
    for change in (dict(horizontal_spacing=1.5), dict(vertical_spacing=1.5), dict(horizontal_offset=0.7),
                   dict(vertical_offset=0.9), dict(length=4.0), dict(plunge=40.0), dict(orientation="normal"),
                   dict(face=UPPER_FACE)):
        assert fs(replace(base, patterns=(replace(PATTERN, **change),))) != reference, change
    assert fs(replace(base, bolt_properties=(simple(100.0, active=False),))) != reference
    shot = Support(shotcrete=Shotcrete(True, 0.2))
    for change in (dict(thickness=0.3), dict(strength=500.0), dict(unit_weight=60.0)):
        assert fs(replace(shot, shotcrete=replace(shot.shotcrete, **change))) != fs(shot), change
    assert fs(Support(shotcrete=Shotcrete(False, 0.2))) == fs(Support())
