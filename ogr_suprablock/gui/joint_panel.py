# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The panel of the joints (spec 003, RF-24, RF-7; plan, «Panel lateral»; B3 of the guide of Block:
the orientations of the joints editable in a fixed side panel, with step arrows, without a dialog).

A dock on the right of the window with every orientation: its number (RF-7), its set with its colour
(B4), its dip and its dip direction. A dip or a direction is edited in a number box with arrows of 1°;
what is written is applied through the API (``joint_orientation_set``: one step «Joint orientation»,
RF-20) and the window computes and shows it (B2). The orientations of a set out of the analysis are
grey, cannot be edited, and say why.

It is built with the window, so it imports nothing heavy: the number box is OGR-GUI's, not the common
editors' (they bring the statistics with them; spec 002, «Cambios durante la implementación»).
"""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDockWidget,
    QHeaderView,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
)

from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from ogr_ui.widgets.number_box import NumberBox

#: the columns of the table: the number, the set, and the two angles that can be edited
COLUMNS = ("number", "set", "dip", "dip_direction")
#: the range of each angle (degrees), as the core checks it (``core.joints.model``)
RANGES = {"dip": (0.0, 90.0), "dip_direction": (0.0, 360.0)}


def _swatch(colour: str) -> QIcon:
    pixmap = QPixmap(12, 12)
    pixmap.fill(QColor(colour))
    return QIcon(pixmap)


def _angle(value: float) -> str:
    text = f"{value:.8f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


class _AngleDelegate(QStyledItemDelegate):
    """A number box with arrows of 1° and the range of its angle; Escape leaves the cell as it was."""

    def __init__(self, panel) -> None:
        super().__init__(panel.table)
        self.panel = panel

    def createEditor(self, parent, option, index):  # noqa: N802 (Qt API)
        key = COLUMNS[index.column()]
        if key not in RANGES:
            return None
        box = NumberBox(parent)
        box.setDecimals(8)
        box.setRange(*RANGES[key])
        box.setSingleStep(1.0)
        box.setSuffix("°")
        box.setFrame(False)
        return box

    def setEditorData(self, editor, index) -> None:  # noqa: N802 (Qt API)
        # B8, what is there is selected on entering: Qt selects it when it opens the editor (double click, F2, Tab).
        # Not again later: a cell opened by a key already holds that key, and selecting it then made the next key
        # take its place («70» became «0», R01-07)
        editor.setValue(float(index.data(Qt.ItemDataRole.UserRole)))

    def setModelData(self, editor, model, index) -> None:  # noqa: N802 (Qt API)
        value = float(editor.value())
        if value != float(index.data(Qt.ItemDataRole.UserRole)):
            number = int(index.siblingAtColumn(0).data(Qt.ItemDataRole.UserRole))
            # after the editor has closed: applying rebuilds the table under it
            QTimer.singleShot(0, lambda: self.panel.apply(number, **{COLUMNS[index.column()]: value}))


class JointPanel(QDockWidget):
    """The panel of the joints of ``window`` (a ``MainWindow``)."""

    def __init__(self, window) -> None:
        super().__init__(tr("Joints"), window)
        self.window_ = window
        self.setObjectName("joint_panel")
        self.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea)
        self.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetMovable
                         | QDockWidget.DockWidgetFeature.DockWidgetClosable)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels([tr("Joint"), tr("Joint set"), tr("Dip") + " (°)",
                                              tr("Dip direction") + " (°)"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked
                                   | QAbstractItemView.EditTrigger.EditKeyPressed
                                   | QAbstractItemView.EditTrigger.AnyKeyPressed)
        self.table.setItemDelegate(_AngleDelegate(self))
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setStretchLastSection(True)
        self.table.setMinimumWidth(260)
        self.setWidget(self.table)
        self.refresh()

    def refresh(self) -> None:
        """Show the orientations of the project as they are now."""

        joints = self.window_.document.project.section("joints")
        rows = joints.numbered()
        self.table.setRowCount(len(rows))
        muted = QBrush(QColor(theme_color("muted")))
        why = tr("Not in the analysis: its joints are not tried")
        for row, (number, index, position) in enumerate(rows):
            family = joints.families[index]
            orientation = family.orientations[position]
            cells = [QTableWidgetItem(str(number)), QTableWidgetItem(_swatch(family.colour), family.name),
                     QTableWidgetItem(_angle(orientation.dip)), QTableWidgetItem(_angle(orientation.dip_direction))]
            values = [number, family.key, orientation.dip, orientation.dip_direction]
            for column, (cell, value) in enumerate(zip(cells, values)):
                cell.setData(Qt.ItemDataRole.UserRole, value)
                flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
                if COLUMNS[column] in RANGES and family.included:
                    flags |= Qt.ItemFlag.ItemIsEditable
                cell.setFlags(flags)
                if not family.included:
                    cell.setForeground(muted)
                    cell.setToolTip(why)  # B6: what cannot be edited says why
                elif COLUMNS[column] in RANGES:
                    cell.setToolTip(tr("Write a value or use the arrows: each change is one step that can be undone"))
                self.table.setItem(row, column, cell)

    def apply(self, number: int, **values) -> None:
        """The joint ``number`` with ``values`` (``dip``, ``dip_direction``), through the API (RF-20)."""

        if self.window_.run("joint_orientation_set", number=number, compute=False, **values) is not None:
            self.window_.changed()
