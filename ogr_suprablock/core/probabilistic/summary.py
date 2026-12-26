# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The summary of the blocks of a probabilistic analysis (spec 012, RF-11, RF-13, RF-14, RF-17; plan, «El resumen»).

The blocks **generated** are every combination of joints of every sample (decision 3: the definition of the help of the
reference program, «Number of Blocks Generated = total number of blocks formed from the Deterministic run of each
realization»): those that form a block are **valid**, the others **invalid**. A valid block **fails** when its factor
of safety is below the design one. The probability of failure is failed / generated and that of sliding failed / valid
(Hoek 2007, ch. 8; the help «Probability of Failure»). A block stable whatever the forces (FS ∞), and a toppling joint
whose search of the factor stops at its upper limit (spec 006), counts as stable and is kept apart: the mean, the
standard deviation (n − 1), the minimum and the maximum are those of the finite factors only (B11). The reliability
index, with the normal and the lognormal hypothesis, is that of OGR-CoreBlock 010 (``reliability_index``) with the mean
and the deviation over the design factor: β = (μ − FS_d)/σ and β_LN = ln((μ/FS_d)/√(1 + V²))/√(ln(1 + V²)), V = σ/μ
(decision 4: with FS_d = 1 they are the core's, and the lognormal one is the reference's RI). Every count and statistic
is OGR-CoreBlock 010's (``fs_statistics``, ``value_statistics``): nothing is counted here but which factor each block
has.

With a basal joint, a pair of joints with an orientation of the basal joint set may form several wedges (review R03-03).
They are **one** combination of the sample (RF-11b): it counts once as generated and once as valid, with the least factor
of safety of its wedges, and so fails once however many of them do.

A block left out for being under the minimum size (review R01-12, RF-1) is a **valid block that does not fail**: it
counts among the valid and the stable ones (``discarded`` says how many), not in the statistics of the factor.

With a cap (RF-14), the factors above it and the infinite ones take the cap, as the reference program does with 100, and
enter the statistics; the counts and the probabilities do not change. What is shown takes by default that of
:func:`default_cap` (review R02-09): a few wedges of almost no volume, with factors of hundreds, govern the mean
otherwise. The summary kept with a result has none (``cap`` None).

Units: factors of safety, probabilities, counts and indices without unit.
"""

from __future__ import annotations

import math
from typing import Mapping

import numpy as np

#: the rows of each failure
ROWS_KEY = {"wedge": "wedges", "planar": "blocks", "toppling": "orientations"}
#: the cap the reference program puts on the factors of safety (RF-14; capture 162 and its batch results)
DEFAULT_CAP = 100.0


def default_cap(analysis: str) -> float | None:
    """The cap the statistics of ``analysis`` take unless another is asked (review R02-09, RF-1): 100 in the wedge and the
    planar failure; None in the toppling, whose search of the factor has its own limit (spec 006)."""

    return DEFAULT_CAP if analysis in ("wedge", "planar") else None


def factor(row: Mapping) -> float:
    """The factor of safety of a valid block for the statistics: ∞ when it is stable without limit or the search of the
    toppling stops at its upper limit (RF-13)."""

    fs = row.get("fs")
    if row.get("excluded_by") == "minimum_size":  # review R01-12: valid, never failing (the bench counts it so)
        return math.inf
    if fs is None or row.get("limited") == "upper":
        return math.inf
    return float(fs)


def by_combination(data: Mapping) -> bool:
    """Whether the rows of a result are the wedges with a basal joint, several of which may be of one combination."""

    return data.get("block_shape") == "basal_joint" and data.get("combinations") is not None


def _combinations(row: Mapping):
    """The combinations of its sample a wedge with a basal joint is of: its joints with each basal orientation."""

    sample, joints = row.get("sample"), tuple(row["joints"])
    return {(sample, joints, basal) for basal, _code in row["block_codes"]}


def _valid_factors(data: Mapping, analysis: str) -> tuple[list[float], int]:
    """The factor of each valid block and how many blocks are left out only for their size (RF-11, RF-11b, R01-12)."""

    rows = data.get(ROWS_KEY[analysis]) or []
    small = [row for row in data.get("excluded") or () if row.get("excluded_by") == "minimum_size"]
    if not by_combination(data):
        return [factor(r) for r in rows], len(small)
    least: dict[tuple, float] = {}
    for row in rows:
        fs = factor(row)
        for key in _combinations(row):
            least[key] = min(fs, least.get(key, math.inf))
    discarded = {key for row in small for key in _combinations(row)} - least.keys()
    return list(least.values()), len(discarded)


def factors(data: Mapping, analysis: str) -> np.ndarray:
    """The factor of each block generated: that of each valid one, NaN for each invalid one (RF-11, RF-12); with a basal
    joint, the least of each combination (RF-11b)."""

    found, _ = _valid_factors(data, analysis)
    generated = int(data["probabilistic"]["generated"])
    out = np.full(max(generated, len(found)), np.nan)
    out[:len(found)] = found
    return out


def _number(value) -> float | None:
    value = float(value)
    return value if math.isfinite(value) else None


def summary(data: Mapping, analysis: str, cap: float | None = None) -> dict:
    """The counts, the probabilities, the statistics of the factor and the reliability indices of a probabilistic
    result of ``analysis`` (RF-11, RF-13, RF-17); with ``cap``, the statistics of the factors capped (RF-14) and
    how many take it (``capped``). ``by_combination``: the blocks are the combinations of joints with a basal joint, each with
    the least factor of its wedges (RF-11b). A value that is not defined (no valid block, fewer than two finite ones) is None."""

    from ogr_coreblock.statistics import fs_statistics, reliability_index, value_statistics

    design = float(data.get("design_fs", 1.0) or 1.0)
    values = factors(data, analysis)
    found = fs_statistics(values, design_fs=design)
    out = {"design_fs": design, "generated": int(found.count[0]), "valid": int(found.valid_count[0]),
           "invalid": int(found.invalid_count[0]), "failed": int(found.failed_count[0]),
           "stable": int(found.valid_count[0] - found.failed_count[0]), "infinite": int(found.infinite_count[0]),
           "finite": int(found.finite_count[0]), "infinite_fraction": _number(found.infinite_fraction[0]),
           "probability_of_failure": _number(found.probability_of_failure[0]),
           "probability_of_sliding": _number(found.probability_of_sliding[0]), "cap": None}
    # review R01-12, RF-1: the blocks under the minimum size are valid blocks that do not fail
    _, discarded = _valid_factors(data, analysis)
    out["discarded"], out["by_combination"] = discarded, by_combination(data)
    if discarded:
        out["valid"] += discarded
        out["invalid"] -= discarded
        out["stable"] += discarded
        out["probability_of_sliding"] = out["failed"] / out["valid"]
    mean, std = float(found.mean[0]), float(found.std[0])
    minimum, maximum = float(found.minimum[0]), float(found.maximum[0])
    if cap is not None:
        capped = np.where(np.isnan(values), np.nan, np.minimum(values, float(cap)))
        stats = value_statistics(capped)
        mean, std = float(stats.mean[0]), float(stats.std[0])
        minimum, maximum = float(stats.minimum[0]), float(stats.maximum[0])
        out["cap"] = float(cap)
        with np.errstate(invalid="ignore"):
            out["capped"] = int((values >= float(cap)).sum())  # review R02-09, RF-1b
    index = reliability_index(mean / design, std / design)
    out.update({"mean": _number(mean), "std": _number(std), "minimum": _number(minimum), "maximum": _number(maximum),
                "reliability_normal": _number(index.normal[0]), "reliability_lognormal": _number(index.lognormal[0])})
    return out
