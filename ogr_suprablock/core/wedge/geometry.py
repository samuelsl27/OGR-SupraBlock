# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The tetrahedral wedge of a pair of joints on the slope (spec 004, RF-2 to RF-4, RF-8; plan,
«La cuña máxima», «Límites por homotecia», «La grieta»).

**The maximum wedge** (Hoek and Bray 1981, appendix 2, «comprehensive solution»; as the theory and
the tutorial of wedge size of the reference program build it): joint 1, joint 2 and the slope face go
through one point P of the face, the lowest vertex of the wedge; the crest is met by the trace of
joint 1 on the face at the point C₁, H above P (the slope height, measured from the point of joint 1 on
the crest when the crest is not horizontal); the upper face goes through the crest. Of the four blocks
the two joints make (their half-space codes, Goodman and Shi 1985), the wedge is the one that is
bounded and not empty (four planes in general position bound one cell only), and it must be finite and
removable towards the free faces (``removability`` of OGR-CoreBlock 004).

**The limits** (RF-2): a given bench width B limits the horizontal distance, perpendicular to the
crest, from the crest to the rearmost vertex; a given length L limits the extent of the whole wedge
along the crest. A wedge that passes a limit is scaled about C₁ by the smallest ratio limit / measure
(a homothety: «all linear wedge dimensions are scaled by the same factor», the wedge-size tutorial of
the reference program; ``scale_block`` of OGR-CoreBlock 013 gives the same factor with the formula of
the homothety); one that is already smaller is left as it is. With a tension crack the bench width
measures the wedge the crack has cut, and the homothety moves the crack with it (review R02-29, RF-1, RF-2: it gives the
volumes of the program of reference; limiting the wedge before the cut made it smaller than the bench asks, on the
unsafe side). The length is applied before the crack: the cut does not make the wedge shorter along the crest.

**The tension crack** (RF-8): a plane without strength through the point at its distance from C₁ along
the trace of joint 1 on the upper face, going back. It is admitted when it leaves the rear vertex
(joint 1, joint 2 and the upper face) beyond it and the other three on the side of the face; a crack of
less area than the minimum (with that box ticked) is ignored. It cuts the wedge after the length and before
the bench width (review R02-29; until then, after both). A crack
that is not admitted (review R01-34, :func:`~ogr_suprablock.core.slope.crack.crack_verdict`): one that does
not go through the wedge (behind it, beside it or in the air) leaves the wedge whole, which says so (RF-1,
RF-2; also when the length leaves the wedge shorter than the crack, as ORWA computes it; a crack farther than the bench
width does cut it, and the wedge is reduced with it: decision of 2026-12-25 of R02-29); through the slope face (RF-4),
or with the slope face behind it (RF-3), there is no block.

**The persistence** (spec 013, RF-4, RF-5; its decision 8): with a :class:`JointLimit`, small spacing reduces the
wedge already limited about the point of the crest until the length of each joint fits the one given (persistence or
trace length: both are linear in the ratio, so the reduction min(1, P₁/J₁, P₂/J₂) is exact); large spacing builds the
wedge from the point where the joints meet at the sampled position of the height (the maximum wedge reduced about the
point of the crest by that fraction), which is not formed when it passes the bench width or the length («it exceeds the
geometry») or a joint is longer than the one given.

The wedge is finally moved along the crest so that its trace on the crest (the segment between the traces
of its joints) is centred on the origin of the slope; without a trace on the crest, its extent along the
crest. Where it is matters for the bolts of a pattern (spec 009, decision 3: so the reference counts them
in tutorial 4); no other number depends on it.

Units: lengths and coordinates in m; normals without unit.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np
from ogr_coreblock.geometry import BlockLayout, FaceKind, block, removability
from ogr_coreblock.orientation import plane_normal

from ogr_suprablock.core.bench.persistence import LARGE, SMALL, JointLimit, persistence, trace_length, face_points
from ogr_suprablock.core.messages import Said, say
from ogr_suprablock.core.slope.crack import CUTS_FACE, NO_FRONT, OUTSIDE, crack_verdict
from ogr_suprablock.core.slope.geometry import SlopeGeometry
from ogr_suprablock.core.slope.model import Slope

