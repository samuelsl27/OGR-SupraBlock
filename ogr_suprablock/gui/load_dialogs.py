# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The loads in the window (spec 008, RF-4, RF-6 to RF-9, RF-11, RF-14 to RF-16, RF-22; plan, «Ventana»).

Four editors, each put in the ``EditorDialog`` of OGR-CoreBlock 016 (Apply, OK and Cancel, grey with the reason while a
datum is bad) by «Loading»:

- :class:`PressureEditor`: the pressure on the slope face and on the upper face, each with its box and the
  orientation of its force, normal to the face (review R01-25, RF-1, RF-4: the trend and plunge it uses shown off) or
  by trend and plunge;
- :class:`SeismicEditor`: the way of the direction of the seismic load and its data; both with the buttons of the
  distributions of the pressures and of the coefficients in a probabilistic analysis (R02-13, RF-3);
- :class:`PointLoadsEditor`: the table of the point loads, with rows added one or several at a time, copied, pasted and
  deleted;
- :class:`ForceApplicationEditor`: the ratio of the point of application of a sliding block in the toppling.

The numbers are ``ValueBox`` of OGR-CoreBlock 016 in the units of the project, with the ranges of the core
(``core.loads.model.FIELDS``), checked while they are written (B8). What is not used is off and says why (B6): the
data of a pressure unticked, those of the ways of the seismic load not chosen, the class of a load without a design
standard (RF-15). The choices are translated texts with their value in ``itemData``.
"""

from __future__ import annotations

import re

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QStackedWidget,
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
from ogr_suprablock.core.loads.model import (
    ACTIONS,
    DIRECTIONS,
    EFFECTS,
    FACES,
    MODELS,
    NORMAL,
    ORIENTATIONS,
    SLOPE,
    SLOPE_FACE,
    TREND_PLUNGE,
    UPPER_FACE,
    VECTOR,
    Loads,
    PointLoad,
    field_of,
)
from ogr_suprablock.core.loads.section import LOADS
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.gui import analysis_off
from ogr_suprablock.gui.water_dialogs import _enable, _heading, text_of

QUANTITIES = {"angle": Quantity.ANGLE, "stress": Quantity.STRESS, "force": Quantity.FORCE, "length": Quantity.LENGTH,
              "": Quantity.DIMENSIONLESS}
#: the English names of the choices (texts of the interface), by their values
MODEL_NAMES = {"active": "Active", "passive": "Passive"}
ACTION_NAMES = {"permanent": "Permanent", "variable": "Variable"}
EFFECT_NAMES = {"unfavourable": "Unfavourable", "favourable": "Favourable", "neutral": "Neutral"}
DIRECTION_NAMES = {SLOPE: "Slope direction / Vertical coefficient", TREND_PLUNGE: "Trend / Plunge", VECTOR: "Vector"}
FACE_NAMES = {SLOPE_FACE: "Slope", UPPER_FACE: "Upper slope"}
#: review R01-25, RF-1: the names of the bolts (``support_dialogs``)
ORIENTATION_NAMES = {NORMAL: "Normal to selected face", TREND_PLUNGE: "Trend & plunge"}
CHOICE_NAMES = {**MODEL_NAMES, **ACTION_NAMES, **EFFECT_NAMES, **DIRECTION_NAMES}


def normal_reason() -> str:
    return tr("Normal to the face: the force goes into the rock perpendicular to it; these are the trend and plunge "
              "it takes")


def no_standard_reason() -> str:
    return tr("Only with a design standard: choose it in «Analysis > Project Settings…»")


def _box(group: str, name: str, units, value: float) -> ValueBox:
    info = field_of(group, name)
    rule = info.rule
    box = ValueBox(quantity=QUANTITIES[info.quantity], units=units, minimum=rule.low, maximum=rule.high,
                   include_minimum=rule.include_low, include_maximum=rule.include_high)
    box.set_internal(value)
    box.setObjectName(f"{group}.{name}")
    return box


def _key(group: str, name: str) -> str:
    """The key of a field, ``group.name``: the object name of its widget."""

    return f"{group}.{name}"


def _combo(values, names, current: str) -> QComboBox:
    combo = QComboBox()
    for value in values:
        combo.addItem(tr(names[value]), value)  # translated text, value in itemData
    combo.setCurrentIndex(list(values).index(current))
    return combo


def cancelled_label(layout) -> QLabel:
    """Where a dialog of loads says the loads the design standard makes nil (review R01-25, RF-3)."""

    label = QLabel()
    label.setObjectName("cancelled_loads")
    label.setWordWrap(True)
    label.setStyleSheet(f"color: {theme_color('warning')};")
    label.hide()
    layout.addWidget(label)
    return label


def show_cancelled(label: QLabel, standard, loads) -> None:
    """The loads ``loads()`` gives (as the dialog has them) that ``standard`` makes nil, in ``label``."""

    from ogr_suprablock.core.loads.blocks import cancelled_loads

    said = []
    if standard is not None:
        try:
            said = cancelled_loads(loads(), standard)
        except (ProjectError, ValueError):
            said = []
    label.setText("\n".join(text_of(s) for s in said))
    label.setVisible(bool(said))


class _Editor(QWidget):
    """What the four editors share: their boxes with labels, and the first bad one said."""

    changed = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.boxes: dict[str, ValueBox] = {}
        self.labels: dict[str, str] = {}
        #: the buttons of the distributions, by the key of the datum in ``loads.distributions`` (R02-13, RF-3)
        self.distributions: dict = {}

    def _random_number(self, form: QFormLayout, key: str, group: str, name: str, label: str, value: float,
                       datum: str, probabilistic: bool) -> ValueBox:
        """A number of ``form`` that takes a distribution, that of ``datum``: with its button beside it when
        ``probabilistic`` (spec 012, RF-2; R02-13, RF-3)."""

        box = self._number(form, key, group, name, label, value, in_form=not probabilistic)
        if probabilistic:
            from ogr_suprablock.core.probabilistic.distribution import of
            from ogr_suprablock.gui.probabilistic.distribution import beside

            row, button = beside(box, datum, QUANTITIES[field_of(group, name).quantity], self.units,
                                 of(self.loads.distributions, datum), lambda: label)
            form.addRow(label, row)
            other = self.distributions.setdefault(datum, button)
            if other is not button:  # one datum shown in two pages: its two buttons say the same
                button.changed.connect(lambda: other.set_distribution(button.distribution))
                other.changed.connect(lambda: button.set_distribution(other.distribution))
            button.changed.connect(self.changed)  # last: who listens reads what the buttons say
        return box

    def _with_distributions(self, values: dict) -> dict:
        """``values`` with the distributions of the buttons; without buttons, those of the project stay."""

        if self.distributions:
            from ogr_suprablock.gui.probabilistic.distribution import written

            values["distributions"] = written(self.distributions)
        return values

    def _number(self, form: QFormLayout, key: str, group: str, name: str, label: str, value: float,
                in_form: bool = True) -> ValueBox:
        box = _box(group, name, self.units, value)
        box.setObjectName(key)
        box.valueChanged.connect(self._changed)
        box.reason_changed.connect(self._changed)
        self.boxes[key] = box
        self.labels[key] = label
        if in_form:
            form.addRow(label, box)
        return box

    def _changed(self, *_args) -> None:
        self._update()
        self.changed.emit()

    def _update(self) -> None:
        pass

    def _boxes_reason(self) -> str:
        for key, box in self.boxes.items():
            if not box.isEnabled():
                continue
            reason = box.invalid_reason()
            if reason:
                return tr("{field}: {reason}").format(field=self.labels[key], reason=reason)
        return ""

    def _merged_reason(self, changes: dict) -> str:
        try:
            LOADS.merged(self.loads, changes, "loads")
        except ProjectError as error:
            return text_of(error.said)
        return ""

    def set_units(self, units) -> None:
        self.units = units
        for box in self.boxes.values():
            box.set_units(units)
        for button in self.distributions.values():
            button.set_units(units)


# ------------------------------------------------------------ the pressures (RF-4 to RF-6, RF-15)


def pressure_of(loads: Loads, face: str):
    return loads.slope_face if face == SLOPE_FACE else loads.upper_face


class PressureEditor(_Editor):
    """«Pressure Loading»: ``loads`` is what ``loads_get`` gives (written, internal units), ``units`` the project's
    :class:`Units`, ``design`` whether the project has a design standard (RF-15) and ``normals`` the trend and plunge
    of the normal of each face that ``loads_get`` gives (review R01-25, RF-4)."""

    def __init__(self, loads: dict, units, design: bool = False, parent=None, normals: dict | None = None,
                 standard=None, probabilistic: bool = False) -> None:
        super().__init__(parent)
        self.units, self.design, self.standard = units, design, standard
        self.normals = normals or {}
        self.loads = LOADS.read(loads, "loads")
        #: the trend and plunge kept while a face is normal (review R01-25, RF-4: what it shows is the normal's)
        self.kept: dict[str, tuple[float, float]] = {}
        self.apply: dict[str, QCheckBox] = {}
        self.choices: dict[str, QComboBox] = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        layout.addLayout(row)
        for face, title in ((SLOPE_FACE, tr("Slope face")), (UPPER_FACE, tr("Upper slope face"))):
            pressure = getattr(self.loads, face)
            column = QVBoxLayout()
            row.addLayout(column)
            box = QCheckBox(title)
            box.setObjectName(_key(face, "apply"))
            box.setChecked(pressure.apply)
            box.toggled.connect(self._changed)
            self.apply[face] = box
            column.addWidget(box)
            form = QFormLayout()
            column.addLayout(form)
            orientation = _combo(ORIENTATIONS, ORIENTATION_NAMES, pressure.orientation)
            orientation.setObjectName(_key(face, "orientation"))
            orientation.currentIndexChanged.connect(lambda _i, f=face: self._oriented(f))
            self.choices[_key(face, "orientation")] = orientation
            form.addRow(tr("Orientation"), orientation)
            self._number(form, _key(face, "trend"), "pressure", "trend", tr("Trend"), pressure.trend)
            self._number(form, _key(face, "plunge"), "pressure", "plunge", tr("Plunge"), pressure.plunge)
            self._random_number(form, _key(face, "pressure"), "pressure", "pressure", tr("Pressure"),
                                pressure.pressure, _key(face, "pressure"), probabilistic)
            for name, values, names, label in (("model", MODELS, MODEL_NAMES, tr("Model")),
                                               ("action", ACTIONS, ACTION_NAMES, tr("Load action")),
                                               ("effect", EFFECTS, EFFECT_NAMES, tr("Load effect"))):
                combo = _combo(values, names, getattr(pressure, name))
                combo.setObjectName(f"{face}.{name}")
                combo.currentIndexChanged.connect(self._changed)
                self.choices[f"{face}.{name}"] = combo
                form.addRow(label, combo)
            column.addStretch(1)
        for face in self.apply:
            if pressure_of(self.loads, face).orientation == NORMAL:
                self._show_normal(face)
        note = QLabel(tr("The direction is that of the force on the face. In the toppling the pressure acts on the tops "
                         "of the blocks of each face as an external force of the block, whatever its model."))
        note.setObjectName("toppling_note")
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {theme_color('muted')};")
        layout.addWidget(note)
        self.cancelled = cancelled_label(layout)
        self._update()

    def _show_normal(self, face: str) -> None:
        """Keep the trend and plunge written and show those of the normal (review R01-25, RF-4)."""

        stored = pressure_of(self.loads, face)
        # since OGR-CoreBlock v0.1.18 a box keeps a number out of its range (review R01-29, RF-2): hidden under the
        # normal's, it would be applied unseen, so the stored one is kept instead
        self.kept[face] = tuple(stored_value if self.boxes[_key(face, name)].invalid_reason()
                                else self.boxes[_key(face, name)].internal_value()
                                for name, stored_value in (("trend", stored.trend), ("plunge", stored.plunge)))
        used = self.normals.get(face)
        if used is not None:
            self.boxes[_key(face, "trend")].set_internal(used[0])
            self.boxes[_key(face, "plunge")].set_internal(used[1])

    def _oriented(self, face: str) -> None:
        """To «normal», the normal's trend and plunge shown; to «trend and plunge», from them (RF-4)."""

        if self.choices[_key(face, "orientation")].currentData() == NORMAL:
            self._show_normal(face)
        else:
            self.kept.pop(face, None)
        self._changed()

    def _update(self) -> None:
        for face, box in self.apply.items():
            on = box.isChecked()
            reason = tr("Tick the face to give its pressure")
            normal = self.choices[_key(face, "orientation")].currentData() == NORMAL
            for name in ("trend", "plunge"):
                _enable(self.boxes[f"{face}.{name}"], on and not normal, normal_reason() if on else reason)
            _enable(self.boxes[_key(face, "pressure")], on, reason)
            _enable(self.choices[_key(face, "orientation")], on, reason)
            _enable(self.choices[_key(face, "model")], on, reason)
            for name in ("action", "effect"):
                combo = self.choices[f"{face}.{name}"]
                _enable(combo, on and self.design, no_standard_reason() if on else reason)
        if hasattr(self, "cancelled"):
            show_cancelled(self.cancelled, self.standard, lambda: LOADS.merged(self.loads, {"pressure": self._faces()},
                                                                               "loads"))

    def values(self) -> dict:
        """What ``pressure_loads_set`` takes: the pressures and, in a probabilistic analysis, their distributions."""

        return self._with_distributions(self._faces())

    def _faces(self) -> dict:
        """The pressure of each face (internal units)."""

        out = {}
        for face, box in self.apply.items():
            part = {"apply": box.isChecked()}
            for name in ("trend", "plunge", "pressure"):
                part[name] = self.boxes[f"{face}.{name}"].internal_value()
            if face in self.kept:  # normal: the trend and plunge written stay (R01-25, RF-4)
                part["trend"], part["plunge"] = self.kept[face]
            for name in ("orientation", "model", "action", "effect"):
                part[name] = self.choices[f"{face}.{name}"].currentData()
            out[face] = part
        return out

    def invalid_reason(self) -> str:
        return self._boxes_reason() or self._merged_reason({"pressure": self._faces()})


