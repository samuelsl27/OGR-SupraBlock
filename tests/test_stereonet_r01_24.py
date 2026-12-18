# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-24: the stereonet with many joints.

The labels never on top of each other and the rest named under the cursor (RF-1, the widget of OGR-CoreBlock 014,
guarded here with as many joints as the project of the review: 111), the net that opens with the poles alone when there
are more than 12 joints and the project keeps no options of its own (RF-2), and every colour readable on the canvas of
the theme active, given again when the theme changes (RF-3; WCAG 2.1, 1.4.3 and 1.4.11).
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
from _gui import program, qapp, theme_put_back
from PySide6.QtCore import QEvent, QPointF, QRectF, Qt
from PySide6.QtGui import QImage, QMouseEvent, QPainter

from ogr_coreblock.ui.colours import contrast_ratio
from ogr_coreblock.ui.stereonet import StereonetOptions
from ogr_ui.themes import apply_theme, theme_color

from ogr_suprablock.core.joints.model import Orientation, with_family
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.views.model import COLOURS, default_display
from ogr_suprablock.core.views.stereo import stereo_data
from ogr_suprablock.gui.views import stereonet_tab
from ogr_suprablock.gui.views.stereonet_tab import MANY_JOINTS, StereonetTab, readable, stereonet_data

from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

SIZE = 800  # the picture of «Copy image» (spec 010, RF-24)


def _orientations(count: int) -> tuple:
    """``count`` joints spread over the net as those of the project of the review (dips 10° to 85°, every direction),
    always the same (a generator of its own: no global seed)."""

    rng = np.random.default_rng(24)
    return tuple(Orientation(float(d), float(a), "p1")
                 for d, a in zip(rng.uniform(10.0, 85.0, count).round(), rng.uniform(0.0, 360.0, count).round()))


def _joints(count: int | None):
    """The joints of tutorial 1 of the wedge (None), or ``count`` of them spread over the net."""

    return TUTORIAL_1_JOINTS if count is None else with_family(TUTORIAL_1_JOINTS, 0,
                                                               orientations=_orientations(count))


def _project(count: int | None):
    return default_project("metric_kpa").with_section("slope", TUTORIAL_1).with_section("joints", _joints(count))


def _window_with(app, count: int | None):
    window = app.new_project()
    document = window.document
    project = document.project.with_section("slope", TUTORIAL_1).with_section("joints", _joints(count))
    document.edit("R01-24", project)
    window.changed()
    return window


# ------------------------------------------------------------ RF-1: the labels of the widget of the core


def test_with_111_joints_no_label_is_on_another_and_a_pole_without_one_names_itself():
    qapp()
    project = _project(111)
    tab = StereonetTab()
    try:
        display = default_display()
        tab.widget.set_data(stereonet_data(stereo_data(project, {}), display))
        tab.widget.set_options(StereonetOptions())  # every label it can: the circles on
        canvas = tab.widget.canvas
        placed = []
        original = canvas.label_places

        def record(*args, **kwargs):
            found = original(*args, **kwargs)
            placed[:] = found
            return found

        canvas.label_places = record  # on this canvas only (rule 5: nothing shared changes)
        image = QImage(SIZE, SIZE, QImage.Format_ARGB32)
        painter = QPainter(image)
        canvas.render_into(painter, QRectF(0, 0, SIZE, SIZE))
        painter.end()
        del canvas.label_places
        data = canvas.data()
        assert len([p for p in data.planes if p.key.startswith("joint_")]) == 111
        assert 0 < len(placed) < len(data.planes)  # it shows those that fit, not all
        boxes = [box for _text, _colour, box in placed]
        for i, one in enumerate(boxes):
            for other in boxes[i + 1:]:
                assert not one.intersects(other), (one, other)

        # a joint without a label says its name under the cursor (the status bar of the window)
        canvas.resize(SIZE, SIZE)
        named = {text.split(" - ")[0] for text, _c, _b in placed}
        layout = canvas.current_layout()
        poles = canvas.to_pixels(canvas.scene().poles, layout)
        k, plane = next((k, p) for k, p in enumerate(data.planes) if p.key.startswith("joint_")
                        and p.name.split(" - ")[0] not in named and np.isfinite(poles[k]).all())
        said = []
        tab.widget.status_text.connect(said.append)
        point = QPointF(*poles[k])
        canvas.mouseMoveEvent(QMouseEvent(QEvent.MouseMove, point, point, Qt.NoButton, Qt.NoButton, Qt.NoModifier))
        assert said and plane.name in said[-1], (plane.name, said)
    finally:
        tab.deleteLater()


