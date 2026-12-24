# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«File > Page Setup…» (review R02-25, RF-5): the header and the footer of a printed view.

The foot is the project summary, as it was, or a text of the user, which may be empty (no foot). The report has its own
header and footer in its window. It is put in the ``EditorDialog`` of OGR-CoreBlock 016 and applied as one step by the
API (``report_options_set``, ``view_page``).
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QFormLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from ogr_ui.i18n import tr
from ogr_suprablock.core.report.model import ViewPage


class PageSetupEditor(QWidget):
    changed = Signal()

    def __init__(self, page: ViewPage, parent=None) -> None:
        super().__init__(parent)
        self.header, self.footer = QLineEdit(page.header), QLineEdit(page.footer)
        self.summary = QCheckBox(tr("Project summary at the foot"))
        self.summary.setChecked(not page.own_footer)
        self.header.setObjectName("view_header")
        self.footer.setObjectName("view_footer")
        self.summary.setObjectName("view_summary")
        for edit in (self.header, self.footer):
            edit.setPlaceholderText(tr("None"))
            edit.setMinimumWidth(360)
            edit.textChanged.connect(lambda _text: self.changed.emit())
        self.summary.toggled.connect(self._summary_changed)
        form = QFormLayout()
        form.addRow(tr("Header:"), self.header)
        form.addRow("", self.summary)
        form.addRow(tr("Footer:"), self.footer)
        note = QLabel(tr("For «Print…», with any view or chart. The report has its own in «Report Generator…»."))
        note.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(form)
        layout.addWidget(note)
        layout.addStretch(1)
        self._update()

    def _update(self) -> None:
        own = not self.summary.isChecked()
        reason = "" if own else tr("Untick «Project summary at the foot» to write another")
        self.footer.setEnabled(own)
        self.footer.setProperty("disabled_reason", reason)
        self.footer.setToolTip(reason)
        self.footer.setStatusTip(reason)

    def _summary_changed(self, _on: bool) -> None:
        self._update()
        self.changed.emit()

    def values(self) -> dict:
        return {"header": self.header.text(), "own_footer": not self.summary.isChecked(), "footer": self.footer.text()}

    def invalid_reason(self) -> str:
        return ""

    def set_units(self, units) -> None:  # nothing here has a unit
        pass