# ------------------------------------------------------------ the seismic load (RF-7 to RF-10)


class SeismicEditor(_Editor):
    """«Seismic Loading»: the way of its direction and only the data that way uses (review R01-25, RF-6), each way in a
    page of a stack, which is as high as its highest page: changing the way neither moves nor resizes the dialog
    (review R01-39)."""

    def __init__(self, loads: dict, units, parent=None, probabilistic: bool = False) -> None:
        super().__init__(parent)
        self.units = units
        self.loads = LOADS.read(loads, "loads")
        seismic = self.loads.seismic
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        form = QFormLayout()
        layout.addLayout(form)
        self.direction = _combo(DIRECTIONS, DIRECTION_NAMES, seismic.direction)
        self.direction.setObjectName("seismic.direction")
        self.direction.currentIndexChanged.connect(self._changed)
        form.addRow(tr("Direction"), self.direction)
        self.pages = QStackedWidget()
        self.pages.setObjectName("seismic_pages")
        layout.addWidget(self.pages)
        forms = {}
        for way in DIRECTIONS:
            page = QWidget()
            forms[way] = QFormLayout(page)
            forms[way].setContentsMargins(0, 0, 0, 0)
            self.pages.addWidget(page)
        self._random_number(forms[SLOPE], "horizontal", "seismic", "horizontal", tr("Horizontal coefficient"),
                            seismic.horizontal, "seismic.horizontal", probabilistic)
        self._random_number(forms[SLOPE], "vertical", "seismic", "vertical", tr("Vertical coefficient"),
                            seismic.vertical, "seismic.vertical", probabilistic)
        # the coefficient of «trend / plunge» and that of «vector» are one datum, shown in both pages
        self._random_number(forms[TREND_PLUNGE], "coefficient", "seismic", "coefficient", tr("Seismic coefficient"),
                            seismic.coefficient, "seismic.coefficient", probabilistic)
        self._number(forms[TREND_PLUNGE], "trend", "seismic", "trend", tr("Trend"), seismic.trend)
        self._number(forms[TREND_PLUNGE], "plunge", "seismic", "plunge", tr("Plunge"), seismic.plunge)
        self.vector_coefficient = self._random_number(forms[VECTOR], "vector_coefficient", "seismic", "coefficient",
                                                      tr("Seismic coefficient"), seismic.coefficient,
                                                      "seismic.coefficient", probabilistic)
        for i, (key, label) in enumerate((("vector_x", tr("Vector east")), ("vector_y", tr("Vector north")),
                                          ("vector_z", tr("Vector up")))):
            self._number(forms[VECTOR], key, "seismic", "horizontal", label, seismic.vector[i])
        self.boxes["coefficient"].valueChanged.connect(lambda *_: self._same(self.vector_coefficient, "coefficient"))
        self.vector_coefficient.valueChanged.connect(
            lambda *_: self._same(self.boxes["coefficient"], "vector_coefficient"))
        note = QLabel(tr("The seismic force on each block is the coefficient times its weight, through its centre of "
                         "gravity. Horizontal positive out of the slope and vertical positive downwards; a negative "
                         "coefficient acts the other way."))
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {theme_color('muted')};")
        layout.addWidget(note)
        layout.addStretch(1)
        self._update()

    def _same(self, box, source: str) -> None:
        """The coefficient written in one page, in the other one too."""

        value = self.boxes[source].internal_value()
        if box.internal_value() != value:
            box.blockSignals(True)
            box.set_internal(value)
            box.blockSignals(False)

    def _update(self) -> None:
        way = self.direction.currentData()
        if hasattr(self, "pages"):
            self.pages.setCurrentIndex(list(DIRECTIONS).index(way))
        # only the boxes of the page shown are checked: those of the others are off
        for key, box in self.boxes.items():
            page = SLOPE if key in ("horizontal", "vertical") else (
                TREND_PLUNGE if key in ("coefficient", "trend", "plunge") else VECTOR)
            box.setEnabled(page == way)

    def values(self) -> dict:
        """What ``seismic_load_set`` takes: the seismic load and, in a probabilistic analysis, its distributions."""

        return self._with_distributions(self._seismic())

    def _seismic(self) -> dict:
        out = {"direction": self.direction.currentData()}
        for key in ("horizontal", "vertical", "coefficient", "trend", "plunge"):
            out[key] = self.boxes[key].internal_value()
        out["vector"] = [self.boxes[k].internal_value() for k in ("vector_x", "vector_y", "vector_z")]
        return out

    def invalid_reason(self) -> str:
        return self._boxes_reason() or self._merged_reason({"seismic": self._seismic()})


