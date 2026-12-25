# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The critical tension crack of a planar block: the distance from the crest that gives its lowest factor of safety
(review R01-35, RF-1, RF-4).

The crack is that of the model (spec 005, RF-4): a plane with its dip and dip direction through the point of the upper
face at the distance T from the crest, measured horizontally and perpendicular to the crest at the origin. Only T is
searched. Each value is the whole calculation of the block (``sweep.block_row``: its joint only, with the water, the
loads, the support resolved once, the mode filter and the scaling the analysis takes), so the search takes every force
of the model, also the water of the crack and the water «percent filled» that follow the crack.

**The range** is from 0 to the backbreak of the block without crack, bench width nor scaling of the user (the horizontal
distance, perpendicular to the crest, from the crest to its farthest vertex): beyond it the crack no longer reaches the
block (review R01-34); one farther than the bench width does, and the block is reduced with it (review R02-29, RF-6).
The scaling comes after the crack (spec 015, decision 7), so it does not shorten the range either. A
value counts only if the block forms with the crack through it and has a finite factor of safety: not without block,
not stable without limit, not with the crack ignored (an area under the minimum) or outside the block (R01-34).

**The search**: a grid of :data:`INTERVALS` intervals, then a golden-section search (Kiefer 1953) on the two intervals
around the lowest point of the grid, to :data:`TOLERANCE`; the lowest of all the values computed is the result. With
water, loads or bolts the factor of safety may have more than one minimum: the grid finds the lowest to its spacing
and the golden section the minimum of that stretch.

Checked against the closed form of Hoek and Bray (1981, ch. 7; Wyllie and Mah 2004, §6.3) for a vertical crack in a
dry slope with a horizontal upper face, b/H = √(cot ψf · cot ψp) − cot ψf whatever c > 0
(FS = (cA + W cos ψp tan φ) / (W sin ψp) is lowest where W/A is highest). Without cohesion, in the dry, FS = tan φ / tan ψp does not depend on the
crack: the factor of safety of every value being the same to :data:`~ogr_suprablock.core.sensitivity.sweep.FLAT`,
the result says so and gives no distance (RF-4).

Units: internal (m, degrees).
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Callable

from ogr_suprablock.core.messages import ProjectError, say
from ogr_suprablock.core.modes.model import ModeFilter
from ogr_suprablock.core.project.compute import CalculationCancelled
from ogr_suprablock.core.scale.model import Scale
from ogr_suprablock.core.sensitivity.sweep import FLAT, block_row
from ogr_suprablock.core.sensitivity.variables import Block, apply

#: the intervals of the grid over the range
INTERVALS = 60
#: the golden section stops when its stretch is this short, m
TOLERANCE = 1e-6
_RATIO = (math.sqrt(5.0) - 1.0) / 2.0  # the golden ratio, 0.618…


def _golden_steps(width: float) -> int:
    """How many values the golden section computes on a stretch ``width`` long."""

    if width <= TOLERANCE:
        return 0
    return 2 + math.ceil(math.log(TOLERANCE / width) / math.log(_RATIO))


def critical_crack(project, block: Block, cancelled: Callable[[], bool] = lambda: False,
                   progress: Callable[[int, int], None] | None = None) -> dict:
    """The critical tension crack of the planar ``block`` of ``project`` (review R01-35, RF-1, RF-4): ``distance``
    (m, None when there is none) and ``fs`` of the lowest factor of safety, ``joint``, ``range`` ([0, b], m), ``flat``
    (the factor of safety does not depend on the distance), ``reason`` (why there is no distance: a message, or None)
    and ``evaluations``. Raises :class:`ProjectError` when the model has no tension crack and
    :class:`CalculationCancelled` when ``cancelled()`` becomes true; ``project`` never changes."""

    from ogr_suprablock.core.support.optimize import resolved_support

    slope = project.section("slope")
    if not slope.tension_crack.exists:
        raise ProjectError(say("crack.critical_no_crack"))
    support, _optimization = resolved_support(project, cancelled)
    out = {"joint": block.joint, "distance": None, "fs": None, "range": [0.0, 0.0], "flat": False, "reason": None,
           "evaluations": 0}
    none = say("crack.critical_none", joint=block.joint).as_dict()
    whole = replace(slope, tension_crack=replace(slope.tension_crack, exists=False),
                    upper_face=replace(slope.upper_face, use_default_bench_width=True))
    # RF-6: nor the scaling, which comes after the crack, nor the mode filter, which only says what values count
    free = project.with_section("slope", whole).with_section("scale", Scale()).with_section("mode_filter", ModeFilter())
    plain = block_row(free, block, support)
    if plain is None:
        out["reason"] = none
        return out
    end = float(plain["backbreak"])
    out["range"] = [0.0, end]
    step = end / INTERVALS
    total = 1 + (INTERVALS + 1) + _golden_steps(2.0 * step)
    seen: list[tuple[float, float]] = []  # every value that counts, in the order computed

    def fs_at(distance: float) -> float:
        """The factor of safety with the crack at ``distance``; +∞ for a value that does not count."""

        if cancelled():
            raise CalculationCancelled()
        row = block_row(apply(project, "slope.tension_crack.distance", distance), block, support)
        out["evaluations"] += 1
        if progress is not None:
            progress(min(out["evaluations"] + 1, total), total)
        fs = None if row is None else row.get("fs")
        if fs is None or not math.isfinite(fs) or not row.get("tension_crack") or row.get("crack_outside"):
            return math.inf
        seen.append((distance, float(fs)))
        return float(fs)

    if progress is not None:
        progress(1, total)
    xs = [i * step for i in range(INTERVALS)] + [end]
    grid = [fs_at(x) for x in xs]
    counted = [f for f in grid if math.isfinite(f)]
    if not counted:
        out["reason"] = none
    else:
        least = min(counted)
        if max(counted) - least <= FLAT * max(1.0, abs(least)):
            out.update(flat=True, fs=least, reason=say("crack.critical_flat", joint=block.joint,
                                                       fs=f"{least:.4f}").as_dict())
        else:
            i = grid.index(least)
            low, high = xs[max(i - 1, 0)], xs[min(i + 1, INTERVALS)]
            a, b = low + (1.0 - _RATIO) * (high - low), low + _RATIO * (high - low)
            fa, fb = fs_at(a), fs_at(b)
            while high - low > TOLERANCE:
                if fa <= fb:
                    high, b, fb = b, a, fa
                    a = low + (1.0 - _RATIO) * (high - low)
                    fa = fs_at(a)
                else:
                    low, a, fa = a, b, fb
                    b = low + _RATIO * (high - low)
                    fb = fs_at(b)
            distance, fs = min(seen, key=lambda pair: pair[1])
            out.update(distance=distance, fs=fs)
    if progress is not None:
        progress(total, total)
    return out
