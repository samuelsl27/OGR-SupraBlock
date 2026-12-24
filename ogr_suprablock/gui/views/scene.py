# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""From the block in view to what the 3D view of OGR-CoreBlock 015 draws (spec 010, RF-2, RF-6, RF-7, RF-27, RF-28).

The slope translucent, the block opaque with its colour (its sliding joints in the colour of the failure plane, its
shotcrete in grey and hatched) or the toppling blocks in the colours of their modes with their letters, the water (the
phreatic surface and the ponded water, translucent), the arrows of the loads touching each block from outside, the
bolts in the colour of their property, thicker along their bonded length, with a plate at the head and, when asked for,
their force diagrams in the colours of the failure modes (R02-11), and the water contours on the faces, as the display
options say (review R01-17: the loads and bolts of the toppling, the plates, the hatch and where the arrows go).
Imports VTK (through ``ogr_coreblock.ui.view3d``): only the background loader of :mod:`.controller` imports this module
first.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from ogr_coreblock.ui.view3d import Arrows3D, Block3D, ScalarField3D, Segments3D, Surface3D, View3DData
from ogr_ui.contours import ContourSettings
from ogr_ui.i18n import tr

from ogr_suprablock.core.support.diagram import BoltDrawing
from ogr_suprablock.core.views import geometry as geo
from ogr_suprablock.core.views.geometry import slope_geometry
from ogr_suprablock.gui.views.common import BOLT_COLOURS, MODE_COLOURS, is_dry, mode_letter, mode_name


def block_key(analysis: str, block_id) -> str:
    return f"{analysis}:{block_id}"


def _surface(key: str, name: str, solid: geo.Polyhedron, colour: str, opacity=None):
    if solid.empty:
        return None
    return Surface3D(key, name, solid.vertices, solid.faces, colour, opacity)


def water_pressure_faces(project, solid: geo.Polyhedron) -> np.ndarray | None:
    """The mean pressure of the water on each face of ``solid`` (RF-28): the groundwater on the joints and the crack,
    the ponded water on the free faces (spec 007, ``pressure_at``), kPa; None when the model is dry."""

    from ogr_suprablock.core.water.pressure import pressure_at

    slope = project.section("slope")
    water = project.section("water")
    found = pressure_at(water, slope, slope_geometry(slope), solid.vertices)
    ground, ponded = found["groundwater"], found["ponded"]
    if ground is None and ponded is None:
        return None
    values = []
    for polygon, role in zip(solid.faces, solid.roles):
        free = role in ("face", "upper_face")
        source = ponded if free else ground
        values.append(float(np.mean(source[list(polygon)])) if source is not None else 0.0)
    return np.array(values)


