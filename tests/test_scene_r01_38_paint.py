# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-38: what the 3D view paints in a face the block shares with the rock or with the phreatic surface
(RF-1, RF-2), with VTK painting off screen; skipped, with its reason, where it does not paint.

The criterion is outside the code that draws: in a face the block shares, what must be seen is the face of the block
(the reference program draws it so: the evidence of the review). The same scene with the exact surroundings and
without the faces of the surroundings that share a plane with a block shows exactly that; inside each shared face
of the block turned to the camera, the two pictures must be the same. The tie of depths made the shared faces of the
surroundings veil the block in some pixels and not in others (up to every pixel of a face, measured in the review).
"""

from __future__ import annotations

import unittest
from dataclasses import replace

import numpy as np

from ogr_suprablock.core.views import geometry as geo

from test_scene_r01_38 import CASES, SCALES, plane, same_plane, view

WIDTH, HEIGHT = 400, 300
#: turns of the perspective camera (pixels of the orbit gesture of OGR-CoreBlock 015), round the slope and from above
#: and below
TURNS = ((0, 0), (40, 0), (-60, 10), (90, -15), (150, 20), (-120, -25), (20, 35), (0, -40))
#: the smallest face measured (pixels inside it), and how much of it may differ: the antialiasing of its edges is
#: outside the part measured
SMALLEST = 150
DIFFERENT = 8  # levels of a channel of 0–255
SHARE = 0.005


def require_painting() -> None:
    """Skip unless VTK paints here and draws translucent surfaces (as OGR-CoreBlock's tests of the view)."""

    from ogr_coreblock.ui.view3d.scene import renderer_name, rendering_reason, set_rendering_allowed

    previous = set_rendering_allowed(True)
    try:
        reason = rendering_reason()
    finally:
        set_rendering_allowed(previous)
    if reason:
        raise unittest.SkipTest(f"no 3D off screen here: {reason}")
    if renderer_name().lower() == "apple software renderer":
        raise unittest.SkipTest("the translucent surroundings are not drawn by Apple's software renderer")


def exact_without_shared(project, data):
    """``data`` with its rock and its phreatic surface exact (no gap) and without their faces in the plane of a face
    of a block; and the planes of the faces taken away."""

    points = np.vstack([b.vertices for b in data.blocks])
    size = max(float(np.ptp(points, axis=0).max()), 1.0)
    blocks = [plane(b.vertices[list(f)]) for b in data.blocks for f in b.faces]
    exact = {"slope": geo.slope_polyhedron(project, points),
             "phreatic": geo.phreatic_sheet(project, geo.Polyhedron(points, (), ()))}
    surfaces, taken = [], []
    for surface in data.surfaces:
        solid = exact.get(surface.key)
        if solid is None:
            surfaces.append(surface)
            continue
        kept = []
        for face in solid.faces:
            p = plane(solid.vertices[list(face)])
            if any(same_plane(p, q, size) for q in blocks):
                taken.append(p)
            else:
                kept.append(face)
        surfaces.append(replace(surface, vertices=np.asarray(solid.vertices, dtype=float), faces=tuple(kept)))
    return replace(data, surfaces=tuple(surfaces)), taken


def inside(polygon: np.ndarray) -> np.ndarray:
    """The pixels inside ``polygon`` (pixels) shrunk to 85 % about its centre: its edges, antialiased, apart."""

    from matplotlib.path import Path

    centre = polygon.mean(axis=0)
    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH]
    points = np.column_stack([xx.ravel() + 0.5, yy.ravel() + 0.5])
    return Path(centre + (polygon - centre) * 0.85).contains_points(points).reshape(HEIGHT, WIDTH)


def worst_share(project, analysis: str, key: str) -> tuple[float, int]:
    """The largest share of the pixels of a shared face of the block that differ from the reference, over the turns;
    and how many faces were measured."""

    from ogr_coreblock.ui.view3d import View3DOptions
    from ogr_coreblock.ui.view3d.mesh import BlockMesh
    from ogr_coreblock.ui.view3d.camera import orbit, project as to_pixels, standard
    from ogr_coreblock.ui.view3d.scene import Look, Scene, Viewport

    data = view(project, analysis, key)
    reference, taken = exact_without_shared(project, data)
    assert taken, (analysis, "no face of the surroundings shares a plane with the block: nothing to measure")
    mesh = BlockMesh.build(data.blocks)
    points = np.vstack([b.vertices for b in data.blocks])
    size = max(float(np.ptp(points, axis=0).max()), 1.0)
    drawn, wanted = Scene(), Scene()
    worst, measured = 0.0, 0
    try:
        for scene, what in ((drawn, data), (wanted, reference)):
            scene.set_state(what, mesh, View3DOptions(), np.zeros((mesh.count, 3)), None, Look())
        for dx, dy in TURNS:
            camera = orbit(standard("perspective", data.front_trend, points, WIDTH, HEIGHT), dx, dy)
            panels = [Viewport(camera, (0, 0, WIDTH, HEIGHT))]
            got = drawn.render(WIDTH, HEIGHT, panels)[:, :, :3].astype(int)
            expected = wanted.render(WIDTH, HEIGHT, panels)[:, :, :3].astype(int)
            for block in data.blocks:
                for face in block.faces:
                    corners = block.vertices[list(face)]
                    p = plane(corners)
                    if not any(same_plane(p, q, size) for q in taken):
                        continue
                    outward = p[0] if p[0] @ (corners.mean(axis=0) - block.vertices.mean(axis=0)) > 0 else -p[0]
                    if outward @ (camera.position - corners.mean(axis=0)) <= 0.0:
                        continue  # turned away
                    mask = inside(to_pixels(camera, corners, WIDTH, HEIGHT)[0])
                    if mask.sum() < SMALLEST:
                        continue
                    measured += 1
                    off = np.abs(got[mask] - expected[mask]).max(axis=1) > DIFFERENT
                    worst = max(worst, float(off.mean()))
    finally:
        drawn.close()
        wanted.close()
    return worst, measured


def test_the_block_is_painted_in_front_of_the_rock_and_the_water_it_shares_a_face_with():
    """RF-1, RF-2: problem 1.3 (planar), the wedge of tutorial 1 and problem 1.3 with the phreatic surface along the
    ground, at 1, 10, 100 and 1000 m, from eight points of view: inside each face the block shares, less than 0.5 %
    of the pixels differ from the block alone in front (the review measured up to 100 %)."""

    require_painting()
    from ogr_coreblock.ui.view3d.scene import set_rendering_allowed

    previous = set_rendering_allowed(True)
    try:
        failures = []
        for analysis, key, make, _ in CASES[:3]:
            for height in SCALES:
                share, measured = worst_share(make(height), analysis, key)
                assert measured >= len(TURNS) // 2, (analysis, height, measured)  # faces turned away in some turns
                if share >= SHARE:
                    failures.append((analysis, height, round(share, 3)))
        assert not failures, failures
    finally:
        set_rendering_allowed(previous)
