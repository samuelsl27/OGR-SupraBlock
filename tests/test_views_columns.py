# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010, RF-10, RF-17, RF-25: the catalogue of the columns of the table of results."""

from __future__ import annotations

import math

from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.views.columns import (
    COLUMNS,
    QUANTITIES,
    Text,
    column,
    context,
    default_columns,
    rows,
    sort_key,
    value,
)

_RESULTS = {}


def _results():
    if not _RESULTS:
        project = default_project("metric_kpa")
        _RESULTS["project"] = project
        _RESULTS.update({k: r.data for k, r in compute(project).items()})
    return _RESULTS


def test_the_default_columns_of_each_failure_are_those_of_the_spec():
    assert default_columns("wedge") == ("id", "fs", "volume", "weight", "driving_force", "resisting_force",
                                        "required_pressure", "joint_1", "joint_2")
    assert default_columns("planar") == ("id", "fs", "volume", "height", "driving_force", "resisting_force",
                                         "required_pressure", "joint")
    assert default_columns("toppling") == ("id", "fs", "joint")


def test_keys_are_unique_and_quantities_known():
    for analysis, columns in COLUMNS.items():
        keys = [c.key for c in columns]
        assert len(keys) == len(set(keys)), analysis
        assert all(c.quantity in QUANTITIES for c in columns), analysis
    # every datum of the batch output of the reference has its column (decision 6): 44 of the wedge but its 2 joint
    # infos named apart, 28 of the planar block, the toppling with the flexural and shear volumes of spec 018
    assert len(COLUMNS["wedge"]) >= 44 and len(COLUMNS["planar"]) >= 28 and len(COLUMNS["toppling"]) >= 14


def test_every_column_reads_its_datum_from_the_default_project():
    got = _results()
    ctx = context(got["project"])
    for analysis in ("wedge", "planar", "toppling"):
        found = rows(analysis, got[analysis])
        assert found, analysis
        for col in COLUMNS[analysis]:
            v = value(col, found[0], ctx)
            if col.quantity == "text":
                assert v is None or isinstance(v, Text), (analysis, col.key)
            else:
                assert v is None or isinstance(v, (int, float)), (analysis, col.key, v)
    wedge = rows("wedge", got["wedge"])[0]
    assert value(column("wedge", "fs"), wedge) == wedge["fs"]
    assert value(column("wedge", "force_joint_1"), wedge) == wedge["faces"][0]["normal_force"]
    assert value(column("wedge", "force_basal"), wedge) == 0.0  # no basal joint: 0, as the reference writes
    assert value(column("wedge", "slope_height"), wedge, ctx) == got["project"].section("slope").face.height
    assert value(column("wedge", "joint_1"), wedge).english() == "Joint 1"
    assert value(column("wedge", "basal_joint"), wedge) is None


def test_the_toppling_blocks_have_their_details():
    got = _results()
    orientation = rows("toppling", got["toppling"])[0]
    block = orientation["blocks"][0]
    # spec 018: the kind of block and the needs of a column belong to the block flexure toppling, empty with the block
    # toppling of the default project; R02-03, RF-2: the bolts of a block, none without support (their force, 0)
    empty = ("column", "flexural_force", "shearing_force", "bolts",
             "above_flexural", "above_shearing")  # R02-24: the same needs, of the block above
    assert value(column("toppling_blocks", "bolt_force"), block) == 0.0
    for col in COLUMNS["toppling_blocks"]:
        if col.key in empty:
            assert value(col, block) is None, col.key
        else:
            assert value(col, block) is not None, col.key
    assert value(column("toppling_blocks", "mode"), block).key in ("Stable", "Toppling", "Sliding")


def test_infinity_and_missing_values_sort_last_both_ways():
    values = [2.0, math.inf, None, 0.5, 1.0]
    up = sorted(values, key=sort_key)
    down = sorted(values, key=lambda v: sort_key(v, True), reverse=True)
    assert up[:3] == [0.5, 1.0, 2.0] and set(map(str, up[3:])) == {"inf", "None"}
    assert down[:3] == [2.0, 1.0, 0.5] and set(map(str, down[3:])) == {"inf", "None"}


def test_no_rows_without_a_result():
    assert rows("wedge", None) == [] and rows("planar", {}) == []
