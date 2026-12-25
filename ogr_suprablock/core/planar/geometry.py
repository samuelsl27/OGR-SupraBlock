# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The planar block of a joint on the slope (spec 005, RF-2 to RF-6; plan, «Bloque máximo por
semiespacios», «Berma por desplazamiento de la junta», «Grieta después de la berma», «Buzamiento aparente
como proyección de los datos»).

**The maximum block** (RF-3; decision 1 of the spec): the prism between the slope face, the upper face,
the joint and two lateral release surfaces without strength, vertical and perpendicular to the crest, the
slope length L apart and centred on the origin (25 m with an automatic length, the program of reference's:
review R01-25, RF-2; before it, 1 m, per metre). The joint goes through the toe — H below the crest, on the face,
perpendicular to the crest — at the end of the length where it is lowest, so that the lowest vertex of the block is H
below the crest:
the classic section of Hoek and Bray (1981, ch. 7) along the length when the joint strikes as the crest,
and the block of the tutorial of the program of reference when its trace on the face is inclined.

**Why a joint forms none** (RF-2), from the angles in section (the apparent dips in the direction the slope
faces, Hoek and Bray 1981, ch. 3; spec 002): the joint does not daylight when it is as steep as the face or
steeper, and does not meet the upper face behind the crest when it is as flat as the upper face or flatter. With the
true dip it must also dip less than the face, ψp < ψf (Hoek and Bray 1981, ch. 7; review R01-12, RF-4): a joint as
steep as the face that strikes another way is flatter in section and would give a sliver of no volume.

**The bench width** (RF-3b; decision 2): when the backbreak of the block (the largest horizontal distance,
perpendicular to the crest, from the crest to one of its vertices) passes a given bench width B, the joint
is moved parallel to itself towards the crest until the backbreak is B; the length stays. The backbreak is
linear in the term d of the joint while the block keeps its shape: Δd = (B − b) / (back · M⁻¹e₁), M the
normals of the joint, the upper face and a lateral plane (whose vertex is the rear one), repeated on the
real vertices. A block the tension crack cuts is measured after the cut (review R02-29): one that fits is left as it is,
and one that does not is reduced with its crack, both terms by one factor s about the point of the crest at the origin
(the section is reduced; the length stays). Its backbreak b(s) is the largest value of a linear function over
half-spaces whose terms are linear in s, so it is concave and piecewise linear, and Newton's iteration from s = 1 ends
in a few steps (:func:`_reduced`).

**The tension crack** (RF-4; decision 4): a plane without strength through the point of the upper face at
its distance T from the crest, measured horizontally and perpendicular to the crest at the origin (as the
planar theory of the program of reference writes it, C = B + (T, T tan ψs)). It is admitted when it
truncates the block above the joint: it cuts away a rear vertex (of the joint and the upper face, behind the
crest) and leaves every vertex of the slope face on the side kept; with an oblique joint and the true dip it
may cut part of the length only. A crack of less area than the minimum (with that box ticked) is ignored.
It cuts the block before the bench width (review R02-29; until then, after it). A crack that is not admitted (review R01-34,
:func:`~ogr_suprablock.core.slope.crack.crack_verdict`): one that does not go through the block (behind the
outcrop on the upper face of the joint the bench width has not moved, or in the air) leaves the block whole, which
says so (RF-1, RF-2); through the slope face (RF-4), or with the slope face behind it (RF-3), there is no block.

**The persistence** (spec 013, RF-4, RF-5; its decisions 6 and 8, changed by review R01-11): only joint 1, the
sliding plane, counts. With the joint length by persistence, the length of the joint is the largest dimension of its
plane, across the width too (the length of the slope given or automatic: review R01-25); by the trace length, the
length of the plane in section (the area of its face over the length). Small spacing moves the joint towards the crest
(as the bench width does): in section until that length is the one given; by the largest dimension, by the ratio of
the persistence to the largest dimension of the block before it, which reduces the section by that ratio and keeps the length along the crest
(the rule of the program of reference, R01-11). Large spacing builds the block from the point of the face at the
sampled position of the height (the backbreak of the maximum block times the position: the section reduced about the
crest), and the block is not formed when it passes the bench width or its joint is longer than the one given.