#: the roles of the half-spaces of a wedge, in their order
JOINT_1, JOINT_2, BASAL, FACE, UPPER, CRACK = "joint_1", "joint_2", "basal", "face", "upper_face", "tension_crack"
KINDS = {JOINT_1: FaceKind.JOINT, JOINT_2: FaceKind.JOINT, BASAL: FaceKind.JOINT, FACE: FaceKind.FREE,
         UPPER: FaceKind.FREE, CRACK: FaceKind.CLIP}
#: a direction shorter than this has none (a joint parallel to a face, a trace parallel to the crest)
_TINY = 1e-9
#: points within this many metres of a plane are on it
_ON = 1e-9
#: why a crack that is not admitted leaves no wedge (review R01-34, RF-4, RF-3)
_NOT_ADMITTED = {CUTS_FACE: "wedge.crack_cuts_face", NO_FRONT: "wedge.crack_no_front"}


@dataclass(frozen=True)
class WedgeShape:
    """A wedge before its measures: the half-spaces nᵢ · x ≤ dᵢ (outward normals) with their ``roles``,
    the half-space code of its joints (joint 1 first, 0 above and 1 below, OGR-CoreBlock 004), the
    ``scale`` the limits gave and the limit that ``governs`` it (``"bench_width"``, ``"length"``,
    ``"height"`` or ``""``), its ``height`` (m, the vertical distance from its lowest joint vertex to
    the crest at the joint it is measured on), whether the tension crack cuts it (``crack``), its crack
    point and the slope height it was made with (the basal wedge says it here)."""

    normals: np.ndarray
    ds: np.ndarray
    roles: tuple[str, ...]
    code: int
    scale: float
    governs: str
    height: float
    crack: bool = False
    socket: bool = False
    #: the factor the limits of the user gave (spec 015, RF-10) and the key of the parameter that governs it ("" when
    #: it is not scaled)
    scaling: float = 1.0
    scaling_by: str = ""
    #: the tension crack does not go through the wedge, which is the one without it (review R01-34, RF-1, RF-2)
    crack_outside: bool = False
    #: the codes of the two joints and a basal joint that give this wedge (R03-03, RF-4); none without a basal joint
    codes: tuple[int, ...] = ()

    @property
    def layout(self) -> BlockLayout:
        return BlockLayout(tuple(KINDS[r] for r in self.roles))

    def index(self, role: str) -> int:
        return self.roles.index(role) if role in self.roles else -1


def scaled_wedges(shapes: list[WedgeShape], limits, unit_weight: float, slope: Slope,
                  geometry: SlopeGeometry) -> list[WedgeShape]:
    """The wedges scaled to the ``limits`` of the user (spec 015, RF-10 to RF-12; key of the parameter → value), each
    about its highest vertex on the crest (on the slope face for a socket wedge), every half-space but the slope face
    and the upper face moving (the tension crack too: decision 7), and centred on the origin along the crest again
    (spec 009, decision 3). A batch of OGR-CoreBlock 013 per kind of wedge; without limits, the shapes as they are."""

    from ogr_suprablock.core.scale.geometry import scale_batch, vertices, wedge_centre

    if not limits or not shapes:
        return list(shapes)
    face = np.asarray(geometry.face_normal, dtype=float)
    upper = np.asarray(geometry.upper_normal, dtype=float)
    crest = np.asarray(geometry.crest, dtype=float)
    origin = np.asarray(slope.origin, dtype=float)
    out = list(shapes)
    groups: dict[tuple[str, ...], list[int]] = {}
    for index, shape in enumerate(shapes):
        groups.setdefault(shape.roles, []).append(index)
    for roles, indices in groups.items():
        layout = shapes[indices[0]].layout
        normals = np.array([shapes[i].normals for i in indices])
        ds = np.array([shapes[i].ds for i in indices])
        f, u = roles.index(FACE), roles.index(UPPER)
        points = vertices(normals, ds, layout)
        centres = np.array([wedge_centre(p, n, d, f, u) for p, n, d in zip(points, normals, ds)])
        moves = np.array([role not in (FACE, UPPER) for role in roles])
        factors, keys, scaled = scale_batch(normals, ds, roles, layout, centres, moves, limits, unit_weight)
        moved = vertices(normals, scaled, layout)
        for k, i in enumerate(indices):
            shape = shapes[i]
            if factors[k] >= 1.0:
                continue
            terms = scaled[k] + shape.normals @ centring(moved[k], origin, face, upper, crest, origin)
            out[i] = replace(shape, ds=terms, height=shape.height * float(factors[k]), scaling=float(factors[k]),
                             scaling_by=keys[k])
    return out


