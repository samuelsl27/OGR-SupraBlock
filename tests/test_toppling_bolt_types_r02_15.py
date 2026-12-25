# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-15: the bolts that are not a simple force, on the toppling blocks: the force each one gives is the tensile
capacity of its diagram where it goes into the rock under the blocks.

The expected values are worked out here, not taken from the program (rule 1): the distance from the head to the base by
the geometry of the stepped base of Goodman and Bray (1976), and the capacity by the published equations of the diagram
of a grouted bolt, F = min(B·La, T, P + B·Lw) (pullout, tension, stripping), and of an end-anchored one,
F = min(T, P, A). The factor of safety is then that of a simple bolt of the same force, which R01-02 checks against the
program of reference to 1e-7.

The program of reference takes the tensile capacity whatever the other limits: «Bolts with their tensile capacity alone»
(off by default) does the same, to compare, and is checked against its batch results.
"""

from __future__ import annotations

import math
from dataclasses import replace

from _fakes import UNIT_KEYS, analyses
from _gui import program, qapp
from _shared import ROOT

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.project.sections import SETTINGS
from ogr_suprablock.core.support.model import TREND_PLUNGE, BoltPattern, BoltProperty, Support, default_parameters
from ogr_suprablock.core.toppling.analysis import TopplingOptions, options_of, toppling_results

from test_toppling_force_point import JOINTS_T3, SLOPE_T3, _bolt
from test_support_forces import simple

INF = math.inf
#: a tensile capacity that never governs
STRONG = 5000.0


def _x_base(level: float) -> float:
    """The distance along a horizontal bolt with its head on the face (83°) at ``level`` to where it goes into the rock
    under the blocks. The blocks stand on planes at 10° (across the joints at 80°), 8 m wide: in the frame of those
    planes, u = x·cos 10° + z·sin 10° and v = z·cos 10° − x·sin 10°, their joints are at u = 8·k and the base of block k
    is v = k·s, s = 8·tan(50° − 10°) for an overall base of 50°. The bolt goes in by the base of a block or by the step
    between two."""

    a, step = math.radians(10.0), 8.0 * math.tan(math.radians(40.0))
    x0 = level / math.tan(math.radians(83.0))
    for k in range(20):
        joint = (8.0 * (k + 1) - level * math.sin(a)) / math.cos(a)  # the joint behind block k
        base = (level * math.cos(a) - k * step) / math.sin(a)  # where the bolt meets the plane of its base
        if base <= joint:
            return base - x0  # by the base of block k
        if joint * -math.sin(a) + level * math.cos(a) < (k + 1) * step:
            return joint - x0  # by the step in front of block k + 1
    raise AssertionError(level)


def _prop(kind: str, *parameters: float, **options) -> BoltProperty:
    """A bolt property of ``kind`` with T, P, A, B, Lb and S."""

    return BoltProperty("b1", "Bolt", "#0072b2", kind, parameters={**default_parameters(), kind: parameters}, **options)


def _run(prop: BoltProperty, *bolts, patterns=()):
    data = toppling_results(SLOPE_T3, JOINTS_T3,
                            TopplingOptions(support=Support((prop,), patterns, tuple(bolts))))
    [orientation] = data["orientations"]
    return data["min_fs"], [f["force"][0] for b in orientation["blocks"] for f in b["bolt_forces"]]


def _check(prop: BoltProperty, expected: float, level: float = 12.0, length: float = 32.0) -> None:
    fs, forces = _run(prop, _bolt(level, length))
    assert len(forces) == 1 and abs(forces[0] - expected) < 1e-6 * expected, (prop, forces, expected)
    same, _ = _run(simple(expected), _bolt(level, length))
    assert abs(fs - same) < 1e-7, (prop, fs, same)


def test_the_distance_to_the_base_of_the_two_bolts_of_the_tutorial():
    assert abs(_x_base(12.0) - 12.6575) < 1e-3 and abs(_x_base(39.0) - 28.9517) < 1e-3


def test_the_bonded_bolts_give_the_least_of_tension_pullout_and_stripping_at_the_base():
    """Grouted, cable, split set and swellex, each limit governing in one case."""

    x = _x_base(12.0)
    for kind in ("grouted_dowel", "cable_bolt", "split_set", "swellex"):
        _check(_prop(kind, 600.0, 1000.0, 0.0, 100.0, INF, 10.0), 600.0)  # tension
        _check(_prop(kind, STRONG, 1000.0, 0.0, 150.0, INF, 10.0), 150.0 * (16.0 - x), length=16.0)  # pullout
        _check(_prop(kind, STRONG, 100.0, 0.0, 30.0, INF, 10.0), 100.0 + 30.0 * x)  # plate and bond: stripping
        _check(_prop(kind, STRONG, 0.0, 0.0, 30.0, INF, 10.0), 30.0 * x)  # without a plate


def test_the_capacity_is_that_of_the_base_not_that_of_the_joints_it_crosses_before():
    """The bolt at 39 m goes through three joints before the base (at 4.6, 12.7 and 20.8 m): the capacity grows with the
    distance when the plate governs and falls when the anchorage does, and only the base gives both."""

    x = _x_base(39.0)
    _check(_prop("cable_bolt", STRONG, 50.0, 0.0, 10.0, INF, 10.0), 50.0 + 10.0 * x, 39.0, 100.0)
    _check(_prop("cable_bolt", STRONG, 9000.0, 0.0, 20.0, INF, 10.0), 20.0 * (40.0 - x), 39.0, 40.0)


def test_a_grouted_bolt_bonded_along_part_of_its_length():
    """The bond runs from L − Lb to the end: past the base, only the plate holds the block; before it, the plate and the
    bond from its start to the base."""

    x = _x_base(12.0)
    _check(_prop("grouted_dowel", STRONG, 400.0, 0.0, 300.0, 10.0, 10.0), 400.0)
    _check(_prop("grouted_dowel", STRONG, 100.0, 0.0, 50.0, 25.0, 10.0), 100.0 + 50.0 * (x - 7.0))
    _check(_prop("grouted_dowel", STRONG, 2000.0, 0.0, 60.0, 10.0, 10.0), 600.0)


def test_an_end_anchored_bolt_gives_the_least_of_its_three_capacities():
    for t, p, a in ((400.0, 600.0, 800.0), (600.0, 400.0, 800.0), (800.0, 600.0, 400.0)):
        _check(_prop("mechanically_anchored", t, p, a, 0.0, INF, 10.0), 400.0)


def test_a_user_defined_bolt_gives_its_table_at_the_base():
    x = _x_base(12.0)
    table = ((0.0, 100.0), (10.0, 400.0), (20.0, 900.0), (32.0, 0.0))
    _check(BoltProperty("b1", "Bolt", "#0072b2", "user_defined", table=table), 400.0 + 50.0 * (x - 10.0))


def test_only_the_tensile_capacity_counts():
    """The shear capacity, the efficiency of the orientation and the way the force is applied change nothing in the
    toppling (spec 009, decision 5), for a bolt that is not a simple force."""

    parameters = (STRONG, 100.0, 0.0, 30.0, INF, 300.0)
    base = _run(_prop("cable_bolt", *parameters), _bolt(12.0, 32.0, 15.0))
    for options in (dict(use_shear=True), dict(use_efficiency=False), dict(efficiency="linear"), dict(active=False)):
        assert _run(_prop("cable_bolt", *parameters, **options), _bolt(12.0, 32.0, 15.0)) == base, options


def test_each_row_of_a_pattern_has_the_capacity_of_its_own_base():
    """A pattern of horizontal bolts, one a row on the slope of 1 m and a row every 20 m down the face: each row takes
    its own distance to the base."""

    pattern = BoltPattern("b1", 100.0, TREND_PLUNGE, 0.0, 0.0, horizontal_spacing=2.0, vertical_spacing=20.0)
    _, forces = _run(_prop("cable_bolt", STRONG, 50.0, 0.0, 10.0, INF, 10.0), patterns=(pattern,))
    levels = [93.0 - 20.0 * j * math.sin(math.radians(83.0)) for j in range(5)]
    # the plate and the bond in the three lower rows; the anchorage in the two upper ones, whose base is farther
    expected = sorted(min(50.0 + 10.0 * x, 10.0 * (100.0 - x)) for x in map(_x_base, levels))
    assert len(forces) == 5 and all(abs(f - e) < 1e-6 * e for f, e in zip(sorted(forces), expected)), (forces, expected)


# ------------------------------------------------------------ the tensile capacity alone (RF-4, RF-5)

#: batch results of the program of reference on the slope of these tests with one bolt (2026-12-23): type, its T, P, A, B
#: and Lb, level, length and plunge, factor of safety.
REFERENCE = (
    ("mechanically_anchored", (400.0, 600.0, 800.0, 0.0, INF), 12.0, 32.0, 0.0, 0.472329495728292),
    ("mechanically_anchored", (600.0, 400.0, 800.0, 0.0, INF), 12.0, 32.0, 0.0, 0.486541854832313),
    ("mechanically_anchored", (800.0, 600.0, 400.0, 0.0, INF), 12.0, 32.0, 0.0, 0.500889492709203),
    ("grouted_dowel", (600.0, 1000.0, 0.0, 100.0, INF), 12.0, 32.0, 0.0, 0.486541854832313),
    ("grouted_dowel", (STRONG, 1000.0, 0.0, 150.0, INF), 12.0, 16.0, 0.0, 0.891577675900893),
    ("grouted_dowel", (STRONG, 400.0, 0.0, 300.0, 10.0), 12.0, 32.0, 0.0, 0.891577675900893),
    ("cable_bolt", (STRONG, 100.0, 0.0, 30.0, INF), 12.0, 32.0, 0.0, 0.891577675900893),
    ("cable_bolt", (STRONG, 0.0, 0.0, 30.0, INF), 12.0, 32.0, 0.0, 0.891577675900893),
    ("split_set", (STRONG, 1000.0, 0.0, 150.0, INF), 12.0, 16.0, 0.0, 0.891577675900893),
    ("cable_bolt", (STRONG, 50.0, 0.0, 10.0, INF), 39.0, 100.0, 0.0, 4.75877049412724),
    ("cable_bolt", (STRONG, 9000.0, 0.0, 20.0, INF), 60.0, 60.0, 0.0, 4.75877048314084),
    ("cable_bolt", (STRONG, 50.0, 0.0, 10.0, INF), 12.0, 60.0, 15.0, 0.89011858744776),
    ("cable_bolt", (STRONG, 9000.0, 0.0, 20.0, INF), 12.0, 60.0, 15.0, 0.89011858744776),
    ("cable_bolt", (STRONG, 50.0, 0.0, 10.0, INF), 12.0, 60.0, 45.0, 0.772142059360443),
    ("cable_bolt", (STRONG, 9000.0, 0.0, 20.0, INF), 12.0, 60.0, 45.0, 0.772142059360443),
)


def _data(prop: BoltProperty, *bolts, tension: bool = True, **options) -> dict:
    return toppling_results(SLOPE_T3, JOINTS_T3, TopplingOptions(support=Support((prop,), (), tuple(bolts)),
                                                                 bolt_tension_only=tension, **options))


def test_rf4_the_tensile_capacity_alone_gives_the_factors_of_the_program_of_reference():
    for kind, (t, p, a, b, bonded), level, length, plunge, expected in REFERENCE:
        prop, bolt = _prop(kind, t, p, a, b, bonded, 10.0), _bolt(level, length, plunge)
        found = _data(prop, bolt)["min_fs"]
        assert abs(found / expected - 1.0) < 1e-7, (kind, t, level, plunge, found, expected)


def test_rf4_it_is_off_by_default_and_moves_the_factor_upwards():
    """The rule of the program is the diagram; the box moves the factor of safety (rule 7), upwards in these cases."""

    assert TopplingOptions().bolt_tension_only is False
    for kind, (t, p, a, b, bonded), level, length, plunge, _ in REFERENCE:
        prop, bolt = _prop(kind, t, p, a, b, bonded, 10.0), _bolt(level, length, plunge)
        diagram = _data(prop, bolt, tension=False)["min_fs"]
        assert diagram == _run(prop, bolt)[0] and _data(prop, bolt)["min_fs"] >= diagram
    assert _data(_prop("cable_bolt", STRONG, 100.0, 0.0, 30.0, INF, 10.0), _bolt(12.0, 32.0))["min_fs"] > 0.8


def test_rf4_a_simple_bolt_and_a_table_are_the_same_with_it():
    table = BoltProperty("b1", "Bolt", "#0072b2", "user_defined", table=((0.0, 100.0), (32.0, 900.0)))
    for prop in (simple(700.0), table):
        on, off = (_data(prop, _bolt(12.0, 32.0), tension=t) for t in (True, False))
        assert on["min_fs"] == off["min_fs"] and not on["orientations"][0]["warnings"]


def test_rf4_a_bolt_that_ends_before_the_rock_still_does_nothing_and_a_couple_takes_it_too():
    prop, short = _prop("cable_bolt", 900.0, 10.0, 0.0, 5.0, INF, 10.0), _bolt(39.0, 25.0)  # its base is at 28.95 m
    [orientation] = _data(prop, short)["orientations"]
    assert not [f for b in orientation["blocks"] for f in b["bolt_forces"]]
    [orientation] = _data(prop, short, bolt_force_couple=True)["orientations"]
    assert sorted(f["force"][0] for b in orientation["blocks"] for f in b["bolt_forces"]) == [-900.0, 900.0]


def test_rf5_the_result_warns_only_where_a_bolt_acts_with_more_than_its_diagram():
    from ogr_suprablock.core.toppling.warnings import toppling_warnings

    bolt = _bolt(12.0, 32.0)
    weak, strong = _prop("cable_bolt", STRONG, 100.0, 0.0, 30.0, INF, 10.0), _prop("cable_bolt", 200.0, 100.0, 0.0,
                                                                                  340.0, INF, 10.0)
    data = _data(weak, bolt)
    assert data["bolt_tension_only"] is True and [w.code for w in toppling_warnings(data)] == ["support.tension_only"]
    assert not toppling_warnings(_data(weak, bolt, tension=False)) and not toppling_warnings(_data(strong, bolt))
    row = data["orientations"][0]
    two = {"orientations": [row, {**row, "joint": 2, "warnings": [{"code": "support.tension_only",
                                                                   "fields": {"joint": "2"}}]}]}
    assert [w.code for w in toppling_warnings(two)] == ["support.tension_only.joints"]


# ------------------------------------------------------------ the project, the file, the API and the window (RF-4)


def _with(kind: str | None = None, on: bool = False):
    project = default_project("metric_kpa")
    if kind is not None:
        project = project.with_section("support", Support((_prop(kind, *default_parameters()[kind]),), (),
                                                          (_bolt(12.0, 32.0),)))
    return project.with_section("settings", replace(project.section("settings"), bolt_tension_only=on))


def test_rf4_the_setting_in_the_file_and_in_the_fingerprint():
    assert default_project("metric_kpa").section("settings").bolt_tension_only is False
    settings = _with(on=True).section("settings")
    written = SETTINGS.write(settings)
    assert written["toppling"]["bolt_tension_only"] is True and SETTINGS.read(written, "settings") == settings
    assert options_of(settings).bolt_tension_only is True
    written["toppling"]["bolt_tension_only"] = "yes"
    try:
        SETTINGS.read(written, "model.settings")
    except FieldError as error:
        assert error.path == "model.settings.toppling.bolt_tension_only"
    else:
        raise AssertionError("read")
    # it makes the results old only when a bolt moves with it
    assert model_fingerprint(_with("cable_bolt", True)) != model_fingerprint(_with("cable_bolt"))
    for kind in (None, "simple_bolt_force"):
        assert model_fingerprint(_with(kind, True)) == model_fingerprint(_with(kind))


def test_rf4_a_file_of_version_24_opens_without_it_and_with_its_results():
    data = ROOT / "tests" / "data"
    assert fileformat.CURRENT_VERSION == 30
    with analyses():
        old = fileformat.from_bytes((data / "format_v24.ogrsb").read_bytes(), UNIT_KEYS)
        current = (data / "format_v30.ogrsb").read_bytes()
        assert old.converted_from == 24 and fileformat.from_bytes(current, UNIT_KEYS).converted_from is None
        assert old.project.section("settings").bolt_tension_only is False
        assert fileformat.to_bytes(old.project, old.results, "0.0.0", "0.0.0") == current


def test_rf4_the_api_sets_it_and_the_report_says_it():
    from ogr_suprablock.api.report.texts import SETTINGS_LABELS

    with analyses():
        workspace = Workspace()
        pid = call(workspace, "project_new")["project_id"]
        assert call(workspace, "settings_get", project_id=pid)["bolt_tension_only"] is False
        call(workspace, "settings_set", project_id=pid, bolt_tension_only=True)
        assert call(workspace, "settings_get", project_id=pid)["bolt_tension_only"] is True
        assert call(workspace, "support_get", project_id=pid)["bolt_tension_only"] is True
        call(workspace, "settings_set", project_id=pid, design_fs=1.2)
        assert call(workspace, "settings_get", project_id=pid)["bolt_tension_only"] is True
    assert SETTINGS_LABELS["bolt_tension_only"]


def test_rf4_the_box_is_grey_without_a_bolt_it_moves():
    with program() as app:
        window = app.new_project()

        def page():
            window.do_project_settings()
            return window.settings_dialog, window.settings_dialog.page("Toppling")

        window.run("spot_bolts_set", compute=False, bolts=[{}])
        prop = window.run("support_get")["support"]["bolt_properties"][0]
        for kind, enabled in (("simple_bolt_force", False), ("cable_bolt", True)):
            window.run("bolt_properties_set", compute=False, properties=[{**prop, "kind": kind}])
            dialog, toppling = page()
            assert toppling.tension.isEnabled() is enabled and bool(toppling.tension.toolTip()) is not enabled, kind
            assert not toppling.tension.isChecked()
            if enabled:
                toppling.tension.setChecked(True)
                dialog.accept()
            else:
                dialog.reject()
            qapp().processEvents()
        assert window.document.project.section("settings").bolt_tension_only is True
