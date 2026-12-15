# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-07: what is typed on a cell of a table is what stays in it, from the first key, in every numeric table
of the program.

A click selects a cell and the first key opens its editor with that key in it (``AnyKeyPressed``); a double click or
F2 opens it with its value selected. The keys go one by one to the widget with the focus, with the events running
between them, as a person types: a selection put off to the next turn of the events (``singleShot(0)``) runs between
the first key and the second, which is how «70» became «0» in the review. The criterion is outside the code: what is
typed is what is kept."""

from __future__ import annotations

from _gui import program
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractItemView, QAbstractSpinBox, QApplication, QLineEdit

TYPED = ("70", "125.5", "-3")
#: milliseconds between a click and a key, or two keys
PAUSE = 20


def _open(view, row: int, column: int, double: bool = False) -> None:
    """A click (or a double click) on the cell ``row``, ``column`` of ``view``, with the events run after."""

    view.window().show()
    view.window().activateWindow()
    view.setFocus()
    _pause()
    centre = view.visualRect(view.model().index(row, column)).center()
    QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=centre)
    if double:
        QTest.mouseDClick(view.viewport(), Qt.MouseButton.LeftButton, pos=centre)
    _pause()


def _pause() -> None:
    """The events of a short while: what was put off to the next turn of the events has run (a click and a key, or
    two keys, are never closer for a person)."""

    QTest.qWait(PAUSE)


def _type(view, text: str) -> None:
    """Each key of ``text`` to the widget with the focus, the events run between them (a person typing)."""

    for key in text:
        QTest.keyClick(QApplication.focusWidget() or view, key)
        _pause()


def _line(view) -> QLineEdit:
    """The line of the editor open in ``view``."""

    assert view.state() == QAbstractItemView.State.EditingState, "no cell is being edited"
    widget = QApplication.focusWidget()
    if isinstance(widget, QAbstractSpinBox):
        widget = widget.lineEdit()
    assert isinstance(widget, QLineEdit), widget
    return widget


def _body(line: QLineEdit) -> str:
    return line.text().removesuffix("°").strip()


def _press(view, key) -> None:
    QTest.keyClick(QApplication.focusWidget() or view, key)
    _pause()


def _close(view) -> None:
    """Escape: the cell as it was."""

    _press(view, Qt.Key.Key_Escape)


def _typed_with_one_click(view, row: int, column: int, text: str) -> str:
    _open(view, row, column)
    _type(view, text)
    written = _body(_line(view))
    _close(view)
    return written


# ------------------------------------------------------------ the tables with an editor of their own


def _panel(window):
    return window.joint_panel.table


def _orientations(window):
    window.do_joint_orientations()
    return window.joint_dialog.editor.table.view


def _both(window):
    """The two tables whose editor selects its value on entering: the panel (column of the dip direction) and the
    orientations of a set (OGR-CoreBlock), with that column."""

    return ((_panel(window), 3), (_orientations(window), 1))


def test_one_click_and_what_is_typed_stays_whole_in_the_panel_and_in_the_orientations():
    """RF-1: «70», «125.5» and «-3» with one click, each key kept."""

    with program() as app:
        window = app.new_project()
        for view, column in _both(window):
            for text in TYPED:
                assert _typed_with_one_click(view, 0, column, text) == text, (type(view).__name__, text)


def test_one_click_and_enter_apply_the_value_typed():
    """RF-1: what is typed is what is applied: the panel through the API (one step), the orientations in the rows of
    the dialog."""

    with program() as app:
        window = app.new_project()
        view = _panel(window)
        for text, value in (("70", 70.0), ("125.5", 125.5)):
            _open(view, 0, 3)
            _type(view, text)
            _press(view, Qt.Key.Key_Return)
            _pause()  # the panel applies after its editor has closed
            assert window.document.project.section("joints").families[0].orientations[0].dip_direction == value
        view = _orientations(window)
        for row, (text, value) in enumerate((("70", 70.0), ("125.5", 125.5))):
            _open(view, row, 1)
            _type(view, text)
            _press(view, Qt.Key.Key_Return)
            assert window.joint_dialog.editor.table.rows()[row].dip_direction == value


def test_a_double_click_or_f2_opens_the_cell_with_its_value_selected():
    """RF-2: the value selected whole, and what is typed takes its place."""

    with program() as app:
        window = app.new_project()
        for view, column in _both(window):
            for text in TYPED:
                _open(view, 1, column, double=True)
                line = _line(view)
                assert line.selectedText() == _body(line) != "", (type(view).__name__, line.text())
                _type(view, text)
                assert _body(_line(view)) == text, (type(view).__name__, text)
                _close(view)
            _open(view, 1, column)
            _press(view, Qt.Key.Key_F2)
            line = _line(view)
            assert line.selectedText() == _body(line) != ""
            _close(view)


def test_a_double_click_then_select_all_then_typing_keeps_every_key():
    """RF-1, RF-2: the way the cases were built in the review (double click, Ctrl+A, the number)."""

    with program() as app:
        window = app.new_project()
        for view, column in _both(window):
            _open(view, 2, column, double=True)
            QTest.keyClick(QApplication.focusWidget(), Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
            _pause()
            _type(view, "70")
            assert _body(_line(view)) == "70", type(view).__name__
            _close(view)


def test_a_first_key_that_does_not_go_in_leaves_the_value_selected():
    """Edge case: a letter does not go into a number box; the value stays selected and the next figure takes its
    place."""

    with program() as app:
        window = app.new_project()
        for view, column in _both(window):
            assert _typed_with_one_click(view, 0, column, "a7") == "7", type(view).__name__


def test_the_keys_that_open_no_cell_still_reach_the_dialog():
    """The watch of the orientations lets every key through: Escape on the table, with no cell open, closes the
    dialog as before."""

    with program() as app:
        window = app.new_project()
        view = _orientations(window)
        closed = []
        window.joint_dialog.finished.connect(closed.append)
        _open(view, 0, 1)
        assert view.state() != QAbstractItemView.State.EditingState
        _press(view, Qt.Key.Key_Escape)
        assert closed


# ------------------------------------------------------------ the tables with the text editor of Qt


def _typed_in_every_way(view, row: int, column: int) -> None:
    for text in TYPED:
        assert _typed_with_one_click(view, row, column, text) == text, (view.objectName(), text)


def test_the_phreatic_surface_keeps_every_key():
    """RF-1: the table of the points of the phreatic surface (spec 007)."""

    with program() as app:
        window = app.new_project()
        window.run("phreatic_surface_set", points=[[-10.0, -5.0], [15.0, -5.0]], compute=False)
        window.changed()
        window.do_phreatic_edit()
        _typed_in_every_way(window.water_dialog.editor.table, 1, 0)


def test_the_point_loads_keep_every_key():
    """RF-1: the table of the point loads (spec 008), its magnitude."""

    with program() as app:
        window = app.new_project()
        window.do_point_loads()
        editor = window.load_dialog.editor
        editor.add_rows(1)
        _typed_in_every_way(editor.table, 0, 2)


def test_the_joint_statistics_keep_every_key():
    """RF-1: the statistics of the joints of a probabilistic analysis (spec 012), a standard deviation."""

    from _probabilistic import tutorial_5

    from ogr_suprablock.gui.probabilistic.joint_statistics import STD

    with program() as app:
        window = app.new_project()
        app.set_auto_compute(False)
        window.document.edit("Tutorial 5", tutorial_5(samples=4))
        window.changed()
        window.do_joint_statistics()
        _typed_in_every_way(window.joint_statistics_dialog.editor.table, 1, STD)


def test_the_table_of_a_user_defined_bolt_and_the_factors_of_a_standard_keep_every_key():
    """RF-1: the two tables of OGR-CoreBlock with text cells: the distance–capacity of a user-defined bolt
    (spec 009) and the partial factors of a standard (spec 010)."""

    from ogr_coreblock.ui.editors.bolts import UserBoltTable
    from ogr_coreblock.ui.editors.standards import FactorsTable

    with program():
        bolt = UserBoltTable(show_chart=False)
        bolt.set_points([(0.0, 0.0), (1.0, 10.0)])
        bolt.resize(400, 300)
        _typed_in_every_way(bolt.table, 1, 1)
        bolt.deleteLater()
        factors = FactorsTable()
        factors.set_editable(True)
        factors.resize(600, 400)
        _typed_in_every_way(factors, 0, 4)
        factors.deleteLater()


def test_a_box_inside_a_cell_keeps_every_key():
    """RF-1: a number box put inside a cell (the scale of a block, spec 015) takes the click itself: no key opens it,
    and what is typed after the click stays."""

    from ogr_suprablock.gui.scale.scale_dialog import ScaleEditor

    with program() as app:
        window = app.new_project()
        window.views.activate("wedge")
        dialog = window.do_scale_block()
        editor = dialog.findChild(ScaleEditor)
        key = next(iter(editor.boxes))
        editor.ticks[key].setChecked(True)  # its box is grey until it is ticked
        box = editor.boxes[key]
        assert box.isEnabled()
        window.show()
        dialog.activateWindow()
        editor.ticks[key].setFocus()  # the click brings the focus to the box, as when it comes from elsewhere
        _pause()
        assert QApplication.activeWindow() is dialog and not box.hasFocus()
        QTest.mouseClick(box.lineEdit(), Qt.MouseButton.LeftButton)
        _pause()
        _type(editor.table, "70")
        assert box.lineEdit().text() == "70" + box.suffix(), box.lineEdit().text()


def test_the_watch_does_nothing_on_a_table_whose_editor_does_not_select_again():
    """The watch of the orientations stays harmless when OGR-CoreBlock mends its box: on the panel, whose editor no
    longer selects after the key, every key stays and a double click still selects."""

    from ogr_suprablock.gui.cell_typing import keep_typed_keys

    with program() as app:
        window = app.new_project()
        view = _panel(window)
        keep_typed_keys(view)
        _typed_in_every_way(view, 0, 3)
        _open(view, 1, 3, double=True)
        line = _line(view)
        assert line.selectedText() == _body(line) != ""
        _close(view)
