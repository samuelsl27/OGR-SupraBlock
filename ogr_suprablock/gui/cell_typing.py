# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The first key typed on a cell stays in it (review R01-07).

A click selects a cell and the first key opens its editor with that key in it: Qt selects the value, the key takes
its place («7°»). The number box of OGR-CoreBlock (``ValueBox``) selects its text again on the next turn of the
events after taking the focus (B8), and that selects the «7»: the next key took its place and «70» became «0»,
with no warning. The table of the orientations of a set (``ogr_coreblock.ui.editors.orientations``) has those boxes.

:func:`keep_typed_keys` makes up for it in a table of this program: when that second selection takes what was typed,
it puts the cursor back after it. It is asked of OGR-CoreBlock
(``Promps/2026_12_15_suprablock_pide_coreblock_primera_tecla_en_las_celdas.md``); with the box mended it does nothing
(no selection comes, and the watch ends at the next key), and it goes away in the commit that raises the tag of
OGR-CoreBlock with the mend.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QTimer
from PySide6.QtWidgets import QAbstractItemView, QAbstractSpinBox, QApplication, QLineEdit, QWidget


def _mend(line: QLineEdit, at: int) -> None:
    line.deselect()
    line.setCursorPosition(at)


class _Watch(QObject):
    """Until the next key, click or exit of the editor: when the box selects what was typed, the cursor goes back
    after it. Whether the box selects before or after this is set up depends on how each put off its call (a slot of
    Qt and a function of Python are put off by different ways): the watch serves both."""

    #: what ends the watch: the user acts, and a selection after that is theirs
    ENDS = (QEvent.Type.KeyPress, QEvent.Type.MouseButtonPress, QEvent.Type.FocusOut)

    def __init__(self, editor: QWidget, line: QLineEdit, text: str, at: int) -> None:
        super().__init__(editor)
        self.watched = (editor, line) if editor is not line else (line,)
        self.line, self.text, self.at = line, text, at
        line.selectionChanged.connect(self._selected)
        for widget in self.watched:
            widget.installEventFilter(self)

    def _selected(self) -> None:
        if self.line.text() == self.text and self.line.hasSelectedText():
            self._end()
            _mend(self.line, self.at)

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt API)
        if event.type() in self.ENDS:
            self._end()
        return False

    def _end(self) -> None:
        self.line.selectionChanged.disconnect(self._selected)
        for widget in self.watched:
            widget.removeEventFilter(self)
        self.deleteLater()


class _TypedKeys(QObject):
    """Watches the keys of a table; it lets every one through."""

    def __init__(self, view: QAbstractItemView) -> None:
        super().__init__(view)
        self.view = view

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt API)
        if (event.type() == QEvent.Type.KeyPress and event.text() and event.text().isprintable()
                and self.view.state() != QAbstractItemView.State.EditingState):
            # after Qt has opened the editor with the key
            QTimer.singleShot(0, self, self._opened)
        return False

    def _opened(self) -> None:
        editor = QApplication.focusWidget()
        line = editor.lineEdit() if isinstance(editor, QAbstractSpinBox) else editor
        if (not isinstance(line, QLineEdit) or self.view.state() != QAbstractItemView.State.EditingState
                or not self.view.isAncestorOf(line)):
            return
        # only when the key went in: a key the box refused (a letter) leaves the value selected, as F2 does
        if not line.isUndoAvailable():
            return
        if line.hasSelectedText():  # the box has selected already: the cursor after the key, before the unit
            _mend(line, len(line.text()) - (len(editor.suffix()) if isinstance(editor, QAbstractSpinBox) else 0))
            return
        _Watch(editor, line, line.text(), line.cursorPosition())


def keep_typed_keys(view: QAbstractItemView) -> None:
    """Keep every key typed on a cell of ``view`` whose editor selects its text after taking the focus (R01-07)."""

    view.installEventFilter(_TypedKeys(view))
