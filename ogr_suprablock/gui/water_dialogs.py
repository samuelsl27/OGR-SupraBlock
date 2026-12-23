# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The water in the window (spec 007, RF-13, RF-18 to RF-23; plan, «Ventana»).

- :class:`WaterEditor`, the page «Water Parameters» of «Slope > Properties…»: the ponded water, the method of the
  groundwater with its data (the percent filled and the place of the peak of «percent filled», review R01-30, RF-7),
  and the water of the tension crack. The data a method does not use are off and say why
  (B6); with the ponded water in the joints (review R02-10) its unit weight and the box of the crack are used with any
  method, and the place of the peak is not; the numbers are ``ValueBox`` of OGR-CoreBlock 016 in the units of the project, with the ranges of the core
  (``core.water.model.FIELDS``), checked while they are written (B8).
- :class:`JointWaterPage`, the page «Water Parameters» of each joint property in the common editor of OGR-CoreBlock
  016a (``add_page``): «Apply groundwater» and its pressure, which only the custom pressure uses.
- :class:`PhreaticSurfaceEditor`, the table of the coordinates of the phreatic surface, with rows that are added and
  deleted, paste and import from a text or CSV file; put in the ``EditorDialog`` of OGR-CoreBlock 016.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import replace

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ogr_coreblock.ui.editors.fields import ValueBox
from ogr_coreblock.units import Quantity
from ogr_ui.columns import fit_columns
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from ogr_suprablock.core.messages import ProjectError, Said, say
from ogr_suprablock.core.water.model import (
    CRACK_BASE,
    CUSTOM_PRESSURE,
    DRY,
    ELEVATION,
    METHODS,
    MID_HEIGHT,
    PEAKS,
    PERCENT_FILLED,
    TOE,
    WATER_SURFACE,
    check_surface,
    field_of,
)
from ogr_suprablock.core.water.section import WATER
from ogr_suprablock.gui import analysis_off

QUANTITIES = {"coordinate": Quantity.COORDINATE, "unit_weight": Quantity.UNIT_WEIGHT, "stress": Quantity.STRESS,
              "": Quantity.DIMENSIONLESS}
#: the English names of the methods (texts of the interface, RF-1), in the order of ``METHODS``
METHOD_NAMES = {DRY: "Dry", ELEVATION: "Elevation", WATER_SURFACE: "Water surface", CUSTOM_PRESSURE: "Custom pressure",
                PERCENT_FILLED: "Percent filled"}
#: the English names of the places of the peak of «percent filled» (review R01-30, RF-2), in the order of ``PEAKS``
PEAK_NAMES = {MID_HEIGHT: "At mid-height", TOE: "At the toe", CRACK_BASE: "At the base of the tension crack"}


def _heading(text: str) -> QLabel:
    label = QLabel(text)
    font = label.font()
    font.setBold(True)
    label.setFont(font)
    return label


def _enable(widget: QWidget, on: bool, reason: str) -> None:
    """Enable ``widget``, or disable it saying why (B6): in its tip and in the status bar."""

    widget.setEnabled(on)
    text = "" if on else reason
    widget.setProperty("disabled_reason", text)
    widget.setToolTip(text)
    widget.setStatusTip(text)


def _box(group: str, name: str, units, value: float) -> ValueBox:
    rule = field_of(group, name).rule
    box = ValueBox(quantity=QUANTITIES[field_of(group, name).quantity], units=units, minimum=rule.low,
                   maximum=rule.high, include_minimum=rule.include_low, include_maximum=rule.include_high)
    box.set_internal(value)
    box.setObjectName(f"{group}.{name}")
    return box


def text_of(said: Said) -> str:
    return said.render(tr)


# ------------------------------------------------------------ the water of the slope (RF-13, RF-22)

#: the width at which the note of the water reserves its height before it is laid out (R01-15, RF-4): narrower than
#: the field of the smallest dialog (480 px less its margins and the column of the labels, in either language)
NOTE_FIRST_WIDTH = 200


