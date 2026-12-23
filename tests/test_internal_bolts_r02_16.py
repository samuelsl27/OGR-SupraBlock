# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-16: the bolt that ends inside the toppling blocks. Without «Internal bolts act as a force couple» it does
nothing; with it, it is its force at the head and the opposite one at its end.

The program of reference applies it as if it were anchored in the rock, with the box and without it, against its own
help; the owner decided to follow the help (2026-12-20). Its factor of safety is checked here with the bolt made long
enough to be anchored. No published factor exists for the couple, so it is checked with the equilibrium of each block
(Goodman and Bray 1976), written out here from the forces the result gives (rule 1).

The result warns of a couple and of the spot bolts that end before the rock and do nothing (owner, 2026-12-23).
"""

from __future__ import annotations

import math
from dataclasses import replace

from ogr_suprablock.core.messages import said_of
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.support.model import TREND_PLUNGE, BoltPattern, SpotBolt, Support
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results
from ogr_suprablock.core.toppling.warnings import toppling_warnings
from ogr_suprablock.i18n.es_messages import ES

from test_support_forces import simple
from test_toppling_analysis import prop, toppling_joints

#: a slope of 30 m at 70° with its upper face at 5°, overall base 40°, γ 26 kN/m³, 1 m long; joints 60/0 every 2.5 m,
#: c 5 kPa and φ 32° in the joints and the base
SLOPE = Slope(face=SlopeFace(70.0, 180.0, 30.0, False, False, 1.0), upper_face=UpperFace(5.0, 180.0, True, 7.5),
              base=Base(40.0), material=Material(26.0))
JOINTS = toppling_joints(((60.0, 0.0),), 2.5, prop("p2", 5.0, 32.0), prop("p1", 5.0, 32.0))
COHESION, TAN = 5.0, math.tan(math.radians(32.0))
#: the batch result of the program of reference for the bolt of 8 m, with the box and without it
REFERENCE = 0.683255011422225


def _support(*lengths: float) -> Support:
    """Horizontal bolts of 300 kN and ``lengths`` m at 15 m above the toe."""

    return Support((simple(300.0),), spot_bolts=tuple(
        SpotBolt("b1", length, TREND_PLUNGE, 0.0, 0.0, horizontal=0.0, vertical=15.0 / math.sin(math.radians(70.0)))
        for length in lengths))


def _data(support: Support | None, couple: bool = False) -> dict:
    return toppling_results(SLOPE, JOINTS, TopplingOptions(support=support, bolt_force_couple=couple))


def _run(length: float | None = None, couple: bool = False):
    """The toppling with one bolt of ``length`` m, or without bolts."""

    data = _data(None if length is None else _support(length), couple)
    [orientation] = data["orientations"]
    return data["min_fs"], orientation["blocks"]


def _said(data: dict) -> list[tuple[str, str | None]]:
    [orientation] = data["orientations"]
    return [(w["code"], w["fields"].get("bolts")) for w in orientation["warnings"]]


def _forces(blocks):
    return [(b["index"], f) for b in blocks for f in b["bolt_forces"]]


def test_rf1_an_internal_bolt_does_nothing_without_the_box():
    """The factor of safety is that without bolts, on the safe side of the program of reference."""

    fs, blocks = _run(8.0)
    assert _forces(blocks) == [] and fs == _run()[0]
    assert fs < REFERENCE


def test_rf1_the_program_of_reference_takes_it_as_anchored_in_the_rock():
    """Its factor for the bolt of 8 m is that of the same bolt long enough to go into the rock, with the box or not."""

    for couple in (False, True):
        fs, blocks = _run(14.0, couple)
        [(index, force)] = _forces(blocks)
        assert index == 6 and force["end"] == "head"
        assert abs(fs - REFERENCE) < 1e-7, fs


def test_rf2_the_couple_is_two_opposite_forces_on_one_line():
    """Its forces and its moments add up to nothing: it only ties the block of the head to that of the end."""

    fs, blocks = _run(8.0, couple=True)
    (first, head), (last, end) = _forces(blocks)
    assert (first, head["end"], last, end["end"]) == (6, "head", 8, "end")
    assert abs(head["force"][0] - 300.0) < 1e-9 and abs(head["force"][1]) < 1e-9
    assert all(abs(a + b) < 1e-9 for a, b in zip(head["force"], end["force"]))
    moments = [f["point"][0] * f["force"][1] - f["point"][1] * f["force"][0] for f in (head, end)]
    assert abs(sum(moments)) < 1e-6
    assert fs != _run(8.0)[0]  # rule 7: the box moves the factor of safety


def test_rf2_every_block_is_in_equilibrium_with_the_couple():
    """At the factor of safety, from the top block to the toe: along the base S = W·sin α + Pₙ − Pₙ₋₁ + the bolt; across
    it N = W·cos α + Qₙ − Qₙ₋₁ + the bolt; the moments of a block that topples about its pivot; the joint under a block
    that pushes at its limit; and the toe at the limit of its base. A block that slides pushes at the step and a third
    of its height (R01-41)."""

    fs, blocks = _run(8.0, couple=True)
    alpha, dx = math.radians(30.0), 2.5  # the base of the blocks is normal to the joints at 60°
    step = dx * math.tan(math.radians(40.0 - 30.0))
    sin, cos = math.sin(alpha), math.cos(alpha)
    assert {b["mode"] for b in blocks if b["index"] in (7, 8)} == {"sliding"}
    for k, block in enumerate(blocks):
        above = blocks[k + 1] if k + 1 < len(blocks) else None
        push, shear = (above["normal_force"], above["joint_shear"]) if above else (0.0, 0.0)
        along, across, moment = block["weight"] * sin, block["weight"] * cos, 0.0
        for force in block["bolt_forces"]:
            (fx, fz), (x, z) = force["force"], force["point"]
            fu, fv = fx * cos + fz * sin, -fx * sin + fz * cos
            along, across = along - fu, across - fv
            u, v = x * cos + z * sin - k * dx, -x * sin + z * cos - k * step
            moment += u * fv - v * fu
        assert abs(along + push - block["normal_force"] - block["base_shear"]) < 1e-6, block["index"]
        assert abs(across + shear - block["joint_shear"] - block["base_normal"]) < 1e-6, block["index"]
        if block["mode"] == "toppling":
            contact = min(block["height"], above["height"] + step)
            arm = min(step + above["height"] / 3.0, contact) if above["mode"] == "sliding" else contact
            moment += block["weight"] * (block["height"] * sin - dx * cos) / 2.0 + push * arm - shear * dx
            lever = min(block["height"], blocks[k - 1]["height"] - step)  # the top of the contact with the block below
            assert abs(moment - block["normal_force"] * lever) < 1e-6, block["index"]
        if k and block["normal_force"] > 0.0:
            below = blocks[k - 1]
            contact = min(below["height"], block["height"] + step) - step
            limit = (COHESION * contact + block["normal_force"] * TAN) / fs
            assert abs(block["joint_shear"] - limit) < 1e-6, block["index"]
    toe = blocks[0]
    assert abs(toe["base_shear"] - (COHESION * dx + toe["base_normal"] * TAN) / fs) < 1e-6


# ------------------------------------------------------------ the warnings (RF-4, RF-5)

COUPLE, SHORT = ("support.bolt_couple", None), "support.spot_bolt_short"


def test_rf4_a_couple_is_said_and_an_anchored_bolt_is_not():
    """The bolt of 8 m acts as a couple with the box; that of 14 m reaches the rock and nothing is said."""

    assert _said(_data(_support(8.0), True)) == [COUPLE]
    for couple in (False, True):
        assert _said(_data(_support(14.0), couple)) == [] == _said(_data(None, couple))


def test_rf5_the_spot_bolts_that_end_before_the_rock_and_do_nothing_are_said():
    """Without the box, those of 8 m and of 1 m (it ends in the block of its head); with it, only the second."""

    support = _support(8.0, 14.0, 1.0)
    assert _said(_data(support)) == [(SHORT, "1, 3")]
    assert _said(_data(support, True)) == [COUPLE, (SHORT, "3")]


def test_a_pattern_says_its_couples_and_not_the_rows_that_do_nothing():
    pattern = BoltPattern("b1", 8.0, TREND_PLUNGE, 0.0, 0.0, horizontal_spacing=1.0, vertical_spacing=5.0)
    support = Support((simple(300.0),), (pattern,))
    assert _said(_data(support)) == [] and _said(_data(support, True)) == [COUPLE]


def test_the_warnings_are_said_once_for_several_joints_in_both_languages():
    """Review R01-36: one warning with the numbers of the joints."""

    [row] = _data(_support(8.0, 1.0), True)["orientations"]
    others = [{"code": w["code"], "fields": {**w["fields"], "joint": "2"}} for w in row["warnings"]]
    couple, short = toppling_warnings({"orientations": [row, {**row, "joint": 2, "warnings": others}]})
    assert couple.english.startswith("Joints 1, 2: bolts that end inside") and short.english.endswith("of them: 2")
    assert couple.render(lambda text: ES[text]).startswith("Juntas 1, 2: hay bulones que acaban dentro")
    assert short.render(lambda text: ES[text]).endswith("no sostienen ninguno: 2")


def test_the_window_and_the_summary_of_the_api_give_them():
    from _gui import program

    from ogr_suprablock.api.ops import call

    project = default_project("metric_kpa").with_section("slope", SLOPE).with_section("joints", JOINTS)
    project = project.with_section("support", _support(8.0, 1.0))
    settings = project.section("settings")
    with program() as app:
        window = app.new_project()
        for couple, expected in ((False, ["and hold none of them: 1, 2"]),
                                 (True, ["act as a force couple", "and hold none of them: 2"])):
            window.document.edit("test", project.with_section("settings", replace(settings, bolt_force_couple=couple)))
            call(app.workspace, "compute", project_id=window.project_id)
            window.changed()
            notes = window.notes_label.notes
            assert all(sum(text in note for note in notes) == 1 for text in expected), notes
            assert any("force couple" in note for note in notes) is couple
            found = call(app.workspace, "project_summary", project_id=window.project_id)["results"]["toppling"]["data"]
            said = [said_of(w).english for row in found["orientations"] for w in row["warnings"]]
            assert all(any(text in s for s in said) for text in expected), said
