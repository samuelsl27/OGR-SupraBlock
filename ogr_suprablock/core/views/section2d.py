# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The 2D section of the block in view (spec 010, RF-4, RF-5, RF-27; decision 5).

The section is the vertical plane in the direction the slope faces, in the frame of the phreatic surface of spec 007:
x the horizontal distance behind the origin of the slope (the mid-point of the crest), z the elevation from that of
the origin. A wedge or a planar block is **projected** on it (the outline of its vertices: the convex hull, Andrew
1979), as the 2D view of the program of reference does (decision 5); the toppling blocks are already in it (spec 006,
their corners from the toe). The section gives the profile of the slope, the outlines, the dimensions, the forces in
kN with their point (the window scales them), the thrust line of the toppling and the phreatic surface with its
horizontal prolongation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Mapping

import numpy as np

from ogr_suprablock.core.views.geometry import (
    slope_geometry,
    Polyhedron,
    planar_polyhedron,
    section_frame,
    sliding_vector,
    wedge_polyhedron,
)

Point = tuple[float, float]


@dataclass(frozen=True)
class Dimension:
    """A dimension: ``kind`` «length» (from ``start`` to ``end``, its line moved ``offset`` m to its left) or «angle»
    (at ``start``, from the direction ``from_angle`` to ``to_angle``, degrees anticlockwise from +x); ``title`` is
    English (a key of ``tr()``); ``quantity`` that of OGR-CoreBlock 012."""

    kind: str
    title: str
    value: float
    quantity: str
    start: Point
    end: Point = (0.0, 0.0)
    offset: float = 0.0
    from_angle: float = 0.0
    to_angle: float = 0.0


@dataclass(frozen=True)
class Force:
    """A force on the section: ``kind`` (weight, water, seismic, external, support, driving, normal), its point and its
    components (kN, x and z)."""

    kind: str
    point: Point
    vector: Point


@dataclass(frozen=True)
class Section:
    profile: tuple[Point, ...]
    rock: tuple[Point, ...]
    blocks: tuple[tuple[str, tuple[Point, ...]], ...]  # (mode or "block", outline)
    dimensions: tuple[Dimension, ...]
    forces: tuple[Force, ...]
    thrust_line: tuple[Point, ...] = ()
    phreatic: tuple[Point, ...] = ()
    phreatic_extension: tuple[tuple[Point, Point], ...] = ()
    ponded: tuple[float, float, float] | None = None  # (level, from x, to x)
    extent: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0)  # x min, z min, x max, z max
    toe: Point = (0.0, 0.0)
    labels: tuple = field(default=())


def hull(points) -> list[Point]:
    """The convex hull of 2D points, anticlockwise (Andrew 1979, «Another efficient algorithm for convex hulls in two
    dimensions»)."""

    pts = sorted(set((round(float(x), 12), round(float(z), 12)) for x, z in points))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _project(frame, point) -> Point:
    origin, back, _crest = frame
    relative = np.asarray(point, dtype=float) - origin
    return float(relative @ back), float(relative[2])


def _vector(frame, vector) -> Point:
    _origin, back, _crest = frame
    v = np.asarray(vector, dtype=float)
    return float(v @ back), float(v[2])


def _angle_of(dx: float, dz: float) -> float:
    return math.degrees(math.atan2(dz, dx))


def _profile(slope, geometry, frame, reach: float) -> tuple[tuple[Point, ...], tuple[Point, ...], Point]:
    height = slope.face.height
    toe = _project(frame, geometry.toe)
    upper = math.tan(math.radians(geometry.upper_angle))
    front = toe[0] - 0.5 * height
    end = max(reach, height)
    profile = ((front, toe[1]), toe, (0.0, 0.0), (end, end * upper))
    bottom = toe[1] - 0.15 * height
    rock = profile + ((end, bottom), (front, bottom))
    return profile, rock, toe


def _water(project, frame, low: float, high: float):
    points = tuple((float(x), float(z)) for x, z in project.section("water").phreatic_surface)
    extension = []
    if len(points) >= 2:
        if points[0][0] > low:
            extension.append(((low, points[0][1]), points[0]))
        if points[-1][0] < high:
            extension.append((points[-1], (high, points[-1][1])))
    ponded = project.section("water").ponded
    level = None
    if ponded.apply and ponded.elevation > -project.section("slope").face.height:
        level = ponded.elevation
    return points, tuple(extension), level