**Apparent dip** (RF-6; decision 5): the joint, the upper face and the crack are replaced by planes of
their apparent dip in the dip direction α of the slope face, dipping to α (to α + 180° when it is
negative), so that the block is their section extruded along the length: the equivalent 2D block.

Units: lengths and coordinates in m, angles in degrees; normals without unit.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from itertools import combinations
from typing import Mapping, Sequence

import numpy as np
from ogr_coreblock.geometry import BlockLayout, FaceKind, block
from ogr_coreblock.orientation import apparent_dip, plane_normal

from ogr_suprablock.core.bench.persistence import (LARGE, SMALL, JointLimit, face_points, persistence,
                                                   polygon_area)
from ogr_suprablock.core.messages import Said, say
from ogr_suprablock.core.slope.crack import CUTS_FACE, NO_FRONT, OUTSIDE, crack_verdict
from ogr_suprablock.core.slope.geometry import SlopeGeometry, slope_geometry
from ogr_suprablock.core.slope.model import Slope, analysis_length

#: the roles of the half-spaces of a planar block, in their order
JOINT, FACE, UPPER, SIDE_1, SIDE_2, CRACK = "joint", "face", "upper_face", "side_1", "side_2", "tension_crack"
ROLES = (JOINT, FACE, UPPER, SIDE_1, SIDE_2)
#: the lateral release surfaces and the crack cut the block without strength (spec 002)
KINDS = {JOINT: FaceKind.JOINT, FACE: FaceKind.FREE, UPPER: FaceKind.FREE, SIDE_1: FaceKind.CLIP,
         SIDE_2: FaceKind.CLIP, CRACK: FaceKind.CLIP}
#: why a crack that is not admitted leaves no block (review R01-34, RF-4, RF-3)
_NOT_ADMITTED = {CUTS_FACE: "planar.crack_cuts_face", NO_FRONT: "planar.crack_no_front"}
#: the definitions of orientation (RF-5, RF-6)
TRUE_DIP, APPARENT_DIP = "true_dip", "apparent_dip"
ORIENTATIONS = (TRUE_DIP, APPARENT_DIP)
#: two angles in section this close (degrees) are equal (a joint as steep as the face does not daylight)
_SAME_ANGLE = 1e-9
#: points within this many metres (relative to the height of the slope) of a plane are on it
_ON = 1e-9


@dataclass(frozen=True)
class PlanarShape:
    """A planar block before its measures: the half-spaces nᵢ · x ≤ dᵢ (outward normals) with their
    ``roles``; its ``height`` (m, the vertical distance from its lowest vertex to the crest) and that of the
    maximum block; the ``scale`` (height / maximum height) and the limit that gave it (``"bench_width"`` or
    ``""``); whether the crack cuts it; the ``length`` along the crest (m);
    the angles in section of the joint (its apparent dip) and of the crack (0° to 180° from the horizontal
    towards the face; 0 without crack)."""

    normals: np.ndarray
    ds: np.ndarray
    roles: tuple[str, ...]
    height: float
    maximum_height: float
    scale: float
    scaled_by: str
    crack: bool
    length: float
    plane_angle: float
    crack_angle: float = 0.0
    #: the factor the limits of the user gave (spec 015, RF-10) and the key of the parameter that governs it ("" when
    #: it is not scaled)
    scaling: float = 1.0
    scaling_by: str = ""
    #: the tension crack does not go through the block, which is the one without it (review R01-34, RF-1, RF-2)
    crack_outside: bool = False
    #: the factor the bench width gave to the block and to the distance of its crack (review R02-29, RF-2)
    crack_scale: float = 1.0

    @property
    def layout(self) -> BlockLayout:
        return BlockLayout(tuple(KINDS[r] for r in self.roles))

    def index(self, role: str) -> int:
        return self.roles.index(role) if role in self.roles else -1


