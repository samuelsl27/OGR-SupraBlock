# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«Analysis > Persistence Analysis…» and «Analysis > Bench Design…» (spec 013, RF-1 to RF-9, RF-17; plan, «La
ventana»; decision 16).

One editor with two tabs, as the dialog of the program of reference: «Persistence» (the persistence analysis: the
definition of the length of a joint, the spacing, and the length of joint 1 and of joint 2 with the button of their
distribution) and «Bench Design» (a fixed bench width or a fixed inter-ramp angle, the backbreak cells, the bench face
angles, the design threshold and the two data of the spill width). Each order opens its tab. It is put in the
``EditorDialog`` of OGR-CoreBlock 016 (Apply, OK and Cancel; grey with the reason while a value is wrong) and applied as
one step by the API (``bench_set``). With a tension crack or a basal joint both boxes are grey with the reason (RF-6).
"""

from __future__ import annotations

import math

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QLabel,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ogr_coreblock.ui.editors.fields import ValueBox
from ogr_coreblock.units import Quantity
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from ogr_suprablock.core.bench.model import LENGTHS, MOST_CELLS, OPTIONS, SPACINGS
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.gui.water_dialogs import _enable, text_of

#: the English names of the choices (texts of the interface), by their values
LENGTH_NAMES = {"persistence": "Persistence", "trace_length": "Trace length"}
SPACING_NAMES = {"large": "Large (lower bound of the probability of failure)",
                 "small": "Small, ubiquitous joints (upper bound)"}
OPTION_NAMES = {"bench_width": "Fixed bench width", "inter_ramp": "Fixed inter-ramp angle"}
TABS = ("persistence", "design")


def _combo(values, names, current: str) -> QComboBox:
    combo = QComboBox()
    for value in values:
        combo.addItem(tr(names[value]), value)  # translated text, value in itemData
    combo.setCurrentIndex(list(values).index(current))
    return combo


def _note(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setStyleSheet(f"color: {theme_color('muted')};")
    return label


class BenchEditor(QWidget):
    """The persistence and the bench design: ``bench`` is what ``bench_get`` gives (written, internal units, with
    ``blocked`` and ``probabilistic``), ``units`` the project's :class:`Units` and ``tab`` the one opened first."""

    changed = Signal()

    def __init__(self, bench: dict, units, tab: str = "persistence", parent=None) -> None:
        super().__init__(parent)
        self.units = units
        self.bench = bench
        self.boxes: dict[str, ValueBox] = {}
        self.labels: dict[str, str] = {}
        self.distributions: dict = {}
        self.tabs = QTabWidget()
        self.tabs.setObjectName("bench_tabs")
        self.tabs.addTab(self._persistence(bench["persistence"]), tr("Persistence"))
        self.tabs.addTab(self._design(bench["design"]), tr("Bench Design"))
        self.tabs.setCurrentIndex(TABS.index(tab) if tab in TABS else 0)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.tabs)
        self._update()

    # -------------------------------------------------------- building

    def _box(self, key: str, label: str, quantity: Quantity, value: float, minimum: float = -math.inf,
             maximum: float = math.inf, include_minimum: bool = False, include_maximum: bool = True) -> ValueBox:
        box = ValueBox(quantity=quantity, units=self.units, minimum=minimum, maximum=maximum,
                       include_minimum=include_minimum, include_maximum=include_maximum)
        box.set_internal(float(value))
        box.setObjectName(key)
        box.valueChanged.connect(self._changed)
        box.reason_changed.connect(self._changed)
        self.boxes[key] = box
        self.labels[key] = label
        return box

    def _persistence(self, data: dict) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        self.persistence = QCheckBox(tr("Persistence analysis"))
        self.persistence.setObjectName("persistence.active")
        self.persistence.setChecked(bool(data["active"]))
        self.persistence.toggled.connect(self._changed)
        form.addRow(self.persistence)
        self.length = _combo(LENGTHS, LENGTH_NAMES, data["length"])
        self.length.setObjectName("persistence.length")
        self.length.currentIndexChanged.connect(self._changed)
        form.addRow(tr("Joint length"), self.length)
        self.spacing = _combo(SPACINGS, SPACING_NAMES, data["spacing"])
        self.spacing.setObjectName("persistence.spacing")
        self.spacing.currentIndexChanged.connect(self._changed)
        form.addRow(tr("Joint spacing"), self.spacing)
        self.joints: dict[str, QCheckBox] = {}
        from ogr_suprablock.core.probabilistic.distribution import read_optional
        from ogr_suprablock.gui.probabilistic.distribution import beside

        for key, name in (("joint_1", tr("Joint 1")), ("joint_2", tr("Joint 2"))):
            joint = data[key]
            tick = QCheckBox(tr("{joint}: finite length (mean)").format(joint=name))
            tick.setObjectName(f"persistence.{key}.active")
            tick.setChecked(bool(joint["active"]))
            tick.toggled.connect(self._changed)
            self.joints[key] = tick
            box = self._box(f"persistence.{key}.mean", name, Quantity.LENGTH, joint["mean"], 0.0)
            row, button = beside(box, f"persistence.{key}", Quantity.LENGTH, self.units,
                                 read_optional(joint["distribution"], key), lambda name=name: name)
            button.changed.connect(self._changed)
            self.distributions[key] = button
            form.addRow(tick, row)
        # review R01-11, RF-2: what the persistence measures in the planar failure, and how small spacing reduces it
        form.addRow(_note(tr("A joint not ticked is infinite. Large spacing: one trace of each joint on the face, "
                             "the point where they meet anywhere between the toe and the crest; a block longer than "
                             "the joint is not formed. Small spacing: the block is reduced until it fits. Joint 1 and "
                             "joint 2 are those of each pair. In the planar failure only joint 1, the sliding plane, "
                             "counts: with the slope length given, by the largest dimension of the plane, and small "
                             "spacing reduces its section by the ratio of the persistence to it, its length along the "
                             "crest staying; per metre or by trace length, by its length in section. The toppling "
                             "takes no persistence. Only in a probabilistic analysis.")))
        return page

    def _design(self, data: dict) -> QWidget:
        page = QWidget()
        form = QFormLayout(page)
        self.design = QCheckBox(tr("Bench design"))
        self.design.setObjectName("design.active")
        self.design.setChecked(bool(data["active"]))
        self.design.toggled.connect(self._changed)
        form.addRow(self.design)
        self.option = _combo(OPTIONS, OPTION_NAMES, data["option"])
        self.option.setObjectName("design.option")
        self.option.currentIndexChanged.connect(self._changed)
        form.addRow(tr("Bench"), self.option)
        form.addRow(tr("Bench width"), self._box("design.bench_width", tr("Bench width"), Quantity.LENGTH,
                                                 data["bench_width"], 0.0))
        form.addRow(tr("Inter-ramp angle"), self._box("design.inter_ramp", tr("Inter-ramp angle"), Quantity.ANGLE,
                                                      data["inter_ramp"], 0.0, 90.0, include_maximum=False))
        self.cells = QSpinBox()
        self.cells.setObjectName("design.cells")
        self.cells.setRange(1, MOST_CELLS)
        self.cells.setValue(int(data["cells"]))
        self.cells.valueChanged.connect(self._changed)
        form.addRow(tr("Number of backbreak cells"), self.cells)
        for key, name in (("minimum", tr("Minimum bench face angle")), ("maximum", tr("Maximum bench face angle")),
                          ("interval", tr("Interval of the bench face angle"))):
            form.addRow(name, self._box(f"design.{key}", name, Quantity.ANGLE, data[key], 0.0, 90.0))
        form.addRow(tr("Design threshold (%)"), self._box("design.threshold", tr("Design threshold (%)"),
                                                          Quantity.DIMENSIONLESS, data["threshold"], 0.0, 100.0))
        form.addRow(tr("Swelling factor"), self._box("design.swelling", tr("Swelling factor"), Quantity.DIMENSIONLESS,
                                                     data["swelling"], 1.0, include_minimum=True))
        form.addRow(tr("Angle of repose of the failed rock"), self._box(
            "design.repose", tr("Angle of repose of the failed rock"), Quantity.ANGLE, data["repose"], 0.0, 90.0,
            include_maximum=False))
        form.addRow(_note(tr("Each bench face angle is computed with the same samples, its dip fixed: the distribution "
                             "of the dip of the slope face and that of the bench width are kept and not sampled. The "
                             "first analysis takes the persistence of the other tab only when «Persistence analysis» "
                             "is ticked; without it the joints are infinite, as in the probabilistic analysis of each "
                             "angle. A second analysis, with large spacing and infinite joints, gives the probability "
                             "of sliding of each cell. The spill width is that of Gibson et al. (2006).")))
        return page

    # -------------------------------------------------------- state

    def _changed(self, *_args) -> None:
        self._update()
        self.changed.emit()

    def _update(self) -> None:
        """Grey what does not act, saying why (B6): everything with a crack or a basal joint (RF-6); the length, the
        spacing and the joints while the persistence is not ticked, also with the bench design (R01-37, RF-2: it takes
        infinite joints then); the width or the angle of the option not chosen."""

        blocked = self.bench.get("blocked") or ""
        for box in (self.persistence, self.design):
            if blocked and not box.isChecked():
                _enable(box, False, blocked)
            else:
                _enable(box, True, "")
        acting = self.persistence.isChecked()
        off = tr("Tick «Persistence analysis» first: without it the joints are infinite, also in the bench design")
        for widget in (self.length, self.spacing, *self.joints.values()):
            _enable(widget, acting, off)
        for key, tick in self.joints.items():
            _enable(self.boxes[f"persistence.{key}.mean"], acting and tick.isChecked(),
                    off if not acting else tr("Tick the joint: without it the joint is infinite"))
        designing = self.design.isChecked()
        design_off = tr("Tick «Bench design» first")
        for key in ("design.bench_width", "design.inter_ramp", "design.minimum", "design.maximum", "design.interval",
                    "design.threshold", "design.swelling", "design.repose"):
            _enable(self.boxes[key], designing, design_off)
        for widget in (self.option, self.cells):
            _enable(widget, designing, design_off)
        if designing:
            fixed = self.option.currentData()
            _enable(self.boxes["design.bench_width"], fixed == "bench_width",
                    tr("The bench width comes from the inter-ramp angle"))
            _enable(self.boxes["design.inter_ramp"], fixed == "inter_ramp",
                    tr("The inter-ramp angle comes from the bench width"))

    def values(self) -> dict:
        from ogr_suprablock.core.probabilistic.distribution import write_optional

        joints = {key: {"active": self.joints[key].isChecked(),
                        "mean": self.boxes[f"persistence.{key}.mean"].internal_value(),
                        "distribution": write_optional(self.distributions[key].distribution)}
                  for key in ("joint_1", "joint_2")}
        persistence = {"active": self.persistence.isChecked(), "length": self.length.currentData(),
                       "spacing": self.spacing.currentData(), **joints}
        design = {"active": self.design.isChecked(), "option": self.option.currentData(), "cells": self.cells.value(),
                  **{key: self.boxes[f"design.{key}"].internal_value()
                     for key in ("bench_width", "inter_ramp", "minimum", "maximum", "interval", "threshold", "swelling",
                                 "repose")}}
        return {"persistence": persistence, "design": design}

    def invalid_reason(self) -> str:
        for key, box in self.boxes.items():
            if not box.isEnabled():
                continue
            reason = box.invalid_reason()
            if reason:
                return tr("{field}: {reason}").format(field=self.labels[key], reason=reason)
        from ogr_suprablock.core.bench.section import BENCH

        values = self.values()
        written = {"persistence": {**values["persistence"], "position": self.bench["persistence"]["position"]},
                   "design": values["design"]}
        try:
            BENCH.read(written, "bench")
        except ProjectError as error:
            return text_of(error.said)
        return ""

    def set_units(self, units) -> None:
        self.units = units
        for box in self.boxes.values():
            box.set_units(units)
        for button in self.distributions.values():
            button.set_units(units)

