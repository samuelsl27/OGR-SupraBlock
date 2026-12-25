# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-28, RF-1, RF-2, RF-3 and RF-5: the drawing options that came with OGR-CoreBlock v0.1.30 and OGR-GUI v0.2.11
(symbols of the stereonet, palettes, interval size and a table of one's own, wireframe and width of the edges): each one
changes the drawing (rule 7), goes with the project and leaves the projects of before as they were."""

from __future__ import annotations

from dataclasses import fields, replace
from pathlib import Path

import numpy as np
from _fakes import UNIT_KEYS, analyses
from _gui import program, qapp
from test_views_display import _project
from test_views_window import _tutorial_1, three_d
from test_water_validation import TUTORIAL_3_WATER

from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.views.model import OPTIONS, default_display

DATA = Path(__file__).resolve().parent / "data"
WIDTH, HEIGHT = 400, 300


def _again(project):
    """``project`` written to a file and read back."""

    return fileformat.from_bytes(fileformat.to_bytes(project, {}, "0.0.0", "0.0.0"), UNIT_KEYS).project


def _with(project, **groups):
    display = default_display()
    for group, given in groups.items():
        display[group] = {**display[group], **given}
    return project.with_section("views", replace(project.section("views"), display=display))


# ------------------------------------------------------------ RF-1, the symbols of the stereonet


def _net(project, results, options) -> bytes:
    from ogr_coreblock.ui.stereonet import StereonetOptions, StereonetWidget

    from ogr_suprablock.core.views.stereo import stereo_data
    from ogr_suprablock.gui.views.stereonet_tab import stereonet_data

    views = project.section("views")
    viewed = {"wedge": results["wedge"]["wedges"][0], "planar": results["planar"]["blocks"][0]}
    widget = StereonetWidget()
    widget.set_data(stereonet_data(stereo_data(project, results, viewed=viewed), views.display))
    widget.set_options(StereonetOptions.from_dict(options))
    image = widget.render_image(700, 500)
    found = bytes(image.constBits())
    widget.deleteLater()
    return found


def test_rf1_each_symbol_and_size_changes_the_net_and_is_kept():
    from ogr_coreblock.ui.stereonet import StereonetOptions

    qapp()
    project = _project()
    results = {k: r.data for k, r in compute(project).items()}
    plain = StereonetOptions(show_poles=True, show_intersections=True).to_dict()
    base = _net(project, results, plain)
    assert _net(project, results, plain) == base
    for change in ({"pole_symbol": "triangle"}, {"pole_size": 14.0}, {"intersection_symbol": "plus"},
                   {"intersection_size": 14.0}):
        kept = _again(_with(project, stereonet={"options": {**plain, **change}}))
        options = dict(kept.section("views").display["stereonet"]["options"])
        assert {k: options[k] for k in change} == change
        assert _net(kept, results, options) != base, change
    # RF-5: a project of before has none of the four, and its net is the same
    old = {k: v for k, v in plain.items() if k not in ("pole_symbol", "pole_size", "intersection_symbol",
                                                        "intersection_size")}
    assert len(old) == len(plain) - 4 and _net(project, results, old) == base


# ------------------------------------------------------------ RF-2, the contours


def _field(project, contours):
    from ogr_suprablock.gui.views.scene import build

    kept = _again(_with(project, view3d={"water_contours": True}))
    views = kept.section("views")
    display = {**views.display, "contours": contours}
    kept = _again(kept.with_section("views", replace(views, display=display)))
    row = compute(kept)["wedge"].data["wedges"][0]
    return build(kept, "wedge", row, kept.section("views")).fields[0].settings


def test_rf2_the_palettes_the_size_and_the_table_reach_the_view_through_the_file():
    from ogr_ui.contours import CUSTOM_PALETTE, TABLE_BANDS, ContourSettings

    project = _project(water=TUTORIAL_3_WATER)
    base = ContourSettings(vmin=0.0, vmax=100.0, intervals=10, field="water_pressure")
    seen = {tuple(_field(project, base.to_dict()).band_colours())}
    for name in ("Turbo", "Magma", "Plasma", "Cividis", "Batlow"):
        found = _field(project, replace(base, palette=name).to_dict())
        assert found.palette == name
        seen.add(tuple(found.band_colours()))
    assert len(seen) == 6
    # the bands are ⌈(max − min) / size⌉, and the floating point adds none: 0.3 / 0.1 is 2.9999999999999996
    for vmax, size, bands in ((100.0, 20.0, 5), (100.0, 30.0, 4), (0.3, 0.1, 3), (0.7, 0.1, 7), (2.1, 0.3, 7)):
        found = _field(project, replace(base, vmax=vmax, interval_size=size).to_dict())
        assert found.intervals == bands, (vmax, size, found.intervals)
    own = ("#ff0000", "#00ff00", "#0000ff")
    found = _field(project, replace(base, intervals=3, palette=CUSTOM_PALETTE, table_name="Mine",
                                    table_mode=TABLE_BANDS, table_colours=own).to_dict())
    assert tuple(found.band_colours()) == own and found.table_name == "Mine"
    # RF-5: what a project of before wrote gives what it gave
    old = {k: v for k, v in base.to_dict().items() if k not in ("interval_size", "table_name", "table_mode",
                                                               "table_colours")}
    assert len(old) == len(base.to_dict()) - 4 and _field(project, old) == base


# ------------------------------------------------------------ RF-3, the wireframe and the width of the edges


def test_rf3_the_options_are_those_of_the_view():
    from ogr_coreblock.ui.view3d import View3DOptions
    from ogr_coreblock.ui.view3d.model import EDGE_WIDTHS

    theirs = {f.name: f.default for f in fields(View3DOptions)}
    assert OPTIONS["view3d"]["wireframe"] == (theirs["wireframe"], "bool")
    assert OPTIONS["view3d"]["edge_width"] == (theirs["edge_width"], "number", *EDGE_WIDTHS)


def test_rf3_the_wireframe_and_the_width_change_the_picture():
    """The pixels VTK paints with the options of a project written and opened again."""

    from ogr_coreblock.ui.view3d.scene import set_rendering_allowed
    from test_scene_r01_38_paint import require_painting

    require_painting()
    with program() as app:
        window = app.new_project()
        before = set_rendering_allowed(True)
        try:
            window.views.ensure_loaded()
            _tutorial_1(window)

            def picture(**view3d) -> np.ndarray:
                window.run_views("display_options_set", display={"view3d": {"wireframe": False, "edge_width": 1.5,
                                                                             **view3d}})
                view = window.views.all.panes["wedge"].view
                image = view.render_image(WIDTH, HEIGHT)
                return np.frombuffer(bytes(image.constBits()), dtype=np.uint8).copy()

            base = picture()
            assert np.array_equal(picture(), base)
            wire, wide = picture(wireframe=True), picture(edge_width=6.0)
            for found in (wire, wide, picture(wireframe=True, edge_width=6.0)):
                assert np.count_nonzero(found != base) > 500
            assert np.count_nonzero(picture(wireframe=True, edge_width=6.0) != wire) > 500
        finally:
            set_rendering_allowed(before)


def test_rf3_the_menu_of_a_view_and_the_options_say_the_same():
    with program() as app:
        window = app.new_project()
        with three_d(window) as views:
            wedge, planar = views.all.panes["wedge"], views.all.panes["planar"]
            steps = window.document.history.index
            assert not wedge.view.options().wireframe  # opening the views is no choice of the user
            wedge.view.actions()["wireframe"].trigger()
            assert window.document.project.section("views").option("view3d", "wireframe") is True
            assert window.document.history.index == steps + 1
            assert wedge.view.options().wireframe and planar.view.options().wireframe
            assert wedge.view.actions()["wireframe"].isChecked()
            window.do_undo()
            assert not wedge.view.options().wireframe and not planar.view.options().wireframe
            wedge.view.actions()["show_edges"].trigger()
            assert window.document.project.section("views").option("view3d", "edges") is False
            window.run_views("display_options_set", display={"view3d": {"edge_width": 4.0}})
            assert wedge.view.options().edge_width == planar.view.options().edge_width == 4.0


def test_rf3_the_dialog_offers_them_and_greys_what_the_wireframe_leaves_without_effect():
    with program() as app:
        window = app.new_project()
        window.run("slope_properties_set", water={"groundwater": {"method": "elevation", "elevation": -2.0}},
                   compute=False)
        window.changed()
        window.do_display_options()
        editor = window.views_dialog.editor
        wire, width = editor.options[("view3d", "wireframe")], editor.options[("view3d", "edge_width")]
        edges, water = editor.options[("view3d", "edges")], editor.options[("view3d", "water_contours")]
        assert width.value() == 1.5 and (width.minimum(), width.maximum()) == (1.0, 10.0) and width.decimals() == 1
        assert edges.isEnabled() and water.isEnabled()
        wire.setChecked(True)
        width.setValue(3.5)
        assert not edges.isEnabled() and edges.toolTip() and edges.isChecked()  # it keeps its value
        assert not water.isEnabled() and water.toolTip()
        assert window.actions_by_key["water_contours"].isEnabled()
        assert window.views_dialog.apply()
        view3d = window.document.project.section("views").display["view3d"]
        assert view3d["wireframe"] is True and view3d["edge_width"] == 3.5 and view3d["edges"] is True
        action = window.actions_by_key["water_contours"]
        assert not action.isEnabled() and "wireframe" in action.statusTip()
        editor.restore_action.trigger()
        assert not wire.isChecked() and width.value() == 1.5 and edges.isEnabled() and not edges.toolTip()
        window.views_dialog.reject()


# ------------------------------------------------------------ RF-5, the projects of before


def test_rf5_a_file_of_version_29_opens_with_faces_and_the_edges_it_had():
    with analyses():  # the samples were written with no analysis registered
        loaded = fileformat.from_bytes((DATA / "format_v29.ogrsb").read_bytes(), UNIT_KEYS)
        assert loaded.converted_from == 29
        view3d = loaded.project.section("views").display["view3d"]
        assert view3d["wireframe"] is False and view3d["edge_width"] == 1.5
        assert fileformat.to_bytes(loaded.project, loaded.results, "0.0.0", "0.0.0") == \
            (DATA / "format_v30.ogrsb").read_bytes()
