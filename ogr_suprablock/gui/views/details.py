# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The details of the block in view and the legend (spec 010, RF-17, RF-18).

The details: every datum of the block in a table (name, value, unit) with a filter by text, and what in it is
favourable (B11), where the angle of Barton-Bandis passes 70° (R01-04, RF-2), whether the tension crack does not
reach the block (R01-34, RF-2) and whether the shear strength includes the waviness (review R01-27, RF-4). The legend:
the toppling modes with their colours and letters, the failure modes of the bolts with their colours and the scale of
the water pressure, chosen with a selector; each part says when it does not apply.
"""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ogr_ui.columns import fit_columns
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color

from ogr_suprablock.gui.views.common import BOLT_COLOURS, MODE_COLOURS, bolt_mode_name, mode_letter, mode_name

def favourable_text(keys) -> str:
    # the names of every key the results give (spec 016, decision 12: the support's were left untranslated)
    from ogr_suprablock.api.ops.results import favourable_names

    found = favourable_names(keys, tr)
    return tr("Favourable to the block: {items}").format(items=", ".join(found)) if found else ""


class DetailsPanel(QWidget):
    """«Result Details» (RF-17)."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("result_details")
        self.heading = QLabel()
        self.heading.setWordWrap(True)
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._filter)
        self.table = QTableWidget(0, 3)
        self.table.verticalHeader().hide()
        fit_columns(self.table, elastic=(0,))  # R01-14: the name takes the room left, the unit only its own
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.favourable = QLabel()
        self.favourable.setWordWrap(True)
        # R01-04, RF-2: the joints whose angle of Barton-Bandis passes 70°, limited or not
        self.angle_limit = QLabel()
        self.angle_limit.setWordWrap(True)
        self.angle_limit.hide()
        # R01-34, RF-2: the tension crack does not reach the block, computed without it
        self.crack_note = QLabel()
        self.crack_note.setObjectName("crack_note")
        self.crack_note.setWordWrap(True)
        self.crack_note.hide()
        # review R01-27, RF-4: the shear strength includes the waviness of the faces in contact
        self.waviness_note = QLabel()
        self.waviness_note.setObjectName("waviness_note")
        self.waviness_note.setWordWrap(True)
        self.waviness_note.hide()
        # review R01-28, RF-2: at the lower limit of the toppling, which block fails, how and why
        self.lower_limit_note = QLabel()
        self.lower_limit_note.setObjectName("lower_limit_note")
        self.lower_limit_note.setWordWrap(True)
        self.lower_limit_note.hide()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.addWidget(self.heading)
        layout.addWidget(self.search)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.favourable)
        layout.addWidget(self.angle_limit)
        layout.addWidget(self.crack_note)
        layout.addWidget(self.waviness_note)
        layout.addWidget(self.lower_limit_note)
        self.retranslate()

    def retranslate(self) -> None:
        self.search.setPlaceholderText(tr("Filter by name…"))
        self.table.setHorizontalHeaderLabels([tr("Name"), tr("Value"), tr("Unit")])

    def set_details(self, details: dict | None, heading: str = "") -> None:
        self.heading.setText(heading)
        items = details["items"] if details else []
        self.table.setRowCount(len(items))
        for row, item in enumerate(items):
            for col, text in enumerate((item["name"], item["text"], item["unit"])):
                cell = QTableWidgetItem(text)
                if col == 0 and item.get("note"):  # review R01-27, RF-3: what the value includes
                    cell.setToolTip(item["note"])
                if col == 1:
                    cell.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, col, cell)
        self.favourable.setText(favourable_text(details.get("favourable", ())) if details else "")
        self.favourable.setVisible(bool(self.favourable.text()))
        self.angle_limit.setText(details.get("angle_limit", "") if details else "")
        self.angle_limit.setVisible(bool(self.angle_limit.text()))
        self.crack_note.setText(details.get("crack_note", "") if details else "")
        self.crack_note.setVisible(bool(self.crack_note.text()))
        self.waviness_note.setText(details.get("waviness_note", "") if details else "")
        self.waviness_note.setVisible(bool(self.waviness_note.text()))
        self.lower_limit_note.setText(details.get("lower_limit_note", "") if details else "")
        self.lower_limit_note.setVisible(bool(self.lower_limit_note.text()))
        self._filter(self.search.text())

    def _filter(self, text: str) -> None:
        wanted = text.strip().lower()
        for row in range(self.table.rowCount()):
            name = self.table.item(row, 0).text().lower() if self.table.item(row, 0) else ""
            self.table.setRowHidden(row, bool(wanted) and wanted not in name)

    def visible_names(self) -> list[str]:
        return [self.table.item(r, 0).text() for r in range(self.table.rowCount()) if not self.table.isRowHidden(r)]