class WaterEditor(QWidget):
    """«Water Parameters» of the slope. ``water`` is what ``slope_get`` gives (written, internal units), ``units`` the
    project's :class:`Units` and ``crack`` whether the slope has a tension crack. In a probabilistic analysis the
    elevations and Hu have the buttons of their distributions (spec 012, RF-2). ``crack_used``: whether an analysis
    that uses the crack (the wedge or the planar failure) is on; if not, its water is grey saying so (review R01-40,
    RF-1)."""

    changed = Signal()

    def __init__(self, water: dict, units, crack: bool = True, parent=None, probabilistic: bool = False,
                 crack_used: bool = True) -> None:
        super().__init__(parent)
        self.units = units
        self.water = WATER.read(water, "water")
        self.crack = crack
        self.crack_used = crack_used
        self.probabilistic = probabilistic
        #: key → the button of the distribution of that datum (spec 012)
        self.distributions: dict = {}
        self.boxes: dict[str, ValueBox] = {}
        self.labels: dict[str, str] = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        layout.addWidget(_heading(tr("Ponded water")))
        form = QFormLayout()
        layout.addLayout(form)
        self.ponded = QCheckBox(tr("Apply ponded water"))
        self.ponded.setObjectName("ponded.apply")
        self.ponded.setChecked(self.water.ponded.apply)
        self.ponded.toggled.connect(self._changed)
        form.addRow("", self.ponded)
        self._number(form, "ponded", "elevation", tr("Ponded water elevation"), self.water.ponded.elevation)
        self._number(form, "ponded", "unit_weight", tr("Ponded water unit weight"), self.water.ponded.unit_weight)
        self.enters = QCheckBox(tr("The ponded water enters the joints"))  # review R02-10, RF-1
        self.enters.setObjectName("ponded.enters_joints")
        self.enters.setChecked(self.water.ponded.enters_joints)
        self.enters.toggled.connect(self._changed)
        form.addRow("", self.enters)

        layout.addSpacing(6)
        layout.addWidget(_heading(tr("Groundwater")))
        form = QFormLayout()
        layout.addLayout(form)
        self.method = QComboBox()
        self.method.setObjectName("groundwater.method")
        for key in METHODS:
            self.method.addItem(tr(METHOD_NAMES[key]), key)  # translated text, value in itemData
        self.method.setCurrentIndex(METHODS.index(self.water.groundwater.method))
        self.method.currentIndexChanged.connect(self._changed)
        form.addRow(tr("Groundwater method"), self.method)
        groundwater = self.water.groundwater
        self._number(form, "groundwater", "elevation", tr("Groundwater elevation"), groundwater.elevation)
        self._number(form, "groundwater", "unit_weight", tr("Water unit weight"), groundwater.unit_weight)
        self._number(form, "groundwater", "hu", tr("Hu"), groundwater.hu)
        # «percent filled» (review R01-30, RF-7): the percent and where the pressure is largest
        self._number(form, "groundwater", "percent", tr("Percent filled (%)"), groundwater.percent)
        self.peak = QComboBox()
        self.peak.setObjectName("groundwater.peak")
        for key in PEAKS:
            self.peak.addItem(tr(PEAK_NAMES[key]), key)  # translated text, value in itemData
        self.peak.setCurrentIndex(PEAKS.index(groundwater.peak))
        self.peak.currentIndexChanged.connect(self._changed)
        form.addRow(tr("Peak pressure"), self.peak)
        #: what the phreatic surface is, and its absence said (RF-13)
        self.surface_note = QLabel()
        self.surface_note.setObjectName("surface_note")
        self.surface_note.setWordWrap(True)
        # review R01-15, RF-4: the note keeps the height of the tallest thing it can say, so that a change of method
        # does not make the dialog grow and move its buttons; measured at the width it has
        self.surface_note.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.surface_note.installEventFilter(self)
        form.addRow("", self.surface_note)

        layout.addSpacing(6)
        layout.addWidget(_heading(tr("Tension crack water")))
        form = QFormLayout()
        layout.addLayout(form)
        self.crack_apply = QCheckBox(tr("Apply groundwater"))
        self.crack_apply.setObjectName("tension_crack.apply")
        self.crack_apply.setChecked(self.water.tension_crack.apply)
        self.crack_apply.toggled.connect(self._changed)
        form.addRow("", self.crack_apply)
        self._number(form, "tension_crack", "pressure", tr("Tension crack pressure"), self.water.tension_crack.pressure)
        layout.addStretch(1)
        self._update()
        # R01-15, RF-4: before the page has a width (it is laid out when its tab is first chosen, after the dialog
        # has taken its size), the note reserves its tallest text at a width narrower than it will have: the dialog
        # opens with room for it, and the exact height, smaller, never makes it grow
        self._reserve_note(NOTE_FIRST_WIDTH)

    def _number(self, form: QFormLayout, group: str, name: str, label: str, value: float) -> None:
        box = _box(group, name, self.units, value)
        box.valueChanged.connect(self._changed)
        box.reason_changed.connect(self._changed)
        key = f"{group}.{name}"
        self.boxes[key] = box
        self.labels[key] = label
        from ogr_suprablock.core.water.model import DISTRIBUTED

        if self.probabilistic and key in DISTRIBUTED:  # spec 012, RF-2
            from ogr_suprablock.core.probabilistic.distribution import of
            from ogr_suprablock.gui.probabilistic.distribution import beside

            row, button = beside(box, key, QUANTITIES[field_of(group, name).quantity], self.units,
                                 of(self.water.distributions, key), lambda label=label: label)
            button.changed.connect(self.changed)
            self.distributions[key] = button
            form.addRow(label, row)
            return
        form.addRow(label, box)

    def enters_joints(self) -> bool:
        """Whether the ponded water is applied and enters the joints (review R02-10)."""

        return self.ponded.isChecked() and self.enters.isChecked()

    def method_key(self) -> str:
        return self.method.currentData()

    def _changed(self, *_args) -> None:
        self._update()
        self.changed.emit()

    def _update(self) -> None:
        """The data the method and the boxes do not use are off and say why (B6, RF-22); the note says the surface
        (RF-13)."""

        method = self.method_key()
        ponded = self.ponded.isChecked()
        for key in ("ponded.elevation", "ponded.unit_weight"):
            _enable(self.boxes[key], ponded, tr("Tick «Apply ponded water» to give its elevation and unit weight"))
        _enable(self.enters, ponded, tr("Tick «Apply ponded water» to let it into the joints"))
        if ponded:  # review R02-10: what it does, where it is chosen
            self.enters.setToolTip(tr("The joints of the wedge and the planar failure take the larger of the pressure of "
                                      "the ponded water, with the unit weight of the groundwater, and that of the "
                                      "groundwater method. Off, the faces of the slope are impermeable and the ponded "
                                      "water only pushes on them. The toppling does not change."))
        enters = self.enters_joints()
        _enable(self.boxes["groundwater.elevation"], method == ELEVATION, tr("Only the method «Elevation» uses it"))
        used = method in (ELEVATION, WATER_SURFACE, PERCENT_FILLED)
        for key in ("groundwater.unit_weight", "groundwater.hu"):
            _enable(self.boxes[key], used or (enters and key == "groundwater.unit_weight"),
                    tr("Only the methods «Elevation», «Water surface» and «Percent filled» use it"))
        for widget in (self.boxes["groundwater.percent"], self.peak):  # review R01-30, RF-7
            _enable(widget, method == PERCENT_FILLED, tr("Only the method «Percent filled» uses it"))
        if enters and method == PERCENT_FILLED:  # review R02-10, RF-3
            _enable(self.peak, False, tr("Not used while the ponded water enters the joints: the pressure is that of the "
                                         "depth under the surface of the water"))
        if not self.crack_used or not self.crack:
            if not self.crack_used:  # review R01-40, RF-1: the analyses first, then the crack
                reason = analysis_off.reason("wedge", "planar")
            else:
                reason = tr("The slope has no tension crack: define it in «Slope > Geometry…»")
            _enable(self.crack_apply, False, reason)
            _enable(self.boxes["tension_crack.pressure"], False, reason)
        else:
            _enable(self.crack_apply, method != DRY or enters, tr("Choose a groundwater method to bring it to the crack"))
            _enable(self.boxes["tension_crack.pressure"], method == CUSTOM_PRESSURE and self.crack_apply.isChecked(),
                    tr("Only the method «Custom pressure» uses it, with «Apply groundwater» ticked"))
        text, role = self._note(method)
        # R01-15, RF-4: the note is never hidden (a hidden row of the form gives its height back): it goes empty
        self.surface_note.setText(text)
        self.surface_note.setStyleSheet(f"color: {theme_color(role)};" if role else "")

    def _note_texts(self) -> dict[str, tuple[str, str]]:
        """Everything the note under the method can say: text and colour role (RF-13; review R01-30, RF-3)."""

        return {"percent_no_crack": (text_of(say("water.percent_no_crack")), "error"),
                "percent": (text_of(say("water.percent_toppling")), "muted"),
                "percent_enters": (text_of(say("water.enters_percent")), "muted"),  # review R02-10, RF-3
                "missing_ponded": (text_of(say("water.no_surface_ponded")), "error"),
                "missing": (tr("Missing phreatic surface: the joints are computed dry. Add it with «Slope > Add "
                               "Phreatic Surface…»."), "error"),
                "surface": (tr("Phreatic surface of {count} points: edit it with «Slope > Edit Phreatic "
                               "Surface…»").format(count=len(self.water.phreatic_surface)), "muted"),
                # review R01-18, RF-4: a surface this method leaves out of the calculation
                "unused": (tr("Phreatic surface of {count} points: only the method «Water surface» uses "
                              "it").format(count=len(self.water.phreatic_surface)), "muted"),
                "none": ("", "")}

    def _note(self, method: str) -> tuple[str, str]:
        texts = self._note_texts()
        if self.enters_joints():  # review R02-10
            if method == PERCENT_FILLED:
                return texts["percent_enters"]
            if method == WATER_SURFACE and len(self.water.phreatic_surface) < 2:
                return texts["missing_ponded"]
        if method == PERCENT_FILLED:  # review R01-30, RF-3: what it leaves dry
            missing = self.peak.currentData() == CRACK_BASE and not self.crack
            return texts["percent_no_crack" if missing else "percent"]
        if method != WATER_SURFACE:
            return texts["unused" if len(self.water.phreatic_surface) >= 2 else "none"]
        return texts["missing" if len(self.water.phreatic_surface) < 2 else "surface"]

    def _reserve_note(self, width: int | None = None) -> None:
        """R01-15, RF-4: the least height of the note, that of its tallest text at ``width`` (by default the width it
        has, once it is laid out)."""

        note = self.surface_note
        if width is None:
            if not note.testAttribute(Qt.WidgetAttribute.WA_Resized) or not self.isVisible():
                return
            width = note.width()
        if width <= 0:
            return
        note.ensurePolished()
        # measured with the note itself (its font, its style sheet), its text put back after
        shown = note.text()
        tallest = 0
        for text, _role in self._note_texts().values():
            note.setText(text or " ")
            tallest = max(tallest, note.heightForWidth(width))
        note.setText(shown)
        if tallest != note.minimumHeight():
            note.setMinimumHeight(tallest)

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt API)
        if watched is self.surface_note and event.type() in (QEvent.Type.Resize, QEvent.Type.FontChange,
                                                             QEvent.Type.StyleChange):
            self._reserve_note()
        return super().eventFilter(watched, event)

    def values(self) -> dict:
        """The water as ``slope_properties_set`` takes it (internal units; the surface has its own operations)."""

        out = {"ponded": {"apply": self.ponded.isChecked(), "enters_joints": self.enters.isChecked()},
               "groundwater": {"method": self.method_key(), "peak": self.peak.currentData()},
               "tension_crack": {"apply": self.crack_apply.isChecked()}}
        for key, box in self.boxes.items():
            group, _, name = key.partition(".")
            out[group][name] = box.internal_value()
        return out

    def invalid_reason(self) -> str:
        for key, box in self.boxes.items():
            reason = box.invalid_reason()
            if reason:
                return tr("{field}: {reason}").format(field=self.labels[key], reason=reason)
        try:
            WATER.merged(self.water, self.values(), "water")
        except ProjectError as error:
            return text_of(error.said)
        return ""

    def set_units(self, units) -> None:
        self.units = units
        for box in self.boxes.values():
            box.set_units(units)
        for button in self.distributions.values():
            button.set_units(units)