def _common(slope, geometry, toe, block_top: float | None, data: Mapping) -> list[Dimension]:
    height = slope.face.height
    out = [Dimension("length", "Slope Height", height, "length", (toe[0], toe[1]), (toe[0], 0.0),
                     offset=0.12 * height),
           Dimension("angle", "Slope Angle", geometry.face_angle, "angle", toe, from_angle=0.0,
                     to_angle=geometry.face_angle)]
    if not slope.upper_face.use_default_bench_width:
        width = slope.upper_face.bench_width
        top = width * math.tan(math.radians(geometry.upper_angle))
        out.append(Dimension("length", "Bench Width", width, "length", (0.0, 0.0), (width, top),
                             offset=-0.08 * height))
    elif data.get("backbreak") is not None:
        width = float(data["backbreak"])
        top = width * math.tan(math.radians(geometry.upper_angle))
        out.append(Dimension("length", "Backbreak Distance", width, "length", (0.0, 0.0), (width, top),
                             offset=-0.08 * height))
    return out


def block_section(project, analysis: str, row: Mapping, polyhedron: Polyhedron | None = None) -> Section:
    """The section of a wedge or a planar block (a row of its result), built again if ``polyhedron`` is not given."""

    slope = project.section("slope")
    geometry = slope_geometry(slope)
    frame = section_frame(geometry, slope.origin)
    if polyhedron is None:
        polyhedron = wedge_polyhedron(project, row) if analysis == "wedge" else planar_polyhedron(project, row)
    outline = tuple(hull(_project(frame, p) for p in polyhedron.vertices)) if not polyhedron.empty else ()
    reach = max([x for x, _ in outline] + [float(row.get("backbreak") or 0.0) * 1.3, slope.face.height])
    profile, rock, toe = _profile(slope, geometry, frame, reach + 0.3 * slope.face.height)
    dims = _common(slope, geometry, toe, None, row)
    forces: list[Force] = []
    if outline:
        lowest = min(outline, key=lambda p: (p[1], -p[0]))
        height = float(row.get("height") or 0.0)
        title = "Wedge Height" if analysis == "wedge" else "Block Height"
        dims.append(Dimension("length", title, height, "length", lowest, (lowest[0], lowest[1] + height),
                              offset=-0.05 * slope.face.height))
        if analysis == "planar":
            angle = float(row["angles"]["plane"])
            dims.append(Dimension("angle", "Failure Plane Angle", angle, "angle", lowest, from_angle=0.0,
                                  to_angle=angle))
            if slope.tension_crack.exists and row.get("tension_crack"):
                # review R01-03, RF-2: the scaling moves the crack with the block about the point of the crest (spec
                # 015, decision 7), to s · d of it
                reach = slope.tension_crack.distance * float(row.get("scaling", 1.0))
                dims.append(Dimension("length", "Distance to Crest", reach, "length", (0.0, 0.0), (reach, 0.0),
                                      offset=-0.16 * slope.face.height))
        top = max(z for _, z in outline)
        if top > 1e-9:
            highest = max(outline, key=lambda p: p[1])
            dims.append(Dimension("length", "Upper Face Height", top, "length", (highest[0], 0.0), highest,
                                  offset=0.05 * slope.face.height))
        centre = _project(frame, polyhedron.centroid)
        forces = _block_forces(frame, row, polyhedron, centre)
    water, extension, level = _water(project, frame, profile[0][0], profile[-1][0])
    ponded = (level, profile[0][0], toe[0] * (-level / slope.face.height)) if level is not None else None
    return Section(profile, rock, (("block", outline),) if outline else (), tuple(dims), tuple(forces), (),
                   water, extension, ponded, _extent(rock, outline, water), toe)


def _block_forces(frame, row: Mapping, polyhedron: Polyhedron, centre: Point) -> list[Force]:
    out = [Force("weight", centre, (0.0, -float(row.get("weight", 0.0))))]
    water = row.get("water", {}).get("total")
    if water is not None and any(abs(v) > 0.0 for v in water):
        out.append(Force("water", centre, _vector(frame, water)))
    loads = row.get("loads", {})
    if any(abs(v) > 0.0 for v in loads.get("seismic", ())):
        out.append(Force("seismic", centre, _vector(frame, loads["seismic"])))
    external = np.zeros(3)
    for key in ("pressure", "passive", "point_loads"):
        external += np.asarray(loads.get(key, (0.0, 0.0, 0.0)), dtype=float)
    if np.abs(external).max() > 0.0:
        out.append(Force("external", centre, _vector(frame, external)))
    support = row.get("support", {})
    bolts = np.asarray(support.get("active", (0.0, 0.0, 0.0)), dtype=float) + \
        np.asarray(support.get("passive", (0.0, 0.0, 0.0)), dtype=float) + \
        np.asarray(support.get("shotcrete", {}).get("force", (0.0, 0.0, 0.0)), dtype=float)
    if np.abs(bolts).max() > 0.0:
        out.append(Force("support", centre, _vector(frame, bolts)))
    sliding = sliding_vector(row)
    driving = float(row.get("driving_force") or 0.0)
    if sliding is not None and driving > 0.0:
        out.append(Force("driving", centre, _vector(frame, driving * sliding)))
    normal = np.zeros(3)
    if "faces" in row:  # a wedge: the normal force of each joint face, against its outward normal
        for face in row["faces"]:
            n = polyhedron.normals.get(face["role"])
            if n is not None:
                normal += float(face.get("normal_force", 0.0)) * -np.asarray(n)
    elif polyhedron.normals.get("joint") is not None:
        normal = float(row.get("normal_force", 0.0)) * -np.asarray(polyhedron.normals["joint"])
    if np.abs(normal).max() > 0.0:
        out.append(Force("normal", centre, _vector(frame, normal)))
    return out