def build(project, analysis: str, row, views, title: str = "", tip: str = "", solid=None) -> View3DData:
    """What the view of ``analysis`` draws with ``row`` in view (None: the slope alone, with ``title`` saying why);
    ``solid``: the polyhedron of a wedge or planar block already built (the section uses the same one)."""

    slope = project.section("slope")
    geometry = slope_geometry(slope)
    if geometry.problems:
        return View3DData(title=title)
    options3d = views.display["view3d"]
    colours = views.display["colours"]
    blocks, surfaces, segments, arrows, fields = [], [], [], [], []
    points = None
    if row is not None and analysis in ("wedge", "planar"):
        if solid is None:
            solid = geo.wedge_polyhedron(project, row) if analysis == "wedge" else geo.planar_polyhedron(project, row)
        if not solid.empty:
            points = solid.vertices
            sliding = set(row.get("sliding_on") or ())
            if analysis == "planar":
                sliding = {"joint"}
            shotcrete = bool(row.get("support", {}).get("shotcrete", {}).get("area", 0.0))
            face_colours = []
            for role in solid.roles:
                if role in sliding:
                    face_colours.append(colours["plane"])
                elif role == "face" and shotcrete:
                    face_colours.append(colours["shotcrete"])
                else:
                    face_colours.append(colours["block"])
            key = block_key(analysis, row["id"])
            blocks.append(Block3D(key, str(row["id"]), solid.vertices, solid.faces, colours["block"],
                                  tuple(face_colours), geo.sliding_vector(row), tip, draggable=True))
            segments += _bolts(project, key, row, solid, bool(views.display["results"]["force_diagrams"]))
            if shotcrete:
                segments += _shotcrete(key, solid, colours["shotcrete"])
            arrows += _loads(key, row, solid, colours["loads"])
            if options3d["water_contours"] and not is_dry(project):
                values = water_pressure_faces(project, solid)
                if values is not None:
                    from ogr_coreblock.units import Quantity
                    from ogr_coreblock.units.convert import from_internal

                    from ogr_suprablock.api import units as unit_systems

                    system = unit_systems.system(project.units)
                    values = np.asarray(from_internal(values, Quantity.STRESS, system), dtype=float)
                    unit = system.symbol(Quantity.STRESS)
                    settings = ContourSettings.from_dict(dict(views.display["contours"])) if views.display["contours"] \
                        else ContourSettings.automatic("water_pressure")
                    if settings.auto_range:
                        settings.fit_to(values.tolist(), percentile=1.0)
                    fields.append(ScalarField3D(f"{key}:water", tr("Water pressure"), key, values, "face", settings,
                                                tr("Water pressure ({unit})").format(unit=unit)))
    elif row is not None and analysis == "toppling":
        found = geo.toppling_blocks(project, row)
        if found:
            points = np.vstack([b.polyhedron.vertices for b in found])
        keys = []
        for item in found:
            key = f"toppling:{row['id']}:{item.index}"
            keys.append(key)
            blocks.append(Block3D(key, mode_letter(item.mode), item.polyhedron.vertices, item.polyhedron.faces,
                                  colours[MODE_COLOURS.get(item.mode, "toppling_stable")], None, item.direction,
                                  tr("Block {index}: {mode}").format(index=item.index, mode=mode_name(item.mode)),
                                  draggable=item.direction is not None))
        # review R01-17, RF-1: the loads and the bolts of each block, with it (they move with it when separated)
        for k, origins, vectors in geo.toppling_arrows(project, row, found):
            arrows.append(Arrows3D(f"{keys[k]}:loads", tr("Loads"), origins, vectors, colours["loads"], keys[k]))
        segments += _toppling_bolts(project, row, found, keys, bool(views.display["results"]["force_diagrams"]))
    if analysis != "toppling" or options3d["toppling_slope"] or row is None:
        rock = geo.slope_polyhedron(project, points)
        found = _surface("slope", tr("Slope"), rock, colours["slope"], float(options3d["slope_opacity"]))
        if found is not None:
            surfaces.append(found)
    around = geo.Polyhedron(points, (), ()) if points is not None else None
    if options3d["phreatic_surface"]:
        found = _surface("phreatic", tr("Phreatic surface"), geo.phreatic_sheet(project, around),
                         colours["phreatic_surface"], 0.35)
        if found is not None:
            surfaces.append(found)
    if options3d["ponded_water"]:
        found = _surface("ponded", tr("Ponded water"), geo.ponded_sheet(project), colours["ponded_water"], 0.4)
        if found is not None:
            surfaces.append(found)
    front = (float(geometry.facing) + 180.0) % 360.0
    return View3DData(tuple(blocks), tuple(surfaces), tuple(segments), tuple(arrows), tuple(fields), front, title)


#: the widths of a bolt, of its bonded length and of the lines of its force diagram (px)
BOLT_WIDTH, BONDED_WIDTH, DIAGRAM_WIDTH = 3.0, 7.0, 1.5


def _bonded(key: str, name: str, drawing: BoltDrawing, bolts) -> list:
    """The bonded length of each of ``bolts`` (property, end, direction, length), thicker over it (R02-11, RF-2), in a
    layer of its own; none without a bonded bolt."""

    found = [(e - d * drawing.bonded(p, n), e, drawing.colour(p, BOLT_COLOURS[""])) for p, e, d, n in bolts
             if drawing.bonded(p, n) > 0.0]
    if not found:
        return []
    starts, ends, colours = zip(*found)
    return [Segments3D(f"{key}:bonded", name, np.array(starts), np.array(ends), colours, BONDED_WIDTH, key)]


