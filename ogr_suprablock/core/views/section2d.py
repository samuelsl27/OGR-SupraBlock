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

Review R01-16: the profile is a simple outline with any upper face (RF-3); the dimension lines stay out of the blocks
(the heights in front of the slope, each angle at its vertex: RF-4); the section carries the bolts that act on the
block in view and the level of the water given by an elevation, and the phreatic surface is cut to the width of the
profile (RF-2).

Review R02-10, RF-6: with the ponded water in the joints, the section of a wedge or a planar block carries the free
surface of the water inside the block and, for the planar one, the pressure on its plane and on its crack, with the
points where it bends: all from the laws the calculation integrates (``core.water.open_joints``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Mapping

import numpy as np

from ogr_suprablock.core.support.layout import sources
from ogr_suprablock.core.views.geometry import (
    slope_geometry,
    Polyhedron,
    _numbered,
    planar_polyhedron,
    section_frame,
    sliding_vector,
    wedge_polyhedron,
)
from ogr_suprablock.core.water.model import CUSTOM_PRESSURE, ELEVATION, WATER_SURFACE
from ogr_suprablock.core.water.open_joints import JointWaterLaws, joint_water_laws

Point = tuple[float, float]


@dataclass(frozen=True)
class Dimension:
    """A dimension: ``kind`` «length» (from ``start`` to ``end``, its line moved ``offset`` m to its left, looking from
    ``start`` to ``end`` with z up) or «angle» (at ``start``, from the direction ``from_angle`` to ``to_angle``, degrees
    anticlockwise from +x, its arc ``radius`` times the standard one); ``title`` is English (a key of ``tr()``);
    ``quantity`` that of OGR-CoreBlock 012."""

    kind: str
    title: str
    value: float
    quantity: str
    start: Point
    end: Point = (0.0, 0.0)
    offset: float = 0.0
    from_angle: float = 0.0
    to_angle: float = 0.0
    radius: float = 1.0


@dataclass(frozen=True)
class Bolt:
    """A bolt that acts on the block in view, drawn on the section (review R01-16, RF-2): its head, its other end, the
    failure mode of its force (``""`` when the analysis gives none: the toppling), its property and its length, m (its
    line on the section may be shorter; R02-11)."""

    head: Point
    end: Point
    failure: str = ""
    property: str = ""
    length: float = 0.0


@dataclass(frozen=True)
class Force:
    """A force on the section: ``kind`` (weight, water, seismic, external, support, driving, normal), its point and its
    components (kN, x and z)."""

    kind: str
    point: Point
    vector: Point


@dataclass(frozen=True)
class PressureDiagram:
    """The pressure of the water on a face seen edge on (review R02-10, RF-6): the points between which it is linear, with
    their pressure (kPa), and the direction out of the block, a unit vector."""

    role: str
    points: tuple[tuple[Point, float], ...]
    outward: Point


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
    bolts: tuple[Bolt, ...] = ()
    # the level of the water given by an elevation, inside the rock: its pieces (review R01-16, RF-2)
    water_level: tuple[tuple[Point, Point], ...] = ()
    # whether the method of the water uses the phreatic surface (else it is drawn thin: R01-16, RF-2)
    phreatic_used: bool = True
    # the free surface of the water inside the block, and its pressure on the plane and the crack of a planar block, with
    # the ponded water in the joints (review R02-10, RF-6)
    joint_water: tuple[tuple[Point, ...], ...] = ()
    joint_pressure: tuple[PressureDiagram, ...] = ()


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


def _profile(slope, geometry, frame, reach: float, lowest: float | None = None
             ) -> tuple[tuple[Point, ...], tuple[Point, ...], Point]:
    """The profile of the slope (the ground in front, the toe, the crest and the upper face as far as ``reach``) and the
    rock under it down to below its lowest point and ``lowest`` (that of the blocks).

    Review R01-16, RF-3: a simple outline with any upper face and any slope face. An upper face that goes down into
    the slope is drawn down to the elevation of the toe and goes on level (prolonged to ``reach`` it went below the
    bottom and the outline crossed itself); the ground in front starts in front of the toe or of the crest, whichever
    is further out (the toe of an overhanging face is behind the crest)."""

    height = slope.face.height
    toe = _project(frame, geometry.toe)
    upper = math.tan(math.radians(geometry.upper_angle))
    front = min(toe[0], 0.0) - 0.5 * height
    end = max(reach, height, toe[0] + 0.3 * height)
    top: list[Point] = [(0.0, 0.0)]
    if upper < 0.0 and end * upper < toe[1]:
        meet = toe[1] / upper  # where the upper face reaches the elevation of the toe
        top.append((meet, toe[1]))
        if end > meet * (1.0 + 1e-9):
            top.append((end, toe[1]))
    else:
        top.append((end, end * upper))
    profile = ((front, toe[1]), toe, *top)
    low = min([z for _, z in profile] + ([lowest] if lowest is not None else []))
    bottom = low - 0.15 * height
    rock = profile + ((profile[-1][0], bottom), (front, bottom))
    return profile, rock, toe


def _clip(points: tuple[Point, ...], low: float, high: float) -> tuple[Point, ...]:
    """The part of a polyline with increasing x between ``low`` and ``high`` (review R01-16, RF-2: the phreatic surface
    does not take the view beyond the profile)."""

    def at(a: Point, b: Point, x: float) -> Point:
        t = (x - a[0]) / (b[0] - a[0]) if b[0] != a[0] else 0.0
        return x, a[1] + t * (b[1] - a[1])

    out: list[Point] = []
    for a, b in zip(points, points[1:]):
        if b[0] < low or a[0] > high:
            continue
        start = a if a[0] >= low else at(a, b, low)
        stop = b if b[0] <= high else at(a, b, high)
        if not out or out[-1] != start:
            out.append(start)
        out.append(stop)
    return tuple(out)


def level_in_rock(rock: tuple[Point, ...], level: float) -> tuple[tuple[Point, Point], ...]:
    """The pieces of the line z = ``level`` inside the polygon ``rock``: its crossings with the edges, sorted, taken in
    pairs (the even-odd rule). Review R01-16, RF-2."""

    xs = []
    n = len(rock)
    for i in range(n):
        (x0, z0), (x1, z1) = rock[i], rock[(i + 1) % n]
        if (z0 <= level < z1) or (z1 <= level < z0):
            xs.append(x0 + (level - z0) / (z1 - z0) * (x1 - x0))
    xs.sort()
    return tuple(((xs[i], level), (xs[i + 1], level)) for i in range(0, len(xs) - 1, 2) if xs[i + 1] > xs[i])


def _water(project, frame, low: float, high: float, rock: tuple[Point, ...] = ()):
    """The phreatic surface cut to [``low``, ``high``], its horizontal prolongations, the level of the ponded water, the
    level of the water given by an elevation inside ``rock`` and whether the method uses the surface."""

    water = project.section("water")
    full = tuple((float(x), float(z)) for x, z in water.phreatic_surface)
    points = _clip(full, low, high) if len(full) >= 2 else full
    extension = []
    if len(points) >= 2:
        if points[0][0] > low:
            extension.append(((low, points[0][1]), points[0]))
        if points[-1][0] < high:
            extension.append((points[-1], (high, points[-1][1])))
    ponded = water.ponded
    level = None
    if ponded.apply and ponded.elevation > -project.section("slope").face.height:
        level = ponded.elevation
    method = water.groundwater.method
    inside = level_in_rock(rock, float(water.groundwater.elevation)) if method == ELEVATION and rock else ()
    return points, tuple(extension), level, inside, method == WATER_SURFACE


#: where the lines of the heights go, in front of whatever is furthest out (the toe, a block), times the height of the
#: slope: that of the slope, then that of the block (review R01-16, RF-4)
SLOPE_HEIGHT_GAP, BLOCK_HEIGHT_GAP = 0.10, 0.22


def _front(toe: Point, outlines) -> float:
    """The least x of the toe, the crest and the blocks: the lines of the heights go in front of it (R01-16, RF-4)."""

    return min([toe[0], 0.0] + [x for x, _ in outlines])


def _common(slope, geometry, toe, front: float, data: Mapping) -> list[Dimension]:
    """The dimensions of the slope (spec 010, RF-5). Review R01-16, RF-4: the height of the slope in front of ``front``
    (it crossed the slope: the view moved the lines to the right of their direction, and this one was written for the
    left); the angle of the face at the toe, between the ground in front and the face prolonged under the toe (outside
    the blocks); the backbreak or the bench width over the upper face."""

    height = slope.face.height
    out = [Dimension("length", "Slope Height", height, "length", (toe[0], toe[1]), (toe[0], 0.0),
                     offset=toe[0] - front + SLOPE_HEIGHT_GAP * height),
           Dimension("angle", "Slope Angle", geometry.face_angle, "angle", toe, from_angle=180.0,
                     to_angle=180.0 + geometry.face_angle)]
    if not slope.upper_face.use_default_bench_width:
        width = slope.upper_face.bench_width
        top = width * math.tan(math.radians(geometry.upper_angle))
        out.append(Dimension("length", "Bench Width", width, "length", (0.0, 0.0), (width, top),
                             offset=0.08 * height))
    elif data.get("backbreak") is not None:
        width = float(data["backbreak"])
        top = width * math.tan(math.radians(geometry.upper_angle))
        out.append(Dimension("length", "Backbreak Distance", width, "length", (0.0, 0.0), (width, top),
                             offset=0.08 * height))
    return out


def block_section(project, analysis: str, row: Mapping, polyhedron: Polyhedron | None = None) -> Section:
    """The section of a wedge or a planar block (a row of its result), built again if ``polyhedron`` is not given."""

    slope = project.section("slope")
    geometry = slope_geometry(slope)
    frame = section_frame(geometry, slope.origin)
    if polyhedron is None:
        polyhedron = wedge_polyhedron(project, row) if analysis == "wedge" else planar_polyhedron(project, row)
    outline = tuple(hull(_project(frame, p) for p in polyhedron.vertices)) if not polyhedron.empty else ()
    bolts = _block_bolts(frame, row) if outline else ()
    reach = max([x for x, _ in outline] + [float(row.get("backbreak") or 0.0) * 1.3, slope.face.height]
                + [max(b.head[0], b.end[0]) for b in bolts])
    lowest_z = min([z for _, z in outline] + [z for b in bolts for z in (b.head[1], b.end[1])], default=None)
    profile, rock, toe = _profile(slope, geometry, frame, reach + 0.3 * slope.face.height, lowest_z)
    front = _front(toe, outline)
    dims = _common(slope, geometry, toe, front, row)
    forces: list[Force] = []
    if outline:
        lowest = min(outline, key=lambda p: (p[1], -p[0]))
        height = float(row.get("height") or 0.0)
        title = "Wedge Height" if analysis == "wedge" else "Block Height"
        # review R01-16, RF-4: in front of the height of the slope, not across the block
        dims.append(Dimension("length", title, height, "length", lowest, (lowest[0], lowest[1] + height),
                              offset=lowest[0] - front + BLOCK_HEIGHT_GAP * slope.face.height))
        if analysis == "planar":
            angle = float(row["angles"]["plane"])
            dims.append(Dimension("angle", "Failure Plane Angle", angle, "angle", lowest, from_angle=0.0,
                                  to_angle=angle))
            if slope.tension_crack.exists and row.get("tension_crack"):
                # review R01-03, RF-2: the scaling moves the crack with the block about the point of the crest (spec
                # 015, decision 7), to s · d of it; the bench width too (review R02-29, RF-2, RF-4)
                reach = (slope.tension_crack.distance * float(row.get("scaling", 1.0))
                         * float(row.get("crack_scale", 1.0)))
                dims.append(Dimension("length", "Distance to Crest", reach, "length", (0.0, 0.0), (reach, 0.0),
                                      offset=0.16 * slope.face.height))  # R01-16, RF-4: over the upper face
        top = max(z for _, z in outline)
        if top > 1e-9:
            highest = max(outline, key=lambda p: (p[1], p[0]))
            # R01-16, RF-4: behind the highest point of the block, not across it
            dims.append(Dimension("length", "Upper Face Height", top, "length", (highest[0], 0.0), highest,
                                  offset=-0.06 * slope.face.height))
        centre = _project(frame, polyhedron.centroid)
        forces = _block_forces(frame, row, polyhedron, centre)
    water, extension, level, inside, used = _water(project, frame, profile[0][0], profile[-1][0], rock)
    ponded = (level, profile[0][0], toe[0] * (-level / slope.face.height)) if level is not None else None
    ends = [p for b in bolts for p in (b.head, b.end)]
    free, pressure = _joint_water(project, analysis, row, polyhedron, frame, list(outline)) if outline else ((), ())
    return Section(profile, rock, (("block", outline),) if outline else (), tuple(dims), tuple(forces), (),
                   water, extension, ponded, _extent(rock, list(outline) + ends, water), toe, bolts=bolts,
                   water_level=inside, phreatic_used=used, joint_water=free, joint_pressure=pressure)


def _joint_water(project, analysis: str, row: Mapping, polyhedron: Polyhedron, frame, outline):
    """The free surface inside the block and the diagrams of pressure of a planar one (review R02-10, RF-6); nothing
    when the ponded water does not enter the joints or no face takes water."""

    water = project.section("water")
    if polyhedron.empty or not water.pond_enters_joints():
        return (), ()
    slope, joints = project.section("slope"), project.section("joints")
    numbers = _numbered(slope, joints)
    faces = {role: polyhedron.vertices[list(face)] for role, face in zip(polyhedron.roles, polyhedron.faces)}
    named = {"joint": row.get("joint")} if analysis == "planar" else dict(zip(("joint_1", "joint_2"), row["joints"]))
    wet: dict[str, float] = {}  # the role of each face that takes water → its custom pressure
    for role, number in named.items():
        prop = joints.property(numbers[number].property) if number in numbers else None
        if prop is not None and prop.apply_water and role in faces:
            wet[role] = prop.water_pressure
    if row.get("basal") and "basal" in faces:
        prop = joints.property(joints.basal.orientations[row["basal"] - 1].property)
        if prop is not None and prop.apply_water:
            wet["basal"] = prop.water_pressure
    if "tension_crack" in faces and water.tension_crack.apply:
        wet["tension_crack"] = water.tension_crack.pressure
    if not wet or not {"upper_face", "face"} <= set(polyhedron.normals):
        return (), ()

    def plane(role: str):
        normal = np.asarray(polyhedron.normals[role], dtype=float)
        # a block that has lost a free face (it is all behind the crest) still has the plane of the slope
        point = faces[role][0] if role in faces else frame[0]
        return normal, float(normal @ point)

    laws = joint_water_laws(water, slope, slope_geometry(slope), polyhedron.vertices, plane("upper_face"), plane("face"))
    diagrams = []
    if analysis == "planar":
        custom = water.groundwater.method == CUSTOM_PRESSURE
        for role, constant in wet.items():
            points = faces[role]
            low = points[int(np.argmin(points[:, 2]))]
            tops = points[points[:, 2] > points[:, 2].max() - 1e-6 * max(1.0, float(np.ptp(points[:, 2])))]
            high = tops[int(np.argmin(np.linalg.norm(tops - low, axis=1)))]  # up its own side of the face
            constant = constant if custom else None
            knots = laws.knots(low, high, constant)
            pressures = laws.pressure(np.array(knots), constant)
            x, z = _vector(frame, polyhedron.normals[role])
            size = math.hypot(x, z)
            if pressures.max() > 0.0 and size > 0.0:
                diagrams.append(PressureDiagram(role, tuple((_project(frame, p), float(u))
                                                            for p, u in zip(knots, pressures)), (x / size, z / size)))
    return _free_surface(laws, polyhedron, frame, outline), tuple(diagrams)


def _free_surface(laws: JointWaterLaws, polyhedron: Polyhedron, frame, outline) -> tuple[tuple[Point, ...], ...]:
    """The free surface of the water in the vertical section through the toe of the block, where it is inside its
    outline: the pieces of a polyline."""

    back = np.asarray(frame[1], dtype=float)
    toe = polyhedron.vertices[int(np.argmin(polyhedron.vertices[:, 2]))]
    toe_x = _project(frame, toe)[0]
    xs = sorted({x for x, _ in outline})
    if len(xs) < 2:
        return ()

    def above(x: float) -> np.ndarray:
        return toe + (x - toe_x) * back

    def bounds(x: float) -> tuple[float, float]:  # the outline (convex) at x
        zs = []
        for (x0, z0), (x1, z1) in zip(outline, outline[1:] + outline[:1]):
            if min(x0, x1) - 1e-9 <= x <= max(x0, x1) + 1e-9:
                zs += [z0, z1] if abs(x1 - x0) <= 1e-9 else [z0 + (x - x0) / (x1 - x0) * (z1 - z0)]
        return min(zs), max(zs)

    # between these the surface and the outline are straight: the vertices of the outline, the bends of the surface (a
    # change of the law that rules, found where the depths of two of them are equal) and the ends of the strips
    marks = set(xs)
    first, last = above(xs[0]), above(xs[-1])
    for strip in laws.strips or ():
        depths = [*strip.depths, laws.pond]
        for i, a in enumerate(depths):
            for b in depths[i + 1:]:
                d0, d1 = (float(a.at(p) - b.at(p)) for p in (first, last))
                if d0 * d1 < 0.0:
                    marks.add(xs[0] + d0 / (d0 - d1) * (xs[-1] - xs[0]))
        for edge in (strip.low, strip.high):
            x = xs[0] + edge - float(laws.section_x(first))
            if xs[0] < x < xs[-1]:
                marks.add(x)
    marks = sorted(marks)
    level = dict(zip(marks, (laws.surface(np.array([above(x) for x in marks]))
                             - float(frame[0][2])).tolist()))
    tolerance = 1e-6 * max(1.0, xs[-1] - xs[0])
    pieces: list[list[Point]] = []
    for x0, x1 in zip(marks, marks[1:]):
        # the part of this straight stretch between the bottom and the top of the block
        t0, t1 = 0.0, 1.0
        (low0, high0), (low1, high1) = bounds(x0), bounds(x1)
        for g0, g1 in ((level[x0] - low0 + tolerance, level[x1] - low1 + tolerance),
                       (high0 - level[x0] + tolerance, high1 - level[x1] + tolerance)):
            if g0 < 0.0 and g1 < 0.0:
                t0, t1 = 1.0, 0.0
            elif g0 < 0.0:
                t0 = max(t0, g0 / (g0 - g1))
            elif g1 < 0.0:
                t1 = min(t1, g0 / (g0 - g1))
        if t1 - t0 <= 1e-9:
            continue
        ends = [(x0 + t * (x1 - x0), level[x0] + t * (level[x1] - level[x0])) for t in (t0, t1)]
        if pieces and math.dist(pieces[-1][-1], ends[0]) <= tolerance:
            pieces[-1].append(ends[1])
        else:
            pieces.append(ends)
    return tuple(tuple(p) for p in pieces)


def _block_bolts(frame, row: Mapping) -> tuple[Bolt, ...]:
    """The bolts of a wedge or a planar block (spec 009: those that act on it, with their head, direction, length
    and failure mode), projected on the section (review R01-16, RF-2)."""

    out = []
    for bolt in (row.get("support") or {}).get("bolts") or ():
        head = np.asarray(bolt["head"], dtype=float)
        end = head + np.asarray(bolt["direction"], dtype=float) * float(bolt["length"])
        out.append(Bolt(_project(frame, head), _project(frame, end), str(bolt.get("failure") or ""),
                        str(bolt.get("property") or ""), float(bolt["length"])))
    return tuple(out)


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
    bolts = _toppling_bolts(project, geometry, orientation, toe)
    reach = max([reach] + [max(b.head[0], b.end[0]) for b in bolts])
    outlines = [p for _, o in blocks for p in o]
    lowest_z = min([z for _, z in outlines] + [z for b in bolts for z in (b.head[1], b.end[1])], default=None)
    profile, rock, _ = _profile(slope, geometry, frame, reach + 0.2 * slope.face.height, lowest_z)
    dims = _common(slope, geometry, toe, _front(toe, outlines), {"backbreak": None})
    angles = orientation.get("angles", {})
    base, overall = float(angles.get("base", 0.0)), float(angles.get("overall_base", 0.0))
    # review R01-16, RF-4: both at the toe, their vertex, as the angle of the face: between the ground in front and the
    # prolongation of their line under the toe, where there is no block (inside the slope, between the base of a block
    # and the overall base there is the block of the toe, and with an overall base flatter than the base of the
    # blocks, the next block under the prolonged base); each with its radius
    dims.append(Dimension("angle", "Block Base Angle", base, "angle", toe, from_angle=180.0, to_angle=180.0 + base,
                          radius=1.3))
    dims.append(Dimension("angle", "Overall Base Inclination", overall, "angle", toe, from_angle=180.0,
                          to_angle=180.0 + overall, radius=1.6))
    if blocks:
        first = blocks[0][1]
        # R01-16, RF-4: under the base of the block of the toe (its left is the block)
        dims.append(Dimension("length", "Block Spacing", float(orientation.get("spacing", 0.0)), "length",
                              first[0], first[1], offset=-0.06 * slope.face.height))
    thrust = tuple((toe[0] + x, toe[1] + z) for x, z in orientation.get("thrust_line", ()))
    water, extension, level, inside, used = _water(project, frame, profile[0][0], profile[-1][0], rock)
    ponded = (level, profile[0][0], toe[0] * (-level / slope.face.height)) if level is not None else None
    ends = [p for b in bolts for p in (b.head, b.end)]
    return Section(profile, rock, tuple(blocks), tuple(dims), tuple(forces), thrust, water, extension, ponded,
                   _extent(rock, outlines + ends, water), toe, bolts=bolts, water_level=inside, phreatic_used=used)


def _toppling_bolts(project, geometry, orientation: Mapping, toe: Point) -> tuple[Bolt, ...]:
    """The bolts of a toppling joint (review R01-16, RF-2): each force of a bolt at its head (spec 009; the force at
    the other end of a couple is the same bolt), from the head along the direction of its pattern or spot bolt
    projected on the section, as long as its projection (``core.support.toppling`` places them the same way). The
    head is that of the result; a result without it (before R02-01) has the head as the point of the force."""

    found = {s.name: s for s in sources(project.section("support"), geometry)}
    back = np.asarray(geometry.back_vector, dtype=float)
    out = []
    for data in orientation.get("blocks", ()):
        for item in data.get("bolt_forces", ()):
            source = found.get(item.get("source"))
            if source is None or item.get("end") != "head":
                continue
            b = np.asarray(source.direction, dtype=float)
            px, pz = item.get("head", item["point"])
            head = (toe[0] + float(px), toe[1] + float(pz))
            end = (head[0] + source.length * float(b @ back), head[1] + source.length * float(b[2]))
            out.append(Bolt(head, end, "", source.property, float(source.length)))
    return tuple(out)


def slope_section(project) -> Section:
    """The section of the slope alone (no block in view): its profile, its dimensions and the water."""

    slope = project.section("slope")
    geometry = slope_geometry(slope)
    if geometry.problems:
        return Section((), (), (), (), ())
    frame = section_frame(geometry, slope.origin)
    profile, rock, toe = _profile(slope, geometry, frame, 1.3 * slope.face.height)
    water, extension, level, inside, used = _water(project, frame, profile[0][0], profile[-1][0], rock)
    ponded = (level, profile[0][0], toe[0] * (-level / slope.face.height)) if level is not None else None
    return Section(profile, rock, (), tuple(_common(slope, geometry, toe, _front(toe, ()), {})), (), (), water,
                   extension, ponded, _extent(rock, (), water), toe, water_level=inside, phreatic_used=used)


def _extent(rock, outline, water) -> tuple[float, float, float, float]:
    points = list(rock) + list(outline) + list(water)
    xs = [p[0] for p in points]
    zs = [p[1] for p in points]
    return min(xs), min(zs), max(xs), max(zs)
