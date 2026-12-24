# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The bolts and the shotcrete on the blocks of the wedge and the planar failure (spec 009, RF-8, RF-10, RF-11,
RF-19, RF-21; plan, «Bulones en la cuña y la plana»).

All of them act through the centre of gravity of the block, as OGR-CoreBlock 006 takes every force (Hoek and Bray
1981; the help of the reference program, «Bolt Implementation»):

- **a bolt** of a pattern or a spot bolt acts on a block when it enters it by a free face and leaves it by a joint
  with an anchored length (``bolt_crossing`` of OGR-CoreBlock 008, Cyrus and Beck 1978); its force is that of
  ``bolt_forces`` (the deformation modes of Windsor 1996, the efficiency, the shear capacity, table 1 of the help),
  for the direction of movement of the block with the active forces without the active bolts (decision 8 of the spec),
  with the design properties of the standard (``design_bolts`` of OGR-CoreBlock 009), active or passive by its
  property;
- **the shotcrete** on the slope face: τ · t times the traces of the joints of the block on the face, normal to it and
  towards the rock, passive (``shotcrete_force`` of OGR-CoreBlock 008; τ of design, ``design_shotcrete``); its weight
  γ · t · A joins the weight of the block («The weight of shotcrete is added to the block weight», the help).

The pairs (block, head) of a batch of blocks go to OGR-CoreBlock in one batch of cases of one bolt each: a block
takes as many bolts as fall on it. Only the heads in the box of the polygon of a block on the face are made
(``core.support.layout``).

