# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 015, RF-2 to RF-6 (decisions 5, 9 and 11): the failure mode filter on the blocks of the wedge and the planar
failure, in the deterministic and the probabilistic results, the sensitivity, the optimized support and the bench
design."""

from __future__ import annotations

from dataclasses import replace

from _probabilistic import tutorial_5

from ogr_suprablock.core.modes.filtering import admitted, categories, split, upslope
from ogr_suprablock.core.modes.model import BLOCK_OPTIONS, JOINT_OPTIONS, OPTIONS, ModeFilter
from ogr_suprablock.core.probabilistic.run import run
from ogr_suprablock.core.project.compute import ANALYSES
from ogr_suprablock.core.project.model import default_project

#: one row of each mode, as the results of specs 004 and 005 write them, and the options it falls under
ROWS = {
    "both": ({"mode": "sliding_two", "sliding_on": ["joint_1", "joint_2"], "sliding": {"plunge": 30.0}}, ("both",)),
    "joint_1": ({"mode": "sliding_one", "sliding_on": ["joint_1"], "sliding": {"plunge": 30.0}}, ("joint_1",)),
    "joint_2": ({"mode": "sliding_one", "sliding_on": ["joint_2"], "sliding": {"plunge": 30.0}}, ("joint_2",)),
    "basal": ({"mode": "sliding_one", "sliding_on": ["basal"], "sliding": {"plunge": 10.0}}, ("basal",)),
    "joint_1_basal": ({"mode": "sliding_two", "sliding_on": ["basal", "joint_1"], "sliding": {"plunge": 10.0}},
                      ("joint_1_basal",)),
    "joint_2_basal": ({"mode": "sliding_two", "sliding_on": ["joint_2", "basal"], "sliding": {"plunge": 10.0}},
                      ("joint_2_basal",)),
    "stable": ({"mode": "stable", "sliding_on": [], "sliding": {"plunge": None}}, ("stable",)),
    "falls": ({"mode": "falls", "sliding_on": [], "sliding": {"plunge": 90.0}}, ("lose_contact",)),
    "lifts": ({"mode": "lifts", "sliding_on": [], "sliding": {"plunge": -60.0}}, ("lose_contact",)),
    "upslope": ({"mode": "sliding_one", "sliding_on": ["joint_2"], "sliding": {"plunge": -5.0}},
                ("joint_2", "upslope")),
}


def _only(*admitted_options: str) -> ModeFilter:
    """The filter applied that admits only ``admitted_options``."""

    return ModeFilter(applied=True, **{option: option in admitted_options for option in OPTIONS})


def _computed(project, analysis: str, found: ModeFilter | None = None) -> dict:
    if found is not None:
        project = project.with_section("mode_filter", found)
    return ANALYSES[analysis].compute(project, lambda: False, None)


# ------------------------------------------------------------ T2: the categories and the decision


def test_each_mode_falls_under_its_option():
    """Decision 5: two faces, one face, the basal joint, stable, falls or lifts (loses contact), upslope."""

    for name, (row, expected) in ROWS.items():
        assert categories("wedge", row) == expected, name
    assert upslope(ROWS["upslope"][0]) and not upslope(ROWS["lifts"][0])  # a lifting block does not slide
    # the planar block slides on its plane: joint 1 of the block (decision 5)
    assert categories("planar", {"mode": "sliding_one", "sliding": {"plunge": 30.0}}) == ("joint_1",)
    assert categories("wedge", {"mode": "none"}) == ()


def test_each_option_excludes_its_mode_and_only_it():
    """Rule 7 and RF-2: clearing one option excludes the blocks of that mode and no other; the excluded one says why."""

    rows = [row for row, _ in ROWS.values()]
    for option in OPTIONS:
        found = ModeFilter(applied=True, **{option: False})
        kept, out = split("wedge", rows, found)
        names = [name for name, (_, expected) in ROWS.items() if option in expected]
        assert len(out) == len(names) and len(kept) == len(rows) - len(names), option
        assert all(o["excluded_by"] == option for o in out), option
    # a block sliding upslope on joint 2 is excluded by either option, and says the first of the dialog
    _, out = split("wedge", [ROWS["upslope"][0]], ModeFilter(applied=True, joint_2=False, upslope=False))
    assert [o["excluded_by"] for o in out] == ["joint_2"]
    _, out = split("wedge", [ROWS["upslope"][0]], ModeFilter(applied=True, upslope=False))
    assert [o["excluded_by"] for o in out] == ["upslope"]


def test_a_filter_that_excludes_nothing_changes_nothing():
    """«Casos límite»: not applied, or applied with every box ticked."""

    rows = [row for row, _ in ROWS.values()]
    for found in (None, ModeFilter(), ModeFilter(applied=True), ModeFilter(applied=False, both=False)):
        kept, out = split("wedge", rows, found)
        assert out == [] and kept == rows
    assert admitted("wedge", rows, ModeFilter(applied=True)).all()
    assert len(JOINT_OPTIONS) + len(BLOCK_OPTIONS) == len(OPTIONS)


# ------------------------------------------------------------ T3: in the results of the wedge and the planar failure


def test_the_wedge_of_the_default_project_is_excluded_with_its_mode():
    """RF-2, RF-3, RF-5: the wedge slides on both joints; clearing that option excludes it: no critical wedge, the
    reason of RF-5 (not «no block is formed»), the filter said in the result; its number does not change (decision
    9)."""

    project = default_project("metric_kpa")
    plain = _computed(project, "wedge")
    [wedge] = plain["wedges"]
    assert wedge["mode"] == "sliding_two" and plain["excluded"] == [] and not plain["mode_filter"]["applied"]
    data = _computed(project, "wedge", ModeFilter(applied=True, both=False))
    assert data["wedges"] == [] and data["critical"] is None and data["min_fs"] is None
    [out] = data["excluded"]
    assert out["excluded_by"] == "both" and out["id"] == wedge["id"] and out["fs"] == wedge["fs"]
    assert data["reason"]["code"] == "filter.all_excluded"
    assert data["mode_filter"] == {"applied": True, "excludes": ["both"]}
    # clearing another option leaves it
    other = _computed(project, "wedge", ModeFilter(applied=True, joint_1=False, stable=False))
    assert len(other["wedges"]) == 1 and other["critical"] == wedge["id"] and other["excluded"] == []


def test_the_planar_block_slides_on_joint_1_and_the_toppling_has_no_filter():
    """Decision 5 and RF-6."""

    project = default_project("metric_kpa")
    data = _computed(project, "planar", ModeFilter(applied=True, joint_1=False))
    assert data["blocks"] == [] and data["excluded"][0]["excluded_by"] == "joint_1"
    assert data["reason"]["code"] == "filter.all_excluded"
    kept = _computed(project, "planar", ModeFilter(applied=True, both=False, joint_2=False))
    assert len(kept["blocks"]) == 1
    everything = ModeFilter(applied=True, **{option: False for option in OPTIONS})
    assert _computed(project, "toppling", everything) == _computed(project, "toppling")


def test_the_critical_block_is_the_least_admitted_one():
    """RF-2: the blocks excluded do not count for the critical block nor for the least factor of safety."""

    project = tutorial_5()
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=False))
    plain = _computed(project, "wedge")
    critical = next(w for w in plain["wedges"] if w["id"] == plain["critical"])
    option = categories("wedge", critical)[0]
    data = _computed(project, "wedge", ModeFilter(applied=True, **{option: False}))
    assert all(w["id"] != critical["id"] for w in data["wedges"])
    assert data["min_fs"] == min(w["fs"] for w in data["wedges"]) >= plain["min_fs"]
    assert sorted(w["id"] for w in data["wedges"] + data["excluded"]) == [w["id"] for w in plain["wedges"]]


def test_the_sensitivity_and_the_optimization_see_the_filter():
    """Decision 11: the filter reaches the sensitivity (spec 011) and the optimized support (spec 009)."""

    from ogr_suprablock.core.sensitivity.sweep import _results
    from ogr_suprablock.core.sensitivity.variables import Block
    from ogr_suprablock.core.support.optimize import _least_fs

    project = default_project("metric_kpa").with_section("mode_filter", ModeFilter(applied=True, both=False))
    support = project.section("support")
    assert _results(project, Block("wedge", joints=(1, 2)), support)["wedges"] == []
    assert _least_fs(project, support)["wedge"] is None


# ------------------------------------------------------------ T4: the probabilistic analysis and the bench design


def _failed_by(data, option, design=1.0):
    return sum(1 for row in data["wedges"] if row["fs"] < design and option in categories("wedge", row))


def test_the_blocks_excluded_count_as_generated_and_invalid():
    """NFR (f) (identities of the counts of spec 012): the same blocks generated with the filter and without it; valid
    plus invalid make the generated; failing on joint 1 only, on joint 2 only and on both (three analyses with the
    filter) make those failing by sliding without it."""

    project = tutorial_5(samples=60)
    plain = run(project, "wedge", count=1)
    total = plain["probabilistic"]["summary"]
    sliding = sum(_failed_by(plain, option) for option in ("both", "joint_1", "joint_2"))
    assert sliding > 0
    failed = 0
    for option in ("both", "joint_1", "joint_2"):
        data = run(project.with_section("mode_filter", _only(option, "upslope", "stable")), "wedge", count=1)
        found = data["probabilistic"]["summary"]
        assert found["generated"] == total["generated"], option
        assert found["valid"] + found["invalid"] == found["generated"], option
        assert found["valid"] == len(data["wedges"]) and found["valid"] < total["valid"], option
        assert all(row["excluded_by"] for row in data["excluded"])
        assert len(data["wedges"]) + len(data["excluded"]) == len(plain["wedges"])
        failed += found["failed"]
    assert failed == sliding


def test_the_reason_of_a_probabilistic_result_says_the_filter():
    """RF-5 in a probabilistic result: every block formed is excluded."""

    project = tutorial_5(samples=8)
    everything = ModeFilter(applied=True, **{option: False for option in OPTIONS})
    data = run(project.with_section("mode_filter", everything), "planar", count=1)
    assert data["blocks"] == [] and data["excluded"] and data["reason"]["code"] == "filter.all_excluded"
    assert data["probabilistic"]["summary"]["valid"] == 0


def test_the_bench_design_counts_the_blocks_excluded():
    """RF-2 (decision 11): the blocks the filter excludes are generated and invalid in the bench design too."""

    from ogr_suprablock.core.bench.design import _rows_and_generated
    from ogr_suprablock.core.probabilistic.variables import draw

    project = tutorial_5(samples=12)
    samples = draw(project)
    rows, generated = _rows_and_generated(project, "wedge", samples, lambda: False, None, 1)
    filtered = project.with_section("mode_filter", ModeFilter(applied=True, both=False))
    kept, same = _rows_and_generated(filtered, "wedge", samples, lambda: False, None, 1)
    assert same == generated and len(kept) < len(rows)
