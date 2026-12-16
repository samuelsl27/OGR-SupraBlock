# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 008, RF-1 to RF-3, RF-7 to RF-9, RF-15, RF-16: the loads of the slope, their defaults and ranges, the
``loads`` section of the project file and its format version 8."""

from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path

import numpy as np
from _fakes import UNIT_KEYS, analyses

from ogr_suprablock.core.loads.model import (
    DIRECTIONS,
    PASSIVE,
    SLOPE,
    TREND_PLUNGE,
    UPPER_FACE,
    VECTOR,
    FacePressure,
    Loads,
    PointLoad,
    Seismic,
    check_loads,
    direction,
)
from ogr_suprablock.core.loads.section import LOADS
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.project.sections import SECTIONS

DATA = Path(__file__).resolve().parent / "data"

#: some loads of every kind
SOME = Loads(slope_face=FacePressure(True, 225.0, 15.0, 30.0),
             upper_face=FacePressure(False, 10.0, 80.0, 5.0, PASSIVE, "permanent", "favourable"),
             seismic=Seismic(TREND_PLUNGE, 0.1, -0.05, 0.3303, 320.75, 0.0, (1.0, 0.0, 0.0)),
             point_loads=(PointLoad(168.0, 70.0, 180.0, UPPER_FACE, 0.0, 3.0, "permanent", "unfavourable"),
                          PointLoad(180.0, 0.0, 6000.0)),
             application=replace(Loads().application, sliding=0.9))


def _error(fn, *args) -> FieldError:
    try:
        fn(*args)
    except FieldError as error:
        return error
    raise AssertionError("no error")


# ------------------------------------------------------------ T1: data, defaults and ranges


def test_a_new_project_has_no_loads_and_the_ratio_0_75():
    """RF-1, RF-15, RF-16: no pressure ticked, the seismic load null in the direction of the slope, no point load,
    the ratio of the point of application 0.75; a new load is variable and neutral (decision 2)."""

    loads = Loads()
    assert not loads.slope_face.apply and not loads.upper_face.apply
    assert loads.slope_face.model == "active" and (loads.slope_face.action, loads.slope_face.effect) == (
        "variable", "neutral")
    assert loads.seismic.direction == SLOPE and DIRECTIONS == (SLOPE, TREND_PLUNGE, VECTOR)
    assert loads.point_loads == () and loads.application.sliding == 0.75
    assert (PointLoad().action, PointLoad().effect, PointLoad().face) == ("variable", "neutral", "slope_face")
    assert not loads.has_forces() and loads.seismic.is_null()
    check_loads(loads)


def test_each_range_is_refused_by_its_path():
    """RF-2: a trend outside 0–360°, a plunge outside ±90°, a negative pressure, magnitude or height, a ratio
    outside 0.5–1, a coefficient not finite, a choice not in its list."""

    for loads, path in (
            (replace(SOME, slope_face=replace(SOME.slope_face, trend=361.0)), "model.loads.pressure.slope_face.trend"),
            (replace(SOME, upper_face=replace(SOME.upper_face, plunge=-91.0)), "model.loads.pressure.upper_face.plunge"),
            (replace(SOME, slope_face=replace(SOME.slope_face, pressure=-1.0)),
             "model.loads.pressure.slope_face.pressure"),
            (replace(SOME, slope_face=replace(SOME.slope_face, model="both")), "model.loads.pressure.slope_face.model"),
            (replace(SOME, seismic=replace(SOME.seismic, coefficient=math.inf)), "model.loads.seismic.coefficient"),
            (replace(SOME, seismic=replace(SOME.seismic, vector=(0.0, math.nan, 0.0))), "model.loads.seismic.vector[1]"),
            (replace(SOME, seismic=replace(SOME.seismic, direction="up")), "model.loads.seismic.direction"),
            (replace(SOME, point_loads=(SOME.point_loads[0], replace(SOME.point_loads[1], magnitude=-5.0))),
             "model.loads.point_loads[1].magnitude"),
            (replace(SOME, point_loads=(replace(SOME.point_loads[0], height_below_crest=-1.0),)),
             "model.loads.point_loads[0].height_below_crest"),
            (replace(SOME, point_loads=(replace(SOME.point_loads[0], effect="bad"),)),
             "model.loads.point_loads[0].effect"),
            (replace(SOME, application=replace(SOME.application, sliding=0.4)), "model.loads.application.sliding"),
            (replace(SOME, application=replace(SOME.application, sliding=1.01)), "model.loads.application.sliding")):
        assert _error(check_loads, loads).path == path, path


def test_negative_coefficients_are_accepted_and_act_the_other_way():
    """RF-8, «Casos límite»: a negative coefficient acts in the opposite sense."""

    facing = np.array([0.0, -1.0, 0.0])
    seismic = Seismic(SLOPE, -0.2, -0.1)
    check_loads(replace(Loads(), seismic=seismic))
    assert np.allclose(seismic.acceleration(facing), [0.0, 0.2, 0.1])


def test_the_three_ways_of_giving_the_direction_of_the_seismic_load():
    """RF-8, RF-9: the slope direction (horizontal out of the slope, vertical downwards), the trend and plunge, the
    vector normalised; a null vector is no seismic load."""

    facing = np.array([math.sqrt(0.5), math.sqrt(0.5), 0.0])
    assert np.allclose(Seismic(SLOPE, 0.1, 0.05).acceleration(facing), [0.1 * facing[0], 0.1 * facing[1], -0.05])
    assert np.allclose(Seismic(TREND_PLUNGE, coefficient=0.3, trend=90.0, plunge=30.0).acceleration(facing),
                       [0.3 * math.cos(math.radians(30.0)), 0.0, -0.3 * math.sin(math.radians(30.0))])
    assert np.allclose(Seismic(VECTOR, coefficient=0.2, vector=(0.0, 3.0, -4.0)).acceleration(facing),
                       [0.0, 0.12, -0.16])
    null = Seismic(VECTOR, coefficient=0.2, vector=(0.0, 0.0, 0.0))
    assert null.is_null() and np.allclose(null.acceleration(facing), 0.0)
    assert np.allclose(direction(180.0, 0.0), [0.0, -1.0, 0.0]) and np.allclose(direction(0.0, 90.0), [0.0, 0.0, -1.0])


# ------------------------------------------------------------ T2: the section and format 8


def test_the_loads_section_is_registered_after_the_water_and_reads_back():
    """RF-3: the section ``loads`` (since version 8; the support of spec 009 comes after it), written in internal
    units and read back the same."""

    keys = list(SECTIONS)
    assert keys.index("loads") == keys.index("water") + 1 and LOADS.since == 8
    written = LOADS.write(SOME)
    assert written["pressure"]["slope_face"] == {"apply": True, "trend": 225.0, "plunge": 15.0, "pressure": 30.0,
                                                 "model": "active", "action": "variable", "effect": "neutral",
                                                 "orientation": "trend_plunge"}  # R01-25 (format 20)
    assert written["seismic"]["vector"] == [1.0, 0.0, 0.0] and written["application"] == {"sliding": 0.9, "shearing": 0.75,
                                                                                         "flexural": 0.9}  # spec 018
    assert written["point_loads"][0]["face"] == "upper_face"
    assert LOADS.read(json.loads(json.dumps(written)), "model.loads") == SOME
    assert LOADS.default() == Loads()


def test_a_wrong_field_of_the_loads_is_refused_by_its_path():
    written = LOADS.write(SOME)
    for change, path in ((lambda w: w["pressure"]["slope_face"].update(apply="yes"),
                          "model.loads.pressure.slope_face.apply"),
                         (lambda w: w["pressure"].update(side={}), "model.loads.pressure.side"),
                         (lambda w: w["seismic"].update(vector=[1.0, 2.0]), "model.loads.seismic.vector"),
                         (lambda w: w["point_loads"][1].update(colour="red"), "model.loads.point_loads[1].colour"),
                         (lambda w: w.update(point_loads={}), "model.loads.point_loads"),
                         (lambda w: w["application"].update(sliding=2.0), "model.loads.application.sliding")):
        data = json.loads(json.dumps(written))
        change(data)
        assert _error(LOADS.read, data, "model.loads").path == path, path


def test_the_fingerprint_leaves_out_what_no_result_uses():
    """A pressure unticked and the data of the ways of the seismic load not chosen are not in the fingerprint of
    the model; what is used is."""

    project = default_project("metric_kpa")
    base = model_fingerprint(project)

    def changed(loads: Loads) -> bool:
        return model_fingerprint(project.with_section("loads", loads)) != base

    none = Loads()
    assert not changed(replace(none, slope_face=replace(none.slope_face, pressure=30.0, trend=12.0)))
    assert not changed(replace(none, seismic=replace(none.seismic, coefficient=0.3, trend=20.0, vector=(1, 0, 0))))
    assert changed(replace(none, slope_face=replace(none.slope_face, apply=True)))
    assert changed(replace(none, seismic=replace(none.seismic, horizontal=0.1)))
    assert changed(replace(none, point_loads=(PointLoad(),)))
    assert changed(replace(none, application=replace(none.application, sliding=0.8)))


def test_the_merged_change_is_read_again_whole():
    """RF-23: a change in part is checked as a file is."""

    loads = LOADS.merged(Loads(), {"pressure": {"upper_face": {"apply": True, "pressure": 90.0}},
                                   "seismic": {"horizontal": 0.4}})
    assert loads.upper_face.apply and loads.upper_face.pressure == 90.0 and loads.seismic.horizontal == 0.4
    assert _error(LOADS.merged, Loads(), {"seismic": {"plunge": 120.0}}).path == "loads.seismic.plunge"


def test_the_files_of_earlier_versions_open_without_loads():
    """RF-3: versions 1 to 7 open converted, without loads; the sample of version 8 is the conversion of that of
    version 7 (from spec 009 it opens converted to version 9)."""

    for version in range(1, 6):
        loaded = fileformat.from_bytes((DATA / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
        assert loaded.converted_from == version and loaded.project.section("loads") == Loads()
    assert fileformat.CURRENT_VERSION >= 8
    with analyses():  # the samples of versions 6 and 7 were written with no analysis registered
        for version in (6, 7):
            loaded = fileformat.from_bytes((DATA / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
            assert loaded.converted_from == version and loaded.project.section("loads") == Loads()
        eight = fileformat.from_bytes((DATA / "format_v8.ogrsb").read_bytes(), UNIT_KEYS)
        assert eight.converted_from == 8 and eight.project.section("loads") == Loads()
        seven = fileformat.from_bytes((DATA / "format_v7.ogrsb").read_bytes(), UNIT_KEYS)
        assert fileformat.to_bytes(seven.project, seven.results, "0.0.0", "0.0.0") == \
            fileformat.to_bytes(eight.project, eight.results, "0.0.0", "0.0.0")