Units: lengths in m, areas in m², forces and weights in kN, stresses in kPa.
"""

from __future__ import annotations

from typing import Mapping, NamedTuple

import numpy as np
from ogr_coreblock.design import DesignStandard, design_bolts, design_shotcrete
from ogr_coreblock.geometry import BlockLayout
from ogr_coreblock.support import BoltFailure, DeformationMode, bolt_crossing, bolt_forces, shotcrete_force
from ogr_coreblock.support.properties import BONDED_LENGTH

from ogr_suprablock.core.slope.geometry import SlopeGeometry
from ogr_suprablock.core.support.layout import Source, frame, sources
from ogr_suprablock.core.support.model import SLOPE_FACE, Support

#: the role of the half-space of a block that is each face of the slope (specs 004 and 005)
FACE_ROLES = {SLOPE_FACE: "face", "upper_face": "upper_face"}
#: a face with less area than this, relative to the largest face of the block, is no face of it
_NO_FACE = 1e-9
#: the names of the modes of a bolt in the results (RF-19)
DEFORMATIONS = {DeformationMode.NONE: "", DeformationMode.A: "A", DeformationMode.B: "B", DeformationMode.C: "C",
                DeformationMode.D: "D", DeformationMode.E: "E", DeformationMode.F: "F"}
FAILURES = {BoltFailure.NONE: "", BoltFailure.PULLOUT: "pullout", BoltFailure.TENSILE: "tensile",
            BoltFailure.STRIPPING: "stripping", BoltFailure.SHEAR: "shear", BoltFailure.COMPRESSION: "compression",
            BoltFailure.USER_DEFINED: "user_defined", BoltFailure.SIMPLE_FORCE: "simple_force"}


class Shotcreted(NamedTuple):
    """The shotcrete on a batch of N blocks: its passive ``force`` (N, 3) kN of design, its ``weight`` (N,) kN, and
    per block its ``traces`` (m, the length of the edges of the face with joints) and its ``area`` (m²)."""

    force: np.ndarray
    weight: np.ndarray
    traces: np.ndarray
    area: np.ndarray


class Bolted(NamedTuple):
    """The bolts on a batch of N blocks: the sums ``active`` and ``passive`` (N, 3) kN, per block the list of the
    bolts that act on it (RF-19) and the numbers of the spot bolts that go through it (R02-08, RF-1: always, also when
    the list is not asked for)."""

    active: np.ndarray
    passive: np.ndarray
    bolts: list[list[dict]]
    spots: list[list[int]]


def shotcrete_on_blocks(support: Support | None, roles, kinds, result, standard: DesignStandard) -> Shotcreted:
    """The shotcrete on the slope face of a batch of blocks measured by OGR-CoreBlock 004 (``result``) with their
    ``roles`` and ``kinds`` (RF-10, RF-11, RF-21)."""

    n = len(result.volume)
    none = Shotcreted(np.zeros((n, 3)), np.zeros(n), np.zeros(n), np.zeros(n))
    if support is None or not support.shotcrete.apply or "face" not in roles or n == 0:
        return none
    m = len(roles)
    face = list(roles).index("face")
    on = np.zeros((n, m), dtype=bool)
    on[:, face] = True
    value = support.shotcrete
    strength = float(design_shotcrete(np.array([value.strength]), standard).value[0, 0])
    found = shotcrete_force(result.face_normal, result.face_area, result.edge_length, np.asarray(kinds, dtype=int),
                            on, value.thickness, strength, value.unit_weight)
    return Shotcreted(np.nan_to_num(found.force), -np.nan_to_num(found.weight[:, 2]),
                      np.nan_to_num(found.perimeter[:, face]), np.nan_to_num(found.area))


class _Polygons(NamedTuple):
    """The polygons of the blocks of a batch that have a face, on that face (R02-14, RF-1): their ``rows`` in the batch
    (M,), their vertices in order round them in the frame of the face, ``u`` and ``w`` (M, K), a polygon of fewer than K
    repeating its first one, and the ``size`` of each (M,), 1 m at least."""

    rows: np.ndarray
    u: np.ndarray
    w: np.ndarray
    size: np.ndarray


def _face_polygons(face: str, f, result, roles) -> _Polygons | None:
    """The polygons of the blocks on ``face``, in its frame ``f``; None when no block has it."""

    role = FACE_ROLES[face]
    if role not in roles:
        return None
    slot = list(roles).index(role)
    n = len(result.face_area)
    points = result.vertices.reshape(n, -1, 3)
    finite = np.isfinite(points).all(axis=2)
    has = (result.face_area[:, slot] > _NO_FACE * result.face_area.max(axis=1)) & finite.any(axis=1)
    points = np.where(finite[..., None], points, 0.0)
    low = np.where(finite[..., None], points, np.inf).min(axis=1)
    high = np.where(finite[..., None], points, -np.inf).max(axis=1)
    size = np.maximum(np.max(np.where(has[:, None], high - low, 0.0), axis=1), 1.0)
    on = finite & (np.abs((points - f.origin) @ f.normal) <= 1e-7 * size[:, None])
    count = on.sum(axis=1)
    rows = np.flatnonzero(has & (count >= 3))
    if len(rows) == 0:
        return None
    on, count = on[rows], count[rows]
    u, w = f.coordinates(points[rows])
    middle_u, middle_w = np.where(on, u, 0.0).sum(axis=1) / count, np.where(on, w, 0.0).sum(axis=1) / count
    angle = np.where(on, np.arctan2(w - middle_w[:, None], u - middle_u[:, None]), np.inf)
    order = np.argsort(angle, axis=1, kind="stable")[:, :count.max()]
    order = np.where(np.arange(order.shape[1]) < count[:, None], order, order[:, :1])
    u, w = np.take_along_axis(u, order, axis=1), np.take_along_axis(w, order, axis=1)
    return _Polygons(rows, u, w, np.maximum(np.maximum(np.ptp(u, axis=1), np.ptp(w, axis=1)), 1.0))


def _inside(polygons: _Polygons, of: np.ndarray, u: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Whether each point (u, w) is in its convex polygon ``of`` (its place in ``polygons``), counterclockwise, or
    within a little of it: the crossing of OGR-CoreBlock decides those on its edges."""

    keep = np.ones(len(u), dtype=bool)
    next_u, next_w = np.roll(polygons.u, -1, axis=1), np.roll(polygons.w, -1, axis=1)
    for k in range(polygons.u.shape[1]):
        a_u, a_w = polygons.u[:, k], polygons.w[:, k]
        edge_u, edge_w = next_u[:, k] - a_u, next_w[:, k] - a_w
        length = np.hypot(edge_u, edge_w)
        some = length > 1e-12 * polygons.size
        length = np.where(some, length, 1.0)
        off = (edge_u[of] * (w - a_w[of]) - edge_w[of] * (u - a_u[of])) / length[of]
        keep &= ~some[of] | (off >= -1e-6 * polygons.size[of])
    return keep


