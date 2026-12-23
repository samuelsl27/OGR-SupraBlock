# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«Random Variables» of a joint property (review R02-19, RF-1, RF-2): its page in the common editor of OGR-CoreBlock
016a (``add_page``), only in a probabilistic analysis.

It chooses what is random, the parameters of the strength model, each with its distribution, or the shear strength,
with its distribution and coefficient of variation. It keeps ``{"strength": {"random", "distribution", "cv"}}`` in the
``extra`` of the property, as ``gui.water_dialogs.JointWaterPage`` keeps its water. The data the choice does not use
are grey and say why (B6).
"""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QFormLayout, QLabel, QVBoxLayout, QWidget

from ogr_coreblock.ui.editors.fields import ValueBox
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from ogr_suprablock.core.joints.model import (
    DEFAULT_STRENGTH_CV,
    PARAMETERS,
    STRENGTH,
    STRENGTH_CV,
    STRENGTH_DISTRIBUTIONS,
)
from ogr_suprablock.core.probabilistic.distribution import KINDS
from ogr_suprablock.gui.water_dialogs import _enable

DEFAULTS = {"random": PARAMETERS, "distribution": STRENGTH_DISTRIBUTIONS[0], "cv": DEFAULT_STRENGTH_CV}


def strength_of(item) -> dict:
    """What is random of a property of the common editor: what its ``extra`` keeps, else the defaults."""

    return {**DEFAULTS, **dict(item.extra.get("strength") or {})}


class JointStrengthPage(QWidget):
    changed = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        from ogr_coreblock.ui.editors.distribution import distribution_name

        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.random = QComboBox()
        self.random.setObjectName("strength.random")
        self.random.addItem(tr("Parameters of the strength model"), PARAMETERS)
        self.random.addItem(tr("The shear strength"), STRENGTH)
        form.addRow(tr("Random variables:"), self.random)
        self.distribution = QComboBox()
        self.distribution.setObjectName("strength.distribution")
        for name in STRENGTH_DISTRIBUTIONS:
            self.distribution.addItem(distribution_name(KINDS[name]), name)
        form.addRow(tr("Distribution of the shear strength:"), self.distribution)
        self.cv = ValueBox(minimum=STRENGTH_CV.low, maximum=STRENGTH_CV.high, include_minimum=STRENGTH_CV.include_low,
                           include_maximum=STRENGTH_CV.include_high)
        self.cv.setObjectName("strength.cv")
        self.cv.set_internal(DEFAULT_STRENGTH_CV)
        form.addRow(tr("Coefficient of variation:"), self.cv)
        note = QLabel(tr("With «The shear strength», each sample multiplies the strength of the model, with its mean "
                         "parameters, by one random factor of mean 1. The waviness keeps its own distribution and the "
                         "tensile strength does not change. Typical coefficients of variation: 0.15 to 0.35 (Miller, "
                         "Girard and McHugh, 2000)."))
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {theme_color('muted')};")
        layout.addWidget(note)
        layout.addStretch(1)
        self._loading = False
        self.random.currentIndexChanged.connect(self._changed)
        self.distribution.currentIndexChanged.connect(self._changed)
        self.cv.valueChanged.connect(self._changed)
        self.cv.reason_changed.connect(self._changed)
        self._update()

    def title(self) -> str:
        return tr("Random Variables")

    def _changed(self, *_args) -> None:
        self._update()
        if not self._loading:
            self.changed.emit()

    def _on(self) -> bool:
        return self.random.currentData() == STRENGTH

    def _update(self) -> None:
        reason = tr("Only when the shear strength is random")
        _enable(self.distribution, self._on(), reason)
        _enable(self.cv, self._on(), reason)

    def load(self, prop) -> None:
        data = strength_of(prop)
        self._loading = True
        self.random.setCurrentIndex(self.random.findData(data["random"]))
        self.distribution.setCurrentIndex(self.distribution.findData(data["distribution"]))
        self.cv.set_internal(float(data["cv"]))
        self._loading = False
        self._update()

    def store(self, prop):
        data = {"random": self.random.currentData(), "distribution": self.distribution.currentData(),
                "cv": self.cv.internal_value()}
        return replace(prop, extra={**dict(prop.extra), "strength": data})

    def invalid_reason(self) -> str:
        reason = self.cv.invalid_reason() if self._on() else ""
        return tr("{field}: {reason}").format(field=tr("Coefficient of variation"), reason=reason) if reason else ""


__all__ = ["DEFAULTS", "JointStrengthPage", "strength_of"]
