# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The tab of one failure and «All Analyses» (spec 010, RF-2 to RF-4, RF-17).

The tab of a failure: its 3D view, its 2D section at its right («2D Section», shown by default) and the folding panel
«Result Details». «All Analyses»: one 3D view per active failure side by side (one large one when only one is active).
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QSplitter, QToolButton, QVBoxLayout, QWidget

from ogr_ui.i18n import tr

from ogr_suprablock.gui.views.details import DetailsPanel
from ogr_suprablock.gui.views.pane import AnalysisPane
from ogr_suprablock.gui.views.section_view import SectionView


class AnalysisTab(QWidget):
    def __init__(self, analysis: str, parent=None) -> None:
        super().__init__(parent)
        self.analysis = analysis
        self.setObjectName(f"tab_{analysis}")
        self.pane = AnalysisPane(analysis)
        self.section = SectionView()
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.pane)
        self.splitter.addWidget(self.section)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([500, 500])
        self.details = DetailsPanel()
        self.details.setMinimumWidth(240)
        self.details.hide()
        self.details_toggle = QToolButton()
        self.details_toggle.setCheckable(True)
        self.details_toggle.setObjectName("details_toggle")
        self.details_toggle.toggled.connect(self.show_details)
        side = QVBoxLayout()
        side.addWidget(self.details_toggle, 0, Qt.AlignmentFlag.AlignTop)
        side.addStretch(1)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.splitter, 1)
        layout.addWidget(self.details, 0)
        layout.addLayout(side)
        self.retranslate()

    def retranslate(self) -> None:
        self.details_toggle.setText(tr("Result Details") + (" <<" if self.details.isVisible() else " >>"))
        self.details.retranslate()

    def show_section(self, shown: bool) -> None:
        self.section.setVisible(shown)

    def section_shown(self) -> bool:
        return not self.section.isHidden()

    def show_details(self, shown: bool) -> None:
        self.details.setVisible(shown)
        if self.details_toggle.isChecked() != shown:
            self.details_toggle.setChecked(shown)
        self.retranslate()


class AllAnalyses(QWidget):
    """One 3D view per active failure, side by side (RF-2)."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("tab_all")
        self.panes: dict[str, AnalysisPane] = {}
        self.row = QHBoxLayout(self)
        self.row.setContentsMargins(0, 0, 0, 0)
        self.row.setSpacing(4)

    def set_analyses(self, analyses) -> list[AnalysisPane]:
        """The panes of ``analyses``, in their order; the new ones are returned (to connect them)."""

        new = []
        for key in list(self.panes):
            if key not in analyses:
                pane = self.panes.pop(key)
                self.row.removeWidget(pane)
                pane.deleteLater()
        for index, key in enumerate(analyses):
            if key not in self.panes:
                pane = AnalysisPane(key)
                self.panes[key] = pane
                new.append(pane)
            self.row.insertWidget(index, self.panes[key], 1)
        return new
