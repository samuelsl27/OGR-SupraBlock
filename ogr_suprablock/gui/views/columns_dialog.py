# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The columns of the table (spec 010, RF-10): for each failure, every column of the catalogue with a box, in the order
shown (up and down, or by dragging), a search by name and the columns by default. Apply or OK is one step «Table
columns» per failure changed."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ogr_ui.i18n import tr

from ogr_suprablock.core.views.columns import ANALYSES, COLUMNS, default_columns
from ogr_suprablock.gui.views.common import analysis_name


#: the columns in view when the dialog opens (R02-24, RF-2b: a failure has some fifty)
ROWS_IN_VIEW = 14


class _ColumnsList(QListWidget):
    """The list, which asks for the height of :data:`ROWS_IN_VIEW` rows: Qt gives every list the same size hint."""

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt API)
        hint = super().sizeHint()
        row = self.sizeHintForRow(0)
        if row > 0:
            hint.setHeight(ROWS_IN_VIEW * row + 2 * self.frameWidth())
        return hint


class ColumnsEditor(QWidget):
    changed = Signal()

    def __init__(self, columns: dict, analysis: str = "wedge", parent=None) -> None:
        super().__init__(parent)
        self.state = {a: self._order(a, list(columns[a])) for a in ANALYSES}
        self.analysis = analysis
        self.choice = QComboBox()
        for key in ANALYSES:
            self.choice.addItem(analysis_name(key), key)
        self.choice.setCurrentIndex(self.choice.findData(analysis))
        self.choice.currentIndexChanged.connect(self._switch)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Search columns…"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._filter)
        self.list = _ColumnsList()
        self.list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.list.itemChanged.connect(self._edited)
        self.list.model().rowsMoved.connect(self._edited)
        # «Move Up», not «Up»: OGR-CoreBlock's 3D view names its axis «Up» («Arriba»), and one key cannot have two
        # Spanish texts (seen in the review of the figures of the report, spec 016)
        self.up = QPushButton(tr("Move Up"))
        self.down = QPushButton(tr("Move Down"))
        self.defaults = QPushButton(tr("Default Columns"))
        self.up.clicked.connect(lambda: self._move(-1))
        self.down.clicked.connect(lambda: self._move(1))
        self.defaults.clicked.connect(self._defaults)
        # R02-24, RF-2b: every column of the list; with a search, those it finds
        self.show_all = QPushButton(tr("Show All"))
        self.show_all.setToolTip(tr("Show every column of the list; with a search, only those found"))
        self.show_all.clicked.connect(self._show_all)
        buttons = QVBoxLayout()
        for button in (self.up, self.down, self.show_all, self.defaults):
            buttons.addWidget(button)
        buttons.addStretch(1)
        body = QHBoxLayout()
        body.addWidget(self.list, 1)
        body.addLayout(buttons)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.choice)
        layout.addWidget(self.search)
        layout.addLayout(body, 1)
        # R02-24, RF-5
        self.note = QLabel(tr("The columns are saved with the project: changing them marks it as modified. «Undo» brings "
                              "them back."))
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self._fill()

    @staticmethod
    def _order(analysis: str, shown: list[str]) -> list[tuple[str, bool]]:
        rest = [c.key for c in COLUMNS[analysis] if c.key not in shown]
        return [(k, True) for k in shown] + [(k, False) for k in rest]

    def _fill(self) -> None:
        self.list.blockSignals(True)
        self.list.clear()
        titles = {c.key: c.title for c in COLUMNS[self.analysis]}
        for key, checked in self.state[self.analysis]:
            item = QListWidgetItem(tr(titles[key]))
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsDragEnabled)
            item.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
            self.list.addItem(item)
        self.list.blockSignals(False)
        self._filter(self.search.text())

    def _read(self) -> None:
        self.state[self.analysis] = [(self.list.item(i).data(Qt.ItemDataRole.UserRole),
                                      self.list.item(i).checkState() == Qt.CheckState.Checked)
                                     for i in range(self.list.count())]

    def _edited(self, *_args) -> None:
        self._read()
        self.changed.emit()

    def _switch(self) -> None:
        self._read()
        self.analysis = self.choice.currentData()
        self._fill()
        self.changed.emit()

    def _filter(self, text: str) -> None:
        wanted = text.strip().lower()
        for i in range(self.list.count()):
            item = self.list.item(i)
            item.setHidden(bool(wanted) and wanted not in item.text().lower())

    def _move(self, step: int) -> None:
        row = self.list.currentRow()
        target = row + step
        if row < 0 or not 0 <= target < self.list.count():
            return
        item = self.list.takeItem(row)
        self.list.insertItem(target, item)
        self.list.setCurrentRow(target)
        self._edited()

    def _defaults(self) -> None:
        self.state[self.analysis] = self._order(self.analysis, list(default_columns(self.analysis)))
        self._fill()
        self.changed.emit()

    def _show_all(self) -> None:
        self.list.blockSignals(True)  # one change, not one per column
        for i in range(self.list.count()):
            item = self.list.item(i)
            if not item.isHidden():
                item.setCheckState(Qt.CheckState.Checked)
        self.list.blockSignals(False)
        self._edited()

    def set_checked(self, key: str, checked: bool) -> None:
        for i in range(self.list.count()):
            item = self.list.item(i)
            if item.data(Qt.ItemDataRole.UserRole) == key:
                item.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)

    def values(self) -> dict:
        self._read()
        return {a: [k for k, checked in self.state[a] if checked] for a in ANALYSES}

    def invalid_reason(self) -> str:
        for analysis, keys in self.values().items():
            if not keys:
                return tr("Show at least one column of the {analysis}").format(analysis=analysis_name(analysis))
        return ""
