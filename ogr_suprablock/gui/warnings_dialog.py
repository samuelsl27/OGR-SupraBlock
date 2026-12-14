# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«Analysis > Calculation Warnings…»: every warning of the calculation, one per line (review R01-36, RF-3).

The status bar says them all when they fit and how many when they do not; here they are whole, each on its
lines. Not modal: it stays open beside the window and follows its results, as the history does.
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QListWidget, QVBoxLayout

from ogr_ui.dialog_size import open_at_content_size
from ogr_ui.i18n import tr


class WarningsDialog(QDialog):
    def __init__(self, window) -> None:
        super().__init__(window)
        self.setWindowTitle(tr("Calculation Warnings"))
        layout = QVBoxLayout(self)
        self.list = QListWidget()
        self.list.setObjectName("calculation_warnings")
        self.list.setWordWrap(True)
        layout.addWidget(self.list)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText(tr("Close"))
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        open_at_content_size(self, QSize(520, 280))

    def set_notes(self, notes: list[str]) -> None:
        self.list.clear()
        self.list.addItems(list(notes))

    def notes(self) -> list[str]:
        return [self.list.item(i).text() for i in range(self.list.count())]
