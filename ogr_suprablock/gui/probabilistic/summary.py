# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""«Results > Probabilistic Summary…» (spec 012, RF-11, RF-13, RF-14, RF-17, RF-19).

A window that is not modal, a column per failure with a current probabilistic result: the blocks generated, valid,
invalid, failing, stable and stable without limit; the probabilities of failure and of sliding with their criterion;
the mean, the standard deviation, the minimum and the maximum of the factor of safety; the reliability indices with
their hypothesis; the method, the samples and the seed used. The box of the cap (RF-14), ticked at first (review
R02-09), gives the statistics of the factors capped; without it, those of the finite factors (B11). The cap is of the
wedge and the planar failure (the search of the toppling has its own limit): two rows say, for each failure, the cap and
how many factors take it. «Copy» writes the table, tab-separated. Everything comes from the API
(``probabilistic_summary``): nothing is counted here.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDoubleSpinBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ogr_ui.columns import fit_columns, open_at_table_size
from ogr_ui.i18n import tr
from ogr_ui.numbers import format_number
from ogr_suprablock.api.ops import call
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.probabilistic.summary import DEFAULT_CAP, default_cap
from ogr_suprablock.gui.views.common import analysis_name, probability_text


def _number(value, places: int = 4) -> str:
    return "—" if value is None else format_number(float(value), places)


