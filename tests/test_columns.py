# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R01-14: the columns that read whole, the fitting alone (RF-1 to RF-3) and the detector of the tests, off screen
with the fonts of Windows."""

from __future__ import annotations

from _columns import cuts, real_fonts
from _gui import delete_windows, qapp
from PySide6.QtCore import QAbstractTableModel, QEvent, QModelIndex, QPoint, Qt
from PySide6.QtGui import QHelpEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QComboBox, QDoubleSpinBox, QLabel, QTableView, QTableWidget, QTableWidgetItem, QToolTip

from ogr_ui import themes


def _table(header, rows, width=400, height=200, elastic=None, fitted=True, adjust=False):
    from ogr_suprablock.gui.columns import fit_columns

    table = QTableWidget(len(rows), len(header))
    table.setHorizontalHeaderLabels(header)
    for r, cells in enumerate(rows):
        for c, text in enumerate(cells):
            table.setItem(r, c, QTableWidgetItem(text))
    if fitted:
        fit_columns(table, elastic=elastic, adjust=adjust)
    table.resize(width, height)
    table.show()
    qapp().processEvents()
    return table


def _settle():
    for _ in range(3):
        qapp().processEvents()


# ------------------------------------------------------------ T1: the detector


def test_the_detector_finds_what_a_table_cuts_and_nothing_in_a_roomy_one():
    with real_fonts():
        try:
            table = _table(["Dip direction (°)", "Value", "Unit", "Rule"], [["1234567.891", "", "kPa", ""]],
                           width=900, fitted=False)
            box = QDoubleSpinBox()
            box.setRange(-1e9, 1e9)
            box.setValue(123456.5)
            combo = QComboBox()
            combo.addItems(["Joint 4 (45/052) · cohesion (kPa)"])
            table.setCellWidget(0, 1, box)
            table.setCellWidget(0, 3, combo)
            for column in range(4):
                table.setColumnWidth(column, 30)
            _settle()
            found = {(what, column) for what, _row, column, *_rest in cuts(table)}
            assert {("header", 0), ("cell", 0), ("widget", 1), ("widget", 3)} <= found, found
            for column in range(4):
                table.setColumnWidth(column, 220)
            _settle()
            assert cuts(table) == []
        finally:
            delete_windows()


# ------------------------------------------------------------ T2: the fitting (RF-1, RF-3)


def test_a_wide_row_out_of_sight_counts():
    with real_fonts():
        try:
            rows = [[str(i), "1.0"] for i in range(100)]
            rows[90][1] = "Latin Hypercube and something longer"
            table = _table(["ID", "Value"], rows, width=600, height=150)
            assert table.rowViewportPosition(90) > table.viewport().height()  # out of sight
            assert cuts(table) == []
        finally:
            delete_windows()


class _Big(QAbstractTableModel):
    """5000 rows of short numbers and one long text, which the model names."""

    def __init__(self, long_row=4321):
        super().__init__()
        self.long_row = long_row

    def rowCount(self, parent=QModelIndex()):  # noqa: N802 (Qt API)
        return 0 if parent.isValid() else 5000

    def columnCount(self, parent=QModelIndex()):  # noqa: N802 (Qt API)
        return 0 if parent.isValid() else 2

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            if index.row() == self.long_row and index.column() == 1:
                return "a very long text that only one row has"
            return f"{index.row() * 0.5:.2f}"
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):  # noqa: N802 (Qt API)
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return ("ID", "Value")[section]
        return None

    def widest_rows(self):
        return [self.long_row]


def test_a_large_table_is_measured_on_a_sample_and_on_the_rows_the_model_names():
    from ogr_suprablock.gui.columns import SAMPLE, fit_columns

    with real_fonts():
        try:
            view = QTableView()
            view.setModel(_Big())
            fitter = fit_columns(view)
            assert len(fitter._rows(view.model())) < SAMPLE + 10
            view.resize(500, 200)
            view.show()
            _settle()
            assert cuts(view, rows=[0, 4321, 4999]) == []
        finally:
            delete_windows()


def test_the_room_left_is_shared_among_the_elastic_columns():
    with real_fonts():
        try:
            table = _table(["Name", "Value", "Unit"], [["Factor of safety", "1.23", "—"]], width=700)
            header = table.horizontalHeader()
            needs = table.findChild(object, "column_fitter").needs
            extra = [header.sectionSize(c) - needs[c] for c in range(3)]
            assert sum(needs) + sum(extra) == table.viewport().width()  # nothing empty at the right
            assert min(extra) > 100 and max(extra) - min(extra) <= 1  # shared alike
            only_name = _table(["Name", "Value", "Unit"], [["Factor of safety", "1.23", "—"]], width=700,
                               elastic=(0,))
            fitter = only_name.findChild(object, "column_fitter")
            header = only_name.horizontalHeader()
            assert [header.sectionSize(c) for c in (1, 2)] == fitter.needs[1:]
            assert sum(header.sectionSize(c) for c in range(3)) == only_name.viewport().width()
            assert cuts(only_name) == []
        finally:
            delete_windows()


def test_without_room_the_table_scrolls_and_cuts_nothing():
    with real_fonts():
        try:
            header = ["Force to Prevent Toppling (kN/m)", "Force to Prevent Sliding (kN/m)", "Normal Force (kN/m)"]
            table = _table(header, [["-422.44", "0.00", "455.30"]], width=150)
            assert table.horizontalScrollBar().maximum() > 0
            assert cuts(table) == []
        finally:
            delete_windows()


def test_a_width_set_by_hand_is_kept_until_the_columns_change():
    with real_fonts():
        try:
            table = _table(["Name", "Value"], [["Factor of safety", "1.23"]], width=500)
            header = table.horizontalHeader()
            header.resizeSection(0, header.sectionSize(0) + 40)  # Qt's, not the user's: undone
            _settle()
            assert header.sectionSize(0) == table.findChild(object, "column_fitter").widths()[0]
            edge = QPoint(header.sectionViewportPosition(1) + header.sectionSize(1) - 1, header.height() // 2)
            QTest.mousePress(header.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, edge)
            QTest.mouseMove(header.viewport(), edge + QPoint(60, 0))
            QTest.mouseRelease(header.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                               edge + QPoint(60, 0))
            dragged = header.sectionSize(1)
            table.resize(520, 200)
            _settle()
            assert header.sectionSize(1) == dragged and 1 in table.findChild(object, "column_fitter").user
            table.setHorizontalHeaderLabels(["Nombre", "Valor"])
            _settle()
            assert 1 not in table.findChild(object, "column_fitter").user
            assert cuts(table) == []
        finally:
            delete_windows()


def test_a_box_that_changes_its_text_fits_its_column_again():
    with real_fonts():
        try:
            table = _table(["Data", "Value", "Current"], [["", "", ""]], width=200)
            combo, box, label = QComboBox(), QDoubleSpinBox(), QLabel("0")
            combo.addItems(["FS", "Joint property «p2» · friction angle (°)"])
            box.setRange(-1e9, 1e9)
            box.setValue(1.0)
            for column, widget in enumerate((combo, box, label)):
                table.setCellWidget(0, column, widget)
            _settle()
            assert cuts(table) == []
            box.setSuffix(" kPa")
            box.setValue(-123456.75)
            label.setText("1234.56 kPa")
            _settle()
            assert cuts(table) == []
        finally:
            delete_windows()


def test_the_table_asks_for_the_width_of_its_content():
    from ogr_suprablock.gui.columns import fitter_of

    with real_fonts():
        try:
            table = _table(["Name", "Force to Prevent Toppling (kN/m)"], [["Toe", "-422.44"]], width=100, adjust=True)
            assert table.sizeHint().width() >= fitter_of(table).content_width()
        finally:
            delete_windows()


# ------------------------------------------------------------ T3: the header (RF-2)


def test_a_header_wider_than_its_content_goes_on_two_lines():
    with real_fonts():
        try:
            table = _table(["Mode", "Force to Prevent Toppling (kN/m)"], [["Sliding", "0.00"]], width=200)
            header = table.horizontalHeader()
            assert header.shown_text(0) == "Mode"
            assert header.shown_text(1).count("\n") == 1
            assert header.shown_text(1).replace("\n", " ") == "Force to Prevent Toppling (kN/m)"
            assert header.sectionSize(1) < header.need(1, "Force to Prevent Toppling (kN/m)").width()
            assert header.height() >= 2 * header.fontMetrics().lineSpacing()
            assert table.model().headerData(1, Qt.Orientation.Horizontal) == "Force to Prevent Toppling (kN/m)"
            assert cuts(table) == []
        finally:
            delete_windows()


def test_a_header_narrowed_by_hand_says_itself_whole():
    with real_fonts():
        try:
            table = _table(["Name", "Dip direction (°)"], [["Joint 1", "180.00"]], width=300)
            header = table.horizontalHeader()
            header.resizeSection(1, 20)
            _settle()
            centre = QPoint(header.sectionViewportPosition(1) + 10, header.height() // 2)
            event = QHelpEvent(QEvent.Type.ToolTip, centre, header.viewport().mapToGlobal(centre))
            header.viewportEvent(event)
            assert QToolTip.text() == "Dip direction (°)"
            QToolTip.hideText()
        finally:
            delete_windows()


def test_the_header_measures_the_same_in_both_themes():
    with real_fonts():
        try:
            for theme in ("dark", "light"):
                themes.apply_theme(qapp(), theme)
                table = _table(["Block", "Force to Prevent Sliding (kN/m)", "Tension at the Base"],
                               [["1", "0.00", "No"]], width=250)
                assert cuts(table) == [], theme
        finally:
            themes.apply_theme(qapp(), "light")  # rule 5
            delete_windows()
