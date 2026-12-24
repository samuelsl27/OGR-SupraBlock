# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The support in the window (spec 009, RF-4, RF-7, RF-9, RF-10, RF-12, RF-15, RF-18, RF-23; plan, «Ventana»).

Four editors, each put in the ``EditorDialog`` of OGR-CoreBlock 016 (Apply, OK and Cancel, grey with the reason while a
datum is bad) by «Support»:

- :class:`BoltPropertiesPage`: the common editor of bolt properties of OGR-CoreBlock 016b, saying who uses each one (a
  property in use is not deleted), and with the bonded length as a percentage of that of each bolt (R02-17);
- :class:`BoltPatternsEditor`: the list of the bolt patterns and the data of the one chosen, with its optimization and
  its place chosen with a click (R02-17);
- :class:`SpotBoltsEditor`: the list of the spot bolts and the data of the one chosen;
- :class:`ShotcretePage`: its box and the common editor of shotcrete of OGR-CoreBlock 016b, with the note that it is
  not applied to the toppling.

The editors hold the support as the API writes it (``support_get``) and give it back the same way. The numbers are
``ValueBox`` of OGR-CoreBlock 016 in the units of the project, with the ranges of the core
(``core.support.model.FIELDS``). What is not used is off and says why (B6). The choices are translated texts with
their value in ``itemData``.
"""

from __future__ import annotations

import math

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ogr_coreblock.support import BOLT_TYPES, BoltType, EfficiencyMethod
from ogr_coreblock.ui.editors.fields import ValueBox, note_label, swatch
from ogr_coreblock.units import Quantity
from ogr_ui.i18n import tr
from ogr_suprablock.core.support.model import (
    EFFICIENCY_OF,
    FACES,
    KIND_OF,
    LAYOUTS,
    NORMAL,
    ORIENTATIONS,
    PERCENT,
    SQUARE,
    field_of,
)
from ogr_suprablock.core.support.section import SUPPORT
from ogr_suprablock.gui.water_dialogs import _enable, _heading

QUANTITIES = {"angle": Quantity.ANGLE, "stress": Quantity.STRESS, "length": Quantity.LENGTH,
              "unit_weight": Quantity.UNIT_WEIGHT, "": Quantity.DIMENSIONLESS}
#: the English names of the choices (texts of the interface), by their values
ORIENTATION_NAMES = {"normal": "Normal to selected face", "trend_plunge": "Trend & plunge"}
FACE_NAMES = {"slope_face": "Slope face", "upper_face": "Upper slope face"}
LAYOUT_NAMES = {"square": "Square", "rectangle": "Rectangle"}
CHOICE_NAMES = {**ORIENTATION_NAMES, **FACE_NAMES, **LAYOUT_NAMES}


def _users_text(patterns, spots) -> str:
    """Who uses a bolt property, in words (RF-4)."""

    if patterns and spots:
        return tr("Used by the bolt patterns {patterns} and the spot bolts {spots}").format(
            patterns=", ".join(map(str, patterns)), spots=", ".join(map(str, spots)))
    if patterns:
        return tr("Used by the bolt patterns {patterns}").format(patterns=", ".join(map(str, patterns)))
    return tr("Used by the spot bolts {spots}").format(spots=", ".join(map(str, spots)))


# ------------------------------------------------------------ the bolt properties (RF-4)


def _to_editor(data: dict):
    """A property as the API writes it, as the common editor takes it."""

    from ogr_coreblock.ui.editors.model import BoltProperty as EditorProperty

    parameters = {KIND_OF[key]: tuple(math.inf if v is None else float(v) for v in values)
                  for key, values in data["parameters"].items()}
    return EditorProperty(data["key"], data["name"], data["colour"], KIND_OF[data["kind"]], parameters,
                          tuple((float(d), float(c)) for d, c in data["table"]), bool(data["active"]),
                          bool(data["use_efficiency"]), EFFICIENCY_OF[data["efficiency"]], bool(data["use_shear"]),
                          {"bonded_percent": data["bonded_percent"]})  # R02-17


def _from_editor(item) -> dict:
    """A property of the common editor as the API takes it."""

    names = {method: key for key, method in EFFICIENCY_OF.items()}
    method = item.efficiency if item.efficiency in names else EfficiencyMethod.COSINE
    return {"key": item.key, "name": item.name, "colour": item.colour, "kind": BOLT_TYPES[BoltType(item.kind)].key,
            "parameters": {BOLT_TYPES[BoltType(kind)].key: [None if math.isinf(v) else float(v) for v in values]
                           for kind, values in item.parameters.items()},
            "table": [[float(d), float(c)] for d, c in item.table], "active": bool(item.active),
            "use_efficiency": bool(item.use_efficiency), "efficiency": names[method],
            "use_shear": bool(item.use_shear), "bonded_percent": item.extra.get("bonded_percent")}


def _properties_editor_class():
    """The common editor of bolt properties, saying who uses each one and with the bonded length of a grouted dowel as a
    percentage of that of each bolt (R02-17, RF-1; imported when first used: it brings the charts)."""

    from ogr_coreblock.ui.editors.bolts import BoltPropertiesEditor

    class Editor(BoltPropertiesEditor):
        users: dict = {}

        def kind_reason_texts(self) -> dict[str, str]:
            texts = dict(super().kind_reason_texts())
            item = self.current()
            if item is not None and item.key in self.users:
                texts["used"] = tr("{users}: give them another property first").format(
                    users=_users_text(*self.users[item.key]))
            return texts

        # ---- the bonded length in % (R02-17, RF-1): it goes in the ``extra`` of the property
        def _start(self) -> None:
            self.percent_check = QCheckBox()
            self.percent = ValueBox(units=self.units, minimum=PERCENT.low, maximum=PERCENT.high,
                                    include_minimum=PERCENT.include_low, include_maximum=PERCENT.include_high)
            self.percent.setSuffix(" %")
            self.percent.setObjectName("bonded_percent")
            self.percent.setMaximumWidth(self.percent.fontMetrics().horizontalAdvance("100.00 %") + 34)  # under the picture
            grid = next(g for g in self.detail.findChildren(QGridLayout) if g.indexOf(self.whole_length) >= 0)
            self.bonded_ways = QWidget()
            grid.replaceWidget(self.whole_length, self.bonded_ways)
            ways, given = QVBoxLayout(self.bonded_ways), QHBoxLayout()
            ways.setContentsMargins(0, 0, 0, 0)
            given.addWidget(self.percent_check)
            given.addWidget(self.percent)
            given.addStretch(1)
            ways.addWidget(self.whole_length)
            ways.addLayout(given)
            self.percent_check.toggled.connect(self._percent_chosen)
            self.whole_length.toggled.connect(self._whole_chosen)
            self.percent.valueChanged.connect(self._edited)
            self.percent.reason_changed.connect(self._reason_changed)
            super()._start()

        def _percent_chosen(self, on: bool) -> None:
            if self._loading:
                return
            if on and self.whole_length.isChecked():
                self._loading = True
                self.whole_length.setChecked(False)  # one way or the other
                self._loading = False
            self._edited()

        def _whole_chosen(self, on: bool) -> None:
            if on and not self._loading and self.percent_check.isChecked():
                self.percent_check.setChecked(False)

        def _load_parameters(self, item) -> None:
            super()._load_parameters(item)
            percent = item.extra.get("bonded_percent")
            self.percent_check.setChecked(percent is not None)
            if percent is None:  # off: the one its length in m is of the bolt of the diagram, to start from
                bonded, length = item.parameters[BoltType.GROUTED][4], self.diagram_length.internal_value()
                percent = max(round(100.0 * min(bonded / length, 1.0), 1), 0.1) if length > 0.0 else PERCENT.high
            elif item.kind == BoltType.GROUTED:
                self.whole_length.setChecked(False)
            self.percent.set_internal(percent)

        def store(self, item):
            percent = self.percent.internal_value() if self.percent_check.isChecked() else None
            return super().store(item).replace(extra={**item.extra, "bonded_percent": percent})

        def _show_kind(self, item=None) -> None:
            super()._show_kind(item)
            item = item or self.current()
            if item is None:
                return
            self.bonded_ways.setVisible(item.kind == BoltType.GROUTED)
            on = self.percent_check.isChecked()
            _enable(self.percent, on, tr("Only with the bonded length in % of the bolt length"))
            if on and item.kind == BoltType.GROUTED:
                box = self.parameter_rows["bonded_length"].box
                box.setEnabled(False)
                box.setToolTip(tr("The bonded length is given in % of the bolt length"))

        def detail_reason(self, item, current: bool) -> str:
            percent = item.extra.get("bonded_percent")
            if item.kind == BoltType.GROUTED and percent is not None:
                if current and self.percent.invalid_reason():
                    return self.percent.invalid_reason()
                if PERCENT.problem(percent, "bonded_percent") is not None:
                    return tr("The bonded length must be over 0 % and up to 100 % of the bolt length")
            return super().detail_reason(item, current)

        def _diagram(self):
            item, length = self.current(), self.diagram_length.internal_value()
            percent = item.extra.get("bonded_percent")
            if item.kind != BoltType.GROUTED or percent is None:
                return super()._diagram()
            from ogr_coreblock.support import force_diagram

            x, _result = super()._diagram()
            values = item.with_parameter("bonded_length", percent / 100.0 * length).values()
            return x, force_diagram(int(item.kind), values, length, x, item.table_array())

        def retranslate(self) -> None:
            if hasattr(self, "percent_check"):
                self.percent_check.setText(tr("In %:"))
                self.percent_check.setToolTip(tr("The bonded length of each bolt is this percentage of its own length, "
                                                 "measured from its end"))
            super().retranslate()

    return Editor


class BoltPropertiesPage(QWidget):
    """«Support > Bolt Properties…» (RF-4): the common editor of OGR-CoreBlock 016b over what ``support_get`` gives;
    :meth:`values` gives the properties as ``bolt_properties_set`` takes them."""

    changed = Signal()

    def __init__(self, got: dict, units, standard=None, parent=None) -> None:
        super().__init__(parent)
        from ogr_coreblock.design import NONE

        users = {key: (tuple(u["patterns"]), tuple(u["spot_bolts"])) for key, u in got["users"].items()
                 if u["patterns"] or u["spot_bolts"]}
        from ogr_suprablock.gui.factor_uses import FACTOR_USES

        # the tab of partial factors says what each acts on, as the dialog of standards (review R01-20, RF-2)
        self.editor = _properties_editor_class()([_to_editor(p) for p in got["support"]["bolt_properties"]],
                                                 units=units, standard=standard or NONE,
                                                 factor_uses=FACTOR_USES)
        self.editor.users = users
        self.editor.set_used(users)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.editor)
        self.editor.changed.connect(self.changed)

    def values(self) -> dict:
        return {"properties": [_from_editor(item) for item in self.editor.values()]}

    def invalid_reason(self) -> str:
        return self.editor.invalid_reason()


# ------------------------------------------------------------ shotcrete (RF-10, RF-12)


class ShotcretePage(QWidget):
    """«Support > Shotcrete…» (RF-10, RF-12): «Shotcrete applied to slope face» and the common editor of
    OGR-CoreBlock 016b (with its estimate of the strength, CSA A23.3), grey while the box is not ticked; a note that it
    is not applied to the toppling."""

    changed = Signal()

    def __init__(self, got: dict, units, parent=None) -> None:
        super().__init__(parent)
        from ogr_coreblock.ui.editors import ShotcreteEditor
        from ogr_coreblock.ui.editors.model import Shotcrete as EditorShotcrete

        value = got["support"]["shotcrete"]
        self.apply = QCheckBox(tr("Shotcrete applied to slope face"))
        self.apply.setChecked(bool(value["apply"]))
        self.editor = ShotcreteEditor(EditorShotcrete(value["thickness"], value["strength"], value["unit_weight"]),
                                      units=units)
        self.note = note_label()
        self.note.setText(tr("Shotcrete is not applied to the toppling") + ". " +
                          tr("It acts only on the slope face of the wedges and the planar blocks."))
        layout = QVBoxLayout(self)
        layout.addWidget(self.apply)
        layout.addWidget(self.editor)
        layout.addWidget(self.note)
        self.apply.toggled.connect(self._update)
        self.editor.changed.connect(self.changed)
        self._update()

    def _update(self, *_args) -> None:
        _enable(self.editor, self.apply.isChecked(), tr("Tick «Shotcrete applied to slope face» to give its data"))
        self.changed.emit()

    def values(self) -> dict:
        value = self.editor.values()
        return {"apply": self.apply.isChecked(), "thickness": value.thickness, "strength": value.strength,
                "unit_weight": value.unit_weight}

    def invalid_reason(self) -> str:
        return self.editor.invalid_reason() if self.apply.isChecked() else ""


# ------------------------------------------------------------ patterns and spot bolts (RF-5, RF-7, RF-9, RF-15)


def _combo(values, names, current: str) -> QComboBox:
    combo = QComboBox()
    for value in values:
        combo.addItem(tr(names[value]), value)
    combo.setCurrentIndex(max(list(values).index(current) if current in values else 0, 0))
    return combo


class _ItemsEditor(QWidget):
    """A list of items (patterns or spot bolts) and the form of the one chosen; the items are dicts as the API writes
    them. Subclasses say the group of their fields, how an item is named and how a new one is."""

    changed = Signal()
    group = ""
    #: the numbers of the form, in order: (name, label)
    numbers: tuple[tuple[str, str], ...] = ()

    def __init__(self, items: list[dict], properties: list[dict], units, parent=None) -> None:
        super().__init__(parent)
        self.units = units
        self.items = [dict(item) for item in items]
        self.properties = properties
        self._loading = False
        self.list = QListWidget()
        self.add_button = QPushButton(tr("Add"))
        self.delete_button = QPushButton(tr("Delete"))
        buttons = QHBoxLayout()
        buttons.addWidget(self.add_button)
        buttons.addWidget(self.delete_button)
        buttons.addStretch(1)
        left = QVBoxLayout()
        left.addWidget(self.list, 1)
        left.addLayout(buttons)

        self.form = QFormLayout()
        self.property = QComboBox()
        for prop in properties:
            self.property.addItem(swatch(prop["colour"]), prop["name"], prop["key"])
        self.form.addRow(tr("Bolt property:"), self.property)
        self.length = self._box("length")
        self.form.addRow(tr("Bolt length:"), self.length)
        self.orientation = _combo(ORIENTATIONS, ORIENTATION_NAMES, NORMAL)
        self.form.addRow(tr("Orientation:"), self.orientation)
        self.trend = self._box("trend")
        self.form.addRow(tr("Trend:"), self.trend)
        self.plunge = self._box("plunge")
        self.form.addRow(tr("Plunge:"), self.plunge)
        self.face = _combo(FACES, FACE_NAMES, "slope_face")
        self.form.addRow(tr("Installation face:"), self.face)
        self.boxes: dict[str, ValueBox] = {"length": self.length, "trend": self.trend, "plunge": self.plunge}
        self.labels = {"length": tr("Bolt length"), "trend": tr("Trend"), "plunge": tr("Plunge")}
        self._extra_fields()
        self.detail = QWidget()
        self.detail.setLayout(self.form)
        body = QHBoxLayout(self)
        body.addLayout(left, 1)
        body.addWidget(self.detail, 2)

        self.list.currentRowChanged.connect(self._show)
        self.add_button.clicked.connect(self.add)
        self.delete_button.clicked.connect(self.delete)
        for widget in (self.property, self.orientation, self.face):
            widget.currentIndexChanged.connect(self._edited)
        for box in self.boxes.values():
            box.valueChanged.connect(self._edited)
            box.reason_changed.connect(self._edited)
        self._fill()

    # ---- what a subclass gives
    def _extra_fields(self) -> None:
        pass

    def _name(self, number: int) -> str:
        return str(number)

    def _new(self) -> dict:
        return {}

    # ---- the form
    def _box(self, name: str) -> ValueBox:
        info = field_of(self.group, name)
        rule = info.rule
        box = ValueBox(quantity=QUANTITIES[info.quantity], units=self.units, minimum=rule.low, maximum=rule.high,
                       include_minimum=rule.include_low, include_maximum=rule.include_high)
        box.setObjectName(f"{self.group}.{name}")
        return box

    def _fill(self) -> None:
        self.list.blockSignals(True)
        self.list.clear()
        names = {p["key"]: p for p in self.properties}
        for number, item in enumerate(self.items, start=1):
            prop = names.get(item["property"])
            self.list.addItem(f"{self._name(number)} — {prop['name'] if prop else item['property']}")
            if prop:
                self.list.item(number - 1).setIcon(swatch(prop["colour"]))
        self.list.blockSignals(False)
        if self.items:
            self.list.setCurrentRow(min(max(self.list.currentRow(), 0), len(self.items) - 1))
            self._show(self.list.currentRow())
        self._update()

    def _show(self, row: int) -> None:
        if not 0 <= row < len(self.items):
            self._update()
            return
        item = self.items[row]
        self._loading = True
        self.property.setCurrentIndex(max(self.property.findData(item["property"]), 0))
        self.orientation.setCurrentIndex(max(self.orientation.findData(item["orientation"]), 0))
        self.face.setCurrentIndex(max(self.face.findData(item["face"]), 0))
        for name, box in self.boxes.items():
            box.set_internal(float(item[name]))
        if item["orientation"] == NORMAL:
            self._show_normal(item["face"])
        self._load_extra(item)
        self._loading = False
        self._update()

    def _show_normal(self, face: str) -> None:
        """Review R01-25, RF-4: the trend and plunge the normal of ``face`` gives, in the boxes that are off."""

        used = getattr(self, "normals", {}).get(face)
        if used is not None:
            loading, self._loading = self._loading, True
            self.trend.set_internal(used[0])
            self.plunge.set_internal(used[1])
            self._loading = loading

    def _load_extra(self, item: dict) -> None:
        pass

    def _store_extra(self, item: dict) -> None:
        pass

    def _edited(self, *_args) -> None:
        if self._loading:
            return
        row = self.list.currentRow()
        if 0 <= row < len(self.items):
            item = self.items[row]
            item["property"] = self.property.currentData()
            item["orientation"] = self.orientation.currentData()
            item["face"] = self.face.currentData()
            normal = item["orientation"] == NORMAL
            if normal:  # review R01-25, RF-4: it shows the normal's and keeps its own trend and plunge
                self._show_normal(item["face"])
            for name, box in self.boxes.items():
                if not box.invalid_reason() and not (normal and name in ("trend", "plunge")):
                    item[name] = box.internal_value()
            self._store_extra(item)
            prop = next((p for p in self.properties if p["key"] == item["property"]), None)
            if prop is not None:
                self.list.item(row).setText(f"{self._name(row + 1)} — {prop['name']}")
                self.list.item(row).setIcon(swatch(prop["colour"]))
        self._update()

    def _update(self) -> None:
        has = 0 <= self.list.currentRow() < len(self.items)
        _enable(self.detail, has, tr("Add one first with «Add»"))
        _enable(self.delete_button, has, tr("There is nothing to delete"))
        if has:
            reason = tr("Normal to the face: the bolts go into the rock perpendicular to it; these are the trend and "
                        "plunge they take")
            _enable(self.trend, self.orientation.currentData() != NORMAL, reason)
            _enable(self.plunge, self.orientation.currentData() != NORMAL, reason)
            self._gate_extra()
        self.changed.emit()

    def _gate_extra(self) -> None:
        pass

    def add(self) -> None:
        self.items.append(self._new())
        self._fill()
        self.list.setCurrentRow(len(self.items) - 1)
        self.changed.emit()

    def delete(self) -> None:
        row = self.list.currentRow()
        if 0 <= row < len(self.items):
            del self.items[row]
            self._fill()
            self.changed.emit()

    def invalid_reason(self) -> str:
        for name, box in self.boxes.items():
            if box.isEnabled() and box.invalid_reason():
                return tr("{field}: {reason}").format(field=self.labels[name], reason=box.invalid_reason())
        return ""


class BoltPatternsEditor(_ItemsEditor):
    """«Support > Bolt Patterns…» (RF-5, RF-7, RF-15, RF-18): the list of the patterns and the data of the one chosen,
    with its optimization. :meth:`values` gives ``{"patterns": [...]}`` as ``bolt_patterns_set`` takes them. In a
    probabilistic analysis the optimization is off, saying why, and the spacing given is the one used (spec 012, RF-18;
    decision 10)."""

    group = "pattern"
    #: R02-17, RF-2: the place of the pattern shown is to be chosen with a click in a 3D view
    location_requested = Signal()

    def __init__(self, got: dict, units, parent=None, probabilistic: bool = False,
                 optimization: dict | None = None, last: dict | None = None) -> None:
        support = got["support"]
        self.normals = got.get("normal_directions") or {}  # review R01-25, RF-4
        self.probabilistic = probabilistic
        #: what the optimization of the current results says (review R01-05, RF-5), None without them
        self.optimization = optimization
        #: what the last optimization said, also when its results are no longer of the model (R02-14, RF-2)
        self.last = last if last is not None else optimization
        super().__init__(support["patterns"], support["bolt_properties"], units, parent)

    def _extra_fields(self) -> None:
        self.form.addRow(_heading(tr("Bolt pattern configuration")))
        for name, label in (("horizontal_spacing", tr("Horizontal spacing")), ("vertical_spacing",
                                                                                tr("Vertical spacing")),
                            ("horizontal_offset", tr("Horizontal offset")), ("vertical_offset",
                                                                             tr("Vertical offset"))):
            box = self._box(name)
            self.boxes[name], self.labels[name] = box, label
            self.form.addRow(label + ":", box)
        self.location_button = QPushButton(tr("Select Location…"))  # R02-17, RF-2
        self.location_button.setToolTip(tr("Click on the slope face or the upper face of a 3D view: a bolt of the first "
                                           "row goes there, with the rows below it on the slope face, behind it on the "
                                           "upper face"))
        self.location_button.clicked.connect(self.location_requested)
        self.form.addRow("", self.location_button)
        self.along_note = note_label()
        self.along_note.setText(tr("The vertical spacing and offset are measured along the face, perpendicular to the "
                                   "crest, from the crest; the horizontal ones along the crest from its mid-point."))
        self.form.addRow(self.along_note)
        self.optimize = QCheckBox(tr("Use intelligent support optimization"))
        self.form.addRow(self.optimize)
        self.layout_combo = _combo(LAYOUTS, LAYOUT_NAMES, SQUARE)
        self.form.addRow(tr("Pattern:"), self.layout_combo)
        for name, label in (("interval", tr("Horizontal spacing interval")), ("ratio", tr("Horizontal/vertical ratio"))):
            box = self._box(name)
            self.boxes[name], self.labels[name] = box, label
            self.form.addRow(label + ":", box)
        # review R01-05, RF-5: the spacing the last calculation applied, which the boxes above do not say
        self.applied_note = note_label()
        self.form.addRow(self.applied_note)
        self.optimize.toggled.connect(self._leave_spacing)  # before the edit is stored
        self.optimize.toggled.connect(self._edited)
        self.layout_combo.currentIndexChanged.connect(self._edited)

    def _name(self, number: int) -> str:
        return tr("Pattern {number}").format(number=number)

    def _new(self) -> dict:
        from ogr_suprablock.core.support.model import BoltPattern, Support

        first = self.properties[0]["key"] if self.properties else "b1"
        return SUPPORT.write(Support(patterns=(BoltPattern(first),)))["patterns"][0]

    def _load_extra(self, item: dict) -> None:
        self.optimize.setChecked(bool(item["optimize"]))
        self.layout_combo.setCurrentIndex(max(self.layout_combo.findData(item["layout"]), 0))

    def set_optimization(self, optimization: dict | None, last: dict | None) -> None:
        """What the results say after a calculation with the dialog open (R02-14, RF-2c)."""

        self.optimization, self.last = optimization, last
        self.applied_note.setText(applied_text(optimization))

    def set_location(self, face: str, horizontal: float, vertical: float) -> None:
        """R02-17, RF-2: the pattern shown on ``face``, with its first row through the point at ``horizontal`` along the
        crest and ``vertical`` from it (m), to the thousandth of the unit shown."""

        self._loading = True
        self.face.setCurrentIndex(self.face.findData(face))
        for name, value in (("horizontal_offset", horizontal), ("vertical_offset", vertical)):
            shown = round(self.units.shown(value, Quantity.LENGTH), 3)
            self.boxes[name].set_internal(self.units.internal(shown, Quantity.LENGTH))
        self._loading = False
        self._edited()

    def _leave_spacing(self, on: bool) -> None:
        """R02-14, RF-2: without the optimization, the boxes keep the last spacing it applied; as they were when none
        was (RF-2b)."""

        last = getattr(self, "last", None)
        if on or self._loading or not last or last.get("horizontal_spacing") is None:
            return
        for name in ("horizontal_spacing", "vertical_spacing"):
            self.boxes[name].set_internal(float(last[name]))

    def _store_extra(self, item: dict) -> None:
        item["optimize"] = self.optimize.isChecked()
        item["layout"] = self.layout_combo.currentData()

    def _gate_extra(self) -> None:
        many = len(self.items) > 1
        _enable(self.optimize, not many or self.optimize.isChecked(), tr("Only one bolt pattern can be optimized"))
        if many and self.optimize.isChecked():
            self.optimize.setToolTip(tr("Only one bolt pattern can be optimized"))
        on = self.optimize.isChecked()
        if getattr(self, "probabilistic", False):  # spec 012, RF-18
            _enable(self.optimize, False, tr("Only in a deterministic analysis"))
            on = False
        reason = tr("Tick «Use intelligent support optimization» to give it")
        _enable(self.layout_combo, on, reason)
        _enable(self.boxes["interval"], on, reason)
        _enable(self.boxes["ratio"], on and self.layout_combo.currentData() != SQUARE,
                tr("A square pattern has the ratio 1") if on else reason)
        found = tr("The optimization finds the spacing")
        _enable(self.boxes["horizontal_spacing"], not on, found)
        _enable(self.boxes["vertical_spacing"], not on, found)
        self.applied_note.setText(applied_text(getattr(self, "optimization", None)))
        self.applied_note.setVisible(on)

    def invalid_reason(self) -> str:
        if sum(1 for item in self.items if item.get("optimize")) and len(self.items) > 1:
            return tr("Only one bolt pattern can be optimized")
        return super().invalid_reason()

    def values(self) -> dict:
        return {"patterns": [dict(item) for item in self.items]}


class SpotBoltsEditor(_ItemsEditor):
    """«Support > Spot Bolts…» (RF-9): the list of the spot bolts and the data of the one chosen, its position as the
    offsets of a pattern. :meth:`values` gives ``{"bolts": [...]}`` as ``spot_bolts_set`` takes them."""

    group = "spot_bolt"

    def __init__(self, got: dict, units, parent=None) -> None:
        support = got["support"]
        self.normals = got.get("normal_directions") or {}  # review R01-25, RF-4
        super().__init__(support["spot_bolts"], support["bolt_properties"], units, parent)

    def _extra_fields(self) -> None:
        self.form.addRow(_heading(tr("Position")))
        for name, label in (("horizontal", tr("Along the crest from its mid-point")),
                            ("vertical", tr("From the crest along the face"))):
            box = self._box(name)
            self.boxes[name], self.labels[name] = box, label
            self.form.addRow(label + ":", box)
        self.note = note_label()
        self.note.setText(tr("A spot bolt acts on every block of the three failures whose face it is on."))
        self.form.addRow(self.note)

    def _name(self, number: int) -> str:
        return tr("Spot bolt {number}").format(number=number)

    def _new(self) -> dict:
        from ogr_suprablock.core.support.model import SpotBolt, Support

        first = self.properties[0]["key"] if self.properties else "b1"
        return SUPPORT.write(Support(spot_bolts=(SpotBolt(first),)))["spot_bolts"][0]

    def values(self) -> dict:
        return {"bolts": [dict(item) for item in self.items]}


def applied_text(optimization: dict | None) -> str:
    """What the dialog of the patterns says of the spacing the last calculation applied, and of what the optimization
    said (review R01-05, RF-5)."""

    if not optimization:
        return tr("Spacing applied in the last calculation: not computed yet")
    lines = []
    if optimization.get("horizontal_spacing") is not None:
        lines.append(tr("Spacing applied in the last calculation: {horizontal} × {vertical} m").format(
            horizontal=f"{optimization['horizontal_spacing']:.4g}",
            vertical=f"{optimization['vertical_spacing']:.4g}"))
    reason = optimization.get("reason")
    if reason:
        from ogr_suprablock.core.messages import said_of

        lines.append(said_of(reason).render(tr))
    return "\n".join(lines) or tr("Spacing applied in the last calculation: not computed yet")


def spacing_text(optimization: dict) -> str:
    """The status bar's «Bolt pattern spacing: Sh × Sv» (RF-16)."""

    return tr("Bolt pattern spacing: {horizontal} × {vertical} m").format(
        horizontal=f"{optimization['horizontal_spacing']:.4g}", vertical=f"{optimization['vertical_spacing']:.4g}")
