# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-39, RF-1 to RF-3: no dialog changes its size nor moves its buttons while its content changes.

Found by hand: «Joint properties» grew 23 px on choosing «Power curve», the click on OK fell outside and what was
typed next went into the dialog; «Slope properties» and the design standards did the same. Measured again on
2026-12-19: at the size they open with nothing moves any more, but every dialog lower than its content still grows,
and moves OK, as soon as a row, a note or the reason of a bad datum appears: shrunk to its minimum, «Bolt
properties» grew 156 px on choosing a user-defined bolt and «Joint properties» 140 px.

Measured with the font of the interface (Segoe UI 9 on Windows): without one, Qt off screen draws the text with an
icon font, three times wider, and the sizes say nothing; skipped then, with the reason.
"""

from __future__ import annotations

import unittest
from contextlib import contextmanager

from _gui import program, qapp
from PySide6.QtCore import QPoint, QSize
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QGroupBox,
                               QRadioButton, QTabWidget, QTreeWidget, QVBoxLayout, QWidget)

from ogr_ui.i18n import set_language
from ogr_ui.testing.columns import interface_fonts

#: the orders of the window that open a dialog to edit, on a new project
OPENERS = ("do_slope_geometry", "do_slope_properties", "do_phreatic_edit", "do_pressure_loads", "do_seismic_load",
           "do_point_loads", "do_force_application", "do_bolt_properties", "do_bolt_statistics", "do_bolt_patterns",
           "do_spot_bolts", "do_shotcrete", "do_joint_orientations", "do_joint_properties", "do_joint_statistics",
           "do_project_settings", "do_display_options", "do_contour_options", "do_bench_design", "do_sensitivity",
           "do_table_columns", "do_result_filters", "do_mode_filter", "do_scale_block", "do_project_summary")


@contextmanager
def _measured():
    """The font of the interface, or the test skipped with its reason."""

    with interface_fonts() as fonts:
        if not fonts:
            raise unittest.SkipTest("no text font off screen: the sizes of the dialogs would say nothing")
        yield


def _settle() -> None:
    for _ in range(4):
        qapp().processEvents()


def _open(window, name: str) -> QDialog:
    """The dialog the order ``name`` opens."""

    before = {id(w) for w in QApplication.topLevelWidgets() if isinstance(w, QDialog) and w.isVisible()}
    getattr(window, name)()
    _settle()
    opened = [w for w in QApplication.topLevelWidgets()
              if isinstance(w, QDialog) and w.isVisible() and id(w) not in before]
    assert opened, f"{name} opened no dialog"
    return opened[-1]


def _ok(dialog: QDialog):
    box = getattr(dialog, "buttons", None)
    if not isinstance(box, QDialogButtonBox):
        box = dialog.findChildren(QDialogButtonBox)[-1]
    return box.button(QDialogButtonBox.StandardButton.Ok)


def _place(dialog: QDialog) -> tuple:
    """The size of the dialog and where its OK is, inside it."""

    _settle()
    return dialog.size().toTuple(), _ok(dialog).mapTo(dialog, QPoint(0, 0)).toTuple()


def _pages(dialog: QDialog) -> list:
    """A way to show each tab and each page of a tree of the dialog."""

    pages = []
    for tabs in dialog.findChildren(QTabWidget):
        pages += [lambda t=tabs, i=i: t.setCurrentIndex(i) for i in range(tabs.count())]
    for tree in dialog.findChildren(QTreeWidget):
        pages += [lambda t=tree, i=i: t.setCurrentItem(t.topLevelItem(i)) for i in range(tree.topLevelItemCount())]
    return pages


def _walk(dialog: QDialog) -> list:
    """The place of the dialog and of its OK through every page, list, check box and option button it shows."""

    seen = [("open", _place(dialog))]

    def mark(what: str) -> None:
        seen.append((what, _place(dialog)))

    for page in [None] + _pages(dialog):
        if page is not None:
            page()
            mark("page")
        for combo in [c for c in dialog.findChildren(QComboBox) if c.isVisible() and c.isEnabled() and c.count()]:
            start = combo.currentIndex()
            for index in list(range(combo.count())) + [start]:
                combo.setCurrentIndex(index)
                mark(f"list {combo.objectName()!r} {combo.itemText(index)!r}")
        for box in [b for b in dialog.findChildren(QCheckBox) if b.isVisible() and b.isEnabled()]:
            for _ in range(2):
                box.click()
                mark(f"check box {box.text()!r}")
        for group in [g for g in dialog.findChildren(QGroupBox) if g.isCheckable() and g.isVisible() and g.isEnabled()]:
            for _ in range(2):
                group.setChecked(not group.isChecked())
                mark(f"group {group.title()!r}")
        for radio in [r for r in dialog.findChildren(QRadioButton) if r.isVisible() and r.isEnabled()]:
            radio.click()
            mark(f"option {radio.text()!r}")
    return seen


def _moved(seen: list) -> list:
    """What moved the dialog or its OK, as (what, before, after)."""

    return [(what, seen[i - 1][1], place) for i, (what, place) in enumerate(seen) if i and place != seen[i - 1][1]]


def _shrink(dialog: QDialog) -> None:
    """As small as the user can make it."""

    dialog.resize(1, 1)
    _settle()


def _close(dialog: QDialog) -> None:
    dialog.reject()
    _settle()


def _every_dialog(language: str) -> None:
    with _measured(), program() as app:
        set_language(language)
        window = app.new_project()
        window.resize(1366, 728)
        _settle()
        moved = {}
        for name in OPENERS:
            dialog = _open(window, name)
            at_open = _moved(_walk(dialog))
            _shrink(dialog)
            shrunk = _moved(_walk(dialog))
            if at_open or shrunk:
                moved[name] = (at_open[:2], shrunk[:2])
            _close(dialog)
        assert not moved, moved


# ------------------------------------------------------------ RF-1: the content changes, the dialog stays


def test_no_dialog_changes_its_size_nor_moves_ok_through_its_options():
    """RF-1: every dialog to edit, at the size it opens with and shrunk to its minimum, through every option."""

    _every_dialog("en")


def test_no_dialog_changes_its_size_nor_moves_ok_in_spanish():
    """RF-1: the same in Spanish, whose texts are longer and wrap on more lines."""

    _every_dialog("es")


def _bad(dialog, name: str = "") -> None:
    """A datum of ``dialog.editor`` made bad, so that the reason under the editor appears."""

    from ogr_coreblock.ui.editors.fields import ValueBox

    for box in [b for b in dialog.editor.findChildren(ValueBox) if b.isVisible() and b.isEnabled()]:
        for text in ("-1e9", "1e12"):
            box.lineEdit().selectAll()
            box.lineEdit().insert(text)
            box.lineEdit().editingFinished.emit()
            _settle()
            if dialog.editor.invalid_reason():
                return
    raise AssertionError(f"no datum of {name or dialog.windowTitle()} could be made bad")


def test_the_reason_of_a_bad_datum_leaves_the_buttons_where_they_were():
    """RF-1, RF-2: the reason appears under the editor, with the dialog at its minimum, and OK stays; the reason in
    view."""

    with _measured(), program() as app:
        window = app.new_project()
        for name in ("do_slope_geometry", "do_slope_properties", "do_force_application", "do_joint_properties",
                     "do_bolt_properties"):
            if name == "do_force_application":  # R01-41, RF-5: only the block flexure toppling uses its ratios
                window.apply_settings({"toppling_model": "block_flexure"})
            dialog = _open(window, name)
            _shrink(dialog)
            before = _place(dialog)
            _bad(dialog, name)
            assert dialog.reason_label.isVisible() and dialog.reason_label.text()
            assert _place(dialog) == before, (name, before, _place(dialog))
            label = dialog.reason_label
            assert dialog.rect().contains(label.geometry()), (name, label.geometry(), dialog.rect())
            _close(dialog)


def test_the_note_of_a_load_the_standard_cancels_leaves_the_buttons_where_they_were():
    """RF-1: the note of the loads the design standard makes nil (review R01-25) comes and goes; OK stays."""

    from ogr_coreblock.design import STANDARDS

    with _measured(), program() as app:
        window = app.new_project()
        ec7 = STANDARDS["eurocode_7_da1_c1"]
        window.run("settings_set", compute=False, design_standard={"name": ec7.name, "predefined": True,
                                                                    "factors": list(ec7.factors)})
        window.run("pressure_loads_set", compute=False, slope_face={"apply": True, "pressure": 25.0,
                                                                    "effect": "favourable"})
        dialog = _open(window, "do_pressure_loads")
        note = dialog.editor.cancelled
        effect = dialog.editor.choices["slope_face.effect"]
        for shrunk in (False, True):
            if shrunk:
                effect.setCurrentIndex(effect.findData("unfavourable"))
                _shrink(dialog)
            before = _place(dialog)
            for value in ("unfavourable", "favourable", "unfavourable", "favourable"):
                effect.setCurrentIndex(effect.findData(value))
                assert note.isHidden() == (value == "unfavourable")
                assert _place(dialog) == before, (shrunk, value, before, _place(dialog))
        _close(dialog)


# ------------------------------------------------------------ RF-2: what does not fit scrolls


def _scroll_of(widget: QWidget):
    """The scroll area ``widget`` is inside of, if any."""

    from PySide6.QtWidgets import QScrollArea

    parent = widget.parentWidget()
    while parent is not None and not isinstance(parent, QScrollArea):
        parent = parent.parentWidget()
    return parent


def _reached(scroll, widget: QWidget) -> bool:
    """Whether scrolling to the end puts the bottom of ``widget``, the lowest of the content, in view."""

    bar = scroll.verticalScrollBar()
    for _ in range(2):  # the range follows the content once laid out
        bar.setValue(bar.maximum())
        _settle()
    bottom = widget.mapTo(scroll.viewport(), QPoint(0, widget.height())).y()
    return 0 <= bottom <= scroll.viewport().height()


def _growing_editor():
    """An editor with a row of 600 px that appears on demand, and a reason that can be set."""

    from PySide6.QtCore import Signal
    from PySide6.QtWidgets import QLabel

    class Growing(QWidget):
        changed = Signal()

        def __init__(self) -> None:
            super().__init__()
            layout = QVBoxLayout(self)
            first = QLabel("The rows any editor has")
            first.setMinimumHeight(240)
            layout.addWidget(first)
            self.row = QLabel("A row that appears")
            self.row.setMinimumHeight(600)
            self.row.hide()
            layout.addWidget(self.row)
            self.reason = ""

        def values(self) -> dict:
            return {}

        def invalid_reason(self) -> str:
            return self.reason

    return Growing()


def test_a_content_that_no_longer_fits_scrolls_and_the_buttons_stay():
    """RF-2: a row of 600 px appears in a dialog shrunk to its minimum: a scroll bar, OK where it was and the row
    reached by scrolling; a reason then, under the editor and in view."""

    from ogr_suprablock.gui.steady_dialogs import SteadyEditorDialog

    with _measured():
        editor = _growing_editor()
        dialog = SteadyEditorDialog(editor, "Growing")
        dialog.show()
        _settle()
        _shrink(dialog)
        before = _place(dialog)
        editor.row.show()
        editor.changed.emit()
        assert _place(dialog) == before
        scroll = _scroll_of(editor)
        assert scroll.verticalScrollBar().isVisible() and scroll.verticalScrollBar().maximum() > 0
        assert _reached(scroll, editor.row)
        editor.reason = "A reason long enough to take a whole line under the editor, and some more words after it"
        editor.changed.emit()
        assert _place(dialog) == before
        label = dialog.reason_label
        assert label.isVisible() and dialog.rect().contains(label.geometry()), (label.geometry(), dialog.rect())
        dialog.close()
        dialog.deleteLater()
        _settle()


def test_bolt_properties_with_a_user_defined_bolt_keep_their_buttons_and_show_every_row():
    """RF-1, RF-2: «Bolt properties» shrunk to its minimum, with a user-defined bolt (156 px more of rows before this
    review): OK where it was, and the last row in view or reached by scrolling."""

    from ogr_coreblock.support.properties import BoltType

    with _measured(), program() as app:
        window = app.new_project()
        dialog = _open(window, "do_bolt_properties")
        _shrink(dialog)
        before = _place(dialog)
        kind = next(c for c in dialog.editor.findChildren(QComboBox) if c.isVisible()
                    and c.findData(BoltType.USER_DEFINED) >= 0)
        kind.setCurrentIndex(kind.findData(BoltType.USER_DEFINED))
        assert _place(dialog) == before
        shown = [w for w in dialog.editor.findChildren(QWidget) if w.isVisible() and w.height() > 4]
        last = max(shown, key=lambda w: w.mapTo(dialog.editor, QPoint(0, w.height())).y())
        assert _reached(_scroll_of(dialog.editor), last)
        assert _place(dialog) == before
        _close(dialog)


# ------------------------------------------------------------ RF-3: open whole, the user's size kept


def _whole(dialog: QDialog) -> bool:
    """Whether the content of the dialog is all in view, without a scroll bar."""

    editor = getattr(dialog, "editor", None) or dialog.stack
    scroll = _scroll_of(editor)
    if scroll is not None and (scroll.verticalScrollBar().maximum() or scroll.horizontalScrollBar().maximum()):
        return False
    return editor.visibleRegion().boundingRect().size() == editor.size()


def test_every_dialog_opens_whole_and_cannot_be_made_smaller_than_that():
    """RF-3: no scroll bar at opening; shrunk as far as it goes, the content is still all in view."""

    with _measured(), program() as app:
        window = app.new_project()
        window.resize(1366, 728)
        for name in OPENERS:
            if name == "do_contour_options":
                continue  # a dialog of OGR-GUI, outside this review
            dialog = _open(window, name)
            assert _whole(dialog), (name, "at opening")
            _shrink(dialog)
            assert _whole(dialog), (name, "shrunk")
            _close(dialog)


def test_the_size_the_user_gives_is_kept_through_the_options():
    """RF-3: made larger by hand, the dialog keeps that size whatever its content does."""

    with _measured(), program() as app:
        window = app.new_project()
        for name in ("do_joint_properties", "do_bolt_properties", "do_slope_properties", "do_project_settings"):
            dialog = _open(window, name)
            dialog.resize(dialog.size() + QSize(90, 70))
            _settle()
            given = dialog.size()
            assert not _moved(_walk(dialog)), name
            assert dialog.size() == given
            _close(dialog)


def test_a_content_taller_than_the_screen_opens_inside_it_with_a_scroll_bar():
    """RF-2, RF-3: a dialog whose content is taller than the screen opens within it, with the scroll bar."""

    from ogr_suprablock.gui.steady_dialogs import SteadyEditorDialog
    from PySide6.QtCore import Signal

    class Tall(QWidget):
        changed = Signal()

        def __init__(self) -> None:
            super().__init__()
            layout = QVBoxLayout(self)
            self.inner = QWidget()
            layout.addWidget(self.inner)

        def values(self) -> dict:
            return {}

        def invalid_reason(self) -> str:
            return ""

    with _measured():
        tall = Tall()
        dialog = SteadyEditorDialog(tall, "Tall")
        room = dialog.screen().availableGeometry().height()
        tall.inner.setMinimumSize(300, room + 400)
        dialog.show()
        _settle()
        assert dialog.height() <= room
        assert _scroll_of(tall).verticalScrollBar().maximum() > 0
        dialog.close()
        dialog.deleteLater()
        _settle()
