# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010, RF-13 to RF-15: the filters of the results."""

from __future__ import annotations

import math

from ogr_suprablock.core.messages import FieldError, ProjectError
from ogr_suprablock.core.views.filters import (
    Condition,
    Group,
    NamedFilter,
    QuickFilter,
    counts,
    filter_file,
    passing,
    read_filter,
    read_filter_file,
    read_quick,
    write_filter,
    write_quick,
)

WEDGES = {"wedges": [
    {"id": 1, "fs": 0.4, "volume": 191.9, "weight": 4988.8, "joints": [1, 3], "basal": None, "backbreak": 6.5},
    {"id": 2, "fs": 0.61, "volume": 438.4, "weight": 11398.3, "joints": [3, 4], "basal": None, "backbreak": 9.1},
    {"id": 3, "fs": math.inf, "volume": 10.0, "weight": 260.0, "joints": [1, 4], "basal": None, "backbreak": 2.0},
]}
TOPPLING = {"orientations": [{"id": 1, "fs": 0.72, "joint": 2, "volumes": {"total": 8496.2},
                              "weights": {"total": 220900.2}}]}


def _ids(found):
    return [row["id"] for row in found]


def test_each_operator():
    for operator, expected in (("=", [2]), ("!=", [1, 3]), ("<", [1]), ("<=", [1, 2]), (">", [3]), (">=", [2, 3])):
        active = NamedFilter("f", Group("and", (Condition("fs", operator, 0.61),)))
        assert _ids(passing(active, "wedge", WEDGES)) == expected, operator


def test_nested_and_or_as_the_help():
    # «Factor of Safety < 1 AND (Block Volume > 100 OR Backbreak Distance > 5)»
    root = Group("and", (Condition("fs", "<", 1.0),
                         Group("or", (Condition("volume", ">", 400.0), Condition("backbreak", ">", 9.0)))))
    assert _ids(passing(NamedFilter("f", root), "wedge", WEDGES)) == [2]
    either = Group("or", (Condition("fs", "<", 0.5), Condition("volume", "<", 20.0)))
    assert _ids(passing(NamedFilter("f", either), "wedge", WEDGES)) == [1, 3]


def test_texts_and_the_analysis():
    joint = NamedFilter("f", Group("and", (Condition("joint_2", "=", "Joint 4"),)))
    assert _ids(passing(joint, "wedge", WEDGES)) == [2, 3]
    only_toppling = NamedFilter("f", Group("and", (Condition("analysis", "=", "toppling"),)))
    assert passing(only_toppling, "wedge", WEDGES) == [] and len(passing(only_toppling, "toppling", TOPPLING)) == 1


def test_a_field_a_failure_lacks_lets_none_of_its_blocks_pass():
    active = NamedFilter("f", Group("and", (Condition("intersection_length", ">", 0.0),)))
    assert passing(active, "toppling", TOPPLING) == []


def test_the_quick_filter_is_closed_and_toppling_takes_only_the_factor_of_safety():
    quick = QuickFilter(fs=(0.4, 0.61))
    assert _ids(passing(quick, "wedge", WEDGES)) == [1, 2]
    assert _ids(passing(QuickFilter(volume=(None, 200.0)), "wedge", WEDGES)) == [1, 3]
    assert len(passing(QuickFilter(volume=(0.0, 1.0)), "toppling", TOPPLING)) == 1  # no volume filter in toppling
    assert passing(QuickFilter(fs=(0.0, 0.5)), "toppling", TOPPLING) == []
    assert QuickFilter().is_empty() and not quick.is_empty()


def test_counts_for_the_editor():
    active = NamedFilter("f", Group("and", (Condition("fs", "<", 1.0),)))
    assert counts(active, {"wedge": WEDGES, "toppling": TOPPLING, "planar": None}) == {
        "wedge": (2, 3), "toppling": (1, 1), "planar": (0, 0)}


def test_round_trip_and_file():
    found = NamedFilter("FS < 1", Group("and", (Condition("fs", "<", 1.0),
                                                Group("or", (Condition("joint_1", "=", "Joint 1"),)))))
    assert read_filter(write_filter(found), "f") == found
    assert read_filter_file(filter_file(found), "x.ogrsbfilter") == found
    quick = QuickFilter(fs=(None, 1.0), volume=(10.0, None))
    assert read_quick(write_quick(quick), "q") == quick and read_quick(None, "q") is None


def test_bad_filters_are_refused_by_their_path():
    def refused(data, code):
        try:
            read_filter(data, "views.filters[0]")
        except FieldError as error:
            assert error.said.code == code, error.said.code
            return error.path
        raise AssertionError("not refused")

    good = {"field": "fs", "operator": "<", "value": 1.0}
    assert refused({"name": "", "root": {"mode": "and", "items": []}}, "views.filter_name")
    assert refused({"name": "a", "root": {"mode": "xor", "items": []}}, "field.choice").endswith("root.mode")
    assert refused({"name": "a", "root": {"mode": "and", "items": [{**good, "field": "colour"}]}},
                   "views.unknown_field").endswith("items[0].field")
    assert refused({"name": "a", "root": {"mode": "and", "items": [{**good, "operator": "~"}]}}, "field.choice")
    assert refused({"name": "a", "root": {"mode": "and", "items": [{"field": "joint", "operator": "<",
                                                                    "value": "Joint 1"}]}}, "views.text_operator")
    assert refused({"name": "a", "root": {"mode": "and", "items": [{**good, "value": "one"}]}}, "field.type")
    try:
        read_filter_file(b"{}", "x.ogrsbfilter")
    except ProjectError as error:
        assert error.said.code == "views.not_a_filter"
    else:
        raise AssertionError("not refused")
