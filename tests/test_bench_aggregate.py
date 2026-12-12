# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 013, RF-11 to RF-14, RF-16: what the bench design gives for each bench face angle from the blocks of its
analyses: counts and probabilities, the quantile of the threshold, the cells, the reliability of a cell, the normalized
frequency and the recommended angles."""

from __future__ import annotations

import math

from ogr_suprablock.core.bench.aggregate import angle_summary, cell_of, finish, quantile, reliable, spill_of
from ogr_suprablock.core.bench.model import Design
from ogr_suprablock.core.bench.spill import planar_spill, wedge_spill


def _wedge(fs, backbreak, volume=10.0, length=5.0):
    return {"fs": fs, "backbreak": backbreak, "volume": volume, "crest_length": length}


def test_the_quantile_is_the_inverse_of_the_cumulative_frequency():
    values = [5.0, 1.0, 4.0, 2.0, 3.0]
    assert quantile(values, 80.0) == 4.0  # 4 of 5 values (80 %) are at most 4
    assert quantile(values, 81.0) == 5.0 and quantile(values, 100.0) == 5.0
    assert quantile(values, 20.0) == 1.0 and quantile(values, 1.0) == 1.0
    assert quantile([], 80.0) == 0.0


def test_the_cell_of_a_backbreak():
    """Bench width 7 m, 20 cells of 0.35 m: 0.4 m is in the second cell (0.35 to 0.7 m, tutorial 6 of the reference);
    7 m at the edge, in the last."""

    assert cell_of(0.4, 7.0, 20) == 1 and cell_of(0.0, 7.0, 20) == 0 and cell_of(0.34, 7.0, 20) == 0
    assert cell_of(7.0, 7.0, 20) == 19 and cell_of(7.0000001, 7.0, 20) == 19


def test_the_counts_and_the_probabilities_of_an_angle():
    design = Design(cells=2, threshold=50.0)
    rows = [_wedge(0.8, 1.0, 10.0), _wedge(0.9, 6.0, 30.0), _wedge(1.5, 2.0), _wedge(3.0, 5.0)]
    rows[3]["fs"] = None  # stable without limit: stable, never failed
    second = [_wedge(0.5, 1.0), _wedge(2.0, 1.5), _wedge(0.5, 6.5)]
    found = angle_summary("wedge", 60.0, 7.0, design, 1.0, rows, 10, (second, 5))
    assert (found["generated"], found["valid"], found["failed"]) == (10, 4, 2)
    assert found["probability_of_failure"] == 0.2 and found["probability_of_sliding"] == 0.5
    assert found["mean_volume"] == 20.0
    assert found["backbreak"] == 1.0  # 50 % of the failed (1 m and 6 m)
    spills = sorted(wedge_spill(v, 5.0, 60.0) for v in (10.0, 30.0))
    assert found["spill"] == spills[0] and found["minimum_width"] == 1.0 + spills[0]
    cells = found["cells"]
    assert cells["valid"] == [2, 2] and cells["failed"] == [1, 1]
    assert cells["second_valid"] == [2, 1] and cells["second_failed"] == [1, 1] and cells["second_generated"] == 5


def test_an_angle_without_failures_and_the_toppling():
    found = angle_summary("wedge", 45.0, 7.0, Design(), 1.0, [_wedge(1.4, 1.0)], 3)
    assert found["no_failures"] and found["minimum_width"] == 0.0 and found["mean_volume"] is None
    toppling = angle_summary("toppling", 45.0, 7.0, Design(), 1.0, [{"fs": 0.8}, {"fs": 1.2}], 4)
    assert toppling["probability_of_failure"] == 0.25 and toppling["cells"] is None
    assert toppling["minimum_width"] is None


def test_the_spill_of_a_planar_block_uses_its_section():
    row = {"fs": 0.5, "backbreak": 2.0, "volume": 40.0, "slope_length": 2.0, "height": 10.0, "slope_height": 15.0,
           "angles": {"plane": 45.0}}
    assert spill_of("planar", row, 60.0, Design()) == planar_spill(20.0, 45.0)  # lower half: on the plane
    row["height"] = 5.0
    assert spill_of("planar", row, 60.0, Design()) == planar_spill(20.0, 60.0)  # upper half: on the face


def test_the_swelling_and_the_repose_move_the_minimum_width():
    """Rule 7: both data of the dialog change the minimum bench width."""

    rows = [_wedge(0.5, 1.0, 50.0), _wedge(0.6, 2.0, 80.0)]
    base = angle_summary("wedge", 70.0, 7.0, Design(), 1.0, rows, 2)["minimum_width"]
    assert angle_summary("wedge", 70.0, 7.0, Design(swelling=1.2), 1.0, rows, 2)["minimum_width"] < base
    assert angle_summary("wedge", 70.0, 7.0, Design(repose=34.0), 1.0, rows, 2)["minimum_width"] > base


def _item(angle, failed, width, minimum):
    return {"angle": angle, "failed": failed, "bench_width": width, "minimum_width": minimum, "skipped": None,
            "normalized": None, "in_series": True}


def test_the_normalized_frequency_and_the_recommended_angles():
    """Normalized by the failed at 90°; with 80 % the angle of 1 − 0.8 = 0.2 (Carvalho 2002), linear between angles;
    the steepest angle whose minimum width fits its bench."""

    angles = [_item(50.0, 0, 7.0, 0.0), _item(60.0, 10, 7.0, 5.0), _item(70.0, 30, 7.0, 7.0), _item(80.0, 40, 7.0, 9.0),
              _item(90.0, 50, 7.0, 12.0)]
    found = finish(angles, Design())
    assert [a["normalized"] for a in angles] == [0.0, 0.2, 0.6, 0.8, 1.0]
    assert found["reference_failed"] == 50 and found["steepest"] == 70.0 and found["normalized_angle"] == 60.0
    found = finish(angles, Design(threshold=90.0))
    assert math.isclose(found["normalized_angle"], 55.0)
    none = [_item(60.0, 0, 7.0, 0.0), _item(90.0, 0, 7.0, 0.0)]
    found = finish(none, Design())
    assert found["normalized_angle"] is None and all(a["normalized"] is None for a in none)


def test_a_cell_needs_thirty_valid_blocks():
    assert not reliable(29) and reliable(30)