def _diagrams(key: str, drawing: BoltDrawing, bolts, scale: float, total: int) -> list:
    """The force diagrams of ``bolts`` (property, end, direction, length), ``scale`` m per kN (R02-11, RF-1), as lines
    tied to their block: the surfaces of the common view are the surroundings, which do not move with a block.
    ``total``: the bolts of the view."""

    starts, ends, colours = [], [], []
    for p, e, d, n in bolts:
        for s, t, failure in geo.diagram_lines(drawing.pieces(p, n), e, d, n, scale, total):
            starts.append(s)
            ends.append(t)
            colours += [BOLT_COLOURS[failure]] * len(s)
    if not starts:
        return []
    return [Segments3D(f"{key}:diagrams", tr("Force diagrams"), np.vstack(starts), np.vstack(ends), tuple(colours),
                       DIAGRAM_WIDTH, key)]


@dataclass(frozen=True)
class BoltSegments(Segments3D):
    """The bolts of a block, with the pattern or spot bolt each is of (``pattern:1``; R02-17, RF-3). They are not
    ``pickable``: a click and a drag on them stay those of the block."""

    sources: tuple = ()


def _bolt_layer(project, key: str, starts, ends, colours, bolts) -> BoltSegments:
    """The layer of ``bolts`` (source, property, length), each saying what it is under the pointer (R02-17, RF-3b)."""

    from ogr_coreblock.units import Quantity

    from ogr_suprablock.gui.slope_dialogs import units_of

    units, support = units_of(project.units), project.section("support")
    tips = []
    for source, property_, length in bolts:
        kind, _, number = source.partition(":")
        prop = support.property(property_)
        name = tr("Pattern {number}") if kind == "pattern" else tr("Spot bolt {number}")
        tips.append(tr("{bolt} — {property}, {length}; double-click to edit it").format(
            bolt=name.format(number=number), property=prop.name if prop is not None else property_,
            length=units.text(length, Quantity.LENGTH)))
    return BoltSegments(f"{key}:bolts", tr("Bolts"), starts, ends, tuple(colours), BOLT_WIDTH, key, tips=tuple(tips),
                        sources=tuple(source for source, _p, _n in bolts))


def _bolts(project, key: str, row, solid: geo.Polyhedron, diagrams: bool) -> list:
    """The bolts of a wedge or a planar block from their head (spec 009), in the colour of their property (R02-11,
    RF-2), and a plate at the head of each in the plane of the face (review R01-17, RF-2), in a layer of its own: the
    indices of the bolts do not change. With ``diagrams``, their force diagrams (R02-11, RF-1)."""

    bolts = row.get("support", {}).get("bolts", ())
    if not bolts:
        return []
    starts = np.array([b["head"] for b in bolts], dtype=float)
    ends = np.array([np.asarray(b["head"]) + np.asarray(b["direction"]) * float(b["length"]) for b in bolts])
    drawing = BoltDrawing(project)
    colours = tuple(drawing.colour(b.get("property", ""), BOLT_COLOURS[""]) for b in bolts)
    drawn = [(b.get("property", ""), end, np.asarray(b["direction"], dtype=float), float(b["length"]))
             for b, end in zip(bolts, ends)]
    side = geo.plate_side([geo.block_size(solid)], starts)
    plate_starts, plate_ends, plate_colours = [], [], []
    for head, bolt, colour in zip(starts, bolts, colours):
        _anchor, s, e = geo.bolt_plate(solid, head, bolt["direction"], side)
        plate_starts.append(s)
        plate_ends.append(e)
        plate_colours += [colour] * len(s)
    out = [_bolt_layer(project, key, starts, ends, colours,
                       [(b.get("source", ""), b.get("property", ""), float(b["length"])) for b in bolts]),
           Segments3D(f"{key}:plates", tr("Bolt plates"), np.vstack(plate_starts), np.vstack(plate_ends),
                      tuple(plate_colours), 2.5, key)]
    out += _bonded(key, tr("Bonded length"), drawing, drawn)
    largest = drawing.largest((p, n) for p, _e, _d, n in drawn) if diagrams else 0.0
    if largest > 0.0:
        out += _diagrams(key, drawing, drawn, geo.diagram_height([geo.block_size(solid)], starts) / largest, len(drawn))
    return out


