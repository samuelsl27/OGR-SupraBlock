# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-30: the groundwater «percent filled», with the peak pressure at mid-height, at the toe or at the base of
the tension crack, for the wedge and the planar failure.

The validation is external (rule 1): the tutorials and the verification problems of the programs of reference for
planar sliding and for wedges (not named: rule 9), each with its source and its tolerance, computed with the method
itself and nothing worked out in the test (the cases of ``test_water_validation`` give the same problems with a mean
pressure computed by hand, and stay as they are). A load or a seismic force a case needs is added to the active forces
in the test, as spec 007 does. Not to be changed to make a change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path

import numpy as np
from _fakes import UNIT_KEYS, analyses

from ogr_suprablock.core.joints.model import Family, Joints, Orientation
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.water.model import (
    CRACK_BASE,
    ELEVATION,
    MID_HEIGHT,
    PEAKS,
    PERCENT_FILLED,
    TOE,
    Groundwater,
    Water,
    check_water,
    water_problems,
)
from ogr_suprablock.core.water.section import WATER
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

import test_planar_validation as planar_cases
import test_wedge_validation as wedge_cases
from test_water_validation import FROLDI_1996, LAKHWAR, SHARMA_1995

DATA = Path(__file__).resolve().parent / "data"


def _error(fn, *args) -> FieldError:
    try:
        fn(*args)
    except FieldError as error:
        return error
    raise AssertionError("no error")


def _filled(percent=100.0, peak=MID_HEIGHT, unit_weight=9.81, hu=1.0) -> Water:
    return Water(groundwater=Groundwater(PERCENT_FILLED, 0.0, unit_weight, hu, percent, peak))


# ------------------------------------------------------------ T1: the method, its data and the format 18


def test_t1_the_method_its_percent_and_its_peak_with_their_defaults():
    """RF-2: a fifth method; 100 % and the peak at mid-height by default; the three places of the peak."""

    assert PEAKS == (MID_HEIGHT, TOE, CRACK_BASE)
    groundwater = Groundwater()
    assert (groundwater.percent, groundwater.peak) == (100.0, MID_HEIGHT)
    water = _filled(37.5, TOE)
    check_water(water)
    assert water.has_joint_water() and water.has_water()
    for percent in (0.0, 100.0):  # the ends are valid: dry and full
        check_water(_filled(percent))


def test_t1_a_percent_out_of_its_range_or_a_peak_that_does_not_exist_is_refused_by_its_path():
    for water, path, code in (
            (_filled(-1.0), "model.water.groundwater.percent", "field.between"),
            (_filled(100.5), "model.water.groundwater.percent", "field.between"),
            (_filled(float("nan")), "model.water.groundwater.percent", "field.not_finite"),
            (_filled(50.0, "crest"), "model.water.groundwater.peak", "field.choice")):
        error = _error(check_water, water)
        assert (error.path, error.said.code) == (path, code), (path, error.path, error.said.code)
    written = WATER.write(_filled(60.0, CRACK_BASE))
    assert written["groundwater"] == {"method": "percent_filled", "elevation": 0.0, "unit_weight": 9.81, "hu": 1.0,
                                      "percent": 60.0, "peak": "crack_base"}
    assert WATER.read(json.loads(json.dumps(written)), "model.water") == _filled(60.0, CRACK_BASE)
    for change, path in ((lambda w: w["groundwater"].update(peak="crest"), "model.water.groundwater.peak"),
                         (lambda w: w["groundwater"].update(percent=120.0), "model.water.groundwater.percent"),
                         (lambda w: w["groundwater"].pop("peak"), "model.water.groundwater.peak")):
        data = json.loads(json.dumps(written))
        change(data)
        assert _error(WATER.read, data, "model.water").path == path, path


def test_t1_a_file_of_version_17_opens_full_at_mid_height():
    """RF-4: version 18; a file of version 17 is converted with 100 % and the peak at mid-height, and the sample of
    the current version is that conversion (19 since R01-12, which only adds the minimum size)."""

    assert fileformat.CURRENT_VERSION == 23
    with analyses():  # the samples were written with no analysis registered
        seventeen = fileformat.from_bytes((DATA / "format_v17.ogrsb").read_bytes(), UNIT_KEYS)
        assert seventeen.converted_from == 17
        assert seventeen.project.section("water").groundwater == Groundwater()
        current = (DATA / "format_v23.ogrsb").read_bytes()
        assert fileformat.from_bytes(current, UNIT_KEYS).converted_from is None
        assert fileformat.to_bytes(seventeen.project, seventeen.results, "0.0.0", "0.0.0") == current


