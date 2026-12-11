# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""From the block in view to what the 3D view of OGR-CoreBlock 015 draws (spec 010, RF-2, RF-6, RF-7, RF-27, RF-28).

The slope translucent, the block opaque with its colour (its sliding joints in the colour of the failure plane, its
shotcrete in grey) or the toppling blocks in the colours of their modes with their letters, the water (the phreatic
surface and the ponded water, translucent), the arrows of the loads, the bolts coloured by their failure mode, and the
water contours on the faces, as the display options say. Imports VTK (through ``ogr_coreblock.ui.view3d``): only the
background loader of :mod:`.controller` imports this module first.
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
            segments += _bolts(key, row)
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
        for item in found:
            key = f"toppling:{row['id']}:{item.index}"
            blocks.append(Block3D(key, mode_letter(item.mode), item.polyhedron.vertices, item.polyhedron.faces,
                                  colours[MODE_COLOURS.get(item.mode, "toppling_stable")], None, item.direction,
                                  tr("Block {index}: {mode}").format(index=item.index, mode=mode_name(item.mode)),
                                  draggable=item.direction is not None))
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


def _bolts(key: str, row) -> list:
    bolts = row.get("support", {}).get("bolts", ())
    if not bolts:
        return []
    starts = np.array([b["head"] for b in bolts], dtype=float)
    ends = np.array([np.asarray(b["head"]) + np.asarray(b["direction"]) * float(b["length"]) for b in bolts])
    colours = tuple(BOLT_COLOURS.get(b.get("failure", ""), BOLT_COLOURS[""]) for b in bolts)
    return [Segments3D(f"{key}:bolts", tr("Bolts"), starts, ends, colours, 3.0, key)]


def _loads(key: str, row, solid: geo.Polyhedron, colour: str) -> list:
    """The design forces of the loads on the block (spec 008) as arrows to its centre of gravity, the largest one a
    third of the size of the block long."""

    loads = row.get("loads", {})
    vectors = [np.asarray(loads.get(k, (0.0, 0.0, 0.0)), dtype=float) for k in ("pressure", "passive", "point_loads",
                                                                                "seismic")]
    vectors = [v for v in vectors if np.linalg.norm(v) > 0.0]
    if not vectors:
        return []
    size = float(np.linalg.norm(solid.vertices.max(axis=0) - solid.vertices.min(axis=0)))
    largest = max(np.linalg.norm(v) for v in vectors)
    scaled = np.array([v / largest * size / 3.0 for v in vectors])
    origins = np.array([solid.centroid - v for v in scaled])
    return [Arrows3D(f"{key}:loads", tr("Loads"), origins, scaled, colour, key)]