def _angle(value: float) -> str:
    """An angle as a message writes it: to the thousandth, no trailing zeros."""

    return f"{round(value, 3):g}"


def _projected(dip: float, dip_direction: float, alpha: float) -> tuple[float, float]:
    """The plane of the apparent dip of (dip, dip_direction) in the direction α (RF-6)."""

    psi = float(apparent_dip(dip, dip_direction, alpha).angle[0])
    if not math.isfinite(psi):  # a vertical plane seen along its strike: it stays vertical
        return 90.0, alpha % 360.0
    return abs(psi), (alpha if psi >= 0.0 else alpha + 180.0) % 360.0


def prepared(slope: Slope, orientation: str) -> Slope:
    """The slope the blocks are built on: with the apparent dip, its upper face and its crack projected on
    the dip direction of the slope face (RF-6); with the true dip, as it is."""

    if orientation != APPARENT_DIP:
        return slope
    alpha = slope.face.dip_direction
    upper = slope.upper_face
    crack = slope.tension_crack
    dip, direction = _projected(upper.dip, upper.dip_direction, alpha)
    upper = replace(upper, dip=dip, dip_direction=direction)
    dip, direction = _projected(crack.dip, crack.dip_direction, alpha)
    crack = replace(crack, dip=dip, dip_direction=direction)
    return replace(slope, upper_face=upper, tension_crack=crack)


def projected_joint(slope: Slope, dip: float, dip_direction: float, orientation: str) -> tuple[float, float]:
    """The joint the block is built with (RF-5, RF-6): itself, or its apparent dip in the dip direction of the
    face."""

    if orientation != APPARENT_DIP:
        return float(dip), float(dip_direction)
    return _projected(dip, dip_direction, slope.face.dip_direction)


def upward(dip: float, dip_direction: float) -> np.ndarray:
    """The upward unit normal of a plane (OGR-CoreBlock 002)."""

    return plane_normal(float(dip), float(dip_direction)).vector[0]


def _vertices(result, row: int) -> np.ndarray:
    points = result.vertices[row].reshape(-1, 3)
    return points[np.isfinite(points).all(axis=1)]


def _blocks(normals, ds, roles):
    return block(np.asarray(normals, dtype=float), np.asarray(ds, dtype=float),
                 BlockLayout(tuple(KINDS[r] for r in roles)))


def _height(points: np.ndarray, origin: np.ndarray, crest: np.ndarray) -> float:
    """The vertical distance from the lowest vertex to the crest at its place along it."""

    along = (points - origin) @ crest
    return float(np.max(origin[2] + along * crest[2] - points[:, 2]))


