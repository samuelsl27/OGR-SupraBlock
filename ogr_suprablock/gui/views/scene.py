# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""From the block in view to what the 3D view of OGR-CoreBlock 015 draws (spec 010, RF-2, RF-6, RF-7, RF-27, RF-28).

The slope translucent, the block opaque with its colour (its sliding joints in the colour of the failure plane, its
shotcrete in grey and hatched) or the toppling blocks in the colours of their modes with their letters, the water (the
phreatic surface and the ponded water, translucent), the arrows of the loads touching each block from outside, the
bolts coloured by their failure mode with a plate at the head, and the water contours on the faces, as the display
options say (review R01-17: the loads and bolts of the toppling, the plates, the hatch and where the arrows go).
Imports VTK (through ``ogr_coreblock.ui.view3d``): only the background loader of :mod:`.controller` imports this module
first.
"""

from __future__ import annotations

import numpy as np
from ogr_coreblock.ui.view3d import Arrows3D, Block3D, ScalarField3D, Segments3D, Surface3D, View3DData
from ogr_ui.contours import ContourSettings
from ogr_ui.i18n import tr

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
            segments += _bolts(key, row, solid)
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
        segments += _toppling_bolts(project, row, found, keys)
    gap = _gap(project, points)
    if analysis != "toppling" or options3d["toppling_slope"] or row is None:
        rock = geo.slope_polyhedron(project, points, inset=gap)
        found = _surface("slope", tr("Slope"), rock, colours["slope"], float(options3d["slope_opacity"]))
        if found is not None:
            surfaces.append(found)
    around = geo.Polyhedron(points, (), ()) if points is not None else None
    if options3d["phreatic_surface"]:
        found = _surface("phreatic", tr("Phreatic surface"), geo.phreatic_sheet(project, around, drop=gap),
                         colours["phreatic_surface"], 0.35)
        if found is not None:
            surfaces.append(found)
    if options3d["ponded_water"]:
        found = _surface("ponded", tr("Ponded water"), geo.ponded_sheet(project), colours["ponded_water"], 0.4)
        if found is not None:
            surfaces.append(found)
    front = (float(geometry.facing) + 180.0) % 360.0
    return View3DData(tuple(blocks), tuple(surfaces), tuple(segments), tuple(arrows), tuple(fields), front, title)


#: review R01-38: the share of the diagonal of the drawn rock by which its face and its upper face are drawn inside it,
#: and the phreatic surface lower. Where a face of a block lies in one of those planes, the view of OGR-CoreBlock 015
#: ties their depths (it offsets every polygon alike) and the translucent rock veils the block in some pixels and not
#: in others; set back, the block is in front. Relative, as the precision of the depths is (the view fits its clipping
#: planes to what it holds); measured, 1/5000 already clears the faces at 1 to 1000 m; less than a pixel in a view of
#: the whole rock. A compensation: it goes, back to 0, with the tag of OGR-CoreBlock that draws the surroundings behind
#: the blocks (the request of R01-38); the computation, the 2D section and the export keep the exact geometry.
GAP = 1e-3


def _gap(project, points) -> float:
    """The gap of :data:`GAP` (m) for the rock drawn round ``points``; 0 without a rock."""

    rock = geo.slope_polyhedron(project, points)
    if rock.empty:
        return 0.0
    return GAP * float(np.linalg.norm(rock.vertices.max(axis=0) - rock.vertices.min(axis=0)))


def _bolts(key: str, row, solid: geo.Polyhedron) -> list:
    """The bolts of a wedge or a planar block from their head (spec 009), coloured by their failure mode, and a plate
    at the head of each in the plane of the face (review R01-17, RF-2), in a layer of its own: the indices of the
    bolts do not change."""

    bolts = row.get("support", {}).get("bolts", ())
    if not bolts:
        return []
    starts = np.array([b["head"] for b in bolts], dtype=float)
    ends = np.array([np.asarray(b["head"]) + np.asarray(b["direction"]) * float(b["length"]) for b in bolts])
    colours = tuple(BOLT_COLOURS.get(b.get("failure", ""), BOLT_COLOURS[""]) for b in bolts)
    side = geo.plate_side([geo.block_size(solid)], starts)
    plate_starts, plate_ends, plate_colours = [], [], []
    for head, bolt, colour in zip(starts, bolts, colours):
        _anchor, s, e = geo.bolt_plate(solid, head, bolt["direction"], side)
        plate_starts.append(s)
        plate_ends.append(e)
        plate_colours += [colour] * len(s)
    return [Segments3D(f"{key}:bolts", tr("Bolts"), starts, ends, colours, 3.0, key),
            Segments3D(f"{key}:plates", tr("Bolt plates"), np.vstack(plate_starts), np.vstack(plate_ends),
                       tuple(plate_colours), 2.5, key)]


def _toppling_bolts(project, row, found, keys: list) -> list:
    """The bolts of a toppling joint (review R01-17, RF-1, RF-2): from the plate to the end of each, with its block,
    in the colour of a bolt with no failure mode (the toppling gives none)."""

    by_block: dict[int, list] = {}
    for bolt in geo.toppling_bolts(project, row, found):
        by_block.setdefault(bolt.block, []).append(bolt)
    out = []
    colour = BOLT_COLOURS[""]
    for k, bolts in sorted(by_block.items()):
        key = keys[k]
        out.append(Segments3D(f"{key}:bolts", tr("Bolts"), np.array([b.start for b in bolts]),
                              np.array([b.end for b in bolts]), colour, 3.0, key))
        out.append(Segments3D(f"{key}:plates", tr("Bolt plates"), np.vstack([b.plate_starts for b in bolts]),
                              np.vstack([b.plate_ends for b in bolts]), colour, 2.5, key))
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