#: the most heads placed at once: a fine pattern on thousands of large blocks does not fill the memory
_HEADS = 200_000


def _heads_on(source: Source, f, polygons: _Polygons) -> tuple[np.ndarray, np.ndarray]:
    """The heads of ``source`` on the blocks of ``polygons``: the block of each (its row in the batch) and the head
    (k, 3), block by block."""

    along, across = (polygons.u.min(axis=1), polygons.u.max(axis=1)), (polygons.w.min(axis=1), polygons.w.max(axis=1))
    first_i, count_i, first_j, count_j = source.box(along, across)
    total = count_i * count_j
    blocks, heads = [], []
    ends = np.cumsum(total)
    start = 0
    while start < len(total):
        before = ends[start - 1] if start else 0
        stop = max(int(np.searchsorted(ends, before + _HEADS, side="right")), start + 1)
        of = np.repeat(np.arange(start, stop), total[start:stop])
        if len(of):
            place = np.arange(len(of)) - (ends[of] - total[of] - before)
            made = source.placed(f, first_i[of] + place // count_j[of], first_j[of] + place % count_j[of])
            good = _inside(polygons, of, *f.coordinates(made))
            blocks.append(polygons.rows[of[good]])
            heads.append(made[good])
        start = stop
    if not heads:
        return np.zeros(0, dtype=int), np.zeros((0, 3))
    return np.concatenate(blocks), np.concatenate(heads)


def _design_properties(support: Support, standard: DesignStandard) -> dict:
    """Per property key: (type, design parameters (6,), design table (K, 2), method, shear, active, bonded percentage
    or None). The parameters of a bolt are those :func:`design_bolt` gives for its length."""

    out = {}
    rows = max([2] + [len(p.table) for p in support.bolt_properties])
    for prop in support.bolt_properties:
        found = design_bolts(np.array([int(prop.bolt_type)]), prop.values()[None], prop.table_array(rows)[None],
                             standard)
        out[prop.key] = (int(prop.bolt_type), found.params[0, 0], found.table[0, 0], int(prop.efficiency_method),
                         bool(prop.use_shear), bool(prop.active), prop.used_bonded_percent())
    return out


def design_bolt(properties: Mapping[str, tuple], key: str, length: float) -> tuple:
    """The design properties of a bolt of ``length`` (m) of the property ``key`` of :func:`_design_properties`, its
    bonded length worked out when it is a percentage of its own (R02-17, RF-1b): the only place where it is."""

    found = properties[key]
    percent = found[6]
    if percent is None:
        return found
    params = np.array(found[1], dtype=float)
    params[BONDED_LENGTH] = percent / 100.0 * length
    return (found[0], params, *found[2:])


def bolts_on_blocks(support: Support | None, geometry: SlopeGeometry, origin, roles, kinds, layout: BlockLayout,
                    normals, ds, result, movement, standard: DesignStandard, details: bool = True) -> Bolted:
    """The bolts of ``support`` on a batch of N blocks of the same kind: their half-spaces ``normals`` (N, m, 3) and
    ``ds`` (N, m), their ``roles``, ``kinds`` and ``layout``, their measures ``result`` (OGR-CoreBlock 004) and the
    direction of movement of each, ``movement`` (N, 3), NaN when stable (RF-8, RF-19, RF-21). Without ``details``
    only the sums (what the optimization needs)."""

    n = len(ds)
    active, passive = np.zeros((n, 3)), np.zeros((n, 3))
    bolts: list[list[dict]] = [[] for _ in range(n)]
    spots: list[list[int]] = [[] for _ in range(n)]
    found = sources(support, geometry)
    if not found or n == 0:
        return Bolted(active, passive, bolts, spots)
    frames = {face: frame(geometry, origin, face) for face in {s.face for s in found}}
    polygons = {face: _face_polygons(face, f, result, roles) for face, f in frames.items()}
    block_of, source_of, heads = [], [], []
    for index, source in enumerate(found):
        if polygons[source.face] is None:
            continue
        rows, made = _heads_on(source, frames[source.face], polygons[source.face])
        block_of.append(rows)
        source_of.append(np.full(len(rows), index))
        heads.append(made)
    if not heads or not sum(len(h) for h in heads):
        return Bolted(active, passive, bolts, spots)
    block_of, source_of = np.concatenate(block_of), np.concatenate(source_of)
    heads = np.concatenate(heads)[:, None, :]
    directions = np.array([s.direction for s in found])[source_of][:, None, :]
    lengths = np.array([s.length for s in found])[source_of][:, None]
    kinds = np.asarray(kinds, dtype=int)
    crossing = bolt_crossing(np.asarray(normals, dtype=float)[block_of], np.asarray(ds, dtype=float)[block_of], kinds,
                             heads, directions, lengths, layout=layout)
    acts = crossing.valid & (crossing.reason[:, 0] == 0)
    if not acts.any():
        return Bolted(active, passive, bolts, spots)
    pick = np.flatnonzero(acts)
    single = np.array([s.single for s in found])
    for at in pick[single[source_of[pick]]]:  # R02-08, RF-1: the crossing that decides whether a bolt acts, no other
        spots[block_of[at]].append(found[source_of[at]].number)
    props = _design_properties(support, standard)
    order = [design_bolt(props, s.property, s.length) for s in found]  # per source
    of = source_of[pick]
    kind = np.array([o[0] for o in order])[of][:, None]
    params = np.array([o[1] for o in order])[of][:, None]
    table = np.array([o[2] for o in order])[of][:, None]
    method = np.array([o[3] for o in order])[of][:, None]
    shear = np.array([o[4] for o in order])[of][:, None]
    is_active = np.array([o[5] for o in order])[of][:, None]
    forces = bolt_forces(kind, params, crossing.inside[pick], crossing.anchored[pick], lengths[pick], directions[pick],
                         crossing.normal[pick], np.asarray(movement, dtype=float)[block_of[pick]], table,
                         efficiency=method, shear=shear, active=is_active)
    good = forces.valid
    np.add.at(active, block_of[pick][good], forces.active[good])
    np.add.at(passive, block_of[pick][good], forces.passive[good])
    if details:
        names = [s.name for s in found]
        keys = [s.property for s in found]
        rows = np.flatnonzero(good)
        at = pick[rows]
        head, exit_, toward = heads[at, 0].tolist(), crossing.exit[at, 0].tolist(), directions[at, 0].tolist()
        length, inside = lengths[at, 0].tolist(), crossing.inside[at, 0].tolist()
        anchored = crossing.anchored[at, 0].tolist()
        capacity, efficiency = forces.capacity[rows, 0].tolist(), forces.efficiency[rows, 0].tolist()
        deformation = [DEFORMATIONS[DeformationMode(v)] for v in forces.deformation[rows, 0].tolist()]
        failure = [FAILURES[BoltFailure(v)] for v in forces.failure[rows, 0].tolist()]
        magnitude, force = forces.magnitude[rows, 0].tolist(), forces.force[rows, 0].tolist()
        acting = is_active[rows, 0].tolist()
        owner, origin_of = block_of[at].tolist(), source_of[at].tolist()
        for q in range(len(rows)):
            bolts[owner[q]].append({
                "source": names[origin_of[q]], "property": keys[origin_of[q]], "head": head[q], "exit": exit_[q],
                "direction": toward[q], "length": length[q], "inside": inside[q], "anchored": anchored[q],
                "capacity": capacity[q], "efficiency": efficiency[q], "deformation": deformation[q],
                "failure": failure[q], "magnitude": magnitude[q], "force": force[q], "active": bool(acting[q])})
    return Bolted(active, passive, bolts, spots)


#: A₀ · ŝ within this of zero, relative to |A₀|, does not push the block: it is held (review R01-05)
_HELD = 1e-9
_DOWN = np.array([0.0, 0.0, -1.0])


def held_by_bolts(weight, others, bolts, moves, direction, moved_without) -> np.ndarray:
    """Whether the active bolts hold each of N blocks (review R01-05, RF-1, RF-2).

    Active support «decreases the driving force» (the help of the program of reference, «Active and Passive Bolt
    Models»; the tensioned anchor of Hoek and Bray 1981 and Wyllie and Mah 2004, whose component along the sliding
    subtracts from the driving force): a tensioned bolt acts before the block moves and cannot set it moving, since
    towards its anchor it slackens. So a block with active bolts is held by them when, with them, it moves in a
    direction ŝ that no other active force pushes, A₀ · ŝ ≤ 0 with A₀ = W · (0, 0, −1) + ``others``, or when with them
    it does not move and without them it did. A load in A₀ that pushes the block upslope is still computed (RF-2).

    ``weight`` (N,) the design weight, kN; ``others`` (N, 3) the active forces without the active bolts (water, loads,
    seismic), kN; ``bolts`` (N, 3) the active force of the bolts, kN; ``moves`` (N,) whether the block moves with all
    of them and ``direction`` (N, 3) its direction of movement (NaN when it does not); ``moved_without`` (N,) whether it
    moved without the active bolts (OGR-CoreBlock 006, ``sliding_direction`` and ``block_equilibrium``)."""

    base = np.asarray(weight, dtype=float).reshape(-1)[:, None] * _DOWN + np.asarray(others, dtype=float)
    bolts = np.asarray(bolts, dtype=float)
    moves = np.asarray(moves, dtype=bool)
    acting = np.linalg.norm(bolts, axis=1) > 0.0
    s = np.where(moves[:, None], np.nan_to_num(np.asarray(direction, dtype=float)), 0.0)
    push = np.einsum("nk,nk->n", base, s)
    reversed_ = moves & (push <= _HELD * np.linalg.norm(base, axis=1))
    stopped = ~moves & np.asarray(moved_without, dtype=bool)
    return acting & (reversed_ | stopped)


def held_equilibrium(equilibrium, held: np.ndarray):
    """``equilibrium`` (OGR-CoreBlock 006, ``EquilibriumResult``) with the ``held`` blocks as the core gives a stable
    one: every factor of safety infinite, no movement, no faces in contact, every force 0 (review R01-05, RF-1)."""

    held = np.asarray(held, dtype=bool)
    if not held.any():
        return equilibrium
    from ogr_coreblock.mechanics import FailureMode, FsDefinition

    fields = equilibrium._asdict()
    out = {}
    for key, value in fields.items():
        if not isinstance(value, np.ndarray) or key in ("valid", "code", "force", "pressure_code"):
            out[key] = value
            continue
        value = value.copy()
        if key in ("fs", "fs_unsupported", "fs_supported", "fs_falling"):
            value[held] = np.inf
        elif key == "mode":
            value[held] = int(FailureMode.STABLE)
        elif key == "governing":
            value[held] = int(FsDefinition.NONE)
        elif key == "faces":
            value[held] = -1
        elif key in ("direction", "trend", "plunge"):
            value[held] = np.nan
        else:  # the forces and stresses of the faces, the driving and resisting forces, the required pressure
            value[held] = 0.0
        out[key] = value
    return type(equilibrium)(**out)


def support_data(bolted: Bolted | None, shotcreted: Shotcreted | None, n: int) -> dict:
    """The support of block ``n`` of a batch as its result gives it (RF-19). ``spot_bolts``: the numbers of the spot
    bolts that go through it, kept when the list of its bolts is not (R02-08, RF-1)."""

    data = {"bolts": [], "spot_bolts": [], "active": [0.0, 0.0, 0.0], "passive": [0.0, 0.0, 0.0],
            "shotcrete": {"traces": 0.0, "area": 0.0, "force": [0.0, 0.0, 0.0], "weight": 0.0}}
    if bolted is not None:
        data["bolts"] = bolted.bolts[n]
        data["spot_bolts"] = bolted.spots[n]
        data["active"] = [float(v) for v in bolted.active[n]]
        data["passive"] = [float(v) for v in bolted.passive[n]]
    if shotcreted is not None:
        data["shotcrete"] = {"traces": float(shotcreted.traces[n]), "area": float(shotcreted.area[n]),
                             "force": [float(v) for v in shotcreted.force[n]], "weight": float(shotcreted.weight[n])}
    return data