def planar_blocks(slope: Slope, geometry: SlopeGeometry, joints: Sequence[tuple[int, float, float]],
                  orientation: str = TRUE_DIP, limit: JointLimit | None = None,
                  scale: Mapping[str, float] | None = None) -> list[PlanarShape | Said]:
    """The planar block of each joint ``(number, dip, dip_direction)`` (spec 003 numbers, true orientations)
    on ``slope``, whose geometry is ``geometry`` (spec 002), or why it forms none (RF-2). ``orientation``:
    ``"true_dip"`` or ``"apparent_dip"`` (RF-5, RF-6). The joints are built together: the maximum blocks, the
    bench width and the crack each in one batch of OGR-CoreBlock 004 (plan, «Medidas y equilibrio en lote»).
    ``scale``: the limits of the user (spec 015), key of the parameter → value."""

    if geometry.problems:
        return [geometry.problems[0]] * len(joints)
    if orientation == APPARENT_DIP:
        slope = prepared(slope, orientation)
        geometry = slope_geometry(slope)
        if geometry.problems:
            return [geometry.problems[0]] * len(joints)

    face = np.asarray(geometry.face_normal, dtype=float)
    upper = np.asarray(geometry.upper_normal, dtype=float)
    crest = np.asarray(geometry.crest, dtype=float)
    back = np.asarray(geometry.back_vector, dtype=float)
    origin = np.asarray(slope.origin, dtype=float)
    height = slope.face.height
    length = analysis_length(slope)  # review R01-25, RF-2; R02-04: the automatic length if so
    tolerance = _ON * max(height, 1.0)

    # the toe at each end of the length: H below the crest, on the face, perpendicular to the crest
    down = np.cross(face, crest)
    down /= np.linalg.norm(down)
    if down[2] > 0.0:
        down = -down
    toes = np.array([origin + end * 0.5 * length * crest + down * height / -down[2] for end in (-1.0, 1.0)])
    sides = [float(crest @ origin + 0.5 * length), float(-crest @ origin + 0.5 * length)]

    out: list = [None] * len(joints)
    if not joints:
        return out
    numbers = [number for number, _, _ in joints]
    planes = np.array([projected_joint(slope, dip, direction, orientation) for _, dip, direction in joints])
    psi = apparent_dip(planes[:, 0], planes[:, 1], geometry.facing).angle
    upwards = plane_normal(planes[:, 0], planes[:, 1]).vector
    rows, normals, ds = [], [], []
    for index, number in enumerate(numbers):
        if psi[index] >= geometry.face_angle - _SAME_ANGLE:
            out[index] = say("planar.no_daylight", joint=number, plane=_angle(psi[index]),
                             face=_angle(geometry.face_angle))
            continue
        if psi[index] <= geometry.upper_angle + _SAME_ANGLE:
            out[index] = say("planar.no_upper_face", joint=number, plane=_angle(psi[index]),
                             upper=_angle(geometry.upper_angle))
            continue
        # review R01-12, RF-4: the plane daylights only when it dips less than the face, ψp < ψf (Hoek and Bray 1981,
        # ch. 7), in true dip: one as steep as the face, with another dip direction, is flatter in section and gave
        # a sliver of no volume. With the apparent dip the joint is already its plane in section.
        if planes[index, 0] >= geometry.face_angle - _SAME_ANGLE:
            out[index] = say("planar.steeper_than_face", joint=number, dip=_angle(planes[index, 0]),
                             face=_angle(geometry.face_angle))
            continue
        joint = upwards[index]
        toe = toes[int(np.argmax(toes @ joint))]  # where the joint is lowest
        rows.append(index)
        normals.append([-joint, face, upper, crest, -crest])
        ds.append([float(-joint @ toe), float(face @ origin), float(upper @ origin), *sides])
    if not rows:
        return out

    # the maximum blocks
    normals, ds = np.array(normals), np.array(ds)
    found = _blocks(normals, ds, ROLES)
    built = {}
    for k, index in enumerate(rows):
        if found.valid[k] and found.volume[k] > 0.0:
            points = _vertices(found, k)
            built[k] = [ds[k].copy(), points, _height(points, origin, crest), ""]
        else:
            out[index] = say("planar.no_block", joint=numbers[index])

    given = not slope.upper_face.use_default_bench_width
    if limit is not None and limit.spacing == LARGE:
        # spec 013, RF-4: the block from the point at the sampled position, not formed if it passes the bench width
        targets = {}
        for k, (_, points, _, _) in list(built.items()):
            target = float(limit.position) * float(np.max((points - origin) @ back))
            if not limit.position > 0.0 or (given and target > slope.upper_face.bench_width + tolerance):
                out[rows[k]] = say("bench.planar_exceeds", joint=numbers[rows[k]])
                del built[k]
            else:
                targets[k] = target
        for k in _bench(built, normals, origin, back, targets, tolerance, "position"):
            out[rows[k]] = say("planar.no_block", joint=numbers[rows[k]])
            del built[k]
    elif given:
        # the bench width (RF-3b)
        width = slope.upper_face.bench_width
        maximum_blocks = {k: [row[0].copy(), *row[1:]] for k, row in built.items()}
        for k in _bench(built, normals, origin, back, width, tolerance):
            out[rows[k]] = say("planar.no_block", joint=numbers[rows[k]])
            del built[k]
    if limit is not None and limit.joints[0] is not None:
        _persistence(built, rows, numbers, out, normals, origin, back, length, limit, tolerance)

    # the crack (RF-4)
    cuts, factors = {}, {}
    if slope.tension_crack.exists and built:
        cuts = _crack(built, normals, slope, geometry, origin, back, upper, tolerance)
        if given and limit is None:
            # review R02-29, RF-1: the crack cuts the block the bench width has not limited yet, and the bench width
            # limits what is left, also with a crack farther than the bench width (RF-3)
            larger = {k: maximum_blocks[k] for k, row in built.items() if row[3] == "bench_width"}
            found, factors = _reduced(larger, _crack(larger, normals, slope, geometry, origin, back, upper, tolerance)
                                      if larger else {}, normals, slope, geometry, origin, back, upper, tolerance)
            for k, cut in found.items():
                cuts[k], built[k] = cut, larger[k]
    for k, (term, points, maximum, scaled_by) in built.items():
        index = rows[k]
        normals_k, roles, crack, crack_angle, outside = normals[k], ROLES, False, 0.0, False
        cut = cuts.get(k)
        if isinstance(cut, str) and cut == OUTSIDE:
            outside = True  # review R01-34, RF-1: the block without crack
        elif isinstance(cut, str):
            out[index] = say(cut, joint=numbers[index])
            continue
        elif cut is not None:
            normals_k, term, crack_angle = cut
            roles, crack = ROLES + (CRACK,), True
        block_height = _height(points, origin, crest)
        out[index] = PlanarShape(normals_k, term, roles, block_height, maximum, block_height / maximum, scaled_by,
                                 crack, length, float(psi[index]), crack_angle, crack_outside=outside,
                                 crack_scale=factors.get(k, 1.0))
    if scale:
        shaped = [i for i, shape in enumerate(out) if isinstance(shape, PlanarShape)]
        for i, shape in zip(shaped, scaled_planar([out[i] for i in shaped], scale, slope.material.unit_weight, origin,
                                                  crest)):
            out[i] = shape
    return out