def test_t1_the_fingerprint_takes_the_percent_and_the_peak_only_with_the_method():
    """Plan, decision 7: what does not change a result is not in the fingerprint: the percent and the peak without
    «percent filled»; with it they are, and so are the unit weight and Hu."""

    project = default_project("metric_kpa")

    def print_of(water: Water):
        return model_fingerprint(project.with_section("water", water))

    dry = Water()
    assert print_of(replace(dry, groundwater=replace(dry.groundwater, percent=40.0, peak=TOE))) == print_of(dry)
    filled = _filled()
    assert print_of(filled) != print_of(dry)
    for other in (_filled(40.0), _filled(peak=TOE), _filled(unit_weight=10.0), _filled(hu=0.5)):
        assert print_of(other) != print_of(filled)
    assert print_of(replace(filled, groundwater=replace(filled.groundwater, elevation=-5.0))) == print_of(filled)


def test_t1_what_the_method_says():
    """RF-3: the peak at the base of the crack of a slope without one, and the toppling computed dry."""

    assert water_problems(_filled()) == ()
    assert water_problems(_filled(peak=CRACK_BASE), crack=True) == ()
    [said] = water_problems(_filled(peak=CRACK_BASE), crack=False)
    assert said.code == "water.percent_no_crack"
    [said] = water_problems(_filled(), toppling=True)
    assert said.code == "water.percent_toppling"
    assert [s.code for s in water_problems(_filled(peak=CRACK_BASE), crack=False, toppling=True)] == \
        ["water.percent_no_crack", "water.percent_toppling"]
    assert water_problems(Water(), crack=False, toppling=True) == ()


# ------------------------------------------------------------ T2: the planar failure


def _seismic(unit_weight, k, facing=(0.0, -1.0, 0.0)):
    """The pseudo-static force k · W, horizontal towards where the slope faces (spec 008), for the test."""

    def force(shapes, result, rows):
        return k * unit_weight * np.asarray(result.volume)[rows][:, None] * np.asarray(facing)[None, :]

    return force


def _planar(slope, joints, water, active=None) -> dict:
    [block] = planar_results(slope, joints, PlanarOptions(water=water, active=active))["blocks"]
    return block


def _section_height(face, height, upper, plane) -> float:
    """The height of a planar block without crack in the section: from the toe to where its plane reaches the upper
    face (closed form)."""

    t = lambda a: math.tan(math.radians(a))  # noqa: E731
    crest = height / t(face)
    return (height - crest * t(upper)) / (t(plane) - t(upper)) * t(plane)


def test_t2_the_tutorials_1_and_7_of_planar_sliding():
    """The program of reference for planar sliding, its tutorial 1 (MN, MPa): slope 50° of 60 m, upper face 10°, plane
    30°, c 0.1 MPa, φ 35°, γ 0.026 and γw 0.00981 MN/m³, the plane full at 100 % and at 50 %, the peak at mid-height:
    FS 1.06123 and 1.60563 (±5e-6). Its tutorial 7 (t, m): the plane at 37°, c 0, γ 2.6 and γw 0.981 t/m³, 75 %:
    FS 0.461528 (±5e-7)."""

    slope = planar_cases._slope(50.0, 60.0, upper=10.0, unit_weight=0.026)
    joints = planar_cases._joints(30.0, parameters=(0.1, 35.0, 0.0))
    for percent, expected in ((100.0, 1.06123), (50.0, 1.60563)):
        assert abs(_planar(slope, joints, _filled(percent, MID_HEIGHT, 0.00981))["fs"] - expected) < 5e-6, percent
    slope = planar_cases._slope(50.0, 60.0, upper=10.0, unit_weight=2.6)
    joints = planar_cases._joints(37.0, parameters=(0.0, 35.0, 0.0))
    assert abs(_planar(slope, joints, _filled(75.0, MID_HEIGHT, 0.981))["fs"] - 0.461528) < 5e-7


