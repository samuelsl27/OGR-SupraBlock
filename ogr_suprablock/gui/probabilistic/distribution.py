# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The button of the distribution of a datum (spec 012, RF-2; plan, «La ventana»).

Beside each datum that takes a distribution, only in a probabilistic analysis: it says the distribution the datum has
(«—», «Normal, σ = 3») and opens the editor of OGR-CoreBlock 016 (``DistributionDialog``, not modal), with the value of
the datum as its mean, fixed; what that dialog applies stays in the button until its own dialog is applied. The
conversion between the editor's ``DistributionValue`` and the model's ``Distribution`` is here (the core does not import
the layer of the interface of OGR-CoreBlock).
"""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QToolButton

from ogr_coreblock.statistics import Distribution as Kind
from ogr_coreblock.ui.editors.model import DistributionValue, Units
from ogr_coreblock.units import Quantity
from ogr_ui.i18n import tr
from ogr_suprablock.core.probabilistic.distribution import KINDS, Distribution


def to_value(distribution: Distribution | None, mean: float) -> DistributionValue:
    """The editor's value of a distribution of the model with ``mean``."""

    if distribution is None:
        return DistributionValue(Kind.NONE, float(mean))
    return DistributionValue(Kind(KINDS[distribution.kind]), float(mean), float(distribution.std),
                             float(distribution.relative_minimum), float(distribution.relative_maximum))


def of_value(value: DistributionValue) -> Distribution | None:
    """The distribution of the model of an editor's value; None for «no distribution»."""

    kind = Kind(int(value.kind))
    if kind == Kind.NONE:
        return None
    key = next(k for k, v in KINDS.items() if v == kind)
    return Distribution(key, float(value.std), float(value.relative_minimum), float(value.relative_maximum))


def summary_text(distribution: Distribution | None, units: Units, quantity: Quantity, power: float = 1.0) -> str:
    """«—» or the kind and its deviation, in the unit of the user («Normal, σ = 3»)."""

    from ogr_coreblock.statistics import DISTRIBUTIONS
    from ogr_coreblock.ui.editors.distribution import distribution_name

    if distribution is None or distribution.kind == "none":
        return "—"
    kind = Kind(KINDS[distribution.kind])
    text = distribution_name(kind)
    if DISTRIBUTIONS[kind].uses_std:
        std = units.shown(distribution.std, quantity, power)
        text = tr("{distribution}, σ = {deviation}").format(distribution=text, deviation=f"{std:.4g}")
    return text


class DistributionButton(QToolButton):
    """The distribution of one datum: ``key`` (``face.dip``), its ``quantity`` and the function that gives its value
    now (internal units, the mean). ``changed`` when a distribution is applied in its dialog."""

    changed = Signal()

    def __init__(self, key: str, quantity: Quantity, mean: Callable[[], float], units: Units,
                 distribution: Distribution | None = None, label: Callable[[], str] = lambda: "", parent=None) -> None:
        super().__init__(parent)
        self.key = key
        self.quantity = quantity
        self._mean = mean
        self._label = label
        self.units = units
        self.distribution = distribution
        self.dialog = None
        self.setObjectName(f"distribution:{key}")
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.clicked.connect(self.open_dialog)
        self.retranslate()

    def retranslate(self) -> None:
        self.setText(summary_text(self.distribution, self.units, self.quantity))
        self.setToolTip(tr("Statistical distribution"))

    def set_distribution(self, distribution: Distribution | None) -> None:
        self.distribution = distribution
        self.retranslate()

    def set_units(self, units: Units) -> None:
        self.units = units
        self.retranslate()

    def open_dialog(self):
        """The editor of OGR-CoreBlock 016 with the value of the datum as its fixed mean (not modal)."""

        from ogr_coreblock.ui.editors import DistributionDialog

        from ogr_suprablock.gui.dialog_place import open_placed

        dialog = DistributionDialog(to_value(self.distribution, self._mean()), self, quantity=self.quantity,
                                    units=self.units, label=self._label(), mean_fixed=True)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(self._applied)
        self.dialog = dialog
        open_placed(dialog)
        return dialog

    def _applied(self, value: DistributionValue) -> None:
        self.set_distribution(of_value(value))
        self.changed.emit()


class _Mirror:
    """The button follows its box: grey with the same reason when the box is (B6)."""

    def __init__(self, box, button) -> None:
        from PySide6.QtCore import QEvent, QObject

        class Filter(QObject):
            def eventFilter(self, watched, event):  # noqa: N802 (Qt API)
                if event.type() in (QEvent.Type.EnabledChange, QEvent.Type.ToolTipChange):
                    button.setEnabled(watched.isEnabled())
                    reason = watched.property("disabled_reason") or ""
                    button.setToolTip(reason if not watched.isEnabled() and reason else tr("Statistical distribution"))
                return False

        self.filter = Filter(button)
        box.installEventFilter(self.filter)
        button.setEnabled(box.isEnabled())


def beside(box, key: str, quantity: Quantity, units: Units, distribution: Distribution | None,
           label: Callable[[], str] = lambda: ""):
    """A row with ``box`` and the button of its distribution, which takes the value of the box as its mean and follows
    its state; (the row, the button)."""

    from PySide6.QtWidgets import QHBoxLayout, QWidget

    button = DistributionButton(key, quantity, box.internal_value, units, distribution, label)
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.addWidget(box, 1)
    layout.addWidget(button)
    button.mirror = _Mirror(box, button)
    return row, button


def written(buttons: dict) -> dict:
    """The distributions of ``buttons`` (key → button) as the operations take them: each as the file writes it, or
    None to take it away."""

    from ogr_suprablock.core.probabilistic.distribution import write_optional

    return {key: write_optional(button.distribution) for key, button in buttons.items()}
