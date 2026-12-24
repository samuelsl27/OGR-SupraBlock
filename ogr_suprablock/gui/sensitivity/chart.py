# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The chart of a sensitivity analysis in a closable tab (spec 011, RF-8 to RF-11, RF-14; plan, «Pestaña de gráfica
propia con matplotlib»).

One curve per variable, with markers, against the value of the variable in its unit (one variable) or the percent of
its range (several: 0 % is «from», 100 % is «to»), and the design factor of safety as a dashed line. A point without
block (or out of the range of its datum) leaves a gap: the curve is cut, never joined across it (RF-10); a block stable
without limit is a triangle on the top edge, out of the scale (RF-11, B11). The legend says, for each curve, how many
points have no block or are stable and where it crosses the design factor of safety (RF-9); the crossings are marked.
Where it runs along it, a band with its two ends says so, and the entries of the legend are in lines that fit in the
chart (R02-24, RF-3).
Its lowest point is marked with a hollow square and said in the legend (review R01-35, RF-3); a flat curve has none.
Each curve has its colour and its marker (B4: never the colour alone). The colours are those of the theme each time it
draws, as the chart of the editors of OGR-CoreBlock, and the numbers have a decimal point. Over a point, the value of
the variable and the factor of safety (RF-9).

The widget draws a :class:`ChartData` already converted to the units of the project and translated: the controller of
the views makes it from what the API gives. Since spec 014 (RF-17) it has the panel of options of the other charts
(:mod:`ogr_suprablock.gui.charts.options`): legend, labels, markers and their size, grid, data under the pointer,
palette, limits, logarithmic scales, reversal and exchange of the axes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMenu, QSizePolicy, QToolBar, QVBoxLayout, QWidget

