# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The 3D geometry of a project to DXF or OBJ (spec 016, RF-12; plan, «Geometría 3D»; decisions 1 and 8).

The pieces are those the 3D views draw (spec 010, ``core.views.geometry``): the slope cut around the blocks, the block
in view of each active failure (or every block of its filtered table), the faces of each block on its joints (the
joints cut by the block), the phreatic surface and the bolts of the blocks exported. Each piece is a layer (DXF) or a
group (OBJ) with a name of letters, digits and «_» (R12 allows no more), in English: they are data of the file, as the
keys of the project file.

DXF: release 12 (AC1009), ASCII, the layers in the LAYER table, each polygon a ``3DFACE`` (three or four corners; a face
with more is written as a fan of triangles: the faces are convex) and each bolt a ``LINE``. OBJ (Wavefront): ``o``
per piece, ``v`` and ``f`` (polygons as they are, indices from 1). Coordinates in the length unit of the project (B12),
which a comment of each file names. Both are written with the standard library (the owner's choice).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Sequence

import numpy as np
from ogr_coreblock.units import Quantity
from ogr_coreblock.units.convert import from_internal

from ogr_suprablock.api import units as unit_systems

#: the roles of a face of a block that are joints (the others are the slope face, the upper face, the bench and the
#: lateral planes): those of the wedge and the planar block, and the toppling joints in front of and behind a toppling
#: block and its base (spec 006)
JOINT_ROLES = ("joint_1", "joint_2", "joint", "tension_crack", "basal", "front", "rear", "base")
#: colours of the DXF layers (AutoCAD Colour Index)
_COLOURS = {"SLOPE": 8, "PHREATIC": 5, "BOLTS": 1, "WEDGE": 30, "PLANAR": 40, "TOPPLING": 140}


@dataclass
class Piece:
    """A named piece: polygons (lists of 3D points) and segments (pairs of 3D points), internal units."""

    name: str
    polygons: list = field(default_factory=list)
    segments: list = field(default_factory=list)


def _layer_name(*parts) -> str:
    text = "_".join(str(p) for p in parts if str(p) != "").upper()
    return "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in text)


def _add_solid(pieces: dict, base: str, polyhedron) -> None:
    """The faces of ``polyhedron`` in the piece ``base``, those on a joint in ``base_<ROLE>``."""

    vertices = np.asarray(polyhedron.vertices, dtype=float)
    for polygon, role in zip(polyhedron.faces, polyhedron.roles):
        name = _layer_name(base, role) if role in JOINT_ROLES else base
        pieces.setdefault(name, Piece(name)).polygons.append(vertices[list(polygon)])


def _bolts(pieces: dict, row: Mapping, name: str = "BOLTS") -> None:
    for bolt in (row.get("support") or {}).get("bolts", ()) or ():
        head = np.asarray(bolt["head"], dtype=float)
        end = head + np.asarray(bolt["direction"], dtype=float) * float(bolt["length"])
        pieces.setdefault(name, Piece(name)).segments.append((head, end))


def _blocks(project, analysis: str, data: Mapping, chosen: Sequence[Mapping], bolts: str) -> tuple[dict, list]:
    """The pieces of the blocks ``chosen`` of ``analysis`` (their faces, those on a joint apart, and their bolts in the
    piece ``bolts``) and the corners of the blocks."""

    from ogr_suprablock.core.views import geometry

    pieces: dict[str, Piece] = {}
    points = []
    for row in chosen:
        if analysis == "toppling":
            if "probabilistic" in data:  # a sampled joint has its blocks computed again (spec 012)
                from ogr_suprablock.core.probabilistic.run import full_row

                row = full_row(project, data, "toppling", row)
            for found in geometry.toppling_blocks(project, row):
                if not found.polyhedron.empty:
                    _add_solid(pieces, _layer_name("TOPPLING", row["id"], "BLOCK", found.index), found.polyhedron)
                    points.append(found.polyhedron.vertices)
        else:
            solid = geometry.wedge_polyhedron(project, row) if analysis == "wedge" else \
                geometry.planar_polyhedron(project, row)
            if solid.empty:
                continue
            _add_solid(pieces, _layer_name(analysis, row["id"]), solid)
            points.append(solid.vertices)
        _bolts(pieces, row, bolts)
    return pieces, points


def _surroundings(project, points: list, suffix: str = "") -> list[Piece]:
    """The slope cut around ``points`` and the phreatic surface, named with ``suffix``."""

    from ogr_suprablock.core.views import geometry

    around = np.vstack(points) if points else None
    out = []
    slope = geometry.slope_polyhedron(project, around)
    if not slope.empty:
        vertices = np.asarray(slope.vertices, dtype=float)
        out.append(Piece(_layer_name("SLOPE", suffix), [vertices[list(f)] for f in slope.faces]))
    if project.section("water").groundwater.method == "water_surface":
        sheet = geometry.phreatic_sheet(project, geometry.Polyhedron(around, ((0,),), ("x",))
                                        if around is not None else None)
        if not sheet.empty:
            vertices = np.asarray(sheet.vertices, dtype=float)
            out.append(Piece(_layer_name("PHREATIC_SURFACE", suffix), [vertices[list(f)] for f in sheet.faces]))
    return out


def _ordered(surroundings: list[Piece], pieces: dict, bolts: str) -> list[Piece]:
    return surroundings + [pieces[k] for k in pieces if k != bolts] + ([pieces[bolts]] if bolts in pieces else [])


def _span(group: list[Piece], crest: np.ndarray) -> tuple[float, float]:
    values = [float(np.asarray(p) @ crest) for piece in group for polygon in piece.polygons for p in polygon]
    values += [float(np.asarray(p) @ crest) for piece in group for segment in piece.segments for p in segment]
    return (min(values), max(values)) if values else (0.0, 0.0)


def _moved(group: list[Piece], shift: np.ndarray) -> list[Piece]:
    return [Piece(p.name, [np.asarray(polygon) + shift for polygon in p.polygons],
                  [(np.asarray(a) + shift, np.asarray(b) + shift) for a, b in p.segments]) for p in group]


def collect(project, results: Mapping[str, Mapping], rows: Mapping[str, Sequence[Mapping]],
            separate: bool = False) -> list[Piece]:
    """The pieces of ``project``: ``rows`` gives, per failure, the rows of its current result to export.

    The three failures are alternative blocks of the same slope, so in their own coordinates they overlap inside it
    (seen in the review of the DXF, decision 13). With ``separate``, each failure has its own slope (and phreatic
    surface) and goes beside the one before along the crest, as the views of «All Analyses»: the first stays in its
    coordinates, the others are moved along the crest by whole spans plus a gap of one slope height."""

    if not separate:
        pieces, points = {}, []
        for analysis, chosen in rows.items():
            found, corners = _blocks(project, analysis, results[analysis], chosen, "BOLTS")
            for name, piece in found.items():
                if name in pieces:
                    pieces[name].polygons += piece.polygons
                    pieces[name].segments += piece.segments
                else:
                    pieces[name] = piece
            points += corners
        return _ordered(_surroundings(project, points), pieces, "BOLTS")
    from ogr_suprablock.core.views.geometry import slope_geometry

    crest = np.asarray(slope_geometry(project.section("slope")).crest, dtype=float)
    gap = float(project.section("slope").face.height)
    out: list[Piece] = []
    edge = None
    for analysis, chosen in rows.items():
        bolts = _layer_name("BOLTS", analysis)
        pieces, points = _blocks(project, analysis, results[analysis], chosen, bolts)
        group = _ordered(_surroundings(project, points, analysis), pieces, bolts)
        low, high = _span(group, crest)
        offset = 0.0 if edge is None else edge + gap - low
        out += _moved(group, crest * offset) if offset else group
        edge = high + offset
    return out


def _scale(units: str) -> tuple[float, str]:
    """(factor from metres, symbol) of the length unit of ``units``."""

    system = unit_systems.system(units)
    return float(from_internal(1.0, Quantity.LENGTH, system)), system.symbol(Quantity.LENGTH)


def _number(value: float) -> str:
    return repr(float(value))


def _colour(name: str) -> int:
    return next((c for prefix, c in _COLOURS.items() if name.startswith(prefix)), 7)


def dxf_text(pieces: Sequence[Piece], units: str) -> str:
    """The pieces as a DXF R12 ASCII file, in the length unit of ``units``."""

    factor, symbol = _scale(units)
    lines: list[str] = []

    def pair(code, value):
        lines.append(str(code))
        lines.append(str(value))

    pair(999, f"OGR SupraBlock 3D geometry, coordinates in {symbol}")
    pair(0, "SECTION"), pair(2, "HEADER"), pair(9, "$ACADVER"), pair(1, "AC1009"), pair(0, "ENDSEC")
    pair(0, "SECTION"), pair(2, "TABLES"), pair(0, "TABLE"), pair(2, "LAYER"), pair(70, len(pieces) + 1)
    for name in ["0"] + [p.name for p in pieces]:
        pair(0, "LAYER"), pair(2, name), pair(70, 0), pair(62, _colour(name)), pair(6, "CONTINUOUS")
    pair(0, "ENDTAB"), pair(0, "ENDSEC")
    pair(0, "SECTION"), pair(2, "ENTITIES")
    for piece in pieces:
        for polygon in piece.polygons:
            corners = np.asarray(polygon, dtype=float) * factor
            if len(corners) < 3:
                continue
            groups = [corners] if len(corners) <= 4 else [corners[[0, i, i + 1]] for i in range(1, len(corners) - 1)]
            for group in groups:
                four = list(group) + [group[-1]] * (4 - len(group))  # a triangle repeats its third corner
                pair(0, "3DFACE"), pair(8, piece.name)
                for index, point in enumerate(four):
                    pair(10 + index, _number(point[0])), pair(20 + index, _number(point[1]))
                    pair(30 + index, _number(point[2]))
        for start, end in piece.segments:
            a, b = np.asarray(start) * factor, np.asarray(end) * factor
            pair(0, "LINE"), pair(8, piece.name)
            pair(10, _number(a[0])), pair(20, _number(a[1])), pair(30, _number(a[2]))
            pair(11, _number(b[0])), pair(21, _number(b[1])), pair(31, _number(b[2]))
    pair(0, "ENDSEC"), pair(0, "EOF")
    return "\n".join(lines) + "\n"


def obj_text(pieces: Sequence[Piece], units: str) -> str:
    """The pieces as a Wavefront OBJ file, in the length unit of ``units``."""

    factor, symbol = _scale(units)
    out = [f"# OGR SupraBlock 3D geometry, coordinates in {symbol}"]
    count = 0
    for piece in pieces:
        out.append(f"o {piece.name}")
        for polygon in piece.polygons:
            corners = np.asarray(polygon, dtype=float) * factor
            out.extend(f"v {_number(p[0])} {_number(p[1])} {_number(p[2])}" for p in corners)
            out.append("f " + " ".join(str(count + i + 1) for i in range(len(corners))))
            count += len(corners)
        for start, end in piece.segments:
            for p in (np.asarray(start) * factor, np.asarray(end) * factor):
                out.append(f"v {_number(p[0])} {_number(p[1])} {_number(p[2])}")
            out.append(f"l {count + 1} {count + 2}")
            count += 2
    return "\n".join(out) + "\n"
