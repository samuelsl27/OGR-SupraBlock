# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 007, RF-1 to RF-5, RF-13, RF-17: the water of the slope, its defaults and ranges, the water of each
joint property, the ``water`` section of the project file and its format version 7."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from _fakes import UNIT_KEYS, analyses

from ogr_suprablock.core.joints.model import JointProperty, check_property
from ogr_suprablock.core.joints.section import JOINTS
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.project.sections import SECTIONS
from ogr_suprablock.core.water.model import (
    CUSTOM_PRESSURE,
    DRY,
    ELEVATION,
    METHODS,
    PERCENT_FILLED,
    WATER_SURFACE,
    CrackWater,
    Groundwater,
    Ponded,
    Water,
    check_water,
    water_problems,
)
from ogr_suprablock.core.water.section import WATER

DATA = Path(__file__).resolve().parent / "data"


def _error(fn, *args) -> FieldError:
    try:
        fn(*args)
    except FieldError as error:
        return error
    raise AssertionError("no error")


# ------------------------------------------------------------ T1: data, defaults and ranges


def test_the_defaults_are_dry_with_the_water_of_the_metric_systems():
    """RF-1, RF-2: dry, no ponded water, elevations 0, 9.81 kN/m³, Hu 1, the crack takes the groundwater, no
    surface."""

    water = Water()
    assert METHODS == (DRY, ELEVATION, WATER_SURFACE, CUSTOM_PRESSURE, PERCENT_FILLED)
    assert water.groundwater == Groundwater(DRY, 0.0, 9.81, 1.0)
    assert water.ponded == Ponded(False, 0.0, 9.81)
    assert water.tension_crack == CrackWater(True, 0.0)
    assert water.phreatic_surface == ()
    assert not water.has_joint_water() and not water.has_water()
    check_water(water)


def test_each_range_is_refused_by_its_path():
    """RF-3: unit weights greater than 0, Hu from 0 to 1, pressures not negative, elevations finite, a method of
    the list."""

    water = Water()
    for group, value, path in (
            (replace(water.groundwater, unit_weight=0.0), "groundwater", "model.water.groundwater.unit_weight"),
            (replace(water.groundwater, hu=1.5), "groundwater", "model.water.groundwater.hu"),
            (replace(water.groundwater, hu=-0.1), "groundwater", "model.water.groundwater.hu"),
            (replace(water.groundwater, elevation=float("nan")), "groundwater", "model.water.groundwater.elevation"),
            (replace(water.ponded, unit_weight=-9.81), "ponded", "model.water.ponded.unit_weight"),
            (replace(water.ponded, elevation=float("inf")), "ponded", "model.water.ponded.elevation"),
            (replace(water.tension_crack, pressure=-1.0), "tension_crack", "model.water.tension_crack.pressure")):
        error = _error(check_water, replace(water, **{value: group}))
        assert error.path == path, (path, error.path)
    error = _error(check_water, replace(water, groundwater=replace(water.groundwater, method="flooded")))
    assert error.said.code == "field.choice" and error.path == "model.water.groundwater.method"
    for hu in (0.0, 1.0):  # the ends are valid: dry and hydrostatic
        check_water(replace(water, groundwater=replace(water.groundwater, hu=hu)))


def test_a_phreatic_surface_needs_two_points_with_x_growing():
    """RF-3, RF-17: empty (no surface) or two points or more, each x greater than the one before."""

    water = Water()
    check_water(replace(water, phreatic_surface=((-10.0, -5.0), (15.0, -5.0))))
    error = _error(check_water, replace(water, phreatic_surface=((0.0, -5.0),)))
    assert error.said.code == "water.surface_points" and error.path == "model.water.phreatic_surface"
    error = _error(check_water, replace(water, phreatic_surface=((0.0, -5.0), (5.0, -4.0), (5.0, -3.0))))
    assert error.said.code == "water.surface_order" and error.path == "model.water.phreatic_surface[2][0]"
    error = _error(check_water, replace(water, phreatic_surface=((0.0, -5.0), (5.0, float("nan")))))
    assert error.said.code == "field.not_finite" and error.path == "model.water.phreatic_surface[1][1]"


def test_without_its_surface_the_surface_method_says_it_and_the_joints_are_dry():
    """RF-13: the method «water surface» without a surface computes the joints dry and says why."""

    water = replace(Water(), groundwater=Groundwater(WATER_SURFACE))
    assert not water.has_joint_water()
    [said] = water_problems(water)
    assert said.code == "water.no_surface"
    with_surface = replace(water, phreatic_surface=((0.0, -5.0), (1.0, -5.0)))
    assert with_surface.has_joint_water() and water_problems(with_surface) == ()
    assert replace(Water(), groundwater=Groundwater(ELEVATION)).has_joint_water()
    assert replace(Water(), groundwater=Groundwater(CUSTOM_PRESSURE)).has_joint_water()
    assert replace(Water(), ponded=Ponded(True)).has_water()


def test_a_joint_property_applies_the_groundwater_by_default_with_no_pressure():
    """RF-4: «Apply groundwater» ticked and a custom pressure of 0 kPa, never negative."""

    prop = JointProperty("p1", "P1", "#e69f00")
    assert prop.apply_water is True and prop.water_pressure == 0.0
    check_property(replace(prop, water_pressure=12.5), "model.joints.properties[0]")
    error = _error(check_property, replace(prop, water_pressure=-1.0), "model.joints.properties[0]")
    assert error.path == "model.joints.properties[0].water.pressure"


# ------------------------------------------------------------ T2: the section, the property in the file, format 7

