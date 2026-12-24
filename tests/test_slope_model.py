# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 002, RF-1, RF-2, RF-4, RF-8 to RF-11, RF-16, RF-21: the data of the slope, their defaults and
ranges, and the ``slope`` section of the project file."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from _fakes import UNIT_KEYS, analyses

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.fingerprint import document_fingerprint, model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.project.sections import SECTIONS
from ogr_suprablock.core.slope.model import FIELDS, Slope, check_slope
from ogr_suprablock.core.slope.section import SLOPE

DATA = Path(__file__).resolve().parent / "data"


def _error(fn, *args) -> FieldError:
    try:
        fn(*args)
    except FieldError as error:
        return error
    raise AssertionError("no error")


def _with(slope: Slope, group: str, **values) -> Slope:
    return replace(slope, **{group: replace(getattr(slope, group), **values)})


# ------------------------------------------------------------ T1: data, defaults and ranges


def test_the_defaults_are_those_of_the_default_project_of_spec_001():
    slope = Slope()
    assert slope.origin == (0.0, 0.0, 0.0)
    face = slope.face
    assert (face.dip, face.dip_direction, face.height, face.overhanging) == (65.0, 185.0, 15.0, False)
    assert (face.use_default_length, face.length) == (False, 25.0)
    upper = slope.upper_face
    assert (upper.dip, upper.dip_direction, upper.use_default_bench_width, upper.bench_width) == (0.0, 185.0, False,
                                                                                                   7.5)
    assert slope.base.inclination == 36.0
    crack = slope.tension_crack
    assert (crack.exists, crack.dip, crack.dip_direction, crack.distance) == (False, 70.0, 165.0, 0.0)
    assert (crack.use_minimum_area, crack.minimum_area) == (False, 0.01)
    assert slope.material.unit_weight == 26.0
    check_slope(slope)  # valid as it is


def test_each_value_out_of_range_is_refused_by_its_path_and_reason():
    cases = [
        ("face", "dip", 90.5, "must be from 0 to 90"),
        ("face", "dip", -1.0, "must be from 0 to 90"),
        ("face", "dip_direction", 360.5, "must be from 0 to 360"),
        ("face", "height", 0.0, "must be greater than 0"),
        ("face", "length", -3.0, "must be greater than 0"),
        ("upper_face", "dip", 91.0, "must be from 0 to 90"),
        ("upper_face", "dip_direction", -0.1, "must be from 0 to 360"),
        ("upper_face", "bench_width", 0.0, "must be greater than 0"),
        ("base", "inclination", 0.0, "must be greater than 0 and less than 90"),
        ("base", "inclination", 90.0, "must be greater than 0 and less than 90"),
        ("tension_crack", "dip", 95.0, "must be from 0 to 90"),
        ("tension_crack", "dip_direction", 400.0, "must be from 0 to 360"),
        ("tension_crack", "distance", -0.5, "must be 0 or greater"),
        ("tension_crack", "minimum_area", 0.0, "must be greater than 0"),
        ("material", "unit_weight", 0.0, "must be greater than 0"),
    ]
    for group, name, value, reason in cases:
        error = _error(check_slope, _with(Slope(), group, **{name: value}), "slope")
        assert error.path == f"slope.{group}.{name}", (group, name, error.path)
        assert reason in error.said.english, (group, name, error.said.english)


def test_a_hidden_value_is_still_checked_and_the_ends_of_the_ranges_are_valid():
    # a value kept beside an unticked box is a datum all the same: it comes back when ticked
    error = _error(check_slope, _with(Slope(), "face", use_default_length=True, length=0.0), "slope")
    assert error.path == "slope.face.length"
    for group, values in (("face", {"dip": 0.0, "dip_direction": 360.0}), ("face", {"dip": 90.0, "dip_direction": 0.0}),
                          ("tension_crack", {"distance": 0.0, "dip": 90.0}), ("upper_face", {"dip": 90.0})):
        check_slope(_with(Slope(), group, **values))


def test_a_non_finite_origin_is_refused():
    error = _error(check_slope, replace(Slope(), origin=(0.0, float("nan"), 0.0)), "slope")
    assert error.path == "slope.origin[1]" and error.said.code == "field.not_finite"


def test_every_field_of_the_table_is_a_field_of_its_group():
    slope = Slope()
    for group, fields in FIELDS.items():
        for field in fields:
            assert hasattr(getattr(slope, group), field.name), (group, field.name)


# ------------------------------------------------------------ T2: the section, its fingerprint and format 2