# ------------------------------------------------------------ the point of application (RF-16)


#: the ratios of the point of application: field and label (a text of the interface); the last two only with the block
#: flexure toppling (spec 018, RF-4)
RATIOS = (("sliding", "Sliding block point"), ("shearing", "Shearing block point"), ("flexural", "Flex block point"))


class ForceApplicationEditor(_Editor):
    """«Point of Force Application»: the ratios of a sliding, a shearing and a flexural block above, which only the block
    flexure toppling uses (spec 018, RF-4; review R01-41, RF-5: the block toppling pushes a sliding block at the step
    and a third of its height): grey, saying why, with the block toppling, ``flexure`` False; in a probabilistic
    analysis with the buttons of their distributions (spec 012, RF-2). Only the toppling uses them: with ``toppling``
    False all three are grey with its reason, and a note says it (review R01-40, RF-1)."""

    def __init__(self, loads: dict, units, parent=None, probabilistic: bool = False, flexure: bool = False,
                 toppling: bool = True) -> None:
        super().__init__(parent)
        self.units = units
        self.loads = LOADS.read(loads, "loads")
        self.flexure = flexure
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        # review R01-40, RF-1: with the toppling off, said above the ratios (fixed while the dialog is open)
        off = analysis_off.reason("toppling")
        self.toppling_note = QLabel(off)
        self.toppling_note.setWordWrap(True)
        self.toppling_note.setStyleSheet(f"color: {theme_color('muted')};")
        self.toppling_note.setVisible(not toppling)
        layout.addWidget(self.toppling_note)
        form = QFormLayout()
        layout.addLayout(form)
        why = tr("Only the block flexure toppling uses it: choose it in «Project Settings > Toppling»")
        for name, label in RATIOS:
            box = self._number(form, name, "application", name, tr(label), getattr(self.loads.application, name),
                               in_form=not probabilistic)
            used = toppling and flexure  # R01-41, RF-5: the sliding one too
            reason = "" if used else why if toppling else off  # the toppling off first
            box.setEnabled(used)
            box.setToolTip(reason)
            box.setProperty("disabled_reason", reason)
            if probabilistic and used:  # their distributions only where they are used (spec 012, RF-2)
                from ogr_suprablock.core.probabilistic.distribution import of
                from ogr_suprablock.gui.probabilistic.distribution import beside

                key = f"application.{name}"
                row, button = beside(box, key, Quantity.DIMENSIONLESS, self.units, of(self.loads.distributions, key),
                                     lambda text=label: tr(text))
                button.changed.connect(self.changed)
                self.distributions[key] = button
                form.addRow(tr(label), row)
            elif probabilistic:
                form.addRow(tr(label), box)
        note = QLabel(tr("Block flexure toppling: the ratio of the height of the block above at which a block that "
                         "slides, shears or bends pushes the one below, from 0.5 to 1, up to the top of the one below. "
                         "A toppling block pushes at the top of the joint. In the block toppling a sliding block pushes "
                         "at the step plus a third of its height, within the joint, and these ratios are not used."))
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {theme_color('muted')};")
        layout.addWidget(note)
        layout.addStretch(1)

    def values(self) -> dict:
        out = {name: self.boxes[name].internal_value() for name, _label in RATIOS}
        if self.distributions:  # spec 012, RF-2
            from ogr_suprablock.gui.probabilistic.distribution import written

            out["distributions"] = written(self.distributions)
        return out

    def invalid_reason(self) -> str:
        return self._boxes_reason() or self._merged_reason(
            {"application": {name: self.boxes[name].internal_value() for name, _label in RATIOS}})


