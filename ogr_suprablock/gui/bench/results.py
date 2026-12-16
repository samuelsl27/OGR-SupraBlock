# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«Results > Bench Design Results…» (spec 013, RF-11 to RF-16, RF-19).

A window that is not modal: the failure (those with a current bench design), the table by bench face angle (the
blocks, the probabilities, the normalized frequency, the mean volume, the backbreak and the spill width at the
threshold and the minimum bench width, each with its unit or criterion), the recommended angles, the angle chosen and
its table by backbreak cell (occurrence, cumulative occurrence, and the probabilities of sliding and of failure of the
second analysis, with «unreliable» where a cell has too few blocks), the note of the persistence of the first analysis
(R01-37, RF-3) and the note that the second analysis is separate (RF-15). «Copy» writes both tables, tab-separated. Everything comes from the API (``bench_table``): nothing is counted
here. The charts are those of spec 014.
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ogr_ui.i18n import tr
from ogr_suprablock.api.ops import call
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.gui.columns import fit_columns
from ogr_suprablock.gui.views.common import analysis_name
from ogr_suprablock.gui.window_places import BENCH_KEY

FAILURES = ("wedge", "planar", "toppling")


def _table(name: str) -> QTableWidget:
    table = QTableWidget(0, 0)
    table.setObjectName(name)
    fit_columns(table)  # R01-14: every column whole, the long headers on two lines
    table.verticalHeader().setVisible(False)
    table.setWordWrap(True)
    return table


def _fill(table: QTableWidget, header: list[str], texts: list[list[str]]) -> None:
    table.clear()
    table.setColumnCount(len(header))
    table.setRowCount(len(texts))
    table.setHorizontalHeaderLabels(header)
    for row, cells in enumerate(texts):
        for column, text in enumerate(cells):
            item = QTableWidgetItem(text)
            item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            table.setItem(row, column, item)


def _text_of(table: QTableWidget) -> str:
    lines = ["\t".join(table.horizontalHeaderItem(c).text() for c in range(table.columnCount()))]
    for row in range(table.rowCount()):
        lines.append("\t".join(table.item(row, c).text() for c in range(table.columnCount())))
    return "\n".join(lines)


class BenchResultsWindow(QDialog):
    """The bench design of the results of the project of ``window``."""

    def __init__(self, window) -> None:
        super().__init__(window)
        self.window = window
        self.setModal(False)
        self.setWindowTitle(tr("Bench Design Results"))
        self.failure = QComboBox()
        self.failure.setObjectName("bench_failure")
        self.failure.currentIndexChanged.connect(self._failure_changed)
        self.angles = _table("bench_angles")
        self.recommended = QLabel()
        self.recommended.setWordWrap(True)
        self.angle = QComboBox()
        self.angle.setObjectName("bench_angle")
        self.angle.currentIndexChanged.connect(self._angle_changed)
        self.cells = _table("bench_cells")
        self.note = QLabel()
        self.note.setWordWrap(True)
        self.copy_button = QPushButton(tr("Copy"))
        self.copy_button.clicked.connect(self.copy)
        close = QPushButton(tr("Close"))
        close.clicked.connect(self.close)
        top = QFormLayout()
        top.addRow(tr("Failure"), self.failure)
        middle = QFormLayout()
        middle.addRow(tr("Backbreak cells of the bench face angle"), self.angle)
        buttons = QHBoxLayout()
        buttons.addWidget(self.copy_button)
        buttons.addStretch(1)
        buttons.addWidget(close)
        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.angles, 3)
        layout.addWidget(self.recommended)
        layout.addLayout(middle)
        layout.addWidget(self.cells, 3)
        layout.addWidget(self.note)
        layout.addLayout(buttons)
        self.found: dict | None = None
        # R01-15, RF-1: the size and the state it was closed with last
        window.app.restore_window(self, BENCH_KEY, QSize(1200, 720))

    def hideEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if not event.spontaneous():  # closed, not minimized with its project window (R01-15, RF-1)
            self.window.app.keep_window(self, BENCH_KEY)
        super().hideEvent(event)

    def _call(self, analysis: str, angle: float | None = None) -> dict | None:
        try:
            return call(self.window.app.workspace, "bench_table", project_id=self.window.project_id,
                        analysis=analysis, angle=angle, translate=tr)
        except ProjectError:
            return None

    def available(self) -> list[str]:
        return [a for a in FAILURES if self._call(a) is not None]

    def refresh(self, *_args) -> None:
        current = self.failure.currentData()
        self.failure.blockSignals(True)
        self.failure.clear()
        for analysis in self.available():
            self.failure.addItem(analysis_name(analysis), analysis)  # translated text, value in itemData
        index = self.failure.findData(current)
        self.failure.setCurrentIndex(index if index >= 0 else 0)
        self.failure.blockSignals(False)
        self._failure_changed()

    def _failure_changed(self, *_args) -> None:
        analysis = self.failure.currentData()
        self.found = self._call(analysis) if analysis else None
        found = self.found
        if found is None:
            _fill(self.angles, [], [])
            _fill(self.cells, [], [])
            self.recommended.setText("")
            self.note.setText(tr("There is no bench design in the results of the model: tick it in «Analysis > Bench "
                                 "Design…» and compute"))
            self.angle.clear()
            return
        _fill(self.angles, found["header"], found["texts"])
        lines = []
        steepest, crossing = found["steepest"], found["normalized_angle"]
        lines.append(tr("Steepest bench face angle whose minimum bench width fits the bench: {angle}").format(
            angle=f"{steepest:g}°" if steepest is not None else tr("none")))
        lines.append(tr("Bench face angle with a normalized frequency of {share} (threshold {threshold} %): "
                        "{angle}").format(share=f"{1.0 - found['threshold'] / 100.0:g}",
                                          threshold=f"{found['threshold']:g}",
                                          angle=f"{crossing:.1f}°" if crossing is not None else tr("none")))
        lines += found["skipped"]
        self.recommended.setText("\n".join(lines))
        self.angle.blockSignals(True)
        self.angle.clear()
        if found["cells"] is not None:
            for value in found["angles"]:
                self.angle.addItem(f"{value:g}°", value)
        self.angle.blockSignals(False)
        self.angle.setEnabled(found["cells"] is not None)
        self._show_cells(found)

    def _angle_changed(self, *_args) -> None:
        analysis, angle = self.failure.currentData(), self.angle.currentData()
        if analysis and angle is not None:
            found = self._call(analysis, angle)
            if found is not None:
                self._show_cells(found)

    def _show_cells(self, found: dict) -> None:
        cells = found["cells"]
        if cells is None:
            _fill(self.cells, [], [])
            self.note.setText(tr("The toppling is only swept: it has no backbreak cells, volume nor minimum bench "
                                 "width"))
            return
        _fill(self.cells, cells["header"], cells["texts"])
        # R01-37, RF-3: how the first analysis was computed, then the second analysis (spec 013, RF-15)
        self.note.setText("\n".join(t for t in (found.get("first_note"), found["second_note"]) if t))

    def text(self) -> str:
        return _text_of(self.angles) + "\n\n" + _text_of(self.cells)

    def copy(self) -> None:
        QGuiApplication.clipboard().setText(self.text())
