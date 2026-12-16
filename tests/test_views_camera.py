# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R01-09 in the window, off screen: the 3D views look at the face of the slope whatever its direction (RF-1), frame
the whole slope in the first picture and after each calculation (RF-4), keep it framed when they change size (RF-2),
and frame the slope or the block on demand (RF-3).

What is checked comes from the slope itself, not from what the code prints: the camera must look against the
direction the slope faces (its dip direction), and every vertex of the solid of the slope that the view draws must fall
inside its panel, projected with the projection of OGR-CoreBlock 015 (``camera.project``, the one VTK paints with).
"""

from __future__ import annotations

import math
from contextlib import contextmanager
from dataclasses import replace

import numpy as np
from _gui import folder, program, qapp
from test_views_window import three_d as _three_d
from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

from ogr_suprablock.api.ops import call
from ogr_suprablock.core.joints.model import with_family
from ogr_suprablock.core.slope.model import Slope

#: the directions of the slope of the validation of R01-09 (degrees)
FACINGS = (0.0, 45.0, 90.0, 185.0, 300.0)
#: the direction of the default slope (spec 002)
DEFAULT_FACING = Slope().face.dip_direction
ANALYSES = ("wedge", "planar", "toppling")


@contextmanager
def three_d(window):
    """The 3D views loaded and laid out in the window: the canvases have the size the window gives them (a view is
    made with the default size of a widget and placed by the next turn of the event loop)."""

    with _three_d(window) as views:
        qapp().processEvents()
        yield views


def _turned(project, azimuth: float):
    """``project`` turned about the vertical so that its slope faces ``azimuth``: the face, the upper face and the
    joints turn alike, so the same blocks form (the geometry is the same, only its direction changes)."""

    slope = project.section("slope")
    delta = azimuth - slope.face.dip_direction
    slope = replace(slope, face=replace(slope.face, dip_direction=azimuth % 360.0),
                    upper_face=replace(slope.upper_face, dip_direction=(slope.upper_face.dip_direction + delta) % 360.0))
    joints = project.section("joints")
    family = joints.families[0]
    turned = tuple(replace(o, dip_direction=(o.dip_direction + delta) % 360.0) for o in family.orientations)
    return project.with_section("slope", slope).with_section("joints", with_family(joints, 0, orientations=turned))


def _edit(window, project, what: str = "R01-09") -> None:
    window.document.edit(what, project)
    window.changed()
    qapp().processEvents()


def _shown(window, width: int = 1400, height: int = 900):
    window.resize(width, height)
    window.show()
    qapp().processEvents()
    return window


def _horizontal(azimuth: float) -> np.ndarray:
    t = math.radians(azimuth)
    return np.array([math.sin(t), math.cos(t), 0.0])


def _panels(pane):
    canvas = pane.view.canvas
    return [(key, rect) for key, _view, rect in canvas.panels()]


def _looks_at_the_face(pane, facing: float) -> bool:
    """Whether every panel of the view looks against the direction the slope faces: from in front of its face."""

    canvas = pane.view.canvas
    return all(float(np.dot(canvas.camera(key).direction, _horizontal(facing))) < -0.5 for key, _rect in _panels(pane))


def _slope_vertices(pane) -> np.ndarray:
    [slope] = [s for s in pane.data().surfaces if s.key == "slope"]
    return np.asarray(slope.vertices, dtype=float)


def _block_vertices(pane) -> np.ndarray:
    return np.vstack([b.vertices for b in pane.data().blocks])


def _outside(pane, points, key: str | None = None) -> int:
    """How many of ``points`` fall outside their panel (or behind the eye), in every panel or in ``key``."""

    from ogr_coreblock.ui.view3d.camera import project

    canvas = pane.view.canvas
    count = 0
    for k, rect in _panels(pane):
        if key is not None and k != key:
            continue
        pixels, depth = project(canvas.camera(k), points, rect.width(), rect.height())
        x, y = pixels[:, 0], pixels[:, 1]
        tol = 1e-6 * max(rect.width(), rect.height())
        count += int(((depth <= 0.0) | (x < -tol) | (x > rect.width() + tol) | (y < -tol)
                      | (y > rect.height() + tol)).sum())
    return count


# ------------------------------------------------------------ RF-1: the camera in front of the face


def test_a_project_opened_shows_the_face_of_its_slope_whatever_its_direction():
    """RF-1, validation: the slope at 0°, 45°, 90°, 185° and 300°, saved and opened in a window of its own."""

    with program() as app, folder() as where:
        maker = app.new_project()
        base = maker.document.project
        paths = {}
        for facing in FACINGS:
            path = where / f"slope_{int(facing)}.ogrsb"
            _edit(maker, _turned(base, facing))
            call(app.workspace, "project_save", project_id=maker.project_id, path=str(path), overwrite=True)
            paths[facing] = path
        for facing, path in paths.items():
            [window] = app.open_paths([str(path)])
            with three_d(_shown(window)) as views:
                for analysis in ANALYSES:
                    pane = views.all.panes[analysis]
                    assert _looks_at_the_face(pane, facing), (facing, analysis, pane.view.canvas.camera().direction)


def test_a_new_direction_of_the_slope_turns_the_views_to_its_face():
    """RF-1: from 185° to 45° (tutorial 1) and from 180° to 0° (the problem 3.2 of the verification of wedges)."""

    with program() as app:
        window = _shown(app.new_project())
        with three_d(window) as views:
            for before, after in ((DEFAULT_FACING, 45.0), (180.0, 0.0)):
                base = window.document.project
                _edit(window, _turned(base, before))
                for analysis in ANALYSES:
                    assert _looks_at_the_face(views.all.panes[analysis], before), (before, analysis)
                _edit(window, _turned(window.document.project, after))
                for analysis in ANALYSES:
                    assert _looks_at_the_face(views.all.panes[analysis], after), (after, analysis)
            # the tutorial 1 itself: its slope at 45°
            project = window.document.project.with_section("slope", TUTORIAL_1).with_section("joints",
                                                                                             TUTORIAL_1_JOINTS)
            _edit(window, _turned(project, DEFAULT_FACING))
            _edit(window, project, "Tutorial 1")
            for analysis in ANALYSES:
                assert _looks_at_the_face(views.all.panes[analysis], 45.0), analysis


def test_a_view_turned_by_the_user_stays_turned_until_the_slope_turns():
    """RF-1, «Casos límite»: a calculation with the same direction keeps the user's turn; a new direction does not."""

    from ogr_coreblock.ui.view3d.camera import orbit

    with program() as app:
        window = _shown(app.new_project())
        with three_d(window) as views:
            pane = views.all.panes["wedge"]
            canvas = pane.view.canvas
            canvas.set_camera("single", orbit(canvas.camera(), 150.0, 0.0))  # 60° about the vertical
            turned = canvas.camera().direction.copy()
            joints = window.document.project.section("joints")
            _edit(window, window.document.project.with_section("joints", with_family(
                joints, 0, orientations=joints.families[0].orientations[:3])))  # another result, the same slope
            assert np.allclose(canvas.camera().direction, turned)
            _edit(window, _turned(window.document.project, 45.0))
            assert _looks_at_the_face(pane, 45.0)


