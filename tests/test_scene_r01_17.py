# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-17: the 3D view draws the loads and the bolts of the toppling (RF-1), a plate at the head of each bolt
(RF-2), the shotcrete hatched on the face (RF-3) and every arrow on its line of action touching the block from
outside (RF-4).

What the view would show is measured on the data it is given, with a test of «point inside a block» of its own (the
parity of the crossings of rays, not the code that places the arrows): no shaft and no head of an arrow inside a
block, each plate in front of the face it lies on, each hatch line on the face with shotcrete.
"""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from ogr_suprablock.core.loads.model import NORMAL, FacePressure, Loads, PointLoad, Seismic
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.support.model import Shotcrete, Support
from ogr_suprablock.core.views import geometry as geo
from ogr_suprablock.core.views.section2d import toppling_section

from test_support_forces import PATTERN, simple
from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

PRESSURE = Loads(slope_face=FacePressure(True, 0.0, 0.0, 30.0, orientation=NORMAL))
SEISMIC = Loads(seismic=Seismic(horizontal=0.1))


def _project(loads=None, support=None):
    project = default_project("metric_kpa").with_section("slope", TUTORIAL_1).with_section("joints", TUTORIAL_1_JOINTS)
    if loads is not None:
        project = project.with_section("loads", loads)
    if support is not None:
        project = project.with_section("support", support)
    return project


def _critical(rows):
    return min((r for r in rows if r.get("fs") is not None), key=lambda r: r["fs"])


def _views(project) -> dict:
    """The data of the 3D view of the critical row of each analysis, with the row."""

    from ogr_suprablock.gui.views.scene import build

    results = {k: r.data for k, r in compute(project).items()}
    out = {}
    for analysis, key in (("wedge", "wedges"), ("planar", "blocks"), ("toppling", "orientations")):
        row = _critical(results[analysis][key])
        out[analysis] = (row, build(project, analysis, row, project.section("views")))
    return out


# ------------------------------------------------------------ a test of its own: inside a block


def _triangles(vertices, faces) -> np.ndarray:
    return np.array([(vertices[f[0]], vertices[a], vertices[b]) for f in faces for a, b in zip(f[1:-1], f[2:])])


def _inside(point, triangles) -> bool:
    """Inside by the parity of the crossings of three rays (two of three agree); a point on the surface is outside."""

    a, b, c = triangles[:, 0], triangles[:, 1], triangles[:, 2]
    size = float(np.linalg.norm(triangles.reshape(-1, 3).max(axis=0) - triangles.reshape(-1, 3).min(axis=0)))
    n = np.cross(b - a, c - a)
    distance = np.abs(np.einsum("ij,ij->i", n, point - a)) / np.linalg.norm(n, axis=1)
    near = distance < 1e-6 * size
    if near.any():
        low, high = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
        if (near & np.all((point >= low - 1e-6 * size) & (point <= high + 1e-6 * size), axis=1)).any():
            return False
    votes = 0
    for d in ((0.5377, 0.8338, 0.1252), (-0.3, 0.2, 0.9327), (0.77, -0.6, 0.2167)):
        d = np.array(d) / np.linalg.norm(d)
        e1, e2 = b - a, c - a
        h = np.cross(d, e2)
        det = np.einsum("ij,ij->i", e1, h)
        ok = np.abs(det) > 1e-12
        f = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        s = point - a
        u = f * np.einsum("ij,ij->i", s, h)
        q = np.cross(s, e1)
        v = f * (q @ d)
        t = f * np.einsum("ij,ij->i", e2, q)
        votes += int(np.count_nonzero(ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-9))) % 2
    return votes >= 2


def _on_surface(point, block, tolerance) -> bool:
    """On a face of ``block``: in its plane and inside its polygon (with ``tolerance``)."""

    for face in block.faces:
        p = block.vertices[list(face)]
        n = np.sum(np.cross(p, np.roll(p, -1, axis=0)), axis=0)
        n = n / np.linalg.norm(n)
        if abs(float(n @ (point - p[0]))) > tolerance:
            continue
        if all(float(np.cross(q1 - q0, point - q0) @ n) >= -tolerance for q0, q1 in zip(p, np.roll(p, -1, axis=0))):
            return True
    return False


def _size(block) -> float:
    return float(np.linalg.norm(block.vertices.max(axis=0) - block.vertices.min(axis=0)))


def _drop(point, triangles) -> float:
    """How far down from ``point`` the first face of ``triangles`` is (inf if none is below)."""

    a, b, c = triangles[:, 0], triangles[:, 1], triangles[:, 2]
    d = np.array([0.0, 0.0, -1.0])
    e1, e2 = b - a, c - a
    h = np.cross(d, e2)
    det = np.einsum("ij,ij->i", e1, h)
    ok = np.abs(det) > 1e-12
    f = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    s = point - a
    u = f * np.einsum("ij,ij->i", s, h)
    q = np.cross(s, e1)
    v = f * (q @ d)
    t = f * np.einsum("ij,ij->i", e2, q)
    hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 0)
    return float(t[hit].min()) if hit.any() else math.inf


def _check_arrows(data):
    """RF-4: every arrow with its shaft and its head out of every block, and its head or its tail on the surface of its
    own block; or, in the sawtooth of the toppling near the crest, its tail right above its own block (lifted just
    enough to clear the block in front, by less than a tenth of the block)."""

    blocks = {b.key: b for b in data.blocks}
    all_triangles = [_triangles(b.vertices, b.faces) for b in data.blocks]
    count = 0
    for layer in data.arrows:
        own = blocks[layer.block]
        for origin, vector in zip(layer.origins, layer.vectors):
            count += 1
            for fraction in (0.05, 0.2, 0.4, 0.6, 0.8, 0.9, 0.95, 0.99):
                point = origin + fraction * vector
                assert not any(_inside(point, t) for t in all_triangles), (layer.key, fraction)
            tolerance = 1e-6 * _size(own)
            touches = _on_surface(origin + vector, own, tolerance) or _on_surface(origin, own, tolerance)
            assert touches or _drop(origin, _triangles(own.vertices, own.faces)) < 0.1 * _size(own), layer.key
    return count


# ------------------------------------------------------------ T1: a line and a polyhedron


def _cube():
    vertices = np.array([(x, y, z) for x in (0.0, 1.0) for y in (0.0, 1.0) for z in (0.0, 1.0)])
    faces = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
    roles = ("x0", "x1", "y0", "y1", "z0", "z1")
    return geo.Polyhedron(vertices, geo._orient(vertices, faces), roles, np.full(3, 0.5), 1.0)


def test_a_line_crosses_a_cube_where_it_enters_and_where_it_leaves():
    cube = _cube()
    hits = geo.line_hits(cube, np.array([-1.0, 0.5, 0.5]), np.array([1.0, 0.0, 0.0]))
    assert [(round(h.t, 12), h.role, h.entering) for h in hits] == [(1.0, "x0", True), (2.0, "x1", False)]
    assert np.allclose(hits[0].normal, (-1.0, 0.0, 0.0)) and np.allclose(hits[1].point, (1.0, 0.5, 0.5))
    assert geo.line_hits(cube, np.array([-1.0, 2.0, 0.5]), np.array([1.0, 0.0, 0.0])) == []
    assert geo.line_hits(cube, np.array([0.5, 0.5, 2.0]), np.array([1.0, 0.0, 0.0])) == []  # parallel to z1, above


def test_an_arrow_touches_the_block_from_outside_on_its_line_of_action():
    cube = _cube()
    centre = np.full(3, 0.5)
    # pushing towards x1: it enters by x0, which is free, and ends there
    origin, vector = geo.place_arrow(cube, centre, np.array([0.3, 0.0, 0.0]), ("x0",))
    assert np.allclose(origin, (-0.3, 0.5, 0.5)) and np.allclose(vector, (0.3, 0.0, 0.0))
    # pointing out through x0: it enters by x1, which is not free, and leaves by x0: it starts there
    origin, vector = geo.place_arrow(cube, centre, np.array([-0.3, 0.0, 0.0]), ("x0",))
    assert np.allclose(origin, (0.0, 0.5, 0.5)) and np.allclose(vector, (-0.3, 0.0, 0.0))
    # no free face on its line: it ends at its point, as before
    origin, _ = geo.place_arrow(cube, centre, np.array([0.0, 0.3, 0.0]), ("x0",))
    assert np.allclose(origin, (0.5, 0.2, 0.5))
    # a point on a free face, pushing in: it ends at the point
    origin, _ = geo.place_arrow(cube, np.array([0.0, 0.5, 0.5]), np.array([0.2, 0.0, 0.1]), ("x0",))
    assert np.allclose(origin, (-0.2, 0.5, 0.4))


# ------------------------------------------------------------ T2: the arrows of the wedge and the planar block


def test_the_arrows_of_the_wedge_and_the_planar_block_touch_the_slope_face_from_outside():
    loads = Loads(slope_face=PRESSURE.slope_face, seismic=SEISMIC.seismic)
    views = _views(_project(loads=loads))
    for analysis in ("wedge", "planar"):
        row, data = views[analysis]
        assert _check_arrows(data) == 2, analysis  # the pressure and the seismic force
        [layer] = data.arrows
        block = data.blocks[0]
        geometry = slope_geometry(TUTORIAL_1)
        normal, d = geometry.half_spaces["face"]
        normal = np.asarray(normal, dtype=float)
        on_face = lambda p: abs(float(normal @ p) - d) < 1e-6 * _size(block)  # noqa: E731
        pressure, seismic = (np.asarray(row["loads"][k], dtype=float) for k in ("pressure", "seismic"))
        for origin, vector in zip(layer.origins, layer.vectors):
            unit = vector / np.linalg.norm(vector)
            if np.allclose(unit, pressure / np.linalg.norm(pressure)):
                assert on_face(origin + vector), analysis  # it pushes on the face: its head on it
            else:
                assert np.allclose(unit, seismic / np.linalg.norm(seismic))
                assert on_face(origin), analysis  # it pulls the block out of the face: its tail on it


# ------------------------------------------------------------ T3: the plates of the wedge and the planar block


def _plates(layer) -> list:
    """The plates of a layer: seven segments each (four sides, three hatch lines)."""

    assert len(layer.starts) % 7 == 0
    return [(layer.starts[7 * k:7 * k + 7], layer.ends[7 * k:7 * k + 7], layer.colours[7 * k:7 * k + 7])
            for k in range(len(layer.starts) // 7)]


def _plate_centre(starts, ends):
    return np.vstack([starts[:4], ends[:4]]).mean(axis=0)


def test_each_bolt_of_the_wedge_and_the_planar_block_has_a_plate_in_front_of_the_face():
    from ogr_suprablock.gui.views.common import BOLT_COLOURS

    views = _views(_project(support=Support((simple(500.0),), patterns=(PATTERN,))))
    for analysis in ("wedge", "planar"):
        row, data = views[analysis]
        bolts = row["support"]["bolts"]
        block = data.blocks[0]
        layers = {s.key.rsplit(":", 1)[1]: s for s in data.segments}
        plates = _plates(layers["plates"])
        assert len(plates) == len(bolts) == len(layers["bolts"].starts) > 1, analysis
        assert layers["plates"].block == block.key
        triangles = _triangles(block.vertices, block.faces)
        centres = []
        for (starts, ends, colours), bolt in zip(plates, bolts):
            assert set(colours) == {BOLT_COLOURS.get(bolt["failure"], BOLT_COLOURS[""])}
            centre = _plate_centre(starts, ends)
            centres.append(centre)
            assert not _inside(centre, triangles)
            # in front of the face where the head is, by a little: the plate lies on the face
            assert 0.0 < float(np.linalg.norm(centre - np.asarray(bolt["head"]))) < 0.01 * _size(block)
            sides = [float(np.linalg.norm(e - s)) for s, e in zip(starts[:4], ends[:4])]
            assert max(sides) - min(sides) < 1e-9 * _size(block)  # a square
        side = float(np.linalg.norm(plates[0][1][0] - plates[0][0][0]))
        centres = np.array(centres)
        closest = min(float(np.linalg.norm(a - b)) for i, a in enumerate(centres) for b in centres[i + 1:])
        assert side <= 0.6 * closest + 1e-9, analysis  # the plates of a pattern do not touch each other
        assert side <= 0.04 * _size(block) + 1e-9


def test_a_dense_pattern_keeps_every_plate_apart():
    dense = replace(PATTERN, horizontal_spacing=0.5, vertical_spacing=0.5)
    row, data = _views(_project(support=Support((simple(500.0),), patterns=(dense,))))["planar"]
    [plates] = [s for s in data.segments if s.key.endswith(":plates")]
    found = _plates(plates)
    assert len(found) == len(row["support"]["bolts"]) > 100
    side = float(np.linalg.norm(found[0][1][0] - found[0][0][0]))
    centres = np.array([_plate_centre(s, e) for s, e, _ in found])
    gaps = np.linalg.norm(centres[:, None] - centres[None], axis=2) + np.eye(len(centres)) * 1e9
    assert side <= 0.6 * gaps.min() + 1e-9 and side > 0.0


# ------------------------------------------------------------ T4: the shotcrete


def test_the_shotcrete_is_hatched_on_the_face_of_the_wedge_and_the_planar_block():
    views = _views(_project(support=Support(shotcrete=Shotcrete(apply=True))))
    normal, d = slope_geometry(TUTORIAL_1).half_spaces["face"]
    normal = np.asarray(normal, dtype=float)
    for analysis in ("wedge", "planar"):
        row, data = views[analysis]
        assert row["support"]["shotcrete"]["area"] > 0.0
        [hatch] = [s for s in data.segments if s.key.endswith(":shotcrete")]
        block = data.blocks[0]
        assert hatch.block == block.key and len(hatch.starts) > 8, analysis
        size = _size(block)
        for point in np.vstack([hatch.starts, hatch.ends]):
            ahead = float(normal @ point) - d
            assert 0.0 < ahead < 0.01 * size  # in front of the face, by a little
            assert _on_surface(point - ahead * normal, block, 1e-6 * size)  # on the face of the block
        assert _colour("shotcrete") in block.face_colours
    bare = _views(_project())
    for analysis in ("wedge", "planar", "toppling"):
        assert not [s for s in bare[analysis][1].segments if s.key.endswith(":shotcrete")], analysis
    assert not [s for s in views["toppling"][1].segments if s.key.endswith(":shotcrete")]


def _colour(key: str) -> str:
    from ogr_suprablock.core.views.model import default_display

    return default_display()["colours"][key]


# ------------------------------------------------------------ T5: the loads of the toppling


def test_each_load_of_each_toppling_block_is_an_arrow_with_its_block():
    for loads in (PRESSURE, SEISMIC, Loads(point_loads=(PointLoad(225.0, 0.0, 300.0, "upper_face",
                                                                  distance_from_crest=4.0),))):
        row, data = _views(_project(loads=loads))["toppling"]
        expected = {f"toppling:{row['id']}:{b['index']}": len(b["load_forces"]) for b in row["blocks"]
                    if b["load_forces"]}
        assert sum(expected.values()) > 0
        drawn = {layer.block: len(layer.origins) for layer in data.arrows}
        assert drawn == expected
        assert all(layer.colour == _colour("loads") for layer in data.arrows)
        assert _check_arrows(data) == sum(expected.values())


def test_the_toppling_arrows_are_in_the_middle_of_the_blocks_and_scale_with_their_force():
    row, data = _views(_project(loads=SEISMIC))["toppling"]
    geometry = slope_geometry(TUTORIAL_1)
    frame = geo.section_frame(geometry, TUTORIAL_1.origin)
    forces = {f"toppling:{row['id']}:{b['index']}": b["load_forces"] for b in row["blocks"]}
    largest = max(math.hypot(*f["force"]) for found in forces.values() for f in found)
    lengths = []
    for layer in data.arrows:
        [force] = forces[layer.block]
        [origin], [vector] = layer.origins, layer.vectors
        assert abs(float((origin - frame[0]) @ frame[2])) < 1e-9  # in the section, half way along the crest
        expected = np.asarray(force["force"][0]) * frame[1] + np.asarray(force["force"][1]) * np.array([0, 0, 1.0])
        assert np.allclose(vector / np.linalg.norm(vector), expected / np.linalg.norm(expected))
        lengths.append(float(np.linalg.norm(vector)) / math.hypot(*force["force"]))
    assert max(lengths) - min(lengths) < 1e-9 * max(lengths)  # one scale for the whole joint
    assert largest * lengths[0] > 0.0


# ------------------------------------------------------------ T6: the bolts of the toppling


def test_the_bolts_of_a_toppling_joint_end_where_the_section_ends_them_and_have_a_plate():
    project = _project(support=Support((simple(500.0),), patterns=(PATTERN,)))
    row, data = _views(project)["toppling"]
    heads = {f"toppling:{row['id']}:{b['index']}": [f for f in b["bolt_forces"] if f["end"] == "head"]
             for b in row["blocks"]}
    heads = {k: v for k, v in heads.items() if v}
    assert heads
    bolts = {s.block: s for s in data.segments if s.key.endswith(":bolts")}
    plates = {s.block: s for s in data.segments if s.key.endswith(":plates")}
    assert {k: len(v.starts) for k, v in bolts.items()} == {k: len(v) for k, v in heads.items()}
    assert {k: len(v.starts) // 7 for k, v in plates.items()} == {k: len(v) for k, v in heads.items()}
    geometry = slope_geometry(TUTORIAL_1)
    frame = geo.section_frame(geometry, TUTORIAL_1.origin)
    section = toppling_section(project, row)
    toe = np.asarray(geometry.toe, dtype=float)
    ends = sorted((round(b.end[0], 9), round(b.end[1], 9)) for b in section.bolts)
    drawn = []
    blocks = {b.key: b for b in data.blocks}
    for key, layer in bolts.items():
        triangles = _triangles(blocks[key].vertices, blocks[key].faces)
        for start, end in zip(layer.starts, layer.ends):
            relative = end - frame[0]
            # the end in the section frame: x behind the origin, z from its elevation (the section counts from the toe)
            x = float(relative @ frame[1]) - float((toe - frame[0]) @ frame[1])
            z = float(relative[2]) - float(toe[2] - frame[0][2])
            drawn.append((x, z))
            assert not _inside(start, triangles)  # the bolt is drawn from the plate, out of the block
        for starts, ends_, _ in _plates(plates[key]):
            assert not _inside(_plate_centre(starts, ends_), triangles)
    section_ends = sorted((round(x - section.toe[0], 9), round(z - section.toe[1], 9)) for x, z in ends)
    assert np.allclose(sorted(drawn), section_ends, atol=1e-6)