def test_t2_sau_mau_ping_and_priest():
    """Problem 1 of the verification manual of planar sliding (Hoek 2007; MN, MPa): H 60 m, slope 50°, plane 35°, c
    0.1 MPa, φ 35°, γ 0.027 and γw 0.01 MN/m³, k 0.08 (added in the test). Without crack, full with the peak at
    mid-height: FS 0.8184254 (±5e-7); with the vertical crack 15.3357 m behind the crest, 90 % of the crack with the peak
    at its base: 1.0654738 (±5e-6, the data of the manual are rounded). Problem 6 (Priest 1993; t, m): slope 60° of
    30 m, plane 30°, the crack 8.66 m behind the crest, 25 % with the peak at its base, c 2 t/m², φ 30°, γ 2.5 and γw
    0.981 t/m³: FS 1.04898 (±5e-6)."""

    joints = planar_cases._joints(35.0, parameters=(0.1, 35.0, 0.0))
    slope = planar_cases._slope(50.0, 60.0, unit_weight=0.027)
    assert abs(_planar(slope, joints, _filled(100.0, MID_HEIGHT, 0.01), _seismic(0.027, 0.08))["fs"] - 0.8184254) < 5e-7
    slope = planar_cases._slope(50.0, 60.0, unit_weight=0.027, crack=(90.0, 180.0, 15.3357))
    assert abs(_planar(slope, joints, _filled(90.0, CRACK_BASE, 0.01), _seismic(0.027, 0.08))["fs"] - 1.0654738) < 5e-6
    slope = planar_cases._slope(60.0, 30.0, unit_weight=2.5, crack=(90.0, 180.0, 8.66))
    joints = planar_cases._joints(30.0, parameters=(2.0, 30.0, 0.0))
    assert abs(_planar(slope, joints, _filled(25.0, CRACK_BASE, 0.981))["fs"] - 1.04898) < 5e-6


def test_t2_sharma_froldi_and_lakhwar_with_the_peak_at_the_base_of_the_crack():
    """Problems 2, 3 and 4 of the verification manual of planar sliding, the crack filled to the percent of their tables
    with the peak at its base (t, m; γw 1 t/m³): the 18 FS of Sharma, Raghuvanshi and Anbalagan (1995) (±5e-6), the 84
    of Froldi (1996) (±2e-5, its distances to five decimals) and the 16 of Lakhwar (Sharma et al. 1993) (±5e-6). The
    geometry of each is that of ``test_water_validation``."""

    joints = planar_cases._joints(35.0, parameters=(12.0, 45.0, 0.0))
    for crack, (percents, factors) in SHARMA_1995.items():
        for bench, percent, expected in zip(planar_cases.BENCH_ANGLES, percents, factors):
            slope = planar_cases._slope(50.0, 60.0, upper=bench, unit_weight=2.6, crack=(crack, 180.0, 15.33576))
            got = _planar(slope, joints, _filled(float(percent), CRACK_BASE, 1.0))["fs"]
            assert abs(got - expected) < 5e-6, (crack, bench, got, expected)
    worst = 0.0
    for _depth, distance, factors in FROLDI_1996:
        slope = planar_cases._slope(70.0, 1.0, unit_weight=2.6, crack=(90.0, 180.0, distance))
        for cohesion, expected in zip((1.0, 0.8, 0.6, 0.4, 0.2, 0.0), factors):
            joints = planar_cases._joints(35.0, parameters=(cohesion, 30.0, 0.0))
            worst = max(worst, abs(_planar(slope, joints, _filled(100.0, CRACK_BASE, 1.0))["fs"] - expected))
    assert worst < 2e-5, worst
    joints = planar_cases._joints(53.0, parameters=(10.0, 40.0, 0.0))
    for percent, factors in zip((100.0, 50.0), LAKHWAR):
        for height, expected in zip(range(20, 161, 20), factors):
            slope = planar_cases._slope(58.0, float(height), unit_weight=2.75, crack=(46.0, 0.0, 0.0))
            got = _planar(slope, joints, _filled(percent, CRACK_BASE, 1.0))["fs"]
            assert abs(got - expected) < 5e-6, (percent, height, got, expected)


