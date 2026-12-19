# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-38: the block is drawn in front of the rock in the faces they share (RF-1), and in front of the phreatic
surface when it runs along one of them (RF-2), without changing the geometry of anything but the 3D view (RF-3).

Measured on the data the view is given, without painting: no face of the drawn rock or of the drawn phreatic surface
lies in the plane of a face of a block (where two faces share a plane, the view decides pixel by pixel which one is in
front). What the view paints is in ``test_scene_r01_38_paint``.
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.views import geometry as geo

import test_planar_validation as planar_cases
from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

#: the slope heights of the spec (RF-1: «with any size of slope»)
SCALES = (1.0, 10.0, 100.0, 1000.0)
#: the share of the diagonal of the drawn rock its free faces are drawn inside (plan, decision 2)
GAP = 1e-3


# ------------------------------------------------------------ the cases


def froldi(height: float = 1.0, wet: bool = False):
    """Problem 1.3 of the verification of planar sliding (Froldi 1996, the case of the review): slope 70°, plane 35°,
    the vertical crack 0.99277 m behind the crest of a slope 1 m high and 1 m long, scaled to ``height``; ``wet``: the
    phreatic surface along the ground (the toe, the face and the upper face)."""

    slope = planar_cases._slope(70.0, height, crack=(90.0, 180.0, 0.99277 * height))
    slope = replace(slope, face=replace(slope.face, length=height))
    project = default_project("metric_kpa").with_section("slope", slope).with_section(
        "joints", planar_cases._joints(35.0, parameters=(1.0, 30.0, 0.0)))
    if wet:
        toe = height / math.tan(math.radians(70.0))  # behind the crest is +x (the section of spec 007)
        water = project.section("water")
        project = project.with_section("water", replace(water, phreatic_surface=(
            (-toe - height, -height), (-toe, -height), (0.0, 0.0), (2.0 * height, 0.0))))
    return project


def wedge(height: float = 20.0):
    """Tutorial 1 of the wedges, 20 m high, scaled to ``height``."""

    face = replace(TUTORIAL_1.face, height=height, length=TUTORIAL_1.face.length * height / 20.0)
    return default_project("metric_kpa").with_section("slope", replace(TUTORIAL_1, face=face)).with_section(
        "joints", TUTORIAL_1_JOINTS)


def toppling(height: float = 15.0):
    """The toppling of the default model with «slope in the toppling» on, scaled to ``height``."""

    project = default_project("metric_kpa")
    slope = project.section("slope")
    k = height / slope.face.height
    project = project.with_section("slope", replace(slope, face=replace(slope.face, height=height,
                                                                        length=slope.face.length * k)))
    views = project.section("views")
    display = dict(views.display)
    display["view3d"] = {**display["view3d"], "toppling_slope": True}
    return project.with_section("views", replace(views, display=display))


CASES = (("planar", "blocks", froldi, 1.0), ("planar", "blocks", lambda h: froldi(h, wet=True), 1.0),
         ("wedge", "wedges", wedge, 20.0), ("toppling", "orientations", toppling, 15.0))


def view(project, analysis: str, key: str):
    """The 3D data of the critical row of ``analysis``."""

    from ogr_suprablock.gui.views.scene import build

    rows = [r for r in compute(project)[analysis].data[key] if r.get("fs") is not None]
    assert rows, analysis
    row = min(rows, key=lambda r: r["fs"])
    return build(project, analysis, row, project.section("views"))


# ------------------------------------------------------------ planes


def plane(points) -> tuple[np.ndarray, float]:
    """(unit normal, d) of the plane of a polygon, with the normal of Newell's method (any polygon, any order)."""

    points = np.asarray(points, dtype=float)
    normal = np.zeros(3)
    for a, b in zip(points, np.roll(points, -1, axis=0)):
        normal += np.cross(a, b)
    normal /= np.linalg.norm(normal)
    return normal, float(normal @ points.mean(axis=0))


def same_plane(first, second, size: float) -> bool:
    (n, d), (m, e) = first, second
    k = float(n @ m)
    return abs(abs(k) - 1.0) < 1e-9 and abs(d - math.copysign(1.0, k) * e) < 1e-9 * size


def shared(data) -> list[str]:
    """The context surfaces with a face in the plane of a face of a block, as «surface: block»."""

    points = np.vstack([b.vertices for b in data.blocks])
    size = max(float(np.ptp(points, axis=0).max()), 1.0)
    planes = [(b.key, plane(b.vertices[list(f)])) for b in data.blocks for f in b.faces]
    out = []
    for surface in data.surfaces:
        for face in surface.faces:
            p = plane(surface.vertices[list(face)])
            out += [f"{surface.key}: {key}" for key, q in planes if same_plane(p, q, size)]
    return sorted(set(out))


