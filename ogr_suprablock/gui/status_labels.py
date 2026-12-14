# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The warnings of the calculation in the status bar (review R01-36, RF-3).

Every label of the bar is OGR-GUI's ``StatusLabel`` (0.2.2, its spec 008, asked for by R01-36): its size does not
depend on its text, it cuts what does not fit with «…» and gives it whole in its tip. :class:`NotesLabel` is one of
them that holds the warnings of the calculation, one per line of its text (shown on one line, joined by « · »): when
they do not fit it says how many there are, and a click shows them all (the window's «Calculation Warnings…»).
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal

from ogr_ui.i18n import tr
from ogr_ui.widgets import StatusLabel
from ogr_ui.widgets.status_label import elide, one_line

__all__ = ["NotesLabel", "StatusLabel"]


class NotesLabel(StatusLabel):
    """The warnings of the calculation: all of them when they fit; how many when not. ``clicked`` when it is pressed
    (the window shows the list)."""

    clicked = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.notes: list[str] = []
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_notes(self, notes: list[str]) -> None:
        self.notes = list(notes)
        # one per line: the label shows them on one line, its tip one under another
        self.setText("\n".join(self.notes))
        self.setToolTip(tr("Click to see every warning of the calculation") if self.notes else "")
        self.setVisible(bool(self.notes))
        self.update()

    def shown_text(self) -> str:
        whole = super().shown_text()
        if len(self.notes) <= 1 or whole == one_line(self.plain_text()):
            return whole
        width = self.contentsRect().width() - 2 * self.margin()
        return elide(self.fontMetrics(), tr("{count} warnings").format(count=len(self.notes)), width)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.notes:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)
