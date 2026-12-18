# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The options of a chart and their panel (spec 014, RF-2, RF-17; plan, «Opciones»).

The legend, the labels of the data, the markers and their size, the grid, the data under the pointer and the palette;
for each axis its minimum and maximum (empty: automatic), the logarithmic scale and the reversal; and the exchange of
the axes. They belong to the chart open (decision 6), not to the project. Each change redraws the chart at once. What
cannot apply says why (B6): the logarithmic scale of an axis with values ≤ 0, the labels of more than
:data:`MOST_LABELS` data, the markers and their size where the chart has none of their kind; a minimum not less than
the maximum is refused in its box with its reason and not applied.

The palettes: Okabe and Ito (2008), the colours of the blocks and the sets of the views (OGR-CoreBlock 015); the high
contrast one of Tol (2021); and greys. Each series has its marker too (B4: never the colour alone).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

from ogr_ui.i18n import tr
from ogr_ui.numbers import read_number
from ogr_ui.themes import theme_color
from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

#: the palettes, by their key: their name (a text of the interface) and their colours
PALETTES: dict[str, tuple[str, tuple[str, ...]]] = {
    "okabe_ito": ("Colour-blind safe", ("#e69f00", "#56b4e9", "#009e73", "#cc79a7", "#0072b2", "#d55e00", "#f0e442",
                                        "#999999")),
    "contrast": ("High contrast", ("#004488", "#bb5566", "#ddaa33", "#117733", "#882255", "#44aa99", "#332288",
                                   "#999933")),
    "greys": ("Greys", ("#404040", "#8c8c8c", "#1a1a1a", "#b3b3b3", "#666666", "#d0d0d0", "#262626", "#a0a0a0")),
}
#: the marker of each series, so that two are told apart without colour (B4)
MARKERS = ("o", "s", "^", "D", "v", "P", "X", "*")
#: the most data that can carry their label (more would not be read)
MOST_LABELS = 200
#: the least width of the options panel, in pixels (spec 014): its content asks for more in any language
LEAST_WIDTH = 210


@dataclass
class ChartOptions:
    legend: bool = True
    labels: bool = False
    markers: bool = True
    marker_size: int = 4
    grid: bool = True
    tips: bool = True
    palette: str = "okabe_ito"
    x_min: float | None = None
    x_max: float | None = None
    y_min: float | None = None
    y_max: float | None = None
    x_log: bool = False
    y_log: bool = False
    x_reverse: bool = False
    y_reverse: bool = False
    swap: bool = False

    def colours(self) -> tuple[str, ...]:
        return PALETTES.get(self.palette, PALETTES["okabe_ito"])[1]

    def colour(self, index: int) -> str:
        colours = self.colours()
        return colours[index % len(colours)]

    def copy(self) -> "ChartOptions":
        return replace(self)


@dataclass
class Allowed:
    """What the options panel can apply to a chart, and why not (B6): an empty reason is allowed."""

    x_log: str = ""
    y_log: str = ""
    labels: str = ""
    markers: str = ""
    marker_size: str = ""
    extra: dict = field(default_factory=dict)


def apply_options(ax, options: ChartOptions, allowed: Allowed | None = None) -> None:
    """The scales, the limits, the reversal and the grid of ``options`` on the axes ``ax``; a logarithmic scale that
    is not allowed is left linear. The axes are those drawn (after an exchange)."""

    allowed = allowed or Allowed()
    if options.x_log and not allowed.x_log:
        ax.set_xscale("log")
    if options.y_log and not allowed.y_log:
        ax.set_yscale("log")
    low, high = ax.get_xlim()
    ax.set_xlim(options.x_min if options.x_min is not None else low, options.x_max if options.x_max is not None else high)
    low, high = ax.get_ylim()
    ax.set_ylim(options.y_min if options.y_min is not None else low, options.y_max if options.y_max is not None else high)
    if options.x_reverse:
        ax.invert_xaxis()
    if options.y_reverse:
        ax.invert_yaxis()
    if options.grid:
        ax.grid(True, color=theme_color("grid_major"), linewidth=0.6, alpha=0.7)
    else:
        ax.grid(False)


class _Limit(QLineEdit):
    """A limit of an axis: empty is automatic; a number written with a point (``ogr_ui.numbers``)."""

    def value(self) -> tuple[float | None, str]:
        text = self.text().strip()
        if not text:
            return None, ""
        try:
            return read_number(text), ""
        except ValueError:
            return None, tr("«{text}» is not a number").format(text=text)

    def focusInEvent(self, event) -> None:  # noqa: N802 (Qt API): it selects on entering (B8)
        super().focusInEvent(event)
        self.selectAll()


