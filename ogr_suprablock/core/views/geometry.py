# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The geometry of what the views draw (spec 010, RF-6, RF-7, RF-11, RF-27; decision 12).

The results keep no vertices: the block in view is built again here as the calculation built it (``wedge_shape`` and
``planar_shape`` of specs 004 and 005, with the options the calculation takes: the limits, the persistence of spec 013,
the tension crack and the scaling of spec 015; review R01-03) and ``block`` of OGR-CoreBlock 004; a row of a sample of a
probabilistic result, with the model of its sample (spec 012, ``block_polyhedron``); the blocks of a toppling
joint are the corners of spec 006 extruded along the crest. The slope is drawn as the convex polyhedron of its two
faces and its base cut by a box around the block; the phreatic surface (spec 007) as its polyline extruded along the
crest. Global axes x East, y North, z up, in metres (spec 002).

Each face of a polyhedron is a polygon of the indices of its vertices, anticlockwise seen from outside (as OGR-CoreBlock
015 wants it), with the role of the half-space that made it («joint_1», «face»…).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Mapping

import numpy as np
from ogr_coreblock.geometry import BlockLayout, FaceKind, block

from ogr_suprablock.core.joints.combinations import combinations
from ogr_suprablock.core.messages import Said
from ogr_suprablock.core.slope.geometry import SlopeGeometry
from ogr_suprablock.core.slope.geometry import slope_geometry as _slope_geometry
from ogr_suprablock.core.slope.model import analysis_length

_UP = np.array([0.0, 0.0, 1.0])


@lru_cache(maxsize=16)
def slope_geometry(slope) -> SlopeGeometry:
    """The geometry of spec 002 of a slope, kept for the few slopes last drawn: the views ask for it many times per
    redraw (spec 010, «Rendimiento»). A slope is an immutable value, so it is its own key; nobody changes the result."""

    return _slope_geometry(slope)


#: the numbered joints of the last (slope, joints) drawn; the project is an immutable value, so identity is enough
_NUMBERED: list = []


@dataclass(frozen=True, eq=False)
class Polyhedron:
    """``vertices`` (V, 3); ``faces``: polygons of their indices; ``roles``: the role of each face; ``centroid`` and
    ``volume`` of the solid."""

    vertices: np.ndarray
    faces: tuple
    roles: tuple
    centroid: np.ndarray = field(default_factory=lambda: np.zeros(3))
    volume: float = 0.0
    normals: Mapping[str, np.ndarray] = field(default_factory=dict)

    @property
    def empty(self) -> bool:
        return len(self.vertices) == 0 or not self.faces


def enclosed_volume(vertices: np.ndarray, faces) -> float:
    """The volume of a closed polyhedron by the divergence theorem: V = 1/6 Σ p₀ · (pᵢ × pᵢ₊₁) over the triangles of a
    fan of each face, anticlockwise from outside (Goldman 1991, «Area of planar polygons and volume of polyhedra»)."""

    total = 0.0
    for polygon in faces:
        p0 = vertices[polygon[0]]
        for a, b in zip(polygon[1:-1], polygon[2:]):
            total += float(p0 @ np.cross(vertices[a], vertices[b]))
    return total / 6.0


def _from_result(result, roles: tuple[str, ...], normals: np.ndarray) -> Polyhedron:
    """The first case of a ``BlockResult`` of OGR-CoreBlock 004 with all its convex parts (as ``Block3D.from_result`` of
    OGR-CoreBlock 015), with the role of each face."""

    if not bool(np.asarray(result.volume)[0] > 0.0):
        return Polyhedron(np.zeros((0, 3)), (), ())
    points, faces, face_roles = [], [], []
    offset = 0
    for part_vertices, part_faces in zip(result.vertices[0], result.faces[0]):
        alive = np.isfinite(part_vertices).all(axis=1)
        count = int(np.count_nonzero(alive))
        if count == 0:
            continue
        points.append(part_vertices[:count])
        for half_space, row in enumerate(part_faces):
            polygon = [int(i) for i in row if i >= 0]
            if len(polygon) >= 3:
                faces.append(tuple(i + offset for i in polygon))
                face_roles.append(roles[half_space])
        offset += count
    vertices = np.vstack(points) if points else np.zeros((0, 3))
    unit = normals / np.linalg.norm(normals, axis=1)[:, None]
    return Polyhedron(vertices, tuple(faces), tuple(face_roles), np.asarray(result.centroid[0], dtype=float),
                      float(result.volume[0]), {role: unit[i] for i, role in enumerate(roles)})


