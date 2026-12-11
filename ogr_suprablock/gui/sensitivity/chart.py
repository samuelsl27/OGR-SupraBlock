# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The chart of a sensitivity analysis in a closable tab (spec 011, RF-8 to RF-11, RF-14; plan, «Pestaña de gráfica
propia con matplotlib»).

One curve per variable, with markers, against the value of the variable in its unit (one variable) or the percent of
its range (several: 0 % is «from», 100 % is «to»), and the design factor of safety as a dashed line. A point without
block (or out of the range of its datum) leaves a gap: the curve is cut, never joined across it (RF-10); a block stable
without limit is a triangle on the top edge, out of the scale (RF-11, B11). The legend says, for each curve, how many
points have no block or are stable and where it crosses the design factor of safety (RF-9); the crossings are marked.
Each curve has its colour and its marker (B4: never the colour alone). The colours are those of the theme each time it
draws, as the chart of the editors of OGR-CoreBlock, and the numbers have a decimal point. Over a point, the value of
the variable and the factor of safety (RF-9).

The widget draws a :class:`ChartData` already converted to the units of the project and translated: the controller of
the views makes it from what the API gives.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QLabel, QMenu, QSizePolicy, QToolBar, QVBoxLayout, QWidget

#: the colours of the curves: the palette of Okabe and Ito (2008), as the blocks and the sets (OGR-CoreBlock 015)
CURVE_COLOURS = ("#e69f00", "#56b4e9", "#009e73", "#cc79a7", "#0072b2", "#d55e00", "#f0e442", "#999999")
#: and their markers, so that two curves are told apart without colour (B4)
CURVE_MARKERS = ("o", "s", "^", "D", "v", "P", "X", "*")
#: how near (pixels) the pointer must be to a point to be told its data
NEAR = 12.0
_FONT = 8


@dataclass
class Curve:
    """A curve as drawn: its label and unit, the values of the variable in the unit of the project, the factors of
    safety (None where there is none), the states of the points (``ok``, ``none``, ``invalid``, ``stable``) and the
    values where it crosses the design factor of safety."""

    label: str
    unit: str
    values: list
    fs: list
    states: list
    crossings: list = field(default_factory=list)
    start: float = 0.0
    stop: float = 1.0

    def percent(self, value: float) -> float:
        return 100.0 * (value - self.start) / (self.stop - self.start)


@dataclass
class ChartData:
    title: str
    subtitle: str
    curves: list
    design_fs: float
    decimals: int = 4
    stale: bool = False

    @property
    def percent(self) -> bool:
        """Several variables: in percent of the range (RF-8)."""

        return len(self.curves) > 1


def number(value: float, decimals: int) -> str:
    """A number with a decimal point and no trailing zeros beyond the decimals asked."""

    text = f"{value:.{decimals}f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


