# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The failure mode filter on the blocks of a result (spec 015, RF-2, RF-4, RF-5; plan, «El filtro se aplica en el
resultado de cada rotura»; decision 5).

The mode of each block is that of OGR-CoreBlock 006 (Goodman and Shi 1985), as the result of its failure writes it
(``mode`` and the joints it slides on, ``sliding_on``): sliding on two faces (joints 1 and 2, or one of them and the
basal joint), on one face, unconditionally stable, or leaving every face (it falls or it lifts: «loses contact with the
joint planes», which the theory of tetrahedral wedges of the program of reference treats as one mode, «lifting»). A
block slides **upslope** when it slides (on one face or on two) with a direction that rises (negative plunge). A planar
block slides on its plane, joint 1 of the block (the file of the program of reference keeps the failure plane of the
planar failure in the place of joint 1).

Whether a block passes is asked to ``mode_allowed`` of OGR-CoreBlock 006 (stable, falls, lifts, sliding on one face per
face, on two per pair); upslope is the only part the core has not, so it is added here. A block that does not pass is
excluded, not invalid data: its calculation is kept (OGR-CoreBlock 006, RF-19) and the result lists it apart with the
option that excludes it, the first in the order of the dialog.

A block held by its active bolts (mode ``held``, review R01-05) does not move on any joint: no option excludes it, not
even «infinitely stable», which is the block no force can move.