# ------------------------------------------------------------ the point loads (RF-11, RF-14, RF-15)

#: the columns of the table: (field, quantity) of the numbers, the choices by their field
NUMBERS = (("trend", Quantity.ANGLE), ("plunge", Quantity.ANGLE), ("magnitude", Quantity.FORCE))
HEIGHT, DISTANCE = 4, 5
#: review R01-25, RF-1: the orientation last but the note, so that the text of six columns pasted before still enters
ORIENTATION = 8
COLUMNS = ("trend", "plunge", "magnitude", "face", "height_below_crest", "distance_from_crest", "action", "effect",
           "orientation", "note")
_SPLIT = re.compile(r"[\t;]")


def default_row() -> dict:
    """A new point load as the file writes it: normal to its face (review R01-25, RF-1)."""

    return LOADS.write(Loads(point_loads=(PointLoad(orientation=NORMAL),)))["point_loads"][0]


class PointLoadsEditor(QWidget):
    """The table of the point loads (RF-11): ``loads`` as ``loads_get`` gives them, ``units`` of the project,
    ``height`` the height of the slope (m: a point below the toe is not on the slope face, RF-14) and ``design``
    whether the project has a design standard (RF-15). Each row keeps the distribution of its magnitude (spec 012, RF-2),
    and in a probabilistic analysis a last column has the button that gives it. ``normals``: the trend and plunge of the
    normal of each face (``loads_get``), which a row normal to its face shows off and keeps its own (R01-25, RF-4)."""

    changed = Signal()

    def __init__(self, loads: dict, units, height: float, design: bool = False, parent=None,
                 probabilistic: bool = False, normals: dict | None = None, standard=None) -> None:
        super().__init__(parent)
        self.units, self.height, self.design, self.standard = units, height, design, standard
        self.normals = normals or {}
        self.probabilistic = probabilistic
        self.loads = LOADS.read(loads, "loads")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        note = QLabel(tr("In the wedge and the planar failure a point load acts on every block with its face, through "
                         "its centre of gravity, as an active bolt. In the toppling it acts per metre of slope on the "
                         "stepped outline of the blocks: on the slope face, at its level (its height below the crest); "
                         "on the upper face, straight below its point (its horizontal distance from the crest)."))
        note.setWordWrap(True)
        layout.addWidget(note)
        self.table = QTableWidget(0, len(COLUMNS) + (1 if probabilistic else 0))
        self.table.setObjectName("point_loads_table")
        fit_columns(self.table)  # R01-14: every column whole, the long headers on two lines
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.itemChanged.connect(self._edited)
        layout.addWidget(self.table, 1)
        # its ten columns read whole at 1366 × 768 (B12)
        self.setMinimumWidth(1100)
        row = QHBoxLayout()
        self.add_button = QPushButton(tr("Add Row"))
        self.add_button.clicked.connect(lambda: self.add_rows(1))
        self.count = QSpinBox()
        self.count.setRange(1, 100)
        self.count.setValue(5)
        self.count.setObjectName("rows_to_add")
        self.add_many_button = QPushButton(tr("Add Rows"))
        self.add_many_button.clicked.connect(lambda: self.add_rows(self.count.value()))
        self.copy_button = QPushButton(tr("Copy"))
        self.copy_button.clicked.connect(self.copy)
        self.paste_button = QPushButton(tr("Paste"))
        self.paste_button.clicked.connect(self.paste)
        self.delete_button = QPushButton(tr("Delete Row"))
        self.delete_button.clicked.connect(self.delete_rows)
        for widget in (self.add_button, self.count, self.add_many_button, self.copy_button, self.paste_button,
                       self.delete_button):
            row.addWidget(widget)
        row.addStretch(1)
        layout.addLayout(row)
        self.reason = QLabel()
        self.reason.setObjectName("point_loads_reason")
        self.reason.setWordWrap(True)
        self.reason.setStyleSheet(f"color: {theme_color('error')};")
        layout.addWidget(self.reason)
        self.cancelled = cancelled_label(layout)
        QShortcut(QKeySequence.StandardKey.Paste, self.table, self.paste,
                  context=Qt.ShortcutContext.WidgetWithChildrenShortcut)
        QShortcut(QKeySequence.StandardKey.Copy, self.table, self.copy,
                  context=Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._filling = False
        self._headers()
        self.set_rows([LOADS.write(self.loads)["point_loads"][i] for i in range(len(self.loads.point_loads))])

    def _headers(self) -> None:
        force, length = self.units.symbol(Quantity.FORCE), self.units.symbol(Quantity.LENGTH)
        angle = self.units.symbol(Quantity.ANGLE)
        self.table.setHorizontalHeaderLabels([
            tr("Trend ({unit})").format(unit=angle), tr("Plunge ({unit})").format(unit=angle),
            tr("Force magnitude ({unit})").format(unit=force), tr("Apply to"),
            tr("Height below crest ({unit})").format(unit=length),
            tr("Horizontal distance from crest ({unit})").format(unit=length), tr("Load action"), tr("Load effect"),
            tr("Orientation"), tr("Note")] + ([tr("Magnitude distribution")] if self.probabilistic else []))

    # ---- the rows
    def _number_item(self, value: float, quantity: Quantity) -> QTableWidgetItem:
        item = QTableWidgetItem(f"{self.units.shown(value, quantity):.10g}")
        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return item

    def _append(self, data: dict) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        for column, (name, quantity) in enumerate(NUMBERS):
            self.table.setItem(row, column, self._number_item(data[name], quantity))
        # spec 012, RF-2: the distribution of the magnitude goes with its cell (and so with its row)
        self.table.item(row, 2).setData(Qt.ItemDataRole.UserRole, data.get("distribution"))
        if self.probabilistic:
            self._distribution_button(row, data.get("distribution"))
        self.table.setItem(row, HEIGHT, self._number_item(data["height_below_crest"], Quantity.LENGTH))
        self.table.setItem(row, DISTANCE, self._number_item(data["distance_from_crest"], Quantity.LENGTH))
        for column, (name, values, names) in ((3, ("face", FACES, FACE_NAMES)), (6, ("action", ACTIONS, ACTION_NAMES)),
                                              (7, ("effect", EFFECTS, EFFECT_NAMES)),
                                              (ORIENTATION, ("orientation", ORIENTATIONS, ORIENTATION_NAMES))):
            combo = _combo(values, names, data.get(name, TREND_PLUNGE))
            if column == ORIENTATION:
                combo.currentIndexChanged.connect(lambda _i, c=combo: self._oriented(c))
            else:
                combo.currentIndexChanged.connect(self._edited)
            self.table.setCellWidget(row, column, combo)
        if data.get("orientation") == NORMAL:
            self._show_normal(row)
        note = QTableWidgetItem("")
        note.setFlags(Qt.ItemFlag.ItemIsEnabled)
        self.table.setItem(row, len(COLUMNS) - 1, note)

    # ---- the orientation (review R01-25, RF-1, RF-4)
    def _show_normal(self, row: int) -> None:
        """The trend and plunge of the row kept in their cells, those of the normal of its face shown."""

        face = self.table.cellWidget(row, 3).currentData()
        used = self.normals.get(face)
        for column, (name, quantity) in enumerate(NUMBERS[:2]):
            item = self.table.item(row, column)
            if item.data(Qt.ItemDataRole.UserRole) is None:
                try:
                    kept = self.units.internal(float(item.text().replace(",", ".")), quantity)
                except ValueError:
                    kept = 0.0
                item.setData(Qt.ItemDataRole.UserRole, kept)
            if used is not None:
                item.setText(f"{self.units.shown(used[column], quantity):.10g}")

    def _oriented(self, combo) -> None:
        row = next((r for r in range(self.table.rowCount()) if self.table.cellWidget(r, ORIENTATION) is combo), None)
        if row is None or self._filling:
            return
        self._filling = True
        if combo.currentData() == NORMAL:
            self._show_normal(row)
        else:  # from the normal's trend and plunge (RF-4): the cells keep what they show
            for column in (0, 1):
                self.table.item(row, column).setData(Qt.ItemDataRole.UserRole, None)
        self._filling = False
        self._edited()

    def _distribution_button(self, row: int, written) -> None:
        from ogr_suprablock.core.probabilistic.distribution import read_optional, write_optional
        from ogr_suprablock.gui.probabilistic.distribution import DistributionButton

        def mean() -> float:
            try:
                return self.units.internal(float(self._text(self._row_of(button), 2).replace(",", ".")), Quantity.FORCE)
            except ValueError:
                return 0.0

        def applied() -> None:
            self.table.item(self._row_of(button), 2).setData(Qt.ItemDataRole.UserRole,
                                                             write_optional(button.distribution))
            self._edited()

        button = DistributionButton(f"point_loads.{row}.magnitude", Quantity.FORCE, mean, self.units,
                                    read_optional(written, "distribution"), lambda: tr("Force magnitude"))
        button.changed.connect(applied)
        self.table.setCellWidget(row, len(COLUMNS), button)

    def _row_of(self, button) -> int:
        return next(r for r in range(self.table.rowCount()) if self.table.cellWidget(r, len(COLUMNS)) is button)

    def set_rows(self, rows) -> None:
        """The table with ``rows`` as the file writes the point loads (internal units)."""

        self._filling = True
        self.table.setRowCount(0)
        for data in rows:
            self._append(data)
        self._filling = False
        self._edited()

    def add_rows(self, count: int) -> None:
        """RF-11: ``count`` rows of the default load after the last one."""

        default = default_row()
        self._filling = True
        for _ in range(count):
            self._append(default)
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

    # ---- copy and paste (RF-11)
    def copy(self) -> None:
        """The selected rows (or all) to the clipboard, one per line, tab-separated, in the units of the project."""

        QGuiApplication.clipboard().setText(self.text_of_rows())

    def text_of_rows(self) -> str:
        rows = sorted({index.row() for index in self.table.selectedIndexes()}) or range(self.table.rowCount())
        lines = []
        for row in rows:
            cells = [self._text(row, c) for c in (0, 1, 2)] + [self.table.cellWidget(row, 3).currentData()]
            cells += [self._text(row, HEIGHT), self._text(row, DISTANCE)]
            cells += [self.table.cellWidget(row, c).currentData() for c in (6, 7, ORIENTATION)]
            lines.append("\t".join(cells))
        return "\n".join(lines)

    def paste(self) -> None:
        self.take_text(QGuiApplication.clipboard().text())

    def take_text(self, text: str) -> None:
        """Rows of the text appended: per line trend, plunge and magnitude (in the units of the project), and
        optionally the face, the height below the crest, the distance from the crest, the action, the effect and the
        orientation, as :meth:`copy` writes them; lines without three numbers, such as a header, are skipped. A line
        without orientation is by trend and plunge: it gives them (review R01-25)."""

        rows = []
        for line in text.splitlines():
            fields = [f.strip() for f in (_SPLIT.split(line) if _SPLIT.search(line) else line.split())]
            try:
                numbers = [float(f.replace(",", ".")) for f in fields[:3]]
            except ValueError:
                continue
            if len(numbers) < 3:
                continue
            data = default_row()
            data["trend"] = self.units.internal(numbers[0], Quantity.ANGLE)
            data["plunge"] = self.units.internal(numbers[1], Quantity.ANGLE)
            data["magnitude"] = self.units.internal(numbers[2], Quantity.FORCE)
            rest = fields[3:]
            if rest and rest[0] in FACES:
                data["face"] = rest[0]
            for key, index in (("height_below_crest", 1), ("distance_from_crest", 2)):
                if len(rest) > index:
                    try:
                        data[key] = self.units.internal(float(rest[index].replace(",", ".")), Quantity.LENGTH)
                    except ValueError:
                        pass
            if len(rest) > 3 and rest[3] in ACTIONS:
                data["action"] = rest[3]
            if len(rest) > 4 and rest[4] in EFFECTS:
                data["effect"] = rest[4]
            data["orientation"] = rest[5] if len(rest) > 5 and rest[5] in ORIENTATIONS else TREND_PLUNGE
            rows.append(data)
        if not rows:
            self.reason.setText(tr("No row of three numbers was found to make point loads"))
            return
        self._filling = True
        for data in rows:
            self._append(data)
        self._filling = False
        self._edited()

    # ---- what the dialog asks
    def _text(self, row: int, column: int) -> str:
        item = self.table.item(row, column)
        return (item.text() if item else "").strip()

    def rows(self, strict: bool = True) -> list[dict]:
        """The point loads of the table in internal units; with ``strict`` a cell that is not a number raises
        ``ValueError`` with its row."""

        out = []
        for row in range(self.table.rowCount()):
            data = {}
            try:
                for column, (name, quantity) in enumerate(NUMBERS):
                    data[name] = self.units.internal(float(self._text(row, column).replace(",", ".")), quantity)
                for column, name in ((HEIGHT, "height_below_crest"), (DISTANCE, "distance_from_crest")):
                    data[name] = self.units.internal(float(self._text(row, column).replace(",", ".")), Quantity.LENGTH)
            except ValueError:
                if strict:
                    raise ValueError(row) from None
                continue
            for column, name in ((3, "face"), (6, "action"), (7, "effect"), (ORIENTATION, "orientation")):
                data[name] = self.table.cellWidget(row, column).currentData()
            if data["orientation"] == NORMAL:  # review R01-25, RF-4: the trend and plunge written stay
                for column, (name, _quantity) in enumerate(NUMBERS[:2]):
                    kept = self.table.item(row, column).data(Qt.ItemDataRole.UserRole)
                    if kept is not None:
                        data[name] = float(kept)
            data["distribution"] = self.table.item(row, 2).data(Qt.ItemDataRole.UserRole)  # spec 012
            out.append(data)
        return out

    def _edited(self, *_args) -> None:
        if self._filling:
            return
        self._update()
        self.reason.setText(self.invalid_reason())
        self.changed.emit()

    def _update(self) -> None:
        """The cell the face does not use, off (B6); the class without a standard, off; the note of a point off the
        slope face (RF-14)."""

        self._filling = True
        for row in range(self.table.rowCount()):
            face = self.table.cellWidget(row, 3).currentData()
            for column, used in ((HEIGHT, face == SLOPE_FACE), (DISTANCE, face == UPPER_FACE)):
                item = self.table.item(row, column)
                flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
                item.setFlags(flags | Qt.ItemFlag.ItemIsEditable if used else Qt.ItemFlag.ItemIsSelectable)
                item.setToolTip("" if used else (tr("Only a load on the slope face uses it") if column == HEIGHT
                                                 else tr("Only a load on the upper face uses it")))
            for column in (6, 7):
                _enable(self.table.cellWidget(row, column), self.design, no_standard_reason())
            normal = self.table.cellWidget(row, ORIENTATION).currentData() == NORMAL
            if normal:  # the face may have changed: the normal of the one now
                self._show_normal(row)
            for column in (0, 1):  # review R01-25, RF-4: off, showing the normal's
                item = self.table.item(row, column)
                flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
                item.setFlags(Qt.ItemFlag.ItemIsSelectable if normal else flags | Qt.ItemFlag.ItemIsEditable)
                item.setToolTip(normal_reason() if normal else "")
            note = ""
            if face == SLOPE_FACE:
                try:
                    height = self.units.internal(float(self._text(row, HEIGHT).replace(",", ".")), Quantity.LENGTH)
                except ValueError:
                    height = 0.0
                if height > self.height:
                    note = tr("Below the toe: not on the slope face; the toppling leaves it out")
            self.table.item(row, len(COLUMNS) - 1).setText(note)
        self._filling = False
        show_cancelled(self.cancelled, self.standard,
                       lambda: LOADS.merged(self.loads, {"point_loads": self.rows()}, "loads"))

    def invalid_reason(self) -> str:
        try:
            rows = self.rows()
        except ValueError as error:
            return tr("Row {row}: write numbers in trend, plunge, magnitude and the distances").format(
                row=error.args[0] + 1)
        try:
            LOADS.merged(self.loads, {"point_loads": rows}, "loads")
        except ProjectError as error:
            return text_of(error.said)
        return ""

    def values(self) -> dict:
        return {"loads": self.rows()}

    def set_units(self, units) -> None:
        rows = self.rows(strict=False)
        self.units = units
        self._headers()
        self.set_rows(rows)
