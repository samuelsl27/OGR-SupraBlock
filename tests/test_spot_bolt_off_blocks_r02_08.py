# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-08: a spot bolt that goes through no wedge or no planar block of a failure acts on none, and the result says so.

The numbers are external (rule 1): the batch results of the program of reference (15 digits, its name not written, rule
9) of two models, where both programs agree: a wedge without bolts and with the two bolts that go through it, and the
spot bolt of its tutorial 4 of slopes where it goes through the critical wedge and the planar block. Where the bolt goes
through none, the factor is that of the model without it (Cyrus and Beck 1978: a bolt acts from a free face to beyond a
joint).
"""

from __future__ import annotations

import math
from dataclasses import replace

from _probabilistic import tutorial_5
from test_support_forces import simple
from test_toppling_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

from ogr_suprablock.core.joints.model import Orientation, default_joints
from ogr_suprablock.core.messages import said_of
from ogr_suprablock.core.modes.model import ModeFilter
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.probabilistic.run import run
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import Slope, SlopeFace, UpperFace
from ogr_suprablock.core.support.model import TREND_PLUNGE, BoltPattern, SpotBolt, Support
from ogr_suprablock.core.support.warnings import spot_bolt_warnings
from ogr_suprablock.core.wedge import analysis as wedge_analysis
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results
from ogr_suprablock.i18n.es_messages import ES

WEDGES = "support.spot_bolt_off_wedges"
PLANAR = "support.spot_bolt_off_planar"
#: the wedge: a face 65/185 of 20 m, the upper face 12/185, 26 kN/m³; its factor without bolts and with the bolts 1 and 2
SLOPE = Slope(face=SlopeFace(dip=65.0, dip_direction=185.0, height=20.0, use_default_length=True),
              upper_face=UpperFace(dip=12.0, dip_direction=185.0, use_default_bench_width=True))
SLOPE = replace(SLOPE, material=replace(SLOPE.material, unit_weight=26.0))
BARE, HELD_BY_TWO = 1.04271846272302, 1.40240424143733
#: tutorial 4 with its bolt through the critical wedge and through the planar block; without it, 0.700 published
WEDGE_HELD, PLANAR_HELD, PLANAR_BARE = 2.14617744641901, 0.794115129950143, 0.700


def _joints():
    joints = default_joints()
    first = joints.properties[0]
    first = replace(first, model="mohr_coulomb", waviness=0.0,
                    parameters={**first.parameters, "mohr_coulomb": (5.0, 32.0, 0.0)})
    family = replace(joints.families[0], included=True, orientations=(Orientation(45.0, 125.0, first.key),
                                                                       Orientation(70.0, 225.0, first.key)))
    return replace(joints, properties=(first,) + joints.properties[1:],
                   families=(family,) + tuple(replace(f, included=False) for f in joints.families[1:]))


def _at(x: float, depth: float, length: float = 12.0) -> SpotBolt:
    """A bolt 5/10 of 12 m, ``x`` m east and ``depth`` m under the crest on the slope face."""

    turn, tan = math.radians(5.0), math.tan(math.radians(65.0))
    east, north = x - depth / tan * math.sin(turn), -depth / tan * math.cos(turn)
    # along the crest, to the right of who looks at the face: the azimuth 095
    return SpotBolt("b1", length, TREND_PLUNGE, 5.0, 10.0,
                    horizontal=east * math.cos(turn) - north * math.sin(turn),
                    vertical=depth / math.sin(math.radians(65.0)))


def _wedges(*bolts, patterns=(), **options) -> dict:
    support = Support((simple(1500.0),), patterns=tuple(patterns), spot_bolts=bolts)
    return wedge_results(SLOPE, _joints(), WedgeOptions(support=support, **options))


def _down(d: float) -> Support:
    return Support((simple(7097.7),), spot_bolts=(SpotBolt("b1", 20.0, TREND_PLUNGE, 225.0, 15.0,
                                                           horizontal=2.9624401600569854, vertical=d),))


def _said(data: dict) -> list[tuple[str, str]]:
    return [(w["code"], w["fields"]["bolts"]) for w in data["warnings"]]


ONE, TWO, THREE, FAR = _at(-1.0, 4.0), _at(0.0, 8.0), _at(1.0, 12.0), _at(15.0, 8.0)


# ------------------------------------------------------------ T1, T2: the wedge and the planar block


def test_the_bolts_beside_the_wedge_do_not_act_and_are_said():
    """RF-1, RF-2: the bolts 1 and 2 hold the wedge and nothing is said; the 3, its head beside the wedge, and one 15 m
    along the crest leave the factor without bolts, where the program of reference gives 1.20988 with any of them."""

    held = _wedges(ONE, TWO)
    assert abs(held["min_fs"] - HELD_BY_TWO) < 1e-9 and held["warnings"] == []
    assert held["wedges"][0]["support"]["spot_bolts"] == [1, 2]
    for bolt in (THREE, FAR):
        alone = _wedges(bolt)
        assert abs(alone["min_fs"] - BARE) < 1e-9 and _said(alone) == [(WEDGES, "1")]
        assert alone["wedges"][0]["support"]["spot_bolts"] == []
    three = _wedges(ONE, TWO, THREE)
    assert abs(three["min_fs"] - HELD_BY_TWO) < 1e-9 and _said(three) == [(WEDGES, "3")]
    assert _said(_wedges(THREE, ONE, FAR, THREE, FAR)) == [(WEDGES, "1, 3–5")]


def test_the_bolt_of_tutorial_4_down_the_face():
    """RF-1: with three wedges, the bolt 4.5 m down has left the critical one and goes through another: nothing is said;
    from 5 m it goes through none. The planar block, down to 13.5 m; not at 16 m."""

    for d, wedge_said, planar_said in ((3.0, False, False), (4.5, False, False), (5.0, True, False),
                                       (13.5, True, False), (16.0, True, True)):
        wedge = wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS, WedgeOptions(support=_down(d)))
        planar = planar_results(TUTORIAL_1, TUTORIAL_1_JOINTS, PlanarOptions(support=_down(d)))
        assert _said(wedge) == ([(WEDGES, "1")] if wedge_said else []), d
        assert _said(planar) == ([(PLANAR, "1")] if planar_said else []), d
        if d == 3.0:
            assert abs(wedge["min_fs"] - WEDGE_HELD) < 1e-9
        assert abs(planar["min_fs"] - (PLANAR_BARE if planar_said else PLANAR_HELD)) < (5e-4 if planar_said else 1e-9)


def test_a_bolt_that_ends_inside_the_wedge_is_said():
    """RF-1: the bolt 1, 20 cm long, enters the wedge and ends in it."""

    short = _wedges(replace(ONE, length=0.2))
    assert abs(short["min_fs"] - BARE) < 1e-9 and _said(short) == [(WEDGES, "1")]


def test_a_pattern_and_a_failure_without_blocks_say_nothing():
    pattern = BoltPattern("b1", 12.0, TREND_PLUNGE, 5.0, 10.0, horizontal_spacing=100.0, vertical_spacing=100.0,
                          horizontal_offset=40.0)
    assert _wedges(patterns=(pattern,))["warnings"] == [] and _wedges()["warnings"] == []
    joints = _joints()
    alone = replace(joints.families[0], orientations=joints.families[0].orientations[:1])
    none = wedge_results(SLOPE, replace(joints, families=(alone,) + joints.families[1:]),
                         WedgeOptions(support=Support((simple(1500.0),), spot_bolts=(FAR,))))
    assert not none["wedges"] and none["warnings"] == []


def test_a_wedge_the_filter_leaves_out_counts():
    """The bolt that goes through a wedge the mode filter excludes is well placed."""

    mode = _wedges(ONE)["wedges"][0]
    options = {"sliding_two": {"both": False}, "sliding_one": {"joint_1": False, "joint_2": False}}[mode["mode"]]
    data = _wedges(ONE, FAR, mode_filter=ModeFilter(applied=True, **options))
    assert not data["wedges"] and len(data["excluded"]) == 1 and _said(data) == [(WEDGES, "2")]


def test_the_list_of_bolts_not_kept_or_not_asked_for_says_the_same():
    """With more than ``MOST_BOLTS`` only the critical block keeps its list, and the optimization asks for none: the
    numbers of the spot bolts stay. At 4.5 m the bolt goes through a wedge that is not the critical one."""

    before = wedge_analysis.MOST_BOLTS
    wedge_analysis.MOST_BOLTS = 0
    try:
        data = wedge_results(TUTORIAL_1, TUTORIAL_1_JOINTS, WedgeOptions(support=_down(4.5)))
    finally:
        wedge_analysis.MOST_BOLTS = before
    assert not any(w["support"]["bolts"] for w in data["wedges"]) and data["warnings"] == []
    assert _said(_wedges(ONE, FAR, bolt_details=False)) == [(WEDGES, "2")]


def test_a_result_saved_before_says_nothing():
    data = _wedges(FAR)
    del data["wedges"][0]["support"]["spot_bolts"]
    assert spot_bolt_warnings("wedge", data) == [] == spot_bolt_warnings("wedge", None)
    assert spot_bolt_warnings("toppling", {"orientations": []}) == []


# ------------------------------------------------------------ T3: the samples


def test_the_samples_are_counted_by_the_bolts_that_act_in_each():
    """RF-1b: the bolt 1 goes through the planar block in some samples only and the 2 in none; the counts are those of
    the bolts that act (their list) in the samples that form a block."""

    bolts = (_down(15.0).spot_bolts[0], replace(_down(3.0).spot_bolts[0], horizontal=60.0))
    project = tutorial_5(samples=40).with_section("support", replace(_down(1.0), spot_bolts=bolts))
    data = run(project, "planar", count=1)
    acting: dict[int, set] = {}
    for row in data["blocks"]:
        acting.setdefault(row["sample"], set()).update(b["source"] for b in row["support"]["bolts"])
    missing = [sum(f"spot_bolt:{n}" not in found for found in acting.values()) for n in (1, 2)]
    assert 0 < missing[0] < missing[1] == len(acting) <= 40, missing
    second, first = (said_of(w) for w in data["warnings"])
    assert second.english.endswith(f"and hold none: 2 (in {missing[1]} of 40 samples)")
    assert first.english.endswith(f"and hold none: 1 (in {missing[0]} of 40 samples)")
    assert first.render(ES.get) == "Bulones sueltos que no atraviesan ningún bloque plano, de una cara libre a más allá " \
                                   f"de su junta, y no sostienen ninguno: 1 (en {missing[0]} de 40 muestras)"


# ------------------------------------------------------------ T4: the window and the API


def _project():
    return default_project("metric_kpa").with_section("slope", TUTORIAL_1).with_section(
        "joints", TUTORIAL_1_JOINTS).with_section("support", _down(16.0))


def test_the_summary_of_the_project_gives_the_warnings():
    from ogr_suprablock.api.client import Api

    api = Api(auto_compute=False)
    pid = api.project_new()["project_id"]
    api.workspace.get(pid).edit("test", _project())
    api.compute(pid, everything=True)
    results = api.project_summary(pid)["results"]
    assert _said(results["wedge"]["data"]) == [(WEDGES, "1")] and _said(results["planar"]["data"]) == [(PLANAR, "1")]


def test_the_window_says_it_in_the_status_bar_and_in_the_list_in_both_languages():
    from _gui import program

    from ogr_ui.i18n import set_language

    from ogr_suprablock.api.ops import call

    with program() as app:
        for language, wedge, planar in (("en", "go through no wedge", "go through no planar block"),
                                        ("es", "no atraviesan ninguna cuña", "no atraviesan ningún bloque plano")):
            set_language(language)
            window = app.new_project()
            window.document.edit("test", _project())
            call(app.workspace, "compute", project_id=window.project_id)
            window.changed()
            notes = window.notes_label.notes
            assert sum(wedge in n for n in notes) == 1 and sum(planar in n for n in notes) == 1, notes
            window.do_calculation_warnings()
            shown = window.warnings_dialog.list
            texts = [shown.item(i).text() for i in range(shown.count())]
            assert any(wedge in t for t in texts) and any(planar in t for t in texts), texts
            window.document.edit("test", _project().with_section("support", _down(3.0)))
            call(app.workspace, "compute", project_id=window.project_id)
            window.changed()
            assert not any(wedge in n or planar in n for n in window.notes_label.notes)