def test_t2_the_peak_at_the_toe_is_the_hydrostatic_water_under_its_level():
    """Closed form: with the peak at the toe the planar law is hydrostatic under z_T + p · H: the force and the FS of
    the method «elevation» with that level (from the origin, at the crest: the toe at −H)."""

    slope = planar_cases._slope(50.0, 60.0, unit_weight=26.0)
    joints = planar_cases._joints(35.0, parameters=(50.0, 35.0, 0.0))
    for percent in (30.0, 100.0):
        filled = _planar(slope, joints, _filled(percent, TOE))
        level = Water(groundwater=Groundwater(ELEVATION, -60.0 + 60.0 * percent / 100.0, 9.81, 1.0))
        by_elevation = _planar(slope, joints, level)
        assert abs(filled["water"]["joint"] - by_elevation["water"]["joint"]) < 1e-9 * by_elevation["water"]["joint"]
        assert abs(filled["fs"] - by_elevation["fs"]) < 1e-12


def test_t2_each_block_takes_its_own_height():
    """RF-1: two planar blocks of one project, of different heights (the upper face at 10° meets their planes at
    different heights), each take γw · (p · H)² / (4 sin ψ) on their plane per metre, with their own H (closed form of
    Hoek and Bray, the peak at mid-height)."""

    slope = planar_cases._slope(50.0, 60.0, upper=10.0, unit_weight=26.0)
    base = planar_cases._joints(30.0)
    prop = base.properties[0]
    family = Family("f1", "Set", "#e69f00", base_property="p1",
                    orientations=(Orientation(30.0, 180.0, "p1"), Orientation(40.0, 180.0, "p1")))
    joints = Joints((prop,), (family,))
    blocks = planar_results(slope, joints, PlanarOptions(water=_filled(80.0)))["blocks"]
    assert len(blocks) == 2
    for block, plane in zip(sorted(blocks, key=lambda b: b["joint"]), (30.0, 40.0)):
        zw = 0.8 * _section_height(50.0, 60.0, 10.0, plane)
        expected = 9.81 * zw * zw / (4.0 * math.sin(math.radians(plane)))
        assert abs(block["water"]["joint"] - expected) < 1e-9 * expected, (plane, block["water"]["joint"], expected)


def test_t2_dry_where_nothing_fills_it_and_the_three_peaks_move_the_number():
    """0 % is dry; the peak at the base of the crack without a crack is dry (spec, point 7); a joint property without
    «Apply groundwater» stays dry (spec 007, RF-12); and rule 7: each place of the peak and the percent move the FS."""

    joints = planar_cases._joints(35.0, parameters=(50.0, 35.0, 0.0))
    plain = planar_cases._slope(50.0, 60.0, unit_weight=26.0)
    dry = _planar(plain, joints, Water())["fs"]
    assert _planar(plain, joints, _filled(0.0))["fs"] == dry
    block = _planar(plain, joints, _filled(100.0, CRACK_BASE))
    assert block["fs"] == dry and block["water"]["joint"] == 0.0
    unwetted = replace(joints, properties=(replace(joints.properties[0], apply_water=False),))
    assert _planar(plain, unwetted, _filled())["water"]["joint"] == 0.0
    cracked = planar_cases._slope(50.0, 60.0, unit_weight=26.0, crack=(90.0, 180.0, 10.0))
    factors = {peak: _planar(cracked, joints, _filled(100.0, peak))["fs"] for peak in PEAKS}
    assert len({round(v, 9) for v in factors.values()}) == 3, factors
    assert factors[TOE] < factors[MID_HEIGHT]  # the toe blocked is the worst case
    assert _planar(cracked, joints, _filled(50.0))["fs"] > factors[MID_HEIGHT]


# ------------------------------------------------------------ T3: the wedge


def _direction(trend, plunge):
    t, p = math.radians(trend), math.radians(plunge)
    return np.array([math.sin(t) * math.cos(p), math.cos(t) * math.cos(p), -math.sin(p)])


#: tutorial 1 of the program of reference for wedges (MN, MPa): slope 65/45 of 20 m, upper face 10/45, joint 1 45/52
#: (c 0.025 MPa, φ 30°), joint 2 70/18 (c 0, φ 35°), γ 0.027 MN/m³, lengths automatic
WEDGE_TUTORIAL_1 = (wedge_cases._slope((65.0, 45.0), (10.0, 45.0), 20.0, unit_weight=0.027),
            wedge_cases._joints((45.0, 52.0), (70.0, 18.0), ((0.025, 30.0), (0.0, 35.0))))


