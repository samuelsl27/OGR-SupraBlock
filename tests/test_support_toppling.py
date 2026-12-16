# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 009, RF-12 to RF-14: the bolts on the toppling blocks, per metre of slope, anchored in the bedrock or, with
the force couple, inside the blocks; the shotcrete is not applied to the toppling."""

from __future__ import annotations

import math
from dataclasses import replace

from ogr_suprablock.core.support.model import TREND_PLUNGE, BoltPattern, Shotcrete, SpotBolt, Support
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results

from test_loads_toppling import JOINTS_78, SLOPE_78
from test_support_forces import simple

#: the heights below the crest of the five bolts of problem 7A of the verification manual of slopes, and the true dip
#: of its face (the distance along the face is the height over its sine)
HEIGHTS = (90.5, 81.5, 71.5, 62.5, 53.5)
SINE = math.sin(math.radians(56.6))
#: its five spot bolts: 6000 kN, horizontal into the slope (its face looks north), 40 m long
BOLTS = tuple(SpotBolt("b1", 40.0, TREND_PLUNGE, 180.0, 0.0, horizontal=0.0, vertical=h / SINE) for h in HEIGHTS)
PROBLEM_7A = Support((simple(6000.0),), spot_bolts=BOLTS)


def _toppling(support=None, couple=False, slope=SLOPE_78, joints=JOINTS_78):
    data = toppling_results(slope, joints, TopplingOptions(support=support, bolt_force_couple=couple))
    [orientation] = data["orientations"]
    return data, orientation


def test_a_bolt_anchored_in_the_bedrock_is_its_capacity_per_metre_at_its_head():
    """RF-13 (the theory of toppling, §6.2): a spot bolt of T in a slope of L m is T / L kN/m at its head, on the face
    at its level (R01-02), along the bolt in the section; the others none."""

    _, orientation = _toppling(replace(PROBLEM_7A, spot_bolts=BOLTS[:1]))
    acting = [(b["index"], f) for b in orientation["blocks"] for f in b["bolt_forces"]]
    [(index, force)] = acting
    assert force["source"] == "spot_bolt:1" and force["end"] == "head"
    assert abs(force["force"][0] - 6000.0 / 100.0) < 1e-9 and abs(force["force"][1]) < 1e-9
    level = 92.5 - HEIGHTS[0]
    assert abs(force["point"][1] - level) < 1e-9
    assert abs(force["point"][0] - level / math.tan(math.radians(56.6))) < 1e-9


def test_a_row_of_a_pattern_is_its_bolts_along_the_length():
    """RF-13, decision 5: each row of a pattern carries n · T / L per metre, n its bolts along the length; with the
    automatic length, the same in 25 m (review R01-25, RF-2; before it, per metre, T / Sh)."""

    pattern = BoltPattern("b1", 40.0, TREND_PLUNGE, 180.0, 0.0, horizontal_spacing=3.0, vertical_spacing=20.0)
    _, orientation = _toppling(Support((simple(600.0),), (pattern,)))
    rows = [f for b in orientation["blocks"] for f in b["bolt_forces"]]
    assert rows and all(abs(f["force"][0] - 33 * 600.0 / 100.0) < 1e-9 for f in rows)  # 33 heads in 100 m
    automatic = replace(SLOPE_78, face=replace(SLOPE_78.face, use_default_length=True))
    _, orientation = _toppling(Support((simple(600.0),), (pattern,)), slope=automatic)
    rows = [f for b in orientation["blocks"] for f in b["bolt_forces"]]
    assert rows and all(abs(f["force"][0] - 9 * 600.0 / 25.0) < 1e-9 for f in rows)  # 9 heads in 25 m


def test_a_bolt_inside_the_blocks_acts_only_as_a_force_couple():
    """RF-14: a bolt that ends inside another block does nothing without the couple; with it, its force at the head
    and the opposite one at its end; the couple moves the factor of safety (rule 7)."""

    short = replace(PROBLEM_7A, spot_bolts=tuple(replace(b, length=12.0) for b in BOLTS))
    alone, plain = _toppling(short)
    paired, couple = _toppling(short, couple=True)
    heads = [f for b in plain["blocks"] for f in b["bolt_forces"]]
    assert all(f["end"] == "head" for f in heads)
    ends = [(b["index"], f) for b in couple["blocks"] for f in b["bolt_forces"] if f["end"] == "end"]
    assert ends and all(f["force"][0] == -60.0 for _, f in ends)
    assert len([f for b in couple["blocks"] for f in b["bolt_forces"] if f["end"] == "head"]) == len(heads) + len(ends)
    assert paired["min_fs"] != alone["min_fs"] and paired["bolt_force_couple"]


def test_a_bolt_that_ends_inside_its_own_block_does_nothing():
    """Edge case of RF-14: with or without the couple."""

    tiny = replace(PROBLEM_7A, spot_bolts=(replace(BOLTS[2], length=0.5),))
    base = _toppling()[0]["min_fs"]
    for couple in (False, True):
        data, orientation = _toppling(tiny, couple=couple)
        assert all(not b["bolt_forces"] for b in orientation["blocks"]) and data["min_fs"] == base


def test_the_shotcrete_is_not_applied_to_the_toppling():
    """RF-12: the factor of safety does not change and the result says why."""

    data, _ = _toppling(Support(shotcrete=Shotcrete(True, 0.3)))
    assert data["min_fs"] == _toppling()[0]["min_fs"]
    assert [n["code"] for n in data["notes"]] == ["support.shotcrete_toppling"]
    assert _toppling()[0]["notes"] == []


def test_the_bolts_of_problem_7a():
    """Problem 7A of the verification manual of slopes (bolts) and 7B (their point loads): the slope of problem 1
    (H 92.5 m, face 56.6°, upper face 4°, base 36°, 100 m long, joints 60° every 10 m, φ 38.15°, γ 25 kN/m³) with five
    bolts of 6000 kN, horizontal, 40 m long, at 90.5 … 53.5 m below the crest: FS 1.04 in its table (±0.005; its
    figure, 1.039)."""

    data, orientation = _toppling(PROBLEM_7A)
    assert abs(data["min_fs"] - 1.04) < 5e-3
    assert sum(len(b["bolt_forces"]) for b in orientation["blocks"]) == 5