TUTORIAL_3 = Water(Ponded(True, -10.0, 9.81), Groundwater(WATER_SURFACE, -5.0, 9.81, 1.0), CrackWater(True, 0.0),
                   ((-10.0, -5.0), (15.0, -5.0)))


def test_the_water_section_is_registered_after_the_joints_and_reads_back():
    """RF-5: the section ``water`` (since version 7), written in internal units and read back the same."""

    assert list(SECTIONS)[list(SECTIONS).index("joints") + 1] == "water" and WATER.since == 7
    written = WATER.write(TUTORIAL_3)
    assert written == {"ponded": {"apply": True, "elevation": -10.0, "unit_weight": 9.81, "enters_joints": False},
                       "groundwater": {"method": "water_surface", "elevation": -5.0, "unit_weight": 9.81, "hu": 1.0,
                                       "percent": 100.0, "peak": "mid_height"},  # R01-30 (format 18)
                       "tension_crack": {"apply": True, "pressure": 0.0},
                       "phreatic_surface": [[-10.0, -5.0], [15.0, -5.0]],
                       "distributions": {}}  # spec 012 (format 12)
    assert WATER.read(json.loads(json.dumps(written)), "model.water") == TUTORIAL_3
    assert WATER.default() == Water()


def test_a_wrong_field_of_the_water_is_refused_by_its_path():
    written = WATER.write(TUTORIAL_3)
    for change, path in ((lambda w: w["groundwater"].update(hu=2.0), "model.water.groundwater.hu"),
                         (lambda w: w["groundwater"].update(method="wet"), "model.water.groundwater.method"),
                         (lambda w: w["ponded"].update(apply="yes"), "model.water.ponded.apply"),
                         (lambda w: w["ponded"].update(depth=3.0), "model.water.ponded.depth"),
                         (lambda w: w.update(phreatic_surface=[[0.0, 1.0, 2.0]]), "model.water.phreatic_surface[0]"),
                         (lambda w: w.update(phreatic_surface=[[5.0, 1.0], [5.0, 2.0]]),
                          "model.water.phreatic_surface[1][0]")):
        data = json.loads(json.dumps(written))
        change(data)
        assert _error(WATER.read, data, "model.water").path == path, path


def test_the_fingerprint_leaves_out_what_the_method_does_not_use():
    """What does not change a result is not in the fingerprint of the model: the elevation without «elevation»,
    the surface without «water surface», γw and Hu when dry or with custom pressure, the pressure of the crack
    without custom pressure, the ponded water unticked; what the method uses is in."""

    project = default_project("metric_kpa")
    base = model_fingerprint(project)

    def changed(water: Water) -> bool:
        return model_fingerprint(project.with_section("water", water)) != base

    dry = Water()
    assert not changed(replace(dry, groundwater=replace(dry.groundwater, elevation=-3.0, unit_weight=10.0, hu=0.5)))
    assert not changed(replace(dry, phreatic_surface=((0.0, 0.0), (1.0, 0.0))))
    assert not changed(replace(dry, ponded=replace(dry.ponded, elevation=-3.0, unit_weight=20.0)))
    assert not changed(replace(dry, tension_crack=replace(dry.tension_crack, pressure=5.0)))
    assert changed(replace(dry, groundwater=replace(dry.groundwater, method=ELEVATION)))
    assert changed(replace(dry, ponded=replace(dry.ponded, apply=True)))
    surface = replace(dry, groundwater=Groundwater(WATER_SURFACE), phreatic_surface=((0.0, 0.0), (1.0, 0.0)))
    other = replace(surface, phreatic_surface=((0.0, 0.0), (1.0, 1.0)))
    assert model_fingerprint(project.with_section("water", surface)) != \
        model_fingerprint(project.with_section("water", other))


def test_the_water_of_each_joint_property_is_written_with_it():
    """RF-4, RF-5: ``water: {apply, pressure}`` of each property, read back and refused by its path."""

    joints = default_project("metric_kpa").section("joints")
    prop = replace(joints.properties[0], apply_water=False, water_pressure=15.0)
    joints = replace(joints, properties=(prop,))
    written = JOINTS.write(joints)
    assert written["properties"][0]["water"] == {"apply": False, "pressure": 15.0}
    assert JOINTS.read(written, "model.joints").properties[0] == prop
    written["properties"][0]["water"]["pressure"] = -2.0
    assert _error(JOINTS.read, written, "model.joints").path == "model.joints.properties[0].water.pressure"


def test_the_files_of_earlier_versions_open_dry_with_the_water_applied_to_the_joints():
    """RF-5: versions 1 to 6 open converted (dry, every property with the water applied and no pressure);
    the sample of version 7 is the conversion of that of version 6 (spec 008 made version 8 the current one: both
    are converted to the same file)."""

    def opened(version: int):
        loaded = fileformat.from_bytes((DATA / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
        assert loaded.converted_from == version
        assert loaded.project.section("water") == Water()
        assert all(p.apply_water and p.water_pressure == 0.0 for p in loaded.project.section("joints").properties)

    for version in range(1, 6):
        opened(version)
    assert fileformat.CURRENT_VERSION == 30  # spec 015
    with analyses():  # the sample of version 6 was written with no analysis registered
        opened(6)
        seven = fileformat.from_bytes((DATA / "format_v7.ogrsb").read_bytes(), UNIT_KEYS)
        assert seven.converted_from == 7
        current = fileformat.to_bytes(seven.project, seven.results, "0.0.0", "0.0.0")
        old = fileformat.from_bytes((DATA / "format_v6.ogrsb").read_bytes(), UNIT_KEYS)
        assert fileformat.to_bytes(old.project, old.results, "0.0.0", "0.0.0") == current