def scaled_planar(shapes: list[PlanarShape], limits: Mapping[str, float], unit_weight: float, origin: np.ndarray,
                  crest: np.ndarray) -> list[PlanarShape]:
    """The planar blocks scaled to the ``limits`` of the user (spec 015, RF-10 to RF-12; decision 3, the owner's):
    about the point of the crest at the origin, with the joint and the crack moving and, with a given length, the two
    lateral planes too (the whole block: its length shrinks with it; with an automatic length too, 25 m long since
    review R01-25). A batch of OGR-CoreBlock 013 per kind of block. The ``scale`` of the shape stays that of the
    bench width (spec 015, decision 10)."""

    from ogr_suprablock.core.scale.geometry import scale_batch, vertices

    out = list(shapes)
    groups: dict[tuple[str, ...], list[int]] = {}
    for index, shape in enumerate(shapes):
        groups.setdefault(shape.roles, []).append(index)
    for roles, indices in groups.items():
        layout = shapes[indices[0]].layout
        moves = np.array([role not in (FACE, UPPER) for role in roles])
        normals = np.array([shapes[i].normals for i in indices])
        ds = np.array([shapes[i].ds for i in indices])
        centres = np.tile(np.asarray(origin, dtype=float), (len(indices), 1))
        factors, keys, scaled = scale_batch(normals, ds, roles, layout, centres, moves, limits, unit_weight)
        moved = vertices(normals, scaled, layout)
        for k, i in enumerate(indices):
            shape = shapes[i]
            if factors[k] >= 1.0:
                continue
            s = float(factors[k])
            out[i] = replace(shape, ds=scaled[k], height=_height(moved[k], origin, crest), scaling=s, scaling_by=keys[k],
                             length=shape.length * s)
    return out


