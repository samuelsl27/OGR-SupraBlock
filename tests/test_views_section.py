# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010, RF-4, RF-5, RF-22, RF-26, RF-27: the 2D section in the window, its labels that never cover each other,
its forces as the options say, the coordinates under the pointer and the phreatic surface drawn with clicks."""

from __future__ import annotations

from dataclasses import replace

from _gui import program, qapp
from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest

from ogr_suprablock.core.views.model import default_display

from test_views_window import _tutorial_1


def _paint(section):
    section.resize(900, 600)
    image = section.render_image(900, 600)
    assert not image.isNull()
    return image


def test_the_labels_of_the_dimensions_never_overlap():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        for analysis in ("wedge", "planar", "toppling"):
            section = window.views.tab(analysis).section
            _paint(section)
            labels = section.labels
            assert len(labels) >= 3, analysis
            for i, a in enumerate(labels):
                for b in labels[i + 1:]:
                    assert not a.intersects(b), (analysis, a, b)


def test_the_options_of_the_2d_view_move_the_drawing():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        section = window.views.tab("planar").section
        _paint(section)
        assert {"weight", "driving", "normal"} <= set(section.drawn_forces) and section.labels
        window.run_views("display_options_set", display={"view2d": {"driving_normal": False, "dimensions": False}})
        section = window.views.tab("planar").section
        _paint(section)
        assert not {"weight", "driving", "normal"} & set(section.drawn_forces) and not section.labels
        assert window.document.history.undo_name() == "Display options"


def test_the_pointer_gives_the_coordinates_in_the_frame_of_spec_007():
    with program() as app:
        window = app.new_project()
        tab = window.views.tab("wedge")
        section = tab.section
        section.resize(800, 600)
        seen = []
        section.status.connect(seen.append)
        origin = section.to_screen(0.0, 0.0)
        from PySide6.QtCore import QEvent
        from PySide6.QtGui import QMouseEvent
        from PySide6.QtWidgets import QApplication

        move = QMouseEvent(QEvent.Type.MouseMove, origin, section.mapToGlobal(origin), Qt.MouseButton.NoButton,
                           Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(section, move)
        assert seen and seen[-1].startswith("x = ") and "z = " in seen[-1]
        x, z = section.to_model(QPointF(origin))
        assert abs(x) < 0.2 and abs(z) < 0.2


def test_the_phreatic_surface_drawn_with_clicks_is_one_step_and_escape_cancels():
    with program() as app:
        window = app.new_project()
        views = window.views
        window.do_phreatic_add()  # from «All Analyses»: the tab of the active analysis opens (B6)
        tab = views.active_tab()
        assert tab is not None and views.area.active_key() == "wedge" and tab.section.drawing == []
        assert not window.actions_by_key["phreatic_add"].isEnabled()
        section = tab.section
        section.resize(800, 600)
        QTest.keyClick(section, Qt.Key.Key_Escape)
        assert section.drawing is None and window.actions_by_key["phreatic_add"].isEnabled()
        window.do_phreatic_add()
        for x, z in ((-12.0, -6.0), (-20.0, -5.0), (10.0, -4.0)):  # the second goes left: refused
            QTest.mouseClick(section, Qt.MouseButton.LeftButton, pos=section.to_screen(x, z).toPoint())
        assert len(section.drawing) == 2
        QTest.keyClick(section, Qt.Key.Key_Return)
        qapp().processEvents()
        surface = window.document.project.section("water").phreatic_surface
        assert len(surface) == 2 and abs(surface[0][0] + 12.0) < 0.2 and abs(surface[1][1] + 4.0) < 0.2
        assert window.document.history.undo_name() == "Phreatic surface"
        assert section.section.phreatic and len(section.section.phreatic_extension) == 2


def test_t_opens_the_table_with_the_points_clicked():
    with program() as app:
        window = app.new_project()
        window.do_phreatic_add()
        section = window.views.active_tab().section
        section.resize(800, 600)
        for x, z in ((-12.0, -6.0), (10.0, -4.0)):
            section.add_point(x, z)
        QTest.keyClick(section, Qt.Key.Key_T)
        points = window.water_dialog.editor.points()
        assert points == [(-12.0, -6.0), (10.0, -4.0)]
        window.water_dialog.reject()