# ------------------------------------------------------------ the water of a joint property (RF-23)


class JointWaterPage(QWidget):
    """«Water Parameters» of a joint property in the common editor (OGR-CoreBlock 016a, ``add_page``). It keeps
    ``{"water": {"apply", "pressure"}}`` in the ``extra`` of the property; ``method`` is the groundwater method of the
    project, which says whether the pressure is used."""

    changed = Signal()

    def __init__(self, units, method: str, parent=None) -> None:
        super().__init__(parent)
        self.method = method
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.apply = QCheckBox(tr("Apply groundwater"))
        self.apply.setObjectName("water.apply")
        self.apply.setChecked(True)
        self.apply.toggled.connect(self._changed)
        form.addRow("", self.apply)
        self.pressure = _box("tension_crack", "pressure", units, 0.0)  # the same range: a pressure from 0
        self.pressure.setObjectName("water.pressure")
        self.pressure.valueChanged.connect(self._changed)
        self.pressure.reason_changed.connect(self._changed)
        form.addRow(tr("Joint water pressure"), self.pressure)
        note = QLabel(tr("The groundwater method of the project is chosen in «Slope > Properties…»."))
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {theme_color('muted')};")
        layout.addWidget(note)
        layout.addStretch(1)
        self._loading = False
        self._update()

    def title(self) -> str:
        return tr("Water Parameters")

    def _changed(self, *_args) -> None:
        self._update()
        if not self._loading:
            self.changed.emit()

    def _update(self) -> None:
        if self.method != CUSTOM_PRESSURE:
            _enable(self.pressure, False, tr("Only the groundwater method «Custom pressure» uses it"))
        else:
            _enable(self.pressure, self.apply.isChecked(), tr("Tick «Apply groundwater» to give the pressure"))

    def load(self, prop) -> None:
        water = dict(prop.extra.get("water") or {"apply": True, "pressure": 0.0})
        self._loading = True
        self.apply.setChecked(bool(water["apply"]))
        self.pressure.set_internal(float(water["pressure"]))
        self._loading = False
        self._update()

    def store(self, prop):
        water = {"apply": self.apply.isChecked(), "pressure": self.pressure.internal_value()}
        return replace(prop, extra={**dict(prop.extra), "water": water})

    def invalid_reason(self) -> str:
        reason = self.pressure.invalid_reason()
        return tr("{field}: {reason}").format(field=tr("Joint water pressure"), reason=reason) if reason else ""

    def set_units(self, units) -> None:
        self.pressure.set_units(units)


