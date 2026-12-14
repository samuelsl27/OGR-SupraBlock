# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-36, RF-2: the warnings of the toppling said once, with their joints or how many samples.

A warning of the toppling is written once per joint (specs 006, 008, 018), and in a probabilistic analysis each sample
is a joint: 10 000 samples gave 10 000 warnings, all in the status bar, which made the window wider than any screen.
"""

from __future__ import annotations

from ogr_suprablock.core.messages import say
from ogr_suprablock.core.toppling.warnings import joint_ranges, toppling_warnings


def _row(joint: int, *warnings, sample: int | None = None) -> dict:
    row = {"joint": joint, "warnings": [w.as_dict() for w in warnings]}
    if sample is not None:
        row["sample"] = sample
    return row


def _data(rows, samples: int | None = None) -> dict:
    data = {"orientations": rows}
    if samples is not None:
        data["probabilistic"] = {"samples": samples}
    return data


def test_the_joints_are_written_in_runs():
    assert joint_ranges(["1"]) == "1"
    assert joint_ranges(["3", "1", "2", "8", "5", "4"]) == "1–5, 8"
    assert joint_ranges(["2", "4"]) == "2, 4"
    assert joint_ranges(["1", "2", "1"]) == "1, 2"  # a run of two is not worth a dash
    assert joint_ranges(["7", "6", "5"]) == "5–7"
    assert joint_ranges(["x", "2"]) == "2, x"  # a number that is not whole stays as it is, at the end


def test_one_joint_says_its_warning_as_before():
    upslope = say("toppling.upslope", joint=1)
    found = toppling_warnings(_data([_row(1, upslope)]))
    assert [s.english for s in found] == ["The blocks of joint 1 may topple upslope"]


def test_the_same_warning_in_several_joints_is_said_once_with_them():
    rows = [_row(j, say("toppling.upslope", joint=j)) for j in (1, 2, 3, 4, 5, 8)]
    rows.append(_row(9))  # a joint without warning
    found = toppling_warnings(_data(rows))
    assert [s.english for s in found] == ["The blocks of joints 1–5, 8 may topple upslope"]


def test_different_warnings_stay_apart_in_the_order_they_come():
    rows = [_row(1, say("loads.point_off_blocks", joint=1, rows="2"), say("toppling.upslope", joint=1)),
            _row(2, say("loads.point_off_blocks", joint=2, rows="2")),
            _row(3, say("loads.point_off_blocks", joint=3, rows="1, 2"))]
    found = [s.english for s in toppling_warnings(_data(rows))]
    assert found == ["Joints 1, 2: the point loads 2 fall on no toppling block and are left out of their toppling",
                     "The blocks of joint 1 may topple upslope",
                     "Joint 3: the point loads 1, 2 fall on no toppling block and are left out of its toppling"]


def test_a_warning_in_many_samples_is_said_once_with_how_many():
    rows = [_row(1, say("toppling.upslope", joint=1), sample=s) for s in range(1, 1001)]
    rows += [_row(1, sample=s) for s in range(1001, 1201)]  # samples without the warning
    found = toppling_warnings(_data(rows, samples=1500))
    assert [s.english for s in found] == ["The blocks of joint 1 may topple upslope (in 1000 of 1500 samples)"]


def test_a_sample_with_two_rows_of_the_warning_counts_once():
    rows = [_row(j, say("toppling.upslope", joint=j), sample=s) for s in (1, 2, 3) for j in (1, 2)]
    found = toppling_warnings(_data(rows, samples=10))
    assert [s.english for s in found] == ["The blocks of joints 1, 2 may topple upslope (in 3 of 10 samples)"]


def test_the_base_of_the_flexure_that_changes_with_each_sample_gives_one_warning():
    """The straight base of the block flexure toppling is perpendicular to the joint (spec 018, RF-5): its angle
    changes with the dip sampled, so it is left out of the grouped warning."""

    rows = [_row(1, say("toppling.flexure_base", joint=1, base=f"{20 + s / 10:g}", given="30"), sample=s)
            for s in range(1, 51)]
    found = toppling_warnings(_data(rows, samples=50))
    assert [s.english for s in found] == [
        "Joint 1: the block flexure toppling takes a straight base perpendicular to the joint of each sample, not the "
        "overall base inclination of the slope (30°) (in 50 of 50 samples)"]
    rows = [_row(j, say("toppling.flexure_base", joint=j, base=f"{20 + j:g}", given="30")) for j in (1, 2)]
    assert [s.english for s in toppling_warnings(_data(rows))] == [
        "Joints 1, 2: the block flexure toppling takes a straight base perpendicular to each joint, not the overall base "
        "inclination of the slope (30°)"]
    same = [_row(1, say("toppling.flexure_base", joint=1, base="21", given="30"), sample=s) for s in (1, 2)]
    assert [s.english for s in toppling_warnings(_data(same, samples=2))] == [
        "Joint 1: the block flexure toppling takes a straight base perpendicular to the joint (21°), not the overall "
        "base inclination of the slope (30°) (in 2 of 2 samples)"]


def test_a_result_without_orientations_or_warnings_says_nothing():
    assert toppling_warnings(None) == []
    assert toppling_warnings({}) == []
    assert toppling_warnings(_data([_row(1), _row(2)])) == []