# ------------------------------------------------------------ RF-4: the whole slope in the first picture


def test_the_first_picture_holds_the_whole_slope_whatever_its_direction():
    """RF-4, validation: no vertex of the slope out of its view, with the slope at 0°, 45°, 90°, 185° and 300°, and
    the blocks inside too."""

    with program() as app, folder() as where:
        maker = app.new_project()
        base = maker.document.project
        for facing in FACINGS:
            path = where / f"slope_{int(facing)}.ogrsb"
            _edit(maker, _turned(base, facing))
            call(app.workspace, "project_save", project_id=maker.project_id, path=str(path), overwrite=True)
            [window] = app.open_paths([str(path)])
            with three_d(_shown(window)) as views:
                for analysis in ("wedge", "planar"):
                    pane = views.all.panes[analysis]
                    assert pane.data().blocks, (facing, analysis)
                    assert _outside(pane, _slope_vertices(pane)) == 0, (facing, analysis)
                    assert _outside(pane, _block_vertices(pane)) == 0, (facing, analysis)
                pane = views.all.panes["toppling"]  # without the slope drawn (the default), its blocks
                assert _outside(pane, _block_vertices(pane)) == 0, facing


def test_after_a_calculation_the_view_holds_the_whole_slope_again():
    """RF-4: the tutorial 1 (its slope at 45°), changed and computed again."""

    with program() as app:
        window = _shown(app.new_project())
        with three_d(window) as views:
            project = window.document.project.with_section("slope", TUTORIAL_1).with_section("joints",
                                                                                             TUTORIAL_1_JOINTS)
            _edit(window, project, "Tutorial 1")
            for analysis in ("wedge", "planar"):
                pane = views.all.panes[analysis]
                assert _outside(pane, _slope_vertices(pane)) == 0, analysis
            slope = window.document.project.section("slope")
            _edit(window, window.document.project.with_section("slope", replace(slope, face=replace(
                slope.face, height=30.0))))  # a taller slope
            for analysis in ("wedge", "planar"):
                pane = views.all.panes[analysis]
                assert _outside(pane, _slope_vertices(pane)) == 0, analysis
            tab = views.tab("wedge")  # the tab of an analysis: a larger view, the same
            views.area.show_key("wedge")
            qapp().processEvents()
            assert _outside(tab.pane, _slope_vertices(tab.pane)) == 0


