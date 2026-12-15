# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010, RF-23, RF-29 (rule 7): every display option moves the drawing or the text it names; the dialog is one step;
the user's defaults reach a new project and the factory ones come back."""

from __future__ import annotations

import copy
from dataclasses import replace

from _gui import program, qapp

from ogr_suprablock.api.ops import call
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.views.model import COLOURS, DECIMALS, default_display

from test_views_window import _tutorial_1
from test_water_validation import TUTORIAL_3_WATER
from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

#: the quantity of each decimal and a column (or the section) that shows it
DECIMAL_USERS = {"length": ("wedge", "height"), "area": ("wedge", "area_face"), "volume": ("wedge", "volume"),
                 "force": ("wedge", "driving_force"), "weight": ("wedge", "weight"), "stress": ("wedge", "stress_joint_1"),
                 "unit_weight": ("wedge", "unit_weight"), "angle": ("wedge", "sliding_trend"),
                 "safety_factor": ("wedge", "fs"), "scale": ("wedge", "scale"),
                 "dimensionless": ("toppling_blocks", "thrust_ratio"),
                 "force_per_length": ("toppling_blocks", "weight")}


def _project(display=None, water=None):
    project = default_project("metric_kpa").with_section("slope", TUTORIAL_1).with_section("joints", TUTORIAL_1_JOINTS)
    if water is not None:
        project = project.with_section("water", water)
    if display is not None:
        project = project.with_section("views", replace(project.section("views"), display=display))
    return project


def _flexure_project():
    """Tutorial 1 with the block flexure toppling (spec 018, with the rules of R01-01) and a rock (σt 0 kPa, c 0 kPa,
    φ 20°) whose orientation of joint 1 has blocks of the five modes: stable, toppling, sliding, flexural and
    shearing."""

    project = _project()
    slope = project.section("slope")
    rock = replace(slope.material, rock_tensile_strength=0.0, rock_cohesion=0.0, rock_friction_angle=20.0)
    project = project.with_section("slope", replace(slope, material=rock))
    return project.with_section("settings", replace(project.section("settings"), toppling_model="block_flexure"))


def _pixels(section) -> bytes:
    # the image is kept while its bytes are copied: the buffer of a temporary QImage is freed before bytes() reads
    # it, and the first bytes read then are those the allocator wrote there (a test passed or failed by chance)
    image = section.render_image(600, 400)
    return bytes(image.constBits())


def test_every_decimal_moves_its_text():
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project.document import Document

    assert set(DECIMAL_USERS) | {"coordinate", "chart"} == set(DECIMALS)  # coordinates: the section; charts: spec 014

    def text(display, analysis, key):
        workspace = Workspace(auto_compute=False)
        project_id = workspace.add(Document(_project(display)))
        call(workspace, "compute", project_id=project_id)
        if analysis == "toppling_blocks":
            table = call(workspace, "toppling_blocks", project_id=project_id)
        else:
            table = call(workspace, "results_table", project_id=project_id, analysis=analysis, columns="all")
        index = [c["key"] for c in table["columns"]].index(key)
        return table["rows"][0]["texts"][index]

    for quantity, (analysis, key) in DECIMAL_USERS.items():
        more = default_display()
        more["decimals"][quantity] = 6
        assert text(more, analysis, key) != text(default_display(), analysis, key), quantity


def test_the_coordinates_follow_their_decimals():
    with program() as app:
        window = app.new_project()
        before = window.views.write(1.234567, "coordinate")
        window.run_views("display_options_set", display={"decimals": {"coordinate": 5}})
        assert window.views.write(1.234567, "coordinate") != before and before == "1.23 m"


def test_every_colour_moves_a_drawing():
    from ogr_suprablock.core.views.stereo import stereo_data
    from ogr_suprablock.gui.views.scene import build
    from ogr_suprablock.gui.views.stereonet_tab import stereonet_data
    from ogr_suprablock.core.views.section2d import block_section, toppling_section
    from ogr_suprablock.gui.views.section_view import SectionView

    project = _project(water=TUTORIAL_3_WATER)
    results = {k: r.data for k, r in compute(project).items()}
    wedge = copy.deepcopy(results["wedge"]["wedges"][0])
    wedge["support"]["shotcrete"]["area"] = 1.0  # shotcrete on its face
    wedge["loads"]["point_loads"] = [10.0, 0.0, -5.0]  # and a load
    orientation = results["toppling"]["orientations"][0]
    planar = copy.deepcopy(results["planar"]["blocks"][0])
    planar["loads"]["seismic"] = [-500.0, 0.0, 0.0]  # a seismic load and a point load on the planar block
    planar["loads"]["point_loads"] = [0.0, 0.0, -300.0]
    flexure = _flexure_project()  # the colours of the modes of spec 018 (RF-12) need blocks in those modes
    bending = compute(flexure)["toppling"].data["orientations"][0]
    assert {b["mode"] for b in bending["blocks"]} == {"stable", "toppling", "sliding", "flexural", "shearing"}
    qapp()
    section = SectionView()

    def drawn(display) -> tuple:
        views = replace(project.section("views"), display=display)
        local = project.with_section("views", views)
        scene = build(local, "wedge", wedge, views)
        topple = build(local, "toppling", orientation, views)
        bent_local = flexure.with_section("views", views)
        bent = build(bent_local, "toppling", bending, views)
        stereo = stereonet_data(stereo_data(local, results, viewed={"wedge": results["wedge"]["wedges"][0],
                                                         "planar": results["planar"]["blocks"][0]}),
                                views.display)
        images = []
        for found in (block_section(local, "planar", planar),
                      toppling_section(local, orientation), toppling_section(bent_local, bending)):
            section.set_section(found, views.display, lambda v, q: f"{v:.2f}")
            images.append(_pixels(section))
        return (str([(b.colour, b.face_colours) for b in scene.blocks + topple.blocks + bent.blocks]),
                str([(s.colour, s.opacity) for s in scene.surfaces]), str([a.colour for a in scene.arrows]),
                str([(p.colour, i.colour) for p in stereo.planes for i in stereo.intersections[:1]]
                    + [line.colour for line in stereo.lines]), images)

    base = drawn(default_display())
    assert drawn(default_display()) == base  # the same options draw the same: else every colour would «move» it
    for key in COLOURS:
        if key == "selection":
            continue  # the row in view of the table: below
        display = default_display()
        display["colours"][key] = "#123456"
        assert drawn(display) != base, key


