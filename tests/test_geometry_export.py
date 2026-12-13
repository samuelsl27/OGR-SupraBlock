# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, RF-12, RF-15, «Validación» (b): the 3D geometry to DXF and OBJ.

The DXF is read back with an independent reader (ezdxf, the extra ``[test]``) and its corners are those of the block
of spec 010 to 1e-6 m (1e-6 ft in an imperial project, with 1 ft = 0.3048 m); the OBJ is read line by line."""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project

FOLDER = Path(tempfile.mkdtemp(prefix="ogr-suprablock-geometry-"))


def _ezdxf():
    try:
        import ezdxf
    except ImportError:  # the extra of the tests: python -m pip install -e ".[test]"
        raise AssertionError("ezdxf is needed to read the DXF back: install the extra [test]") from None
    return ezdxf


def _computed(units="metric_kpa"):
    workspace = Workspace(auto_compute=True)
    pid = workspace.add(Document(default_project(units)))
    call(workspace, "compute", project_id=pid)
    return workspace, pid


def _corners(entity) -> list[tuple[float, float, float]]:
    points = [tuple(entity.dxf.get(f"vtx{i}")) for i in range(4)]
    return points[:3] if points[3] == points[2] else points


def _same_polygons(found, expected, tolerance):
    """Every polygon of ``expected`` is one of ``found`` (same corners, any order)."""

    remaining = [np.asarray(f, dtype=float) for f in found]
    for polygon in expected:
        polygon = np.asarray(polygon, dtype=float)
        match = next((i for i, f in enumerate(remaining) if f.shape == polygon.shape and
                      all(np.min(np.linalg.norm(f - p, axis=1)) < tolerance for p in polygon)), None)
        assert match is not None, polygon
        remaining.pop(match)


def test_the_dxf_read_back_has_the_corners_of_the_block():
    ezdxf = _ezdxf()
    from ogr_suprablock.core.views.geometry import wedge_polyhedron

    workspace, pid = _computed()
    path = FOLDER / "geometría ñ.dxf"
    done = call(workspace, "geometry_export", project_id=pid, path=str(path))
    assert done["kind"] == "dxf" and done["blocks"] == {"wedge": [1], "planar": [1], "toppling": [1]}
    assert {"SLOPE", "WEDGE_1", "WEDGE_1_JOINT_1", "WEDGE_1_JOINT_2", "PLANAR_1", "PLANAR_1_JOINT",
            "TOPPLING_1_BLOCK_1", "TOPPLING_1_BLOCK_1_FRONT", "TOPPLING_1_BLOCK_1_REAR",
            "TOPPLING_1_BLOCK_1_BASE"} <= set(done["layers"])  # the toppling joints and base too (review of the DXF)
    document = ezdxf.readfile(str(path))
    assert document.dxfversion == "AC1009"
    assert set(done["layers"]) <= {layer.dxf.name for layer in document.layers}
    space = document.modelspace()
    project = workspace.get(pid).project
    row = workspace.get(pid).results["wedge"].data["wedges"][0]
    solid = wedge_polyhedron(project, row)
    by_role = {}
    for polygon, role in zip(solid.faces, solid.roles):
        layer = f"WEDGE_1_{role.upper()}" if role in ("joint_1", "joint_2") else "WEDGE_1"
        by_role.setdefault(layer, []).append(solid.vertices[list(polygon)])
    for layer, polygons in by_role.items():
        found = [_corners(e) for e in space.query(f'3DFACE[layer=="{layer}"]')]
        assert len(found) == len(polygons), layer
        _same_polygons(found, polygons, 1e-6)


def test_an_imperial_project_is_written_in_feet():
    ezdxf = _ezdxf()
    from ogr_suprablock.core.views.geometry import planar_polyhedron

    workspace, pid = _computed("imperial_psf")
    path = FOLDER / "imperial.dxf"
    call(workspace, "geometry_export", project_id=pid, path=str(path))
    space = ezdxf.readfile(str(path)).modelspace()
    project = workspace.get(pid).project
    solid = planar_polyhedron(project, workspace.get(pid).results["planar"].data["blocks"][0])
    found = [_corners(e) for e in space.query('3DFACE[layer=="PLANAR_1_JOINT"]')]
    expected = [solid.vertices[list(p)] / 0.3048 for p, r in zip(solid.faces, solid.roles) if r == "joint"]
    _same_polygons(found, expected, 1e-6)
    assert "coordinates in ft" in path.read_text(encoding="utf-8")


def test_the_obj_has_the_same_pieces():
    from ogr_suprablock.core.views.geometry import wedge_polyhedron

    workspace, pid = _computed()
    path = FOLDER / "geometry.obj"
    done = call(workspace, "geometry_export", project_id=pid, path=str(path))
    assert done["kind"] == "obj"
    vertices, groups, current = [], {}, None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("v "):
            vertices.append([float(v) for v in line.split()[1:]])
        elif line.startswith("o "):
            current = line[2:]
            groups[current] = []
        elif line.startswith("f "):
            groups[current].append([vertices[int(i) - 1] for i in line.split()[1:]])
    assert list(groups) == done["layers"]
    project = workspace.get(pid).project
    solid = wedge_polyhedron(project, workspace.get(pid).results["wedge"].data["wedges"][0])
    joint_1 = [solid.vertices[list(p)] for p, r in zip(solid.faces, solid.roles) if r == "joint_1"]
    _same_polygons(groups["WEDGE_1_JOINT_1"], joint_1, 1e-9)


def test_every_block_of_the_table_the_bolts_and_the_phreatic_surface():
    ezdxf = _ezdxf()
    workspace, pid = _computed()
    joints = call(workspace, "joints_get", project_id=pid)["joints"]
    joints["families"][0]["orientations"].append({"dip": 50.0, "dip_direction": 160.0, "property": "p1",
                                                  "statistics": None})
    call(workspace, "joint_orientations_set", project_id=pid, families=joints["families"], basal=joints["basal"])
    call(workspace, "bolt_patterns_set", project_id=pid, patterns=[{"property": "b1", "length": 12.0}])
    call(workspace, "phreatic_surface_set", project_id=pid, points=[[-20.0, -14.0], [0.0, -10.0], [30.0, -5.0]])
    call(workspace, "slope_properties_set", project_id=pid, water={"groundwater": {"method": "water_surface"}})
    wedges = [r["id"] for r in call(workspace, "results_table", project_id=pid, analysis="wedge")["rows"]]
    assert len(wedges) > 1
    path = FOLDER / "table.dxf"
    done = call(workspace, "geometry_export", project_id=pid, path=str(path), blocks="table")
    assert done["blocks"]["wedge"] == wedges
    assert {f"WEDGE_{i}" for i in wedges} <= set(done["layers"])
    assert "PHREATIC_SURFACE" in done["layers"] and done["layers"][-1] == "BOLTS"
    space = ezdxf.readfile(str(path)).modelspace()
    assert len(space.query('LINE[layer=="BOLTS"]')) > 0 and len(space.query('3DFACE[layer=="PHREATIC_SURFACE"]')) > 0


def test_what_cannot_be_exported_says_why():
    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(default_project("metric_kpa")))
    for arguments, code in (({"path": str(FOLDER / "x.dxf")}, "geometry.nothing"),
                            ({"path": str(FOLDER / "x.stl")}, "geometry.unknown_format"),
                            ({"path": str(FOLDER / "x.dxf"), "blocks": "all"}, "geometry.unknown_blocks")):
        try:
            call(workspace, "geometry_export", project_id=pid, **arguments)
        except ProjectError as error:
            assert error.said.code == code
        else:
            raise AssertionError(arguments)
    workspace, pid = _computed()
    try:
        call(workspace, "geometry_export", project_id=pid, path=str(FOLDER), kind="dxf")  # a folder
    except ProjectError as error:
        assert error.said.code == "report.not_written"
    else:
        raise AssertionError("a folder was written")


def test_the_failures_side_by_side_do_not_overlap_and_keep_their_shape():
    """Decision 13 (review of the DXF): with ``separate`` each failure has its own slope and goes beside the one before
    along the crest; the first stays in its coordinates and the others are only moved (their corners keep their
    distances)."""

    ezdxf = _ezdxf()
    from ogr_suprablock.core.views.geometry import planar_polyhedron, slope_geometry, wedge_polyhedron

    workspace, pid = _computed()
    path = FOLDER / "side by side.dxf"
    done = call(workspace, "geometry_export", project_id=pid, path=str(path), separate=True)
    assert {"SLOPE_WEDGE", "SLOPE_PLANAR", "SLOPE_TOPPLING", "WEDGE_1", "PLANAR_1"} <= set(done["layers"])
    assert "SLOPE" not in done["layers"]
    space = ezdxf.readfile(str(path)).modelspace()
    project = workspace.get(pid).project
    crest = np.asarray(slope_geometry(project.section("slope")).crest, dtype=float)

    def span(prefix):
        values = [float(np.asarray(v) @ crest) for e in space.query("3DFACE") if e.dxf.layer.startswith(prefix)
                  for v in _corners(e)]
        return min(values), max(values)

    spans = [span(p) for p in ("SLOPE_WEDGE", "SLOPE_PLANAR", "SLOPE_TOPPLING")]
    assert spans[0][1] < spans[1][0] and spans[1][1] < spans[2][0]
    data = workspace.get(pid).results
    wedge = wedge_polyhedron(project, data["wedge"].data["wedges"][0])
    joint_1 = [wedge.vertices[list(p)] for p, r in zip(wedge.faces, wedge.roles) if r == "joint_1"]
    _same_polygons([_corners(e) for e in space.query('3DFACE[layer=="WEDGE_1_JOINT_1"]')], joint_1, 1e-6)
    planar = planar_polyhedron(project, data["planar"].data["blocks"][0])
    found = np.array([v for e in space.query('3DFACE[layer=="PLANAR_1_JOINT"]') for v in _corners(e)])
    plane = [planar.vertices[list(p)] for p, r in zip(planar.faces, planar.roles) if r == "joint"][0]
    shift = found.mean(axis=0) - plane.mean(axis=0)
    assert abs(float(shift @ crest)) > 1.0 and np.linalg.norm(shift - (shift @ crest) * crest) < 1e-6
    _same_polygons([found], [plane + shift], 1e-6)
