# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spec 009, RF-1 to RF-3, RF-5, RF-9, RF-10, RF-14, RF-15: the support of the slope, its defaults and ranges, the
``support`` section of the project file, the box of the force couple and the format version 9."""

from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path

from _fakes import UNIT_KEYS, analyses

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.project.sections import SECTIONS, SETTINGS
from ogr_suprablock.core.support.model import (
    KINDS,
    RECTANGLE,
    TREND_PLUNGE,
    UPPER_FACE,
    BoltPattern,
    BoltProperty,
    Shotcrete,
    SpotBolt,
    Support,
    check_support,
)
from ogr_suprablock.core.support.section import SUPPORT

DATA = Path(__file__).resolve().parent / "data"

#: a second property: grouted, passive, bonded along its last 8 m, with the shear capacity
GROUTED = BoltProperty("b2", "Dowel", "#d55e00", "grouted_dowel", active=False, use_shear=True,
                       efficiency="linear")
#: a user-defined one with its table
USER = BoltProperty("b3", "Table", "#009e73", "user_defined", table=((0.0, 50.0), (2.0, 100.0), (6.0, 100.0)))
#: some support of every kind
SOME = Support(
    bolt_properties=(Support().bolt_properties[0], replace(GROUTED, parameters={
        **GROUTED.parameters, "grouted_dowel": (240.0, 100.0, 0.0, 340.0, 8.0, 20.0)}), USER),
    patterns=(BoltPattern("b1", 20.0, TREND_PLUNGE, 225.0, 15.0, horizontal_spacing=2.0, vertical_spacing=2.0),
              BoltPattern("b2", 12.0, face=UPPER_FACE, horizontal_offset=-1.0, vertical_offset=0.5, optimize=True,
                          layout=RECTANGLE, interval=0.25, ratio=1.5)),
    spot_bolts=(SpotBolt("b3", 8.0, TREND_PLUNGE, 180.0, 0.0, horizontal=-3.0, vertical=4.5),),
    shotcrete=Shotcrete(True, 0.2, 1200.0, 24.0))


def _error(fn, *args) -> FieldError:
    try:
        fn(*args)
    except FieldError as error:
        return error
    raise AssertionError("no error")


# ------------------------------------------------------------ T1: data, defaults and ranges


def test_a_new_project_has_one_bolt_property_and_no_support():
    """RF-1: a property «Bolt property 1» with the defaults of OGR-CoreBlock 016b (mechanically anchored, active,
    cosine efficiency, no shear), no pattern, no spot bolt and the shotcrete not applied (0.1 m, 1000 kPa, 26 kN/m³);
    the defaults of a pattern (RF-5, RF-15)."""

    support = default_project("metric_kpa").section("support")
    assert support == Support()
    [prop] = support.bolt_properties
    assert (prop.key, prop.name, prop.kind, prop.active, prop.use_efficiency, prop.efficiency, prop.use_shear) == \
        ("b1", "Bolt property 1", "mechanically_anchored", True, True, "cosine", False)
    assert prop.parameters["mechanically_anchored"] == (100.0, 100.0, 100.0, 0.0, math.inf, 10.0)
    assert set(prop.parameters) == set(KINDS) and len(KINDS) == 7
    assert not support.has_bolts() and not support.has_forces()
    assert support.shotcrete == Shotcrete(False, 0.1, 1000.0, 26.0)
    pattern = BoltPattern()
    assert (pattern.length, pattern.orientation, pattern.trend, pattern.plunge, pattern.face) == \
        (15.0, "normal", 5.0, 25.0, "slope_face")
    assert (pattern.horizontal_spacing, pattern.vertical_spacing, pattern.horizontal_offset,
            pattern.vertical_offset) == (0.5, 0.5, 0.0, 0.0)
    assert (pattern.optimize, pattern.layout, pattern.interval, pattern.ratio) == (False, "square", 0.5, 1.0)
    assert pattern.used_ratio() == 1.0 and replace(pattern, layout=RECTANGLE, ratio=1.5).used_ratio() == 1.5
    assert not default_project("metric_kpa").section("settings").bolt_force_couple
    check_support(SOME)


def test_each_range_is_refused_by_its_path():
    """RF-2: lengths, spacings, intervals and ratios positive; offsets finite; the orientation in range; a known
    property; the shotcrete not negative; the parameters and the table of a property."""

    pattern, spot = SOME.patterns[0], SOME.spot_bolts[0]
    for change, path in (
            (dict(patterns=(replace(pattern, length=0.0),)), "model.support.patterns[0].length"),
            (dict(patterns=(replace(pattern, horizontal_spacing=-1.0),)), "model.support.patterns[0].horizontal_spacing"),
            (dict(patterns=(replace(pattern, vertical_spacing=0.0),)), "model.support.patterns[0].vertical_spacing"),
            (dict(patterns=(replace(pattern, horizontal_offset=math.inf),)),
             "model.support.patterns[0].horizontal_offset"),
            (dict(patterns=(replace(pattern, trend=361.0),)), "model.support.patterns[0].trend"),
            (dict(patterns=(replace(pattern, plunge=-91.0),)), "model.support.patterns[0].plunge"),
            (dict(patterns=(replace(pattern, interval=0.0),)), "model.support.patterns[0].interval"),
            (dict(patterns=(replace(pattern, ratio=-1.5),)), "model.support.patterns[0].ratio"),
            (dict(patterns=(replace(pattern, face="crest"),)), "model.support.patterns[0].face"),
            (dict(patterns=(replace(pattern, property="b9"),)), "model.support.patterns[0].property"),
            (dict(spot_bolts=(replace(spot, vertical=-1.0),)), "model.support.spot_bolts[0].vertical"),
            (dict(spot_bolts=(replace(spot, orientation="up"),)), "model.support.spot_bolts[0].orientation"),
            (dict(shotcrete=Shotcrete(True, -0.1)), "model.support.shotcrete.thickness"),
            (dict(shotcrete=Shotcrete(False, 0.1, 1000.0, -26.0)), "model.support.shotcrete.unit_weight"),
            (dict(bolt_properties=()), "model.support.bolt_properties"),
    ):
        assert _error(check_support, replace(SOME, **change)).path == path, path
    first = SOME.bolt_properties[0]
    bad = {**first.parameters, "mechanically_anchored": (100.0, -1.0, 100.0, 0.0, math.inf, 10.0)}
    for prop, path in (
            (replace(first, parameters=bad), "model.support.bolt_properties[0].parameters.mechanically_anchored[1]"),
            (replace(first, kind="rope"), "model.support.bolt_properties[0].kind"),
            (replace(first, efficiency="square"), "model.support.bolt_properties[0].efficiency"),
            (replace(first, colour="blue"), "model.support.bolt_properties[0].colour"),
            (replace(first, kind="user_defined", table=((0.0, 1.0),)), "model.support.bolt_properties[0].table"),
            (replace(first, kind="user_defined", table=((2.0, 1.0), (1.0, 1.0))),
             "model.support.bolt_properties[0].table"),
    ):
        assert _error(check_support, replace(SOME, bolt_properties=(prop,) + SOME.bolt_properties[1:])).path == path
    twice = replace(SOME, bolt_properties=SOME.bolt_properties + (replace(USER, name="Again"),))
    assert _error(check_support, twice).said.code == "joints.repeated_key"


def test_the_shear_capacity_is_checked_only_when_it_is_used():
    """RF-2: a negative shear capacity is bad only for the type in use with its box ticked (OGR-CoreBlock 008)."""

    first = SOME.bolt_properties[0]
    values = {**first.parameters, "mechanically_anchored": (100.0, 100.0, 100.0, 0.0, math.inf, -5.0)}
    loose = replace(first, parameters=values)
    check_support(replace(SOME, bolt_properties=(loose,) + SOME.bolt_properties[1:]))
    tight = replace(loose, use_shear=True)
    error = _error(check_support, replace(SOME, bolt_properties=(tight,) + SOME.bolt_properties[1:]))
    assert error.path == "model.support.bolt_properties[0].parameters.mechanically_anchored[5]"


def test_who_uses_a_property_and_which_pattern_is_optimized():
    """RF-4, RF-15, RF-18: the users of a property; only a single pattern is optimized."""

    assert SOME.users("b1") == ((1,), ()) and SOME.users("b3") == ((), (1,)) and SOME.users("b9") == ((), ())
    assert SOME.optimized() is None  # two patterns (RF-18)
    alone = replace(SOME, patterns=SOME.patterns[1:])
    assert alone.optimized() is SOME.patterns[1]
    assert alone.with_spacing(3.0, 2.0).patterns[0].horizontal_spacing == 3.0


# ------------------------------------------------------------ T2: the section, the box and format 9


def test_the_support_section_is_registered_last_and_reads_back():
    """RF-3: the section ``support`` (since version 9), in internal units, the infinite bonded length as null."""

    assert list(SECTIONS)[-8:-4] == ["support", "views", "sensitivity", "bench"] and SUPPORT.since == 9
    written = SUPPORT.write(SOME)
    assert written["bolt_properties"][0]["parameters"]["mechanically_anchored"] == [100.0, 100.0, 100.0, 0.0, None,
                                                                                      10.0]
    assert written["bolt_properties"][1]["parameters"]["grouted_dowel"][4] == 8.0
    assert written["patterns"][1] == {"property": "b2", "length": 12.0, "orientation": "normal", "trend": 5.0,
                                      "plunge": 25.0, "face": "upper_face", "horizontal_spacing": 0.5,
                                      "vertical_spacing": 0.5, "horizontal_offset": -1.0, "vertical_offset": 0.5,
                                      "optimize": True, "layout": "rectangle", "interval": 0.25, "ratio": 1.5}
    assert written["spot_bolts"][0]["horizontal"] == -3.0 and written["shotcrete"]["thickness"] == 0.2
    assert SUPPORT.read(json.loads(json.dumps(written, allow_nan=False)), "model.support") == SOME
    assert SUPPORT.default() == Support()


def test_a_wrong_field_of_the_support_is_refused_by_its_path():
    written = SUPPORT.write(SOME)
    for change, path in (
            (lambda w: w["patterns"][0].update(optimize="yes"), "model.support.patterns[0].optimize"),
            (lambda w: w["patterns"][0].update(colour="red"), "model.support.patterns[0].colour"),
            (lambda w: w["spot_bolts"][0].pop("vertical"), "model.support.spot_bolts[0].vertical"),
            (lambda w: w["bolt_properties"][0]["parameters"].update(simple_bolt_force=[1.0]),
             "model.support.bolt_properties[0].parameters.simple_bolt_force"),
            (lambda w: w["bolt_properties"][2]["table"].append([1.0]), "model.support.bolt_properties[2].table[3]"),
            (lambda w: w.update(patterns={}), "model.support.patterns"),
            (lambda w: w["shotcrete"].update(strength=None), "model.support.shotcrete.strength"),
    ):
        data = json.loads(json.dumps(written))
        change(data)
        assert _error(SUPPORT.read, data, "model.support").path == path, path


def test_the_fingerprint_leaves_out_what_no_result_uses():
    """Names and colours, the shotcrete not applied, the spacing of the only pattern when it is optimized and the
    optimization of one that is not are not in the fingerprint of the model; what is used is: also the spacing typed of
    an optimized pattern among several, with which there is no search (R03-35)."""

    project = default_project("metric_kpa")
    base = model_fingerprint(project.with_section("support", SOME))

    def changed(support: Support) -> bool:
        return model_fingerprint(project.with_section("support", support)) != base

    first = SOME.bolt_properties[0]
    assert not changed(replace(SOME, bolt_properties=(replace(first, name="Other", colour="#000000"),) +
                               SOME.bolt_properties[1:]))
    plain, optimized = SOME.patterns
    assert not changed(replace(SOME, patterns=(replace(plain, ratio=3.0, interval=1.0), optimized)))
    assert changed(replace(SOME, patterns=(plain, replace(optimized, horizontal_spacing=9.0))))
    alone = [model_fingerprint(project.with_section("support", replace(SOME, patterns=(
        replace(optimized, horizontal_spacing=spacing),)))) for spacing in (2.0, 9.0)]
    assert alone[0] == alone[1]
    off = replace(SOME, shotcrete=replace(SOME.shotcrete, apply=False))
    assert model_fingerprint(project.with_section("support", replace(off, shotcrete=replace(off.shotcrete,
                                                                                            thickness=0.5)))) == \
        model_fingerprint(project.with_section("support", off))
    assert changed(replace(SOME, patterns=(replace(plain, horizontal_spacing=1.5), optimized)))
    assert changed(replace(SOME, patterns=(plain, replace(optimized, ratio=2.0))))
    assert changed(replace(SOME, bolt_properties=(replace(first, active=False),) + SOME.bolt_properties[1:]))
    assert changed(replace(SOME, shotcrete=replace(SOME.shotcrete, thickness=0.3)))


def test_the_merged_change_is_read_again_whole():
    """RF-24: a change in part is checked as a file is."""

    support = SUPPORT.merged(Support(), {"shotcrete": {"apply": True, "thickness": 0.2},
                                         "patterns": [SUPPORT.write(SOME)["patterns"][0]]})
    assert support.shotcrete.apply and support.shotcrete.thickness == 0.2 and len(support.patterns) == 1
    assert _error(SUPPORT.merged, Support(), {"shotcrete": {"thickness": -1.0}}).path == "support.shotcrete.thickness"
    assert _error(SUPPORT.merged, Support(), {"spot_bolts": [{"property": "b1"}]}).path == "support.spot_bolts[0].length"


def test_the_box_of_the_force_couple_is_a_setting_of_the_toppling():
    """RF-14: «settings.toppling.bolt_force_couple», read back and in the fingerprint."""

    settings = default_project("metric_kpa").section("settings")
    written = SETTINGS.write(settings)
    assert written["toppling"] == {"block_generation": "equal_area", "toppling_model": "block",  # spec 018
                                   "bolt_force_couple": False, "bolt_tension_only": False}
    written["toppling"]["bolt_force_couple"] = True
    on = SETTINGS.read(written, "model.settings")
    assert on.bolt_force_couple
    assert SETTINGS.fingerprint_data(on) != SETTINGS.fingerprint_data(settings)
    written["toppling"]["bolt_force_couple"] = "no"
    assert _error(SETTINGS.read, written, "model.settings").path == "model.settings.toppling.bolt_force_couple"


def test_the_files_of_earlier_versions_open_without_support():
    """RF-3: versions 1 to 8 open converted, without support and without the force couple; the sample of version 9
    is the conversion of that of version 8 (from spec 011 it opens converted to version 11, the conversion of 8)."""

    assert fileformat.CURRENT_VERSION == 30
    for version in range(1, 6):
        loaded = fileformat.from_bytes((DATA / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
        assert loaded.converted_from == version and loaded.project.section("support") == Support()
        assert not loaded.project.section("settings").bolt_force_couple
    with analyses():  # the samples of versions 6 to 8 were written with no analysis registered
        for version in (6, 7, 8):
            loaded = fileformat.from_bytes((DATA / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
            assert loaded.converted_from == version and loaded.project.section("support") == Support()
        nine = fileformat.from_bytes((DATA / "format_v9.ogrsb").read_bytes(), UNIT_KEYS)
        assert nine.converted_from == 9 and nine.project.section("support") == Support()
        current = (DATA / "format_v30.ogrsb").read_bytes()
        eight = fileformat.from_bytes((DATA / "format_v8.ogrsb").read_bytes(), UNIT_KEYS)
        assert fileformat.to_bytes(eight.project, eight.results, "0.0.0", "0.0.0") == current
