# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-06: the 3D views paint what the table and the status bar say, without waiting for the mouse.

The window is shown off screen with VTK not painting (as ``test_views_window.py``): Qt still sends its paint events,
and a filter on each canvas counts them and keeps what the canvas held when it painted (its data, its options, its
drags). The criterion is outside the code: what is painted is the result of that moment, as the review saw it was
not (in the tab of an analysis, the blocks and the factor of safety of the model before)."""

from __future__ import annotations

from dataclasses import replace

from _gui import program, qapp
from PySide6.QtCore import QEvent, QObject, QPoint, Qt
from PySide6.QtTest import QTest

from test_views_window import _tutorial_1, three_d

ANALYSES = ("toppling", "planar", "wedge")


class Painted(QObject):
    """What a canvas painted: one entry per paint event, with its data, options and drags at that moment."""

    def __init__(self, canvas) -> None:
        super().__init__(canvas)
        self.canvas = canvas
        self.paints: list = []
        canvas.installEventFilter(self)

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt API)
        if event.type() == QEvent.Type.Paint:
            self.paints.append((self.canvas.data(), self.canvas.options(), self.canvas.drags()))
        return False

    def clear(self) -> None:
        self.paints.clear()

    def count(self) -> int:
        return len(self.paints)

    def last_data(self):
        return self.paints[-1][0] if self.paints else None

    def last_options(self):
        return self.paints[-1][1] if self.paints else None


def _settle() -> None:
    for _ in range(4):
        qapp().processEvents()


def _shown(app):
    window = app.new_project()
    window.resize(1400, 900)
    window.show()
    _settle()
    return window


def _dip(window, dip: float) -> None:
    """A new calculation: the slope face at ``dip``."""

    document = window.document
    slope = document.project.section("slope")
    document.edit(f"Dip {dip}", document.project.with_section("slope", replace(slope, face=replace(slope.face, dip=dip))))
    window.changed()
    _settle()


def _in_tab(views, analysis: str):
    views.area.show_key(analysis)
    _settle()
    return views.tab(analysis).pane


def _block_point(canvas) -> QPoint:
    """A pixel of the canvas over a block."""

    w, h = canvas.width(), canvas.height()
    for fy in (0.5, 0.45, 0.55, 0.4, 0.6, 0.35, 0.65):
        for fx in (0.5, 0.45, 0.55, 0.4, 0.6, 0.35, 0.65, 0.3, 0.7):
            point = QPoint(int(w * fx), int(h * fy))
            if canvas.key_at(point.toPointF()) is not None:
                return point
    raise AssertionError("no block under the canvas")


# ------------------------------------------------------------ RF-1: a new calculation


def test_a_new_calculation_is_painted_in_the_tab_of_each_analysis():
    with program() as app:
        window = _shown(app)
        with three_d(window) as views:
            _tutorial_1(window)
            _settle()
            for analysis in ANALYSES:
                pane = _in_tab(views, analysis)
                painted = Painted(pane.view.canvas)
                for dip in (60.0, 72.0):
                    painted.clear()
                    _dip(window, dip)
                    assert painted.count() >= 1, (analysis, dip, "the view kept the picture of the model before")
                    assert painted.last_data() is pane.data(), (analysis, dip)
                    assert painted.last_data().title == pane.title()
            toppling = views.tab("toppling").pane
            assert toppling.title() == window.status_slots["toppling"].text()  # what the status bar says


def test_a_new_calculation_is_painted_once_in_each_view():
    with program() as app:
        window = _shown(app)
        with three_d(window) as views:
            _tutorial_1(window)
            _settle()
            painted = {k: Painted(p.view.canvas) for k, p in views.all.panes.items()}
            _dip(window, 60.0)
            assert {k: p.count() for k, p in painted.items()} == {k: 1 for k in painted}
            pane = _in_tab(views, "toppling")
            one = Painted(pane.view.canvas)
            _dip(window, 72.0)  # data, options and edges in one go: one paint
            assert one.count() == 1 and one.last_data() is pane.data()


def test_another_row_of_the_table_is_painted():
    with program() as app:
        window = _shown(app)
        with three_d(window) as views:
            _tutorial_1(window)
            pane = _in_tab(views, "wedge")
            painted = Painted(pane.view.canvas)
            model = views.table.model
            critical = model.row_of(model.critical)
            other = next(r for r in range(model.rowCount()) if r != critical)
            views.table.view.selectRow(other)
            _settle()
            assert pane.footer.text() == f"Block {model.row_id(other)}"
            assert painted.count() >= 1 and painted.last_data() is pane.data()


# ------------------------------------------------------------ RF-1: the controls of the program and of the view


def test_the_controls_of_the_program_are_painted():
    with program() as app:
        window = _shown(app)
        with three_d(window) as views:
            _tutorial_1(window)
            pane = _in_tab(views, "wedge")
            canvas = pane.view.canvas
            painted = Painted(canvas)
            pane.set_opacity(0.5)
            _settle()
            assert painted.count() >= 1 and painted.last_options().opacity == 0.5
            painted.clear()
            edges = canvas.options().show_edges
            pane.set_edges(not edges)
            _settle()
            assert painted.count() >= 1 and painted.last_options().show_edges is (not edges)
            painted.clear()
            pane.view.set_options(replace(canvas.options(), separation=0.5))
            _settle()
            assert painted.count() >= 1 and painted.last_options().separation == 0.5
            painted.clear()
            window.do_reset_block()  # View > the block back in place
            _settle()
            assert painted.count() >= 1 and painted.last_options().separation == 0.0


def test_the_orders_of_the_view_are_painted():
    with program() as app:
        window = _shown(app)
        with three_d(window) as views:
            _tutorial_1(window)
            pane = _in_tab(views, "toppling")
            view, canvas = pane.view, pane.view.canvas
            painted = Painted(canvas)
            actions = view.actions()
            point = _block_point(canvas)
            chosen = canvas.key_at(point.toPointF())
            QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
            _settle()
            assert view.selection() == chosen
            for key, shown in (("hide_block", lambda o: o.hidden == (chosen,)),
                               ("show_all_blocks", lambda o: o.hidden == ()),
                               ("four_views", lambda o: o.layout == "quad"),
                               ("four_views", lambda o: o.layout == "single"),
                               ("show_labels", lambda o: o.show_labels is not None)):
                painted.clear()
                actions[key].trigger()
                _settle()
                assert painted.count() >= 1, key
                assert shown(painted.last_options()), key


# ------------------------------------------------------------ RF-1: the mouse on the view


def test_a_click_on_a_block_its_drag_and_escape_are_painted():
    with program() as app:
        window = _shown(app)
        with three_d(window) as views:
            _tutorial_1(window)
            pane = _in_tab(views, "wedge")
            canvas = pane.view.canvas
            painted = Painted(canvas)
            point = _block_point(canvas)
            key = canvas.key_at(point.toPointF())
            painted.clear()
            QTest.mouseClick(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
            _settle()
            assert canvas.selection() == key and painted.count() >= 1
            # a drag along the way the block can move (outwards only): the first direction of the screen that moves it
            for dx, dy in ((1, -1), (-1, -1), (1, 1), (-1, 1), (1, 0), (-1, 0), (0, 1), (0, -1)):
                painted.clear()
                QTest.mousePress(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
                for step in range(1, 7):
                    QTest.mouseMove(canvas, point + QPoint(10 * step * dx, 10 * step * dy))
                    _settle()
                moved = canvas.drags().copy()
                during = painted.count()
                last = painted.paints[-1][2] if painted.paints else None
                QTest.mouseRelease(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                                   point + QPoint(60 * dx, 60 * dy))
                _settle()
                if moved.any():
                    break
            assert moved.any(), "no drag moved the block"
            assert during >= 1, "the block dragged stayed where it was on the screen"
            assert (last == moved).all()  # painted where it was dragged to, before letting it go
            painted.clear()
            window.do_reset_block()  # View > the block back in place: only the drag to undo, no separation
            _settle()
            assert painted.count() >= 1 and not painted.paints[-1][2].any()
            # Escape in the middle of a drag: the block back where it was, on the screen too (the gesture is undone)
            QTest.mousePress(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
            for step in range(1, 7):
                QTest.mouseMove(canvas, point + QPoint(10 * step * dx, 10 * step * dy))
                _settle()
            assert canvas.drags().any()
            painted.clear()
            QTest.keyClick(canvas, Qt.Key.Key_Escape)
            _settle()
            assert painted.count() >= 1 and not painted.paints[-1][2].any()
            QTest.mouseRelease(canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
            _settle()


# ------------------------------------------------------------ RF-2: a view that is not shown


def test_a_view_behind_another_tab_is_painted_when_it_is_shown():
    with program() as app:
        window = _shown(app)
        with three_d(window) as views:
            _tutorial_1(window)
            pane = _in_tab(views, "toppling")
            views.area.show_key("all")
            _settle()
            painted = Painted(pane.view.canvas)
            _dip(window, 60.0)
            assert painted.count() == 0  # behind the tab of «All Analyses»: nothing to paint
            views.area.show_key("toppling")
            _settle()
            assert painted.count() >= 1 and painted.last_data() is pane.data()
            assert painted.last_data().title == pane.title()
