# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The labels of the status bar, which never widen the window (review R01-36, RF-1 and RF-3).

A ``QLabel`` asks for its whole text as its least width, and the least width of the permanent labels of a status bar
is the least width of the window. The warnings of the toppling, one per sample, asked for 2 247 240 px: Qt could not
make the window and the program ended (R01-36). OGR-GUI's status bar cuts its message with «…», not its permanent
labels; until it does (asked in ``Promps/``), these do it here.

:class:`StatusLabel` asks for a few characters whatever it says, paints its text cut with «…» when it does not fit and
gives it whole in its tip; ``text()`` is still the whole text. :class:`NotesLabel` holds the warnings of the
calculation: when they do not fit it says how many there are, and a click shows them all (the window's «Calculation
Warnings…»).
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QLabel, QStyle, QToolTip

from ogr_ui.i18n import tr

#: the least width of a label, in average characters of its font: the same whatever it says
LEAST_CHARACTERS = 6


class StatusLabel(QLabel):
    """A permanent label of the status bar whose least width does not depend on its text (RF-1)."""

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        hint = super().minimumSizeHint()
        if self._has_picture():
            return hint
        margins = self.contentsMargins()
        least = self.fontMetrics().averageCharWidth() * LEAST_CHARACTERS + 2 * self.margin() + margins.left() \
            + margins.right()
        return QSize(least, hint.height())  # the same whatever the text, a short one too

    def _has_picture(self) -> bool:
        picture = self.pixmap()
        return picture is not None and not picture.isNull()

    def shown_text(self, width: int | None = None) -> str:
        """What the label paints in ``width`` pixels (its own by default): its text, or cut with «…»."""

        if width is None:
            width = self.contentsRect().width() - 2 * self.margin()
        text, metrics = self.text(), self.fontMetrics()
        lines = text.split("\n")  # the data tips in «Maximum» can take two lines (spec 010)
        if all(metrics.horizontalAdvance(line) <= width for line in lines):
            return text
        return "\n".join(metrics.elidedText(line, Qt.TextElideMode.ElideRight, max(width, 0)) for line in lines)

    def is_cut(self) -> bool:
        """The label does not show its whole text now."""

        return bool(self.text()) and not self._has_picture() and self.shown_text() != self.text()

    def tip_text(self) -> str:
        """What its tip says: its whole text first when it is cut, then its own tip."""

        own = self.toolTip()
        if not self.is_cut():
            return own
        return f"{self._whole_text()}\n{own}" if own else self._whole_text()

    def _whole_text(self) -> str:
        return self.text()

    def event(self, event) -> bool:  # noqa: D401
        if event.type() == QEvent.Type.ToolTip and self.is_cut():
            QToolTip.showText(event.globalPos(), self.tip_text(), self)
            return True
        return super().event(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        if self._has_picture() or not self.is_cut():
            super().paintEvent(event)
            return
        painter = QPainter(self)
        self.drawFrame(painter)
        rect = self.contentsRect().adjusted(self.margin(), self.margin(), -self.margin(), -self.margin())
        alignment = QStyle.visualAlignment(self.layoutDirection(), self.alignment())
        self.style().drawItemText(painter, rect, int(alignment), self.palette(), self.isEnabled(), self.shown_text(),
                                  self.foregroundRole())
        painter.end()


class NotesLabel(StatusLabel):
    """The warnings of the calculation in the status bar (RF-3): all of them, separated by «·», when they fit; how
    many they are when not. ``clicked`` when it is pressed (the window shows the list)."""

    clicked = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.notes: list[str] = []
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_notes(self, notes: list[str]) -> None:
        self.notes = list(notes)
        self.setText(" · ".join(self.notes))
        self.setToolTip(tr("Click to see every warning of the calculation") if self.notes else "")
        self.setVisible(bool(self.notes))
        self.update()

    def shown_text(self, width: int | None = None) -> str:
        if width is None:
            width = self.contentsRect().width() - 2 * self.margin()
        metrics = self.fontMetrics()
        if len(self.notes) <= 1 or metrics.horizontalAdvance(self.text()) <= width:
            return super().shown_text(width)
        count = tr("{count} warnings").format(count=len(self.notes))
        return metrics.elidedText(count, Qt.TextElideMode.ElideRight, max(width, 0))

    def _whole_text(self) -> str:
        return "\n".join(self.notes)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.notes:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)
