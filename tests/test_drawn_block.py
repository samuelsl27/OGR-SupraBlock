# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Review R01-03: the block drawn in 3D and in 2D and exported is the one computed, for any block: scaled by the user
(spec 015), reduced by the persistence (spec 013), cut by the tension crack, with a basal joint and, in a probabilistic
analysis, with the values of its sample (spec 012).

The checks are measures independent of the code that builds the block: the volume enclosed by the polyhedron by the
divergence theorem (Goldman 1991) against the volume of the result, already validated in spec 015 (the homothety of
Hoek and Bray 1981 and the batches of the program of reference); the similarity of a scaled block with the block
without scaling (every edge times s: a homothety of ratio s, spec 015, decision 8); the DXF read back with an
independent reader (ezdxf)."""

from __future__ import annotations

import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np
from _probabilistic import tutorial_5

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.bench.model import LARGE, SMALL, Bench, JointLength, Persistence
from ogr_suprablock.core.planar.analysis import planar_results
from ogr_suprablock.core.planar.analysis import planar_shape
from ogr_suprablock.core.planar.analysis import shape_options as planar_options
from ogr_suprablock.core.project.compute import ANALYSES
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.scale.model import Limit
from ogr_suprablock.core.slope.model import TensionCrack
from ogr_suprablock.core.views.geometry import block_polyhedron, enclosed_volume, planar_polyhedron, wedge_polyhedron
from ogr_suprablock.core.wedge.analysis import shape_options as wedge_options
from ogr_suprablock.core.wedge.analysis import wedge_results, wedge_shape

FOLDER = Path(tempfile.mkdtemp(prefix="ogr-suprablock-drawn-"))
PROJECT = default_project("metric_kpa")
SLOPE = PROJECT.section("slope")
CRACKED = replace(SLOPE, tension_crack=TensionCrack(True, 70.0, 185.0, 3.0))
#: a slope at 50/180 with a planar block of the third joint of the default project
PLANAR_SLOPE = replace(SLOPE, face=replace(SLOPE.face, dip=50.0, dip_direction=180.0),
                       upper_face=replace(SLOPE.upper_face, dip_direction=180.0))


def _scaled(project, analysis, **limits):
    scale = project.section("scale")
    changed = scale.of(analysis).with_limits({key.replace("__", "."): Limit(True, value)
                                              for key, value in limits.items()})
    return project.with_section("scale", replace(scale, **{analysis: changed}))


def _settings(project, **changes):
    return project.with_section("settings", replace(project.section("settings"), **changes))


def _rows(project, analysis):
    data = ANALYSES[analysis].compute(project, lambda: False, None)
    return data, list(data["wedges" if analysis == "wedge" else "blocks"])


# ------------------------------------------------------------ T1: one block built as the calculation builds it


def test_one_wedge_is_built_as_the_calculation_builds_it():
    """The options of the shape come from one place (plan, decision 1): the wedge of a row, scaled or not, with a
    crack or a basal joint, is the one of the calculation."""

    cases = [PROJECT, _scaled(PROJECT, "wedge", volume=60.0),
             _scaled(PROJECT.with_section("slope", CRACKED), "wedge", trace_length__tension_crack=1.0),
             _scaled(_settings(PROJECT, block_shape="basal_joint"), "wedge", persistence__basal=4.0),
             _settings(PROJECT, block_shape="basal_joint", socket_wedges=True)]
    for project in cases:
        options = wedge_options(project)
        data = wedge_results(project.section("slope"), project.section("joints"), options)
        assert data["wedges"]
        for row in data["wedges"]:
            shape = wedge_shape(project, tuple(row["joints"]), row.get("basal"), codes=row["block_codes"])
            assert abs(shape.height - row["height"]) <= 1e-12 * row["height"]
            assert shape.scaling == row["scaling"] and shape.scaling_by == row["scaling_by"]
            assert shape.crack == row["tension_crack"]
    scaled = _scaled(PROJECT, "wedge", volume=60.0)
    assert wedge_options(scaled).scale == {"volume": 60.0} and wedge_options(PROJECT).scale is None
    _, [row] = _rows(scaled, "wedge")
    assert abs(row["volume"] - 60.0) < 1e-9 and row["scaling"] < 1.0  # compute starts from them


def test_one_planar_block_is_built_as_the_calculation_builds_it():
    project = PROJECT.with_section("slope", PLANAR_SLOPE)
    cases = [project, _scaled(project, "planar", volume=20.0),
             _scaled(project.with_section("slope", replace(PLANAR_SLOPE, tension_crack=TensionCrack(True, 90.0, 180.0,
                                                                                                     4.0))),
                     "planar", persistence__joint=10.0)]
    for case in cases:
        data = planar_results(case.section("slope"), case.section("joints"), planar_options(case))
        assert data["blocks"]
        for row in data["blocks"]:
            shape = planar_shape(case, row["joint"])
            assert abs(shape.height - row["height"]) <= 1e-12 * max(1.0, row["height"])
            assert shape.scaling == row["scaling"] and shape.scaling_by == row["scaling_by"]
    _, [row] = _rows(_scaled(project, "planar", volume=20.0), "planar")
    assert abs(row["volume"] - 20.0) < 1e-9 and row["scaling"] < 1.0


# ------------------------------------------------------------ T2: the polyhedron of the views


def _drawn(project, analysis, row):
    return wedge_polyhedron(project, row) if analysis == "wedge" else planar_polyhedron(project, row)


def _same_volume(solid, row, label):
    """The volume enclosed by the drawn polyhedron (Goldman 1991) is that of the row, to 1e-6 relative."""

    assert not solid.empty, label
    enclosed = enclosed_volume(solid.vertices, solid.faces)
    assert abs(enclosed - row["volume"]) <= 1e-6 * row["volume"], (label, enclosed, row["volume"])
    assert abs(solid.volume - row["volume"]) <= 1e-6 * row["volume"], label


def _edges(solid) -> np.ndarray:
    pairs = set()
    for polygon in solid.faces:
        for a, b in zip(polygon, polygon[1:] + polygon[:1]):
            pairs.add((min(a, b), max(a, b)))
    lengths = sorted(float(np.linalg.norm(solid.vertices[a] - solid.vertices[b])) for a, b in pairs)
    return np.array([v for v in lengths if v > 1e-9])


def _similar(scaled, whole, ratio, label):
    """Every edge of the scaled block is ``ratio`` times the one of the block without scaling (a homothety)."""

    found, expected = _edges(scaled), _edges(whole) * ratio
    assert found.shape == expected.shape, label
    assert abs(found - expected).max() <= 1e-6 * expected.max(), (label, abs(found - expected).max())


GIVEN_LENGTH = replace(PLANAR_SLOPE, face=replace(PLANAR_SLOPE.face, use_default_length=False, length=25.0))


def _wedge_cases():
    """(label, project without scaling, limits) of the wedges: each parameter, with a crack, with a basal joint, socket
    wedges included."""

    cracked = PROJECT.with_section("slope", CRACKED)
    basal = _settings(PROJECT, block_shape="basal_joint", socket_wedges=True)
    return [("volume", PROJECT, {"volume": 60.0}), ("weight", PROJECT, {"weight": 900.0}),
            ("trace 1", PROJECT, {"trace_length__joint_1": 6.0}), ("trace 2", PROJECT, {"trace_length__joint_2": 5.0}),
            ("persistence 1", PROJECT, {"persistence__joint_1": 8.0}),
            ("persistence 2", PROJECT, {"persistence__joint_2": 7.0}),
            ("two limits", PROJECT, {"trace_length__joint_1": 8.0, "volume": 100.0}),
            ("crack trace", cracked, {"trace_length__tension_crack": 1.0}),
            ("crack persistence", cracked, {"persistence__tension_crack": 2.0}),
            ("crack volume", cracked, {"volume": 30.0}),
            ("basal trace", basal, {"trace_length__basal": 4.0}), ("basal persistence", basal, {"persistence__basal": 4.0}),
            ("basal volume", basal, {"volume": 40.0})]


def test_the_scaled_wedge_drawn_is_the_one_computed():
    """RF-1: the wedge drawn and the wedge computed have the same volume, scaled by any parameter, with a crack and with
    a basal joint (socket wedges too), and it is the wedge without scaling shrunk by its factor."""

    for label, project, limits in _wedge_cases():
        _, whole = _rows(project, "wedge")
        data, rows = _rows(_scaled(project, "wedge", **limits), "wedge")
        assert any(r["scaling"] < 1.0 for r in rows), label
        scaled_project = _scaled(project, "wedge", **limits)
        for row in rows:
            solid = _drawn(scaled_project, "wedge", row)
            _same_volume(solid, row, (label, row["joints"], row.get("basal")))
            # R03-03: a pair has a wedge of each block code
            same = next(w for w in whole if (w["joints"], w["block_codes"]) == (row["joints"], row["block_codes"]))
            _same_volume(_drawn(project, "wedge", same), same, (label, "whole"))
            _similar(solid, _drawn(project, "wedge", same), row["scaling"], (label, row["joints"]))


def test_the_scaled_planar_block_drawn_is_the_one_computed():
    """RF-1: the planar block drawn and computed have the same volume, per metre and with a given length, with a crack;
    with a given length the whole block is scaled (spec 015, decision 3), so it is similar to the one without scaling."""

    cracked = replace(GIVEN_LENGTH, tension_crack=TensionCrack(True, 90.0, 180.0, 4.0))
    cases = [("per metre, volume", PROJECT.with_section("slope", PLANAR_SLOPE), {"volume": 2.0}, False),
             ("per metre, persistence", PROJECT.with_section("slope", PLANAR_SLOPE), {"persistence__joint": 10.0}, False),
             ("length, volume", PROJECT.with_section("slope", GIVEN_LENGTH), {"volume": 20.0}, True),
             ("length, weight", PROJECT.with_section("slope", GIVEN_LENGTH), {"weight": 300.0}, True),
             ("length, persistence", PROJECT.with_section("slope", GIVEN_LENGTH), {"persistence__joint": 10.0}, True),
             ("crack, persistence", PROJECT.with_section("slope", cracked), {"persistence__tension_crack": 1.0}, True),
             ("crack, volume", PROJECT.with_section("slope", cracked), {"volume": 20.0}, True)]
    for label, project, limits, similar in cases:
        _, [whole] = _rows(project, "planar")
        scaled_project = _scaled(project, "planar", **limits)
        _, [row] = _rows(scaled_project, "planar")
        assert row["scaling"] < 1.0, label
        solid = _drawn(scaled_project, "planar", row)
        _same_volume(solid, row, label)
        if similar:
            _similar(solid, _drawn(project, "planar", whole), row["scaling"], label)


def test_a_block_without_scaling_is_drawn_as_computed_too():
    """The check holds for any block (the spec, «Validación»): the default wedges and planar blocks of both block
    shapes, with and without a crack, unscaled."""

    cases = [PROJECT, PROJECT.with_section("slope", CRACKED), _settings(PROJECT, block_shape="basal_joint"),
             PROJECT.with_section("slope", PLANAR_SLOPE), PROJECT.with_section("slope", GIVEN_LENGTH)]
    for project in cases:
        for analysis in ("wedge", "planar"):
            for row in _rows(project, analysis)[1]:
                _same_volume(_drawn(project, analysis, row), row, (analysis, row.get("joints"), row.get("joint")))


# ------------------------------------------------------------ T3: the samples, the export and the API


def _probabilistic(project, samples=4):
    return _settings(project, probabilistic=True, samples=samples)


def _dxf_volumes(path) -> dict[str, float]:
    """The volume of each block of a DXF read back with ezdxf: the 3DFACEs of the layers ``<FAILURE>_<id>`` and
    ``<FAILURE>_<id>_<ROLE>``, as the file writes them (anticlockwise from outside), by the divergence theorem."""

    try:
        import ezdxf
    except ImportError:  # the extra of the tests: python -m pip install -e ".[test]"
        raise AssertionError("ezdxf is needed to read the DXF back: install the extra [test]") from None
    found: dict[str, float] = {}
    for entity in ezdxf.readfile(str(path)).modelspace().query("3DFACE"):
        parts = entity.dxf.layer.split("_")
        if parts[0] not in ("WEDGE", "PLANAR") or len(parts) < 2 or not parts[1].isdigit():
            continue
        corners = [np.array(entity.dxf.get(f"vtx{i}"), dtype=float) for i in range(4)]
        if np.allclose(corners[3], corners[2]):
            corners = corners[:3]
        key = f"{parts[0]}_{parts[1]}"
        found[key] = found.get(key, 0.0) + enclosed_volume(np.array(corners), [list(range(len(corners)))])
    return found


def _check_samples(project, label):
    """Each row of each sample: its polyhedron, that of ``block_view`` and that of the DXF of every block of the table
    have its volume."""

    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(project))
    call(workspace, "compute", project_id=pid)
    path = FOLDER / f"{label}.dxf"
    call(workspace, "geometry_export", project_id=pid, path=str(path), blocks="table")
    exported = _dxf_volumes(path)
    checked = 0
    for analysis, key in (("wedge", "wedges"), ("planar", "blocks")):
        data = workspace.get(pid).results[analysis].data
        assert "probabilistic" in data, label
        rows = data[key]
        assert len({r["sample"] for r in rows}) > 1 and len({round(r["volume"], 6) for r in rows}) > 1, label
        for row in rows:
            tag = (label, analysis, row["id"], row["sample"])
            _same_volume(block_polyhedron(project, analysis, row, data), row, tag)
            view = call(workspace, "block_view", project_id=pid, analysis=analysis, block_id=row["id"])
            assert abs(view["block"]["volume"] - row["volume"]) <= 1e-6 * row["volume"], tag
            dxf = exported[f"{analysis.upper()}_{row['id']}"]
            assert abs(dxf - row["volume"]) <= 1e-6 * row["volume"], (tag, dxf)
            checked += 1
    toppling = workspace.get(pid).results.get("toppling")
    if toppling is not None and toppling.data and toppling.data.get("orientations"):
        # a toppling joint of a sample has its blocks computed again for the API too (spec 012, decision 1)
        row = toppling.data["orientations"][0]
        view = call(workspace, "block_view", project_id=pid, analysis="toppling", block_id=row["id"])
        assert view["blocks"] and len(view["section"]["blocks"]) == len(view["blocks"]), label
    return checked


def test_each_sample_is_drawn_and_exported_with_its_own_block():
    """RF-1 in a probabilistic analysis (spec 012): tutorial 5 with the trace of joint 1 limited (each sample its own
    factor, spec 015, RF-12)."""

    project = _scaled(tutorial_5(samples=4), "wedge", trace_length__joint_1=3.0)
    project = _scaled(project, "planar", persistence__joint=8.0)
    assert _check_samples(project, "scaled") >= 8


def test_each_sample_is_drawn_with_its_persistence():
    """RF-1 with the persistence (spec 013): large spacing places each sampled block at its own position; small
    spacing reduces it until its joint fits. The joints of large spacing are 40 m long: with the slope length given the
    planar block is measured by the largest dimension of its plane (review R01-11), never under the 25 m of the slope,
    so that 25 m would form none."""

    large = Persistence(True, "persistence", LARGE, JointLength(True, 40.0, None), JointLength(True, 40.0, None))
    assert _check_samples(_probabilistic(PROJECT.with_section("bench", Bench(large))), "large") >= 6
    small = Persistence(True, "persistence", SMALL, JointLength(True, 5.0, None))
    sloped = _probabilistic(PROJECT.with_section("bench", Bench(small)))
    sloped = sloped.with_section("slope", replace(SLOPE, distributions={"face.dip": Distribution("normal", 3.0, 9.0,
                                                                                                  9.0)}))
    assert _check_samples(sloped, "small") >= 6


# ------------------------------------------------------------ T4: the dimensions of the 2D section


def _dimension(section, title):
    return next(d for d in section.dimensions if d.title == title)


def test_the_height_of_the_scaled_block_reaches_the_crest():
    """RF-2: the height of the block is dimensioned on the block drawn, from its lowest vertex up to the crest (the
    elevation of the origin, 0), not from the toe."""

    from ogr_suprablock.core.views.section2d import block_section

    cases = [("wedge", _scaled(PROJECT, "wedge", volume=60.0), "Wedge Height"),
             ("wedge", _scaled(PROJECT, "wedge", trace_length__joint_1=6.0), "Wedge Height"),
             ("planar", _scaled(PROJECT.with_section("slope", PLANAR_SLOPE), "planar", volume=2.0), "Block Height"),
             ("planar", _scaled(PROJECT.with_section("slope", GIVEN_LENGTH), "planar", volume=20.0), "Block Height")]
    for analysis, project, title in cases:
        _, rows = _rows(project, analysis)
        row = rows[0]
        assert row["scaling"] < 1.0
        section = block_section(project, analysis, row)
        height = _dimension(section, title)
        lowest = min(z for _, z in section.blocks[0][1])
        assert abs(height.start[1] - lowest) < 1e-9 and abs(height.value - row["height"]) < 1e-12
        assert abs(height.end[1]) < 1e-6 * project.section("slope").face.height, (title, height.end)


def test_the_crack_of_the_scaled_planar_block_is_dimensioned_where_it_is_drawn():
    """RF-2: the scaling moves the crack with the block (spec 015, decision 7), about the point of the crest: its
    distance to the crest is s · d, where the crack face of the drawn block meets the upper face."""

    from ogr_suprablock.core.views.section2d import _project, block_section, section_frame
    from ogr_suprablock.core.views.geometry import slope_geometry

    slope = replace(GIVEN_LENGTH, tension_crack=TensionCrack(True, 90.0, 180.0, 4.0))
    project = _scaled(PROJECT.with_section("slope", slope), "planar", volume=20.0)
    _, [row] = _rows(project, "planar")
    assert row["tension_crack"] and row["scaling"] < 1.0
    solid = planar_polyhedron(project, row)
    section = block_section(project, "planar", row, solid)
    distance = _dimension(section, "Distance to Crest")
    assert abs(distance.value - 4.0 * row["scaling"]) < 1e-12
    frame = section_frame(slope_geometry(slope), slope.origin)
    crack = [i for polygon, role in zip(solid.faces, solid.roles) if role == "tension_crack" for i in polygon]
    top = max((_project(frame, solid.vertices[i]) for i in crack), key=lambda p: p[1])
    assert abs(top[0] - distance.value) < 1e-9 and abs(distance.end[0] - distance.value) < 1e-12
    _, [whole] = _rows(PROJECT.with_section("slope", slope), "planar")
    unscaled = _dimension(block_section(PROJECT.with_section("slope", slope), "planar", whole), "Distance to Crest")
    assert unscaled.value == 4.0