def _numbered(slope, joints) -> dict:
    for cached_slope, cached_joints, found in _NUMBERED:
        if cached_slope is slope and cached_joints is joints:
            return found
    found = {n.number: n for n in combinations(slope, joints).numbers}
    _NUMBERED[:] = [(slope, joints, found)] + _NUMBERED[:3]
    return found


def wedge_polyhedron(project, wedge: Mapping) -> Polyhedron:
    """The wedge of a row of the wedge result (its joints, its basal joint and its block code: R03-03) built again (decision 12) as the
    calculation built it: with the limits, the persistence, the tension crack and the scaling of the user (review
    R01-03, RF-1). ``project`` is the model of the row: that of its sample in a probabilistic result
    (:func:`block_polyhedron`)."""

    from ogr_suprablock.core.wedge.analysis import wedge_shape

    slope, joints = project.section("slope"), project.section("joints")
    shape = wedge_shape(project, tuple(wedge["joints"]), wedge.get("basal"), _numbered(slope, joints),
                        slope_geometry(slope), wedge.get("block_codes") or ())
    if isinstance(shape, Said):
        return Polyhedron(np.zeros((0, 3)), (), ())
    result = block(shape.normals[None], shape.ds[None], shape.layout)
    return _from_result(result, shape.roles, np.asarray(shape.normals, dtype=float))


def planar_polyhedron(project, planar: Mapping) -> Polyhedron:
    """The planar block of a row of the planar result (its joint) built again (decision 12) as the calculation built
    it: with the limits, the persistence, the tension crack and the scaling of the user (review R01-03, RF-1)."""

    from ogr_suprablock.core.planar.analysis import planar_shape

    slope, joints = project.section("slope"), project.section("joints")
    shape = planar_shape(project, planar["joint"], _numbered(slope, joints), slope_geometry(slope))
    if isinstance(shape, Said):
        return Polyhedron(np.zeros((0, 3)), (), ())
    result = block(shape.normals[None], shape.ds[None], shape.layout)
    return _from_result(result, shape.roles, np.asarray(shape.normals, dtype=float))


def planar_heights(project, planar: Mapping) -> dict | None:
    """What «percent filled» is a percent of in the planar block of a row (review R02-23, RF-4): the elevation of its
    ``toe`` and its ``height``, and its ``crack``, the elevation of its base and its height, or None without one. The
    elevations are from that of the origin, as those of the water; m. None when the block is not formed."""

    solid = planar_polyhedron(project, planar)
    if solid.empty:
        return None
    z = solid.vertices[:, 2] - project.section("slope").origin[2]
    faces = [z[list(polygon)] for polygon, role in zip(solid.faces, solid.roles) if role == "tension_crack"]
    crack = (float(faces[0].min()), float(np.ptp(faces[0]))) if faces else None
    return {"toe": float(z.min()), "height": float(np.ptp(z)), "crack": crack}


def block_polyhedron(project, analysis: str, row: Mapping, data: Mapping | None = None) -> Polyhedron:
    """The wedge or the planar block of ``row`` of the result ``data`` of ``analysis``: in a probabilistic result, a
    row of a sample built with the model of its sample (spec 012, RF-16; review R01-03, RF-1), else with ``project``."""

    model = sample_of(project, row, data)
    return wedge_polyhedron(model, row) if analysis == "wedge" else planar_polyhedron(model, row)


def sample_of(project, row: Mapping | None, data: Mapping | None):
    """The model ``row`` was computed with: that of its sample when ``data`` is a probabilistic result (spec 012), else
    ``project``."""

    if row is None or data is None or "probabilistic" not in data or "sample" not in row:
        return project
    from ogr_suprablock.core.probabilistic.run import sample_model

    return sample_model(project, data, row["sample"])


def _orient(vertices: np.ndarray, faces: list[tuple[int, ...]]) -> tuple:
    """Each face of a convex solid turned anticlockwise seen from outside."""

    centre = vertices.mean(axis=0)
    out = []
    for polygon in faces:
        p = vertices[list(polygon)]
        normal = np.cross(p[1] - p[0], p[2] - p[0])
        out.append(tuple(polygon) if normal @ (p[0] - centre) >= 0.0 else tuple(reversed(polygon)))
    return tuple(out)