class SensitivityChart(QWidget):
    """The figure of a sensitivity analysis."""

    #: what is under the pointer, for the status bar (RF-9)
    status = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg  # imported with the first chart, not at start
        from matplotlib.figure import Figure

        self.figure = Figure(figsize=(6.4, 4.4))
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.canvas.setMinimumSize(320, 240)
        self.axes = self.figure.add_subplot(111)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)
        self.data: ChartData | None = None
        self.legend_texts: list[str] = []
        self.tip = ""
        self._tip_artist = None
        self.draws = 0
        self.canvas.mpl_connect("motion_notify_event", self._moved)
        self.canvas.mpl_connect("figure_leave_event", lambda _e: self._show_tip(""))

    # ---- data
    def set_data(self, data: ChartData) -> None:
        self.data = data
        self.redraw()

    def xs(self, curve: Curve) -> list:
        """The abscissae of ``curve``: its values, or the percent of its range."""

        if self.data is not None and self.data.percent:
            return [curve.percent(v) for v in curve.values]
        return list(curve.values)

    def x_label(self) -> str:
        if self.data is None or not self.data.curves:
            return ""
        if self.data.percent:
            return tr("Percent of Range (%)")
        curve = self.data.curves[0]
        return f"{curve.label} ({curve.unit})" if curve.unit else curve.label

    def legend_of(self, curve: Curve) -> str:
        """The entry of ``curve`` in the legend: its name, the points without value or stable, the crossings (RF-9 to
        RF-11)."""

        parts = [f"{curve.label} ({curve.unit})" if curve.unit and self.data.percent else curve.label]
        missing = sum(s in ("none", "invalid") for s in curve.states)
        stable = sum(s == "stable" for s in curve.states)
        if missing:
            parts.append(tr("points without block: {count}").format(count=missing))
        if stable:
            parts.append(tr("stable points (∞): {count}").format(count=stable))
        if curve.crossings:
            decimals = self.data.decimals
            values = ", ".join(number(v, decimals) + (f" {curve.unit}" if curve.unit else "") for v in curve.crossings)
            parts.append(tr("FS = {fs} at {values}").format(fs=number(self.data.design_fs, 3), values=values))
        return "; ".join(parts)

    # ---- drawing
    def redraw(self) -> None:
        """Draw again what it holds, with the colours of the active theme."""

        from matplotlib.ticker import ScalarFormatter
        from matplotlib.transforms import blended_transform_factory

        background, ink, grid = theme_color("canvas_bg"), theme_color("ink"), theme_color("grid_major")
        ax = self.axes
        ax.clear()
        self._tip_artist = None
        self.figure.set_facecolor(background)
        ax.set_facecolor(background)
        for spine in ax.spines.values():
            spine.set_color(ink)
        ax.tick_params(colors=ink, labelsize=_FONT)
        self.legend_texts = []
        data = self.data
        if data is not None and data.curves:
            top = blended_transform_factory(ax.transData, ax.transAxes)
            for index, curve in enumerate(data.curves):
                colour = CURVE_COLOURS[index % len(CURVE_COLOURS)]
                marker = CURVE_MARKERS[index % len(CURVE_MARKERS)]
                xs = self.xs(curve)
                # a gap where there is no value: matplotlib cuts the line at NaN (RF-10)
                ys = [fs if state == "ok" and fs is not None else math.nan for fs, state in zip(curve.fs, curve.states)]
                label = self.legend_of(curve)
                self.legend_texts.append(label)
                ax.plot(xs, ys, color=colour, marker=marker, markersize=3.5, linewidth=1.4, label=label)
                stable = [x for x, state in zip(xs, curve.states) if state == "stable"]
                if stable:  # out of the scale, on the top edge (RF-11)
                    ax.plot(stable, [0.98] * len(stable), transform=top, linestyle="none", marker="^", markersize=7,
                            color=colour, clip_on=False)
                if curve.crossings:
                    cross = [curve.percent(v) if data.percent else v for v in curve.crossings]
                    ax.plot(cross, [data.design_fs] * len(cross), linestyle="none", marker="o", markersize=9,
                            markerfacecolor="none", markeredgewidth=1.4, color=colour)
            ax.axhline(data.design_fs, color=theme_color("error"), linewidth=1.0, linestyle="--",
                       label=tr("Design FS = {fs}").format(fs=number(data.design_fs, 3)))
            ax.grid(True, color=grid, linewidth=0.6, alpha=0.7)
            ax.set_xlabel(self.x_label(), color=ink, fontsize=_FONT + 1)
            ax.set_ylabel(tr("Factor of Safety"), color=ink, fontsize=_FONT + 1)
            title = data.title + ("\n" + data.subtitle if data.subtitle else "")
            if data.stale:
                title += " — " + tr("out of date: the model has changed")
            ax.set_title(title, color=ink, fontsize=_FONT + 2)
            legend = ax.legend(fontsize=_FONT, facecolor=background, edgecolor=grid, framealpha=0.9, loc="best")
            for text in legend.get_texts():
                text.set_color(ink)
            for axis in (ax.xaxis, ax.yaxis):  # a decimal point, even if a program asked matplotlib for the locale
                formatter = axis.get_major_formatter()
                if isinstance(formatter, ScalarFormatter):
                    formatter.set_useLocale(False)
        self.figure.tight_layout()
        self.canvas.draw()
        self.draws += 1

    def zoom_all(self) -> None:
        """Everything in view again (RF-14)."""

        self.redraw()

    def changeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().changeEvent(event)
        if event.type() in (QEvent.Type.PaletteChange, QEvent.Type.StyleChange):
            self.redraw()

    def image(self) -> QImage:
        """The chart as a picture (RF-14)."""

        self.canvas.draw()
        width, height = self.canvas.get_width_height()
        buffer = bytes(self.canvas.buffer_rgba())
        return QImage(buffer, width, height, QImage.Format.Format_RGBA8888).copy()

    # ---- what is under the pointer (RF-9)
    def tip_at(self, x: float, y: float) -> str:
        """The data of the point nearest (in pixels) to the point (``x``, ``y``) of the axes, or an empty text."""

        if self.data is None:
            return ""
        transform = self.axes.transData
        px, py = transform.transform((x, y))
        best, text = NEAR, ""
        decimals = self.data.decimals
        for curve in self.data.curves:
            for value, xx, fs, state in zip(curve.values, self.xs(curve), curve.fs, curve.states):
                if state != "ok" or fs is None:
                    continue
                qx, qy = transform.transform((xx, fs))
                distance = math.hypot(qx - px, qy - py)
                if distance <= best:
                    best = distance
                    shown = number(value, decimals) + (f" {curve.unit}" if curve.unit else "")
                    text = tr("{variable} = {value} · FS {fs}").format(variable=curve.label, value=shown,
                                                                     fs=number(fs, decimals))
        return text

    def _moved(self, event) -> None:
        if event.inaxes is self.axes and event.xdata is not None:
            self._show_tip(self.tip_at(event.xdata, event.ydata))
        else:
            self._show_tip("")

    def _show_tip(self, text: str) -> None:
        if text == self.tip:
            return
        self.tip = text
        self.canvas.setToolTip(text)
        self.status.emit(text)


class SensitivityTab(QWidget):
    """The tab of a chart: its orders on a bar and in its context menu (the window's actions, RF-14) and the chart."""

    def __init__(self, analysis: str, actions=(), parent=None) -> None:
        super().__init__(parent)
        self.analysis = analysis
        self.result: dict | None = None
        self.bar = QToolBar()
        self.bar.setObjectName("sensitivity_bar")
        self._actions = list(actions)
        for action in self._actions:
            if action is None:
                self.bar.addSeparator()
            else:
                self.bar.addAction(action)
        self.chart = SensitivityChart()
        self.note = QLabel()
        self.note.setObjectName("sensitivity_note")
        self.note.setWordWrap(True)
        self.note.setVisible(False)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.bar)
        layout.addWidget(self.chart, 1)
        layout.addWidget(self.note)
        self.chart.canvas.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.chart.canvas.customContextMenuRequested.connect(self._menu)

    def menu(self) -> QMenu:
        menu = QMenu(self)
        for action in self._actions:
            if action is None:
                menu.addSeparator()
            else:
                menu.addAction(action)
        return menu

    def _menu(self, where) -> None:
        self.menu().popup(self.chart.canvas.mapToGlobal(where))

    def set_result(self, result: dict, data: ChartData) -> None:
        self.result = result
        self.chart.set_data(data)
        self.note.setText(tr("The chart belongs to a model that has changed: «Change Chart Data…» computes it again")
                          if data.stale else "")
        self.note.setVisible(data.stale)