def test_the_section_comes_after_settings_and_reads_back_what_it_writes():
    assert list(SECTIONS)[:2] == ["settings", "slope"]
    slope = _with(_with(Slope(), "face", overhanging=True, dip=70.0), "tension_crack", exists=True)
    written = SLOPE.write(slope)
    # spec 012 adds the distributions of the data (format 12)
    assert list(written) == ["origin", "face", "upper_face", "base", "tension_crack", "material", "distributions",
                            "automatic_length", "crack_statistics"]  # R02-04, R02-25
    assert SLOPE.read(json.loads(json.dumps(written)), "model.slope") == slope
    whole = json.loads(json.dumps(SLOPE.write(Slope())))
    whole["face"]["height"] = 20  # a whole number is a number
    assert SLOPE.read(whole, "model.slope").face.height == 20.0


def test_an_unknown_missing_wrong_or_out_of_range_field_is_named_by_its_path():
    good = SLOPE.write(Slope())
    unknown = json.loads(json.dumps(good))
    unknown["face"]["colour"] = "red"
    assert _error(SLOPE.read, unknown, "model.slope").path == "model.slope.face.colour"
    missing = json.loads(json.dumps(good))
    del missing["upper_face"]["bench_width"]
    assert _error(SLOPE.read, missing, "model.slope").path == "model.slope.upper_face.bench_width"
    wrong = json.loads(json.dumps(good))
    wrong["tension_crack"]["exists"] = "no"
    assert _error(SLOPE.read, wrong, "model.slope").path == "model.slope.tension_crack.exists"
    short = json.loads(json.dumps(good))
    short["origin"] = [0, 0]
    assert _error(SLOPE.read, short, "model.slope").path == "model.slope.origin"
    out = json.loads(json.dumps(good))
    out["material"]["unit_weight"] = -26
    error = _error(SLOPE.read, out, "model.slope")
    assert error.path == "model.slope.material.unit_weight" and error.said.code == "field.positive"


def test_hidden_values_change_the_document_but_not_the_model_fingerprint():
    with analyses():
        project = default_project("metric_kpa")
        base = project.section("slope")

        def both(slope):
            other = project.with_section("slope", slope)
            return model_fingerprint(other) != model_fingerprint(project), \
                document_fingerprint(other) != document_fingerprint(project)

        automatic = _with(base, "face", use_default_length=True)
        assert both(automatic) == (True, True)
        reference = project.with_section("slope", automatic)
        hidden = _with(automatic, "face", length=40.0)
        assert model_fingerprint(project.with_section("slope", hidden)) == model_fingerprint(reference)
        assert document_fingerprint(project.with_section("slope", hidden)) != document_fingerprint(reference)
        # the same for the bench width, the crack and its minimum area
        assert both(_with(base, "upper_face", bench_width=9.0)) == (True, True)
        auto_bench = project.with_section("slope", _with(base, "upper_face", use_default_bench_width=True))
        assert model_fingerprint(auto_bench) == model_fingerprint(project.with_section(
            "slope", _with(base, "upper_face", use_default_bench_width=True, bench_width=9.0)))
        assert both(_with(base, "tension_crack", dip=80.0)) == (False, True)
        assert both(_with(base, "tension_crack", exists=True)) == (True, True)
        crack = _with(base, "tension_crack", exists=True)
        on = project.with_section("slope", crack)
        assert model_fingerprint(project.with_section("slope", _with(crack, "tension_crack", minimum_area=5.0))) \
            == model_fingerprint(on)
        assert model_fingerprint(project.with_section("slope", _with(crack, "tension_crack", use_minimum_area=True))) \
            != model_fingerprint(on)


def test_a_file_of_format_1_opens_with_the_default_slope_and_says_so():
    with analyses():
        loaded = fileformat.from_bytes((DATA / "format_v1.ogrsb").read_bytes(), UNIT_KEYS)
    assert loaded.converted_from == 1
    assert loaded.project.section("slope") == Slope()


def test_the_sample_of_format_2_opens_with_its_slope():
    # spec 003 made the format 3: the sample of format 2 opens converted with its slope as it was (the
    # current sample saving to the same bytes is in test_project_file)
    data = (DATA / "format_v2.ogrsb").read_bytes()
    with analyses():
        loaded = fileformat.from_bytes(data, UNIT_KEYS)
        assert loaded.converted_from == 2
        slope = loaded.project.section("slope")
        assert slope.face.overhanging is False and slope.tension_crack.exists is True
        assert slope.upper_face.dip == 15.0 and slope.material.unit_weight == 25.5
