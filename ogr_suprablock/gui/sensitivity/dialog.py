# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The dialog of the sensitivity analysis (spec 011, RF-3, RF-6, RF-15; plan, «Diálogo con `EditorDialog`»).

The failure (those with results of the model and a block in view), the block it analyses, the number of intervals
(1 to 1000, 100 by default) and a table of variables: the variable (a drop-down, its key in ``itemData``), «from» and
«to» in the unit of the user (the number boxes of OGR-CoreBlock 016: they select on entering, say in line why a value is
not valid and Escape undoes only the box) and its value in the model, read only; rows are added and deleted. Choosing a
variable proposes a range around its value (RF-6). The rows of the last analysis of the failure that the block still
has come back (RF-15). «From» equal to «to» leaves OK grey with its reason (RF-3).

``choices`` is what the API gives (``sensitivity_variables``) for each failure; ``values()`` gives the failure, the
block, the intervals and the rows in internal units, for ``sensitivity_run``.
"""

from __future__ import annotations

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from ogr_coreblock.ui.editors.fields import ValueBox
from ogr_coreblock.units import Quantity
from ogr_ui.i18n import tr

from ogr_suprablock.core.sensitivity.rows import DEFAULT_INTERVALS, FEWEST_INTERVALS, MOST_INTERVALS
from ogr_suprablock.gui.columns import fit_columns
from ogr_suprablock.gui.views.common import analysis_name

#: the columns of the table
VARIABLE, FROM, TO, CURRENT = range(4)


class _Intervals(QSpinBox):
    """The number of intervals: it selects its text on entering, as every number box (B8)."""

    def focusInEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().focusInEvent(event)
        QTimer.singleShot(0, self, self.selectAll)


def _quantity(name: str) -> Quantity:
    return Quantity[name.upper()] if name else Quantity.DIMENSIONLESS


class SensitivityEditor(QWidget):
    changed = Signal()

    def __init__(self, choices: dict, analysis: str, units, initial: dict | None = None, parent=None) -> None:
        super().__init__(parent)
        self.choices = choices
        self.units = units
        self.analysis = analysis if analysis in choices else next(iter(choices))
        self.failure = QComboBox()
        self.failure.setObjectName("sensitivity_analysis")
        for key in choices:
            self.failure.addItem(analysis_name(key), key)
        self.failure.setCurrentIndex(self.failure.findData(self.analysis))
        self.failure.currentIndexChanged.connect(self._switch)
        self.block = QLabel()
        self.block.setObjectName("sensitivity_block")
        self.intervals = _Intervals()
        self.intervals.setObjectName("sensitivity_intervals")
        self.intervals.setRange(FEWEST_INTERVALS, MOST_INTERVALS)
        self.intervals.setValue(DEFAULT_INTERVALS)
        self.intervals.valueChanged.connect(lambda _v: self.changed.emit())
        self.table = QTableWidget(0, 4)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        # R01-14: the numbers and the variable whole, also when they change; the variable takes the room left, and the
        # dialog opens as wide as its table
        fit_columns(self.table, elastic=(VARIABLE,), adjust=True)
        self.add_button = QPushButton()
        self.delete_button = QPushButton()
        self.add_button.clicked.connect(lambda: self.add_row())
        self.delete_button.clicked.connect(self.delete_row)
        self.clipped = QLabel()
        self.clipped.setObjectName("sensitivity_clipped")
        self.clipped.setWordWrap(True)
        form = QFormLayout()
        self.failure_label, self.block_label, self.intervals_label = QLabel(), QLabel(), QLabel()
        form.addRow(self.failure_label, self.failure)
        form.addRow(self.block_label, self.block)
        form.addRow(self.intervals_label, self.intervals)
        buttons = QHBoxLayout()
        buttons.addWidget(self.add_button)
        buttons.addWidget(self.delete_button)
        buttons.addStretch(1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(form)
        layout.addLayout(buttons)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.clipped)
        self.retranslate()
        self._load(initial)

    # ---- what there is
    def _variables(self, analysis: str | None = None) -> list:
        return self.choices[analysis or self.analysis]["variables"]

    def _variable(self, key: str) -> dict | None:
        return next((v for v in self._variables() if v["variable"] == key), None)

    def _load(self, initial: dict | None) -> None:
        """The rows given, else those of the last analysis of the failure the block still has, else one row."""

        found = self.choices[self.analysis]
        self.block.setText(found["title"])
        given = initial if initial is not None else found.get("saved")
        self.table.setRowCount(0)
        keys = {v["variable"] for v in self._variables()}
        rows = [r for r in (given or {}).get("rows", []) if r["variable"] in keys]
        self.intervals.setValue(int((given or {}).get("intervals", DEFAULT_INTERVALS)) if rows else DEFAULT_INTERVALS)
        if rows:
            for row in rows:
                self.add_row(row["variable"], row["from"], row["to"])
        else:
            self.add_row()
        self.changed.emit()

    def _switch(self, _index: int) -> None:
        self.analysis = self.failure.currentData()
        self._load(None)

    # ---- the rows
    def add_row(self, key: str | None = None, start: float | None = None, stop: float | None = None) -> int:
        variables = self._variables()
        row = self.table.rowCount()
        self.table.insertRow(row)
        combo = QComboBox()
        for v in variables:
            combo.addItem(v["label"] + (f" ({v['unit']})" if v["unit"] else ""), v["variable"])
        current = QLabel()
        self.table.setCellWidget(row, VARIABLE, combo)
        self.table.setCellWidget(row, CURRENT, current)
        if key is None:  # a variable not yet in the table, the first one by default
            used = {self.table.cellWidget(r, VARIABLE).currentData() for r in range(row)}
            key = next((v["variable"] for v in variables if v["variable"] not in used), variables[0]["variable"])
        combo.setCurrentIndex(max(0, combo.findData(key)))
        self._set_variable(row, start, stop)
        combo.currentIndexChanged.connect(lambda _i, box=combo: self._chosen(box))
        self.table.selectRow(row)
        self.changed.emit()
        return row

    def _row_of(self, widget) -> int:
        for row in range(self.table.rowCount()):
            if self.table.cellWidget(row, VARIABLE) is widget:
                return row
        return -1

    def _chosen(self, combo) -> None:
        row = self._row_of(combo)
        if row >= 0:
            self._set_variable(row)
            self.changed.emit()

    def _set_variable(self, row: int, start: float | None = None, stop: float | None = None) -> None:
        """The boxes of ``row`` for its variable: its quantity, unit and range, and «from» and «to» given or proposed
        (RF-6)."""

        variable = self._variable(self.table.cellWidget(row, VARIABLE).currentData())
        quantity = _quantity(variable["quantity"])
        power = float(variable.get("power", 1.0))
        low = variable["low"] if variable["low"] is not None else -float("inf")
        high = variable["high"] if variable["high"] is not None else float("inf")
        proposed = variable["proposed"]
        for column, value in ((FROM, proposed[0] if start is None else start),
                              (TO, proposed[1] if stop is None else stop)):
            # a box of the quantity of the variable; an open end is reached: that point has no value (RF-10)
            box = ValueBox(quantity=quantity, units=self.units, minimum=low, maximum=high, power=power,
                           compound="^(1−b)" if power != 1.0 else "")
            box.set_internal(value)
            box.valueChanged.connect(lambda _v: self._edited())
            box.reason_changed.connect(lambda _r: self.changed.emit())
            self.table.setCellWidget(row, column, box)
        self.table.cellWidget(row, CURRENT).setText(
            self.units.text(variable["current"], quantity) if power == 1.0 else f"{variable['current']:g}")
        self._edited()

    def _edited(self) -> None:
        self._say_clipped()
        self.changed.emit()

    def delete_row(self) -> None:
        rows = sorted({i.row() for i in self.table.selectionModel().selectedIndexes()}) or [self.table.rowCount() - 1]
        for row in reversed(rows):
            if row >= 0:
                self.table.removeRow(row)
        self.changed.emit()

    def row_values(self, row: int) -> dict:
        return {"variable": self.table.cellWidget(row, VARIABLE).currentData(),
                "from": self.table.cellWidget(row, FROM).internal_value(),
                "to": self.table.cellWidget(row, TO).internal_value()}

    def _say_clipped(self) -> None:
        """A range that reaches an open end of its datum: that point has no value (casos límite)."""

        notes = []
        for row in range(self.table.rowCount()):
            combo = self.table.cellWidget(row, VARIABLE)
            if combo is None or self.table.cellWidget(row, TO) is None:
                continue
            variable = self._variable(combo.currentData())
            values = self.row_values(row)
            ends = [(variable["low"], variable["include_low"]), (variable["high"], variable["include_high"])]
            if any(end is not None and not included and end in (values["from"], values["to"]) for end, included in ends):
                notes.append(tr("Row {row}: the end of the range outside the valid values will have no value").format(
                    row=row + 1))
        self.clipped.setText("\n".join(notes))
        self.clipped.setVisible(bool(notes))

    # ---- the editor of EditorDialog
    def values(self) -> dict:
        return {"analysis": self.analysis, "block_id": self.choices[self.analysis]["block_id"],
                "intervals": int(self.intervals.value()),
                "rows": [self.row_values(row) for row in range(self.table.rowCount())]}

    def invalid_reason(self) -> str:
        if self.table.rowCount() == 0:
            return tr("Add at least one variable")
        for row in range(self.table.rowCount()):
            for column in (FROM, TO):
                reason = self.table.cellWidget(row, column).invalid_reason()
                if reason:
                    return tr("Row {row}: {reason}").format(row=row + 1, reason=reason)
            values = self.row_values(row)
            if values["from"] == values["to"]:
                return tr("Row {row}: «from» and «to» must be different").format(row=row + 1)
        return ""

    def retranslate(self) -> None:
        self.failure_label.setText(tr("Analysis:"))
        self.block_label.setText(tr("Block:"))
        self.intervals_label.setText(tr("Number of intervals:"))
        self.add_button.setText(tr("Add Row"))
        self.delete_button.setText(tr("Delete Row"))
        self.table.setHorizontalHeaderLabels([tr("Variable"), tr("From value"), tr("To value"), tr("Current value")])