**The minimum size** (review R01-12, RF-1): before the modes, a block whose volume or weight (as its row gives them:
per metre for a planar block per metre) is under a minimum ticked is left out with ``excluded_by = "minimum_size"``,
whether the filter is applied or not. Unlike a block the filter excludes (invalid), it counts as a valid block that
does not fail (``probabilistic.summary``, ``bench.design``).
"""

from __future__ import annotations

from typing import Mapping, Sequence

import numpy as np
from ogr_coreblock.mechanics import FailureMode, mode_allowed

from ogr_suprablock.core.messages import say
from ogr_suprablock.core.modes.model import OPTIONS, SIZE, ModeFilter, effective, excludes

#: the mode of a row (specs 004, 005) → that of OGR-CoreBlock 006
_CODES = {"stable": FailureMode.STABLE, "falls": FailureMode.FALLS, "lifts": FailureMode.LIFTS,
          "sliding_one": FailureMode.SLIDING_ONE, "sliding_two": FailureMode.SLIDING_TWO}
#: the joints a wedge may slide on, in the order of the faces given to ``mode_allowed``
_SLOTS = ("joint_1", "joint_2", "basal")
#: two joints → the option of sliding on both
_PAIRS = {frozenset(("joint_1", "joint_2")): "both", frozenset(("joint_1", "basal")): "joint_1_basal",
          frozenset(("joint_2", "basal")): "joint_2_basal"}


def _sliding_on(analysis: str, row: Mapping) -> tuple[str, ...]:
    if analysis == "planar":
        return ("joint_1",) if row.get("mode") == "sliding_one" else ()
    return tuple(row.get("sliding_on") or ())


def upslope(row: Mapping) -> bool:
    """Whether a block slides upslope: it slides (on one face or on two) towards a direction that rises."""

    plunge = (row.get("sliding") or {}).get("plunge")
    return row.get("mode") in ("sliding_one", "sliding_two") and plunge is not None and float(plunge) < 0.0


def categories(analysis: str, row: Mapping) -> tuple[str, ...]:
    """The options of :data:`~ogr_suprablock.core.modes.model.OPTIONS` a block falls under (decision 5): its mode,
    and «upslope» too when it slides upward; none for a row without a mode."""

    mode = row.get("mode")
    found: list[str] = []
    if mode == "stable":
        found.append("stable")
    elif mode in ("falls", "lifts"):
        found.append("lose_contact")
    elif mode == "sliding_one":
        on = _sliding_on(analysis, row)
        if on:
            found.append(on[0])
    elif mode == "sliding_two":
        option = _PAIRS.get(frozenset(_sliding_on(analysis, row)))
        if option is not None:
            found.append(option)
    if upslope(row):
        found.append("upslope")
    return tuple(sorted(found, key=OPTIONS.index))


def admitted(analysis: str, rows: Sequence[Mapping], found: ModeFilter) -> np.ndarray:
    """Whether each row passes the filter: ``mode_allowed`` of OGR-CoreBlock 006 with the faces of the joints, and the
    blocks that slide upslope when they are not admitted."""

    n = len(rows)
    if n == 0:
        return np.zeros(0, dtype=bool)
    modes = np.array([int(_CODES.get(row.get("mode"), FailureMode.NONE)) for row in rows])
    faces = np.full((n, 2), -1)
    for i, row in enumerate(rows):
        on = [_SLOTS.index(role) for role in _sliding_on(analysis, row) if role in _SLOTS]
        faces[i, :len(on[:2])] = on[:2]
    single = [found.joint_1, found.joint_2, found.basal]
    double = np.zeros((3, 3), dtype=bool)
    double[0, 1], double[0, 2], double[1, 2] = found.both, found.joint_1_basal, found.joint_2_basal
    result = mode_allowed(modes, faces, falls=found.lose_contact, lifts=found.lose_contact, stable=found.stable,
                          single=single, double=double)
    # a row without a mode of the core (none) is not the filter's to exclude
    passing = np.asarray(result.admitted, dtype=bool) | ~np.asarray(result.valid, dtype=bool)
    if not found.upslope:
        passing &= ~np.array([upslope(row) for row in rows], dtype=bool)
    return passing


def smaller(row: Mapping, minimum: Mapping[str, float] | None) -> bool:
    """Whether a block is under one of the minimums ticked (review R01-12): ``minimum`` measure → value."""

    for measure, value in (minimum or {}).items():
        found = row.get(measure)
        if found is not None and float(found) < float(value):
            return True
    return False


def split(analysis: str, rows: Sequence[Mapping], found: ModeFilter | None,
          minimum: Mapping[str, float] | None = None) -> tuple[list[dict], list[dict]]:
    """The rows the filter admits and those it excludes (RF-2, RF-4), each excluded one with ``excluded_by``: the
    blocks under the minimum size first (``"minimum_size"``, review R01-12), then the first option of the dialog that
    excludes it. Without a minimum nor a filter that excludes something, every row passes."""

    rows = [dict(row) for row in rows]
    if analysis not in ("wedge", "planar"):
        return rows, []
    out: list[dict] = []
    if minimum:
        kept = []
        for row in rows:
            if smaller(row, minimum):
                out.append({**row, "excluded_by": SIZE})
            else:
                kept.append(row)
        rows = kept
    if not effective(found):
        return rows, out
    passing = admitted(analysis, rows, found)
    cleared = set(excludes(found))
    kept = []
    for row, ok in zip(rows, passing):
        if ok:
            kept.append(row)
            continue
        reason = next((c for c in categories(analysis, row) if c in cleared), None)
        out.append({**row, "excluded_by": reason})
    return kept, out


def all_excluded(excluded: Sequence[Mapping]):
    """Why a failure has no block when every one it formed is left out (spec 015, RF-5; review R01-12, RF-2): the
    minimum size, the mode filter, or both."""

    sizes = {row.get("excluded_by") == SIZE for row in excluded}
    if sizes == {True}:
        return say("size.all_excluded")
    if sizes == {False}:
        return say("filter.all_excluded")
    return say("filter_size.all_excluded")


def minimum_summary(minimum: Mapping[str, float] | None) -> dict:
    """The minimums a result was computed with (review R01-12, RF-2): each measure, None when not ticked."""

    minimum = minimum or {}
    return {"volume": minimum.get("volume"), "weight": minimum.get("weight")}


def summary(found: ModeFilter | None) -> dict:
    """What a result says of the filter it was computed with (RF-3): whether it acts and the options it excludes."""

    return {"applied": effective(found), "excludes": list(excludes(found))}