def section_frame(geometry: SlopeGeometry, origin) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(origin, back, crest) of the frame of the section of spec 007: x behind the origin, perpendicular to the crest,
    z from the elevation of the origin, y along the crest."""

    back = np.asarray(geometry.back_vector, dtype=float)
    crest = np.cross(back, _UP)  # horizontal, along the crest
    return np.asarray(origin, dtype=float), back, crest / np.linalg.norm(crest)


def to_global(frame, x: float, z: float, y: float = 0.0) -> np.ndarray:
    origin, back, crest = frame
    return origin + x * back + z * _UP + y * crest


def toppling_width(slope) -> float:
    """The length along the crest the toppling blocks are drawn with: the one they are computed with (review R01-25,
    RF-2; R02-04: the automatic length if so)."""

    return analysis_length(slope)


@dataclass(frozen=True, eq=False)
class TopplingBlock:
    index: int
    mode: str
    polyhedron: Polyhedron
    direction: np.ndarray | None


def toppling_blocks(project, orientation: Mapping) -> list[TopplingBlock]:
    """The blocks of a toppling joint (spec 006) extruded along the crest, each with the direction it moves in when the
    user drags it (RF-7): down its base if it slides, out of the slope horizontally if it topples, none if stable."""

    slope = project.section("slope")
    geometry = slope_geometry(slope)
    frame = section_frame(geometry, slope.origin)
    toe_x = float((np.asarray(geometry.toe) - np.asarray(slope.origin)) @ frame[1])
    toe_z = -slope.face.height
    half = toppling_width(slope) / 2.0
    out = []
    for data in orientation.get("blocks", ()):
        corners = [(toe_x + x, toe_z + z) for x, z in data["corners"]]
        vertices = np.array([to_global(frame, x, z, y) for y in (-half, half) for x, z in corners])
        faces = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        roles = ("side", "side", "base", "rear", "top", "front")
        polyhedron = Polyhedron(vertices, _orient(vertices, faces), roles, vertices.mean(axis=0),
                                enclosed_volume(vertices, _orient(vertices, faces)))
        direction = None
        if data["mode"] == "sliding":
            (fx, fz), (rx, rz) = corners[0], corners[1]
            down = to_global(frame, fx, fz) - to_global(frame, rx, rz)
            direction = down / np.linalg.norm(down)
        elif data["mode"] == "toppling":
            direction = -frame[1]
        out.append(TopplingBlock(int(data["index"]), data["mode"], polyhedron, direction))
    return out


def sliding_vector(row: Mapping) -> np.ndarray | None:
    """The direction a wedge or a planar block slides in (its trend and plunge), straight down if it falls, None if it
    has none (RF-7)."""

    sliding = row.get("sliding") or {}
    trend, plunge = sliding.get("trend"), sliding.get("plunge")
    if trend is not None and plunge is not None:
        t, p = math.radians(trend), math.radians(plunge)
        return np.array([math.sin(t) * math.cos(p), math.cos(t) * math.cos(p), -math.sin(p)])
    if row.get("mode") == "falls":
        return -_UP
    return None


def slope_polyhedron(project, around: np.ndarray | None = None) -> Polyhedron:
    """The rock of the slope as a solid to draw translucent (RF-6): its face, its upper face and its base, cut by
    vertical planes along the crest and behind it, wide enough to hold the points ``around`` (the block) with a margin;
    without a block, two heights of slope either side and one behind the crest. Exact: where a face of a block lies in
    one of its planes, OGR-CoreBlock's view draws the block in front (its spec 015, RF-41; review R01-38)."""

    slope = project.section("slope")
    geometry = slope_geometry(slope)
    if geometry.problems:
        return Polyhedron(np.zeros((0, 3)), (), ())
    frame = section_frame(geometry, slope.origin)
    origin, back, crest = frame
    height = slope.face.height
    half = height
    behind = height
    half = max(half, analysis_length(slope) / 2.0)  # review R01-25, R02-04: as long as the planar block
    if around is not None and len(around):
        relative = np.asarray(around, dtype=float) - origin
        half = max(half, float(np.abs(relative @ crest).max()) + height / 2.0)
        behind = max(behind, float((relative @ back).max()) + height / 2.0)
    spaces = dict(geometry.half_spaces)
    roles = ["face", "upper_face", "base", "side", "side", "back"]
    normals = [spaces["face"][0], spaces["upper_face"][0], spaces["base"][0], crest, -crest, back]
    ds = [spaces["face"][1], spaces["upper_face"][1], spaces["base"][1],
          float(crest @ origin + half), float(-crest @ origin + half), float(back @ origin + behind)]
    normals = np.array(normals, dtype=float)
    kinds = (FaceKind.FREE, FaceKind.FREE, FaceKind.CLIP, FaceKind.CLIP, FaceKind.CLIP, FaceKind.CLIP)
    result = block(normals[None], np.array(ds, dtype=float)[None], BlockLayout(kinds))
    return _from_result(result, tuple(roles), normals)


