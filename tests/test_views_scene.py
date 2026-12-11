# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010, RF-2, RF-6, RF-7, RF-27, RF-28: from the block in view to the data of the 3D view of OGR-CoreBlock 015, and
each 3D option moves what it names (rule 7)."""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.views.model import default_display

from test_water_validation import TUTORIAL_3_WATER
from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS


def _with_display(project, **groups):
    views = project.section("views")
    display = default_display()
    for group, values in groups.items():
        display[group] = {**display[group], **values} if isinstance(display[group], dict) else values
    return project.with_section("views", replace(views, display=display))


def _tutorial_3():
    project = default_project("metric_kpa").with_section("slope", TUTORIAL_1).with_section(
        "joints", TUTORIAL_1_JOINTS).with_section("water", TUTORIAL_3_WATER)
    return project, {k: r.data for k, r in compute(project).items()}


def test_the_wedge_its_slope_and_its_water():
    from ogr_suprablock.gui.views.scene import block_key, build

    project, results = _tutorial_3()
    wedge = results["wedge"]["wedges"][0]
    data = build(project, "wedge", wedge, project.section("views"), "Wedge FS: 0.401")
    assert [b.key for b in data.blocks] == [block_key("wedge", wedge["id"])]
    block = data.blocks[0]
    assert block.draggable and block.direction is not None and data.title == "Wedge FS: 0.401"
    colours = project.section("views").display["colours"]
    assert colours["plane"] in block.face_colours and colours["block"] in block.face_colours
    assert {s.key for s in data.surfaces} == {"slope", "phreatic", "ponded"}
    assert not data.fields  # the water contours are off by default


def test_each_3d_option_moves_its_piece():
    from ogr_suprablock.gui.views.scene import build

    project, results = _tutorial_3()
    wedge = results["wedge"]["wedges"][0]
    for option, key in (("phreatic_surface", "phreatic"), ("ponded_water", "ponded")):
        off = _with_display(project, view3d={option: False})
        assert key not in {s.key for s in build(off, "wedge", wedge, off.section("views")).surfaces}, option
    opaque = _with_display(project, view3d={"slope_opacity": 0.8})
    assert [s.opacity for s in build(opaque, "wedge", wedge, opaque.section("views")).surfaces if s.key == "slope"] \
        == [0.8]
    red = _with_display(project, colours={**default_display()["colours"], "block": "#aa0000"})
    assert build(red, "wedge", wedge, red.section("views")).blocks[0].colour == "#aa0000"


def test_the_water_contours_by_face_with_their_scale():
    """RF-28: the pressure of the groundwater on the joints and of the ponded water on the free faces, in the unit of
    the project; with the contour settings of the project (8 intervals by default)."""

    from ogr_suprablock.gui.views.scene import build, water_pressure_faces
    from ogr_suprablock.core.views.geometry import wedge_polyhedron

    project, results = _tutorial_3()
    wedge = results["wedge"]["wedges"][0]
    on = _with_display(project, view3d={"water_contours": True})
    data = build(on, "wedge", wedge, on.section("views"))
    [field] = data.fields
    solid = wedge_polyhedron(project, wedge)
    assert len(field.values) == len(solid.faces) and field.settings.intervals == 8
    assert np.allclose(field.values, water_pressure_faces(project, solid))
    assert field.title == "Water pressure (kPa)" and field.values.max() > 0.0
    dry = _with_display(default_project("metric_kpa"), view3d={"water_contours": True})
    row = compute(dry)["wedge"].data["wedges"][0]
    assert not build(dry, "wedge", row, dry.section("views")).fields


def test_the_toppling_blocks_by_mode_and_the_slope_only_when_asked():
    from ogr_suprablock.gui.views.scene import build

    project = default_project("metric_kpa")
    orientation = compute(project)["toppling"].data["orientations"][0]
    data = build(project, "toppling", orientation, project.section("views"))
    assert len(data.blocks) == len(orientation["blocks"]) and not data.surfaces
    colours = project.section("views").display["colours"]
    for block, item in zip(data.blocks, orientation["blocks"]):
        assert block.colour == colours[f"toppling_{item['mode']}"]
        assert block.draggable == (item["mode"] != "stable") and block.name in ("St", "To", "Sl")
    shown = _with_display(project, view3d={"toppling_slope": True})
    assert [s.key for s in build(shown, "toppling", orientation, shown.section("views")).surfaces] == ["slope"]


def test_without_a_block_the_slope_alone_with_its_title():
    from ogr_suprablock.gui.views.scene import build

    project = default_project("metric_kpa")
    data = build(project, "wedge", None, project.section("views"), "Wedge: no block is formed")
    assert not data.blocks and [s.key for s in data.surfaces] == ["slope"] and data.title.startswith("Wedge")
