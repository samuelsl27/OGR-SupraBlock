# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""A project opened from the Finder of macOS (spec 021, RF-23).

macOS hands a document to a program, open or just started, with a ``QFileOpenEvent`` to the application, not with an
argument. Elsewhere the event never comes, so the filter is harmless.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject


class FileOpenFilter(QObject):
    """Opens in ``app`` (the controller) the files the system hands over. ``start``: the window of the empty project
    the program started with; it closes when a file opens and nobody has touched it."""

    def __init__(self, app, start=None) -> None:
        super().__init__(app.qapp)
        self.app = app
        self.start = start
        app.qapp.installEventFilter(self)

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - Qt's name
        if event.type() != QEvent.Type.FileOpen or not event.file():
            return False
        shown = self.app.open_paths([event.file()])
        start, untouched = self.start, False
        if shown and start is not None:
            self.start = None
            untouched = start in self.app.windows() and start not in shown and start.document.path is None \
                and not start.document.modified
        if untouched:
            start.close()
        return True
