# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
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
    """The wedge of a row of the wedge result (its joints and its basal joint) built again (decision 12) as the
    calculation built it: with the limits, the persistence, the tension crack and the scaling of the user (review
    R01-03, RF-1). ``project`` is the model of the row: that of its sample in a probabilistic result
    (:func:`block_polyhedron`)."""

    from ogr_suprablock.core.wedge.analysis import wedge_shape

    slope, joints = project.section("slope"), project.section("joints")
    shape = wedge_shape(project, tuple(wedge["joints"]), wedge.get("basal"), _numbered(slope, joints),
                        slope_geometry(slope))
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
    """The length along the crest the toppling blocks are drawn with: the length of the slope, or its height when the
    slope is per metre (a display choice of the plan; the results stay per metre)."""

    return slope.face.height if slope.face.use_default_length else slope.face.length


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
    without a block, two heights of slope either side and one behind the crest."""

    slope = project.section("slope")
    geometry = slope_geometry(slope)
    if geometry.problems:
        return Polyhedron(np.zeros((0, 3)), (), ())
    frame = section_frame(geometry, slope.origin)
    origin, back, crest = frame
    height = slope.face.height
    half = height
    behind = height
    if not slope.face.use_default_length:
        half = max(half, slope.face.length / 2.0)
    if around is not None and len(around):
        relative = np.asarray(around, dtype=float) - origin
        half = max(half, float(np.abs(relative @ crest).max()) + height / 2.0)
        behind = max(behind, float((relative @ back).max()) + height / 2.0)
    spaces = dict(geometry.half_spaces)
    roles = ["face", "upper_face", "base", "side", "side", "back"]
    normals = [spaces["face"][0], spaces["upper_face"][0], spaces["base"][0], crest, -crest, back]
    ds = [spaces["face"][1], spaces["upper_face"][1], spaces["base"][1], float(crest @ origin + half),
          float(-crest @ origin + half), float(back @ origin + behind)]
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