def outward(vertices, faces) -> list[tuple[np.ndarray, float]]:
    """The planes of the faces of a convex solid, each normal out of it."""

    vertices = np.asarray(vertices, dtype=float)
    centre = vertices.mean(axis=0)
    out = []
    for face in faces:
        n, d = plane(vertices[list(face)])
        out.append((n, d) if d > float(n @ centre) else (-n, -d))
    return out


def diagonal(vertices) -> float:
    return float(np.linalg.norm(np.ptp(np.asarray(vertices, dtype=float), axis=0)))


# ------------------------------------------------------------ RF-1, RF-2


def test_no_face_of_the_drawn_rock_lies_in_the_plane_of_a_block():
    """RF-1: the planar block of problem 1.3, the wedge of tutorial 1 and the toppling blocks, at 1, 10, 100 and
    1000 m: the rock is drawn, and none of its faces shares a plane with a face of a block."""

    for analysis, key, make, _ in CASES[:1] + CASES[2:]:
        for height in SCALES:
            data = view(make(height), analysis, key)
            assert data.blocks and any(s.key == "slope" for s in data.surfaces), (analysis, height)
            assert shared(data) == [], (analysis, height, shared(data))


def test_the_phreatic_surface_along_the_ground_lies_in_no_plane_of_the_block():
    """RF-2: problem 1.3 with the phreatic surface along the toe, the face and the upper face, at the four heights:
    the phreatic surface is drawn, and neither it nor the rock shares a plane with the block."""

    for height in SCALES:
        data = view(froldi(height, wet=True), "planar", "blocks")
        assert any(s.key == "phreatic" for s in data.surfaces), height
        assert shared(data) == [], (height, shared(data))


def test_the_faces_drawn_inside_by_a_thousandth_of_the_drawn_rock():
    """RF-1, RF-3: the face and the upper face of the drawn rock, a thousandth of its diagonal inside the exact ones
    (half spaces of spec 002: outward normal, d); the other faces where they were; the phreatic surface that much
    lower."""

    for height in SCALES:
        project = froldi(height, wet=True)
        data = view(project, "planar", "blocks")
        points = np.vstack([b.vertices for b in data.blocks])
        exact = geo.slope_polyhedron(project, points)
        gap = GAP * diagonal(exact.vertices)
        rock = next(s for s in data.surfaces if s.key == "slope")
        spaces = dict(slope_geometry(project.section("slope")).half_spaces)
        drawn = outward(rock.vertices, rock.faces)
        for role in ("face", "upper_face"):
            normal, d = spaces[role]
            found = [e for n, e in drawn if float(n @ normal) > 1.0 - 1e-12]
            assert len(found) == 1, (role, found)
            assert abs((d - found[0]) - gap) <= 1e-9 * diagonal(exact.vertices), (height, role, d - found[0], gap)
        exact_planes = outward(exact.vertices, exact.faces)
        spare = [p for p in exact_planes if not any(float(p[0] @ spaces[r][0]) > 1.0 - 1e-12
                                                    for r in ("face", "upper_face"))]
        assert len(spare) == len(exact_planes) - 2
        for p in spare:  # the base, the sides and the back of the drawing
            assert any(same_plane(p, q, diagonal(exact.vertices)) for q in drawn), p
        sheet = next(s for s in data.surfaces if s.key == "phreatic")
        exact_sheet = geo.phreatic_sheet(project, geo.Polyhedron(points, (), ()))
        assert np.allclose(sheet.vertices[:, :2], exact_sheet.vertices[:, :2], rtol=0.0, atol=1e-9 * height)
        assert np.allclose(exact_sheet.vertices[:, 2] - sheet.vertices[:, 2], gap, rtol=0.0, atol=1e-9 * height)


# ------------------------------------------------------------ RF-3


def test_the_exact_geometry_does_not_change():
    """RF-3: without the new arguments, the rock and the phreatic surface are the exact ones (the export and every
    other caller take them): the face and the upper face of the rock in the planes of the slope, the phreatic
    surface at the levels given."""

    project = froldi(10.0, wet=True)
    spaces = dict(slope_geometry(project.section("slope")).half_spaces)
    rock = geo.slope_polyhedron(project)
    drawn = [plane(rock.vertices[list(f)]) for f in rock.faces]
    for role in ("face", "upper_face"):
        assert any(same_plane(p, spaces[role], diagonal(rock.vertices)) for p in drawn), role
    sheet = geo.phreatic_sheet(project)
    assert set(np.round(sheet.vertices[:, 2], 9)) == {-10.0, 0.0}
