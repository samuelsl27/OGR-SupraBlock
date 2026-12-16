# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-16: the 2D section with its labels outside the blocks and off each other and off the heads of the arrows
(RF-1, RF-4), its dimension lines out of the blocks (RF-4), its bolts and the level of the water given by an elevation
(RF-2) and a simple outline of the ground with any upper face (RF-3).

The checks are measures of what is painted, independent of the code that places it: the boxes of the labels against
each other, against the blocks and against the heads of the arrows; points along the dimension lines against the
blocks; the edges of the outline of the rock against each other (a simple polygon has no two edges that cross).
"""

from __future__ import annotations

import math
from dataclasses import replace

from _gui import qapp
from PySide6.QtCore import QLineF, QPointF, QRectF
from PySide6.QtGui import QPainterPath, QPolygonF

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import SlopeFace, UpperFace
from ogr_suprablock.core.support.model import Support
from ogr_ui.testing.columns import interface_fonts
from ogr_suprablock.core.views.section2d import block_section, level_in_rock, slope_section, toppling_section
from ogr_suprablock.core.water.model import DRY, ELEVATION, Groundwater, Water

from test_support_forces import PATTERN, simple
from test_water_validation import TUTORIAL_3_WATER
from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

WIDTH, HEIGHT = 730, 800  # the section in the window


def _project(water=None, support=None, slope=TUTORIAL_1):
    project = default_project("metric_kpa").with_section("slope", slope).with_section("joints", TUTORIAL_1_JOINTS)
    if water is not None:
        project = project.with_section("water", water)
    if support is not None:
        project = project.with_section("support", support)
    return project


def _critical(rows):
    return min((r for r in rows if r.get("fs") is not None), key=lambda r: r["fs"])


def _sections(project) -> dict:
    """The section of the critical block of each analysis."""

    results = {k: r.data for k, r in compute(project).items()}
    return {"wedge": block_section(project, "wedge", _critical(results["wedge"]["wedges"])),
            "planar": block_section(project, "planar", _critical(results["planar"]["blocks"])),
            "toppling": toppling_section(project, _critical(results["toppling"]["orientations"]))}


def _view(section, project):
    from ogr_suprablock.gui.views.section_view import SectionView

    qapp()
    view = SectionView()
    view.resize(WIDTH, HEIGHT)
    view.set_section(section, project.section("views").display, lambda v, q: f"{v:.2f}")
    view.render_image(WIDTH, HEIGHT)
    return view


def _blocks(view, section) -> list[QPainterPath]:
    out = []
    for _, outline in section.blocks:
        if outline:
            path = QPainterPath()
            path.addPolygon(QPolygonF([view.to_screen(x, z, WIDTH, HEIGHT) for x, z in outline]))
            path.closeSubpath()
            out.append(path)
    return out


def _distance_to_edges(point: QPointF, path: QPainterPath) -> float:
    polygon = path.toFillPolygon()
    best = math.inf
    for i in range(polygon.size() - 1):
        a, b = polygon.at(i), polygon.at(i + 1)
        dx, dy = b.x() - a.x(), b.y() - a.y()
        t = max(0.0, min(1.0, ((point.x() - a.x()) * dx + (point.y() - a.y()) * dy) / (dx * dx + dy * dy or 1.0)))
        best = min(best, math.hypot(point.x() - a.x() - t * dx, point.y() - a.y() - t * dy))
    return best


def _misplaced(view, section) -> dict:
    """What RF-1 and RF-4 forbid, counted on the last painting of ``view``."""

    labels = view.labels
    blocks = _blocks(view, section)
    bounds = QRectF(0, 0, WIDTH, HEIGHT)
    heads = []
    for _start, _tip, head in view.arrows:
        path = QPainterPath()
        path.addPolygon(head)
        path.closeSubpath()
        heads.append(path)
    inside = 0  # points of the lines and arcs of the dimensions inside a block, more than 1.5 px from its edges
    for line in view.dimension_lines:
        for a, b in zip(line, line[1:]):
            for k in range(1, 10):
                p = QPointF(a.x() + (b.x() - a.x()) * k / 10.0, a.y() + (b.y() - a.y()) * k / 10.0)
                if any(path.contains(p) and _distance_to_edges(p, path) > 1.5 for path in blocks):
                    inside += 1
    return {"overlap": sum(1 for i, a in enumerate(labels) for b in labels[i + 1:] if a.intersects(b)),
            "on_block": sum(1 for r in labels if any(path.intersects(r) for path in blocks)),
            "outside": sum(1 for r in labels if not bounds.contains(r)),
            "head_covered": sum(1 for h in heads if any(h.intersects(r.adjusted(1, 1, -1, -1)) for r in labels)),
            "line_in_block": inside}


def _crossings(points) -> int:
    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def cross(p, q, r, s):
        d1, d2, d3, d4 = side(r, s, p), side(r, s, q), side(p, q, r), side(p, q, s)
        return d1 * d2 < -1e-12 and d3 * d4 < -1e-12

    n = len(points)
    return sum(1 for i in range(n) for j in range(i + 2, n) if not (i == 0 and j == n - 1)
               and cross(points[i], points[(i + 1) % n], points[j], points[(j + 1) % n]))


# ------------------------------------------------------------ the placing alone (T3)


def test_a_label_leaves_a_block_and_a_head_and_says_where_it_belongs_with_a_line():
    from ogr_suprablock.gui.views.section_labels import LabelLayout

    qapp()
    layout = LabelLayout(400, 300)
    layout.add_polygon([(100, 100), (200, 100), (200, 200), (100, 200)])  # a block around the anchor
    box = layout.place(QPointF(185, 150), 60, 16, prefer=(1.0, 0.0), centred=True)
    assert box.left() >= 200.0  # out of it, on the nearest side, the one it prefers
    assert len(layout.leaders) == 1 and layout.leaders[0].p1() == QPointF(185, 150)
    free = layout.place(QPointF(320, 40), 40, 14, centred=True)  # room on its anchor: there, and no line
    assert free.contains(QPointF(320, 40)) and len(layout.leaders) == 1
    again = layout.place(QPointF(320, 40), 40, 14, centred=True)  # the same place is taken: beside it
    assert not again.intersects(free)
    for box in layout.labels:
        assert layout.bounds.contains(box)


def test_a_label_spares_a_shaft_if_there_is_room_and_its_own_line_does_not_count():
    from ogr_suprablock.gui.views.section_labels import LabelLayout

    qapp()
    layout = LabelLayout(400, 300)
    layout.add_line(QPointF(0, 150), QPointF(400, 150))  # a shaft through the anchor
    box = layout.place(QPointF(200, 150), 50, 14, centred=True)
    assert not box.intersects(QRectF(0, 148, 400, 4))
    own = LabelLayout(400, 300)
    own.add_line(QPointF(0, 150), QPointF(400, 150), owner="mine")
    assert own.place(QPointF(200, 150), 50, 14, centred=True, owner="mine").contains(QPointF(200, 150))


def test_in_a_view_with_no_room_a_label_still_goes_somewhere_inside_it():
    from ogr_suprablock.gui.views.section_labels import LabelLayout

    qapp()
    layout = LabelLayout(120, 60)
    layout.add_polygon([(0, 0), (120, 0), (120, 60), (0, 60)])  # all of it a block
    box = layout.place(QPointF(60, 30), 40, 14, centred=True)
    assert box.contains(QPointF(60, 30))  # the place it started from


# ------------------------------------------------------------ the sections of tutorial 1 (T2, T4)


def test_the_labels_of_the_three_sections_leave_the_blocks_the_heads_and_each_other():
    project = _project()
    with interface_fonts():
        for analysis, section in _sections(project).items():
            view = _view(section, project)
            assert len(view.labels) >= 4 and (view.arrows or analysis == "toppling"), analysis
            assert _misplaced(view, section) == {"overlap": 0, "on_block": 0, "outside": 0, "head_covered": 0,
                                                 "line_in_block": 0}, analysis


def test_the_labels_leave_the_blocks_in_spanish_and_with_every_force_and_bolt():
    from ogr_ui.i18n import current_language, set_language

    project = _project(water=TUTORIAL_3_WATER, support=Support((simple(500.0),), patterns=(PATTERN,)))
    before = current_language()
    try:
        set_language("es")
        with interface_fonts():
            for analysis, section in _sections(project).items():
                view = _view(section, project)
                assert _misplaced(view, section) == {"overlap": 0, "on_block": 0, "outside": 0, "head_covered": 0,
                                                     "line_in_block": 0}, analysis
    finally:
        set_language(before)


def test_the_height_of_the_slope_goes_in_front_of_the_toe_and_the_blocks():
    """The lines of a dimension are moved to their left in the frame of the model (RF-4): the height of the slope
    crossed the slope because the view moved it to its right."""

    project = _project()
    for analysis, section in _sections(project).items():
        front = min([section.toe[0], 0.0] + [x for _, o in section.blocks for x, _ in o])
        found = {d.title: d for d in section.dimensions}
        slope = found["Slope Height"]
        # up from the toe, its left is −x: its line at x = toe − offset, 2 m (0.1 H) in front of the front
        assert abs(slope.start[0] - slope.offset - (front - 0.1 * 20.0)) < 1e-9, analysis
        if analysis != "toppling":
            block = found["Wedge Height" if analysis == "wedge" else "Block Height"]
            assert abs(block.start[0] - block.offset - (front - 0.22 * 20.0)) < 1e-9, analysis
        view = _view(section, project)
        x = view.to_screen(slope.start[0] - slope.offset, 0.0, WIDTH, HEIGHT).x()
        assert any(len(line) == 2 and abs(line[0].x() - x) < 0.5 and abs(line[1].x() - x) < 0.5
                   for line in view.dimension_lines), analysis  # the view draws it there


def test_each_angle_is_drawn_at_its_vertex_with_its_two_sides():
    project = _project()
    section = _sections(project)["toppling"]
    angles = {d.title: d for d in section.dimensions if d.kind == "angle"}
    assert {"Slope Angle", "Block Base Angle", "Overall Base Inclination"} <= set(angles)
    for dim in angles.values():
        assert dim.start == section.toe  # the overall base was drawn 0.35 H in front of its vertex
        assert abs(dim.to_angle - dim.from_angle - dim.value) < 1e-9
    from ogr_suprablock.gui.views.section_view import ARC_RADIUS, ARC_SIDE

    view = _view(section, project)
    vertex = view.to_screen(*section.toe, WIDTH, HEIGHT)
    for dim in angles.values():
        for side in (dim.from_angle, dim.to_angle):
            reach = ARC_RADIUS * dim.radius + ARC_SIDE
            tip = QPointF(vertex.x() + reach * math.cos(math.radians(side)),
                          vertex.y() - reach * math.sin(math.radians(side)))
            assert any(len(line) == 2 and line[0] == vertex and QLineF(line[1], tip).length() < 1e-6
                       for line in view.dimension_lines), (dim.title, side)


# ------------------------------------------------------------ the ground (T1)


def test_the_ground_is_a_simple_outline_with_any_upper_face_and_any_slope_face():
    """RF-3: upper faces from 85° down into the slope to 85° up, faces from 30° to 120° (overhanging). An overhanging
    face under an upper face that goes down into the slope more steeply than the face leans out is no slope (the upper
    face passes under the toe): it is left out."""

    tried = overhanging_tried = 0
    for face_angle in (30.0, 50.0, 70.0, 89.0, 100.0, 120.0):
        overhanging = face_angle > 90.0
        face = SlopeFace(180.0 - face_angle if overhanging else face_angle, 180.0, 20.0, overhanging, True, 50.0)
        for upper in range(-85, 90, 5):
            # dipping the way the face dips it rises behind the crest; the other way it goes down into the slope
            upper_face = UpperFace(abs(float(upper)), 180.0 if upper >= 0 else 0.0, True, 7.5)
            slope = replace(TUTORIAL_1, face=face, upper_face=upper_face)
            geometry = slope_geometry(slope)
            if geometry.problems:
                continue
            f, u = geometry.face_angle, geometry.upper_angle
            if f > 90.0 and u < 0.0 and -u > 180.0 - f:
                continue
            section = slope_section(_project(slope=slope))
            assert section.rock and _crossings(section.rock) == 0, (f, u)
            tried += 1
            overhanging_tried += f > 90.0
    assert tried > 150 and overhanging_tried > 30


def test_an_upper_face_going_down_into_the_slope_stops_at_the_toe_and_goes_on_level():
    slope = replace(TUTORIAL_1, upper_face=UpperFace(81.0, 45.0 + 180.0, True, 7.5))  # VT_12: 81° into the slope
    section = slope_section(_project(slope=slope))
    toe_z = section.toe[1]
    assert _crossings(section.rock) == 0
    assert section.profile[-1][1] == toe_z and section.profile[-2][1] == toe_z
    x0, z0, x1, z1 = section.extent
    assert z0 > toe_z - 0.5 * 20.0 and x1 - x0 < 6.0 * 20.0  # it does not reach far down nor far back


# ------------------------------------------------------------ the bolts and the water (T5, T6)


def test_the_bolts_of_a_wedge_and_a_planar_block_are_drawn_from_head_to_end():
    project = _project(support=Support((simple(500.0),), patterns=(PATTERN,)))
    results = {k: r.data for k, r in compute(project).items()}
    for analysis, key in (("wedge", "wedges"), ("planar", "blocks")):
        row = _critical(results[analysis][key])
        bolts = row["support"]["bolts"]
        assert bolts, analysis
        section = block_section(project, analysis, row)
        assert len(section.bolts) == len(bolts)
        first, drawn = bolts[0], section.bolts[0]
        length = math.hypot(drawn.end[0] - drawn.head[0], drawn.end[1] - drawn.head[1])
        d, back = first["direction"], slope_geometry(TUTORIAL_1).back_vector
        across = d[0] * back[0] + d[1] * back[1]  # its projection on the section: behind the crest and up
        assert abs(length - first["length"] * math.hypot(across, d[2])) < 1e-9 * first["length"], analysis
        assert drawn.failure == first["failure"]
        view = _view(section, project)
        assert len(view.drawn_bolts) == len(bolts)


def test_the_bolts_of_a_toppling_joint_are_drawn_as_many_as_their_forces_at_the_head():
    project = _project(support=Support((simple(500.0),), patterns=(PATTERN,)))
    orientation = _critical(compute(project)["toppling"].data["orientations"])
    heads = [f for b in orientation["blocks"] for f in b.get("bolt_forces", ()) if f["end"] == "head"]
    assert heads
    section = toppling_section(project, orientation)
    assert len(section.bolts) == len(heads)
    for bolt in section.bolts:
        length = math.hypot(bolt.end[0] - bolt.head[0], bolt.end[1] - bolt.head[1])
        assert 0.0 < length <= PATTERN.length + 1e-9
        assert bolt.end[0] > bolt.head[0]  # into the slope
    assert len(_view(section, project).drawn_bolts) == len(heads)


def test_block_view_gives_the_bolts_and_the_level():
    workspace = Workspace()
    water = replace(TUTORIAL_3_WATER, groundwater=replace(TUTORIAL_3_WATER.groundwater, method=ELEVATION))
    project = _project(water=water, support=Support((simple(500.0),), patterns=(PATTERN,)))
    found = workspace.add(Document(project))
    call(workspace, "compute", project_id=found)
    view = call(workspace, "block_view", project_id=found, analysis="wedge")
    assert view["section"]["bolts"] and view["section"]["water_level"]
    assert all(set(b) == {"head", "end", "failure"} for b in view["section"]["bolts"])


def test_the_level_of_the_water_by_elevation_is_drawn_inside_the_rock_only():
    water = Water(groundwater=Groundwater(ELEVATION, -5.0, 9.81, 1.0))
    project = _project(water=water)
    for analysis, section in _sections(project).items():
        assert section.water_level, analysis
        for (xa, za), (xb, zb) in section.water_level:
            assert za == zb == -5.0
            # inside the rock: the middle of each piece is inside, its ends on the outline
            path = QPainterPath()
            path.addPolygon(QPolygonF([QPointF(x, z) for x, z in section.rock]))
            path.closeSubpath()
            assert path.contains(QPointF((xa + xb) / 2.0, za))
        # in front of the face the level is in the air: not drawn there
        face_x = section.toe[0] * 5.0 / 20.0  # the face at −5 m, tutorial 1: crest at 0, toe at −20 m
        assert min(x for piece in section.water_level for x, _ in piece) >= face_x - 1e-6
        view = _view(section, project)
        assert len(view.drawn_water) == len(section.water_level)
    dry = _sections(_project())["planar"]
    assert not dry.water_level


def test_level_in_rock_takes_the_pieces_inside_a_polygon_by_pairs():
    square = ((0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (5.0, 2.0), (0.0, 10.0))  # a notch from above down to z = 2
    assert level_in_rock(square, 5.0) == (((0.0, 5.0), (3.125, 5.0)), ((6.875, 5.0), (10.0, 5.0)))
    assert level_in_rock(square, 1.0) == (((0.0, 1.0), (10.0, 1.0)),)
    assert level_in_rock(square, 12.0) == ()


def test_a_phreatic_surface_the_method_does_not_use_is_drawn_thin_and_none_takes_the_view_away():
    used = _sections(_project(water=TUTORIAL_3_WATER))["planar"]
    assert used.phreatic_used and used.phreatic
    unused_water = replace(TUTORIAL_3_WATER, groundwater=replace(TUTORIAL_3_WATER.groundwater, method=DRY))
    unused = _sections(_project(water=unused_water))["planar"]
    assert not unused.phreatic_used and unused.phreatic
    long = replace(TUTORIAL_3_WATER, phreatic_surface=((-100.0, -5.0), (100.0, -6.0)))  # 200 m for a 20 m slope
    near = _sections(_project(water=long))["planar"]
    assert near.extent == used.extent
    assert near.phreatic[0][0] == near.profile[0][0] and near.phreatic[-1][0] == near.profile[-1][0]
    # what the thin one looks like: fewer pixels of the colour of the surface than the one used
    from PySide6.QtGui import QColor

    colour = QColor(default_project("metric_kpa").section("views").display["colours"]["phreatic_surface"])

    def blue(section) -> int:
        image = _view(section, _project()).render_image(WIDTH, HEIGHT)
        count = 0
        for y in range(HEIGHT):
            for x in range(WIDTH):
                c = image.pixelColor(x, y)
                count += abs(c.red() - colour.red()) + abs(c.green() - colour.green()) + \
                    abs(c.blue() - colour.blue()) < 90
        return count

    assert blue(unused) < blue(used)