def phreatic_sheet(project, around: Polyhedron | None = None) -> Polyhedron:
    """The phreatic surface (spec 007) extruded along the crest as a sheet to draw translucent (RF-27), its ends carried
    on horizontally to the sides of the drawn slope; empty without one."""

    slope = project.section("slope")
    points = list(project.section("water").phreatic_surface)
    geometry = slope_geometry(slope)
    if len(points) < 2 or geometry.problems:
        return Polyhedron(np.zeros((0, 3)), (), ())
    frame = section_frame(geometry, slope.origin)
    height = slope.face.height
    toe_x = float((np.asarray(geometry.toe) - np.asarray(slope.origin)) @ frame[1])
    low, high = toe_x - height, 2.0 * height
    half = height
    if around is not None and not around.empty:
        relative = around.vertices - frame[0]
        low = min(low, float((relative @ frame[1]).min()))
        high = max(high, float((relative @ frame[1]).max()))
        half = max(half, float(np.abs(relative @ frame[2]).max()))
    line = list(points)
    if line[0][0] > low:
        line.insert(0, (low, line[0][1]))
    if line[-1][0] < high:
        line.append((high, line[-1][1]))
    vertices = np.array([to_global(frame, x, z, y) for y in (-half, half) for x, z in line])
    n = len(line)
    faces = tuple((i, i + 1, n + i + 1, n + i) for i in range(n - 1))
    return Polyhedron(vertices, faces, ("phreatic_surface",) * len(faces))


def ponded_sheet(project) -> Polyhedron:
    """The level of the ponded water (spec 007) in front of the slope face, where the ground is below it, as a
    horizontal sheet (RF-6); empty without ponded water or with its level under the toe."""

    slope = project.section("slope")
    water = project.section("water")
    geometry = slope_geometry(slope)
    if not water.ponded.apply or geometry.problems:
        return Polyhedron(np.zeros((0, 3)), (), ())
    level = water.ponded.elevation
    height = slope.face.height
    if level <= -height:
        return Polyhedron(np.zeros((0, 3)), (), ())
    frame = section_frame(geometry, slope.origin)
    toe_x = float((np.asarray(geometry.toe) - np.asarray(slope.origin)) @ frame[1])
    # where the face reaches the level (the face goes from the toe up to the origin)
    reach = toe_x * (min(level, 0.0) / -height) if height > 0 else 0.0
    half = height
    corners = [(toe_x - height, -half), (reach, -half), (reach, half), (toe_x - height, half)]
    vertices = np.array([to_global(frame, x, level, y) for x, y in corners])
    return Polyhedron(vertices, ((0, 1, 2, 3),), ("ponded_water",))


# ------------------------------------------------------------ review R01-17: loads, bolts and shotcrete in 3D


@dataclass(frozen=True, eq=False)
class Hit:
    """Where a line ``point + t · direction`` crosses a face of a polyhedron (review R01-17): its parameter ``t``, the
    point, the role of the face, its outward unit normal and whether the line enters the solid there."""

    t: float
    point: np.ndarray
    role: str
    normal: np.ndarray
    entering: bool


def block_size(polyhedron: Polyhedron) -> float:
    """The diagonal of the box of ``polyhedron`` (m): the size the drawings of review R01-17 scale with."""

    return float(np.linalg.norm(polyhedron.vertices.max(axis=0) - polyhedron.vertices.min(axis=0)))


def _face_normal(points: np.ndarray) -> np.ndarray:
    """The outward unit normal of a planar polygon anticlockwise seen from outside: Newell's vector Σ pᵢ × pᵢ₊₁, robust
    with nearly collinear vertices (Sutherland, Sproull and Schumacker 1974, «A characterization of ten hidden-surface
    algorithms»)."""

    normal = np.sum(np.cross(points, np.roll(points, -1, axis=0)), axis=0)
    length = float(np.linalg.norm(normal))
    return normal / length if length > 0.0 else normal


