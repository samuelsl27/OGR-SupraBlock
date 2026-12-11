# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 008, RF-6, RF-10, RF-13, RF-14, RF-16 to RF-20: the loads on the toppling blocks, the point of application
of a sliding block, the warning of upslope toppling and the step of nil.

Forces and points are checked by hand in the section of spec 006 (Goodman and Bray 1976); the published numbers are
in ``test_loads_validation``. Rule 7: every datum moves the number.
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
from ogr_coreblock.design import NONE

from ogr_suprablock.core.loads.model import (
    UPPER_FACE,
    Application,
    FacePressure,
    Loads,
    PointLoad,
    Seismic,
    SLOPE,
)
from ogr_suprablock.core.loads.toppling import point_u, toppling_loads
from ogr_suprablock.core.messages import Said
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results
from ogr_suprablock.core.toppling.geometry import toppling_section

from test_toppling_analysis import PROBLEM_9, prop, toppling_joints

#: the slope of problems 7 and 8 of the manual of verification of toppling: H 92.5 m, face 56.6° facing north, upper
#: face 4° the same way, overall base 36°, 100 m long, γ 25 kN/m³; joints 60/180 every 10 m, φ 38.15°
SLOPE_78 = Slope(face=SlopeFace(56.6, 0.0, 92.5, False, False, 100.0), upper_face=UpperFace(4.0, 0.0, True, 7.5),
                 base=Base(36.0), material=Material(25.0))
JOINTS_78 = toppling_joints(((60.0, 180.0),), 10.0, prop("p1", 0.0, 38.15))
#: into the slope along the joints (normal to the base of the blocks)
ALONG_JOINTS = (180.0, 60.0)


def _section(slope=SLOPE_78, dip=60.0, spacing=10.0):
    section = toppling_section(slope, slope_geometry(slope), 1, dip, spacing, "equal_area")
    assert not isinstance(section, Said), section
    return section


def _forces(loads, slope=SLOPE_78, section=None, weights=None):
    section = section or _section(slope)
    geometry = slope_geometry(slope)
    weights = weights if weights is not None else [25.0 * section.spacing * h for h in section.heights]
    length = 1.0 if slope.face.use_default_length else slope.face.length
    return section, toppling_loads(loads, section, weights, geometry.back_vector, geometry.facing_vector, length, NONE)


def _toppling(loads=None, slope=SLOPE_78, joints=JOINTS_78):
    [orientation] = toppling_results(slope, joints, TopplingOptions(loads=loads))["orientations"]
    return orientation


# ------------------------------------------------------------ T5: the forces of the loads


def test_a_pressure_acts_on_the_tops_with_the_crest_block_split_in_halves():
    """RF-6 (decision 5): each block below the face takes p · Δx at the middle of its top, in the direction of the
    load in the section; the crest block half of it, at the middle of its front half; the upper face the rest."""

    a = math.radians(30.0)
    load = Loads(slope_face=FacePressure(True, *ALONG_JOINTS, 11.0), upper_face=FacePressure(True, *ALONG_JOINTS, 90.0))
    section, found = _forces(load)
    dx, crest = section.spacing, section.crest_block
    unit = (math.cos(math.radians(60.0)), -math.sin(math.radians(60.0)))  # into the slope, down
    for i in range(len(section.heights)):
        got = [(f.fx, f.fz, f.x, f.z) for f in found.forces[i] if f.kind == "pressure"]
        if i < crest:
            x, z = section.to_section((i + 0.5) * dx, section.top(i))
            assert np.allclose(got, [(110.0 * unit[0], 110.0 * unit[1], x, z)])
        elif i == crest:
            front = section.to_section((i + 0.25) * dx, section.top(i))
            rear = section.to_section((i + 0.75) * dx, section.top(i))
            assert np.allclose(got, [(55.0 * unit[0], 55.0 * unit[1], *front), (450.0 * unit[0], 450.0 * unit[1], *rear)])
        else:
            assert np.allclose(got, [(900.0 * unit[0], 900.0 * unit[1], *section.to_section((i + 0.5) * dx,
                                                                                         section.top(i)))])
    # the direction is normal to the base: no component along it
    assert all(abs(f.fx * math.cos(a) + f.fz * math.sin(a)) > 0.0 for f in found.forces[0])


