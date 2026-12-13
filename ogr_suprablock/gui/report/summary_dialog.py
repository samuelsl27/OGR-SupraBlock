# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«File > Project Summary…» (spec 016, RF-1; plan, «Las órdenes»).

The project title, the analysis, the author, the company, the date created (read only: «New» gives it) and five lines of
comments, as the dialog of the program of reference (capture 124), with its button «Defaults…»: the author and the
company made the default of the user for new projects, or forgotten. It is put in the ``EditorDialog`` of
OGR-CoreBlock 016 (Apply, OK and Cancel) and applied as one step by the API (``summary_set``).
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMenu, QPushButton, QVBoxLayout, QWidget

from ogr_ui.i18n import tr
from ogr_suprablock.core.summary.model import COMMENT_LINES, created_date

#: the labels of the fields (texts of the interface)
LABELS = {"title": "Project title:", "analysis": "Analysis:", "author": "Author:", "company": "Company:"}


class SummaryEditor(QWidget):
    """The project summary: ``found`` is what ``summary_get`` gives. ``make_default(author, company)`` and
    ``forget_default()`` are emitted by the menu of «Defaults…»."""

    changed = Signal()
    make_default = Signal(str, str)
    forget_default = Signal()

    def __init__(self, found: dict, parent=None) -> None:
        super().__init__(parent)
        self.found = found
        form = QFormLayout()
        self.fields: dict[str, QLineEdit] = {}
        for key, label in LABELS.items():
            edit = QLineEdit(found.get(key, ""))
            edit.setObjectName(key)
            edit.textChanged.connect(lambda _text: self.changed.emit())
            form.addRow(tr(label), edit)
            self.fields[key] = edit
        when = created_date(found.get("created", ""))
        self.created = QLabel(tr("Created on {date}").format(date=when.strftime("%Y-%m-%d %H:%M")) if when
                              else tr("Unknown: the project was made by an earlier version"))
        self.created.setObjectName("created")
        form.addRow(tr("Date created:"), self.created)
        self.comments: list[QLineEdit] = []
        for index in range(COMMENT_LINES):
            edit = QLineEdit(found.get("comments", [""] * COMMENT_LINES)[index])
            edit.setObjectName(f"comment_{index + 1}")
            edit.textChanged.connect(lambda _text: self.changed.emit())
            form.addRow(tr("Comment {number}:").format(number=index + 1), edit)
            self.comments.append(edit)
        self.defaults = QPushButton(tr("Defaults…"))
        self.defaults.setObjectName("defaults")
        menu = QMenu(self.defaults)
        self.make_default_action = menu.addAction(tr("Make this author and company the default"))
        self.make_default_action.triggered.connect(
            lambda: self.make_default.emit(self.fields["author"].text(), self.fields["company"].text()))
        self.forget_default_action = menu.addAction(tr("Forget the default author and company"))
        self.forget_default_action.triggered.connect(self.forget_default.emit)
        self.defaults.setMenu(menu)
        row = QHBoxLayout()
        row.addWidget(self.defaults)
        row.addStretch(1)
        note = QLabel(tr("The summary goes on the cover of the report and at the foot of every printed page."))
        note.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(form)
        layout.addWidget(note)
        layout.addLayout(row)
        layout.addStretch(1)

    def values(self) -> dict:
        return {**{key: edit.text() for key, edit in self.fields.items()},
                "comments": [edit.text() for edit in self.comments]}

    def invalid_reason(self) -> str:
        return ""

    def set_units(self, units) -> None:  # nothing here has a unit
        pass