def section_length(term, points, normals, length: float, tolerance: float) -> float:
    """The length of the joint of a block in section (spec 013, decision 6): the area of its face over the length of
    the block along the crest."""

    on = face_points(points, normals[0], float(term[0]), tolerance)
    return polygon_area(on, normals[0]) / length


def by_largest_dimension(limit: JointLimit) -> bool:
    """Whether the persistence of a planar block is the largest dimension of its plane (review R01-11, RF-1): with the
    joint length by persistence. The trace length has no other evidence: it keeps the length of the plane in section
    (spec 013, decision 6). Since review R01-25 an automatic slope length is 25 m long, no longer a block per metre
    without width."""

    return limit.by_persistence()


def joint_length(term, points, normals, length: float, largest: bool, tolerance: float) -> float:
    """The length of the joint of a planar block the persistence is compared with: the largest distance between two
    vertices of its plane (the definition of the persistence, as the wedge's: spec 013, RF-2) when ``largest``
    (:func:`by_largest_dimension`), else its length in section (:func:`section_length`)."""

    if largest:
        return persistence(face_points(points, normals[0], float(term[0]), tolerance))
    return section_length(term, points, normals, length, tolerance)


def _persistence(built, rows, numbers, out, normals, origin, back, length, limit: JointLimit, tolerance) -> None:
    """The persistence of joint 1 on the blocks of ``built`` (spec 013, RF-4, RF-5; review R01-11, RF-1). Small
    spacing moves the joint parallel towards the crest (as the bench width moves it): in section, until its length is
    the one given (exact with the apparent dip; an oblique joint with the true dip is moved again until it fits); by
    its largest dimension, once, by the ratio P / D of the persistence to the largest dimension of the plane of the
    block before the reduction, so that its section is reduced by that ratio and its length along the crest stays (the
    rule of the program of reference, reproduced on the 500 samples of its tutorial: R01-11, re-evaluation 1; the
    plane reduced may stay longer than P). Large spacing leaves out the blocks whose joint is longer than the one
    given."""

    given = float(limit.joints[0])
    largest = by_largest_dimension(limit)
    # by its largest dimension the length does not scale with the move (the length along the crest stays): one pass
    for _ in range(1 if largest else 4):
        targets = {}
        for k, (term, points, _, _) in built.items():
            found = joint_length(term, points, normals[k], length, largest, tolerance)
            if found > given * (1.0 + 1e-9):
                if limit.spacing == SMALL:
                    targets[k] = float(np.max((points - origin) @ back)) * given / found
                else:
                    out[rows[k]] = say("bench.planar_short", joint=numbers[rows[k]])
                    targets[k] = None
        for k in [k for k, v in targets.items() if v is None]:
            del built[k]
            del targets[k]
        if not targets:
            return
        for k in _bench(built, normals, origin, back, targets, tolerance, "persistence"):
            out[rows[k]] = say("planar.no_block", joint=numbers[rows[k]])
            del built[k]


def _bench(built: dict, normals, origin, back, width, tolerance, label: str = "bench_width") -> list:
    """Move the joint of each block of ``built`` (row → [terms, vertices, maximum height, limit]) whose
    backbreak passes ``width`` (a number, or one per row: spec 013) until it is ``width`` (RF-3b), in batches; the
    rows that would leave no block. ``label`` is the limit said in the shape."""

    widths = width if isinstance(width, dict) else {k: width for k in built}
    lost = []
    moving = {}
    for k, (term, points, _, _) in built.items():
        if k not in widths:
            continue
        width_k = widths[k]
        backbreak = float(np.max((points - origin) @ back))
        if backbreak > width_k + tolerance:
            # the backbreak is linear in the term of the joint: its rate at the rear vertex (joint, upper face,
            # a lateral plane)
            rate = float(back @ np.linalg.solve(normals[k][[0, 2, 3]], [1.0, 0.0, 0.0]))
            if abs(rate) <= 1e-12:
                lost.append(k)
                continue
            moving[k] = rate
            built[k][3] = label
    for _ in range(8):
        if not moving:
            break
        keys = list(moving)
        for k in keys:
            backbreak = float(np.max((built[k][1] - origin) @ back))
            built[k][0][0] += (widths[k] - backbreak) / moving[k]
        result = _blocks(normals[keys], np.array([built[k][0] for k in keys]), ROLES)
        for n, k in enumerate(keys):
            if not (result.valid[n] and result.volume[n] > 0.0):
                lost.append(k)
                del moving[k]
                continue
            built[k][1] = _vertices(result, n)
            if abs(float(np.max((built[k][1] - origin) @ back)) - widths[k]) <= tolerance:
                del moving[k]
    return lost


