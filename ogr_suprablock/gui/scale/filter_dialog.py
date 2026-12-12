# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«Analysis > Failure Mode Filter…» (spec 015, RF-1, RF-6; plan, «La ventana»).

The box «Apply failure mode filter», «Select All» and the options in two groups, as the dialog of the program of
reference: the joints (sliding on joints 1 and 2, on joint 1 only, on joint 2 only, and the three of the basal joint,
grey unless the wedges have one) and the blocks (infinitely stable, upslope, losing contact). The options are grey,
saying why, while the box is not ticked. A note says what an excluded block changes (B11) and that the toppling has no
filter (RF-6). It is put in the ``EditorDialog`` of OGR-CoreBlock 016 (Apply, OK and Cancel) and applied as one step by
the API (``mode_filter_set``).
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QGroupBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from ogr_suprablock.core.modes.model import BASAL_OPTIONS, BLOCK_OPTIONS, JOINT_OPTIONS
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
    """The mode filter: ``found`` is what ``mode_filter_get`` gives (written, with ``basal_shape``)."""

    changed = Signal()

    def __init__(self, found: dict, parent=None) -> None:
        super().__init__(parent)
        self.found = found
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
        layout.addWidget(_note(tr("A block that does not pass the filter is invalid: it counts among the blocks "
                                  "generated but not among the valid ones, so the critical block, the probability of "
                                  "failure, the charts and the exports change. A planar block slides on its plane, "
                                  "joint 1. The filter acts on the wedge and the planar failure only: the toppling "
                                  "has no failure mode filter.")))
        layout.addStretch(1)
        self._update()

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

    def values(self) -> dict:
        return {"applied": self.applied.isChecked(), **{key: box.isChecked() for key, box in self.options.items()}}

    def invalid_reason(self) -> str:
        return ""

    def set_units(self, units) -> None:  # nothing here has a unit
        pass