def upward(dip: float, dip_direction: float) -> np.ndarray:
    """The upward unit normal of a plane (OGR-CoreBlock 002)."""

    return plane_normal(float(dip), float(dip_direction)).vector[0]


def _unit(v: np.ndarray) -> np.ndarray:
    return v / np.linalg.norm(v)


def _towards_crest(face: np.ndarray, joint: np.ndarray) -> np.ndarray | None:
    """The trace of ``joint`` on the slope face, upwards; None when it is horizontal-free (parallel to
    the face) or does not climb (parallel to a horizontal crest)."""

    trace = np.cross(face, joint)
    size = np.linalg.norm(trace)
    if size <= _TINY:
        return None
    trace = trace / size
    if trace[2] < 0.0:
        trace = -trace
    return None if trace[2] <= _TINY else trace


def _blocks(normals: np.ndarray, ds: np.ndarray, roles: tuple[str, ...]):
    return block(normals, ds, BlockLayout(tuple(KINDS[r] for r in roles)))


def _vertices(result, row: int) -> np.ndarray:
    points = result.vertices[row].reshape(-1, 3)
    return points[np.isfinite(points).all(axis=1)]


_SIGNS = ((-1.0, -1.0), (-1.0, 1.0), (1.0, -1.0), (1.0, 1.0))


def tetrahedral(slope: Slope, geometry: SlopeGeometry, first: int, second: int, n1: np.ndarray,
                n2: np.ndarray, limit: JointLimit | None = None) -> WedgeShape | Said:
    """The wedge of joints ``first`` and ``second`` (their numbers, spec 003) with upward unit normals
    ``n1`` and ``n2``, or why they form none (RF-4); with the persistence ``limit`` of spec 013."""

    return tetrahedra(slope, geometry, [(first, second, n1, n2)], limit)[0]


def tetrahedra(slope: Slope, geometry: SlopeGeometry, pairs, limit: JointLimit | None = None) -> list[WedgeShape | Said]:
    """:func:`tetrahedral` of many pairs ``(first, second, n1, n2)``: the four codes of every pair in one
    batch of OGR-CoreBlock 004 (plan, «Medidas y equilibrio en lote»)."""

    face = np.asarray(geometry.face_normal, dtype=float)
    upper = np.asarray(geometry.upper_normal, dtype=float)
    roles = (JOINT_1, JOINT_2, FACE, UPPER)
    out: list = [None] * len(pairs)
    tops, rows = {}, []
    normals, ds = [], []
    for index, (first, second, n1, n2) in enumerate(pairs):
        # where the height is measured: joint 1's trace on the crest, joint 2's if joint 1's never climbs
        measured = _towards_crest(face, n1)
        if measured is None:
            measured = _towards_crest(face, n2)
        if measured is None:
            out[index] = say("wedge.no_height", first=first, second=second)
            continue
        top = measured * slope.face.height / measured[2]  # the point of the crest, with P at the origin
        tops[index] = top
        rows.append(index)
        normals += [[s1 * n1, s2 * n2, face, upper] for s1, s2 in _SIGNS]
        ds += [[0.0, 0.0, 0.0, float(upper @ top)]] * 4
    if not rows:
        return out
    found = _blocks(np.array(normals), np.array(ds), roles)
    volume = np.where(found.valid, found.volume, 0.0).reshape(-1, 4)
    chosen = {}
    for k, index in enumerate(rows):
        first, second = pairs[index][:2]
        if not (volume[k] > 0.0).any():
            out[index] = say("wedge.no_daylight", first=first, second=second)
        else:
            chosen[index] = (k, int(np.argmax(volume[k])))  # four planes bound one cell only
    if chosen:
        kept = removability(np.array([[pairs[i][2], pairs[i][3]] for i in chosen]),
                            np.array([code for _, code in chosen.values()]), np.array([face, upper]))
        for (index, (k, code)), valid, removable in zip(chosen.items(), kept.valid, kept.removable):
            first, second, n1, _ = pairs[index]
            if not (valid and removable):
                out[index] = say("wedge.not_removable", first=first, second=second)
                continue
            out[index] = _limited(slope, geometry, first, second, n1, tops[index], code,
                                  np.array(normals[4 * k + code]), _vertices(found, 4 * k + code), limit)
    return out