# ------------------------------------------------------------ the phreatic surface (RF-18, RF-19)


_NUMBER = re.compile(r"[-+]?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[eE][-+]?\d+)?")


def read_points(text: str) -> list[tuple[float, float]]:
    """The points (x, z) of a text: one per line, two numbers separated by a tab, a semicolon, a comma or spaces (a
    comma is the decimal mark only between digits when the line has another separator); lines without two numbers,
    such as a header, are skipped."""

    points = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if "\t" in line or ";" in line:
            fields = [f.strip().replace(",", ".") for f in re.split(r"[\t;]", line)]
        else:
            fields = next(csv.reader(io.StringIO(line))) if "," in line and " " not in line else line.split()
        numbers = []
        for field in fields:
            field = field.strip()
            if _NUMBER.fullmatch(field):
                numbers.append(float(field.replace(",", ".")))
        if len(numbers) >= 2:
            points.append((numbers[0], numbers[1]))
    return points


class PhreaticSurfaceEditor(QWidget):
    """The table of the points of the phreatic surface (RF-19): x behind the origin, perpendicular to the crest, and
    z from the origin's elevation, in the length unit of the project; rows added and deleted, paste (Ctrl+V) and
    import from a text or CSV file; :meth:`invalid_reason` says the first bad point (RF-3, B8)."""

    changed = Signal()

    def __init__(self, points, units, parent=None) -> None:
        super().__init__(parent)
        self.units = units
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        note = QLabel(tr("x: horizontal distance behind the origin, perpendicular to the crest (negative in front of "
                         "it); z: elevation from the origin's. Beyond its first and last points the surface goes on "
                         "horizontally."))
        note.setWordWrap(True)
        layout.addWidget(note)
        self.table = QTableWidget(0, 2)
        self.table.setObjectName("surface_table")
        fit_columns(self.table)  # R01-14: both columns whole, sharing the room left
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.itemChanged.connect(self._edited)
        layout.addWidget(self.table, 1)
        row = QHBoxLayout()
        self.add_button = QPushButton(tr("Add Row"))
        self.add_button.clicked.connect(self.add_row)
        self.delete_button = QPushButton(tr("Delete Row"))
        self.delete_button.clicked.connect(self.delete_rows)
        self.paste_button = QPushButton(tr("Paste"))
        self.paste_button.clicked.connect(self.paste)
        self.import_button = QPushButton(tr("Import…"))
        self.import_button.clicked.connect(self.import_file)
        for button in (self.add_button, self.delete_button, self.paste_button, self.import_button):
            row.addWidget(button)
        row.addStretch(1)
        layout.addLayout(row)
        self.reason = QLabel()
        self.reason.setObjectName("surface_reason")
        self.reason.setWordWrap(True)
        self.reason.setStyleSheet(f"color: {theme_color('error')};")
        layout.addWidget(self.reason)
        QShortcut(QKeySequence.StandardKey.Paste, self.table, self.paste,
                  context=Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._filling = False
        self._headers()
        self.set_points(points)

    def _headers(self) -> None:
        symbol = self.units.symbol(Quantity.COORDINATE)
        self.table.setHorizontalHeaderLabels([tr("x ({unit})").format(unit=symbol),
                                              tr("z ({unit})").format(unit=symbol)])

    # ---- the rows
    def set_points(self, points) -> None:
        """The table with ``points`` (x, z) in internal units."""

        self._filling = True
        self.table.setRowCount(0)
        for x, z in points:
            self._append(x, z)
        self._filling = False
        self._edited()

    def _cell(self, value: float) -> QTableWidgetItem:
        shown = self.units.shown(value, Quantity.COORDINATE)
        item = QTableWidgetItem(f"{shown:.10g}")
        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return item

    def _append(self, x: float, z: float) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, self._cell(x))
        self.table.setItem(row, 1, self._cell(z))

    def add_row(self) -> None:
        """A row after the last point: 1 m further, at the same elevation (or the origin with none)."""

        points = self.points(strict=False)
        x, z = (points[-1][0] + 1.0, points[-1][1]) if points else (0.0, 0.0)
        self._filling = True
        self._append(x, z)
        self._filling = False
        self._edited()

    def delete_rows(self) -> None:
        rows = sorted({index.row() for index in self.table.selectedIndexes()}, reverse=True)
        if not rows and self.table.rowCount():
            rows = [self.table.rowCount() - 1]
        self._filling = True
        for row in rows:
            self.table.removeRow(row)
        self._filling = False
        self._edited()

    def paste(self) -> None:
        """The points of the clipboard (in the units of the project) replace the table."""

        self.take_text(QGuiApplication.clipboard().text())

    def take_text(self, text: str) -> None:
        points = read_points(text)
        if not points:
            self.reason.setText(tr("No pair of numbers was found to make points"))
            return
        self.set_points([(self.units.internal(x, Quantity.COORDINATE), self.units.internal(z, Quantity.COORDINATE))
                         for x, z in points])

    def import_file(self) -> None:
        from ogr_suprablock.gui import questions

        path = questions.points_file(self)
        if path:
            self.import_from(path)

    def import_from(self, path: str) -> None:
        try:
            with open(path, encoding="utf-8-sig") as handle:
                self.take_text(handle.read())
        except (OSError, UnicodeDecodeError) as error:
            self.reason.setText(tr("{name} cannot be read: {reason}").format(name=path, reason=str(error)))

    # ---- what the dialog asks
    def points(self, strict: bool = True) -> list[tuple[float, float]]:
        """The points of the table in internal units; with ``strict``, a cell that is not a number raises
        ``ValueError`` with its row."""

        out = []
        for row in range(self.table.rowCount()):
            values = []
            for column in (0, 1):
                item = self.table.item(row, column)
                text = (item.text() if item else "").strip().replace(",", ".")
                try:
                    values.append(self.units.internal(float(text), Quantity.COORDINATE))
                except ValueError:
                    if strict:
                        raise ValueError(row) from None
                    values = []
                    break
            if len(values) == 2:
                out.append((values[0], values[1]))
        return out

    def _edited(self, *_args) -> None:
        if self._filling:
            return
        self.reason.setText(self.invalid_reason())
        self.changed.emit()

    def invalid_reason(self) -> str:
        try:
            points = self.points()
        except ValueError as error:
            return tr("Row {row}: write two numbers").format(row=error.args[0] + 1)
        if len(points) < 2:
            return tr("A phreatic surface needs two points or more")
        try:
            check_surface(points, "phreatic_surface")
        except ProjectError as error:
            return text_of(error.said)
        return ""

    def values(self) -> dict:
        return {"points": [[x, z] for x, z in self.points()]}

    def set_units(self, units) -> None:
        points = self.points(strict=False)
        self.units = units
        self._headers()
        self.set_points(points)
