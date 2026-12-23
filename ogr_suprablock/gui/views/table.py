# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The table of results under the views (spec 010, RF-10 to RF-16, RF-25; plan, «Tabla virtual»).

A virtual model over the table the API gives (``results_table``): the texts with the decimals of the display options,
the critical row marked «▼» and in bold (B5: never the colour alone), the row in view in the colour of the selection,
sorting by any column with ∞ and the values a row lacks at the end in both senses. Beside it, the quick filters of the
factor of safety, the volume and the weight (RF-13), and under the title what to say when there is no row (RF-8,
RF-15). The details of the toppling blocks open in a window that does not block the main one (RF-25).
"""

from __future__ import annotations

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QTableView,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ogr_ui.columns import fit_columns, open_at_table_size
from ogr_ui.i18n import tr
from ogr_ui.numbers import read_number
from ogr_ui.themes import theme_color

from ogr_suprablock.core.views.columns import JOINT_NUMBER_NOTE, SET_COLUMNS, sort_key

CRITICAL = "▼"


class ResultsModel(QAbstractTableModel):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.columns: list[dict] = []
        self.rows: list[dict] = []
        self.critical = None
        self.viewed = None
        self.selection = "#ffe066"

    def set_table(self, table: dict | None, viewed=None, selection: str = "#ffe066") -> None:
        self.beginResetModel()
        self.columns = list(table["columns"]) if table else []
        self.rows = list(table["rows"]) if table else []
        self.critical = table.get("critical") if table else None
        self.viewed = viewed
        self.selection = selection
        self.endResetModel()

    def set_viewed(self, viewed) -> None:
        self.viewed = viewed
        if self.rows:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self.rows) - 1, len(self.columns) - 1))

    def rowCount(self, parent=QModelIndex()) -> int:  # noqa: N802 (Qt API)
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()) -> int:  # noqa: N802 (Qt API)
        return 0 if parent.isValid() else len(self.columns)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):  # noqa: N802 (Qt API)
        if orientation == Qt.Orientation.Horizontal and section < len(self.columns):
            if role == Qt.ItemDataRole.DisplayRole:
                return self.columns[section]["header"]
            if role == Qt.ItemDataRole.ToolTipRole:  # review R01-27, RF-3: what the value includes
                return self.columns[section].get("note") or None
        return None

    def row_id(self, row: int):
        return self.rows[row]["id"] if 0 <= row < len(self.rows) else None

    def row_of(self, block_id) -> int:
        return next((i for i, r in enumerate(self.rows) if r["id"] == block_id), -1)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        row = self.rows[index.row()]
        critical = row["id"] == self.critical
        if row.get("excluded"):  # spec 015, RF-4: in italics, grey and with the mode in its column (B5)
            return self._excluded(row, index, role)
        if role == Qt.ItemDataRole.DisplayRole:
            text = row["texts"][index.column()]
            if index.column() == 0 and critical:
                return f"{CRITICAL} {text}"
            return text
        if role == Qt.ItemDataRole.UserRole:
            return row["cells"][index.column()]
        if role == Qt.ItemDataRole.FontRole and critical:
            font = QFont()
            font.setBold(True)
            return font
        if role == Qt.ItemDataRole.BackgroundRole and row["id"] == self.viewed:
            return QBrush(QColor(self.selection))
        if role == Qt.ItemDataRole.ForegroundRole and row["id"] == self.viewed:
            return QBrush(QColor("#000000"))  # readable on the colour of the selection in both themes
        if role == Qt.ItemDataRole.ToolTipRole and self.columns[index.column()]["key"] in SET_COLUMNS:
            value = row["cells"][index.column()]
            if value is not None and value != row["texts"][index.column()]:  # review R02-21, RF-1: shown with its set
                return tr(JOINT_NUMBER_NOTE).format(joint=value)
        if role == Qt.ItemDataRole.ToolTipRole and critical:
            return tr("The critical block: the least factor of safety")
        if role == Qt.ItemDataRole.TextAlignmentRole:
            quantity = self.columns[index.column()]["quantity"]
            return int(Qt.AlignmentFlag.AlignLeft if quantity == "text" else Qt.AlignmentFlag.AlignRight) | \
                int(Qt.AlignmentFlag.AlignVCenter)
        return None

    def _excluded(self, row, index, role):
        """A block the mode filter excludes (spec 015, RF-4): never the critical one nor the one in view."""

        if role == Qt.ItemDataRole.DisplayRole:
            return row["texts"][index.column()]
        if role == Qt.ItemDataRole.UserRole:
            return row["cells"][index.column()]
        if role == Qt.ItemDataRole.FontRole:
            font = QFont()
            font.setItalic(True)
            return font
        if role == Qt.ItemDataRole.ForegroundRole:
            return QBrush(QColor(theme_color("muted")))
        if role == Qt.ItemDataRole.ToolTipRole:
            return tr("Excluded by the failure mode filter: it counts as invalid and is not drawn")
        if role == Qt.ItemDataRole.TextAlignmentRole:
            quantity = self.columns[index.column()]["quantity"]
            return int(Qt.AlignmentFlag.AlignLeft if quantity == "text" else Qt.AlignmentFlag.AlignRight) | \
                int(Qt.AlignmentFlag.AlignVCenter)
        return None

    def sort(self, column: int, order=Qt.SortOrder.AscendingOrder) -> None:  # noqa: A003 (Qt API)
        """Sort by ``column``; the blocks the mode filter excludes stay after the others (spec 015, RF-4)."""

        descending = order == Qt.SortOrder.DescendingOrder
        self.layoutAboutToBeChanged.emit()
        kept = [r for r in self.rows if not r.get("excluded")]
        out = [r for r in self.rows if r.get("excluded")]
        for part in (kept, out):
            part.sort(key=lambda r: sort_key(r["cells"][column], descending), reverse=descending)
        self.rows = kept + out
        self.layoutChanged.emit()

    def is_excluded(self, row: int) -> bool:
        return 0 <= row < len(self.rows) and bool(self.rows[row].get("excluded"))

    def widest_rows(self) -> list[int]:
        """The rows the columns are measured on besides a sample (R01-14): the longest text of each column and the
        critical row (in bold and with its mark)."""

        found = {self.row_of(self.critical)} if self.critical is not None else set()
        if self.rows:
            # by column, with the lengths taken in C: a table of 60 000 rows in a few hundredths of a second
            for texts in zip(*(row["texts"] for row in self.rows)):
                lengths = list(map(len, texts))
                found.add(lengths.index(max(lengths)))
        return sorted(r for r in found if r >= 0)


class SelectingEdit(QLineEdit):
    """A box that selects its text when it takes the focus (B8)."""

    def focusInEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().focusInEvent(event)
        QTimer.singleShot(0, self.selectAll)


class QuickFilters(QWidget):
    """The quick filters (RF-13): closed intervals of the factor of safety, the volume and the weight, empty for an
    open end, in the units of the project; the volume and the weight only for the wedge and the planar failure."""

    applied = Signal(dict)
    cleared = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        grid = QGridLayout(self)
        grid.setContentsMargins(4, 0, 4, 0)
        self.boxes: dict[str, tuple[QLineEdit, QLineEdit]] = {}
        self.labels: dict[str, QLabel] = {}
        for row, key in enumerate(("fs", "volume", "weight")):
            label = QLabel()
            low, high = SelectingEdit(), SelectingEdit()
            for box in (low, high):
                box.setMaximumWidth(80)
                box.returnPressed.connect(self.apply)
            self.labels[key] = label
            self.boxes[key] = (low, high)
            grid.addWidget(label, row, 0)
            grid.addWidget(low, row, 1)
            grid.addWidget(QLabel("–"), row, 2)
            grid.addWidget(high, row, 3)
        self.apply_button = QPushButton(tr("Apply Filter"))
        self.apply_button.clicked.connect(self.apply)
        self.clear_button = QPushButton(tr("Clear Filter"))
        self.clear_button.clicked.connect(self.cleared)
        self.error = QLabel()
        self.error.setObjectName("quick_filter_error")
        self.error.setWordWrap(True)
        buttons = QHBoxLayout()
        buttons.addWidget(self.apply_button)
        buttons.addWidget(self.clear_button)
        grid.addLayout(buttons, 3, 0, 1, 4)
        grid.addWidget(self.error, 4, 0, 1, 4)
        self.set_units("", "", "")

    def set_units(self, fs_label: str, volume_unit: str, weight_unit: str, toppling: bool = False) -> None:
        self.labels["fs"].setText(tr("Factor of safety"))
        self.labels["volume"].setText(tr("Volume ({unit})").format(unit=volume_unit) if volume_unit else tr("Volume"))
        self.labels["weight"].setText(tr("Weight ({unit})").format(unit=weight_unit) if weight_unit else tr("Weight"))
        for key in ("volume", "weight"):
            for box in self.boxes[key]:
                box.setEnabled(not toppling)
                box.setToolTip(tr("The toppling is filtered only by its factor of safety") if toppling else "")
        for low, high in self.boxes.values():
            low.setPlaceholderText(tr("min"))
            high.setPlaceholderText(tr("max"))

    def show_values(self, values: dict) -> None:
        """The intervals applied (in the units of the project), or empty boxes."""

        for key, (low, high) in self.boxes.items():
            pair = values.get(key, (None, None))
            low.setText("" if pair[0] is None else f"{pair[0]:g}")
            high.setText("" if pair[1] is None else f"{pair[1]:g}")

    def values(self) -> dict | None:
        """The intervals typed, or None (and why, under the boxes) if one is not a number."""

        out = {}
        for key, boxes in self.boxes.items():
            pair = []
            for box in boxes:
                text = box.text().strip()
                if not text:
                    pair.append(None)
                    continue
                try:
                    pair.append(read_number(text))
                except ValueError:
                    self.error.setText(tr("«{text}» is not a number").format(text=text))
                    box.setFocus()
                    return None
            out[key] = tuple(pair)
        self.error.setText("")
        return out

    def apply(self) -> None:
        found = self.values()
        if found is not None:
            self.applied.emit(found)


class ResultsTable(QWidget):
    """The title, the table and the quick filters of the failure in view."""

    chosen = Signal(object)  # the id of the row chosen
    context_requested = Signal(object)  # a QPoint, global
    #: «Show the blocks excluded by the mode filter» ticked or not (spec 015, RF-4)
    excluded_toggled = Signal(bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("results_table")
        self.title = QLabel()
        self.title.setObjectName("results_title")
        font = self.title.font()
        font.setBold(True)
        self.title.setFont(font)
        self.message = QLabel()
        self.message.setObjectName("results_message")
        self.message.setWordWrap(True)
        self.message.hide()
        self.model = ResultsModel(self)
        self.view = QTableView()
        self.view.setModel(self.model)
        fit_columns(self.view)  # R01-14: every column whole, the long headers on two lines
        self.view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.view.setSortingEnabled(True)
        self.view.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        self.view.setAlternatingRowColors(True)
        self.view.verticalHeader().hide()
        self.view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.view.customContextMenuRequested.connect(
            lambda pos: self.context_requested.emit(self.view.viewport().mapToGlobal(pos)))
        self.view.selectionModel().currentRowChanged.connect(self._current)
        self.filters = QuickFilters()
        self.filters_toggle = QToolButton()
        self.filters_toggle.setCheckable(True)
        self.filters_toggle.setChecked(False)
        self.filters_toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.filters_toggle.setArrowType(Qt.ArrowType.RightArrow)
        self.filters_toggle.toggled.connect(self._toggle_filters)
        self.filters.hide()
        self.show_excluded = QCheckBox()
        self.show_excluded.setObjectName("show_excluded")
        self.show_excluded.toggled.connect(self.excluded_toggled)
        self.show_excluded.hide()
        top = QHBoxLayout()
        top.addWidget(self.filters_toggle)
        top.addWidget(self.title, 1)
        top.addWidget(self.show_excluded)
        body = QHBoxLayout()
        body.addWidget(self.filters, 0)
        right = QVBoxLayout()
        right.addWidget(self.message)
        right.addWidget(self.view, 1)
        body.addLayout(right, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.addLayout(top)
        layout.addLayout(body, 1)
        self._quiet = False
        self.retranslate()

    def retranslate(self) -> None:
        self.filters_toggle.setText(tr("Quick Filters"))
        self.filters_toggle.setToolTip(tr("Filter the rows by factor of safety, volume and weight"))
        self.show_excluded.setText(tr("Show the blocks excluded by the mode filter"))
        self.show_excluded.setToolTip(tr("Add to the table, in italics and after the others, the blocks the failure "
                                         "mode filter leaves out, with the mode that excludes each"))

    def _toggle_filters(self, shown: bool) -> None:
        self.filters.setVisible(shown)
        self.filters_toggle.setArrowType(Qt.ArrowType.DownArrow if shown else Qt.ArrowType.RightArrow)

    def set_table(self, table: dict | None, viewed, selection: str, message: str = "") -> None:
        """The table of the API (or None, with ``message`` saying why) and the row in view."""

        header = self.view.horizontalHeader()
        sorted_by, order = header.sortIndicatorSection(), header.sortIndicatorOrder()
        self._quiet = True
        # the row in view, which is the row selected, in the colour of the display options (B4)
        self.view.setStyleSheet(f"QTableView {{ selection-background-color: {selection}; selection-color: #000000; }}")
        self.model.set_table(table, viewed, selection)
        if table is not None and 0 <= sorted_by < self.model.columnCount():
            self.model.sort(sorted_by, order)
        self.title.setText(table["title"] if table else "")
        excluded = int(table.get("excluded_count") or 0) if table else 0
        self.show_excluded.setVisible(excluded > 0)  # spec 015, RF-4: only when the filter leaves something out
        text = message or (table.get("message") if table else "") or ""
        self.message.setText(text)
        self.message.setVisible(bool(text))
        self._select(viewed)
        self._quiet = False

    def _select(self, block_id) -> None:
        row = self.model.row_of(block_id)
        selection = self.view.selectionModel()
        if row < 0:
            selection.clearSelection()
            return
        index = self.model.index(row, 0)
        selection.setCurrentIndex(index, selection.SelectionFlag.ClearAndSelect | selection.SelectionFlag.Rows)
        self.view.scrollTo(index)

    def set_viewed(self, block_id) -> None:
        self._quiet = True
        self.model.set_viewed(block_id)
        self._select(block_id)
        self._quiet = False

    def _current(self, current, _previous) -> None:
        if self._quiet or not current.isValid():
            return
        if self.model.is_excluded(current.row()):  # spec 015, RF-4: an excluded block is not drawn
            return
        self.chosen.emit(self.model.row_id(current.row()))


class TopplingDetails(QDialog):
    """The details of the blocks of a toppling joint (RF-25), not modal, with its export."""

    export_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("toppling_details")
        self.model = ResultsModel(self)
        self.view = QTableView()
        self.view.setModel(self.model)
        # R01-14: its columns whole and its long headers on two lines; it opens as wide as its table (RF-4)
        fit_columns(self.view, adjust=True)
        self._sized = False
        self.view.verticalHeader().hide()
        self.view.setSortingEnabled(True)
        self.view.setAlternatingRowColors(True)
        self.title = QLabel()
        # review R01-27, RF-5: the weights and forces are those of a slice of slope one unit of length wide
        self.note = QLabel()
        self.note.setObjectName("toppling_note")
        self.note.setWordWrap(True)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.export = buttons.addButton(tr("Export…"), QDialogButtonBox.ButtonRole.ActionRole)
        self.export.clicked.connect(self.export_requested)
        buttons.rejected.connect(self.close)
        layout = QVBoxLayout(self)
        layout.addWidget(self.title)
        layout.addWidget(self.note)
        layout.addWidget(self.view, 1)
        layout.addWidget(buttons)

    def showEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if not self._sized:  # R01-14, RF-4: at the size of its table the first time, within the screen
            self._sized = True
            open_at_table_size(self)
        super().showEvent(event)

    def set_table(self, table: dict | None, message: str = "") -> None:
        self.setWindowTitle(tr("Toppling Block Details"))
        self.model.set_table(table)
        if table is not None:
            # review R01-27, RF-1: «Joint 17 (ID 3)», not «toppling joint 3»
            self.title.setText(tr("{name}: one row per block from the toe").format(name=table["name"]))
        else:
            self.title.setText(message)
        self.note.setText(table["note"] if table is not None else "")
        self.note.setVisible(table is not None)
        self.export.setEnabled(table is not None)


def table_menu(parent, actions: list) -> QMenu:
    """The context menu of the table: the window's actions (the same as in its menus, B7)."""

    menu = QMenu(parent)
    menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    for action in actions:
        if action is None:
            menu.addSeparator()
        else:
            menu.addAction(action)
    return menu
