# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 007, RF-15, RF-16, RF-25, RF-26: the water of the toppling, joint by joint (decisions 2 and 3), against
forces worked by hand and the toppling problem 11 of the verification manuals of slopes and of toppling (the
programs of reference are not named: rule 9; their installed model gives the geometry, written here in numbers)."""

from __future__ import annotations

import math
from dataclasses import replace

from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results
from ogr_suprablock.core.toppling.geometry import EQUAL_AREA, toppling_section
from ogr_suprablock.core.water.model import (
    CUSTOM_PRESSURE,
    ELEVATION,
    WATER_SURFACE,
    Groundwater,
    Ponded,
    Water,
)
from ogr_suprablock.core.water.toppling import toppling_water

from test_toppling_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS, prop, toppling_joints

#: a slope of vertical toppling joints (α = 0: the frame of the blocks is x, z): face 70°, H 10 m, overall base 20°,
#: horizontal upper face, joints every 2 m
VERTICAL = Slope(face=SlopeFace(70.0, 180.0, 10.0, False, False, 20.0), upper_face=UpperFace(0.0, 180.0, True, 7.5),
                 base=Base(20.0), material=Material(25.0))
GAMMA = 9.81


def _section(slope=VERTICAL, dip=90.0, spacing=2.0):
    return toppling_section(slope, slope_geometry(slope), 1, dip, spacing, EQUAL_AREA)


def _forces(water, section, joint=None, base=None):
    joint = joint or prop("p1")
    base = base or prop("p2")
    return toppling_water(water, section, joint, base)


def _by_face(forces):
    return {f.face: f for f in forces}


def _trapezoid(p0, p1, length):
    return 0.5 * (p0 + p1) * length


# ------------------------------------------------------------ T6: the forces of a block, by hand


def test_the_water_of_a_block_by_hand():
    """RF-15, decision 2: with the level 6 m above the toe (section z), block 1 (x from 2 to 4, base at b) takes on its
    rear face γ h²/2 with h = 6 − b, against x; on its front face, the joint with the toe block, the water only to
    the top of their contact (the toe's top), γ (top₀ − b)²/2 along x; on its base, the trapezoid between γ (top₀ −
    b) and γ (6 − b), upwards."""

    section = _section()
    b = section.step
    level = 6.0 - section.height  # from the origin, which is H above the toe
    assert section.base_angle == 0.0 and section.top(0) > b and section.top(1) > 6.0 and section.top(2) > 6.0
    blocks = _forces(Water(groundwater=Groundwater(ELEVATION, level)), section)
    one = _by_face(blocks[1])
    rear, front, base = one["rear"], one["front"], one["base"]
    h = 6.0 - b
    assert math.isclose(rear.fx, -GAMMA * h * h / 2) and math.isclose(rear.fz, 0.0, abs_tol=1e-9)
    assert math.isclose(rear.z, b + h / 3) and math.isclose(rear.x, 4.0)
    h0 = section.top(0) - b
    assert math.isclose(front.fx, GAMMA * h0 * h0 / 2) and math.isclose(front.x, 2.0)
    assert math.isclose(base.fz, _trapezoid(GAMMA * h0, GAMMA * h, 2.0)) and math.isclose(base.fx, 0.0, abs_tol=1e-9)
    assert math.isclose(base.x, 2.0 + 2.0 * (GAMMA * h0 + 2 * GAMMA * h) / (3 * (GAMMA * h0 + GAMMA * h)))


def test_the_base_of_the_toe_is_nil_at_its_front_and_the_two_faces_of_a_joint_push_apart():
    """RF-15: the water leaves through the slope face at the toe: its base goes from 0 at its front corner; the two
    faces of a joint are pushed away from each other."""

    section = _section()
    blocks = _forces(Water(groundwater=Groundwater(ELEVATION, 6.0 - section.height)), section)
    toe = _by_face(blocks[0])
    assert "front" not in toe and toe["base"].fz > 0.0
    assert math.isclose(toe["base"].x, 2.0 * 2.0 / 3.0)  # a triangle from 0 at x = 0: its centre at 2/3
    assert toe["rear"].fx < 0.0 < _by_face(blocks[1])["front"].fx


def test_a_surface_above_the_slope_fills_the_joints_to_the_top_of_their_contacts():
    """RF-15, decision 2: «the maximum water level within the toppling joints»: a level far above the slope gives the
    same forces as one just at the top of every contact, and no ponded water."""

    section = _section()
    high = _forces(Water(groundwater=Groundwater(ELEVATION, 1000.0)), section)
    surface = _forces(Water(groundwater=Groundwater(WATER_SURFACE), phreatic_surface=((-50.0, 500.0), (50.0, 500.0))),
                      section)
    for one, other in zip(high, surface):
        assert [(f.face, round(f.fx, 9), round(f.fz, 9)) for f in one] == \
            [(f.face, round(f.fx, 9), round(f.fz, 9)) for f in other]
    assert all(f.face in ("front", "rear", "base") for block in high for f in block)


def test_the_ponded_water_loads_the_free_faces_and_fills_the_joints_below_it():
    """RF-16, decision 3: dry joints, the pond 4 m above the toe: the top of the toe block (below it) is loaded down,
    its front face along x; a joint whose top is under the pond takes its pressure; one above it does not."""

    section = _section()
    water = Water(ponded=Ponded(True, 4.0 - section.height, GAMMA))
    blocks = _forces(water, section)
    toe = _by_face(blocks[0])
    assert toe["top"].fz < 0.0 and toe["front"].fx > 0.0
    assert toe["rear"].fx < 0.0  # the joint of the toe and block 1: its top (the toe's) is under the pond
    high = next(i for i in range(len(section.heights)) if section.base_level(i) > 4.0)
    assert blocks[high] == []  # all of it above the pond, its joints dry


def test_a_custom_pressure_acts_on_the_contacts_and_the_bases():
    """RF-15: with custom pressure, that of the property of the joint on the wet part of each joint and that of the
    property of the base on the bases, constant."""

    section = _section()
    blocks = _forces(Water(groundwater=Groundwater(CUSTOM_PRESSURE)), section,
                     replace(prop("p1"), water_pressure=10.0), replace(prop("p2"), water_pressure=4.0))
    one = _by_face(blocks[1])
    contact = min(section.top(1), section.top(2)) - section.base_level(1)
    assert math.isclose(one["rear"].fx, -10.0 * contact) and math.isclose(one["base"].fz, 4.0 * 2.0)


def test_a_property_without_water_keeps_its_faces_dry():
    """RF-12: the joint property unticked keeps the sides dry, the base property the bases."""

    section = _section()
    water = Water(groundwater=Groundwater(ELEVATION, 6.0 - section.height))
    sides_dry = _forces(water, section, replace(prop("p1"), apply_water=False))
    assert all(f.face == "base" for block in sides_dry for f in block)
    bases_dry = _forces(water, section, base=replace(prop("p2"), apply_water=False))
    assert all(f.face != "base" for block in bases_dry for f in block)


# ------------------------------------------------------------ T6: in the analysis


def test_every_datum_moves_the_factor_of_safety_of_the_toppling():
    """Rule 7: Hu, γw, the elevation, the ponded water and the boxes of the properties change the FS of tutorial 1."""

    def fs(water, joints=TUTORIAL_1_JOINTS):
        return toppling_results(TUTORIAL_1, joints, TopplingOptions(water=water))["min_fs"]

    base = Water(groundwater=Groundwater(ELEVATION, -12.0))
    reference = fs(base)
    assert abs(reference - fs(Water())) > 1e-3
    for water in (replace(base, groundwater=Groundwater(ELEVATION, -12.0, 9.81, 0.5)),
                  replace(base, groundwater=Groundwater(ELEVATION, -12.0, 15.0, 1.0)),
                  replace(base, groundwater=Groundwater(ELEVATION, -14.0, 9.81, 1.0)),
                  replace(base, ponded=Ponded(True, -12.0, 9.81))):
        assert abs(fs(water) - reference) > 1e-3, water
    joints = TUTORIAL_1_JOINTS
    dry_props = replace(joints, properties=tuple(replace(p, apply_water=False) for p in joints.properties))
    assert fs(base, dry_props) == fs(Water())


def test_the_result_gives_the_water_forces_of_each_block():
    """RF-25: each block its water forces with their face and their point in the section; the water of the analysis;
    and the ponded water favourable when it pushes the blocks into the slope (RF-26)."""

    data = toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS,
                            TopplingOptions(water=Water(Ponded(True, -15.0, 9.81), Groundwater(ELEVATION, -12.0))))
    [orientation] = data["orientations"]
    toe = orientation["blocks"][0]
    faces = {f["face"] for f in toe["water_forces"]}
    assert {"rear", "base", "top", "front"} <= faces
    assert all(len(f["force"]) == 2 and len(f["point"]) == 2 for f in toe["water_forces"])
    assert data["water"]["ponded"]["apply"] is True and "ponded_water" in orientation["favourable"]


# ------------------------------------------------------------ T6: problem 11 (Goodman and Bray, modified)


#: problem 11: example 1 of Goodman and Bray with the joints full of water, the blocks by equal area; the installed
#: model takes the unit weight of the water as 1 kN/m³ (the 1 t/m³ of the model of the toppling program read in kN:
#: decision 2); its phreatic surface, drawn at the tops of the contacts
PROBLEM_11 = Slope(face=SlopeFace(56.6, 180.0, 92.5, False, False, 100.0), upper_face=UpperFace(4.0, 180.0, True, 7.5),
                   base=Base(35.8), material=Material(25.0))
PROBLEM_11_JOINTS = toppling_joints(((60.0, 0.0),), 10.0, prop("p1", 0.0, 38.15))
PROBLEM_11_SURFACE = ((-60.992519795249549, -92.500014334051272), (-53.583980355787055, -85.332022613331233),
                      (2.2500680644564461, -2.040277092223846), (68.843975178538585, 2.6157419566124704),
                      (78.102853862889091, 6.5788516113011859))


def _problem_11(water):
    return toppling_results(PROBLEM_11, PROBLEM_11_JOINTS, TopplingOptions(water=water))["min_fs"]


def test_problem_11_with_the_joints_full_of_water():
    """The verification manuals of slopes and of toppling: FS 0.972 with the joints full (100 % fill of the toppling
    program; ±0.0005) and with the drawn surface of the installed model (±0.0015: our level is where it cuts each
    joint); with the real water, 2.5 and 1 t/m³ of the toppling program, 0.79 (±0.005)."""

    full = Water(groundwater=Groundwater(ELEVATION, 1000.0, 1.0, 1.0))
    assert abs(_problem_11(full) - 0.972) < 5e-4, _problem_11(full)
    drawn = Water(groundwater=Groundwater(WATER_SURFACE, 0.0, 1.0, 1.0), phreatic_surface=PROBLEM_11_SURFACE)
    assert abs(_problem_11(drawn) - 0.972) < 1.5e-3, _problem_11(drawn)
    real = Water(groundwater=Groundwater(ELEVATION, 1000.0, 10.0, 1.0))
    assert abs(_problem_11(real) - 0.79) < 5e-3, _problem_11(real)