def test_a_point_load_acts_per_metre_on_the_top_of_the_block_under_its_point():
    """RF-13: 6000 kN on a slope of 100 m are 60 kN/m; on the face, the point H − h above the toe; on the upper face,
    d behind the crest, horizontally; on the top of the block under it."""

    section, found = _forces(Loads(point_loads=(PointLoad(180.0, 0.0, 6000.0, height_below_crest=52.5),
                                                PointLoad(180.0, 60.0, 9000.0, UPPER_FACE, 0.0, 18.0))))
    [(i, face), (j, upper)] = [(i, f) for i, forces in enumerate(found.forces) for f in forces]
    assert found.ignored == []
    u = point_u(section, PointLoad(height_below_crest=52.5))
    surface = section.surface_point(u)
    assert abs(surface[1] - 40.0) < 1e-9 and i == int(u // section.spacing)
    assert np.allclose((face.x, face.z), section.to_section(u, section.top(i)))
    assert np.allclose((face.fx, face.fz), (60.0, 0.0))
    crest_x = section.surface_point(section.crest_u)[0]
    v = point_u(section, PointLoad(face=UPPER_FACE, distance_from_crest=18.0))
    assert abs(section.surface_point(v)[0] - (crest_x + 18.0)) < 1e-9 and j == int(v // section.spacing)
    assert np.allclose((upper.fx, upper.fz), (90.0 * 0.5, -90.0 * math.sin(math.radians(60.0))))


def test_a_point_load_off_the_blocks_is_left_out_and_said():
    """RF-14: below the toe (h > H) or behind the last block it falls on no block."""

    section, found = _forces(Loads(point_loads=(PointLoad(magnitude=10.0, height_below_crest=95.0),
                                                PointLoad(magnitude=10.0),
                                                PointLoad(magnitude=10.0, face=UPPER_FACE, distance_from_crest=500.0))))
    assert found.ignored == [1, 3] and sum(len(f) for f in found.forces) == 1
    orientation = _toppling(Loads(point_loads=(PointLoad(magnitude=10.0, height_below_crest=95.0),)))
    assert orientation["ignored_point_loads"] == [1]
    assert [w["code"] for w in orientation["warnings"]] == ["loads.point_off_blocks"]


def test_the_seismic_load_acts_at_the_centre_of_each_block():
    """RF-10: k · W at the centre of gravity, horizontal out of the slope (−x) and vertical downwards."""

    section, found = _forces(Loads(seismic=Seismic(SLOPE, 0.4, 0.1)))
    for i, forces in enumerate(found.forces):
        [f] = forces
        w = 25.0 * section.spacing * section.heights[i]
        x, z = section.to_section((i + 0.5) * section.spacing, section.base_level(i) + 0.5 * section.heights[i])
        assert np.allclose((f.fx, f.fz, f.x, f.z), (-0.4 * w, -0.1 * w, x, z))


def test_with_an_automatic_length_a_point_load_is_per_metre_as_it_is():
    slope = replace(SLOPE_78, face=replace(SLOPE_78.face, use_default_length=True))
    _, found = _forces(Loads(point_loads=(PointLoad(180.0, 0.0, 60.0, height_below_crest=52.5),)), slope)
    assert np.isclose(sum(f.fx for forces in found.forces for f in forces), 60.0)


# ------------------------------------------------------------ T6: in the toppling


def test_every_load_moves_the_factor_of_safety_of_the_toppling():
    """Rule 7: each pressure, a point load, each seismic coefficient (the vertical one with cohesive joints: without
    cohesion it scales every force alike and leaves the factor as it is)."""

    dry = _toppling()["fs"]
    for loads in (Loads(slope_face=FacePressure(True, *ALONG_JOINTS, 11.0)),
                  Loads(upper_face=FacePressure(True, *ALONG_JOINTS, 90.0)),
                  Loads(point_loads=(PointLoad(180.0, 0.0, 6000.0, height_below_crest=52.5),)),
                  Loads(seismic=Seismic(SLOPE, 0.1))):
        assert abs(_toppling(loads)["fs"] - dry) > 1e-6, loads
    cohesive = toppling_joints(((60.0, 180.0),), 10.0, prop("p1", 50.0, 30.0))
    assert abs(_toppling(Loads(seismic=Seismic(SLOPE, 0.0, 0.1)), joints=cohesive)["fs"] -
               _toppling(joints=cohesive)["fs"]) > 1e-6


def test_the_ratio_of_the_point_of_application_comes_from_the_loads():
    """RF-16 (rule 7): in problem 9d the ratio of the loads moves the force the toe needs, as spec 006's option."""

    joints = toppling_joints(((70.0, 180.0),), 15.0, prop("p1", 40.0, 10.0))
    blocks = toppling_results(PROBLEM_9, joints, TopplingOptions(loads=Loads()))["orientations"][0]["blocks"]
    other = toppling_results(PROBLEM_9, joints, TopplingOptions(loads=Loads(application=Application(1.0))))
    other = other["orientations"][0]["blocks"]
    assert abs(blocks[0]["thrust_ratio"] - 0.75) < 1e-12 and abs(other[0]["thrust_ratio"] - 1.0) < 1e-12
    assert abs(other[0]["toppling_force"] - blocks[0]["toppling_force"]) > 1.0


def test_each_block_gives_its_load_forces_and_the_favourable_ones_are_said():
    """RF-19, RF-20: the forces of each block with their kind and point; a load whose moment resists the toppling is
    favourable (the pressure along the joints, into the slope), the seismic load out of the slope is not."""

    orientation = _toppling(Loads(slope_face=FacePressure(True, *ALONG_JOINTS, 11.0), seismic=Seismic(SLOPE, 0.1)))
    kinds = {f["kind"] for block in orientation["blocks"] for f in block["load_forces"]}
    assert kinds == {"pressure", "seismic"}
    assert "pressure" in orientation["favourable"] and "seismic" not in orientation["favourable"]
    assert orientation["upslope_toppling"] is False and orientation["warnings"] == []


# ------------------------------------------------------------ T7: upslope toppling and the step of nil

#: problem 12 of the manual of verification: H 92 m, face 69° facing north, the upper face rising at 71°, overall base
#: 13°, joints 77/180 every 10 m (the base of the blocks at 13°: a step of nil), φ 40°, γ 25 kN/m³, 100 m long
SLOPE_12 = Slope(face=SlopeFace(69.0, 0.0, 92.0, False, False, 100.0), upper_face=UpperFace(71.0, 180.0, True, 10.0),
                 base=Base(13.0), material=Material(25.0))
JOINTS_12 = toppling_joints(((77.0, 180.0),), 10.0, prop("p1", 0.0, 40.0))


def test_a_base_of_the_blocks_as_inclined_as_the_overall_base_makes_blocks_with_a_step_of_nil():
    """RF-18: α = β gives blocks on one line (step 0); α > β none."""

    section = _section(SLOPE_12, 77.0)
    assert section.step == 0.0 and len(section.heights) > 1 and section.groups()[0]
    said = toppling_section(SLOPE_12, slope_geometry(SLOPE_12), 1, 76.9, 10.0, "equal_area")
    assert isinstance(said, Said) and said.code == "toppling.blocks_not_below_base"


def test_the_pressure_of_problem_12_makes_its_blocks_topple_upslope():
    """RF-17 (decision 1): 500 kPa on the face, −13° into the slope, along the base: stable downslope (FS at its limit
    of 25) and the warning of upslope toppling; without the pressure, or with 100 kPa, no warning."""

    loads = Loads(slope_face=FacePressure(True, 180.0, -13.0, 500.0))
    orientation = _toppling(loads, SLOPE_12, JOINTS_12)
    assert orientation["fs"] == 25.0 and orientation["limited"] == "upper"
    assert orientation["upslope_toppling"] is True
    assert [w["code"] for w in orientation["warnings"]] == ["toppling.upslope"]
    assert _toppling(None, SLOPE_12, JOINTS_12)["upslope_toppling"] is False
    weaker = Loads(slope_face=FacePressure(True, 180.0, -13.0, 100.0))
    assert _toppling(weaker, SLOPE_12, JOINTS_12)["upslope_toppling"] is False


def test_two_blocks_topple_upslope_as_the_moments_say_by_hand():
    """RF-17: two blocks of a group, a horizontal force F into the slope at the top of the first; by hand, the
    first passes R = [F(y₀ cos α − Δx sin α) − ½W₀(y₀ sin α + Δx cos α)] / L to the second, which needs
    [L₁·R − R tan φ·Δx − ½W₁(y₁ sin α + Δx cos α)] / y₁ from behind: the warning flips where that is 0."""

    slope = Slope(face=SlopeFace(70.0, 0.0, 10.0, False, True, 25.0), upper_face=UpperFace(60.0, 180.0, True, 7.5),
                  base=Base(20.0), material=Material(25.0))
    joints = toppling_joints(((70.0, 180.0),), 5.0, prop("p1", 0.0, 30.0))
    section = _section(slope, 70.0, 5.0)
    count = len(section.heights)
    assert count >= 2 and section.groups()[0][-1][1] == count - 1
    a = math.radians(section.base_angle)
    dx = section.spacing

    def by_hand(force: float) -> float:
        push = 0.0
        for i in range(count):
            y, w = section.heights[i], 25.0 * dx * section.heights[i]
            moment = -0.5 * w * (y * math.sin(a) + dx * math.cos(a))
            if i == 0:
                # horizontal into the slope at the top front corner: F cos α along the base at the height y, and
                # F sin α across it (away from the base) Δx in front of the corner
                moment += force * math.cos(a) * y - force * math.sin(a) * dx
            if i > 0 and push > 0.0:
                contact = section.lower_contact(i)
                moment += contact * push - push * math.tan(math.radians(30.0)) * dx
            lever = section.upper_contact(i) if i < count - 1 else y
            need = moment / lever
            push = max(need, 0.0)
        return need

    x, z = section.to_section(0.0, section.top(0))

    def warned(force: float) -> bool:
        def active(number, s):
            out = [[] for _ in s.heights]
            out[0].append((force, 0.0, x, z))
            return out

        [o] = toppling_results(slope, joints, TopplingOptions(active=active))["orientations"]
        return o["upslope_toppling"]

    low, high = 0.0, 1e7
    assert not warned(low) and warned(high) and by_hand(high) > 0.0 > by_hand(low)
    for _ in range(60):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if by_hand(middle) <= 0.0 else (low, middle)
    assert not warned(low * (1.0 - 1e-6)) and warned(high * (1.0 + 1e-6))