def _rate(normals: np.ndarray, terms: np.ndarray, moves: np.ndarray, point: np.ndarray, back: np.ndarray,
          tolerance: float) -> float | None:
    """How fast the largest value of back · x over the half-spaces changes when their ``terms`` move at ``moves``, at
    the vertex ``point`` where it is reached: Σ λᵢ movesᵢ, λ ≥ 0 with Σ λᵢ nᵢ = back on three planes of that vertex (the
    multipliers of the linear program). None when no three planes give them."""

    on = np.flatnonzero(np.abs(normals @ point - terms) <= tolerance)
    for three in combinations(on, 3):
        matrix = normals[list(three)].T
        if abs(np.linalg.det(matrix)) <= 1e-12:
            continue
        multipliers = np.linalg.solve(matrix, back)
        if multipliers.min() >= -1e-9:
            return float(multipliers @ moves[list(three)])
    return None


def _reduced(built: dict, cuts: dict, normals, slope, geometry, origin, back, upper, tolerance) -> tuple[dict, dict]:
    """The ``cuts`` of :func:`_crack` with the blocks the crack cuts and that pass the bench width reduced with their
    crack until they fit (review R02-29, RF-2), and the factor of each; without those that no crack cuts or that no
    size fits. The rows of ``built`` are reduced too."""

    width = slope.upper_face.bench_width
    roles = ROLES + (CRACK,)
    cuts = {k: cut for k, cut in cuts.items() if isinstance(cut, tuple)}
    factors = {k: 1.0 for k in cuts}
    moves = {}
    for k in factors:
        planes, terms, _ = cuts[k]
        moves[k] = np.zeros(len(terms))
        for i in (0, len(terms) - 1):  # the joint and the crack: d(s) = n · O + s (d − n · O)
            moves[k][i] = terms[i] - planes[i] @ origin
    active, lost = list(factors), []
    for _ in range(50):
        if not active:
            break
        terms = {k: cuts[k][1] + (factors[k] - 1.0) * moves[k] for k in active}
        result = _blocks([cuts[k][0] for k in active], [terms[k] for k in active], roles)
        left = []
        for n, k in enumerate(active):
            if not (result.valid[n] and result.volume[n] > 0.0):
                lost.append(k)
                continue
            points = _vertices(result, n)
            reach = (points - origin) @ back
            rear = float(reach.max())
            if (rear <= width + tolerance if factors[k] == 1.0 else abs(rear - width) <= tolerance):
                continue
            rates = [_rate(cuts[k][0], terms[k], moves[k], p, back, tolerance)
                     for p in points[reach >= rear - tolerance]]
            rate = next((r for r in rates if r is not None and r > 1e-12), None)
            factor = 0.0 if rate is None else factors[k] + (width - rear) / rate
            if factor <= 0.0:
                lost.append(k)
                continue
            factors[k] = factor
            left.append(k)
        active = left
    for k in lost + active:
        del factors[k], cuts[k]
    # the reduced blocks: the joint moved, and the crack still admitted (an oblique one may reach the slope face)
    small = {k: s for k, s in factors.items() if s < 1.0}
    if small:
        keys = list(small)
        for k in keys:
            built[k][0][0] += (small[k] - 1.0) * moves[k][0]
        result = _blocks(normals[keys], np.array([built[k][0] for k in keys]), ROLES)
        for n, k in enumerate(keys):
            built[k][1], built[k][3] = _vertices(result, n), "bench_width"
        again = replace(slope, tension_crack=replace(slope.tension_crack, use_minimum_area=False))
        for k in keys:
            cut = _crack({k: built[k]}, normals, again, geometry, origin, back, upper, tolerance, small[k])[k]
            if isinstance(cut, tuple):
                cuts[k] = cut
            else:
                del cuts[k], factors[k]
    return cuts, factors