from ogr_suprablock.gui.charts.options import MOST_LABELS, Allowed, ChartOptions, OptionsPanel, apply_options, positive
from ogr_suprablock.gui.charts.wrapping import fit_legend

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
    values where it crosses the design factor of safety; ``minimum`` its lowest point (value, factor of safety), None
    without one (review R01-35, RF-3); ``stretches`` the ranges (lowest, highest value) in which it stays at the design
    factor of safety (R02-24, RF-3)."""

    label: str
    unit: str
    values: list
    fs: list
    states: list
    crossings: list = field(default_factory=list)
    start: float = 0.0
    stop: float = 1.0
    minimum: tuple | None = None
    stretches: list = field(default_factory=list)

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
    #: the title with the axes exchanged (review R01-13, RF-3); empty: the title
    title_swapped: str = ""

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
        self.options = ChartOptions()
        self.legend_texts: list[str] = []
        self._legend_entries: list[str] = []  # those and the design factor of safety, before being cut in lines
        self.tip = ""
        self._tip_artist = None
        self.draws = 0
        self.canvas.mpl_connect("motion_notify_event", self._moved)
        self.canvas.mpl_connect("figure_leave_event", lambda _e: self._show_tip(""))
        self.canvas.mpl_connect("resize_event", lambda _e: self._fit())  # R02-24, RF-3b

    # ---- data
    def set_data(self, data: ChartData) -> None:
        self.data = data
        self.redraw()

    def set_options(self, options: ChartOptions) -> None:
        """The options of the panel (spec 014, RF-17)."""

        self.options = options.copy()
        self.redraw()

    def allowed(self) -> Allowed:
        """What the options can apply to this chart, and why not (B6)."""

        found = Allowed()
        if self.data is None:
            return found
        xs = [x for c in self.data.curves for x in self.xs(c)]
        ys = [fs for c in self.data.curves for fs, s in zip(c.fs, c.states) if s == "ok" and fs is not None]
        if self.options.swap:
            xs, ys = ys, xs
        reason = tr("Not with values ≤ 0 on this axis")
        found.x_log = "" if positive(xs) else reason
        found.y_log = "" if positive(ys) else reason
        if sum(len(c.values) for c in self.data.curves) > MOST_LABELS:
            found.labels = tr("Not with more than {count} data: they could not be read").format(count=MOST_LABELS)
        return found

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
        if curve.minimum is not None:  # review R01-35, RF-3
            value, fs = curve.minimum
            shown = number(value, self.data.decimals) + (f" {curve.unit}" if curve.unit else "")
            parts.append(tr("lowest FS {fs} at {value}").format(fs=number(fs, self.data.decimals), value=shown))
        def written(value: float) -> str:
            return number(value, self.data.decimals) + (f" {curve.unit}" if curve.unit else "")

        for low, high in curve.stretches:  # R02-24, RF-3
            parts.append(tr("FS = {fs} from {low} to {high}").format(fs=number(self.data.design_fs, 3),
                                                                     low=written(low), high=written(high)))
        if curve.crossings:
            values = ", ".join(written(v) for v in curve.crossings)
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
        options = self.options
        swap = options.swap
        if data is not None and data.curves:
            # the edge of the axis of the factor of safety, in the axes' fraction: the top, or the right when exchanged
            edge = blended_transform_factory(ax.transAxes, ax.transData) if swap else \
                blended_transform_factory(ax.transData, ax.transAxes)

            def plot(xs, ys, **style):
                return ax.plot(ys, xs, **style) if swap else ax.plot(xs, ys, **style)

            for index, curve in enumerate(data.curves):
                colour = options.colour(index)  # the palette of Okabe and Ito by default, CURVE_COLOURS
                marker = CURVE_MARKERS[index % len(CURVE_MARKERS)]
                xs = self.xs(curve)
                # a gap where there is no value: matplotlib cuts the line at NaN (RF-10)
                ys = [fs if state == "ok" and fs is not None else math.nan for fs, state in zip(curve.fs, curve.states)]
                label = self.legend_of(curve)
                self.legend_texts.append(label)
                style = {"marker": marker, "markersize": 3.5 * options.marker_size / 4.0} if options.markers else {}
                plot(xs, ys, color=colour, linewidth=1.4, label=label, **style)
                stable = [x for x, state in zip(xs, curve.states) if state == "stable"]
                if stable:  # out of the scale, on the edge (RF-11)
                    if swap:
                        ax.plot([0.98] * len(stable), stable, transform=edge, linestyle="none", marker=">",
                                markersize=7, color=colour, clip_on=False)
                    else:
                        ax.plot(stable, [0.98] * len(stable), transform=edge, linestyle="none", marker="^",
                                markersize=7, color=colour, clip_on=False)
                for low, high in curve.stretches:  # R02-24, RF-3: a band and its ends, not a circle at each point
                    ends = [curve.percent(v) if data.percent else v for v in (low, high)]
                    plot(ends, [data.design_fs] * 2, color=colour, linewidth=8.0, alpha=0.3, solid_capstyle="butt")
                    plot(ends, [data.design_fs] * 2, linestyle="none", marker="o", markersize=9,
                         markerfacecolor="none", markeredgewidth=1.4, color=colour)
                if curve.crossings:
                    cross = [curve.percent(v) if data.percent else v for v in curve.crossings]
                    plot(cross, [data.design_fs] * len(cross), linestyle="none", marker="o", markersize=9,
                         markerfacecolor="none", markeredgewidth=1.4, color=colour)
                if curve.minimum is not None:  # review R01-35, RF-3: a hollow square, not only a colour (B4)
                    value, fs = curve.minimum
                    plot([curve.percent(value) if data.percent else value], [fs], linestyle="none", marker="s",
                         markersize=11, markerfacecolor="none", markeredgewidth=1.6, color=colour)
                if options.labels and not self.allowed().labels:
                    for x, y in zip(xs, ys):
                        if not math.isnan(y):
                            ax.annotate(number(y, data.decimals), (y, x) if swap else (x, y),
                                        textcoords="offset points", xytext=(0, 4), ha="center", fontsize=_FONT - 1,
                                        color=ink)
            (ax.axvline if swap else ax.axhline)(data.design_fs, color=theme_color("error"), linewidth=1.0,
                                                  linestyle="--",
                                                  label=tr("Design FS = {fs}").format(fs=number(data.design_fs, 3)))
            self._legend_entries = ax.get_legend_handles_labels()[1]
            x_label, y_label = self.x_label(), tr("Factor of Safety")
            if swap:
                x_label, y_label = y_label, x_label
            ax.set_xlabel(x_label, color=ink, fontsize=_FONT + 1)
            ax.set_ylabel(y_label, color=ink, fontsize=_FONT + 1)
            title = (data.title_swapped if swap and data.title_swapped else data.title) + \
                ("\n" + data.subtitle if data.subtitle else "")
            if data.stale:
                title += " — " + tr("out of date: the model has changed")
            ax.set_title(title, color=ink, fontsize=_FONT + 2)
            apply_options(ax, options, self.allowed())
            if options.legend:
                legend = ax.legend(fontsize=_FONT, facecolor=background, edgecolor=grid, framealpha=0.9, loc="best")
                legend.set_in_layout(False)  # R02-24, RF-3b: it fits in the axes; it does not make them smaller
                for text in legend.get_texts():
                    text.set_color(ink)
            for axis in (ax.xaxis, ax.yaxis):  # a decimal point, even if a program asked matplotlib for the locale
                formatter = axis.get_major_formatter()
                if isinstance(formatter, ScalarFormatter):
                    formatter.set_useLocale(False)
        self._fit()
        self.canvas.draw()
        self.draws += 1

    def _fit(self) -> None:
        """The axes in the figure, and the legend in the axes, at the size the chart has (R02-24, RF-3b)."""

        try:
            self.figure.tight_layout()
        except (ValueError, np.linalg.LinAlgError):  # a figure too small to lay out: as it is
            pass
        fit_legend(self.axes, self._legend_entries)

    def zoom_all(self) -> None:
        """Everything in view again (RF-14): the limits of the options are dropped."""

        options = self.options.copy()
        options.x_min = options.x_max = options.y_min = options.y_max = None
        self.options = options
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

        if self.data is None or not self.options.tips:
            return ""
        if self.options.swap:
            x, y = y, x
        transform = self.axes.transData
        px, py = transform.transform((y, x) if self.options.swap else (x, y))
        best, text = NEAR, ""
        decimals = self.data.decimals
        for curve in self.data.curves:
            for value, xx, fs, state in zip(curve.values, self.xs(curve), curve.fs, curve.states):
                if state != "ok" or fs is None:
                    continue
                qx, qy = transform.transform((fs, xx) if self.options.swap else (xx, fs))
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
        self.panel = OptionsPanel()  # spec 014, RF-17
        self.panel.changed.connect(self._options_changed)
        self.note = QLabel()
        self.note.setObjectName("sensitivity_note")
        self.note.setWordWrap(True)
        self.note.setVisible(False)
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.addWidget(self.panel)
        body.addWidget(self.chart, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.bar)
        layout.addLayout(body, 1)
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

    @property
    def options(self) -> ChartOptions:
        return self.panel.options()

    def show_panel(self, shown: bool) -> None:
        self.panel.setVisible(bool(shown))

    def set_options(self, options: ChartOptions) -> None:
        self.panel.set_options(options)
        self._options_changed(self.panel.options())

    def _options_changed(self, options: ChartOptions) -> None:
        self.chart.set_options(options)
        self.panel.set_allowed(self.chart.allowed())

    def set_result(self, result: dict, data: ChartData) -> None:
        self.result = result
        self.chart.set_data(data)
        self.panel.set_allowed(self.chart.allowed())
        self.note.setText(tr("The chart belongs to a model that has changed: «Change Chart Data…» computes it again")
                          if data.stale else "")
        self.note.setVisible(data.stale)
