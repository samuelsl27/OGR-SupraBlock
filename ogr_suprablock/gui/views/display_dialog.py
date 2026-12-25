# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The display options (spec 010, RF-23; decision 4): the decimals of each quantity, the colours, the 3D and 2D views
and the data tips, with «Defaults…» to keep them as the user's or to put back the factory ones. Apply or OK is one step
«Display options». Each option moves what it names (rule 7; ``test_views_display``)."""

from __future__ import annotations

import copy

from PySide6.QtCore import QTimer, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ogr_ui.i18n import tr

from ogr_suprablock.core.views.model import COLOURS, DECIMALS, default_display
from ogr_suprablock.gui.actions import FORCE_DIAGRAMS_TIP

#: the English names of the quantities (texts of the interface)
DECIMAL_NAMES = {"length": "Length", "coordinate": "Coordinates", "area": "Area", "volume": "Volume",
                 "force": "Force", "weight": "Weight", "force_per_length": "Force per length", "stress": "Stress",
                 "unit_weight": "Unit weight", "angle": "Angle", "safety_factor": "Factor of safety",
                 "scale": "Scale", "dimensionless": "Dimensionless", "chart": "Charts"}
COLOUR_NAMES = {"slope": "Slope", "plane": "Failure plane", "block": "Block", "phreatic_surface": "Phreatic surface",
                "ponded_water": "Ponded water", "loads": "Loads", "water_force": "Water force",
                "seismic_force": "Seismic force", "external_force": "External force", "shotcrete": "Shotcrete",
                "selection": "Row in view", "toppling_stable": "Toppling: stable",
                "toppling_toppling": "Toppling: toppling", "toppling_sliding": "Toppling: sliding",
                "toppling_flexural": "Toppling: flexural bending", "toppling_shearing": "Toppling: shearing",
                "stereo_face": "Stereonet: slope face", "stereo_upper_face": "Stereonet: upper face",
                "stereo_wedge": "Stereonet: wedge joints", "stereo_planar": "Stereonet: planar joints",
                "stereo_toppling": "Stereonet: toppling joints"}
OPTION_NAMES = {"slope_opacity": "Slope opacity", "edges": "Show edges", "wireframe": "Wireframe",
                "edge_width": "Width of the edges", "ponded_water": "Show ponded water",
                "phreatic_surface": "Show phreatic surface", "water_contours": "Show water contours",
                "toppling_slope": "Show the slope in the toppling view", "water_forces": "Water forces",
                "seismic_force": "Seismic force", "external_forces": "External forces (loads and bolts)",
                "driving_normal": "Weight, driving and normal forces", "force_scale": "Scale of the forces",
                "dimensions": "Dimensions", "fill_water": "Fill the water", "thrust_line": "Thrust line",
                "thrust_width": "Width of the thrust line"}
DATA_TIP_NAMES = {"none": "None", "min": "Minimum", "max": "Maximum"}


class SelectingSpinBox(QSpinBox):
    """A whole number that selects its text when it takes the focus (B8)."""

    def focusInEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().focusInEvent(event)
        QTimer.singleShot(0, self.selectAll)


class SelectingDoubleSpinBox(QDoubleSpinBox):
    """A number that selects its text when it takes the focus (B8)."""

    def focusInEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().focusInEvent(event)
        QTimer.singleShot(0, self.selectAll)


class ColourButton(QPushButton):
    colour_changed = Signal(str)

    def __init__(self, colour: str, parent=None) -> None:
        super().__init__(parent)
        self.colour = colour
        self.setFixedWidth(64)
        self.clicked.connect(self._choose)
        self._paint()

    def _paint(self) -> None:
        text = "#000000" if QColor(self.colour).lightness() > 128 else "#ffffff"
        self.setStyleSheet(f"QPushButton {{ background: {self.colour}; color: {text}; }}")
        self.setText(self.colour)

    def _choose(self) -> None:
        from ogr_suprablock.gui import questions

        chosen = questions.colour(self, self.colour)
        if chosen:
            self.set_colour(chosen)

    def set_colour(self, colour: str) -> None:
        self.colour = colour.lower()
        self._paint()
        self.colour_changed.emit(self.colour)


class DisplayEditor(QWidget):
    changed = Signal()
    make_default = Signal(dict)
    restore_factory = Signal()

    def __init__(self, display: dict, parent=None) -> None:
        super().__init__(parent)
        self.base = copy.deepcopy(display)
        self.tabs = QTabWidget()
        self.decimals: dict[str, QSpinBox] = {}
        page = QWidget()
        grid = QGridLayout(page)
        # the decimals of the charts come with the charts (spec 014): here they would move nothing (rule 7)
        for i, key in enumerate(k for k in DECIMALS if k != "chart"):
            box = SelectingSpinBox()
            box.setRange(0, 8)
            box.valueChanged.connect(lambda *_: self.changed.emit())
            self.decimals[key] = box
            grid.addWidget(QLabel(tr(DECIMAL_NAMES[key])), i % 7, 2 * (i // 7))
            grid.addWidget(box, i % 7, 2 * (i // 7) + 1)
        self.tabs.addTab(page, tr("Decimals"))
        self.colours: dict[str, ColourButton] = {}
        page = QWidget()
        grid = QGridLayout(page)
        for i, key in enumerate(COLOURS):
            button = ColourButton(display["colours"][key])
            button.colour_changed.connect(lambda *_: self.changed.emit())
            self.colours[key] = button
            grid.addWidget(QLabel(tr(COLOUR_NAMES[key])), i % 10, 2 * (i // 10))
            grid.addWidget(button, i % 10, 2 * (i // 10) + 1)
        self.tabs.addTab(page, tr("Colours"))
        self.options: dict[tuple[str, str], QWidget] = {}
        for group, title in (("view3d", tr("3D View")), ("view2d", tr("2D View"))):
            page = QWidget()
            form = QFormLayout(page)
            for name, value in display[group].items():
                if isinstance(value, bool):
                    widget = QCheckBox(tr(OPTION_NAMES[name]))
                    widget.toggled.connect(lambda *_: self.changed.emit())
                    form.addRow(widget)
                else:
                    widget = SelectingDoubleSpinBox()
                    if name == "slope_opacity":
                        widget.setRange(0.0, 100.0)
                        widget.setSuffix(" %")
                        widget.setDecimals(0)
                    elif name == "force_scale":
                        widget.setRange(0.1, 10.0)
                        widget.setDecimals(2)
                        widget.setSingleStep(0.1)
                    else:
                        widget.setRange(1.0, 10.0)
                        widget.setDecimals(1)
                        widget.setSuffix(" px")
                    widget.valueChanged.connect(lambda *_: self.changed.emit())
                    form.addRow(tr(OPTION_NAMES[name]), widget)
                self.options[(group, name)] = widget
            self.tabs.addTab(page, title)
        self.options[("view3d", "wireframe")].toggled.connect(self._gate_wireframe)
        page = QWidget()
        form = QFormLayout(page)
        self.data_tips = QComboBox()
        for key, name in DATA_TIP_NAMES.items():
            self.data_tips.addItem(tr(name), key)
        self.data_tips.currentIndexChanged.connect(lambda *_: self.changed.emit())
        form.addRow(tr("Data tips:"), self.data_tips)
        self.kinematic = QCheckBox(tr("Show the kinematic limits in the stereonet"))
        self.kinematic.toggled.connect(lambda *_: self.changed.emit())
        form.addRow(self.kinematic)
        # spec 012, RF-15: the probability of failure in the titles of the views
        self.percent = QCheckBox(tr("Show the probability of failure as a percentage"))
        self.percent.toggled.connect(lambda *_: self.changed.emit())
        form.addRow(self.percent)
        # R02-11, RF-3: the force diagram of each bolt on it (also «Results > Show Force Diagrams»)
        self.diagrams = QCheckBox(tr("Show the force diagram of each bolt"))
        self.diagrams.setToolTip(tr(FORCE_DIAGRAMS_TIP))
        self.diagrams.toggled.connect(lambda *_: self.changed.emit())
        form.addRow(self.diagrams)
        self.tabs.addTab(page, tr("General"))
        self.defaults = QToolButton()
        self.defaults.setText(tr("Defaults…"))
        self.defaults.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.defaults)
        self.make_default_action = menu.addAction(tr("Make current settings the default"))
        self.make_default_action.triggered.connect(lambda: self.make_default.emit(self.values()))
        self.restore_action = menu.addAction(tr("Restore original program defaults"))
        self.restore_action.triggered.connect(self._factory)
        self.defaults.setMenu(menu)
        row = QHBoxLayout()
        row.addWidget(self.defaults)
        row.addStretch(1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.tabs, 1)
        layout.addLayout(row)
        self.show_values(display)

    def show_values(self, display: dict) -> None:
        for key, box in self.decimals.items():
            box.blockSignals(True)
            box.setValue(int(display["decimals"][key]))
            box.blockSignals(False)
        for key, button in self.colours.items():
            button.colour = display["colours"][key]
            button._paint()
        for (group, name), widget in self.options.items():
            widget.blockSignals(True)
            value = display[group][name]
            if isinstance(widget, QCheckBox):
                widget.setChecked(bool(value))
            elif name == "slope_opacity":
                widget.setValue(float(value) * 100.0)
            else:
                widget.setValue(float(value))
            widget.blockSignals(False)
        self._gate_wireframe(self.options[("view3d", "wireframe")].isChecked())
        self.data_tips.setCurrentIndex(max(0, self.data_tips.findData(display["data_tips"])))
        self.kinematic.setChecked(bool(display["stereonet"]["kinematic_limits"]))
        self.percent.setChecked(bool(display.get("results", {}).get("probability_percent", False)))
        self.diagrams.setChecked(bool(display.get("results", {}).get("force_diagrams", False)))
        self.changed.emit()

    def _gate_wireframe(self, on: bool) -> None:
        """R02-28: in wireframe the edges are always drawn and there are no faces to colour: their options keep their
        value, in grey and with the reason (B6)."""

        for name, reason in (("edges", tr("The wireframe always shows the edges")),
                             ("water_contours", tr("The wireframe has no faces to show the contours on"))):
            widget = self.options[("view3d", name)]
            widget.setEnabled(not on)
            widget.setToolTip(reason if on else "")

    def _factory(self) -> None:
        self.show_values(default_display())
        self.restore_factory.emit()

    def set_colour(self, key: str, colour: str) -> None:
        self.colours[key].set_colour(colour)

    def values(self) -> dict:
        out = copy.deepcopy(self.base)
        out["decimals"] = {**out["decimals"], **{key: box.value() for key, box in self.decimals.items()}}
        out["colours"] = {key: button.colour for key, button in self.colours.items()}
        for (group, name), widget in self.options.items():
            if isinstance(widget, QCheckBox):
                out[group][name] = widget.isChecked()
            elif name == "slope_opacity":
                out[group][name] = widget.value() / 100.0
            else:
                out[group][name] = widget.value()
        out["data_tips"] = self.data_tips.currentData()
        out["stereonet"] = {**out["stereonet"], "kinematic_limits": self.kinematic.isChecked()}
        out["results"] = {**out.get("results", {}), "probability_percent": self.percent.isChecked(),
                          "force_diagrams": self.diagrams.isChecked()}
        return out

    def invalid_reason(self) -> str:
        return ""