def line_hits(polyhedron: Polyhedron, point, direction) -> list[Hit]:
    """Where the line through ``point`` along ``direction`` crosses the faces of ``polyhedron`` (review R01-17,
    decision 2), sorted by ``t``. Each face is convex (a face of a convex part), so the crossing of its plane is on
    the face when it is on the left of every side, seen from outside; a line in the plane of a face does not cross it.
    Works with the convex parts of a wedge one after the other and with the prisms of the toppling."""

    if polyhedron.empty:
        return []
    point = np.asarray(point, dtype=float)
    direction = np.asarray(direction, dtype=float)
    direction = direction / np.linalg.norm(direction)
    tolerance = 1e-9 * max(block_size(polyhedron), 1e-12)
    out = []
    for polygon, role in zip(polyhedron.faces, polyhedron.roles):
        p = polyhedron.vertices[list(polygon)]
        normal = _face_normal(p)
        across = float(normal @ direction)
        if abs(across) < 1e-12:
            continue
        t = float(normal @ (p[0] - point)) / across
        hit = point + t * direction
        sides = np.roll(p, -1, axis=0) - p
        if np.all(np.einsum("ij,ij->i", np.cross(sides, hit - p), np.broadcast_to(normal, p.shape)) >= -tolerance
                  * np.linalg.norm(sides, axis=1)):
            out.append(Hit(t, hit, role, normal, across < 0.0))
    return sorted(out, key=lambda h: h.t)


def _nearest(hits: list[Hit], entering: bool, free: tuple, tolerance: float) -> Hit | None:
    """The crossing of the kind ``entering`` nearest the point of the line (the smallest |t|); between crossings at the
    same place (an edge), one on a free face."""

    found = [h for h in hits if h.entering == entering]
    if not found:
        return None
    best = min(abs(h.t) for h in found)
    tied = [h for h in found if abs(h.t) - best <= tolerance]
    return next((h for h in tied if h.role in free), tied[0])


def place_arrow(polyhedron: Polyhedron, point, vector, free: tuple) -> tuple[np.ndarray, np.ndarray]:
    """(origin, vector) of the arrow of a force ``vector`` (already scaled to a length) acting at ``point`` on the
    block ``polyhedron``, drawn on its line of action touching the block from outside (review R01-17, RF-4, decision
    3): it ends where the line enters the block if it enters by a face whose role is in ``free``; else it starts
    where the line leaves the block by a free face; else it ends at ``point``. Sliding a force along its line of action
    does not change the equilibrium of a rigid body (the principle of transmissibility: Beer and Johnston, «Vector
    Mechanics for Engineers: Statics», §3.3)."""

    point = np.asarray(point, dtype=float)
    vector = np.asarray(vector, dtype=float)
    length = float(np.linalg.norm(vector))
    if length == 0.0 or polyhedron.empty:
        return point - vector, vector
    hits = line_hits(polyhedron, point, vector)
    tolerance = 1e-9 * block_size(polyhedron)
    entry = _nearest(hits, True, free, tolerance)
    if entry is not None and entry.role in free:
        return entry.point - vector, vector
    leaving = _nearest(hits, False, free, tolerance)
    if leaving is not None and leaving.role in free:
        return leaving.point, vector
    return point - vector, vector


#: the faces of a block one sees from outside (review R01-17, decision 3): of a wedge or a planar block, the slope face
#: and the upper face; of a toppling block, its top and its front
FREE_BLOCK = ("face", "upper_face")
FREE_TOPPLING = ("top", "front")