def test_t3_the_tutorial_1_of_the_program_for_wedges_with_its_filled_fissures():
    """Its «filled fissures» (Hoek and Bray 1981), γw 0.00981 MN/m³: FS 0.57 alone (the text, ±0.005) and, with its
    external force of 10 MN to 225/20 and its seismic coefficient 0.2 horizontal to 52 (added in the test),
    0.505314259 (its batch results, ±5e-9). Dry it is 1.1081 (spec 004)."""

    slope, joints = WEDGE_TUTORIAL_1
    water = _filled(100.0, MID_HEIGHT, 0.00981)
    [wedge] = wedge_results(slope, joints, WedgeOptions(water=water))["wedges"]
    assert abs(wedge["fs"] - 0.57) < 0.005, wedge["fs"]

    def forces(shapes, result, rows):
        volume = np.asarray(result.volume)[rows]
        return 10.0 * _direction(225.0, 20.0)[None, :] + 0.2 * 0.027 * volume[:, None] * _direction(52.0, 0.0)[None, :]

    [wedge] = wedge_results(slope, joints, WedgeOptions(water=water, active=forces))["wedges"]
    assert abs(wedge["fs"] - 0.505314259) < 5e-9, wedge["fs"]


def test_t3_the_cubic_law_of_the_manuals_with_a_horizontal_upper_face():
    """Closed form: in a wedge of four faces with a horizontal upper face, the water filled to p with the peak at
    mid-height puts p³ · γw · H · A / 6 on each joint (A its area, H the height of the line of intersection), and at the
    toe twice that."""

    slope = wedge_cases._slope((65.0, 45.0), (0.0, 45.0), 20.0, unit_weight=27.0)
    joints = WEDGE_TUTORIAL_1[1]
    for percent in (100.0, 50.0, 20.0):
        p = percent / 100.0
        for peak, factor in ((MID_HEIGHT, 1.0), (TOE, 2.0)):
            [wedge] = wedge_results(slope, joints, WedgeOptions(water=_filled(percent, peak)))["wedges"]
            line = wedge["intersection"]
            height = line["length"] * math.sin(math.radians(line["plunge"]))
            for face in wedge["faces"][:2]:
                expected = factor * p ** 3 * 9.81 * height * face["area"] / 6.0
                assert abs(face["water_force"] - expected) < 1e-9 * expected, (percent, peak, face, expected)


def test_t3_with_a_crack_the_peak_at_its_base_and_the_three_peaks_move_the_number():
    """Hoek and Bray (1981), the wedge with a crack, full: the same mean γw · D / 3 on the two joints and on the crack
    (D the depth of its base under the upper face); rule 7: each place of the peak and the percent move the FS; the
    peak at the base of the crack without one is dry."""

    slope = wedge_cases._slope((65.0, 185.0), (0.0, 185.0), 33.0, unit_weight=26.0)
    slope = replace(slope, tension_crack=replace(slope.tension_crack, exists=True, dip=80.0, dip_direction=185.0,
                                                 distance=6.0))
    joints = wedge_cases._joints((45.0, 125.0), (70.0, 225.0), ((20.0, 35.0), (20.0, 35.0)))
    [wedge] = wedge_results(slope, joints, WedgeOptions(water=_filled(100.0, CRACK_BASE)))["wedges"]
    means = [wedge["faces"][0]["water_pressure"], wedge["faces"][1]["water_pressure"],
             wedge["water"]["tension_crack_pressure"]]
    assert min(means) > 0.0 and max(means) - min(means) < 1e-9 * max(means), means
    factors = {peak: wedge_results(slope, joints, WedgeOptions(water=_filled(100.0, peak)))["wedges"][0]["fs"]
               for peak in PEAKS}
    assert len({round(v, 9) for v in factors.values()}) == 3, factors
    half = wedge_results(slope, joints, WedgeOptions(water=_filled(50.0)))["wedges"][0]["fs"]
    assert half > factors[MID_HEIGHT]
    plain = wedge_cases._slope((65.0, 185.0), (0.0, 185.0), 33.0, unit_weight=26.0)
    [dry] = wedge_results(plain, joints)["wedges"]
    [wet] = wedge_results(plain, joints, WedgeOptions(water=_filled(100.0, CRACK_BASE)))["wedges"]
    assert wet["fs"] == dry["fs"]