def _limited(slope, geometry, first, second, n1, top, code, normals, points, limit=None) -> WedgeShape | Said:
    """The maximum wedge limited by the length and the bench width (RF-2b), reduced or placed by the persistence
    (spec 013), cut by the crack (RF-8; before the bench width, review R02-29) and centred on the origin along the
    crest."""

    face = np.asarray(geometry.face_normal, dtype=float)
    upper = np.asarray(geometry.upper_normal, dtype=float)
    crest = np.asarray(geometry.crest, dtype=float)
    back = np.asarray(geometry.back_vector, dtype=float)
    roles = (JOINT_1, JOINT_2, FACE, UPPER)

    # the limits (RF-2b): a homothety about the point of the crest
    scale, governs = 1.0, ""
    rear = float(np.max((points - top) @ back))
    along = points @ crest
    extent = float(along.max() - along.min())
    bench = math.inf if slope.upper_face.use_default_bench_width else slope.upper_face.bench_width
    if rear > bench:
        scale, governs = bench / rear, "bench_width"
    by_length = 1.0
    if not slope.face.use_default_length and extent > slope.face.length:
        by_length = slope.face.length / extent
        if by_length < scale:
            scale, governs = by_length, "length"
    if limit is not None:  # spec 013, RF-4, RF-5
        placed = _persistence(limit, normals, points, top, upper, scale, governs)
        if isinstance(placed, str):
            return say(placed, first=first, second=second)
        scale, governs = placed
    wedge_normals, wedge_ds, whole = normals, *_scaled(normals, points, top, scale)

    crack = outside = False
    tension = slope.tension_crack
    if tension.exists:
        cut = _crack(wedge_normals, wedge_ds, whole, top, back, upper, n1, tension)
        if governs == "bench_width":
            # review R02-29, RF-1: the crack cuts the wedge the bench width has not limited yet, and the bench width
            # limits what is left, also with a crack farther than the bench width (RF-3)
            ds, larger = _scaled(normals, points, top, by_length)
            first_cut = _crack(normals, ds, larger, top, back, upper, n1, tension)
            if isinstance(first_cut, tuple):
                cut_normals, cut_ds, held = first_cut
                rear = float(np.max((held - top) @ back))
                ratio = 1.0
                scale, governs = by_length, "length" if by_length < 1.0 else ""
                if rear > bench:  # RF-2: reduced with its crack, about the point of the crest
                    ratio = bench / rear
                    scale, governs = by_length * ratio, "bench_width"
                at_top = cut_normals @ top
                cut = cut_normals, at_top + ratio * (cut_ds - at_top), held
                whole = top + scale * (points - top)
        if isinstance(cut, str) and cut == OUTSIDE:
            outside = True  # review R01-34, RF-1: the wedge without crack
        elif isinstance(cut, str):
            return say(cut, first=first, second=second)
        elif cut is not None:
            wedge_normals, wedge_ds, _ = cut
            roles = roles + (CRACK,)
            crack = True
    points = whole

    # centred on the origin of the slope along the crest (spec 009, decision 3)
    shift = centring(points, top, face, upper, crest, np.asarray(slope.origin, dtype=float))
    wedge_ds = wedge_ds + wedge_normals @ shift
    return WedgeShape(wedge_normals, wedge_ds, roles, code, scale, governs, scale * slope.face.height, crack,
                      crack_outside=outside)


def _scaled(normals: np.ndarray, points: np.ndarray, top: np.ndarray, scale: float) -> tuple[np.ndarray, np.ndarray]:
    """The terms of the half-spaces ``normals`` and the vertices of the maximum wedge scaled about ``top``."""

    ds = normals @ ((1.0 - scale) * top)  # P, the origin, scaled about the point of the crest
    ds[2], ds[3] = float(normals[2] @ top), float(normals[3] @ top)
    return ds, top + scale * (points - top)


def joint_lengths(limit: JointLimit, normals: np.ndarray, points: np.ndarray, top: np.ndarray,
                  upper: np.ndarray) -> tuple[float, float]:
    """The lengths of joint 1 and joint 2 of the maximum wedge of vertices ``points`` (its joints and its face through
    the origin, its upper face through ``top``): the persistence of each face, or its longest trace on the slope face
    and the upper face (spec 013, RF-2)."""

    size = max(float(np.ptp(points, axis=0).max()), 1.0)
    tolerance = 1e-9 * size
    face, upper_d = normals[2], float(upper @ top)
    out = []
    for slot in (0, 1):
        if limit.by_persistence():
            out.append(persistence(face_points(points, normals[slot], 0.0, tolerance)))
        else:
            out.append(trace_length(points, normals[slot], 0.0, ((face, 0.0), (upper, upper_d)), tolerance))
    return out[0], out[1]


