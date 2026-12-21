# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-38: the block is drawn in front of the rock in the faces they share (RF-1), and in front of the phreatic
surface when it runs along one of them (RF-2), without changing the geometry of anything but the 3D view (RF-3).

Measured on the data the view is given, without painting: the rock and the phreatic surface are drawn exact, and
OGR-CoreBlock's view (v0.1.20, its spec 015, RF-41) puts the block in front where they share a plane. What the view
paints is in ``test_scene_r01_38_paint``; these cases and helpers are shared with it.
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


def diagonal(vertices) -> float:
    return float(np.linalg.norm(np.ptp(np.asarray(vertices, dtype=float), axis=0)))


# ------------------------------------------------------------ RF-1, RF-2, RF-3


def test_the_view_draws_the_exact_rock_and_phreatic_surface():
    """RF-1 to RF-3: the rock and the phreatic surface the 3D view is given are the exact ones, also where a face of
    the block lies in their planes (problem 1.3, dry and wet, the wedge of tutorial 1, the toppling, at 1, 10, 100
    and 1000 m). The compensation that drew them a thousandth inside went with OGR-CoreBlock v0.1.20, whose view draws
    the block in front of a surface of the surroundings in its plane (its spec 015, RF-41); what it paints is
    measured in ``test_scene_r01_38_paint``."""

    for analysis, key, make, _ in CASES:
        for height in SCALES:
            project = make(height)
            data = view(project, analysis, key)
            points = np.vstack([b.vertices for b in data.blocks])
            exact = {"slope": geo.slope_polyhedron(project, points),
                     "phreatic": geo.phreatic_sheet(project, geo.Polyhedron(points, (), ()))}
            drawn = [s for s in data.surfaces if s.key in exact]
            assert drawn, (analysis, height)
            for surface in drawn:
                assert np.array_equal(surface.vertices, exact[surface.key].vertices), (analysis, height, surface.key)


# ------------------------------------------------------------ RF-3


def test_the_exact_geometry_does_not_change():
    """RF-3: the rock and the phreatic surface are the exact ones (the export and every other caller take them): the
    face and the upper face of the rock in the planes of the slope, the phreatic
    surface at the levels given."""

    project = froldi(10.0, wet=True)
    spaces = dict(slope_geometry(project.section("slope")).half_spaces)
    rock = geo.slope_polyhedron(project)
    drawn = [plane(rock.vertices[list(f)]) for f in rock.faces]
    for role in ("face", "upper_face"):
        assert any(same_plane(p, spaces[role], diagonal(rock.vertices)) for p in drawn), role
    sheet = geo.phreatic_sheet(project)
    assert set(np.round(sheet.vertices[:, 2], 9)) == {-10.0, 0.0}