def _crack(built: dict, normals, slope, geometry, origin, back, upper, tolerance, factor: float = 1.0) -> dict:
    """For each block of ``built``: its half-spaces cut by the crack, their terms and the angle of the crack in
    section; None when it is ignored (an area under the minimum); :data:`~ogr_suprablock.core.slope.crack.OUTSIDE`
    when it does not go through the block, which is then the one without crack (review R01-34, RF-1); or the code of
    why there is no block (RF-4; R01-34, RF-3, RF-4). The admitted cuts are measured in one batch. ``factor``: of the
    distance of the crack (R02-29)."""

    tension = slope.tension_crack
    distance = factor * tension.distance
    # the point of the upper face T behind the crest, horizontally and perpendicular to it, at the origin
    rise = -distance * float(upper @ back) / upper[2] if abs(upper[2]) > 1e-12 else 0.0
    point = origin + distance * back + np.array([0.0, 0.0, rise])
    crack = upward(tension.dip, tension.dip_direction)
    psi = float(apparent_dip(tension.dip, tension.dip_direction, geometry.facing).angle[0])
    angle = 90.0 if not math.isfinite(psi) else (psi if psi >= 0.0 else 180.0 + psi)
    out, admitted = {}, {}
    for k, (term, points, _, _) in built.items():
        on_joint = np.abs(points @ normals[k][0] - term[0]) <= tolerance
        on_upper = np.abs(points @ normals[k][2] - term[2]) <= tolerance
        on_face = np.abs(points @ normals[k][1] - term[1]) <= tolerance
        # the rear vertices: the joint with the upper face, behind the crest (with the true dip the trace of
        # the joint on the upper face may reach the crest inside the length: that vertex is on the face too)
        rear = on_joint & on_upper & ~on_face
        normal = crack.copy()
        if rear.any() and float(normal @ (points[rear].mean(axis=0) - point)) < 0.0:
            normal = -normal  # the outward normal of the part kept: the rear vertices are cut away
        side = (points - point) @ normal
        # it truncates the block above the joint: it cuts a rear vertex away and leaves every vertex of the
        # slope face on the side kept (with an oblique joint it may cut part of the length only)
        if rear.any() and side[rear].max() > tolerance and side[on_face].max() <= tolerance:
            admitted[k] = (np.vstack([normals[k], normal]), np.append(term, float(normal @ point)))
            continue
        # review R01-34: outside the block it leaves the block whole (RF-1); through its slope face (RF-4) or with that
        # face behind it (RF-3) there is no block, unless the box of the minimum area is ticked: then it counts as an
        # area of 0 and is ignored, as before
        verdict = crack_verdict(points - point, normal, back, on_face, tolerance)
        if verdict == OUTSIDE:
            out[k] = OUTSIDE
        elif tension.use_minimum_area:
            out[k] = None  # no area: under any minimum, the block is computed without the crack
        else:
            out[k] = _NOT_ADMITTED.get(verdict, "planar.crack_not_cutting")
    if admitted:
        keys = list(admitted)
        result = _blocks(np.array([admitted[k][0] for k in keys]), np.array([admitted[k][1] for k in keys]),
                         ROLES + (CRACK,))
        for n, k in enumerate(keys):
            area = float(result.face_area[n, len(ROLES)]) if result.valid[n] else 0.0
            if tension.use_minimum_area and area < tension.minimum_area:
                out[k] = None
            else:
                out[k] = (*admitted[k], angle)
    return out
