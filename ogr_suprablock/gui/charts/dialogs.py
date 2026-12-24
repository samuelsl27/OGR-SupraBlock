# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The dialog of a chart of the results (spec 014, RF-1, RF-4, RF-8 to RF-12, RF-15; plan, «Un diálogo por tipo con
`EditorDialog`»).

One editor for the four kinds, each with its fields: the failure (those with results of the model; the cumulative plot,
the probabilistic ones; the bench, those with a bench design); the variable, or the two of a scatter plot (translated,
their key in ``itemData``); the number of intervals; the relative frequency, the best fit and its candidates, and the
input distribution of a histogram; the regression line of a scatter plot; the cap of the factor of safety; the chart of
the bench; and the rules of the highlight (variable, comparison, value and upper value of a range in the unit of the
user, with the number boxes of OGR-CoreBlock 016: they select on entering and say in line why a value is not valid).
What cannot apply is grey with its reason (B6); OK is grey with its reason while something is not valid. Review R01-13:
the cumulative plot is of every value unless «Group in intervals» is ticked, and the scatter and the cumulative plots
show every factor of safety with «Full range of the factor of safety». Review R02-09: the histogram and the cumulative
plot of the factor of safety of the wedge and the planar failure propose the cap of 100.

``choices`` is what ``chart_variables`` gives for each failure; ``values()`` gives the request of the operation of
the API (internal units).
"""

from __future__ import annotations

from PySide6.QtCore import QTimer, Signal
from PySide6.QtGui import QStandardItemModel
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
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
from ogr_ui.columns import fit_columns, list_width
from ogr_ui.i18n import tr

from ogr_suprablock.api.ops.charts import BENCH_CHARTS, BENCH_NAMES, FIT_NAMES, OCCURRENCE_CHARTS
from ogr_suprablock.core.probabilistic.summary import DEFAULT_CAP, default_cap
from ogr_suprablock.gui.views.common import analysis_name

#: the defaults (OGR-CoreBlock 010, RF-18; spec 012, RF-14)
DEFAULT_BINS = 30
#: the comparisons of a rule (RF-4) and how they are written
OPERATORS = (("<", "<"), ("<=", "≤"), (">", ">"), (">=", "≥"), ("range", "Range"))
#: the titles of the dialogs (texts of the interface)
TITLES = {"histogram": "Histogram", "scatter": "Scatter Plot", "cumulative": "Cumulative Plot",
          "bench": "Bench Design Chart"}
#: the columns of the table of rules
VARIABLE, OPERATOR, VALUE, UPPER = range(4)


class _Count(QSpinBox):
    """A whole number that selects its text on entering, as every number box (B8)."""

    def focusInEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().focusInEvent(event)
        QTimer.singleShot(0, self, self.selectAll)


def _quantity(name: str) -> Quantity:
    return Quantity[name.upper()] if name else Quantity.DIMENSIONLESS


def _label(variable: dict) -> str:
    return variable["name"] + (f" ({variable['unit']})" if variable["unit"] else "")


class ChartEditor(QWidget):
    changed = Signal()

    def __init__(self, kind: str, choices: dict, units, analysis: str | None = None, initial: dict | None = None,
                 parent=None) -> None:
        super().__init__(parent)
        self.kind = kind
        self.choices = choices
        self.units = units
        given = dict(initial or {})
        if given.get("variable", "fs") != "fs":
            given.pop("cap", None)  # R02-09: a chart of another datum says nothing of the cap
        self.analysis = given.get("analysis") or analysis
        if self.analysis not in choices:
            self.analysis = next(iter(choices))
        self.failure = QComboBox()
        self.failure.setObjectName("chart_analysis")
        for key in choices:
            self.failure.addItem(analysis_name(key), key)
        self.failure_label = QLabel()
        form = QFormLayout()
        form.addRow(self.failure_label, self.failure)
        self.variable = QComboBox()
        self.x = QComboBox()
        self.y = QComboBox()
        self.chart = QComboBox()
        self.bins = _Count()
        self.bins.setRange(1, 500)
        self.bins.setValue(DEFAULT_BINS)
        self.relative, self.fit, self.input, self.regression = QCheckBox(), QCheckBox(), QCheckBox(), QCheckBox()
        self.group = QCheckBox()  # review R01-13, RF-1: the intervals of the cumulative plot, an option
        self.full_range = QCheckBox()  # review R01-13, RF-4
        self.zero_cell = QCheckBox()  # R02-24, RF-4b
        self.cap_box = QCheckBox()
        self.cap = QDoubleSpinBox()
        self.cap.setRange(1.0, 1e6)
        self.cap.setDecimals(1)
        self.cap.setValue(DEFAULT_CAP)
        self._cap_kept: bool | None = None  # R02-09: the tick of the cap while it is grey, None when it is not
        self.candidates = {key: QCheckBox() for key in FIT_NAMES}
        self.variable_label, self.x_label, self.y_label = QLabel(), QLabel(), QLabel()
        self.chart_label, self.bins_label = QLabel(), QLabel()
        if kind in ("histogram", "cumulative"):
            form.addRow(self.variable_label, self.variable)
        if kind == "histogram":
            form.addRow(self.bins_label, self.bins)
        if kind == "cumulative":
            form.addRow(self.group, self.bins)
        if kind == "scatter":
            form.addRow(self.x_label, self.x)
            form.addRow(self.y_label, self.y)
        if kind == "bench":
            form.addRow(self.chart_label, self.chart)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(form)
        cap_row = QHBoxLayout()
        cap_row.addWidget(self.cap_box)
        cap_row.addWidget(self.cap)
        cap_row.addStretch(1)
        if kind == "histogram":
            layout.addWidget(self.relative)
            layout.addWidget(self.fit)
            self.candidate_group = QGroupBox()
            grid = QGridLayout(self.candidate_group)
            for index, box in enumerate(self.candidates.values()):
                grid.addWidget(box, index // 4, index % 4)
            layout.addWidget(self.candidate_group)
            layout.addWidget(self.input)
        if kind == "scatter":
            layout.addWidget(self.regression)
        if kind == "bench":
            layout.addWidget(self.zero_cell)
        else:
            layout.addLayout(cap_row)
        if kind in ("scatter", "cumulative"):
            layout.addWidget(self.full_range)
        self.highlight = QCheckBox()
        self.table = QTableWidget(0, 4)
        self.add_button, self.delete_button = QPushButton(), QPushButton()
        if kind in ("histogram", "scatter"):
            layout.addWidget(self.highlight)
            self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            self.table.verticalHeader().setVisible(False)
            # R01-14: the values and the lists whole, also when they change; the datum takes the room left, and the
            # dialog opens as wide as its table
            fit_columns(self.table, elastic=(VARIABLE,), adjust=True,
                        floors={VARIABLE: lambda: list_width(_label(v) for v in self._variables()),
                                OPERATOR: lambda: list_width(tr(shown) for _code, shown in OPERATORS)})
            buttons = QHBoxLayout()
            buttons.addWidget(self.add_button)
            buttons.addWidget(self.delete_button)
            buttons.addStretch(1)
            layout.addLayout(buttons)
            layout.addWidget(self.table, 1)
            self.add_button.clicked.connect(lambda: self.add_rule())
            self.delete_button.clicked.connect(self.delete_rule)
            self.highlight.toggled.connect(self._gate)
        layout.addStretch(0)
        self.retranslate()
        self._fill(given)
        self.failure.currentIndexChanged.connect(self._switch)
        for box in (self.variable, self.x, self.y, self.chart):
            box.currentIndexChanged.connect(self._gate)
        for box in (self.relative, self.fit, self.input, self.regression, self.cap_box, self.group, self.full_range,
                    self.zero_cell, *self.candidates.values()):
            box.toggled.connect(self._gate)
        self.bins.valueChanged.connect(lambda _v: self.changed.emit())
        self.cap.valueChanged.connect(lambda _v: self.changed.emit())
        self._gate()

    # ---- what there is
    def _variables(self) -> list:
        return self.choices[self.analysis]["variables"]

    def _variable(self, key: str | None) -> dict | None:
        return next((v for v in self._variables() if v["key"] == key), None)

    def _fill_variables(self, combo: QComboBox, chosen: str | None) -> None:
        combo.blockSignals(True)
        combo.clear()
        for v in self._variables():
            combo.addItem(_label(v), v["key"])
        combo.setCurrentIndex(max(0, combo.findData(chosen if chosen is not None else "fs")))
        combo.blockSignals(False)

    def _proposed_cap(self) -> float | None:
        """The cap a new chart of the failure in view asks for (review R02-09, RF-2)."""

        return default_cap(self.analysis) if self.kind in ("histogram", "cumulative") else None

    def _fill(self, given: dict) -> None:
        """The fields of the failure in view, with what ``given`` asks where it still applies."""

        self.failure.blockSignals(True)
        self.failure.setCurrentIndex(self.failure.findData(self.analysis))
        self.failure.blockSignals(False)
        self._fill_variables(self.variable, given.get("variable"))
        self._fill_variables(self.x, given.get("x", "volume"))
        self._fill_variables(self.y, given.get("y"))
        self.chart.blockSignals(True)
        self.chart.clear()
        allowed = set(self.choices[self.analysis].get("bench_charts", BENCH_CHARTS))
        model = self.chart.model()
        for key in BENCH_CHARTS:
            self.chart.addItem(tr(BENCH_NAMES[key]), key)
            if key not in allowed and isinstance(model, QStandardItemModel):  # RF-15: grey, saying why (B6)
                item = model.item(self.chart.count() - 1)
                item.setEnabled(False)
                item.setToolTip(tr("Not in the toppling: its blocks have no backbreak, volume or cells"))
        chosen = given.get("chart") if given.get("chart") in allowed else BENCH_CHARTS[0]
        self.chart.setCurrentIndex(self.chart.findData(chosen))
        self.chart.blockSignals(False)
        self.bins.setValue(int(given.get("bins") or DEFAULT_BINS))
        self.group.setChecked(given.get("bins") is not None)
        self.full_range.setChecked(bool(given.get("full_range", False)))
        self.zero_cell.setChecked(bool(given.get("zero_cell", False)))
        self.relative.setChecked(bool(given.get("relative", False)))
        self.fit.setChecked(bool(given.get("fit", False)))
        chosen_candidates = set(given.get("candidates") or FIT_NAMES)
        for key, box in self.candidates.items():
            box.setChecked(key in chosen_candidates)
        self.input.setChecked(bool(given.get("input_distribution", False)))
        self.regression.setChecked(bool(given.get("regression_line", False)))
        cap = given["cap"] if "cap" in given else self._proposed_cap()  # a chart asked without a cap stays so
        self._cap_kept = None
        self.cap_box.setChecked(cap is not None)
        self.cap.setValue(DEFAULT_CAP if cap is None else float(cap))
        self.table.setRowCount(0)
        rules = [r for r in given.get("highlight") or [] if self._variable(r["variable"]) is not None]
        self.highlight.setChecked(bool(rules))
        for rule in rules:
            self.add_rule(rule["variable"], rule["operator"], rule["value"], rule.get("upper"))

    def _switch(self, _index: int) -> None:
        values = self.values()
        # R02-09: a cap the user changed goes to the other failure; the one proposed does not, each has its own
        ticked = self.cap_box.isChecked() if self._cap_kept is None else self._cap_kept
        values["cap"] = float(self.cap.value()) if ticked else None
        if values["cap"] == self._proposed_cap():
            del values["cap"]
        self.analysis = self.failure.currentData()
        self._fill({k: v for k, v in values.items() if k != "analysis"})
        self._gate()

    # ---- the rules (RF-4)
    def add_rule(self, key: str | None = None, operator: str = "<", value: float | None = None,
                 upper: float | None = None) -> int:
        row = self.table.rowCount()
        self.table.insertRow(row)
        combo = QComboBox()
        for v in self._variables():
            combo.addItem(_label(v), v["key"])
        combo.setCurrentIndex(max(0, combo.findData(key or "fs")))
        comparison = QComboBox()
        for code, shown in OPERATORS:
            comparison.addItem(tr(shown), code)
        comparison.setCurrentIndex(max(0, comparison.findData(operator)))
        self.table.setCellWidget(row, VARIABLE, combo)
        self.table.setCellWidget(row, OPERATOR, comparison)
        self._boxes(row, 1.0 if value is None else value, upper)
        combo.currentIndexChanged.connect(lambda _i, widget=combo: self._rule_variable(widget))
        comparison.currentIndexChanged.connect(lambda _i: self._gate())
        self.highlight.setChecked(True)
        self.table.selectRow(row)
        self._gate()
        return row

    def _boxes(self, row: int, value: float, upper: float | None) -> None:
        variable = self._variable(self.table.cellWidget(row, VARIABLE).currentData())
        quantity = _quantity(variable["quantity"])
        for column, number in ((VALUE, value), (UPPER, value if upper is None else upper)):
            box = ValueBox(quantity=quantity, units=self.units)
            box.set_internal(number)
            box.valueChanged.connect(lambda _v: self.changed.emit())
            box.reason_changed.connect(lambda _r: self.changed.emit())
            self.table.setCellWidget(row, column, box)

    def _row_of(self, widget) -> int:
        for row in range(self.table.rowCount()):
            if self.table.cellWidget(row, VARIABLE) is widget:
                return row
        return -1

    def _rule_variable(self, combo) -> None:
        row = self._row_of(combo)
        if row >= 0:
            self._boxes(row, self.table.cellWidget(row, VALUE).internal_value(), None)
            self._gate()

    def delete_rule(self) -> None:
        rows = sorted({i.row() for i in self.table.selectionModel().selectedIndexes()}) or [self.table.rowCount() - 1]
        for row in reversed(rows):
            if row >= 0:
                self.table.removeRow(row)
        self._gate()

    def rules(self) -> list[dict]:
        out = []
        for row in range(self.table.rowCount()):
            operator = self.table.cellWidget(row, OPERATOR).currentData()
            out.append({"variable": self.table.cellWidget(row, VARIABLE).currentData(), "operator": operator,
                        "value": self.table.cellWidget(row, VALUE).internal_value(),
                        "upper": self.table.cellWidget(row, UPPER).internal_value() if operator == "range" else None})
        return out

    # ---- what applies (B6)
    def _plotted(self) -> list[str]:
        if self.kind == "scatter":
            return [self.x.currentData(), self.y.currentData()]
        return [self.variable.currentData()]

    def cap_reason(self) -> str:
        return "" if "fs" in self._plotted() else tr("Only when the factor of safety is plotted")

    def input_reason(self) -> str:
        variable = self._variable(self.variable.currentData())
        if variable is not None and variable.get("input"):
            return ""
        return tr("Only for a datum sampled with a distribution (not an orientation of Fisher)")

    def zero_cell_reason(self) -> str:
        return "" if self.chart.currentData() in OCCURRENCE_CHARTS else \
            tr("Only in the charts of occurrence and of cumulative occurrence of the backbreak cells")

    def _gate(self, *_args) -> None:
        for box, reason in ((self.cap_box, self.cap_reason()), (self.input, self.input_reason()),
                            (self.full_range, self.cap_reason()), (self.zero_cell, self.zero_cell_reason())):
            box.setEnabled(not reason)
            box.setToolTip(reason)
            if box is self.cap_box:  # R02-09: back on the factor of safety, as it was
                if reason and self._cap_kept is None:
                    self._cap_kept = box.isChecked()
                elif not reason and self._cap_kept is not None:
                    kept, self._cap_kept = self._cap_kept, None
                    box.setChecked(kept)
            if reason:
                box.setChecked(False)
        self.cap.setEnabled(self.cap_box.isEnabled() and self.cap_box.isChecked())
        if self.kind == "cumulative":
            self.bins.setEnabled(self.group.isChecked())
            self.bins.setToolTip("" if self.group.isChecked() else tr("Only when grouped in intervals"))
        for box in self.candidates.values():
            box.setEnabled(self.fit.isChecked())
        on = self.highlight.isChecked()
        self.table.setEnabled(on)
        self.delete_button.setEnabled(on and self.table.rowCount() > 0)
        for row in range(self.table.rowCount()):
            upper = self.table.cellWidget(row, UPPER)
            ranged = self.table.cellWidget(row, OPERATOR).currentData() == "range"
            upper.setEnabled(ranged)
            upper.setToolTip("" if ranged else tr("Only for a range"))
        self.changed.emit()

    # ---- the editor of EditorDialog
    def values(self) -> dict:
        out: dict = {"analysis": self.analysis}
        cap = float(self.cap.value()) if self.cap_box.isEnabled() and self.cap_box.isChecked() else None
        rules = self.rules() if self.highlight.isChecked() else []
        full_range = self.full_range.isEnabled() and self.full_range.isChecked()
        if self.kind == "histogram":
            out.update(variable=self.variable.currentData(), bins=int(self.bins.value()), cap=cap)
        if self.kind == "cumulative":
            out.update(variable=self.variable.currentData(),
                       bins=int(self.bins.value()) if self.group.isChecked() else None, cap=cap, full_range=full_range)
        if self.kind == "histogram":
            out.update(relative=self.relative.isChecked(), fit=self.fit.isChecked(),
                       candidates=[k for k, b in self.candidates.items() if b.isChecked()],
                       input_distribution=self.input.isEnabled() and self.input.isChecked(), highlight=rules)
        if self.kind == "scatter":
            out.update(x=self.x.currentData(), y=self.y.currentData(), regression_line=self.regression.isChecked(),
                       highlight=rules, cap=cap, full_range=full_range)
        if self.kind == "bench":
            out.update(chart=self.chart.currentData(),
                       zero_cell=self.zero_cell.isEnabled() and self.zero_cell.isChecked())
        return out

    def invalid_reason(self) -> str:
        if self.kind == "histogram" and self.fit.isChecked() and not any(b.isChecked() for b in
                                                                         self.candidates.values()):
            return tr("Choose at least one candidate distribution")
        if self.highlight.isChecked():
            if self.table.rowCount() == 0:
                return tr("Add at least one rule to highlight, or untick «Highlight data»")
            for rule, row in zip(self.rules(), range(self.table.rowCount())):
                for column in (VALUE, UPPER):
                    box = self.table.cellWidget(row, column)
                    if box.isEnabled() and box.invalid_reason():
                        return tr("Rule {row}: {reason}").format(row=row + 1, reason=box.invalid_reason())
                if rule["operator"] == "range" and rule["upper"] < rule["value"]:
                    return tr("Rule {row}: the upper value cannot be less than the lower one").format(row=row + 1)
        return ""

    def retranslate(self) -> None:
        self.failure_label.setText(tr("Analysis:"))
        self.variable_label.setText(tr("Data to plot:"))
        self.x_label.setText(tr("Horizontal axis:"))
        self.y_label.setText(tr("Vertical axis:"))
        self.chart_label.setText(tr("Chart:"))
        self.bins_label.setText(tr("Number of intervals:"))
        self.relative.setText(tr("Relative frequency"))
        self.fit.setText(tr("Best fit distribution"))
        if hasattr(self, "candidate_group"):
            self.candidate_group.setTitle(tr("Candidate distributions"))
        for key, box in self.candidates.items():
            box.setText(tr(FIT_NAMES[key]))
        self.input.setText(tr("Input distribution"))
        self.regression.setText(tr("Regression line"))
        self.cap_box.setText(tr("Cap the factor of safety at"))
        self.group.setText(tr("Group in intervals:"))
        self.full_range.setText(tr("Full range of the factor of safety"))
        self.full_range.setStatusTip(tr("Without it, the factor of safety is shown at first up to the outer fence of its "
                                        "values (Q3 + 3·IQR), never below twice the design factor"))
        self.zero_cell.setText(tr("Start at a backbreak of 0 with the blocks not formed"))
        self.zero_cell.setStatusTip(tr("The first point is the probability that a block generated gives no valid block; "
                                       "the cumulative curve starts from it and ends at 1"))
        self.highlight.setText(tr("Highlight data"))
        self.add_button.setText(tr("Add Rule"))
        self.delete_button.setText(tr("Delete Rule"))
        self.table.setHorizontalHeaderLabels([tr("Data"), tr("Comparison"), tr("Value"), tr("Upper value")])