# ------------------------------------------------------------ T4: what the method says (RF-3)


def test_t4_the_api_and_each_failure_say_what_percent_filled_leaves_dry():
    """RF-3: the peak at the base of the crack of a slope without one, and the toppling computed dry, said by the API
    and by the result of each failure; the toppling gives the factor of safety of the dry slope."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project.compute import compute

    workspace = Workspace()
    pid = call(workspace, "project_new", compute=False)["project_id"]
    call(workspace, "settings_set", project_id=pid, analyses={"wedge": True, "planar": True, "toppling": True},
         compute=False)
    call(workspace, "slope_properties_set", project_id=pid,
         water={"groundwater": {"method": "percent_filled", "percent": 80.0, "peak": "crack_base"}}, compute=False)
    codes = [p["code"] for p in call(workspace, "water_get", project_id=pid)["problems"]]
    assert codes == ["water.percent_no_crack", "water.percent_toppling"]
    assert [p["code"] for p in call(workspace, "slope_get", project_id=pid)["water_problems"]] == codes
    project = workspace.get(pid).project
    results = compute(project)
    assert [p["code"] for p in results["wedge"].data["water"]["problems"]] == ["water.percent_no_crack"]
    assert [p["code"] for p in results["planar"].data["water"]["problems"]] == ["water.percent_no_crack"]
    assert [p["code"] for p in results["toppling"].data["water"]["problems"]] == ["water.percent_toppling"]
    dry = compute(project.with_section("water", Water()), ("toppling",))["toppling"].data
    assert results["toppling"].data["min_fs"] == dry["min_fs"]
    call(workspace, "settings_set", project_id=pid, analyses={"wedge": True, "planar": True, "toppling": False},
         compute=False)
    assert [p["code"] for p in call(workspace, "water_get", project_id=pid)["problems"]] == ["water.percent_no_crack"]
    call(workspace, "slope_properties_set", project_id=pid, water={"groundwater": {"peak": "mid_height"}},
         compute=False)
    assert call(workspace, "water_get", project_id=pid)["problems"] == []


def test_t4_the_status_bar_says_it_in_both_languages():
    from _gui import program
    from ogr_ui.i18n import set_language

    with program() as app:
        window = app.new_project()
        window.run("settings_set", analyses={"wedge": True, "planar": True, "toppling": True}, compute=False)
        window.run("slope_properties_set", water={"groundwater": {"method": "percent_filled", "peak": "crack_base"}},
                   compute=False)
        window.changed()
        text = window.notes_label.text()
        assert "needs a tension crack" in text and "the toppling is computed dry" in text, text
        set_language("es")
        window.changed()
        text = window.notes_label.text()
        assert "necesita una grieta" in text and "el vuelco se calcula en seco" in text, text


# ------------------------------------------------------------ T5: sensitivity and probabilistic analysis


def _tutorial_3(samples: int, water: Water | None = None):
    """Tutorial 3 of the program of reference for planar sliding (t, m): slope 50/180 of 60 m, 1 m long, upper face
    10°, the plane 28/180 normal (σ 2°, ±5°), c 10 t/m² and φ 35° normal (σ 2 t/m² and 2°, ±5), γ 2.7 and γw 0.981
    t/m³, the plane full with the peak at mid-height; Latin Hypercube of its seed. Only the planar failure."""

    from ogr_suprablock.core.joints.model import default_joints, with_family
    from ogr_suprablock.core.probabilistic.distribution import Distribution
    from ogr_suprablock.core.slope.model import Material, Slope, SlopeFace, UpperFace

    slope = Slope(face=SlopeFace(50.0, 180.0, 60.0, False, False, 1.0), upper_face=UpperFace(10.0, 180.0, True, 7.5),
                  material=Material(2.7))
    joints = default_joints()
    spread = Distribution("normal", 2.0, 5.0, 5.0)
    prop = replace(joints.properties[0], parameters={**joints.properties[0].parameters, "mohr_coulomb": (10.0, 35.0, 0.0)},
                   distributions={"cohesion": spread, "friction_angle": spread})
    joints = with_family(replace(joints, properties=(prop,)), 0, orientations=(replace(
        joints.families[0].orientations[0], dip=28.0, dip_direction=180.0, property=prop.key, dip_stats=spread),))
    joints = replace(joints, families=joints.families[:1])
    water = water if water is not None else _filled(100.0, MID_HEIGHT, 0.981)
    project = default_project("metric_kpa").with_section("slope", slope).with_section("joints", joints)
    project = project.with_section("water", water)
    settings = project.section("settings")
    return project.with_section("settings", replace(settings, probabilistic=True, samples=samples, sampling="latin_hypercube",
                                                    analyses={"wedge": False, "planar": True, "toppling": False}))


def test_t5_the_percent_and_hu_are_variables_only_with_the_method():
    """RF-5, RF-6: of the sensitivity of a wedge and a planar block (not of the toppling, which it leaves dry), and random
    only with «percent filled»; a value of a sweep reaches the number."""

    from ogr_suprablock.core.probabilistic.distribution import Distribution
    from ogr_suprablock.core.probabilistic.variables import random_variables
    from ogr_suprablock.core.sensitivity.rows import Row
    from ogr_suprablock.core.sensitivity.sweep import sweep
    from ogr_suprablock.core.sensitivity.variables import Block, variable, variables

    project = default_project("metric_kpa").with_section("water", _filled(80.0))

    def water_keys(block, changed=project):
        return [v.key for v in variables(changed, block) if v.key.startswith("water.")]

    assert water_keys(Block("wedge", (1, 2))) == ["water.groundwater.percent", "water.groundwater.hu"]
    assert water_keys(Block("planar", joint=1)) == ["water.groundwater.percent", "water.groundwater.hu"]
    assert water_keys(Block("toppling", joint=1)) == []
    assert water_keys(Block("planar", joint=1), project.with_section("water", Water())) == []
    found = variable(project, Block("planar", joint=1), "water.groundwater.percent")
    assert found.quantity == "" and (found.rule.low, found.rule.high) == (0.0, 100.0)
    assert found.name.english == "Groundwater percent filled"

    spread = Distribution("uniform", 0.0, 40.0, 20.0)
    probabilistic = project.with_section("settings", replace(project.section("settings"), probabilistic=True))
    with_spread = probabilistic.with_section("water", replace(_filled(80.0), distributions={"groundwater.percent": spread}))
    assert "water.groundwater.percent" in [v.key for v in random_variables(with_spread)[0]]
    elevation = replace(with_spread.section("water"), groundwater=Groundwater(ELEVATION, -5.0))
    assert "water.groundwater.percent" not in [v.key for v in random_variables(
        with_spread.with_section("water", elevation))[0]]

    curve = sweep(_tutorial_3(10), Block("planar", joint=1), [Row("water.groundwater.percent", 0.0, 100.0)],
                  intervals=4)["curves"][0]
    assert all(a > b for a, b in zip(curve["fs"], curve["fs"][1:])), curve["fs"]  # more water, lower FS


def test_t5_a_distribution_of_the_percent_moves_the_probability_of_failure():
    """RF-6, rule 7: the percent filled uniform from 50 to 100 % instead of 100 % lowers the probability of failure of
    tutorial 3."""

    from ogr_suprablock.core.probabilistic.distribution import Distribution
    from ogr_suprablock.core.probabilistic.run import run

    full = run(_tutorial_3(400), "planar")["probabilistic"]["summary"]["probability_of_failure"]
    spread = replace(_filled(100.0, MID_HEIGHT, 0.981),
                     distributions={"groundwater.percent": Distribution("uniform", 0.0, 50.0, 0.0)})
    partly = run(_tutorial_3(400, spread), "planar")["probabilistic"]["summary"]["probability_of_failure"]
    assert partly < full, (partly, full)


def test_t5_the_tutorial_3_of_planar_sliding_follows_each_sample():
    """RF-1: tutorial 3 of the program of reference for planar sliding, 10 000 samples by Latin Hypercube: probability
    of failure 0.1332, mean 1.15231, standard deviation 0.137989 (its help; another generator, so the tolerance of the
    spec: ±0.007, ±0.01, ±0.01); the mean block 1.14832 and 2390.15 m³ (±5e-5, ±0.005). With a fixed pressure it gave
    0.166 (review R01-30, «Evidencia»): the water follows the plane and the height of each sample."""

    from ogr_suprablock.core.probabilistic.run import run

    data = run(_tutorial_3(10000), "planar")["probabilistic"]
    [mean] = data["mean"]["blocks"]
    assert abs(mean["fs"] - 1.14832) < 5e-5 and abs(mean["volume"] - 2390.15) < 0.005, (mean["fs"], mean["volume"])
    found = data["summary"]
    assert found["generated"] == 10000 and found["valid"] == 10000
    assert abs(found["probability_of_failure"] - 0.1332) < 0.007, found["probability_of_failure"]
    assert abs(found["mean"] - 1.15231) < 0.01 and abs(found["std"] - 0.137989) < 0.01, (found["mean"], found["std"])


# ------------------------------------------------------------ T6: the dialog, the report and the server (RF-7)


def test_t6_the_page_of_water_offers_the_method_its_percent_and_its_peak():
    """RF-7, B6: «Percent filled» in the list; the percent and the peak off but with it, saying why; the unit weight and
    Hu on with it; the note says what it leaves dry; OK makes one step «Slope properties» with them; in Spanish."""

    from _gui import program, qapp
    from ogr_ui.i18n import set_language

    with program() as app:
        window = app.new_project()
        window.do_slope_properties()
        dialog = window.slope_dialog
        water = dialog.editor.water
        assert water.method.itemText(water.method.findData(PERCENT_FILLED)) == "Percent filled"
        assert [water.peak.itemData(i) for i in range(water.peak.count())] == list(PEAKS)
        assert [water.peak.itemText(i) for i in range(3)] == ["At mid-height", "At the toe",
                                                               "At the base of the tension crack"]
        percent = water.boxes["groundwater.percent"]
        assert not percent.isEnabled() and "Percent filled" in percent.toolTip() and not water.peak.isEnabled()
        water.method.setCurrentIndex(water.method.findData(PERCENT_FILLED))
        qapp().processEvents()
        assert percent.isEnabled() and water.peak.isEnabled()
        assert water.boxes["groundwater.unit_weight"].isEnabled() and water.boxes["groundwater.hu"].isEnabled()
        assert "the toppling is computed dry" in water.surface_note.text()
        water.peak.setCurrentIndex(water.peak.findData(CRACK_BASE))
        qapp().processEvents()
        assert "needs a tension crack" in water.surface_note.text()  # the default slope has none
        percent.lineEdit().selectAll()
        percent.lineEdit().insert("75")
        qapp().processEvents()
        dialog.accept()
        qapp().processEvents()
        assert window.document.history.steps() == ["Slope properties"]
        groundwater = window.document.project.section("water").groundwater
        assert (groundwater.method, groundwater.percent, groundwater.peak) == (PERCENT_FILLED, 75.0, CRACK_BASE)
        window.do_slope_properties()
        again = window.slope_dialog.editor.water
        assert again.method_key() == PERCENT_FILLED and again.peak.currentData() == CRACK_BASE
        assert again.boxes["groundwater.percent"].internal_value() == 75.0
        window.slope_dialog.reject()
        set_language("es")
        window.do_slope_properties()
        water = window.slope_dialog.editor.water
        assert water.method.itemText(water.method.findData(PERCENT_FILLED)) == "Por llenado"
        assert water.peak.itemText(0) == "A media altura" and "necesita una grieta" in water.surface_note.text()
        hint = window.slope_dialog.sizeHint()
        assert hint.width() <= 1366 and hint.height() <= 728, (hint.width(), hint.height())
        window.slope_dialog.reject()


def test_t6_the_report_gives_the_percent_and_the_peak():
    from test_report_api import _report, _text, _workspace

    from ogr_suprablock.api.ops import call

    workspace, pid = _workspace(auto=True)
    call(workspace, "slope_properties_set", project_id=pid, compute=False,
         water={"groundwater": {"method": "percent_filled", "percent": 75.0, "peak": "toe"}})
    text = _text(_report(workspace, pid))
    for expected in ("Percent filled", "75.00", "Peak pressure", "At the toe"):
        assert expected in text, expected


def test_t6_the_guide_of_the_server_names_the_method():
    from ogr_suprablock.mcp_server.guide import GUIDE, INSTRUCTIONS

    assert "percent_filled" in INSTRUCTIONS and "percent filled" in GUIDE
