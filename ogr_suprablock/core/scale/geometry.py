# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The blocks of the wedge and the planar failure scaled to the limits of the user (spec 015, RF-10 to RF-12; plan, «El
escalado se aplica en la geometría»; decisions 3, 7 and 8).

Each block is scaled with ``scale_block`` of OGR-CoreBlock 013: the largest factor s ∈ (0, 1] for which no limited
measure passes its limit, the smallest of those of its limits («the scaling parameter which gives the smallest wedge»,
the helps of the reference programs), 1 when the block already complies (RF-11). The block scaled is the one the model
forms without the scaling: after the bench width, the slope length and the tension crack, which is scaled with it
(decision 7: «all linear wedge dimensions are scaled by the same factor», the wedge-size tutorial of the reference
program for wedges in slopes).

The slope face and the upper face do not move, so the centre of the homothety is on both (OGR-CoreBlock 013,
«Decisiones»; decision 8): in a wedge, its highest vertex on the crest, or, in a socket wedge (its upper face is not a
face of the block), its highest vertex on the slope face; every other half-space moves, and the scaled wedge is then
centred on the origin along the crest again (spec 009, decision 3). In a planar block, the point of the crest at the
origin (the middle of its length): with a given length the joint, the crack and the two lateral planes move, so the
whole block is scaled; with the automatic length (per metre) the lateral planes stay and only the section is (decision
3, the owner's).

Units: lengths and coordinates in m, the unit weight in kN/m³, the limits in m, m³ and kN; normals without unit.
"""

from __future__ import annotations

from typing import Mapping, Sequence

import numpy as np
from ogr_coreblock.geometry import BlockLayout, ScaleParameter, block, scale_block

#: the measure of OGR-CoreBlock 013 of each parameter that acts per half-space
_PER_FACE = {ScaleParameter.TRACE_LENGTH: "trace_length", ScaleParameter.PERSISTENCE: "persistence"}
_PER_BLOCK = {ScaleParameter.VOLUME: "volume", ScaleParameter.WEIGHT: "weight"}
#: the argument of ``scale_block`` of each measure
_ARGUMENTS = {"trace_length": "trace_limit", "persistence": "persistence_limit", "volume": "volume_limit",
              "weight": "weight_limit"}


def limit_arrays(limits: Mapping[str, float], roles: Sequence[str]) -> dict:
    """The limits of ``scale_block`` for blocks with half-spaces ``roles``: the trace and the persistence per
    half-space (NaN where none is given), the volume and the weight (NaN without them)."""

    m = len(roles)
    out = {"trace_limit": np.full(m, np.nan), "persistence_limit": np.full(m, np.nan)}
    for key, value in limits.items():
        measure, _, role = key.partition(".")
        argument = _ARGUMENTS[measure]
        if role:
            if role in roles:
                out[argument][list(roles).index(role)] = float(value)
        else:
            out[argument] = float(value)
    return out


def parameter_key(governing: int, face: int, roles: Sequence[str]) -> str:
    """The key of the parameter that governs a block (``scale_block``'s ``governing`` and ``face``), or "" when it is
    not scaled."""

    governing = ScaleParameter(int(governing)) if governing >= 0 else ScaleParameter.NONE
    if governing in _PER_FACE and 0 <= face < len(roles):
        return f"{_PER_FACE[governing]}.{roles[face]}"
    return _PER_BLOCK.get(governing, "")


def vertices(normals: np.ndarray, ds: np.ndarray, layout: BlockLayout) -> list[np.ndarray]:
    """The vertices of each block of a batch (k, 3)."""

    found = block(normals, ds, layout)
    out = []
    for row in range(len(normals)):
        points = found.vertices[row].reshape(-1, 3)
        out.append(points[np.isfinite(points).all(axis=1)])
    return out


def wedge_centre(points: np.ndarray, normals: np.ndarray, ds: np.ndarray, face: int, upper: int) -> np.ndarray:
    """The centre of the homothety of a wedge (decision 8): its highest vertex on the crest (the slope face and the upper
    face), or on the slope face when none is on the crest (a socket wedge)."""

    size = max(float(np.ptp(points, axis=0).max()), 1.0)
    tolerance = 1e-9 * size
    on_face = np.abs(points @ normals[face] - ds[face]) <= tolerance
    on_crest = on_face & (np.abs(points @ normals[upper] - ds[upper]) <= tolerance)
    chosen = points[on_crest] if on_crest.any() else points[on_face] if on_face.any() else points
    return chosen[int(np.argmax(chosen[:, 2]))]


def scale_batch(normals: np.ndarray, ds: np.ndarray, roles: Sequence[str], layout: BlockLayout, centres: np.ndarray,
                moves: np.ndarray, limits: Mapping[str, float], unit_weight: float):
    """``scale_block`` of OGR-CoreBlock 013 on a batch of blocks of the same ``roles``: the factor of each, the key of
    the parameter that governs it ("" when it is not scaled) and the terms of its scaled half-spaces."""

    found = scale_block(np.asarray(normals, dtype=float), np.asarray(ds, dtype=float), np.asarray(centres, dtype=float),
                        unit_weight=float(unit_weight), layout=layout, moves=np.asarray(moves, dtype=bool),
                        **limit_arrays(limits, roles))
    if not np.all(found.valid):  # the centre is a vertex of the block: a bad case is a fault of this program
        raise ValueError(f"scaling failed with the codes {sorted(set(int(c) for c in found.code[~found.valid]))}")
    keys = [parameter_key(g, f, roles) for g, f in zip(found.governing, found.face)]
    return np.asarray(found.factor, dtype=float), keys, np.asarray(found.ds, dtype=float)
