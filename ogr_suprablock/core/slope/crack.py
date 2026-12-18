# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What a tension crack that does not truncate a block does to it (review R01-34), and what the calculation says.

Spec 004 (RF-8) and spec 005 (RF-4) admit a crack that truncates the block at its rear: the rear vertex of the wedge
alone behind it; a rear vertex of the planar block behind it and every vertex of its slope face in front. Each failure
keeps that rule. When the crack is not admitted, :func:`crack_verdict` says why, from the side of the crack each vertex
of the block is on:

- :data:`OUTSIDE`: the crack does not go through the block (behind it, beside it, or through the air in front of
  it): it does not touch the block, which is the one without crack (R01-34, RF-1), as the wedge program ORWA computes
  it and as the program of reference keeps the wedge;
- :data:`CUTS_FACE`: the crack goes through the block and leaves vertices of its slope face on both sides: it crosses
  the slope face, and no block is formed (RF-4: the help of the program of reference admits only the truncation at the
  rear; spec 005 said so of the planar block);
- :data:`NO_FRONT`: the crack goes through the block and leaves its whole slope face behind it, «in front» being the
  side the slope faces (horizontally and perpendicular to the crest, outwards): no rock of the block is left in front
  of it (RF-3);
- :data:`NOT_REAR`: what is none of them (a crack through the block that leaves its whole slope face in front, which
  the rule of the failure rejects only at the limit of its tolerance, or one with no front, square to the crest): it
  does not truncate the rear of the block.

:func:`crack_warnings` groups the blocks of a result the crack does not reach into one warning per failure (RF-2), said
once as review R01-36 asked of the warnings of the toppling.
"""

from __future__ import annotations

from typing import Mapping

import numpy as np

from ogr_suprablock.core.messages import Said, in_samples, say

#: the verdicts on a crack that is not admitted (R01-34, RF-1, RF-4, RF-3)
OUTSIDE, CUTS_FACE, NO_FRONT, NOT_REAR = "outside", "cuts_face", "no_front", "not_rear"
#: a crack whose normal has less than this along the direction back from the crest has no front: it is square to the
#: crest (or horizontal)
_SQUARE = 1e-6


def crack_verdict(offsets: np.ndarray, normal: np.ndarray, back: np.ndarray, on_face: np.ndarray,
                  tolerance: float) -> str:
    """:data:`OUTSIDE`, :data:`CUTS_FACE`, :data:`NO_FRONT` or :data:`NOT_REAR` for a crack that is not admitted
    (R01-34). ``offsets``: the vertices of the block less a point of the crack (k, 3), m; ``normal``: the normal of the
    crack, either way; ``back``: the horizontal unit vector from the crest into the slope; ``on_face``: which vertices
    are on the slope face (k,); a vertex within ``tolerance`` (m) of the crack is on it."""

    normal = np.asarray(normal, dtype=float)
    side = np.asarray(offsets, dtype=float) @ normal
    if not ((side > tolerance).any() and (side < -tolerance).any()):
        return OUTSIDE  # it does not go through the block: at most it touches it
    face = side[np.asarray(on_face, dtype=bool)]
    if (face > tolerance).any() and (face < -tolerance).any():
        return CUTS_FACE
    towards = float(normal @ np.asarray(back, dtype=float))
    if abs(towards) > _SQUARE and face.size and (np.sign(towards) * face > tolerance).any():
        return NO_FRONT  # the slope face is behind the crack
    return NOT_REAR


def _pairs(pairs) -> str:
    return ", ".join(f"{a}–{b}" for a, b in pairs)


def _joints(joints) -> str:
    from ogr_suprablock.core.toppling.warnings import joint_ranges

    return joint_ranges([str(j) for j in joints])


def crack_warnings(analysis: str, data: Mapping | None) -> list[Said]:
    """The warning of the wedges (``analysis`` «wedge») or the planar blocks («planar») of the result ``data`` that the
    tension crack does not reach and that are computed without it (R01-34, RF-2): one for the failure, with the pairs of
    joints or the joints, and in a probabilistic result in how many samples; none without any."""

    if not data or analysis not in ("wedge", "planar"):
        return []
    rows = [r for r in data.get("wedges" if analysis == "wedge" else "blocks") or [] if r.get("crack_outside")]
    if not rows:
        return []
    if analysis == "wedge":
        found = []
        for row in rows:
            pair = tuple(row.get("joints") or ())
            if pair not in found:
                found.append(pair)
        said = say("crack.outside.wedges", pairs=_pairs(sorted(found)))
    else:
        said = say("crack.outside.planar", joints=_joints(r.get("joint") for r in rows))
    samples = {r["sample"] for r in rows if r.get("sample") is not None}
    total = (data.get("probabilistic") or {}).get("samples")
    if samples and total:
        said = say(in_samples(total), message=said, count=len(samples), total=int(total))
    return [said]
