# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The spot bolts that hold no wedge or no planar block (R02-08); those of the toppling, in ``core.toppling.warnings``.

A bolt acts on a block when it enters it by a free face and ends beyond a joint of it (``bolt_crossing`` of
OGR-CoreBlock 008; Cyrus and Beck 1978). A spot bolt that does so in no block of a failure changes nothing in it, and
is usually one put in the wrong place or too short: the result says so. The patterns are not looked at: they always
have bolts beside the blocks.

A bolt that goes through some block and not through others, the critical one included, is not said: with several wedges
each bolt holds its own, and the details of a block give its bolts (R02-12). A block the mode filter or the minimum size
leaves out counts as a block (the bolt is well placed). In a probabilistic result the samples that form blocks are
counted one by one; one that forms none has nothing to go through.
"""

from __future__ import annotations

from typing import Mapping

from ogr_suprablock.core.messages import Said, in_samples, say

#: the failure → the key of its blocks and the message
_FAILURES = {"wedge": ("wedges", "support.spot_bolt_off_wedges"), "planar": ("blocks", "support.spot_bolt_off_planar")}


def spot_bolt_warnings(analysis: str, data: Mapping | None) -> list[Said]:
    """The spot bolts that go through none of the blocks of the result ``data`` of ``analysis`` («wedge» or «planar»;
    RF-1): one warning with their numbers; in a probabilistic result, one per number of samples they miss (RF-1b), the
    most first. None without spot bolts, without blocks, or in a result saved before R02-08."""

    from ogr_suprablock.core.toppling.warnings import joint_ranges

    if not data or analysis not in _FAILURES:
        return []
    bolts = len((data.get("support") or {}).get("spot_bolts") or ())
    key, code = _FAILURES[analysis]
    rows = list(data.get(key) or []) + list(data.get("excluded") or [])
    if not bolts or not rows or any("spot_bolts" not in (row.get("support") or {}) for row in rows):
        return []
    crossed: dict = {}  # the sample (None in a deterministic result) → the spot bolts that go through a block of it
    for row in rows:
        crossed.setdefault(row.get("sample"), set()).update(row["support"]["spot_bolts"])
    missed: dict[int, list[int]] = {}  # the number of samples → the bolts that go through no block in so many
    for bolt in range(1, bolts + 1):
        count = sum(bolt not in found for found in crossed.values())
        if count:
            missed.setdefault(count, []).append(bolt)
    total = (data.get("probabilistic") or {}).get("samples")
    out = []
    for count in sorted(missed, reverse=True):
        said = say(code, bolts=joint_ranges([str(b) for b in missed[count]]))
        out.append(say(in_samples(total), message=said, count=count, total=int(total)) if total else said)
    return out