class _Swatches(QWidget):
    """Rows of a colour, a letter and a name."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.rows: list[tuple[str, str, str]] = []
        self.note = ""

    def set_rows(self, rows, note: str = "") -> None:
        self.rows = list(rows)
        self.note = note
        self.setMinimumHeight(18 * (len(self.rows) + (1 if note else 0)) + 4)
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt API)
        painter = QPainter(self)
        ink = QColor(theme_color("ink"))
        y = 2.0
        for colour, letter, name in self.rows:
            painter.setPen(QPen(ink, 1))
            painter.setBrush(QColor(colour))
            painter.drawRect(QRectF(2, y + 2, 22, 13))
            painter.setPen(QColor("#000000"))
            painter.drawText(QRectF(2, y + 2, 22, 13), Qt.AlignmentFlag.AlignCenter, letter)
            painter.setPen(ink)
            painter.drawText(QRectF(30, y, self.width() - 32, 18), Qt.AlignmentFlag.AlignVCenter, name)
            y += 18.0
        if self.note:
            painter.setPen(QColor(theme_color("muted")))
            painter.drawText(QRectF(2, y, self.width() - 4, 18), Qt.AlignmentFlag.AlignVCenter, self.note)
        painter.end()


class LegendPanel(QWidget):
    """The legend with its selector (RF-18)."""

    PARTS = ("all", "toppling", "bolts", "water")

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("legend")
        self.selector = QComboBox()
        self.selector.currentIndexChanged.connect(self._show)
        self.titles = {key: QLabel() for key in ("toppling", "bolts", "water")}
        self.toppling = _Swatches()
        self.bolts = _Swatches()
        from ogr_ui.widgets.legend import ColourScaleLegend

        self.water = ColourScaleLegend()
        self.water_note = QLabel()
        self.water_note.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.addWidget(self.selector)
        for key, widget in (("toppling", self.toppling), ("bolts", self.bolts)):
            layout.addWidget(self.titles[key])
            layout.addWidget(widget)
        layout.addWidget(self.titles["water"])
        layout.addWidget(self.water_note)
        layout.addWidget(self.water, 1)
        layout.addStretch(0)
        self._water_on = False
        self.retranslate()

    def retranslate(self) -> None:
        current = self.selector.currentData()
        self.selector.blockSignals(True)
        self.selector.clear()
        for key, text in (("all", tr("All")), ("toppling", tr("Toppling")), ("bolts", tr("Bolt Force")),
                          ("water", tr("Water Pressure"))):
            self.selector.addItem(text, key)
        self.selector.setCurrentIndex(max(0, self.selector.findData(current)))
        self.selector.blockSignals(False)
        self.titles["toppling"].setText(tr("Toppling modes"))
        self.titles["bolts"].setText(tr("Failure modes of the bolts"))
        self.titles["water"].setText(tr("Water pressure"))
        self._show()

    def set_legend(self, display, toppling: bool, bolts: bool, water: tuple | None, dry: bool,
                   flexure: bool = False) -> None:
        """``toppling``: there are toppling blocks; ``bolts``: the block in view has bolts; ``water``: (settings,
        title) of the contours shown, or None; ``flexure``: the toppling is the block flexure, whose columns bend or
        shear (spec 018, RF-12)."""

        self._water_on = water is not None
        colours = display["colours"]
        note = "" if toppling else tr("No toppling block in view")
        self.toppling.set_rows([(colours[MODE_COLOURS[m]], mode_letter(m), mode_name(m))
                                for m in ("stable", "toppling", "sliding") + (("flexural", "shearing") if flexure
                                                                              else ())], note)
        note = "" if bolts else tr("No bolt in the block in view")
        self.bolts.set_rows([(BOLT_COLOURS[k], "", bolt_mode_name(k))
                             for k in ("pullout", "tensile", "compression", "stripping", "shear", "simple_force",
                                       "user_defined")], note)
        if water is not None:
            settings, title = water
            self.water.configure(settings.vmin, settings.vmax, settings.colour_for, title=title,
                                 steps=max(1, settings.intervals), decimals=settings.decimals)
            self.water_note.setText("")
        else:
            self.water_note.setText(tr("The model is dry") if dry else tr("Show the water contours to see it"))
        self._show()

    def _show(self) -> None:
        part = self.selector.currentData() or "all"
        for key, widgets in (("toppling", (self.toppling,)), ("bolts", (self.bolts,)),
                             ("water", (self.water_note,))):
            shown = part in ("all", key)
            self.titles[key].setVisible(shown)
            for widget in widgets:
                widget.setVisible(shown)
        self.water.setVisible(part in ("all", "water") and self._water_on)