def _toppling_bolts(project, row, found, keys: list, diagrams: bool) -> list:
    """The bolts of a toppling joint (review R01-17, RF-1, RF-2): from the plate to the end of each, with its block,
    in the colour of their property and, with ``diagrams``, with their force diagrams (R02-11, RF-1, RF-2)."""

    by_block: dict[int, list] = {}
    drawn = geo.toppling_bolts(project, row, found)
    for bolt in drawn:
        by_block.setdefault(bolt.block, []).append(bolt)
    out = []
    drawing = BoltDrawing(project)
    largest = drawing.largest((b.property, b.length) for b in drawn) if diagrams else 0.0
    scale = 0.0
    if largest > 0.0:
        scale = geo.diagram_height([geo.block_size(found[k].polyhedron) for k in by_block],
                                   [b.end - b.direction * b.length for b in drawn]) / largest
    for k, bolts in sorted(by_block.items()):
        key = keys[k]
        colours = [drawing.colour(b.property, BOLT_COLOURS[""]) for b in bolts]
        out.append(_bolt_layer(project, key, np.array([b.start for b in bolts]), np.array([b.end for b in bolts]),
                               colours, [(b.source, b.property, b.length) for b in bolts]))
        out.append(Segments3D(f"{key}:plates", tr("Bolt plates"), np.vstack([b.plate_starts for b in bolts]),
                              np.vstack([b.plate_ends for b in bolts]),
                              tuple(c for c, b in zip(colours, bolts) for _ in b.plate_starts), 2.5, key))
        lines = [(b.property, b.end, b.direction, b.length) for b in bolts]
        out += _bonded(key, tr("Bonded length"), drawing, lines)
        if scale > 0.0:
            out += _diagrams(key, drawing, lines, scale, len(drawn))
    return out


def _shotcrete(key: str, solid: geo.Polyhedron, colour: str) -> list:
    """The shotcrete of a wedge or a planar block hatched on its slope face (review R01-17, RF-3, decision 8): the face
    takes the colour of the shotcrete and, in front of it, a hatch every 1/20 of the block in that colour half
    darkened, which reads apart from the translucent rock that shares the plane of the face."""

    starts, ends = geo.hatch(solid, "face", geo.block_size(solid) / 20.0)
    if not len(starts):
        return []
    return [Segments3D(f"{key}:shotcrete", tr("Shotcrete"), starts, ends, _darker(colour), 1.5, key)]


def _darker(colour: str, keep: float = 0.5) -> str:
    """``colour`` (#rrggbb) mixed with black: ``keep`` of each channel."""

    channels = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c * keep):02x}" for c in channels)


def _loads(key: str, row, solid: geo.Polyhedron, colour: str) -> list:
    """The design forces of the loads on the block (spec 008) as arrows, the largest one a third of the size of the
    block long, each on its line of action through the centre of gravity touching the block from outside (review
    R01-17, RF-4): ending where it enters by the slope face or the upper face, or starting where it leaves by one."""

    loads = row.get("loads", {})
    vectors = [np.asarray(loads.get(k, (0.0, 0.0, 0.0)), dtype=float) for k in ("pressure", "passive", "point_loads",
                                                                                "seismic")]
    vectors = [v for v in vectors if np.linalg.norm(v) > 0.0]
    if not vectors:
        return []
    size = float(np.linalg.norm(solid.vertices.max(axis=0) - solid.vertices.min(axis=0)))
    largest = max(np.linalg.norm(v) for v in vectors)
    scaled = np.array([v / largest * size / 3.0 for v in vectors])
    placed = [geo.place_arrow(solid, solid.centroid, v, geo.FREE_BLOCK) for v in scaled]
    origins = np.array([o for o, _ in placed])
    return [Arrows3D(f"{key}:loads", tr("Loads"), origins, scaled, colour, key)]
