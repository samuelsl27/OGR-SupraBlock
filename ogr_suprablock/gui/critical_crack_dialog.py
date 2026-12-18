# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the search of the critical tension crack found (review R01-35, RF-1, RF-2, RF-4): the planar block, the distance
from the crest and its factor of safety, or why there is no distance; and «Use This Distance», which puts it in the
model (one step «Slope geometry» the window makes through the API).

The dialog only shows what the window gives it, already written in the units, the decimals and the language of the
project: it computes nothing. It is opened with ``open()``, never ``exec()``.
"""

from __future__ import annotations

from ogr_ui.i18n import tr
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QPushButton, QVBoxLayout


class CriticalCrackDialog(QDialog):
    """The result of the search: ``block`` names the block, ``lines`` say the distance and the factor of safety (or why
    there is none), ``note`` what putting the distance in the model does; ``distance`` (m, internal) is what «Use This
    Distance» gives back, None when there is none."""

    #: the distance to put in the model, m
    used = Signal(float)

    def __init__(self, block: str, lines: list[str], note: str, distance: float | None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Critical Tension Crack"))
        self.distance = distance
        layout = QVBoxLayout(self)
        heading = QLabel(block)
        font = heading.font()
        font.setBold(True)
        heading.setFont(font)
        layout.addWidget(heading)
        self.result = QLabel("\n".join(lines))
        self.result.setObjectName("critical_crack_result")
        self.result.setWordWrap(True)
        layout.addWidget(self.result)
        self.note = QLabel(note)
        self.note.setObjectName("critical_crack_note")
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.use_button = QPushButton(tr("Use This Distance"))
        self.use_button.setObjectName("critical_crack_use")
        self.buttons.addButton(self.use_button, QDialogButtonBox.ButtonRole.AcceptRole)
        if distance is None:  # B6: what is off says why
            self.use_button.setEnabled(False)
            self.use_button.setToolTip(tr("There is no distance to use: the search found none"))
        else:
            self.use_button.setToolTip(tr("Put this distance in the model as that of the tension crack (Undo takes it "
                                          "away)"))
        self.use_button.clicked.connect(self._use)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.setMinimumWidth(420)

    def _use(self) -> None:
        if self.distance is not None:
            self.used.emit(float(self.distance))
        self.accept()
