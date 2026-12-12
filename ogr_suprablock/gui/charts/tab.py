# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The tab of a chart of the results (spec 014, RF-1 to RF-3; plan, «Una pestaña por tipo y rotura»).

Its orders on a bar and in its context menu (the window's actions, RF-3), the panel of options at its left (RF-2,
shown or hidden by «Chart Options»), the figure and a note that says when the chart cannot be computed again (the model
has changed, the variable is gone: casos límite). It keeps what was asked (``request``) and what the API gave
(``result``), so that the window asks for it again after each calculation.
"""

from __future__ import annotations

from ogr_ui.i18n import tr
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMenu, QToolBar, QVBoxLayout, QWidget

from ogr_suprablock.gui.charts.figure import ChartFigure
from ogr_suprablock.gui.charts.options import ChartOptions, OptionsPanel

#: the kinds of chart of this spec and the operation of the API that makes each
OPERATIONS = {"histogram": "chart_histogram", "scatter": "chart_scatter", "cumulative": "chart_cumulative",
              "bench": "chart_bench"}
#: the key of the tab of a chart: «chart:histogram:wedge»…
CHART_TAB = "chart:"


def chart_key(kind: str, analysis: str) -> str:
    return f"{CHART_TAB}{kind}:{analysis}"


class ChartTab(QWidget):
    """The tab of a chart: bar, options, figure and note."""

    def __init__(self, kind: str, analysis: str, actions=(), options: ChartOptions | None = None,
                 parent=None) -> None:
        super().__init__(parent)
        self.kind = kind
        self.analysis = analysis
        self.key = chart_key(kind, analysis)
        self.request: dict = {}
        self.result: dict | None = None
        self.stale = ""
        self.reason = ""
        self.bar = QToolBar()
        self.bar.setObjectName("chart_bar")
        self._actions = list(actions)
        for action in self._actions:
            if action is None:
                self.bar.addSeparator()
            else:
                self.bar.addAction(action)
        self.chart = ChartFigure()
        self.panel = OptionsPanel(options)
        self.panel.changed.connect(self._options_changed)
        self.note = QLabel()
        self.note.setObjectName("chart_note")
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

    @property
    def options(self) -> ChartOptions:
        return self.panel.options()

    def show_panel(self, shown: bool) -> None:
        self.panel.setVisible(bool(shown))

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

    def _options_changed(self, options: ChartOptions) -> None:
        self.chart.set_options(options)
        self.panel.set_allowed(self.chart.allowed())

    def set_result(self, request: dict, result: dict) -> None:
        """The chart computed for ``request``."""

        self.request, self.result, self.stale, self.reason = dict(request), result, "", ""
        self.chart.set_chart(result, self.panel.options())
        self.panel.set_allowed(self.chart.allowed())
        self.note.setText("")
        self.note.setVisible(False)

    def set_stale(self, reason: str) -> None:
        """The chart cannot be computed again now: it keeps the last one and says why (casos límite)."""

        self.reason = reason
        self.stale = tr("Out of date: {reason}").format(reason=reason)
        if self.result is not None:
            self.chart.set_chart(self.result, self.panel.options(), self.stale)
        self.note.setText(tr("The chart belongs to results that are no longer those of the model ({reason}): it is "
                             "computed again when there are; «Change Chart Data…» chooses other data").format(
            reason=reason))
        self.note.setVisible(True)
