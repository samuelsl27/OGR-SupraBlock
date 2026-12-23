# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«Joints > Joint Statistics…» (spec 012, RF-5): every variable of the joint properties in one table.

One row per parameter of the strength model of each property and its waviness: the property, the parameter, the
distribution (a list: its text translated, its key in ``itemData``), the mean (the value of the parameter, read only:
it is changed in «Joints > Properties…»), the standard deviation and the relative minimum and maximum, in the units of
the user. «Copy» writes the rows chosen (or all) as tab-separated text; «Paste» takes such text over the rows chosen
from the first; «3σ» puts both relative limits at three deviations from the mean in the rows chosen (OGR-CoreBlock
010, ``three_sigma``). Whether a distribution is defined with its mean is asked to the core (``problem``), and the
first that is not greys Apply with its reason (B6). :meth:`values` gives the properties as ``joint_properties_set``
takes them. A property whose shear strength is random (review R02-19) has only the row of its waviness, and the note
says which they are.

The table and its commands are :class:`StatisticsTable`, which «Support > Bolt Statistics…» shares (review R01-31,
``bolt_statistics``): each kind says only its rows and its values.
"""

from __future__ import annotations

import re

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ogr_coreblock.strength import MODELS, WAVINESS
from ogr_coreblock.ui.editors.model import Units, quantity_of
from ogr_coreblock.units import Quantity
from ogr_ui.columns import fit_columns
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from ogr_suprablock.core.joints.model import MODEL_KEYS, STRENGTH, WAVINESS_KEY
from ogr_suprablock.core.joints.section import JOINTS
from ogr_suprablock.core.probabilistic.distribution import KINDS, Distribution, of, problem, write_distribution

#: the columns of the table
PROPERTY, PARAMETER, KIND, MEAN, STD, MINIMUM, MAXIMUM = range(7)
_SPLIT = re.compile(r"[\t;]")


class StatisticsTable(QWidget):
    """The table of the distributions of the parameters of some properties (spec 012, RF-5; review R01-31, RF-4): one
    row per parameter, filled by :meth:`_fill` of each kind (the joints, the bolts) with :meth:`_add_row`; the commands,
    the units and the reason are common. ``note`` says what the table is; ``owner`` titles its first column."""

    changed = Signal()

    def __init__(self, units: Units, note: str, owner: str, name: str, parent=None) -> None:
        super().__init__(parent)
        self.units = units
        #: (property key, parameter key, quantity, power, mean) of each row
        self.rows: list[tuple[str, str, Quantity, float, float]] = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        label = QLabel(note)
        label.setWordWrap(True)
        layout.addWidget(label)
        self.table = QTableWidget(0, 7)
        self.table.setObjectName(name)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        fit_columns(self.table)  # R01-14: every column whole, the long headers on two lines
        self.table.setHorizontalHeaderLabels([owner, tr("Parameter"), tr("Distribution"), tr("Mean"),
                                              tr("Std. Dev."), tr("Rel. min"), tr("Rel. max")])
        self._filling = True
        self._fill()
        self._filling = False
        self.table.itemChanged.connect(self._edited)
        layout.addWidget(self.table, 1)
        buttons = QHBoxLayout()
        self.copy_button = QPushButton(tr("Copy"))
        self.copy_button.clicked.connect(self.copy)
        self.paste_button = QPushButton(tr("Paste"))
        self.paste_button.clicked.connect(self.paste)
        self.sigma_button = QPushButton(tr("3σ"))
        self.sigma_button.setToolTip(tr("Both relative limits three standard deviations from the mean"))
        self.sigma_button.clicked.connect(self.three_sigma)
        for button in (self.copy_button, self.paste_button, self.sigma_button):
            buttons.addWidget(button)
        buttons.addStretch(1)
        layout.addLayout(buttons)
        self.reason = QLabel()
        self.reason.setWordWrap(True)
        self.reason.setStyleSheet(f"color: {theme_color('error')};")
        layout.addWidget(self.reason)
        self.setMinimumWidth(760)
        self._edited()

    def _fill(self) -> None:
        raise NotImplementedError

    def _add_row(self, owner: tuple[str, str], parameter: tuple[str, str], quantity: Quantity, power: float,
                 mean: float, found: Distribution | None, where: str) -> None:
        """A row: the property (key, name), the parameter (key, name), its quantity, the power of a compound unit, its
        mean (read only: ``where`` says where it is given) and its distribution."""

        from ogr_coreblock.ui.editors.distribution import distribution_name

        found = found or Distribution()
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.rows.append((owner[0], parameter[0], quantity, power, mean))
        for column, text in ((PROPERTY, owner[1]), (PARAMETER, parameter[1])):
            item = QTableWidgetItem(text)
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            self.table.setItem(row, column, item)
        combo = QComboBox()
        for name, kind in KINDS.items():
            combo.addItem(distribution_name(kind), name)
        combo.currentIndexChanged.connect(self._edited)
        self.table.setCellWidget(row, KIND, combo)
        combo.setCurrentIndex(max(combo.findData(found.kind), 0))
        mean_item = QTableWidgetItem(self._shown(mean, row))
        mean_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
        mean_item.setToolTip(where)
        self.table.setItem(row, MEAN, mean_item)
        for column, value in ((STD, found.std), (MINIMUM, found.relative_minimum), (MAXIMUM, found.relative_maximum)):
            self.table.setItem(row, column, QTableWidgetItem(self._shown(value, row)))

    def _by_property(self) -> dict[str, dict]:
        """The distributions of the rows, by property and parameter, as the file writes them (none: left out)."""

        found: dict[str, dict] = {}
        for row, (prop, key, _q, _p, _m) in enumerate(self.rows):
            distribution = self.distribution(row)
            if distribution.kind != "none":
                found.setdefault(prop, {})[key] = write_distribution(distribution)
        return found

    # ---- numbers in the units of the user
    def _shown(self, value: float, row: int) -> str:
        _prop, _key, quantity, power, _mean = self.rows[row]
        return f"{self.units.shown(value, quantity, power):.10g}"

    def _internal(self, row: int, column: int) -> float:
        _prop, _key, quantity, power, _mean = self.rows[row]
        item = self.table.item(row, column)
        return self.units.internal(float((item.text() if item else "").strip().replace(",", ".")), quantity, power)

    def distribution(self, row: int) -> Distribution:
        """The distribution of the row (``ValueError`` if a number is not one)."""

        kind = self.table.cellWidget(row, KIND).currentData()
        return Distribution(kind, *(self._internal(row, c) for c in (STD, MINIMUM, MAXIMUM)))

    # ---- commands (RF-5)
    def _chosen(self) -> list[int]:
        return sorted({index.row() for index in self.table.selectedIndexes()}) or list(range(self.table.rowCount()))

    def text_of_rows(self) -> str:
        lines = []
        for row in self._chosen():
            cells = [self.table.item(row, PROPERTY).text(), self.table.item(row, PARAMETER).text(),
                     self.table.cellWidget(row, KIND).currentData()]
            cells += [self.table.item(row, c).text() for c in (MEAN, STD, MINIMUM, MAXIMUM)]
            lines.append("\t".join(cells))
        return "\n".join(lines)

    def copy(self) -> None:
        QGuiApplication.clipboard().setText(self.text_of_rows())

    def paste(self) -> None:
        self.take_text(QGuiApplication.clipboard().text())

    def take_text(self, text: str) -> None:
        """Lines as :meth:`copy` writes them (or only the distribution and its three numbers), over the rows chosen
        from the first; a line without a known distribution is skipped."""

        start = self._chosen()[0] if self.table.selectedIndexes() else 0
        row = start
        self._filling = True
        for line in text.splitlines():
            fields = [f.strip() for f in (_SPLIT.split(line) if _SPLIT.search(line) else line.split())]
            kind = next((i for i, f in enumerate(fields) if f in KINDS), None)
            if kind is None or row >= self.table.rowCount():
                continue
            numbers = fields[kind + 1:]
            if len(numbers) == 4:  # with the mean, which is not pasted
                numbers = numbers[1:]
            combo = self.table.cellWidget(row, KIND)
            combo.setCurrentIndex(combo.findData(fields[kind]))
            for column, text_value in zip((STD, MINIMUM, MAXIMUM), numbers[:3]):
                self.table.item(row, column).setText(text_value)
            row += 1
        self._filling = False
        self._edited()

    def three_sigma(self) -> None:
        """RF-5: both relative limits three standard deviations of the rows chosen (OGR-CoreBlock 010)."""

        from ogr_coreblock.statistics import three_sigma

        self._filling = True
        for row in self._chosen():
            try:
                found = self.distribution(row)
            except ValueError:
                continue
            if found.kind == "none":
                continue
            result = three_sigma(found.core_kind, found.params(self.rows[row][4]))
            params = result.params[0] if hasattr(result, "params") else result[0][0]
            for column, value in ((MINIMUM, params[2]), (MAXIMUM, params[3])):
                self.table.item(row, column).setText(self._shown(float(value), row))
        self._filling = False
        self._edited()

    # ---- state
    def _edited(self, *_args) -> None:
        if self._filling:
            return
        self.reason.setText(self.invalid_reason())
        self.changed.emit()

    def invalid_reason(self) -> str:
        for row in range(self.table.rowCount()):
            label = f"{self.table.item(row, PROPERTY).text()} · {self.table.item(row, PARAMETER).text()}"
            try:
                found = self.distribution(row)
            except ValueError:
                return tr("{field}: write numbers in the deviation and the limits").format(field=label)
            if min(found.std, found.relative_minimum, found.relative_maximum) < 0.0:
                return tr("{field}: {reason}").format(field=label, reason=tr("a relative limit cannot be negative"))
            reason = problem(found, self.rows[row][4])
            if reason is not None:
                return tr("{field}: {reason}").format(field=label, reason=reason.render(tr))
        return ""

    def set_units(self, units: Units) -> None:
        values = [[self._internal(r, c) for c in (MEAN, STD, MINIMUM, MAXIMUM)] for r in range(self.table.rowCount())]
        self.units = units
        self._filling = True
        for row, numbers in enumerate(values):
            for column, value in zip((MEAN, STD, MINIMUM, MAXIMUM), numbers):
                self.table.item(row, column).setText(self._shown(value, row))
        self._filling = False


class JointStatisticsEditor(StatisticsTable):
    """``joints`` as ``joints_get`` gives them, ``units`` of the project."""

    def __init__(self, joints: dict, units: Units, parent=None) -> None:
        self.joints = JOINTS.read(joints, "joints")
        note = tr("The variables of the joint properties. The mean is the value of each parameter, "
                  "given in «Joints > Properties…»; the minimum and the maximum are relative to it.")
        names = ", ".join(f"«{p.name}»" for p in self.joints.properties if p.random == STRENGTH)
        if names:  # review R02-19, RF-6
            note += "\n" + tr("The shear strength of {names} is random, not its parameters: it is changed in "
                              "«Joints > Properties…», «Random Variables».").format(names=names)
        super().__init__(units, note, tr("Joint property"), "joint_statistics_table", parent)

    def _fill(self) -> None:
        from ogr_coreblock.ui.editors.joint_properties import parameter_name

        for prop in self.joints.properties:
            info = MODELS[MODEL_KEYS[prop.model]]
            values = prop.values()
            items = [(p, float(values[slot])) for slot, p in enumerate(info.parameters)] + [(WAVINESS, prop.waviness)]
            if prop.random == STRENGTH:  # review R02-19, RF-2: its parameters are not sampled
                items = items[-1:]
            for parameter, mean in items:
                key = WAVINESS_KEY if parameter is WAVINESS else parameter.key
                quantity, compound = quantity_of(parameter.unit)
                power = 1.0 - float(values[1]) if compound else 1.0
                self._add_row((prop.key, prop.name),
                              (key, parameter_name("waviness_angle" if key == WAVINESS_KEY else key)), quantity, power,
                              mean, of(prop.distributions, key), tr("Give it in «Joints > Properties…»"))

    def values(self) -> dict:
        """The properties with their distributions, as ``joint_properties_set`` takes them."""

        by_property = self._by_property()
        out = []
        for prop in self.joints.properties:
            written = JOINTS.write_property(prop)
            # the distributions of the parameters of the other models are kept (the editor shows those in use)
            kept = {k: v for k, v in written["statistics"]["distributions"].items()
                    if not any(r[0] == prop.key and r[1] == k for r in self.rows)}
            written["statistics"] = {**written["statistics"], "distributions": {**kept, **by_property.get(prop.key, {})}}
            out.append(written)
        return {"properties": out, "replacements": {}}