# ------------------------------------------------------------ RF-2: the view keeps its framing when it changes size


def test_the_slope_stays_whole_while_the_window_changes_size():
    """RF-2, validation: 1400 × 900 → 700 × 1000 → 1400 × 900 (the case of maximizing, or of a theme that changes the
    margins), no vertex of the slope out of any view at any step; the same in the four views."""

    with program() as app:
        window = _shown(app.new_project())
        with three_d(window) as views:
            project = window.document.project.with_section("slope", TUTORIAL_1).with_section("joints",
                                                                                             TUTORIAL_1_JOINTS)
            _edit(window, project, "Tutorial 1")
            for width, height in ((700, 1000), (1400, 900), (1900, 600)):
                window.resize(width, height)
                qapp().processEvents()
                for analysis in ("wedge", "planar"):
                    pane = views.all.panes[analysis]
                    assert _outside(pane, _slope_vertices(pane)) == 0, (width, height, analysis)
            pane = views.all.panes["wedge"]
            pane.view.actions()["four_views"].trigger()
            qapp().processEvents()
            assert len(_panels(pane)) == 4
            pane.frame_cameras()  # the four panels framed as the view frames them
            for width, height in ((700, 1000), (1400, 900)):
                window.resize(width, height)
                qapp().processEvents()
                assert _outside(pane, _slope_vertices(pane)) == 0, (width, height)


def test_a_view_the_user_brought_closer_keeps_its_centre_and_its_short_side_when_it_changes_size():
    """RF-2: the user's camera is not framed again; it keeps its centre and what fits across the short side of the view
    (plan, decision 3: in perspective the distance goes with the sine of the smaller half angle)."""

    from ogr_coreblock.ui.view3d.camera import pan, zoom

    with program() as app:
        window = _shown(app.new_project())
        with three_d(window) as views:
            pane = views.all.panes["wedge"]
            canvas = pane.view.canvas
            mine = zoom(pan(canvas.camera(), 20.0, 10.0, canvas.width(), canvas.height()), 1.5)
            canvas.set_camera("single", mine)
            w0, h0 = canvas.width(), canvas.height()
            window.resize(1900, 600)
            qapp().processEvents()
            w1, h1 = canvas.width(), canvas.height()
            assert (w1 / h1 > 1.0) != (w0 / h0 > 1.0), "the view should go from tall to wide"
            after = canvas.camera()
            assert np.allclose(after.focal, mine.focal) and np.allclose(after.direction, mine.direction)

            def smaller_half_angle(width, height):
                half_v = math.radians(mine.angle) / 2.0
                return min(half_v, math.atan(math.tan(half_v) * width / height))

            # the radius of what fits across the short side, d · sin(smaller half angle), is the same
            assert math.isclose(after.distance * math.sin(smaller_half_angle(w1, h1)),
                                mine.distance * math.sin(smaller_half_angle(w0, h0)), rel_tol=1e-9)


# ------------------------------------------------------------ RF-3: zoom to the slope, zoom to the block