class OptionsPanel(QWidget):
    """The panel of the options of a chart (RF-2): each change emits :attr:`changed` with the options to draw."""

    changed = Signal(object)

    def __init__(self, options: ChartOptions | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("chart_options")
        self._options = (options or ChartOptions()).copy()
        self._loading = False
        self.legend, self.labels, self.markers = QCheckBox(), QCheckBox(), QCheckBox()
        self.grid, self.tips, self.swap = QCheckBox(), QCheckBox(), QCheckBox()
        self.marker_size = QSpinBox()
        self.marker_size.setRange(1, 16)
        self.palette = QComboBox()
        for key in PALETTES:
            self.palette.addItem("", key)
        self.x_min, self.x_max, self.y_min, self.y_max = _Limit(), _Limit(), _Limit(), _Limit()
        self.x_log, self.y_log, self.x_reverse, self.y_reverse = QCheckBox(), QCheckBox(), QCheckBox(), QCheckBox()
        self.reason = QLabel()
        self.reason.setObjectName("chart_options_reason")
        self.reason.setWordWrap(True)
        self.reason.setVisible(False)
        self.drawing, self.x_axis, self.y_axis = QGroupBox(), QGroupBox(), QGroupBox()
        drawing = QFormLayout(self.drawing)
        for box in (self.legend, self.labels, self.markers):
            drawing.addRow(box)
        self.size_label = QLabel()
        drawing.addRow(self.size_label, self.marker_size)
        drawing.addRow(self.grid)
        drawing.addRow(self.tips)
        self.palette_label = QLabel()
        drawing.addRow(self.palette_label, self.palette)
        self.limit_labels = {}
        for group, low, high, log, reverse in ((self.x_axis, self.x_min, self.x_max, self.x_log, self.x_reverse),
                                               (self.y_axis, self.y_min, self.y_max, self.y_log, self.y_reverse)):
            form = QFormLayout(group)
            minimum, maximum = QLabel(), QLabel()
            self.limit_labels[low] = minimum
            self.limit_labels[high] = maximum
            form.addRow(minimum, low)
            form.addRow(maximum, high)
            form.addRow(log)
            form.addRow(reverse)
        inner = QWidget()
        column = QVBoxLayout(inner)
        column.setContentsMargins(4, 4, 4, 4)
        column.addWidget(self.drawing)
        column.addWidget(self.x_axis)
        column.addWidget(self.y_axis)
        column.addWidget(self.swap)
        column.addWidget(self.reason)
        column.addStretch(1)
        # review R01-23, RF-5: as wide as its content in the language shown, scrolled only up and down (a maximum of
        # 300 px cut the Spanish one, 322 px wide, and put a horizontal bar under it)
        self._inner = inner
        self._scroll = scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(inner)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(scroll)
        for box in (self.legend, self.labels, self.markers, self.grid, self.tips, self.swap, self.x_log, self.y_log,
                    self.x_reverse, self.y_reverse):
            box.toggled.connect(self._edited)
        self.marker_size.valueChanged.connect(self._edited)
        self.palette.currentIndexChanged.connect(self._edited)
        for box in (self.x_min, self.x_max, self.y_min, self.y_max):
            box.editingFinished.connect(self._edited)
        self.retranslate()
        self.set_options(self._options)

    def _fit_width(self) -> None:
        """Review R01-23, RF-5: the width the content asks for in the language and the letter shown, with room for the
        vertical bar, which may come; never less than :data:`LEAST_WIDTH`."""

        scroll = self._scroll
        self.ensurePolished()  # the hints of the children in the style and the letter they will be shown with
        room = scroll.verticalScrollBar().sizeHint().width() + 2 * scroll.frameWidth()
        self.setFixedWidth(max(LEAST_WIDTH, self._inner.sizeHint().width() + room))

    def showEvent(self, event) -> None:  # noqa: N802 (Qt API): the style of the window it is shown in
        self._fit_width()
        super().showEvent(event)

    def changeEvent(self, event) -> None:  # noqa: N802 (Qt API): another letter or style asks for another width
        super().changeEvent(event)
        if event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange) and hasattr(self, "_inner"):
            self._fit_width()

    # ---- the options
    def options(self) -> ChartOptions:
        return self._options.copy()

    def set_options(self, options: ChartOptions) -> None:
        self._loading = True
        try:
            self._options = options.copy()
            o = self._options
            for box, value in ((self.legend, o.legend), (self.labels, o.labels), (self.markers, o.markers),
                               (self.grid, o.grid), (self.tips, o.tips), (self.swap, o.swap), (self.x_log, o.x_log),
                               (self.y_log, o.y_log), (self.x_reverse, o.x_reverse), (self.y_reverse, o.y_reverse)):
                box.setChecked(value)
            self.marker_size.setValue(o.marker_size)
            self.palette.setCurrentIndex(max(0, self.palette.findData(o.palette)))
            for box, value in ((self.x_min, o.x_min), (self.x_max, o.x_max), (self.y_min, o.y_min),
                               (self.y_max, o.y_max)):
                box.setText("" if value is None else f"{value:g}")
        finally:
            self._loading = False
        self._say("")

    def set_allowed(self, allowed: Allowed) -> None:
        """Grey what cannot apply to the chart drawn, with its reason in the tooltip (B6)."""

        for box, reason in ((self.x_log, allowed.x_log), (self.y_log, allowed.y_log), (self.labels, allowed.labels),
                            (self.markers, allowed.markers), (self.marker_size, allowed.marker_size)):
            box.setEnabled(not reason)
            box.setToolTip(reason)
            box.setStatusTip(reason)

    def invalid_reason(self) -> str:
        """Why the limits written cannot apply, or an empty text."""

        values = {}
        for box in (self.x_min, self.x_max, self.y_min, self.y_max):
            value, reason = box.value()
            if reason:
                return reason
            values[box] = value
        for low, high, axis in ((self.x_min, self.x_max, "X"), (self.y_min, self.y_max, "Y")):
            if values[low] is not None and values[high] is not None and not values[low] < values[high]:
                return tr("The minimum of the axis {axis} must be less than its maximum").format(axis=axis)
        return ""

    def _say(self, reason: str) -> None:
        self.reason.setText(reason)
        self.reason.setStyleSheet(f"color: {theme_color('error')};")
        self.reason.setVisible(bool(reason))

    def _edited(self, *_args) -> None:
        if self._loading:
            return
        reason = self.invalid_reason()
        self._say(reason)
        o = self._options
        o.legend, o.labels, o.markers = self.legend.isChecked(), self.labels.isChecked(), self.markers.isChecked()
        o.grid, o.tips, o.swap = self.grid.isChecked(), self.tips.isChecked(), self.swap.isChecked()
        o.x_log, o.y_log = self.x_log.isChecked(), self.y_log.isChecked()
        o.x_reverse, o.y_reverse = self.x_reverse.isChecked(), self.y_reverse.isChecked()
        o.marker_size = int(self.marker_size.value())
        o.palette = self.palette.currentData() or "okabe_ito"
        if not reason:  # a limit that is not valid is not applied (casos límite)
            o.x_min, o.x_max = self.x_min.value()[0], self.x_max.value()[0]
            o.y_min, o.y_max = self.y_min.value()[0], self.y_max.value()[0]
        self.changed.emit(self.options())

    def retranslate(self) -> None:
        self.drawing.setTitle(tr("Drawing"))
        self.x_axis.setTitle(tr("Horizontal axis"))
        self.y_axis.setTitle(tr("Vertical axis"))
        self.legend.setText(tr("Show legend"))
        self.labels.setText(tr("Show data labels"))
        self.markers.setText(tr("Show markers"))
        self.size_label.setText(tr("Marker size:"))
        self.grid.setText(tr("Show grid"))
        self.tips.setText(tr("Data under the pointer"))
        self.palette_label.setText(tr("Palette:"))
        for index, key in enumerate(PALETTES):
            self.palette.setItemText(index, tr(PALETTES[key][0]))
        for box in (self.x_min, self.y_min):
            self.limit_labels[box].setText(tr("Minimum:"))
            box.setPlaceholderText(tr("automatic"))
        for box in (self.x_max, self.y_max):
            self.limit_labels[box].setText(tr("Maximum:"))
            box.setPlaceholderText(tr("automatic"))
        for box in (self.x_log, self.y_log):
            box.setText(tr("Logarithmic scale"))
        for box in (self.x_reverse, self.y_reverse):
            box.setText(tr("Reverse"))
        self.swap.setText(tr("Swap axes"))
        self._fit_width()


def positive(values) -> bool:
    """Whether every finite value is > 0 (a logarithmic axis can show them)."""

    found = [float(v) for v in values if v is not None and math.isfinite(float(v))]
    return bool(found) and min(found) > 0.0
