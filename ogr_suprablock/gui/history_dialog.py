# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«Edit > History…»: every change of the model, to go back to any of them (spec 001, RF-18).

Not modal: it stays open beside the window and follows its changes. The same steps are in the drop
down of the Undo button of the tool bar.
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QListWidget, QListWidgetItem, QVBoxLayout

from ogr_ui.dialog_size import open_at_content_size
from ogr_ui.i18n import tr


def step_names(history) -> list[str]:
    """What the list shows, oldest first: the opened or created project, then each step."""

    return [tr("Project as opened or created")] + [tr(name) for name in history.steps()]


class HistoryDialog(QDialog):
    def __init__(self, window) -> None:
        super().__init__(window)
        self.window_ = window
        self.setWindowTitle(tr("History"))
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(tr("Double-click a step to go back or forward to it.")))
        self.steps = QListWidget()
        self.steps.itemActivated.connect(self._go)
        layout.addWidget(self.steps)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText(tr("Close"))
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.refresh()
        open_at_content_size(self, QSize(360, 320))

    def refresh(self) -> None:
        history = self.window_.document.history
        self.steps.clear()
        for index, name in enumerate(step_names(history)):
            item = QListWidgetItem(name)
            item.setData(Qt.ItemDataRole.UserRole, index)
            if index == history.index:
                font = item.font()
                font.setBold(True)
                item.setFont(font)
                item.setToolTip(tr("The project as it is now"))
            self.steps.addItem(item)
        self.steps.setCurrentRow(history.index)

    def _go(self, item: QListWidgetItem) -> None:
        self.window_.go_to_step(item.data(Qt.ItemDataRole.UserRole))