class SummaryWindow(QDialog):
    """The summary of the probabilistic results of the project of ``window``."""

    def __init__(self, window) -> None:
        super().__init__(window)
        self.window = window
        self.setModal(False)
        self.setWindowTitle(tr("Probabilistic Summary"))
        self.table = QTableWidget(0, 0)
        self.table.setObjectName("probabilistic_summary")
        # R01-14: the columns share the room, and the window opens as wide as its table (RF-4)
        fit_columns(self.table, adjust=True)
        self._sized = False
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.cap_box = QCheckBox(tr("Statistics with the factor of safety capped at"))
        self.cap = QDoubleSpinBox()
        self.cap.setRange(1.0, 1e6)
        self.cap.setDecimals(1)
        self.cap.setValue(DEFAULT_CAP)
        self.cap_box.setChecked(True)  # review R02-09, RF-1
        self.cap_box.toggled.connect(self.refresh)
        self.cap.valueChanged.connect(self.refresh)
        self.note = QLabel()
        self.note.setWordWrap(True)
        self.copy_button = QPushButton(tr("Copy"))
        self.copy_button.clicked.connect(self.copy)
        close = QPushButton(tr("Close"))
        close.clicked.connect(self.close)
        cap_row = QHBoxLayout()
        cap_row.addWidget(self.cap_box)
        cap_row.addWidget(self.cap)
        cap_row.addStretch(1)
        buttons = QHBoxLayout()
        buttons.addWidget(self.copy_button)
        buttons.addStretch(1)
        buttons.addWidget(close)
        layout = QVBoxLayout(self)
        layout.addWidget(self.table, 1)
        layout.addLayout(cap_row)
        layout.addWidget(self.note)
        layout.addLayout(buttons)

    def showEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if not self._sized:  # R01-14, RF-4: at the size of its table the first time, within the screen
            self._sized = True
            open_at_table_size(self)
        super().showEvent(event)

    def summaries(self) -> dict:
        """What the API gives, with the cap when it is ticked; empty without a probabilistic result."""

        asked = {"cap": self.cap.value()} if self.cap_box.isChecked() else {"uncapped": True}
        try:
            return call(self.window.app.workspace, "probabilistic_summary", project_id=self.window.project_id,
                        **asked)["summaries"]
        except ProjectError:
            return {}

    def rows(self, found: dict) -> list[tuple[str, list[str]]]:
        """(name, the text of each failure) of each row of the table."""

        keys = list(found)
        percent = bool(self.window.document.project.section("views").display.get("results", {}).get(
            "probability_percent", False))

        def each(read):
            return [read(found[k]) for k in keys]

        design = f"{float(next(iter(found.values()))['design_fs']):g}" if found else "1"
        method = {"latin_hypercube": tr("Latin Hypercube"), "monte_carlo": tr("Monte Carlo")}
        return [
            (tr("Probability of failure (FS < {design}, failed / generated)").format(design=design),  # R01-08, RF-4
             each(lambda s: "—" if s["probability_of_failure"] is None else
                  probability_text(s["probability_of_failure"], percent))),
            (tr("Probability of sliding (failed / valid)"),
             each(lambda s: "—" if s["probability_of_sliding"] is None else
                  probability_text(s["probability_of_sliding"], percent))),
            (tr("Blocks generated"), each(lambda s: str(s["generated"]))),
            (tr("Valid blocks"), each(lambda s: str(s["valid"]))),
            (tr("Invalid blocks"), each(lambda s: str(s["invalid"]))),
            (tr("Failed blocks"), each(lambda s: str(s["failed"]))),
            (tr("Stable blocks"), each(lambda s: str(s["stable"]))),
            (tr("Stable without limit"), each(lambda s: str(s["infinite"]))),
            (tr("Cap of the FS in the statistics"),  # review R02-09, RF-1b
             each(lambda s: tr("none") if s["cap"] is None else f"{s['cap']:g}")),
            (tr("Factors that take the cap"), each(lambda s: "—" if s["cap"] is None else str(s["capped"]))),
            (tr("Mean FS"), each(lambda s: _number(s["mean"]))),
            (tr("Standard deviation of FS"), each(lambda s: _number(s["std"]))),
            (tr("Minimum FS"), each(lambda s: _number(s["minimum"]))),
            (tr("Maximum FS"), each(lambda s: _number(s["maximum"]))),
            (tr("Reliability index (normal)"), each(lambda s: _number(s["reliability_normal"]))),
            (tr("Reliability index (lognormal)"), each(lambda s: _number(s["reliability_lognormal"]))),
            (tr("Sampling method"), each(lambda s: method.get(s["method"], s["method"]))),
            (tr("Samples"), each(lambda s: str(s["samples"]))),
            (tr("Seed used"), each(lambda s: str(s["seed"]))),
        ]

    def _gate(self, found: dict) -> None:
        """The cap is of the wedge and the planar failure: grey with its reason without them (B6)."""

        applies = not found or any(default_cap(key) is not None for key in found)
        reason = "" if applies else tr("Only for the wedge and the planar failure: the search of the toppling has its own "
                                       "limit")
        self.cap_box.setEnabled(applies)
        self.cap_box.setToolTip(reason)
        self.cap.setEnabled(applies and self.cap_box.isChecked())
        self.cap.setToolTip(reason)

    def refresh(self, *_args) -> None:
        found = self.summaries()
        self._gate(found)
        rows = self.rows(found) if found else []
        self.table.clear()
        self.table.setColumnCount(len(found))
        self.table.setRowCount(len(rows))
        self.table.setHorizontalHeaderLabels([analysis_name(k) for k in found])
        self.table.setVerticalHeaderLabels([name for name, _ in rows])
        for row, (_name, texts) in enumerate(rows):
            for column, text in enumerate(texts):
                item = QTableWidgetItem(text)
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                self.table.setItem(row, column, item)
        notes = []
        if not found:
            notes.append(tr("There is no probabilistic result of the model: compute it first"))
        elif any(s.get("no_variables") for s in found.values()):
            notes.append(tr("No datum has a distribution that varies: every sample is the deterministic model"))
        notes.append(tr("The blocks generated are every combination of joints of every sample. With a cap, the greater "
                        "factors of safety and those of the blocks stable without limit count as the cap in the mean, "
                        "the deviation, the maximum and the reliability indices; without it, the latter are left out. "
                        "The probabilities do not change."))
        if any(s.get("by_combination") for s in found.values()):  # R03-03, RF-6
            notes.append(tr("With a basal joint, a pair of joints may form several wedges: it counts once per sample, with "
                            "the least of their factors of safety, and so fails once however many of them do."))
        self.note.setText("\n".join(notes))

    def text(self) -> str:
        lines = ["\t".join([""] + [self.table.horizontalHeaderItem(c).text() for c in range(self.table.columnCount())])]
        for row in range(self.table.rowCount()):
            cells = [self.table.verticalHeaderItem(row).text()]
            cells += [self.table.item(row, c).text() for c in range(self.table.columnCount())]
            lines.append("\t".join(cells))
        return "\n".join(lines)

    def copy(self) -> None:
        QGuiApplication.clipboard().setText(self.text())
