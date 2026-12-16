# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«Analysis > Failure Mode Filter…» (spec 015, RF-1, RF-6; plan, «La ventana»).

The box «Apply failure mode filter», «Select All» and the options in two groups, as the dialog of the program of
reference: the joints (sliding on joints 1 and 2, on joint 1 only, on joint 2 only, and the three of the basal joint,
grey unless the wedges have one) and the blocks (infinitely stable, upslope, losing contact). The options are grey,
saying why, while the box is not ticked. A note says what an excluded block changes (B11) and that the toppling has no
filter (RF-6). It is put in the ``EditorDialog`` of OGR-CoreBlock 016 (Apply, OK and Cancel) and applied as one step by
the API (``mode_filter_set``).

Review R01-12: a third group, «Minimum block size», with the minimum volume and the minimum weight, each a box and its
value in the units of the project (as the dialog of the scaling); it acts whether the filter is applied or not, and its
note says that a block under it counts as a valid block that does not fail and that the toppling has no minimum.
"""

from __future__ import annotations

import math

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QCheckBox, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                               QWidget)

from ogr_coreblock.ui.editors.fields import ValueBox
from ogr_coreblock.units import Quantity
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from ogr_suprablock.core.modes.model import BASAL_OPTIONS, BLOCK_OPTIONS, JOINT_OPTIONS, SIZE_MEASURES
from ogr_suprablock.gui.water_dialogs import _enable

#: the text of each option in the dialog (texts of the interface)
OPTION_TEXTS = {"both": "Allow sliding on joints 1 and 2", "joint_1": "Allow sliding on joint 1 only",
                "joint_2": "Allow sliding on joint 2 only", "basal": "Allow sliding on the basal joint only",
                "joint_1_basal": "Allow sliding on joint 1 and the basal joint",
                "joint_2_basal": "Allow sliding on joint 2 and the basal joint",
                "stable": "Allow infinitely stable blocks", "upslope": "Allow blocks to slide upslope",
                "lose_contact": "Allow blocks to lose contact with the joints"}
#: what each option of the blocks means (B11: what excluding them changes), in its tip
OPTION_TIPS = {
    "stable": "A block that no force can move has an infinite factor of safety. Excluded, it is invalid: the valid "
              "blocks go down and the probability of sliding (failed / valid) goes up; the probability of failure "
              "(failed / generated) does not change.",
    "upslope": "A block that slides on one or two joints in a direction that rises (pushed by the water, a load or the "
               "earthquake).",
    "lose_contact": "A block that leaves every joint: it falls, or the upward forces lift it.",
}


def _note(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setStyleSheet(f"color: {theme_color('muted')};")
    return label


class ModeFilterEditor(QWidget):
    """The mode filter: ``found`` is what ``mode_filter_get`` gives (written, with ``basal_shape``); ``units`` the
    project's :class:`Units` (the minimum size, review R01-12)."""

    changed = Signal()
    #: the quantity of each minimum
    QUANTITIES = {"volume": Quantity.VOLUME, "weight": Quantity.WEIGHT}

    def __init__(self, found: dict, units=None, parent=None) -> None:
        super().__init__(parent)
        self.found = found
        if units is None:
            from ogr_suprablock.gui.slope_dialogs import units_of

            units = units_of(found.get("units", "metric_kpa"))
        self.units = units
        self.applied = QCheckBox(tr("Apply failure mode filter"))
        self.applied.setObjectName("applied")
        self.applied.setChecked(bool(found["applied"]))
        self.applied.toggled.connect(self._changed)
        self.select_all = QPushButton(tr("Select All"))
        self.select_all.setObjectName("select_all")
        self.select_all.clicked.connect(self._select_all)
        top = QHBoxLayout()
        top.addWidget(self.applied, 1)
        top.addWidget(self.select_all)
        self.options: dict[str, QCheckBox] = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(top)
        for title, keys in ((tr("Joints"), JOINT_OPTIONS), (tr("Blocks"), BLOCK_OPTIONS)):
            group = QGroupBox(title)
            inner = QVBoxLayout(group)
            for key in keys:
                box = QCheckBox(tr(OPTION_TEXTS[key]))
                box.setObjectName(key)
                box.setChecked(bool(found[key]))
                box.toggled.connect(self._changed)
                inner.addWidget(box)
                self.options[key] = box
            layout.addWidget(group)
        self._build_minimum(layout)
        layout.addWidget(_note(tr("A block that does not pass the filter is invalid: it counts among the blocks "
                                  "generated but not among the valid ones, so the critical block, the probability of "
                                  "failure, the charts and the exports change. A planar block slides on its plane, "
                                  "joint 1. The filter acts on the wedge and the planar failure only: the toppling "
                                  "has no failure mode filter.")))
        layout.addStretch(1)
        self._update()

    def _build_minimum(self, layout) -> None:
        """Review R01-12, RF-1, RF-2: the minimum volume and weight, a box and its value each."""

        self.minimum_group = QGroupBox(tr("Minimum block size"))
        grid = QGridLayout(self.minimum_group)
        self.minimum_ticks: dict[str, QCheckBox] = {}
        self.minimum_boxes: dict[str, ValueBox] = {}
        minimum = self.found["minimum"]
        for row, measure in enumerate(SIZE_MEASURES):
            tick = QCheckBox()
            tick.setObjectName(f"minimum.{measure}")
            tick.setChecked(bool(minimum[measure]["active"]))
            tick.toggled.connect(self._changed)
            box = ValueBox(quantity=self.QUANTITIES[measure], units=self.units, minimum=0.0, maximum=math.inf,
                           include_minimum=False)
            box.setObjectName(f"minimum_value.{measure}")
            box.set_internal(float(minimum[measure]["value"]))
            box.valueChanged.connect(self._changed)
            box.reason_changed.connect(self._changed)
            grid.addWidget(tick, row, 0)
            grid.addWidget(box, row, 1)
            self.minimum_ticks[measure], self.minimum_boxes[measure] = tick, box
        grid.addWidget(_note(tr("A wedge or a planar block smaller than a minimum ticked is left out of the results: it "
                                "counts as a valid block that does not fail. It acts whether the filter is applied or "
                                "not; the toppling has no minimum size.")), len(SIZE_MEASURES), 0, 1, 2)
        layout.addWidget(self.minimum_group)
        self._minimum_texts()

    def _minimum_texts(self) -> None:
        names = {"volume": tr("Minimum volume"), "weight": tr("Minimum weight")}
        for measure, tick in self.minimum_ticks.items():
            symbol = self.units.symbol(self.QUANTITIES[measure])
            tick.setText(f"{names[measure]} ({symbol})" if symbol else names[measure])

    def _changed(self, *_args) -> None:
        self._update()
        self.changed.emit()

    def _select_all(self) -> None:
        for box in self.options.values():
            box.setChecked(True)

    def _update(self) -> None:
        """Grey what does not act, saying why (B6): every option while the box is not ticked, the three of the basal
        joint without it."""

        on = self.applied.isChecked()
        off = tr("Tick «Apply failure mode filter» first")
        basal = tr("Only with the wedge shape «basal joint»")
        for key, box in self.options.items():
            if not on:
                _enable(box, False, off)
            elif key in BASAL_OPTIONS and not self.found.get("basal_shape"):
                _enable(box, False, basal)
            else:
                _enable(box, True, "")
                box.setToolTip(tr(OPTION_TIPS[key]) if key in OPTION_TIPS else "")
        _enable(self.select_all, on, off)
        for measure, tick in self.minimum_ticks.items():
            _enable(self.minimum_boxes[measure], tick.isChecked(), tr("Tick the minimum to set its value"))

    def values(self) -> dict:
        minimum = {}
        for measure, tick in self.minimum_ticks.items():
            value = self.minimum_boxes[measure].internal_value()
            if not (math.isfinite(value) and value > 0.0):  # not ticked and not valid: the one kept stays
                value = float(self.found["minimum"][measure]["value"])
            minimum[measure] = {"active": tick.isChecked(), "value": value}
        return {"applied": self.applied.isChecked(), **{key: box.isChecked() for key, box in self.options.items()},
                "minimum": minimum}

    def invalid_reason(self) -> str:
        names = {"volume": tr("Minimum volume"), "weight": tr("Minimum weight")}
        for measure, tick in self.minimum_ticks.items():
            reason = self.minimum_boxes[measure].invalid_reason() if tick.isChecked() else ""
            if reason:
                return tr("{field}: {reason}").format(field=names[measure], reason=reason)
        return ""

    def set_units(self, units) -> None:  # review R01-12: the minimum size is shown in them
        values = {m: box.internal_value() for m, box in self.minimum_boxes.items()}
        self.units = units
        for measure, box in self.minimum_boxes.items():
            box.set_units(units)
            if math.isfinite(values[measure]):
                box.set_internal(values[measure])
        self._minimum_texts()