def test_the_colour_of_the_row_in_view():
    with program() as app:
        window = app.new_project()
        model = window.views.table.model
        from PySide6.QtCore import Qt

        row = model.row_of(model.viewed)
        assert model.data(model.index(row, 1), Qt.ItemDataRole.BackgroundRole).color().name() == "#ffe066"
        window.run_views("display_options_set", display={"colours": {"selection": "#00ff00"}})
        assert model.data(model.index(row, 1), Qt.ItemDataRole.BackgroundRole).color().name() == "#00ff00"


def test_the_2d_options_that_draw_without_a_list_change_the_picture():
    from ogr_suprablock.core.views.section2d import block_section, toppling_section
    from ogr_suprablock.gui.views.section_view import SectionView

    project = _project(water=TUTORIAL_3_WATER)
    results = {k: r.data for k, r in compute(project).items()}
    qapp()
    section = SectionView()

    def picture(found, **view2d):
        display = default_display()
        display["view2d"].update(view2d)
        section.set_section(found, display, lambda v, q: f"{v:.2f}")
        return _pixels(section)

    planar = block_section(project, "planar", results["planar"]["blocks"][0])
    topple = toppling_section(project, results["toppling"]["orientations"][0])
    assert picture(planar, force_scale=3.0) != picture(planar)
    assert picture(planar, fill_water=False) != picture(planar)
    assert picture(topple, thrust_line=False) != picture(topple)
    assert picture(topple, thrust_width=8.0) != picture(topple)
    # the forces of each kind and the dimensions are switched by their options in test_views_section


def test_the_edges_of_the_3d_view():
    from test_views_window import three_d

    with program() as app:
        window = app.new_project()
        with three_d(window) as views:
            pane = views.all.panes["wedge"]
            assert pane.view.options().show_edges
            window.run_views("display_options_set", display={"view3d": {"edges": False}})
            assert not pane.view.options().show_edges


def test_the_dialog_is_one_step_and_the_defaults_reach_a_new_project():
    with program() as app:
        window = app.new_project()
        window.do_display_options()
        dialog = window.views_dialog
        editor = dialog.editor
        assert "chart" not in editor.decimals  # spec 014 (rule 7)
        editor.decimals["safety_factor"].setValue(5)
        editor.set_colour("block", "#336699")
        assert dialog.apply()
        views = window.document.project.section("views")
        assert views.display["decimals"]["safety_factor"] == 5 and views.colour("block") == "#336699"
        assert window.document.history.undo_name() == "Display options"
        editor.make_default_action.trigger()
        new = app.new_project()
        assert new.document.project.section("views").display["decimals"]["safety_factor"] == 5
        editor.restore_action.trigger()
        assert editor.values()["decimals"]["safety_factor"] == 3
        newer = app.new_project()
        assert newer.document.project.section("views").display["decimals"]["safety_factor"] == 3
        dialog.reject()


def test_the_contour_options_are_kept_and_used():
    from ogr_suprablock.gui.views.scene import build

    with program() as app:
        window = app.new_project()
        window.run("slope_properties_set", water={"groundwater": {"method": "elevation", "elevation": -2.0}},
                   compute=False)
        window.changed()
        window.do_contour_options()
        dialog = window.contour_dialog
        dialog.settings.intervals = 5
        dialog.settings.auto_range = True
        dialog.accepted.emit()
        qapp().processEvents()
        assert window.document.project.section("views").display["contours"]["intervals"] == 5
        window.do_water_contours(True)
        project = window.document.project
        row = window.views.viewed_row("wedge")
        data = build(project, "wedge", row, project.section("views"))
        assert data.fields and data.fields[0].settings.intervals == 5
        dialog.close()