def _plane_axes(normal: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Two unit vectors in the plane of ``normal``: ``u`` horizontal (along the strike), ``v`` = n × u."""

    u = np.cross(_UP, normal)
    if np.linalg.norm(u) < 1e-9:  # a horizontal plane: any horizontal direction
        u = np.array([1.0, 0.0, 0.0])
    u = u / np.linalg.norm(u)
    return u, np.cross(normal, u)


def plate_side(sizes, heads) -> float:
    """The side of the plates of a group of bolts (review R01-17, RF-2, decision 7): 4 % of the diagonal of the
    smallest block that holds one (``sizes``), and never more than 0.6 of the smallest distance between two heads, so
    that the plates of a dense pattern do not touch («simplify, do not hide»)."""

    side = 0.04 * float(min(sizes))
    heads = np.asarray(heads, dtype=float).reshape(-1, 3)
    if len(heads) > 1:
        gaps = np.linalg.norm(heads[:, None] - heads[None], axis=2)
        gaps[np.diag_indices(len(heads))] = np.inf
        closest = float(gaps.min())
        if closest > 0.0:
            side = min(side, 0.6 * closest)
    return side


def bolt_plate(polyhedron: Polyhedron, head, direction, side: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(anchor, starts, ends) of the plate of a bolt (review R01-17, RF-2, decision 7). The anchor is where the line of
    the bolt, going out from its ``head`` (against ``direction``), leaves the block: the head itself when it is on the
    face, as in a wedge (spec 009); the point of the face in front of it when the head is inside the block, as in the
    toppling (review R01-02 puts it on the plane of the slope face, which the blocks stick out of). The plate is a
    square of ``side`` in the plane of that face, 0.3 % of the block in front of it, drawn as its four sides and three
    lines across (seven segments); without such a face, at the head and square to the bolt."""

    head = np.asarray(head, dtype=float)
    out = -np.asarray(direction, dtype=float)
    out = out / np.linalg.norm(out)
    anchor, normal = head, out
    if not polyhedron.empty:
        tolerance = 1e-9 * block_size(polyhedron)
        leaving = [h for h in line_hits(polyhedron, head, out) if not h.entering and h.t >= -tolerance]
        if leaving:
            anchor, normal = leaving[0].point, leaving[0].normal
    size = block_size(polyhedron) if not polyhedron.empty else side / 0.04
    centre = anchor + normal * 0.003 * size
    u, v = _plane_axes(normal)
    h = side / 2.0
    corners = [centre + a * h * u + b * h * v for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    starts = corners + [centre - h * u + f * h * v for f in (-0.5, 0.0, 0.5)]
    ends = corners[1:] + corners[:1] + [centre + h * u + f * h * v for f in (-0.5, 0.0, 0.5)]
    return anchor, np.array(starts), np.array(ends)


def hatch(polyhedron: Polyhedron, role: str, spacing: float) -> tuple[np.ndarray, np.ndarray]:
    """(starts, ends) of the hatch of the faces of ``polyhedron`` with ``role`` (review R01-17, RF-3, decision 8): lines
    at 45° to the strike of the face, ``spacing`` apart, cut by the face, and its outline, 0.3 % of the block in front
    of it (not in the plane the translucent slope shares with the block)."""

    starts, ends = [], []
    if polyhedron.empty or spacing <= 0.0:
        return np.zeros((0, 3)), np.zeros((0, 3))
    ahead = 0.003 * block_size(polyhedron)
    for polygon, found in zip(polyhedron.faces, polyhedron.roles):
        if found != role:
            continue
        p = polyhedron.vertices[list(polygon)]
        normal = _face_normal(p)
        p = p + normal * ahead
        u, v = _plane_axes(normal)
        along, across = (u + v) / math.sqrt(2.0), (u - v) / math.sqrt(2.0)
        starts += list(p)
        ends += list(np.roll(p, -1, axis=0))
        level = (p - p[0]) @ across
        low, high = float(level.min()), float(level.max())
        for c in np.arange(low + spacing / 2.0, high, spacing):
            cuts = []
            for k in range(len(p)):
                a, b = level[k], level[(k + 1) % len(p)]
                if (a - c) * (b - c) < 0.0:
                    cuts.append(p[k] + (c - a) / (b - a) * (p[(k + 1) % len(p)] - p[k]))
            if len(cuts) >= 2:
                cuts.sort(key=lambda q: float(q @ along))
                starts.append(cuts[0])
                ends.append(cuts[-1])
    return np.array(starts).reshape(-1, 3), np.array(ends).reshape(-1, 3)


#: the points along an arrow that must be out of every block for it to be seen whole (review R01-17)
_SAMPLES = (0.02, 0.1, 0.25, 0.5, 0.75, 0.9, 0.98)


def _inside_convex(polyhedron: Polyhedron, point) -> bool:
    """Strictly inside a convex polyhedron (a toppling block): behind the plane of every face."""

    tolerance = 1e-9 * block_size(polyhedron)
    for polygon in polyhedron.faces:
        p = polyhedron.vertices[list(polygon)]
        if float(_face_normal(p) @ (np.asarray(point, dtype=float) - p[0])) >= -tolerance:
            return False
    return True


def _toppling_frame(project):
    slope = project.section("slope")
    geometry = slope_geometry(slope)
    frame = section_frame(geometry, slope.origin)
    toe_x = float((np.asarray(geometry.toe) - np.asarray(slope.origin)) @ frame[1])
    return slope, geometry, frame, toe_x, -slope.face.height


def toppling_arrows(project, orientation: Mapping, blocks: list[TopplingBlock]) -> list[tuple[int, np.ndarray,
                                                                                               np.ndarray]]:
    """The loads of each block of a toppling joint (spec 008: the pressure, the point loads and the seismic force,
    ``load_forces``) as arrows in 3D (review R01-17, RF-1, decision 4): (index of the block in ``blocks``, origins,
    vectors), in the section half way along the crest, each on its line of action touching its block from outside
    (:func:`place_arrow`), the largest 0.12 of the height of the blocks long and no longer than 0.8 of their spacing
    (so that it does not reach across the next block). An arrow that would be buried in a
    block that way (the seismic force through the centre of gravity leaves by the front face where the block below
    rests on it) goes on the middle of the top of its block (the blocks lean: the vertical of the centre of gravity may
    miss the top), ending there if it points into the block and starting there if not, as the program of reference
    draws them all; near the crest, where the top of the block in front may stand higher (a sawtooth), it is lifted
    in steps of 2.5 % of the spacing until it clears every block. The forces of the water are not drawn
    (decision 5)."""

    _slope, _geometry, frame, toe_x, toe_z = _toppling_frame(project)
    found = []
    for k, data in enumerate(orientation.get("blocks", ())):
        for item in data.get("load_forces", ()):
            fx, fz = (float(c) for c in item["force"])
            if math.hypot(fx, fz) > 0.0:
                found.append((k, item))
    if not found or not blocks:
        return []
    heights = np.vstack([b.polyhedron.vertices for b in blocks])[:, 2]
    largest = max(math.hypot(*(float(c) for c in item["force"])) for _, item in found)
    longest = 0.12 * float(heights.max() - heights.min())
    spacing = float(orientation.get("spacing") or 0.0)
    if spacing > 0.0:
        longest = min(longest, 0.8 * spacing)
    scale = longest / largest
    out: dict[int, tuple[list, list]] = {}
    for k, item in found:
        px, pz = (float(c) for c in item["point"])
        point = to_global(frame, toe_x + px, toe_z + pz)
        fx, fz = (float(c) for c in item["force"])
        vector = (fx * frame[1] + fz * _UP) * scale
        own = blocks[k].polyhedron
        origin, vector = place_arrow(own, point, vector, FREE_TOPPLING)
        if any(_inside_convex(b.polyhedron, origin + f * vector) for b in blocks for f in _SAMPLES):
            top = [own.vertices[list(f)] for f, role in zip(own.faces, own.roles) if role == "top"]
            if top:
                middle, normal = top[0].mean(axis=0), _face_normal(top[0])
                origin = middle - vector if float(vector @ normal) < 0.0 else middle
                step = 0.025 * (spacing if spacing > 0.0 else block_size(own))
                for _ in range(80):
                    if not any(_inside_convex(b.polyhedron, origin + f * vector) for b in blocks for f in _SAMPLES):
                        break
                    origin = origin + step * _UP
        origins, vectors = out.setdefault(k, ([], []))
        origins.append(origin)
        vectors.append(vector)
    return [(k, np.array(o), np.array(v)) for k, (o, v) in sorted(out.items())]


@dataclass(frozen=True, eq=False)
class TopplingBolt:
    """A bolt of a toppling block drawn in 3D (review R01-17, RF-1, RF-2): the index of its block, where it is drawn
    from (the anchor of its plate), its end, the sides of its plate, its direction, its property, its length (R02-11:
    its head is its length before its end, whatever it is drawn from) and the pattern or spot bolt it is of
    (``pattern:1``, R02-17)."""

    block: int
    start: np.ndarray
    end: np.ndarray
    plate_starts: np.ndarray
    plate_ends: np.ndarray
    direction: np.ndarray
    property: str
    length: float
    source: str = ""


def toppling_bolts(project, orientation: Mapping, blocks: list[TopplingBlock]) -> list[TopplingBolt]:
    """The bolts of a toppling joint in 3D (review R01-17, RF-1, RF-2, decision 6): one for each force of a bolt at its
    head (spec 009; the force at the other end of a couple is the same bolt), in the section half way along the
    crest, from its head along the direction of its pattern or spot bolt as long as it (as the section draws it, review
    R01-16), with its plate where its line leaves the block (:func:`bolt_plate`). The plate is sought from the point
    of the force: a spot bolt whose head is outside the block that takes it is drawn from where it enters that block
    (R02-01, RF-3); a result without the head (before R02-01) has it as the point."""

    from ogr_suprablock.core.support.layout import sources

    _slope, geometry, frame, toe_x, toe_z = _toppling_frame(project)
    found = {s.name: s for s in sources(project.section("support"), geometry)}
    bolts = []
    for k, data in enumerate(orientation.get("blocks", ())):
        if k >= len(blocks):
            break
        for item in data.get("bolt_forces", ()):
            source = found.get(item.get("source"))
            if source is None or item.get("end") != "head":
                continue
            px, pz = (float(c) for c in item["point"])
            hx, hz = (float(c) for c in item.get("head", item["point"]))
            point = to_global(frame, toe_x + px, toe_z + pz)
            head = to_global(frame, toe_x + hx, toe_z + hz)
            direction = np.asarray(source.direction, dtype=float)
            bolts.append((k, point, direction, head + direction * float(source.length), source))
    if not bolts:
        return []
    side = plate_side([block_size(blocks[k].polyhedron) for k, *_ in bolts], [b[1] for b in bolts])
    out = []
    for k, head, direction, end, source in bolts:
        anchor, starts, ends = bolt_plate(blocks[k].polyhedron, head, direction, side)
        out.append(TopplingBolt(k, anchor, end, starts, ends, direction, source.property, float(source.length),
                                source.name))
    return out


# ------------------------------------------------------------ R02-11: the force diagrams of the bolts


#: the most lines that hatch the force diagrams of a view: with thousands of bolts each takes fewer (at least four)
_HATCHES = 20_000


def diagram_height(sizes, heads) -> float:
    """The height of the largest force of the diagrams of a group of bolts (R02-11, RF-1), m: 8 % of the diagonal of
    the smallest of ``sizes``, twice the side of a plate (:func:`plate_side`); in a dense pattern, 0.8 of the smallest
    distance between two heads, so that a diagram does not reach the bolt above."""

    return min(0.08 * float(min(sizes)), 0.8 / 0.6 * plate_side([np.inf], heads))


def band_normal(direction) -> np.ndarray:
    """Where the diagram of a bolt stands (R02-11, RF-1): the unit vector square to it in its vertical plane, up; to
    one side of a vertical bolt."""

    b = np.asarray(direction, dtype=float)
    normal = _UP - float(b @ _UP) * b
    size = float(np.linalg.norm(normal))
    if size > 1e-6:
        return normal / size
    side = np.cross(b, np.array([0.0, 1.0, 0.0]))
    return side / float(np.linalg.norm(side))


def diagram_lines(pieces, end, direction, length: float, scale: float, bolts: int = 1) -> list:
    """The lines of the force diagram of a bolt (R02-11, RF-1), as (starts, ends, failure mode) of each stretch of
    ``pieces`` (:mod:`~ogr_suprablock.core.support.diagram`): the force along it, ``scale`` m per kN from the bolt, its
    two sides and a hatch square to the bolt. ``bolts``: how many share the most lines of a view."""

    direction = np.asarray(direction, dtype=float)
    head = np.asarray(end, dtype=float) - direction * length
    normal = band_normal(direction)
    count = int(np.clip(_HATCHES // max(bolts, 1), 4, 40))
    hatch = (np.arange(count) + 0.5) * length / count
    out = []
    for piece in pieces:
        x, force = np.array(piece.points).T
        base = head + x[:, None] * direction
        top = base + (scale * force)[:, None] * normal
        inner = hatch[(hatch > piece.start) & (hatch < piece.end)]
        foot = head + inner[:, None] * direction
        tip = foot + (scale * np.interp(inner, x, force))[:, None] * normal
        starts = np.vstack([top[:-1], base[[0, -1]], foot])
        ends = np.vstack([top[1:], top[[0, -1]], tip])
        out.append((starts, ends, piece.failure))
    return out
