# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the bench design gives for each bench face angle, from the blocks of its probabilistic analyses (spec 013,
RF-11 to RF-14, RF-16; plan, «La agregación»).

From the theory of persistence and bench design of the programs of reference, Langford, Corkum and Curran (2014) and
Carvalho (2002):

- probability of failure = valid blocks with FS < FS of design / blocks generated; of sliding = failed / valid;
- normalized frequency of failed blocks = failed at the angle / failed at 90° (Carvalho 2002);
- minimum bench width = the value of the design threshold of the distribution of the backbreak of the failed blocks
  plus that of their spill width (Gibson et al. 2006): the least value whose cumulative frequency reaches the
  threshold (the inverse of the empirical distribution; with 100 % the largest: decision 11);
- the cell of a valid block is that of its backbreak, the bench width divided into the cells; probability of
  occurrence of a cell = its valid blocks / generated (first analysis); of sliding = its failed / its valid (second
  analysis, large spacing and infinite joints); of failure = occurrence × sliding (Miller 1983; Langford et al. 2014).

The counts are kept; the probabilities are written from them where they are read (the API, the window).

Units: m, m³, degrees.
"""

from __future__ import annotations

import math
from typing import Mapping, Sequence

from ogr_suprablock.core.bench.model import RELIABLE_CELL, VERTICAL, Design
from ogr_suprablock.core.bench.spill import planar_spill, planar_theta, wedge_spill
from ogr_suprablock.core.probabilistic.summary import factor

#: the failures whose blocks have a backbreak, a volume and a spill (the toppling is only swept: decision 9)
BLOCKS = ("wedge", "planar")


def quantile(values: Sequence[float], threshold: float) -> float:
    """The least value of ``values`` whose cumulative frequency reaches ``threshold`` (%, decision 11); 0 without
    values."""

    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, math.ceil(threshold / 100.0 * len(ordered) - 1e-9) - 1)
    return float(ordered[min(index, len(ordered) - 1)])


def cell_of(backbreak: float, width: float, cells: int) -> int:
    """The backbreak cell (0 to cells − 1) of a block: cells of width / cells from the crest; the last one holds a
    backbreak at the bench width."""

    if not width > 0.0:
        return 0
    return int(min(cells - 1, max(0, math.floor(backbreak / (width / cells)))))


def spill_of(analysis: str, row: Mapping, angle: float, design: Design) -> float:
    """The spill width of a failed block (RF-12, decision 12)."""

    if analysis == "wedge":
        return wedge_spill(float(row["volume"]), float(row.get("crest_length", 0.0)), angle, design.swelling,
                           design.repose)
    length = float(row.get("slope_length") or 1.0)
    theta = planar_theta(float(row["height"]), float(row["slope_height"]), angle, float(row["angles"]["plane"]))
    return planar_spill(float(row["volume"]) / length, theta, design.swelling, design.repose)


def failed(rows: Sequence[Mapping], design_fs: float) -> list[Mapping]:
    return [r for r in rows if factor(r) < design_fs]


def counts(rows: Sequence[Mapping], design_fs: float, width: float, cells: int) -> tuple[list[int], list[int]]:
    """The valid and the failed blocks of each cell."""

    valid, failing = [0] * cells, [0] * cells
    for row in rows:
        k = cell_of(float(row["backbreak"]), width, cells)
        valid[k] += 1
        if factor(row) < design_fs:
            failing[k] += 1
    return valid, failing


def angle_summary(analysis: str, angle: float, width: float, design: Design, design_fs: float,
                  rows: Sequence[Mapping], generated: int, second: tuple[Sequence[Mapping], int] | None = None) -> dict:
    """The results of one bench face angle (RF-11, RF-12, RF-14): ``rows`` the valid blocks of its first analysis
    (``generated`` the blocks it tried) and ``second`` those of its second analysis, with its generated."""

    failing = failed(rows, design_fs)
    out = {"angle": float(angle), "bench_width": float(width), "skipped": None, "generated": int(generated),
           "valid": len(rows), "failed": len(failing),
           "probability_of_failure": len(failing) / generated if generated else 0.0,
           "probability_of_sliding": len(failing) / len(rows) if rows else None,
           "normalized": None, "mean_volume": None, "backbreak": None, "spill": None, "minimum_width": None,
           "no_failures": not failing, "cells": None}
    if analysis not in BLOCKS:
        return out
    if failing:
        out["mean_volume"] = sum(float(r["volume"]) for r in failing) / len(failing)
    backbreak = quantile([float(r["backbreak"]) for r in failing], design.threshold)
    spill = quantile([spill_of(analysis, r, angle, design) for r in failing], design.threshold)
    out.update(backbreak=backbreak, spill=spill, minimum_width=backbreak + spill)
    valid, failing_cells = counts(rows, design_fs, width, design.cells)
    cells = {"valid": valid, "failed": failing_cells, "second_valid": None, "second_failed": None,
             "second_generated": None}
    if second is not None:
        second_rows, second_generated = second
        cells["second_valid"], cells["second_failed"] = counts(second_rows, design_fs, width, design.cells)
        cells["second_generated"] = int(second_generated)
    out["cells"] = cells
    return out


def finish(angles: list[dict], design: Design) -> dict:
    """The results of the series (RF-11, RF-13): the normalized frequency of each angle (failed / failed at 90°; None
    when none fails at 90°), the steepest angle whose minimum bench width is not over its bench width and the angle at
    which the normalized frequency is 1 − threshold (linear between the angles), each None when there is none."""

    vertical = next((a for a in angles if abs(a["angle"] - VERTICAL) < 1e-9 and a["skipped"] is None), None)
    reference = vertical["failed"] if vertical is not None else 0
    for item in angles:
        if item["skipped"] is None and reference > 0:
            item["normalized"] = item["failed"] / reference
    series = sorted((a for a in angles if a.get("in_series", True) and a["skipped"] is None), key=lambda a: a["angle"])
    steepest = None
    for item in series:
        if item["minimum_width"] is not None and item["minimum_width"] <= item["bench_width"] + 1e-12:
            steepest = item["angle"]
    target = 1.0 - design.threshold / 100.0
    crossing = None
    with_values = [a for a in series if a["normalized"] is not None]
    for low, high in zip(with_values, with_values[1:]):
        if low["normalized"] <= target <= high["normalized"] and high["normalized"] > low["normalized"]:
            share = (target - low["normalized"]) / (high["normalized"] - low["normalized"])
            crossing = low["angle"] + share * (high["angle"] - low["angle"])
            break
    if crossing is None and with_values and abs(with_values[0]["normalized"] - target) <= 1e-12:
        crossing = with_values[0]["angle"]
    return {"reference_failed": int(reference) if vertical is not None else None, "steepest": steepest,
            "normalized_angle": crossing}


def running_sum(means: Sequence[float | None]) -> list[float]:
    """The cumulative mean volume of the failed blocks (R02-28, RF-4): at each angle of the series, in ascending order,
    the sum of the mean volumes of the angles up to it. Defined by the chart of the program of reference, checked angle
    by angle; an angle where no block fails (None) adds nothing."""

    out, total = [], 0.0
    for value in means:
        total += 0.0 if value is None else float(value)
        out.append(total)
    return out


def reliable(valid: int) -> bool:
    """Whether a cell has enough valid blocks for its probability of sliding (RF-16, decision 14)."""

    return valid >= RELIABLE_CELL
