# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The figure of a chart of the results (spec 014, RF-2, RF-4, RF-6, RF-8 to RF-16; plan, «Una pieza de gráfica en
`gui/charts/`»).

It draws what the API gives (``chart_histogram``, ``chart_scatter``, ``chart_cumulative``, ``chart_bench``), in the
units of the project and already translated, with its options (:mod:`.options`): the bars of a histogram with those
highlighted over them in another colour and with a hatch (B4) and the curves of the fit and of the input distribution;
the points of a scatter plot, those highlighted with another colour and marker, and the regression line; the steps of a
cumulative plot; the curves of the bench design with the hollow markers of the unreliable cells and the bench width.
The design factor of safety is a dashed line (B5). The statistics and the notes are written under the axes, so that the
picture copied carries them. Review R01-13: the cumulative plot of every value is drawn in steps; the axis of the
factor of safety goes at first to the range the API chose (``x_view``, ``y_view``), unless a limit is written; the title
that names both axes is ``title_swapped`` when they are exchanged. The colours of the background, the ink and the grid are those of the theme each time it
draws, and the numbers have a decimal point. Over a bar or a point, its data (status bar and tooltip). A double click
on a scatter plot, a histogram or a cumulative plot gives the block nearest to it (:attr:`ChartFigure.picked`, R02-20).
"""

from __future__ import annotations

import math

import numpy as np
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from PySide6.QtCore import QEvent, Signal
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QSizePolicy, QVBoxLayout, QWidget

from ogr_suprablock.gui.charts.options import MARKERS, MOST_LABELS, Allowed, ChartOptions, apply_options, positive
from ogr_suprablock.gui.charts.wrapping import fit_legend, fit_text

#: how near (pixels) the pointer must be to a point to be told its data
NEAR = 12.0
#: two points nearer than this (pixels) to each other are the same one: the first block is taken (R02-20, RF-4)
SAME = 1e-6
_FONT = 8


def number(value: float, places: int) -> str:
    """A number with a decimal point and the places asked."""

    return f"{float(value):.{max(0, int(places))}f}"


class ChartFigure(QWidget):
    """The figure of a chart of the results."""

    #: what is under the pointer, for the status bar
    status = Signal(str)
    #: the id of the block of a double click, or None when no block of the chart is in view (R02-20)
    picked = Signal(object)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg  # imported with the first chart, not at start
        from matplotlib.figure import Figure

        self.figure = Figure(figsize=(6.4, 4.6))
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.canvas.setMinimumSize(320, 240)
        self.axes = self.figure.add_subplot(111)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)
        self.chart: dict | None = None
        self.options = ChartOptions()
        self.stale = ""
        self.tip = ""
        self.draws = 0
        self.legend_texts: list[str] = []
        self.footer_text = ""
        self._footer = None  # its artist in the figure
        self.canvas.mpl_connect("motion_notify_event", self._moved)
        self.canvas.mpl_connect("figure_leave_event", lambda _e: self._show_tip(""))
        self.canvas.mpl_connect("resize_event", lambda _e: self._fit())  # R02-24, RF-3b
        self.canvas.mpl_connect("button_press_event", self._pressed)

    # ---- data
    def set_chart(self, chart: dict, options: ChartOptions | None = None, stale: str = "") -> None:
        self.chart = chart
        if options is not None:
            self.options = options.copy()
        self.stale = stale
        self.redraw()

    def set_options(self, options: ChartOptions) -> None:
        self.options = options.copy()
        self.redraw()

    @property
    def kind(self) -> str:
        return (self.chart or {}).get("kind", "")

    def data_count(self) -> int:
        chart = self.chart or {}
        if self.kind == "histogram":
            return len(chart["heights"])
        if self.kind == "scatter":
            return len(chart["x"])
        if self.kind == "cumulative":
            return len(chart["cumulative"])
        if self.kind == "bench":
            return sum(len(c["x"]) for c in chart["curves"])
        return 0

    def _xy(self) -> tuple[list, list]:
        """Every abscissa and ordinate drawn, before an exchange of the axes."""

        chart = self.chart or {}
        if self.kind == "histogram":
            ys = [h for h in chart["heights"] if h]  # the empty intervals do not stop a logarithmic frequency
            for key in ("fit", "input"):
                if chart.get(key):
                    ys += chart[key]["y"]
            return list(chart["edges"]), ys
        if self.kind == "scatter":
            return list(chart["x"]), list(chart["y"])
        if self.kind == "cumulative":
            return list(chart["edges"]), list(chart["cumulative"])
        if self.kind == "bench":
            xs, ys = [], []
            for c in chart["curves"] + ([chart["guide"]] if chart.get("guide") else []):
                xs += c["x"]
                ys += [v for v in c["y"] if v is not None]
            return xs, ys
        return [], []

    def allowed(self) -> Allowed:
        """What the options can apply to this chart, and why not (B6)."""

        xs, ys = self._xy()
        if self.options.swap:
            xs, ys = ys, xs
        found = Allowed()
        reason = tr("Not with values ≤ 0 on this axis")
        if not positive(xs):
            found.x_log = reason
        if not positive(ys):
            found.y_log = reason
        if self.data_count() > MOST_LABELS:
            found.labels = tr("Not with more than {count} data: they could not be read").format(count=MOST_LABELS)
        if self.kind in ("histogram", "scatter"):
            found.markers = tr("Only in the charts of lines")
        if self.kind == "histogram":
            found.marker_size = tr("Not in a histogram: it has no markers")
        if self.kind == "cumulative" and self.data_count() > MOST_LABELS:  # review R01-13: a step at each value
            reason = tr("Not with more than {count} values: they would hide the curve").format(count=MOST_LABELS)
            found.markers = found.marker_size = reason
        return found

    # ---- drawing
    def redraw(self) -> None:
        """Draw again what it holds, with its options and the colours of the active theme."""

        from matplotlib.ticker import ScalarFormatter

        background, ink, grid = theme_color("canvas_bg"), theme_color("ink"), theme_color("grid_major")
        self.figure.clear()
        self.axes = self.figure.add_subplot(111)
        ax = self.axes
        self.figure.set_facecolor(background)
        ax.set_facecolor(background)
        for spine in ax.spines.values():
            spine.set_color(ink)
        ax.tick_params(colors=ink, labelsize=_FONT)
        self.legend_texts = []
        self.footer_text = ""
        self._footer = None
        chart = self.chart
        if chart is not None:
            allowed = self.allowed()
            {"histogram": self._histogram, "scatter": self._scatter, "cumulative": self._cumulative,
             "bench": self._bench}[chart["kind"]](ax, ink)
            x_label, y_label = chart["x_label"], chart["y_label"]
            if self.options.swap:
                x_label, y_label = y_label, x_label
            ax.set_xlabel(x_label, color=ink, fontsize=_FONT + 1)
            ax.set_ylabel(y_label, color=ink, fontsize=_FONT + 1)
            title = chart.get("title_swapped") or chart["title"] if self.options.swap else chart["title"]
            if chart.get("rules"):
                title += "\n" + tr("Highlighted: {rules}").format(rules=chart["rules"])
            if self.stale:
                title += "\n" + self.stale
            ax.set_title(title, color=ink, fontsize=_FONT + 2)
            self._view(ax, allowed)
            apply_options(ax, self.options, allowed)
            if self.options.legend and ax.get_legend_handles_labels()[0]:
                legend = ax.legend(fontsize=_FONT, facecolor=background, edgecolor=grid, framealpha=0.9, loc="best")
                legend.set_in_layout(False)  # R02-24, RF-3b
                for text in legend.get_texts():
                    text.set_color(ink)
                self.legend_texts = [t.get_text() for t in legend.get_texts()]
            for axis in (ax.xaxis, ax.yaxis):  # a decimal point, even if a program asked matplotlib for the locale
                formatter = axis.get_major_formatter()
                if isinstance(formatter, ScalarFormatter):
                    formatter.set_useLocale(False)
            lines = list(chart.get("footer") or []) + list(chart.get("notes") or [])
            self.footer_text = "\n".join(lines)
            if lines:
                self._footer = self.figure.text(0.5, 0.01, self.footer_text, ha="center", va="bottom", color=ink,
                                                fontsize=_FONT)
            self._fit()
        self.canvas.draw()
        self.draws += 1

    def _fit(self) -> None:
        """The notes, the axes above them and the legend in the axes, at the size the chart has (R02-24, RF-3b and RF-4:
        a note in several lines went over the axis)."""

        if self.chart is None:
            return
        width, height = self.figure.bbox.width, self.figure.bbox.height
        bottom = 0.0
        if self._footer is not None:
            fit_text(self._footer, self.footer_text, 0.97 * width)
            bottom = min(0.45, self._footer.get_window_extent().height / height + 0.02)
        try:
            self.figure.tight_layout(rect=(0.0, bottom, 1.0, 1.0))
        except (ValueError, np.linalg.LinAlgError):  # a figure too small to lay out: as it is
            pass
        fit_legend(self.axes, self.legend_texts)

    def _view(self, ax, allowed: Allowed) -> None:
        """Review R01-13, RF-2: the range of the factor of safety the API chose as the automatic limits of its axis, with
        a margin of 5 % (a factor of 1.05 on a logarithmic axis); a limit written in the options wins (apply_options)."""

        for key, axis in (("x_view", "x"), ("y_view", "y")):
            view = (self.chart or {}).get(key)
            if not view:
                continue
            drawn = ("y" if axis == "x" else "x") if self.options.swap else axis
            low, high = float(view["lower"]), float(view["upper"])
            logarithmic = (self.options.x_log and not allowed.x_log) if drawn == "x" else \
                (self.options.y_log and not allowed.y_log)
            if logarithmic and low > 0.0:
                limits = (low / 1.05, high * 1.05)
            else:
                margin = 0.05 * (high - low)
                limits = (low - margin, high + margin)
            (ax.set_xlim if drawn == "x" else ax.set_ylim)(*limits)

    def _plot(self, ax, xs, ys, **style):
        """``ax.plot`` with the axes exchanged when asked."""

        if self.options.swap:
            xs, ys = ys, xs
        return ax.plot(xs, ys, **style)

    def _label_points(self, ax, xs, ys, places: int, ink: str) -> None:
        if not self.options.labels or self.allowed().labels:
            return
        for x, y in zip(xs, ys):
            if y is None or (isinstance(y, float) and math.isnan(y)):
                continue
            px, py = (y, x) if self.options.swap else (x, y)
            ax.annotate(number(y, places), (px, py), textcoords="offset points", xytext=(0, 4), ha="center",
                        fontsize=_FONT - 1, color=ink)

    def _design(self, ax, design) -> None:
        if design is None:
            return
        style = {"color": theme_color("error"), "linewidth": 1.0, "linestyle": "--",
                 "label": tr("Design FS = {fs}").format(fs=f"{design:g}")}
        (ax.axhline if self.options.swap else ax.axvline)(design, **style)

    def _histogram(self, ax, ink: str) -> None:
        chart, o = self.chart, self.options
        edges = np.asarray(chart["edges"], dtype=float)
        lefts, widths = edges[:-1], np.diff(edges)
        heights = np.asarray(chart["heights"], dtype=float)
        bar = ax.barh if o.swap else ax.bar
        place = {"height": widths, "align": "edge"} if o.swap else {"width": widths, "align": "edge"}
        bar(lefts, heights, color=o.colour(0), edgecolor=ink, linewidth=0.5,
            label=tr("Blocks ({count})").format(count=int(sum(chart.get("counts") or []))), **place)
        if chart.get("highlighted") is not None:
            count = chart.get("highlight_count") or 0
            text = tr("Highlighted ({count})").format(count=count) if count else tr("Highlighted: no block")
            bar(lefts, np.asarray(chart["highlighted"], dtype=float), color=o.colour(1), edgecolor=ink, linewidth=0.5,
                hatch="///", label=text, **place)
        for index, key in ((2, "fit"), (3, "input")):
            found = chart.get(key)
            if found:
                label = (tr("Best fit: {distribution}") if key == "fit" else
                         tr("Input distribution: {distribution}")).format(distribution=found["name"])
                self._plot(ax, found["x"], found["y"], color=o.colour(index), linewidth=1.6,
                           linestyle="-" if key == "fit" else "-.", label=label)
        self._design(ax, chart.get("design_fs"))
        centres = (lefts + edges[1:]) / 2.0
        self._label_points(ax, centres, heights.tolist(), 0 if not chart["request"].get("relative") else
                           int(chart.get("places", 4)), ink)

    def _scatter(self, ax, ink: str) -> None:
        chart, o = self.chart, self.options
        xs, ys = np.asarray(chart["x"], dtype=float), np.asarray(chart["y"], dtype=float)
        size = float(o.marker_size)
        self._plot(ax, xs, ys, linestyle="none", marker=MARKERS[0], markersize=size, color=o.colour(0),
                   label=chart["y_label"])
        if chart.get("highlighted") is not None:
            mask = np.asarray(chart["highlighted"], dtype=bool)
            count = int(mask.sum())
            text = tr("Highlighted ({count})").format(count=count) if count else tr("Highlighted: no block")
            self._plot(ax, xs[mask], ys[mask], linestyle="none", marker=MARKERS[1], markersize=size + 1,
                       color=o.colour(1), label=text)
        line = chart.get("regression")
        if line:
            r = "—" if line["r"] is None else number(line["r"], chart.get("places", 4))
            self._plot(ax, line["x"], line["y"], color=o.colour(2), linewidth=1.4,
                       label=tr("Regression line (r = {r})").format(r=r))
        self._label_points(ax, xs, ys.tolist(), int(chart.get("y_places", 2)), ink)

    def _cumulative(self, ax, ink: str) -> None:
        chart, o = self.chart, self.options
        style = {"marker": MARKERS[0], "markersize": float(o.marker_size)} if o.markers and not self.allowed().markers \
            else {}
        if chart.get("steps"):  # review R01-13, RF-1: the proportion holds from a value to the next one (along the
            style["drawstyle"] = "steps-pre" if o.swap else "steps-post"  # vertical axis when they are exchanged)
        self._plot(ax, chart["edges"], chart["cumulative"], color=o.colour(0), linewidth=1.4, label=chart["y_label"],
                   **style)
        self._design(ax, chart.get("design_fs"))
        self._label_points(ax, chart["edges"], chart["cumulative"], int(chart.get("places", 4)), ink)

    def _bench(self, ax, ink: str) -> None:
        chart, o = self.chart, self.options
        size = float(o.marker_size)
        for index, c in enumerate(chart["curves"]):
            colour, marker = o.colour(index), MARKERS[index % len(MARKERS)]
            ys = [math.nan if v is None else float(v) for v in c["y"]]  # a gap where there is no value
            style = {"marker": marker, "markersize": size} if o.markers else {}
            self._plot(ax, c["x"], ys, color=colour, linewidth=1.4, label=c["label"], **style)
            hollow = [(x, y) for x, y, h in zip(c["x"], ys, c["hollow"]) if h]
            if hollow and o.markers:
                self._plot(ax, [p[0] for p in hollow], [p[1] for p in hollow], linestyle="none", marker=marker,
                           markersize=size + 2, markerfacecolor=theme_color("canvas_bg"), markeredgecolor=colour)
            self._label_points(ax, c["x"], ys, int(chart.get("places", 4)), ink)
        guide = chart.get("guide")
        if guide:
            self._plot(ax, guide["x"], guide["y"], color=ink, linewidth=1.0, linestyle="--", label=guide["label"])

    def zoom_all(self) -> None:
        """Everything in view again (RF-3): the limits of the options are dropped."""

        options = self.options.copy()
        options.x_min = options.x_max = options.y_min = options.y_max = None
        self.options = options
        self.redraw()

    def changeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().changeEvent(event)
        if event.type() in (QEvent.Type.PaletteChange, QEvent.Type.StyleChange):
            self.redraw()

    def image(self) -> QImage:
        """The chart as a picture, with its statistics and notes (RF-3)."""

        self.canvas.draw()
        width, height = self.canvas.get_width_height()
        buffer = bytes(self.canvas.buffer_rgba())
        return QImage(buffer, width, height, QImage.Format.Format_RGBA8888).copy()

    # ---- what is under the pointer (RF-2)
    def tip_at(self, x: float, y: float) -> str:
        """The data of the bar under (``x``, ``y``) of the axes, or of the point nearest to it (in pixels), or an empty
        text."""

        chart = self.chart
        if chart is None or not self.options.tips:
            return ""
        if self.options.swap:
            x, y = y, x
        if self.kind == "histogram":
            edges = chart["edges"]
            index = int(np.searchsorted(edges, x, side="right")) - 1
            if not 0 <= index < len(chart["heights"]) or not 0.0 <= y <= max(chart["heights"][index], 0.0) * 1.02 + 1e-12:
                return ""
            places = int(chart.get("x_places", 2))
            relative = chart["request"].get("relative")
            height = chart["heights"][index]
            text = tr("{variable}: {low} – {high} · {axis}: {value}").format(
                variable=chart["x_label"], low=number(edges[index], places), high=number(edges[index + 1], places),
                axis=chart["y_label"], value=number(height, chart.get("places", 4)) if relative else str(int(height)))
            if chart.get("highlighted") is not None:
                hits = chart["highlighted"][index]
                text += " · " + tr("highlighted: {value}").format(
                    value=number(hits, chart.get("places", 4)) if relative else str(int(hits)))
            return text
        points = []
        if self.kind == "scatter":
            points = [(px, py, i) for i, (px, py) in enumerate(zip(chart["x"], chart["y"]))]
        elif self.kind == "cumulative":
            points = [(px, py, None) for px, py in zip(chart["edges"], chart["cumulative"])]
        elif self.kind == "bench":
            points = [(px, py, c["label"]) for c in chart["curves"] for px, py in zip(c["x"], c["y"]) if py is not None]
        if not points:
            return ""
        transform = self.axes.transData
        drawn = np.array([(p[1], p[0]) if self.options.swap else (p[0], p[1]) for p in points], dtype=float)
        pixels = transform.transform(drawn)
        here = transform.transform((y, x) if self.options.swap else (x, y))
        distances = np.hypot(pixels[:, 0] - here[0], pixels[:, 1] - here[1])
        best = int(np.argmin(distances))
        if distances[best] > NEAR:
            return ""
        px, py, extra = points[best]
        x_places = int(chart.get("x_places", chart.get("places", 4)))
        y_places = int(chart.get("y_places", chart.get("places", 4)))
        text = tr("{x} = {xv} · {y} = {yv}").format(x=chart["x_label"], xv=number(px, x_places), y=chart["y_label"],
                                                   yv=number(py, y_places))
        if self.kind == "scatter":
            text += " · " + tr("ID {id}").format(id=chart["ids"][extra])
        elif self.kind == "bench" and len(chart["curves"]) > 1:
            text = f"{extra} · {text}"
        return text

    # ---- the block of a double click (R02-20)
    def _blocks(self) -> tuple[list, np.ndarray, np.ndarray | None]:
        """The id, the abscissa and the ordinate of each block of the chart, before an exchange of the axes; no ordinate
        in a histogram, where only the value places a block."""

        chart = self.chart or {}
        ids = list(chart.get("ids") or [])
        if self.kind == "scatter":
            return ids, np.asarray(chart["x"], dtype=float), np.asarray(chart["y"], dtype=float)
        if self.kind not in ("histogram", "cumulative") or not ids:
            return [], np.empty(0), None
        values = np.asarray(chart["values"], dtype=float)
        if self.kind == "histogram":
            return ids, values, None
        edges, heights = np.asarray(chart["edges"], dtype=float), np.asarray(chart["cumulative"], dtype=float)
        if not chart.get("steps"):
            return ids, values, np.interp(values, edges, heights)
        # the top of the step of each value; the first edge is twice in the steps, and its last one is its top
        return ids, values, heights[np.maximum(np.searchsorted(edges, values, side="right") - 1, 0)]

    def block_at(self, x: float, y: float):
        """The id of the block nearest to the pixel (``x``, ``y``) of the figure among those within the axes, the first of
        several at the same point (R02-20, RF-1, RF-2, RF-4); None when none is in view. The distance is that of the
        screen, so that it holds with any scale, sense or exchange of the axes."""

        ids, xs, ys = self._blocks()
        if not ids:
            return None
        (left, bottom), (right, top) = self.axes.bbox.get_points()
        across = self.options.swap  # the values of a histogram along the vertical axis
        free = ys is None
        if free:
            limits = self.axes.get_xlim() if across else self.axes.get_ylim()
            ys = np.full(len(xs), float(limits[0]))
        pixels = self.axes.transData.transform(np.column_stack((ys, xs) if across else (xs, ys)))
        dx, dy = pixels[:, 0] - x, pixels[:, 1] - y
        inside = (pixels[:, 0] >= left - SAME) & (pixels[:, 0] <= right + SAME) & \
            (pixels[:, 1] >= bottom - SAME) & (pixels[:, 1] <= top + SAME)
        if not inside.any():
            return None
        distances = np.abs(dy if across else dx) if free else np.hypot(dx, dy)
        distances = np.where(inside, distances, np.inf)
        return ids[int(np.flatnonzero(distances <= distances.min() + SAME)[0])]

    def _pressed(self, event) -> None:
        if not event.dblclick or event.button != 1 or event.inaxes is not self.axes or \
                self.kind not in ("scatter", "histogram", "cumulative"):
            return
        self.picked.emit(self.block_at(event.x, event.y))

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
