# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«Analysis > Scale Block…» (spec 015, RF-7 to RF-9, RF-13, RF-14; plan, «La ventana»).

The table of the dialog of the program of reference, «Type · Current value · Scaling value», for the failure of the view
that is active (the wedge or the planar failure): grouped in trace lengths, maximum persistence and block data, a box
to tick each parameter, the current value of the block in view (with its scaling; «—» without one) and the scaling
value, which is the current one in a row not ticked. The rows that do not apply (no tension crack, no basal joint) are
grey with the reason, and the whole table while the persistence analysis or the bench design act (RF-14). «Maximize»
clears every limit at once (RF-13). It is put in the ``EditorDialog`` of OGR-CoreBlock 016 (Apply, OK and Cancel) and
applied as one step by the API (``scale_set``).
"""

from __future__ import annotations

import math

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ogr_coreblock.ui.editors.fields import ValueBox
from ogr_coreblock.units import Quantity
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from ogr_suprablock.gui.water_dialogs import _enable

#: the quantity of each kind of parameter
QUANTITIES = {"length": Quantity.LENGTH, "volume": Quantity.VOLUME, "weight": Quantity.WEIGHT}
#: the titles of the failures (texts of the interface)
TITLES = {"wedge": "Scale Block: Wedge", "planar": "Scale Block: Planar"}


def _note(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setStyleSheet(f"color: {theme_color('muted')};")
    return label


class ScaleEditor(QWidget):
    """The limits of one failure: ``got`` is what ``scale_get`` gives, ``units`` the project's :class:`Units`."""

    changed = Signal()
    #: «Maximize»: every limit of the failure cleared at once (RF-13)
    maximize = Signal()

    def __init__(self, got: dict, units, parent=None) -> None:
        super().__init__(parent)
        self.units = units
        self.analysis = got["analysis"]
        self.got = got
        self.ticks: dict[str, QCheckBox] = {}
        self.boxes: dict[str, ValueBox] = {}
        self.currents: dict[str, QTableWidgetItem] = {}
        self.table = QTableWidget(0, 3)
        self.table.setObjectName("scale_table")
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column in (1, 2):
            self.table.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        self.blocked = QLabel()
        self.blocked.setObjectName("scale_blocked")
        self.blocked.setWordWrap(True)
        self.blocked.setStyleSheet(f"color: {theme_color('error')};")
        self.maximize_button = QPushButton(tr("Maximize"))
        self.maximize_button.setObjectName("maximize")
        self.maximize_button.setToolTip(tr("Clear every scaling value: back to the maximum block"))
        self.maximize_button.clicked.connect(self.maximize.emit)
        bottom = QHBoxLayout()
        bottom.addWidget(self.maximize_button)
        bottom.addStretch(1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.blocked)
        layout.addWidget(self.table, 1)
        layout.addLayout(bottom)
        note = tr("Each block is scaled down, never up, until every value ticked is met; with several, the one that "
                  "gives the smallest block. The values apply to every block of every pair and of every sample, each "
                  "joint 1 and joint 2 being those of its pair; the weight is the volume times the unit weight of the "
                  "rock.")
        if self.analysis == "planar":
            note += " " + tr("With a given slope length the whole block is scaled, its length too; with the automatic "
                             "length, only its section, per metre.")
        layout.addWidget(_note(note))
        self._build(got)
        self.retranslate()

    # -------------------------------------------------------- building

    def _build(self, got: dict) -> None:
        self.table.setRowCount(0)
        group = None
        bold = QFont()
        bold.setBold(True)
        for row in got["rows"]:
            if row["group"] != group:
                group = row["group"]
                at = self.table.rowCount()
                self.table.insertRow(at)
                item = QTableWidgetItem(row["group_name"])
                item.setFont(bold)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled)
                self.table.setItem(at, 0, item)
                self.table.setSpan(at, 0, 1, 3)
            at = self.table.rowCount()
            self.table.insertRow(at)
            quantity = QUANTITIES[row["quantity"]]
            symbol = self.units.symbol(quantity)
            tick = QCheckBox(f"{row['name']} ({symbol})" if symbol else row["name"])
            tick.setObjectName(f"tick.{row['key']}")
            tick.setChecked(bool(row["active"]))
            tick.toggled.connect(self._changed)
            self.table.setCellWidget(at, 0, tick)
            current = QTableWidgetItem("—" if row["current"] is None else self.units.text(row["current"], quantity))
            current.setFlags(Qt.ItemFlag.ItemIsEnabled)
            current.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(at, 1, current)
            box = ValueBox(quantity=quantity, units=self.units, minimum=0.0, maximum=math.inf, include_minimum=False)
            box.setObjectName(f"value.{row['key']}")
            box.set_internal(self._start(row, quantity))
            box.valueChanged.connect(self._changed)
            box.reason_changed.connect(self._changed)
            self.table.setCellWidget(at, 2, box)
            self.ticks[row["key"]], self.boxes[row["key"]], self.currents[row["key"]] = tick, box, current
        self._update()

    def _start(self, row: dict, quantity: Quantity) -> float:
        """The scaling value a row shows: its own when ticked, or when the block has none of that measure (a crack or
        a basal joint it has not); else the current value, rounded as it is shown (the reference starts so)."""

        if row["active"] or not row["current"]:
            return float(row["value"])
        shown = round(self.units.shown(row["current"], quantity), self.units.places(quantity))
        return self.units.internal(shown, quantity) if shown > 0.0 else float(row["current"])

    def retranslate(self) -> None:
        self.table.setHorizontalHeaderLabels([tr("Type"), tr("Current value"), tr("Scaling value")])

    def refresh(self, got: dict) -> None:
        """The current values of the block in view again (after Apply or «Maximize», once computed), the ticks and the
        values as the project keeps them."""

        self.got = got
        self._build(got)

    # -------------------------------------------------------- state

    def _changed(self, *_args) -> None:
        self._update()
        self.changed.emit()

    def _update(self) -> None:
        """Grey what does not apply, saying why (B6): the whole table while the persistence acts (RF-14), the rows of a
        crack or a basal joint the model has not, and the value of a row not ticked."""

        blocked = self.got.get("blocked") or ""
        self.blocked.setText(blocked)
        self.blocked.setVisible(bool(blocked))
        for row in self.got["rows"]:
            key = row["key"]
            tick, box = self.ticks[key], self.boxes[key]
            reason = blocked or row["reason"]
            _enable(tick, not reason or tick.isChecked(), reason)
            _enable(box, not reason and tick.isChecked(), reason or tr("Tick the parameter to scale by it"))
        _enable(self.maximize_button, bool(self.got.get("scaled")) or any(t.isChecked() for t in self.ticks.values()),
                tr("No block is scaled"))

    def values(self) -> dict:
        """The limits to apply: each tick and its value (the stored one when the box holds none valid, as a row of a
        crack the model has not, whose current value is 0)."""

        out = {}
        for row in self.got["rows"]:
            key = row["key"]
            value = self.boxes[key].internal_value()
            if not (math.isfinite(value) and value > 0.0):
                value = float(row["value"])
            out[key] = {"active": self.ticks[key].isChecked(), "value": value}
        return {"limits": out}

    def invalid_reason(self) -> str:
        for row in self.got["rows"]:
            box = self.boxes[row["key"]]
            if not self.ticks[row["key"]].isChecked():
                continue
            reason = box.invalid_reason()
            if reason:
                return tr("{field}: {reason}").format(field=row["name"], reason=reason)
        return ""

    def set_units(self, units) -> None:
        self.units = units
        self._build(self.got)