def toppling_section(project, orientation: Mapping) -> Section:
    """The section of a toppling joint: its blocks coloured by mode, the base angle, the overall base inclination and
    the spacing, the forces of each block (water, loads, bolts: specs 007–009) and the thrust line."""

    slope = project.section("slope")
    geometry = slope_geometry(slope)
    frame = section_frame(geometry, slope.origin)
    toe = _project(frame, geometry.toe)
    blocks = []
    forces = []
    reach = slope.face.height
    for data in orientation.get("blocks", ()):
        outline = tuple((toe[0] + x, toe[1] + z) for x, z in data["corners"])
        reach = max(reach, max(x for x, _ in outline))
        blocks.append((data["mode"], outline))
        for key, kind in (("water_forces", "water"), ("load_forces", "external"), ("bolt_forces", "support")):
            for item in data.get(key, ()):
                if item.get("kind") == "seismic":
                    found = "seismic"
                else:
                    found = kind
                forces.append(Force(found, (toe[0] + item["point"][0], toe[1] + item["point"][1]),
                                    (float(item["force"][0]), float(item["force"][1]))))
    profile, rock, _ = _profile(slope, geometry, frame, reach + 0.2 * slope.face.height)
    dims = _common(slope, geometry, toe, None, {"backbreak": None})
    angles = orientation.get("angles", {})
    length = 0.35 * slope.face.height
    dims.append(Dimension("angle", "Block Base Angle", float(angles.get("base", 0.0)), "angle",
                          toe, from_angle=0.0, to_angle=float(angles.get("base", 0.0))))
    dims.append(Dimension("angle", "Overall Base Inclination", float(angles.get("overall_base", 0.0)), "angle",
                          (toe[0] + length, toe[1]), from_angle=0.0, to_angle=float(angles.get("overall_base", 0.0))))
    if blocks:
        first = blocks[0][1]
        dims.append(Dimension("length", "Block Spacing", float(orientation.get("spacing", 0.0)), "length",
                              first[0], first[1], offset=0.06 * slope.face.height))
    thrust = tuple((toe[0] + x, toe[1] + z) for x, z in orientation.get("thrust_line", ()))
    water, extension, level = _water(project, frame, profile[0][0], profile[-1][0])
    ponded = (level, profile[0][0], toe[0] * (-level / slope.face.height)) if level is not None else None
    outlines = [p for _, o in blocks for p in o]
    return Section(profile, rock, tuple(blocks), tuple(dims), tuple(forces), thrust, water, extension, ponded,
                   _extent(rock, outlines, water), toe)


def slope_section(project) -> Section:
    """The section of the slope alone (no block in view): its profile, its dimensions and the water."""

    slope = project.section("slope")
    geometry = slope_geometry(slope)
    if geometry.problems:
        return Section((), (), (), (), ())
    frame = section_frame(geometry, slope.origin)
    profile, rock, toe = _profile(slope, geometry, frame, 1.3 * slope.face.height)
    water, extension, level = _water(project, frame, profile[0][0], profile[-1][0])
    ponded = (level, profile[0][0], toe[0] * (-level / slope.face.height)) if level is not None else None
    return Section(profile, rock, (), tuple(_common(slope, geometry, toe, None, {})), (), (), water, extension,
                   ponded, _extent(rock, (), water), toe)


def _extent(rock, outline, water) -> tuple[float, float, float, float]:
    points = list(rock) + list(outline) + list(water)
    xs = [p[0] for p in points]
    zs = [p[1] for p in points]
    return min(xs), min(zs), max(xs), max(zs)
