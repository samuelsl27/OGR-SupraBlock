# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010, RF-4 to RF-7, RF-19 to RF-21, RF-27: the geometry of the block in view, the 2D section and what the
stereonet shows (decisions 3, 5 and 12)."""

from __future__ import annotations

import math

import numpy as np

from ogr_suprablock.core.joints.model import PLANAR_LATERAL_LIMITS, TOPPLING_LATERAL_LIMITS
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.views.filters import Condition, Group, NamedFilter
from ogr_suprablock.core.views.geometry import (
    enclosed_volume,
    phreatic_sheet,
    planar_polyhedron,
    ponded_sheet,
    slope_polyhedron,
    sliding_vector,
    toppling_blocks,
    wedge_polyhedron,
)
from ogr_suprablock.core.views.section2d import block_section, hull, slope_section, toppling_section
from ogr_suprablock.core.views.stereo import stereo_data

from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS
from test_water_validation import TUTORIAL_3_WATER

_CACHE = {}


def _tutorial(key="1"):
    if key not in _CACHE:
        project = default_project("metric_kpa").with_section("slope", TUTORIAL_1).with_section("joints",
                                                                                                TUTORIAL_1_JOINTS)
        if key == "3":
            project = project.with_section("water", TUTORIAL_3_WATER)
        _CACHE[key] = (project, {k: r.data for k, r in compute(project).items()})
    return _CACHE[key]


def _default():
    if "default" not in _CACHE:
        project = default_project("metric_kpa")
        _CACHE["default"] = (project, {k: r.data for k, r in compute(project).items()})
    return _CACHE["default"]


# ------------------------------------------------------------ T4: the block in view (decision 12)


def test_the_wedges_and_the_planar_block_built_again_have_the_volume_of_the_result():
    project, results = _tutorial()
    for wedge in results["wedge"]["wedges"]:
        found = wedge_polyhedron(project, wedge)
        assert abs(found.volume - wedge["volume"]) <= 1e-9 * wedge["volume"], wedge["joints"]
        assert abs(enclosed_volume(found.vertices, found.faces) - wedge["volume"]) <= 1e-9 * wedge["volume"]
        assert {"joint_1", "joint_2", "face"} <= set(found.roles)
    for planar in results["planar"]["blocks"]:
        found = planar_polyhedron(project, planar)
        assert abs(found.volume - planar["volume"]) <= 1e-9 * planar["volume"]


def test_the_basal_wedges_are_built_again_too():
    project = default_project("metric_kpa")
    settings = project.section("settings")
    from dataclasses import replace

    project = project.with_section("settings", replace(settings, block_shape="basal_joint"))
    wedges = compute(project)["wedge"].data["wedges"]
    assert wedges
    for wedge in wedges[:3]:
        found = wedge_polyhedron(project, wedge)
        assert abs(found.volume - wedge["volume"]) <= 1e-9 * wedge["volume"]


def test_the_toppling_blocks_are_those_of_the_result_and_move_by_their_mode():
    project, results = _default()
    orientation = results["toppling"]["orientations"][0]
    blocks = toppling_blocks(project, orientation)
    assert len(blocks) == len(orientation["blocks"])
    for found, data in zip(blocks, orientation["blocks"]):
        width = project.section("slope").face.length
        assert abs(found.polyhedron.volume - data["area"] * width) <= 1e-9 * data["area"] * width
        if data["mode"] == "stable":
            assert found.direction is None
        else:
            assert found.direction is not None and abs(np.linalg.norm(found.direction) - 1.0) < 1e-12
            assert found.direction[2] <= 1e-12  # never up


def test_the_slope_holds_the_block_and_the_water_is_drawn():
    project, results = _tutorial("3")
    wedge = wedge_polyhedron(project, results["wedge"]["wedges"][0])
    rock = slope_polyhedron(project, wedge.vertices)
    assert not rock.empty and rock.volume > wedge.volume
    sheet = phreatic_sheet(project, wedge)
    assert not sheet.empty and np.allclose(sheet.vertices[:, 2], -5.0)
    pond = ponded_sheet(project)
    assert not pond.empty and np.allclose(pond.vertices[:, 2], -10.0)
    dry, _ = _tutorial("1")
    assert phreatic_sheet(dry).empty and ponded_sheet(dry).empty


def test_the_sliding_vector():
    v = sliding_vector({"sliding": {"trend": 90.0, "plunge": 30.0}})
    assert np.allclose(v, [math.cos(math.radians(30.0)), 0.0, -0.5])
    assert np.allclose(sliding_vector({"sliding": {"trend": None, "plunge": None}, "mode": "falls"}), [0, 0, -1])
    assert sliding_vector({"sliding": {"trend": None, "plunge": None}, "mode": "stable"}) is None


# ------------------------------------------------------------ T5: the 2D section (decision 5)


def _edge_angles(outline):
    out = []
    for a, b in zip(outline, outline[1:] + outline[:1]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        if abs(dx) > 1e-9:
            out.append(abs(math.degrees(math.atan(dz / dx))))
    return out


def test_the_wedge_is_projected_on_the_section_in_the_direction_of_the_slope():
    """The figure of the section of tutorial 1 (decision 5): the lower edge of wedge 3–4 at 46.4°, the projection of
    its line of intersection (plunge p, trend t) on the vertical plane of the slope direction β: tan⁻¹(tan p / cos(t −
    β))."""

    project, results = _tutorial()
    wedge = next(w for w in results["wedge"]["wedges"] if w["joints"] == [3, 4])
    line = wedge["intersection"]
    facing = slope_geometry(project.section("slope")).facing
    expected = math.degrees(math.atan(math.tan(math.radians(line["plunge"])) /
                                      math.cos(math.radians(line["trend"] - facing))))
    assert abs(expected - 46.4) < 0.05, expected
    section = block_section(project, "wedge", wedge)
    outline = list(section.blocks[0][1])
    assert min(abs(a - expected) for a in _edge_angles(outline)) < 1e-6


def test_the_dimensions_are_those_of_the_slope_and_the_result():
    project, results = _tutorial()
    planar = results["planar"]["blocks"][0]
    section = block_section(project, "planar", planar)
    dims = {d.title: d for d in section.dimensions}
    assert dims["Slope Height"].value == 20.0 and abs(dims["Slope Angle"].value - 70.0) < 1e-9
    assert dims["Failure Plane Angle"].value == planar["angles"]["plane"]
    assert dims["Backbreak Distance"].value == planar["backbreak"]
    assert dims["Block Height"].value == planar["height"]
    assert min(abs(a - planar["angles"]["plane"]) for a in _edge_angles(list(section.blocks[0][1]))) < 1e-6
    kinds = {f.kind for f in section.forces}
    assert {"weight", "driving", "normal"} <= kinds and "water" not in kinds
    weight = next(f for f in section.forces if f.kind == "weight")
    assert weight.vector == (0.0, -planar["weight"])


def test_the_water_of_tutorial_3_is_in_the_section():
    project, results = _tutorial("3")
    section = block_section(project, "planar", results["planar"]["blocks"][0])
    assert any(f.kind == "water" for f in section.forces)
    assert section.phreatic == ((-10.0, -5.0), (15.0, -5.0)) and len(section.phreatic_extension) == 2
    assert section.ponded is not None and section.ponded[0] == -10.0


def test_the_toppling_section_has_its_blocks_angles_spacing_and_thrust_line():
    project, results = _default()
    orientation = results["toppling"]["orientations"][0]
    section = toppling_section(project, orientation)
    assert len(section.blocks) == len(orientation["blocks"])
    assert [mode for mode, _ in section.blocks] == [b["mode"] for b in orientation["blocks"]]
    dims = {d.title: d for d in section.dimensions}
    assert dims["Block Spacing"].value == orientation["spacing"]
    assert dims["Block Base Angle"].value == orientation["angles"]["base"]
    assert dims["Overall Base Inclination"].value == orientation["angles"]["overall_base"]
    assert len(section.thrust_line) == len(orientation["thrust_line"])
    assert dims["Bench Width"].value == project.section("slope").upper_face.bench_width


def test_the_slope_alone_and_the_hull():
    project, _ = _default()
    assert slope_section(project).dimensions and not slope_section(project).blocks
    assert hull([(0, 0), (1, 0), (1, 1), (0, 1), (0.5, 0.5)]) == [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]


# ------------------------------------------------------------ T6: the stereonet (RF-19 to RF-21)


def test_each_joint_is_named_by_the_failures_that_try_it_and_fails_with_the_filter():
    project, results = _tutorial()
    data = stereo_data(project, results)
    planes = {p["key"]: p for p in data["planes"]}
    assert planes["face"]["role"] == "face" and planes["upper_face"]["role"] == "upper_face"
    assert planes["joint_4"]["analyses"] == ("wedge", "planar")
    assert planes["joint_2"]["analyses"] == ("toppling",)
    assert planes["joint_1"]["failures"] == {"wedge": True}  # the wedge 1–4 has FS 0.70
    assert len(data["intersections"]) == 3 and data["computed"]
    # with a filter that leaves only the wedge 1–3 (FS 1.096), joint 1 no longer fails
    only = NamedFilter("f", Group("and", (Condition("joint_2", "=", "Joint 3"),)))
    filtered = stereo_data(project, results, only)
    assert {p["key"]: p for p in filtered["planes"]}["joint_1"]["failures"] == {"wedge": False}
    assert len(filtered["intersections"]) == 1


def test_the_kinematic_limits_and_the_friction_cones():
    project, results = _tutorial()
    data = stereo_data(project, results)
    facing = slope_geometry(project.section("slope")).facing
    planar = sorted(d["trend"] for d in data["limits"] if d["analysis"] == "planar")
    toppling = sorted(d["trend"] for d in data["limits"] if d["analysis"] == "toppling")
    assert np.allclose(planar, sorted([(facing - PLANAR_LATERAL_LIMITS) % 360, (facing + PLANAR_LATERAL_LIMITS) % 360]))
    assert np.allclose(toppling, sorted([(facing - TOPPLING_LATERAL_LIMITS) % 360,
                                         (facing + TOPPLING_LATERAL_LIMITS) % 360]))
    assert data["cones"] and all(0.0 <= c["phi"] <= 90.0 for c in data["cones"])


def test_the_viewed_block_gives_its_sliding_direction():
    project, results = _tutorial()
    wedge = results["wedge"]["wedges"][1]
    data = stereo_data(project, results, viewed={"wedge": wedge})
    assert data["lines"][0]["trend"] == wedge["sliding"]["trend"]