def test_the_orders_to_frame_the_slope_or_the_block_are_in_a_menu_and_the_search_and_grey_with_their_reason():
    from ogr_ui.testing import commands, menus

    with program() as app:
        window = _shown(app.new_project())
        actions = window.actions_by_key
        assert menus.unreachable(window, actions) == []
        names = commands.names(commands.find(window, "zoom"))
        assert "Zoom to Slope" in names and "Zoom to Block" in names
        window.refresh_actions()
        assert not actions["zoom_slope"].isEnabled()  # VTK not loaded yet
        assert "being prepared" in actions["zoom_slope"].statusTip()
        with three_d(window):
            window.refresh_actions()
            assert actions["zoom_slope"].isEnabled() and actions["zoom_block"].isEnabled()
            # «View > 3D View»: the two in the place of «Zoom to fit» of OGR-CoreBlock
            window._fill_view3d_menu()
            texts = [a.text() for a in window.view3d_menu.actions()]
            assert "Zoom to Slope" in texts and "Zoom to Block" in texts and "Zoom to fit" not in texts
            window.views.open_stereonet()  # a tab without a 3D view
            window.refresh_actions()
            assert not actions["zoom_block"].isEnabled()
            assert "has none" in actions["zoom_block"].statusTip()


def test_zoom_to_block_and_zoom_to_slope_and_back():
    """RF-3: the block fills the view and the slope is cut; the slope comes whole again; «Previous view» goes back; the
    target stays after a calculation, and «Zoom to fit» of OGR-CoreBlock is the block."""

    with program() as app:
        window = _shown(app.new_project())
        with three_d(window) as views:
            pane = views.all.panes["wedge"]
            canvas = pane.view.canvas
            views.activate("wedge")
            assert _outside(pane, _slope_vertices(pane)) == 0
            whole = canvas.camera().copy()
            window.actions_by_key["zoom_block"].trigger()
            assert pane.framing == "block"
            assert _outside(pane, _block_vertices(pane)) == 0 and _outside(pane, _slope_vertices(pane)) > 0
            assert np.allclose(canvas.camera().direction, whole.direction)  # it looks where it looked
            pane.view.previous_view()
            assert canvas.camera().same(whole)
            window.actions_by_key["zoom_block"].trigger()
            slope = window.document.project.section("slope")
            _edit(window, window.document.project.with_section("slope", replace(slope, face=replace(
                slope.face, height=18.0))))  # computed again: still the block
            assert pane.framing == "block" and _outside(pane, _slope_vertices(pane)) > 0
            window.actions_by_key["zoom_slope"].trigger()
            assert pane.framing == "slope" and _outside(pane, _slope_vertices(pane)) == 0
            pane.view.actions()["zoom_fit"].trigger()  # «Zoom to fit» of OGR-CoreBlock (its context menu)
            assert pane.framing == "block"
            pane.view.actions()["view_front"].trigger()  # a view of OGR-CoreBlock
            assert canvas.camera().view == "front" and _outside(pane, _block_vertices(pane)) == 0
            window.actions_by_key["zoom_slope"].trigger()
            pane.view.actions()["view_perspective"].trigger()  # framed on the target of the view: the slope
            assert _outside(pane, _slope_vertices(pane)) == 0
            assert _looks_at_the_face(pane, DEFAULT_FACING)


# ------------------------------------------------------------ framing.py, the numbers


def test_the_relative_framing_keeps_what_fits_across_the_short_side():
    """Plan, decision 3, with numbers worked out here: parallel, half height 10 m in a panel 400 × 200 (the short side
    is the height, 10 m) → 200 × 400 (the short side is the width: half width 10 m, half height 20 m); perspective, 30°
    of vertical angle, distance 100 m, 400 × 200 → 200 × 400."""

    from ogr_coreblock.ui.view3d.camera import Camera

    from ogr_suprablock.gui.views.framing import kept

    parallel = Camera(np.zeros(3), np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0]), 50.0, True, 10.0)
    out = kept(parallel, (400, 200), (200, 400))
    assert math.isclose(out.scale, 20.0) and math.isclose(out.scale * 200 / 400, 10.0)
    assert math.isclose(kept(out, (200, 400), (400, 200)).scale, 10.0)
    assert math.isclose(kept(parallel, (400, 200), (800, 400)).scale, 10.0)  # the same shape: no change
    perspective = Camera(np.zeros(3), np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0]), 100.0, False)
    out = kept(perspective, (400, 200), (200, 400))
    half_v = math.radians(15.0)
    half_h = math.atan(math.tan(half_v) * 0.5)  # the short side, the width, in the panel 200 × 400
    assert math.isclose(out.distance, 100.0 * math.sin(half_v) / math.sin(half_h))
    assert math.isclose(kept(out, (200, 400), (400, 200)).distance, 100.0)
    assert np.allclose(out.focal, perspective.focal) and np.allclose(out.direction, perspective.direction)