# ------------------------------------------------------------ RF-2: the poles alone with many joints


def test_more_than_12_joints_open_with_the_poles_alone_and_12_with_everything():
    assert MANY_JOINTS == 12
    with program() as app:
        for count, circles in ((12, True), (13, False)):
            window = _window_with(app, count)
            window.do_stereonet()
            options = window.views.stereonet.widget.options()
            assert options.show_planes is circles and options.show_intersections is circles, count
            assert options.show_poles
            window.closing_quietly = True
            window.close()


def test_the_options_kept_in_the_project_win_and_opening_the_tab_keeps_none():
    with program() as app:
        window = _window_with(app, 30)
        before = window.document.project.section("views").display["stereonet"]["options"]
        modified = window.document.modified
        window.do_stereonet()
        assert dict(window.document.project.section("views").display["stereonet"]["options"]) == dict(before) == {}
        assert window.document.modified == modified  # opening the tab is no edit
        # the user turns the circles on: it is kept, and wins with 30 joints
        widget = window.views.stereonet.widget
        widget.set_options(replace(widget.options(), show_planes=True))
        qapp().processEvents()
        kept = window.document.project.section("views").display["stereonet"]["options"]
        assert kept["show_planes"] is True
        window.views.refresh_stereonet()
        assert widget.options().show_planes


# ------------------------------------------------------------ RF-3: the colours on the canvas of the theme


def test_readable_keeps_a_colour_that_reads_and_brings_one_that_does_not_to_the_ink():
    assert readable("#000000", "#ffffff", "#202020", 4.5) == "#000000"
    darker = readable("#ffe066", "#fafafa", "#202020", 3.0)
    assert contrast_ratio(darker, "#fafafa") >= 3.0 and darker != "#ffe066"
    lighter = readable("#6a1b9a", "#1f1f1f", "#e0e0e0", 4.5)
    assert contrast_ratio(lighter, "#1f1f1f") >= 4.5
    # just enough: one step less would not reach it
    assert contrast_ratio(lighter, "#1f1f1f") < 4.5 + 1.5


def test_every_colour_of_the_stereonet_reads_in_both_themes():
    qapp()
    project = _project(None)
    results = {k: r.data for k, r in compute(project).items()}
    viewed = {"wedge": results["wedge"]["wedges"][0], "planar": (results["planar"]["blocks"] or [None])[0]}
    viewed = {k: v for k, v in viewed.items() if v is not None}
    display = default_display()
    display["stereonet"]["kinematic_limits"] = True
    with theme_put_back():
        for name in ("light", "dark"):
            apply_theme(qapp(), name)
            background = theme_color("canvas_bg", name)
            data = stereonet_data(stereo_data(project, results, viewed=viewed), display)
            for item in data.planes + data.lines:
                assert contrast_ratio(item.colour, background) >= 4.5, (name, item.key, item.colour)
            for item in data.intersections + data.cones:
                if item.colour is not None:
                    assert contrast_ratio(item.colour, background) >= 3.0, (name, item.key, item.colour)
            assert any(i.colour is not None for i in data.intersections)  # the one in view: the yellow of the row
    # a colour that reads is drawn as chosen
    assert stereonet_tab.readable(COLOURS["stereo_wedge"], theme_color("canvas_bg", "light"),
                                  theme_color("ink", "light"), 4.5) == COLOURS["stereo_wedge"]


def test_changing_the_theme_gives_the_stereonet_its_colours_again():
    with program() as app:
        window = _window_with(app, None)
        window.do_stereonet()
        widget = window.views.stereonet.widget
        light = {p.key: p.colour for p in widget.data().planes}
        app.change_theme("dark")
        dark = {p.key: p.colour for p in widget.data().planes}
        assert light["joint_2"] != dark["joint_2"]  # the purple of toppling, 1.76 on the dark canvas as chosen
        assert contrast_ratio(dark["joint_2"], theme_color("canvas_bg", "dark")) >= 4.5
        app.change_theme("light")
        assert {p.key: p.colour for p in widget.data().planes} == light
