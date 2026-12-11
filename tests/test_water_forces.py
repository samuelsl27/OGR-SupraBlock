# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 007, RF-6 to RF-14, RF-17: the pressure of each method at any point, the cut of a face by the points
of the phreatic surface, and the water force on the faces of a block, against closed solutions."""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
from ogr_coreblock.design import FACTORS, NONE, DesignStandard
from ogr_coreblock.geometry import BlockLayout, FaceKind, block

from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Slope, SlopeFace, TensionCrack, UpperFace
from ogr_suprablock.core.water.blocks import block_water
from ogr_suprablock.core.water.model import (
    CUSTOM_PRESSURE,
    DRY,
    ELEVATION,
    WATER_SURFACE,
    CrackWater,
    Groundwater,
    Ponded,
    Water,
)
from ogr_suprablock.core.water.pressure import (
    cut_by_surface,
    groundwater_nominal,
    ponded_nominal,
    pressure_at,
    section_x,
)
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

#: a slope facing south (its back is north, +y), with the origin raised 100 m: elevations are from it
SLOPE = Slope(origin=(3.0, 7.0, 100.0), face=SlopeFace(70.0, 180.0, 20.0), upper_face=UpperFace(0.0, 180.0))
GEOMETRY = slope_geometry(SLOPE)


def _water(method=ELEVATION, elevation=-5.0, hu=1.0, unit_weight=9.81, surface=(), ponded=None):
    return Water(ponded=ponded or Ponded(), groundwater=Groundwater(method, elevation, unit_weight, hu),
                 phreatic_surface=tuple(surface))


# ------------------------------------------------------------ T3: the pressure at any point


def test_the_section_x_is_the_horizontal_distance_behind_the_origin():
    """RF-17: x grows into the slope, perpendicular to the crest, from the origin; the height does not count."""

    points = np.array([[3.0, 7.0, 0.0], [3.0, 17.0, 50.0], [-40.0, 2.0, 100.0]])
    assert np.allclose(section_x(SLOPE, GEOMETRY, points), [0.0, 10.0, -5.0])


def test_by_elevation_the_pressure_is_hydrostatic_below_the_level_from_the_origin():
    """RF-9: u = Hu γw (zw − z), zw from the elevation of the origin; nominal (negative above the level), Hu and γw
    scale it."""

    points = np.array([[3.0, 7.0, 85.0], [3.0, 7.0, 95.0], [3.0, 7.0, 99.0]])
    assert np.allclose(groundwater_nominal(_water(), SLOPE, GEOMETRY, points), [98.1, 0.0, -39.24])
    assert np.allclose(groundwater_nominal(_water(hu=0.5, unit_weight=10.0), SLOPE, GEOMETRY, points),
                       [50.0, 0.0, -20.0])
    assert groundwater_nominal(_water(DRY), SLOPE, GEOMETRY, points) is None
    assert groundwater_nominal(_water(CUSTOM_PRESSURE), SLOPE, GEOMETRY, points) is None


def test_a_horizontal_surface_is_the_elevation_and_beyond_its_points_it_goes_on_flat():
    """RF-10, RF-17: the surface at the elevation gives the same pressure; outside its first and last points it is
    extended horizontally; between them, linear."""

    points = np.array([[3.0, 7.0 + y, z] for y, z in ((-50.0, 85.0), (0.0, 90.0), (5.0, 92.0), (80.0, 70.0))])
    flat = _water(WATER_SURFACE, surface=((-10.0, -5.0), (15.0, -5.0)))
    assert np.allclose(groundwater_nominal(flat, SLOPE, GEOMETRY, points),
                       groundwater_nominal(_water(), SLOPE, GEOMETRY, points))
    sloping = _water(WATER_SURFACE, surface=((0.0, -10.0), (10.0, 0.0)), hu=1.0)
    # x = −50 (before the first point: −10), 0 (−10), 5 (−5), 80 (after the last: 0)
    expected = 9.81 * (np.array([90.0, 90.0, 95.0, 100.0]) - points[:, 2])
    assert np.allclose(groundwater_nominal(sloping, SLOPE, GEOMETRY, points), expected)
    assert groundwater_nominal(_water(WATER_SURFACE), SLOPE, GEOMETRY, points) is None  # no surface: dry (RF-13)


def test_the_ponded_water_has_its_own_unit_weight_and_no_hu():
    """RF-6, RF-8: γp (zp − z), never Hu."""

    points = np.array([[3.0, 7.0, 80.0], [3.0, 7.0, 95.0]])
    water = _water(hu=0.2, ponded=Ponded(True, -10.0, 20.0))
    assert np.allclose(ponded_nominal(water, SLOPE, points), [200.0, -100.0])
    assert ponded_nominal(_water(), SLOPE, points) is None


def test_the_pressure_at_points_is_never_negative():
    """RF-12, RF-24: what the API gives for the contours: both pressures cut at zero; None where a method gives
    none at a point (dry or custom pressure for the joints, no ponded water)."""

    points = np.array([[3.0, 7.0, 80.0], [3.0, 7.0, 99.0]])
    got = pressure_at(_water(ponded=Ponded(True, -10.0, 9.81)), SLOPE, GEOMETRY, points)
    assert np.allclose(got["groundwater"], [147.15, 0.0]) and np.allclose(got["ponded"], [98.1, 0.0])
    got = pressure_at(_water(CUSTOM_PRESSURE), SLOPE, GEOMETRY, points)
    assert got["groundwater"] is None and got["ponded"] is None


def test_a_face_is_cut_by_the_vertical_planes_of_the_points_of_the_surface():
    """Decision 9: a face that crosses points of the surface is cut into convex pieces between them, of the same
    area; a face that only touches a cut, or lies on it, is not cut."""

    back = np.array(GEOMETRY.back_vector)
    origin = np.array(SLOPE.origin)
    # a vertical rectangle from x = −4 to x = 6 behind the origin, 10 m high
    square = np.array([[3.0, 7.0 - 4.0, 90.0], [3.0, 7.0 + 6.0, 90.0], [3.0, 7.0 + 6.0, 100.0],
                       [3.0, 7.0 - 4.0, 100.0]])
    pieces = cut_by_surface(square, back, origin, (-10.0, 0.0, 2.0, 6.0, 20.0))
    assert len(pieces) == 3
    spans = sorted((round(float(section_x(SLOPE, GEOMETRY, p).min()), 9),
                    round(float(section_x(SLOPE, GEOMETRY, p).max()), 9)) for p in pieces)
    assert spans == [(-4.0, 0.0), (0.0, 2.0), (2.0, 6.0)]

    def area(polygon):
        return 0.5 * np.linalg.norm(np.cross(polygon - polygon[0], np.roll(polygon, -1, axis=0) - polygon[0]).sum(0))

    assert math.isclose(sum(area(p) for p in pieces), area(square))
    on_a_cut = np.array([[3.0, 7.0, 90.0], [4.0, 7.0, 90.0], [4.0, 7.0, 100.0], [3.0, 7.0, 100.0]])
    assert len(cut_by_surface(on_a_cut, back, origin, (-10.0, 0.0, 20.0))) == 1
    assert len(cut_by_surface(square, back, origin, (-10.0, 20.0))) == 1  # no point inside it


# ------------------------------------------------------------ T4: the water force on the faces of a block

#: a box 2 m long (x), 1 m wide (y), 1 m high (z), at the origin: its faces with the roles of a wedge
BOX_ROLES = ("joint_1", "face", "side_1", "side_2", "upper_face", "basal", "tension_crack")
BOX_KINDS = (FaceKind.JOINT, FaceKind.FREE, FaceKind.CLIP, FaceKind.CLIP, FaceKind.FREE, FaceKind.JOINT,
             FaceKind.CLIP)
FLAT = Slope()  # origin at 0 m
FLAT_GEOMETRY = slope_geometry(FLAT)


def _box():
    """x ≤ 2 (joint 1), −x ≤ 0 (the slope face), y ≤ 1 and −y ≤ 0 (sides), z ≤ 1 (upper face), −z ≤ 0 (basal joint),
    and a crack x ≤ 2.5 that does not cut it (no face)."""

    normals = np.array([[[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1], [1, 0, 0]]], float)
    ds = np.array([[2.0, 0.0, 1.0, 0.0, 1.0, 0.0, 2.5]])
    return block(normals, ds, BlockLayout(BOX_KINDS))


def _box_water(water, apply=(True, True), pressures=(0.0, 0.0)):
    result = _box()
    apply_array = np.zeros((1, len(BOX_ROLES)), bool)
    pressure_array = np.zeros((1, len(BOX_ROLES)))
    for role, on, p in zip(("joint_1", "basal"), apply, pressures):
        apply_array[0, BOX_ROLES.index(role)] = on
        pressure_array[0, BOX_ROLES.index(role)] = p
    return block_water(water, FLAT, FLAT_GEOMETRY, BOX_ROLES, result, apply_array, pressure_array)


def test_a_vertical_face_under_the_level_takes_the_hydrostatic_force_into_the_block():
    """Closed solution: the joint x = 2, 1 m wide and 1 m high, with the level at its top: U = γw b h²/2 = 4.905 kN
    against its outward normal, through h/3 of its base; the basal joint under 1 m of water: 9.81 kN up. Hu and γw
    scale it (RF-9)."""

    water = _water(ELEVATION, elevation=1.0)
    got = _box_water(water, apply=(True, False))
    j1 = BOX_ROLES.index("joint_1")
    assert np.isclose(got.joint_force[0, j1], 4.905) and np.allclose(got.total[0], [-4.905, 0.0, 0.0])
    assert np.isclose(got.joint_pressure[0, j1], 4.905 / 1.0)
    both = _box_water(water)
    assert np.allclose(both.total[0], [-4.905, 0.0, 9.81 * 2.0])
    half = _box_water(_water(ELEVATION, elevation=1.0, hu=0.5, unit_weight=10.0))
    assert np.allclose(half.total[0], [-2.5, 0.0, 10.0])


def test_a_surface_at_the_level_gives_the_force_of_the_elevation():
    """RF-10: the surface at the elevation, with points inside and outside the block, gives the same force."""

    by_elevation = _box_water(_water(ELEVATION, elevation=0.6))
    surface = _water(WATER_SURFACE, surface=((-30.0, 0.6), (0.3, 0.6), (1.1, 0.6), (40.0, 0.6)))
    assert np.allclose(_box_water(surface).total, by_elevation.total)
    assert np.allclose(_box_water(surface).joint_force, by_elevation.joint_force)


def test_a_custom_pressure_acts_on_the_whole_face_and_the_crack_takes_its_own():
    """RF-11: p · A, without Hu nor γw; the crack, when it is a face, its own pressure."""

    got = _box_water(_water(CUSTOM_PRESSURE, hu=0.1), pressures=(10.0, 5.0))
    assert np.allclose(got.total[0], [-10.0, 0.0, 10.0])
    assert np.isclose(got.joint_pressure[0, BOX_ROLES.index("basal")], 5.0)


def test_a_property_or_a_crack_without_water_carries_none():
    """RF-12: «Apply groundwater» unticked in the property or in the crack: that face stays dry under the level."""

    water = _water(ELEVATION, elevation=1.0)
    assert np.allclose(_box_water(water, apply=(False, False)).total, 0.0)
    # the crack as the face x = 2 instead of joint 1
    roles = BOX_ROLES[:6] + ("tension_crack",)
    normals = np.array([[[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1], [1, 0, 0]]], float)
    result = block(normals, np.array([[2.5, 0.0, 1.0, 0.0, 1.0, 0.0, 2.0]]), BlockLayout(BOX_KINDS))
    none = np.zeros((1, 7), bool)
    wet = block_water(water, FLAT, FLAT_GEOMETRY, roles, result, none, np.zeros((1, 7)))
    assert np.allclose(wet.total[0], [-4.905, 0.0, 0.0])
    dry_crack = replace(water, tension_crack=CrackWater(False, 0.0))
    assert np.allclose(block_water(dry_crack, FLAT, FLAT_GEOMETRY, roles, result, none, np.zeros((1, 7))).total, 0.0)


def test_the_ponded_water_loads_the_free_faces_and_the_upper_face_above_the_crest():
    """RF-6, RF-7: the level 3 m over the origin loads the slope face (x = 0, 1 × 1 m, 2.5 m deep on average:
    24.525 kN into the block) and the upper face (2 × 1 m under 2 m: 39.24 kN down); not the joints, nor the sides
    (RF-7)."""

    got = _box_water(_water(DRY, ponded=Ponded(True, 3.0, 9.81)))
    assert np.allclose(got.ponded[0], [24.525, 0.0, -39.24]) and np.allclose(got.total[0], got.ponded[0])
    assert np.allclose(got.joint_force, 0.0)


# ------------------------------------------------------------ T5: the water in the wedge and the planar failure

BY_ELEVATION = Water(groundwater=Groundwater(ELEVATION, -5.0))


def _wedge_fs(water, joints=TUTORIAL_1_JOINTS, standard=NONE, slope=TUTORIAL_1):
    return wedge_results(slope, joints, WedgeOptions(water=water, standard=standard))["wedges"][0]["fs"]


def _planar(water, joints=TUTORIAL_1_JOINTS, slope=TUTORIAL_1):
    return planar_results(slope, joints, PlanarOptions(water=water))["blocks"][0]


def _with_property(joints, **water):
    prop = replace(joints.properties[0], **water)
    return replace(joints, properties=(prop,) + joints.properties[1:])


def test_every_datum_of_the_water_moves_the_factor_of_safety():
    """Rule 7: Hu, the unit weight, the elevation, the box of the property, the custom pressure, the ponded water and
    its unit weight, each changes the FS of the wedge of tutorial 1 (joints 1 and 3); dry is the FS without water."""

    base = _wedge_fs(BY_ELEVATION)
    assert _wedge_fs(Water()) == wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS)["wedges"][0]["fs"]
    for water in (replace(BY_ELEVATION, groundwater=Groundwater(ELEVATION, -5.0, 9.81, 0.5)),
                  replace(BY_ELEVATION, groundwater=Groundwater(ELEVATION, -5.0, 12.0, 1.0)),
                  replace(BY_ELEVATION, groundwater=Groundwater(ELEVATION, -8.0, 9.81, 1.0)),
                  replace(BY_ELEVATION, ponded=Ponded(True, -10.0, 9.81))):
        assert abs(_wedge_fs(water) - base) > 1e-3, water
    ponded = replace(BY_ELEVATION, ponded=Ponded(True, -10.0, 9.81))
    assert abs(_wedge_fs(replace(ponded, ponded=Ponded(True, -10.0, 18.0))) - _wedge_fs(ponded)) > 1e-3
    assert _wedge_fs(BY_ELEVATION, _with_property(TUTORIAL_1_JOINTS, apply_water=False)) == _wedge_fs(Water())
    custom = Water(groundwater=Groundwater(CUSTOM_PRESSURE))
    assert _wedge_fs(custom) == _wedge_fs(Water())  # no pressure in the property: as dry
    assert _wedge_fs(custom, _with_property(TUTORIAL_1_JOINTS, water_pressure=20.0)) < _wedge_fs(Water()) - 1e-3


def test_the_box_and_the_pressure_of_the_crack_move_the_factor_of_safety():
    """Rule 7, RF-11, RF-12: the crack of a planar block with water, ticked or not, and its custom pressure."""

    slope = replace(TUTORIAL_1, tension_crack=TensionCrack(True, 80.0, 45.0, 3.0))
    water = Water(groundwater=Groundwater(ELEVATION, -5.0))
    with_crack = _planar(water, slope=slope)
    assert with_crack["tension_crack"] and with_crack["water"]["tension_crack"] > 0.0
    dry_crack = _planar(replace(water, tension_crack=CrackWater(False, 0.0)), slope=slope)
    assert dry_crack["water"]["tension_crack"] == 0.0 and abs(dry_crack["fs"] - with_crack["fs"]) > 1e-3
    custom = Water(groundwater=Groundwater(CUSTOM_PRESSURE), tension_crack=CrackWater(True, 30.0))
    loaded = _planar(custom, slope=slope)
    assert abs(loaded["water"]["tension_crack_pressure"] - 30.0) < 1e-9
    assert abs(loaded["fs"] - _planar(Water(), slope=slope)["fs"]) > 1e-3


def test_the_water_factor_of_the_design_standard_multiplies_the_water():
    """RF-14, decision 10, rule 7: a standard of the user with the factor of the water pressure at 1.3 gives the FS
    of the water 1.3 times heavier (the other factors 1)."""

    factors = list(NONE.factors)
    factors[[f.key for f in FACTORS].index("water_pressure")] = 1.3
    standard = DesignStandard("Wet", tuple(factors))
    heavier = replace(BY_ELEVATION, groundwater=Groundwater(ELEVATION, -5.0, 9.81 * 1.3, 1.0))
    assert abs(_wedge_fs(BY_ELEVATION, standard=standard) - _wedge_fs(heavier)) < 1e-9
    assert abs(_wedge_fs(BY_ELEVATION, standard=standard) - _wedge_fs(BY_ELEVATION)) > 1e-3


def test_the_results_give_the_water_of_each_face_and_of_each_block():
    """RF-25: per face of the wedge its water force and mean pressure; per block the total, the crack and the ponded
    force; per planar block those of the plane; and the water it was computed with, with its problems (RF-13)."""

    water = replace(BY_ELEVATION, ponded=Ponded(True, -10.0, 9.81))
    data = wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS, WedgeOptions(water=water))
    wedge = data["wedges"][0]
    for face in wedge["faces"]:
        assert face["water_force"] > 0.0 and abs(face["water_force"] - face["water_pressure"] * face["area"]) < 1e-6
    assert len(wedge["water"]["total"]) == 3 and wedge["water"]["ponded"][2] < 0.0
    assert data["water"]["groundwater"]["method"] == "elevation" and data["water"]["ponded"]["apply"] is True
    planar = _planar(water)
    assert planar["water"]["joint"] > 0.0 and abs(planar["water"]["joint"] - planar["water"]["joint_pressure"]
                                                   * planar["areas"]["joint"]) < 1e-6
    missing = wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS, WedgeOptions(water=Water(groundwater=Groundwater(WATER_SURFACE))))
    assert [p["code"] for p in missing["water"]["problems"]] == ["water.no_surface"]
    assert missing["wedges"][0]["fs"] == wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS)["wedges"][0]["fs"]