def _persistence(limit: JointLimit, normals, points, top, upper, scale: float, governs: str):
    """The ratio and the limit that governs it with the persistence (spec 013, RF-4, RF-5), or the code of why the
    wedge is not formed. ``scale`` is the ratio the bench width and the length gave."""

    lengths = joint_lengths(limit, normals, points, top, upper)
    if limit.spacing == SMALL:
        for given, length in zip(limit.joints, lengths):
            if given is not None and length * scale > given:
                scale, governs = given / length, "persistence"
        return scale, governs
    position = float(limit.position)
    if not position > 0.0 or position > scale * (1.0 + 1e-12):
        return "bench.exceeds"  # the wedge from that point passes the bench width or the length
    for given, length in zip(limit.joints, lengths):
        if given is not None and length * position > given * (1.0 + 1e-12):
            return "bench.short"
    return position, "position"


def centring(points: np.ndarray, top: np.ndarray, face: np.ndarray, upper: np.ndarray, crest: np.ndarray,
             origin: np.ndarray) -> np.ndarray:
    """The translation that puts a wedge with vertices ``points`` (k, 3), whose crest goes through ``top``, on the
    crest of the slope with its trace on the crest centred on ``origin`` (the vertices on both faces); without two
    such vertices, its extent along the crest (spec 009, decision 3)."""

    size = max(float(np.ptp(points, axis=0).max()), 1.0)
    on_crest = (np.abs((points - top) @ face) <= 1e-9 * size) & (np.abs((points - top) @ upper) <= 1e-9 * size)
    along = points[on_crest] @ crest if on_crest.sum() >= 2 else points @ crest
    if np.ptp(along) <= 1e-9 * size:
        along = points @ crest
    shift = origin - top  # the crest of the wedge on that of the slope
    return shift - crest * (0.5 * (along.max() + along.min()) + shift @ crest - origin @ crest)


def _crack(normals, ds, points, top, back, upper, n1, tension):
    """The half-spaces of the wedge cut by the tension crack and its vertices; None when it is ignored (an area under the
    minimum); :data:`~ogr_suprablock.core.slope.crack.OUTSIDE` when it does not reach the wedge, which is then the one
    without crack (review R01-34, RF-1); or why there is no block (RF-8; R01-34, RF-3, RF-4)."""

    trace = np.cross(upper, n1)
    size = np.linalg.norm(trace)
    if size <= _TINY:
        return "wedge.crack_not_cutting"
    trace = trace / size
    if trace @ back < 0.0:
        trace = -trace
    point = top + tension.distance * trace
    normal = upward(tension.dip, tension.dip_direction)
    rear = points[np.argmax((points - top) @ back)]
    if normal @ (rear - point) < 0.0:
        normal = -normal  # the outward normal of the part kept: the rear vertex is cut away
    side = (points - point) @ normal
    is_rear = np.isclose((points - top) @ back, (rear - top) @ back)
    admitted = bool(side[is_rear].min() > _ON and side[~is_rear].max() <= _ON)
    if not admitted:
        # review R01-34: outside the wedge it leaves the wedge whole (RF-1); through its slope face (RF-4) or with that
        # face behind it (RF-3) there is no block, unless the box of the minimum area is ticked: then it counts as an
        # area of 0 and is ignored, as before
        on = _ON * max(float(np.ptp(points, axis=0).max()), 1.0)  # relative: a vertex on the crack, to rounding
        verdict = crack_verdict(points - point, normal, back, ~is_rear, on)
        if verdict == OUTSIDE:
            return OUTSIDE
        if tension.use_minimum_area:
            return None
        return _NOT_ADMITTED.get(verdict, "wedge.crack_not_cutting")
    cut_normals = np.vstack([normals, normal])
    cut_ds = np.append(ds, float(normal @ point))
    result = _blocks(cut_normals, cut_ds, (JOINT_1, JOINT_2, FACE, UPPER, CRACK))
    area = float(result.face_area[0, 4]) if result.valid[0] else 0.0
    if tension.use_minimum_area and area < tension.minimum_area:
        return None
    return cut_normals, cut_ds, _vertices(result, 0)
