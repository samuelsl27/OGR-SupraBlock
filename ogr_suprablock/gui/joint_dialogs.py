# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«Joints > Orientations…», «Joints > Properties…» and «Joints > Import Joints…» (spec 003, RF-1 to RF-5b,
RF-7 to RF-9, RF-11, RF-17, RF-18, RF-20; plan, «Diálogo de orientaciones propio», «Propiedades con el
editor común», «Diálogo de importación»).

Each editor is a widget with ``values()``, ``invalid_reason()`` and ``changed``, put in the dialog of
OGR-CoreBlock 016 (``EditorDialog``: Apply, OK and Cancel, grey with the reason while a datum is bad);
its values go to the API, which makes the step. The table of orientations and the editor of joint
properties are the common ones of OGR-CoreBlock 016a; the numbers are ``ValueBox`` (the unit of the
project, checked while written, selected on entering, Escape only in the box: B8, B12).

The editors hold the joints as the core of this program has them (``core.joints.model``) and turn them
into the values of the common editors (``JointRow``, ``JointProperty`` of ``ogr_coreblock.ui``) and
back: the core of the program never imports the interface (plan, «Datos propios»).
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ogr_coreblock.ui.editors.fields import ColourButton, EditorDialog, ValueBox, note_label, swatch
from ogr_coreblock.ui.editors.model import JointRow
from ogr_coreblock.ui.editors.orientations import JointOrientationTable
from ogr_coreblock.units import Quantity
from ogr_ui.disabled_reasons import gate
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from ogr_suprablock.core.joints.combinations import combinations
from ogr_suprablock.core.joints.model import LATERAL_LIMITS, MODEL_KEYS, Family, Joints, Orientation, new_family
from ogr_suprablock.core.joints.section import JOINTS
from ogr_suprablock.core.slope.model import POSITIVE
from ogr_suprablock.gui import analysis_off
from ogr_suprablock.gui.dialog_place import open_placed
from ogr_suprablock.gui.slope_dialogs import units_of


def _say(widget: QWidget, reason: str) -> None:
    """A field off says why (B6): in its tip, and in the status bar of the window."""

    widget.setProperty("disabled_reason", reason)
    widget.setToolTip(reason)
    widget.setStatusTip(reason)


def _box(quantity: Quantity, units, rule) -> ValueBox:
    return ValueBox(quantity=quantity, units=units, minimum=rule.low, maximum=rule.high,
                    include_minimum=rule.include_low, include_maximum=rule.include_high)


def _heading(text: str = "") -> QLabel:
    label = QLabel(text)
    font = label.font()
    font.setBold(True)
    label.setFont(font)
    return label


def combinations_text(result, joints: Joints, analyses=None) -> str:
    """How many combinations each failure tries (RF-17); an analysis off (``analyses``: those on, all when None) says
    it is not analysed instead of counting (review R01-40, RF-2)."""

    on = analysis_off.on(analyses)
    count = sum(len(f.orientations) for f in joints.families if f.included)
    # review R01-23, RF-3: «1 pair», «of 1 orientation»
    pairs = len(result.wedge)
    if "wedge" not in on:
        wedge = tr("Wedge: not analysed")
    else:
        wedge = tr("Wedge: 1 pair") if pairs == 1 else tr("Wedge: {pairs} pairs").format(pairs=pairs)
    if result.reference is None and {"planar", "toppling"} <= on:
        return wedge + " · " + tr("Planar and toppling: none, the slope has no direction")
    if "planar" not in on:
        planar = tr("Planar: not analysed")
    elif result.reference is None:
        planar = tr("Planar: none, the slope has no direction")
    elif count == 1:
        planar = tr("Planar: {tried} of 1 orientation").format(tried=len(result.planar))
    else:
        planar = tr("Planar: {tried} of {count} orientations").format(tried=len(result.planar), count=count)
    if "toppling" not in on:
        toppling = tr("Toppling: not analysed")
    elif result.reference is None:
        toppling = tr("Toppling: none, the slope has no direction")
    elif count == 1:
        toppling = tr("Toppling: {tried} of 1 orientation").format(tried=len(result.toppling))
    else:
        toppling = tr("Toppling: {tried} of {count} orientations").format(tried=len(result.toppling), count=count)
    return " · ".join((wedge, planar, toppling))


def not_tried(result, analyses=None) -> list[tuple[str, str, str]]:
    """The rows of «Show what is not tried»: (failure, joints, why), only of the analyses on (``analyses``, all when
    None; review R01-40, RF-2)."""

    on = analysis_off.on(analyses)
    rows = []
    for key, failure, items in (("wedge", tr("Wedge"), result.wedge_skipped),
                                ("planar", tr("Planar"), result.planar_skipped),
                                ("toppling", tr("Toppling"), result.toppling_skipped)):
        if key in on:
            rows += [(failure, ", ".join(str(n) for n in skipped.joints), skipped.reason.render(tr))
                     for skipped in items]
    # the problems of the direction of the slope are those of the planar failure and the toppling
    failures = ", ".join(name for key, name in (("planar", tr("Planar")), ("toppling", tr("Toppling"))) if key in on)
    if failures:
        rows += [(failures, "", problem.render(tr)) for problem in result.problems]
    return rows


# ------------------------------------------------------------ the orientations (RF-1 to RF-5b, RF-7, RF-17)


class JointOrientationsEditor(QWidget):
    """The joint sets: their list, the name, colour, inclusion and settings of the one shown, its
    orientations in the common table, and what each failure tries with them (RF-17).

    ``joints``: the section as the API writes it; ``units``: the key of the unit system; ``slope``: the
    slope of the project (the direction of the face, RF-15, RF-16); ``basal``: the wedge has a basal
    joint, and the basal joint set is shown last in the list (spec 004, RF-18): never deleted, excluded,
    renamed nor moved, each with its reason. :meth:`values` gives the sets (and the basal joint set) as
    the API takes them. In a probabilistic analysis the table shows the statistics of the set shown (spec 012, RF-3,
    RF-20: ``set_statistics`` of the common table); the rows keep theirs in a deterministic one. ``analyses``: the
    analyses on (all when None): the settings of the planar failure and of the toppling are grey with theirs off, the
    basal joint set is out of the analysis with the wedge off, and the summary does not count them (review R01-40)."""

    changed = Signal()
    COMMANDS = ("add", "delete", "move_up", "move_down", "import")

    def __init__(self, joints: dict, units: str, slope, parent=None, basal: bool = False,
                 probabilistic: bool = False, analyses=None) -> None:
        super().__init__(parent)
        self.probabilistic = probabilistic
        self.analyses = analysis_off.on(analyses)
        held = JOINTS.read(joints, "joints")
        self.units = units_of(units)
        self.properties = held.properties
        self.families: list[Family] = list(held.families)
        self.basal: Family = held.basal_set()
        self.show_basal = basal
        self.slope = slope
        self._loading = False
        self._index = -1

        self.list = QListWidget()
        self.list.setMinimumWidth(170)
        self.list.setMaximumWidth(260)
        self.actions_by_key: dict[str, QAction] = {}
        bar = QHBoxLayout()
        bar.setSpacing(2)
        for key, slot in (("add", self.add_family), ("delete", self.delete_family), ("move_up", lambda: self.move(-1)),
                          ("move_down", lambda: self.move(1)), ("import", self.import_file)):
            action = QAction(self)
            action.triggered.connect(lambda _checked=False, s=slot: s())
            self.actions_by_key[key] = action
            button = QToolButton()
            button.setDefaultAction(action)
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
            bar.addWidget(button)
        left = QVBoxLayout()
        left.addWidget(_heading(tr("Joint sets")))
        left.addWidget(self.list, 1)
        left.addLayout(bar)

        self.name = QLineEdit()
        self.colour = ColourButton()
        self.name_reason = QLabel()
        self.name_reason.setWordWrap(True)
        self.include = QCheckBox(tr("Include joint set in analysis"))
        self.planar_limits = _box(Quantity.ANGLE, self.units, LATERAL_LIMITS)
        self.spacing = _box(Quantity.LENGTH, self.units, POSITIVE)
        self.toppling_limits = _box(Quantity.ANGLE, self.units, LATERAL_LIMITS)
        self.base = QComboBox()
        for prop in self.properties:
            self.base.addItem(swatch(prop.colour), prop.name, prop.key)
        self.numbers = QLabel()
        self.planar_group = None
        self.table = JointOrientationTable(units=self.units)
        self.table.set_properties(self.properties)

        head = QFormLayout()
        name_row = QHBoxLayout()
        name_row.addWidget(self.name, 1)
        name_row.addWidget(self.colour)
        head.addRow(tr("Name:"), name_row)
        head.addRow("", self.name_reason)
        head.addRow("", self.include)
        planar = QGroupBox(tr("Planar analysis settings"))
        self.planar_group = planar
        form = QFormLayout(planar)
        form.addRow(tr("Sliding joint lateral limits:"), self.planar_limits)
        # review R01-40, RF-1: a note in each group while its analysis is off (fixed while the dialog is open)
        self.planar_note = self._off_note("planar")
        form.addRow(self.planar_note)
        toppling = QGroupBox(tr("Toppling analysis settings"))
        self.toppling_group = toppling
        form = QFormLayout(toppling)
        #: the distribution of the spacing (review R01-31, RF-1, RF-4): only in a probabilistic analysis
        self.spacing_button = None
        if probabilistic:
            from ogr_suprablock.gui.probabilistic.distribution import beside

            row, self.spacing_button = beside(self.spacing, "toppling.spacing", Quantity.LENGTH, self.units, None,
                                              lambda: tr("Joint spacing"))
            self.spacing_button.changed.connect(self._edited)
            form.addRow(tr("Joint spacing:"), row)
        else:
            form.addRow(tr("Joint spacing:"), self.spacing)
        form.addRow(tr("Toppling joint lateral limits:"), self.toppling_limits)
        form.addRow(tr("Base joint property:"), self.base)
        self.toppling_note = self._off_note("toppling")
        form.addRow(self.toppling_note)
        settings = QHBoxLayout()
        settings.addWidget(planar, 1)
        settings.addWidget(toppling, 1)
        right = QVBoxLayout()
        right.addLayout(head)
        right.addLayout(settings)
        right.addWidget(self.numbers)
        right.addWidget(self.table, 1)
        columns = QHBoxLayout()
        columns.addLayout(left, 0)
        columns.addLayout(right, 1)

        # what each failure tries, live (RF-17)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.details_button = QToolButton()
        self.details_button.setCheckable(True)
        self.details_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.details_button.toggled.connect(lambda on: self.details.setVisible(on))
        self.details = QTreeWidget()
        self.details.setColumnCount(3)
        self.details.setRootIsDecorated(False)
        self.details.setVisible(False)
        self.details.setMinimumHeight(90)
        self.details.setMaximumHeight(140)  # opened, it does not push the dialog past 1366 × 768
        summary_row = QHBoxLayout()
        summary_row.addWidget(self.summary, 1)
        summary_row.addWidget(self.details_button)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(columns, 1)
        layout.addLayout(summary_row)
        layout.addWidget(self.details)

        self.list.currentRowChanged.connect(self._shown)
        self.name.textChanged.connect(self._edited)
        self.colour.colour_changed.connect(self._edited)
        self.include.toggled.connect(self._edited)
        for box in (self.planar_limits, self.spacing, self.toppling_limits):
            box.valueChanged.connect(self._edited)
            box.reason_changed.connect(self._edited)
        self.base.currentIndexChanged.connect(self._edited)
        self.table.changed.connect(self._edited)
        self.retranslate()
        self._fill_list()
        self._select(0)

    def _off_note(self, key: str) -> QLabel:
        """The note of a group whose analysis is off (review R01-40, RF-1)."""

        note = QLabel(analysis_off.reason(key))
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {theme_color('muted')};")
        note.setVisible(key not in self.analyses)
        return note

    # ---- texts
    def retranslate(self) -> None:
        texts = {"add": tr("Add"), "delete": tr("Delete"), "move_up": tr("Move up"), "move_down": tr("Move down"),
                 "import": tr("Import…")}
        for key, action in self.actions_by_key.items():
            action.setText(texts[key])
        # review R02-21, RF-3: without the colon of OGR-CoreBlock, which read as the label of the list beside it (asked
        # of OGR-CoreBlock on 2026-12-23; this line goes when its text changes)
        self.table.actions()["assign_property"].setText(tr("Assign to selected rows"))
        self.details_button.setText(tr("Show what is not tried"))
        self.details.setHeaderLabels([tr("Failure"), tr("Joints"), tr("Why it is not tried")])

    # ---- the list of sets
    def _item_text(self, family: Family) -> str:
        return family.name if family.included else tr("{name} (not in the analysis)").format(name=family.name)

    def _fill_list(self) -> None:
        blocked = self.list.blockSignals(True)
        current = self.list.currentRow()
        self.list.clear()
        for family in self.families:
            item = QListWidgetItem(swatch(family.colour), self._item_text(family))
            if not family.included:
                font = QFont(item.font())
                font.setItalic(True)
                item.setFont(font)
                item.setToolTip(tr("Not in the analysis: its joints are not tried"))
            self.list.addItem(item)
        if self.show_basal:
            item = QListWidgetItem(swatch(self.basal.colour), tr("Basal joint set"))
            self.list.addItem(item)
            self._mark_basal(item)
        if 0 <= current < self.list.count():
            self.list.setCurrentRow(current)
        self.list.blockSignals(blocked)

    def on_basal(self) -> bool:
        """The basal joint set is the one shown (spec 004)."""

        return self.show_basal and self._index == len(self.families)

    def _refresh_item(self, index: int) -> None:
        if self.show_basal and index == len(self.families):
            self.list.item(index).setIcon(swatch(self.basal.colour))
            self._mark_basal(self.list.item(index))
            return
        family = self.families[index]
        item = self.list.item(index)
        item.setText(self._item_text(family))
        item.setIcon(swatch(family.colour))
        font = QFont(item.font())
        font.setItalic(not family.included)
        item.setFont(font)
        item.setToolTip("" if family.included else tr("Not in the analysis: its joints are not tried"))

    def _mark_basal(self, item: QListWidgetItem) -> None:
        """With the wedge off, the basal joint set is out of the analysis as an excluded set; its orientations are still
        edited (review R01-40, RF-1)."""

        if "wedge" in self.analyses:
            return
        item.setText(tr("{name} (not in the analysis)").format(name=tr("Basal joint set")))
        font = QFont(item.font())
        font.setItalic(True)
        item.setFont(font)
        item.setToolTip(analysis_off.reason("wedge"))

    def current_index(self) -> int:
        return self._index

    def _select(self, row: int) -> None:
        """Show the set ``row``, chosen in the list (a row already current emits nothing: shown here)."""

        blocked = self.list.blockSignals(True)
        self.list.setCurrentRow(row)
        self.list.blockSignals(blocked)
        self._shown(row)

    def _shown(self, row: int) -> None:
        """Show the set ``row`` in the fields (what the one shown before holds is kept first)."""

        self._sync()
        self._index = row
        if row < 0:
            return
        basal = self.on_basal()
        family = self.basal if basal else self.families[row]
        # the basal joint set keeps its name, is always in the analysis and has no planar nor toppling
        # settings (spec 004, RF-18): the fields are off and say why (B6)
        widget = self.name
        widget.setEnabled(not basal)
        _say(widget, tr("The basal joint set is not renamed") if basal else "")
        # review R01-40, RF-1: a group is grey too with its analysis off; the reason of the basal joint set first (it is
        # that of the set shown)
        for widget, key in ((self.planar_group, "planar"), (self.toppling_group, "toppling")):
            used = key in self.analyses
            widget.setEnabled(used and not basal)
            _say(widget, tr("The basal joint set only forms wedges") if basal else
                 "" if used else analysis_off.reason(key))
        self._loading = True
        self.name.setText(tr("Basal joint set") if basal else family.name)
        self.colour.set_colour(family.colour)
        self.include.setChecked(family.included)
        for box, value in ((self.planar_limits, family.planar_lateral_limits), (self.spacing, family.toppling_spacing),
                           (self.toppling_limits, family.toppling_lateral_limits)):
            box.set_internal(value)
        self.base.setCurrentIndex(max(self.base.findData(family.base_property), 0))
        if self.spacing_button is not None:  # review R01-31: the basal joint set has no spacing
            self.spacing_button.set_distribution(None if basal else family.spacing_stats)
        if self.probabilistic:  # spec 012, RF-3, RF-20
            self.table.set_statistics(family.statistics, family.fisher_option)
        self.table.set_rows([_row_of(o) for o in family.orientations])
        self._loading = False
        self._update()

    def _orientations(self) -> tuple[Orientation, ...]:
        return tuple(_orientation_of(r) for r in self.table.rows())

    def _statistics(self, family: Family) -> dict:
        """The method and the Fisher option the table shows, in a probabilistic analysis; else those of ``family``."""

        if not self.probabilistic:
            return {}
        method, option = self.table.statistics()
        return {"statistics": method, "fisher_option": option} if method != "none" else {}

    def _stored(self) -> Family:
        """The set shown with what the fields show."""

        if self.on_basal():
            return replace(self.basal, colour=self.colour.colour(), orientations=self._orientations(),
                           **self._statistics(self.basal))
        family = self.families[self._index]

        def kept(box, value: float) -> float:
            # since OGR-CoreBlock v0.1.18 a box keeps a number out of its range (review R01-29, RF-2): it is not stored
            # in the set, which keeps its last valid one (another set chosen, the boxes would be valid again)
            return value if box.invalid_reason() else box.internal_value()

        return replace(family, name=self.name.text(), colour=self.colour.colour(), included=self.include.isChecked(),
                       # an untouched box gives its datum back to the last bit (OGR-CoreBlock v0.1.11, RF-30)
                       planar_lateral_limits=kept(self.planar_limits, family.planar_lateral_limits),
                       toppling_spacing=kept(self.spacing, family.toppling_spacing),
                       toppling_lateral_limits=kept(self.toppling_limits, family.toppling_lateral_limits),
                       base_property=self.base.currentData() or family.base_property,
                       orientations=self._orientations(), **self._statistics(family),
                       spacing_stats=self.spacing_button.distribution if self.spacing_button is not None
                       else family.spacing_stats)

    def _sync(self) -> None:
        """Keep what the fields show in the set shown (a box set from code emits nothing)."""

        if not self._loading and self._index >= 0:
            if self.on_basal():
                self.basal = self._stored()
            else:
                self.families[self._index] = self._stored()

    def _edited(self, *_args) -> None:
        if self._loading or self._index < 0:
            return
        self._sync()
        self._refresh_item(self._index)
        self._update()

    # ---- commands (RF-3, RF-5)
    def add_family(self) -> Family:
        family = new_family(self.joints(), tr("Joint set {n}"))
        self.families.append(family)
        self._fill_list()
        self._select(len(self.families) - 1)
        return family

    def delete_family(self) -> None:
        if not self.actions_by_key["delete"].isEnabled() or self._index < 0 or self.on_basal():
            return
        index = self._index
        del self.families[index]
        self._index = -1
        self._fill_list()
        self._select(min(index, len(self.families) - 1))

    def move(self, step: int) -> None:
        index, target = self._index, self._index + step
        if index < 0 or self.on_basal() or not 0 <= target < len(self.families):
            return
        self._sync()
        self.families[index], self.families[target] = self.families[target], self.families[index]
        self._index = -1  # the fields are kept already: nothing to keep when the other one is shown
        self._fill_list()
        self._select(target)

    def import_file(self) -> None:
        """«Import…» inside the dialog: what the file gives goes to the sets being edited (RF-18)."""

        from ogr_suprablock.gui import questions

        path = questions.joint_file(self)
        if path:
            self.import_from(path)

    def import_from(self, path: str):
        """The import dialog over the sets being edited; its OK puts the joints it makes here."""

        dialog = import_dialog(self, JOINTS.write(self.joints()), path, self.units)
        if dialog is not None:
            dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            dialog.applied.connect(lambda _values, d=dialog: self.take(d.editor.report.joints))
            self.import_dialog = dialog
            open_placed(dialog)
        return dialog

    def take(self, joints: Joints | None) -> None:
        """The sets of ``joints`` instead of those being edited (an import, RF-18)."""

        if joints is None:
            return
        self.families = list(joints.families)
        self._index = -1
        self._fill_list()
        self._select(0)

    def _only_included(self) -> bool:
        if self.on_basal():
            return False
        return self.families[self._index].included and sum(f.included for f in self.families) == 1

    def _gate(self) -> None:
        index, count = self._index, len(self.families)
        if self.on_basal():
            for key, reason in (("delete", tr("The basal joint set is never deleted")),
                                ("move_up", tr("The basal joint set is always the last")),
                                ("move_down", tr("The basal joint set is always the last"))):
                gate(self.actions_by_key[key], False, reason)
            gate(self.actions_by_key["add"], True, "")
            gate(self.actions_by_key["import"], True, "")
            self.include.setEnabled(False)
            _say(self.include, tr("The basal joint set is always in the analysis with a basal joint"))
            return
        only = index >= 0 and self._only_included()
        if count <= 1:
            gate(self.actions_by_key["delete"], False, tr("A joint set is always needed"))
        elif only:
            gate(self.actions_by_key["delete"], False, tr("At least one joint set must be in the analysis"))
        else:
            gate(self.actions_by_key["delete"], True, "")
        gate(self.actions_by_key["move_up"], index > 0, tr("It is already the first"))
        gate(self.actions_by_key["move_down"], 0 <= index < count - 1, tr("It is already the last"))
        gate(self.actions_by_key["add"], True, "")
        gate(self.actions_by_key["import"], True, "")
        # RF-5: the last set in the analysis cannot be taken out of it
        self.include.setEnabled(not only)
        _say(self.include, tr("At least one joint set must be in the analysis") if only else "")

    # ---- what the editor gives
    def joints(self) -> Joints:
        self._sync()
        return Joints(self.properties, tuple(self.families), self.basal)

    def values(self) -> dict:
        self._sync()
        return {"families": [JOINTS.write_family(f) for f in self.families], "basal": JOINTS.write_basal(self.basal)}

    def _name_problem(self) -> str:
        for index, family in enumerate(self.families):
            name = family.name.strip()
            if not name:
                return tr("Give the joint set a name")
            if any(other.name.strip() == name for other in self.families[:index]):
                return tr("Another joint set is called «{name}»").format(name=name)
        return ""

    def invalid_reason(self) -> str:
        self._sync()
        reason = self._name_problem()
        if reason:
            return reason
        for box in (self.planar_limits, self.spacing, self.toppling_limits):
            if box.invalid_reason():
                return box.invalid_reason()
        reason = self.table.invalid_reason()
        if reason:
            return reason
        if not self.basal.orientations:
            return tr("The basal joint set needs at least one orientation")
        if not any(f.included for f in self.families):
            return tr("At least one joint set must be in the analysis")
        for family in self.families:
            if family.included and not family.orientations:  # RF-5b
                return tr("«{name}» is in the analysis and has no orientation: add one or take it out of the "
                          "analysis").format(name=family.name)
        return ""

    def _update(self) -> None:
        """After every edit: the name's reason, the gates, the numbers and the combinations."""

        index = self._index
        basal = self.on_basal()
        name = self.families[index].name.strip() if index >= 0 and not basal else ""
        reason = ""
        if basal:
            pass
        elif index >= 0 and not name:
            reason = tr("Give the joint set a name")
        elif index >= 0 and any(f.name.strip() == name for i, f in enumerate(self.families) if i != index):
            reason = tr("Another joint set is called «{name}»").format(name=name)
        self.name_reason.setText(reason)
        self.name_reason.setStyleSheet(f"color: {theme_color('error')};")
        self.name_reason.setVisible(bool(reason))
        # the rows of the table carry the numbers of the joints in the project (RF-7, decision 10); those of the
        # basal joint set carry a B, which the header cannot: a label above the table says them (spec 004)
        text = ""
        if basal:
            count = len(self.basal.orientations)
            self.table.set_first_number(1)
            text = (tr("Basal joints B1–B{last}").format(last=count) if count > 1 else
                    tr("Basal joint B1") if count else "")
        elif index >= 0:
            self.table.set_first_number(self.joints().first_number(index))
        self.numbers.setText(text)
        self.numbers.setVisible(bool(text))
        self._gate()
        self._show_combinations()
        self.changed.emit()

    def _show_combinations(self) -> None:
        joints = self.joints()
        if not joints.families or any(not f.orientations and f.included for f in joints.families):
            self.summary.setText(tr("The combinations are counted once every joint set in the analysis has "
                                    "orientations"))
            self.details.clear()
            return
        self.result = combinations(self.slope, joints)
        self.summary.setText(combinations_text(self.result, joints, self.analyses))
        self.details.clear()
        for row in not_tried(self.result, self.analyses):  # review R01-40, RF-2: only of the analyses on
            QTreeWidgetItem(self.details, list(row))


def _row_of(orientation: Orientation):
    """An orientation as the common table takes it, with its statistics (spec 012, RF-3)."""

    import math

    from ogr_suprablock.gui.probabilistic.distribution import to_value

    return JointRow(orientation.dip, orientation.dip_direction, orientation.property,
                    dip_stats=to_value(orientation.dip_stats, orientation.dip),
                    dip_direction_stats=to_value(orientation.dip_direction_stats, orientation.dip_direction),
                    dispersion=math.nan if orientation.fisher is None else float(orientation.fisher))


def _orientation_of(row) -> Orientation:
    """A row of the common table as an orientation of the model, with its statistics."""

    import math

    from ogr_suprablock.gui.probabilistic.distribution import of_value

    dispersion = row.dispersion
    return Orientation(row.dip, row.dip_direction, row.property, of_value(row.dip_stats),
                       of_value(row.dip_direction_stats), None if math.isnan(dispersion) else float(dispersion))


def open_orientations(window, got: dict, slope, basal: bool = False,
                      probabilistic: bool = False, analyses=None) -> EditorDialog:
    """The dialog of «Joints > Orientations…» over the joints the API gave; with ``basal``, the basal
    joint set too (spec 004, RF-18); with ``probabilistic``, the statistics of the orientations (spec 012);
    ``analyses``, those on (review R01-40)."""

    editor = JointOrientationsEditor(got["joints"], got["units"], slope, basal=basal, probabilistic=probabilistic,
                                     analyses=analyses)
    return EditorDialog(editor, lambda: tr("Joint orientations"), window)


# ------------------------------------------------------------ the properties (RF-8, RF-9, RF-11)


#: the key of the waviness among the distributions of the common editor
EDITOR_WAVINESS = "waviness_angle"


def _to_editor(prop):
    """A property of this program as the common editor takes it, with its distributions and correlation (spec 012,
    RF-2, RF-4; each with the value of its parameter of the model in use as its mean)."""

    from ogr_coreblock.strength import MODELS
    from ogr_coreblock.ui.editors.model import JointProperty as EditorProperty

    from ogr_suprablock.core.joints.model import WAVINESS_KEY
    from ogr_suprablock.gui.probabilistic.distribution import to_value

    means = {p.key: v for p, v in zip(MODELS[MODEL_KEYS[prop.model]].parameters, prop.values())}
    distributions = {(EDITOR_WAVINESS if key == WAVINESS_KEY else key):
                     to_value(d, prop.waviness if key == WAVINESS_KEY else means.get(key, 0.0))
                     for key, d in prop.distributions}
    return EditorProperty(prop.key, prop.name, prop.colour, MODEL_KEYS[prop.model],
                          {MODEL_KEYS[key]: tuple(values) for key, values in prop.parameters.items()}, prop.waviness,
                          distributions=distributions, correlate=bool(prop.correlate),
                          correlation=float(prop.correlation),
                          extra={"water": {"apply": bool(prop.apply_water), "pressure": float(prop.water_pressure)},
                                 "strength": {"random": prop.random, "distribution": prop.strength_distribution,
                                              "cv": float(prop.strength_cv)}})  # review R02-19


def _from_editor(item, before=None) -> dict:
    """A property of the common editor as the API takes it; ``before``, the property as it was, gives the water
    when the editor has none. (A value its box gives back untouched is the datum to the last bit: OGR-CoreBlock
    v0.1.11, RF-30.)"""

    names = {model: key for key, model in MODEL_KEYS.items()}
    parameters = {names[model]: [float(v) for v in values] for model, values in item.parameters.items()}
    waviness = float(item.waviness)
    # the water of the property (spec 007, RF-4): what its page keeps in ``extra``, else what it had
    water = dict(item.extra.get("water") or {})
    if not water:
        water = ({"apply": bool(before.apply_water), "pressure": float(before.water_pressure)} if before is not None
                 else {"apply": True, "pressure": 0.0})
    from ogr_suprablock.core.joints.model import WAVINESS_KEY
    from ogr_suprablock.core.probabilistic.distribution import write_distribution
    from ogr_suprablock.gui.probabilistic.distribution import of_value
    from ogr_suprablock.gui.probabilistic.joint_strength import strength_of

    strength = strength_of(item)  # review R02-19: a new property has none, and takes the defaults
    distributions = {}
    for key, value in dict(item.distributions).items():  # spec 012, RF-2
        found = of_value(value)
        if found is not None:
            distributions[WAVINESS_KEY if key == EDITOR_WAVINESS else key] = write_distribution(found)
    return {"key": item.key, "name": item.name, "colour": item.colour, "model": names[item.model],
            "parameters": parameters, "waviness": waviness, "water": water,
            "statistics": {"distributions": distributions, "correlate": bool(item.correlate),
                           "correlation": float(item.correlation), "random": strength["random"],
                           "strength": {"distribution": strength["distribution"], "cv": float(strength["cv"])}}}


def _users_text(numbers, sets) -> str:
    """Who uses a property, in words (RF-11)."""

    joints = ", ".join(str(n) for n in numbers)
    bases = ", ".join(f"«{name}»" for name in sets)
    if numbers and sets:
        return tr("Used by the joints {joints} and by the base of toppling of {sets}").format(joints=joints, sets=bases)
    if numbers:
        return tr("Used by the joints {joints}").format(joints=joints)
    return tr("Used by the base of toppling of {sets}").format(sets=bases)


def _properties_editor_class():
    """The common editor of joint properties, saying who uses each one (imported when first used: it
    brings the statistics and the charts)."""

    from ogr_coreblock.ui.editors.joint_properties import JointPropertiesEditor

    from ogr_suprablock.core.joints.model import STRENGTH
    from ogr_suprablock.gui.probabilistic.joint_strength import strength_of

    class Editor(JointPropertiesEditor):
        users: dict = {}

        def kind_reason_texts(self) -> dict[str, str]:
            texts = dict(super().kind_reason_texts())
            item = self.current()
            if item is not None and item.key in self.users:
                texts["used"] = tr("{users}: give them another one with «Replace and delete…»").format(
                    users=_users_text(*self.users[item.key]))
            return texts

        def load(self, item) -> None:
            super().load(item)
            self.gate_random(item)

        def gate_random(self, item=None) -> None:
            """Review R02-19, RF-2: with the shear strength random, the distributions of the parameters and their
            correlation are kept, but grey with the reason; that of the waviness is still used."""

            item = item or self.current()
            if item is None:
                return
            on = strength_of(item)["random"] != STRENGTH
            reason = tr("Its shear strength is random: choose the parameters in «Random Variables» to use it")
            buttons = [button for model in MODEL_KEYS.values() for button in self.distribution_buttons(model)]
            for widget in (*buttons, self.correlate):
                widget.setEnabled(on)
                if not on:
                    _say(widget, reason)
                elif widget.property("disabled_reason"):  # what the common editor says of it, again
                    _say(widget, "")
            self.correlation.setEnabled(on and bool(item.correlate))
            if not on:
                self.correlation.setToolTip(reason)

    return Editor


class JointPropertiesPage(QWidget):
    """The joint properties (RF-8, RF-9): the common editor of OGR-CoreBlock 016a and «Replace and
    delete…» beside it (RF-11). :meth:`values` gives the properties and the replacements as the API
    takes them."""

    changed = Signal()

    def __init__(self, joints: dict, units: str, parent=None, method: str = "dry", probabilistic: bool = False,
                 max_angle: float | None = None) -> None:
        super().__init__(parent)
        from ogr_suprablock.gui.water_dialogs import JointWaterPage

        held = JOINTS.read(joints, "joints")
        self._before = {p.key: p for p in held.properties}
        #: the model each property had when the dialog opened, or when it was made (review R02-23, RF-8)
        self._models = {p.key: MODEL_KEYS[p.model] for p in held.properties}
        self.replacements: dict[str, str] = {}
        users = {}
        for prop in held.properties:
            numbers, bases = held.users(prop.key)
            if numbers or bases:
                users[prop.key] = (numbers, tuple(held.family(k).name for k in bases))
        self.editor = _properties_editor_class()([_to_editor(p) for p in held.properties], units=units_of(units),
                                                 probabilistic=probabilistic,  # spec 012, RF-2, RF-4
                                                 max_angle=max_angle)  # R01-04: the curve with the limit computed with
        self.editor.users = users
        self.editor.set_used(users)
        # «Water Parameters» of each property (spec 007, RF-23): its page in the common editor
        self.water_page = JointWaterPage(units_of(units), method)
        self.editor.add_page(self.water_page)
        #: what is random of each property (review R02-19, RF-1): only in a probabilistic analysis
        self.strength_page = None
        if probabilistic:
            from ogr_suprablock.gui.probabilistic.joint_strength import JointStrengthPage

            self.strength_page = JointStrengthPage()
            self.editor.add_page(self.strength_page)
            self.editor.changed.connect(lambda *_args: self.editor.gate_random())
            self.editor.gate_random()
        self.replace_action = QAction(self)
        self.replace_action.triggered.connect(self._pop_replace_menu)
        self._replace_button = QToolButton()
        self._replace_button.setDefaultAction(self.replace_action)
        self._replace_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        from PySide6.QtWidgets import QMenu

        self.replace_menu = QMenu(self)
        self.replace_menu.aboutToShow.connect(self._fill_replace_menu)
        row = QHBoxLayout()
        row.addWidget(self._replace_button, 0, Qt.AlignmentFlag.AlignTop)
        #: the waviness kept by a property whose model changes (review R02-23, RF-8), with room for its two lines
        self.waviness_note = note_label()
        self.waviness_note.setObjectName("waviness_note")
        self.waviness_note.setMinimumHeight(2 * self.waviness_note.fontMetrics().lineSpacing())
        row.addWidget(self.waviness_note, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.editor, 1)
        layout.addLayout(row)
        self.editor.changed.connect(self._gate)
        self.editor.changed.connect(self.changed)
        self.editor.list.currentRowChanged.connect(self._gate)
        self.replace_action.setText(tr("Replace and delete…"))
        self._gate()

    def _gate(self, *_args) -> None:
        item = self.editor.current()
        self.waviness_note.setText(self._waviness_text(item))
        if item is None or item.key not in self.editor.users:
            gate(self.replace_action, False, tr("No joint uses this property: «Delete» deletes it"))
        elif len(self.editor.items()) <= 1:
            gate(self.replace_action, False, tr("There is no other property to give its joints"))
        else:
            gate(self.replace_action, True, "")

    def _waviness_text(self, item) -> str:
        """Review R02-23, RF-8: the waviness is of the property, not of its model: with another model it stays and is
        added to the strength of the new one."""

        if item is None or item.model == self._models.setdefault(item.key, item.model) or not item.waviness:
            return ""
        from ogr_coreblock.ui.editors.joint_properties import model_name

        return tr("The waviness angle of this property, {angle}, is kept with the new model and is added to the strength "
                  "of «{model}».").format(angle=self.editor.units.text(item.waviness, Quantity.ANGLE),
                                          model=model_name(item.model))

    def _pop_replace_menu(self) -> None:
        self.replace_menu.popup(self._replace_button.mapToGlobal(self._replace_button.rect().bottomLeft()))

    def _fill_replace_menu(self) -> None:
        self.replace_menu.clear()
        current = self.editor.current()
        for item in self.editor.items():
            if current is not None and item.key != current.key:
                action = self.replace_menu.addAction(swatch(item.colour), item.name)
                action.triggered.connect(lambda _checked=False, k=item.key: self.replace_with(k))

    def replace_with(self, key: str) -> None:
        """RF-11: the joints and the bases that use the property shown take ``key``, and it is deleted."""

        current = self.editor.current()
        if current is None or current.key == key:
            return
        users = dict(self.editor.users)
        moved = users.pop(current.key, ((), ()))
        kept = users.get(key, ((), ()))
        users[key] = (tuple(sorted(set(kept[0]) | set(moved[0]), key=lambda n: (isinstance(n, str), str(n).zfill(9)))),
                      tuple(dict.fromkeys(kept[1] + moved[1])))
        self.replacements = {old: (key if new == current.key else new) for old, new in self.replacements.items()}
        self.replacements[current.key] = key
        self.editor.users = users
        self.editor.set_used(users)
        self.editor.delete()
        self._gate()
        self.changed.emit()

    def values(self) -> dict:
        items = self.editor.values()
        return {"properties": [_from_editor(item, self._before.get(item.key)) for item in items],
                "replacements": dict(self.replacements)}

    def invalid_reason(self) -> str:
        return self.editor.invalid_reason()


def open_properties(window, got: dict, method: str = "dry", probabilistic: bool = False,
                    max_angle: float | None = None) -> EditorDialog:
    """The dialog of «Joints > Properties…» over the joints the API gave; ``method``, the groundwater method of the
    project (spec 007, RF-23: only the custom pressure uses the pressure of a property); with ``probabilistic``, the
    distributions of the parameters and their correlation (spec 012); ``max_angle``, the largest angle of
    Barton-Bandis the project computes with, or None (R01-04: the curve and the tangent draw what is computed)."""

    page = JointPropertiesPage(got["joints"], got["units"], method=method, probabilistic=probabilistic,
                               max_angle=max_angle)
    return EditorDialog(page, lambda: tr("Joint properties"), window)


# ------------------------------------------------------------ the import (RF-18, RF-18b)


def _not_imported_text(key: str) -> str:
    texts = {"extra_columns": tr("columns of more"), "filters": tr("filters"), "images": tr("images"),
             "report": tr("the report"), "set_windows": tr("the windows of the sets"), "views": tr("the views"),
             "oriented_core": tr("oriented cores"), "curved_borehole": tr("curved boreholes"),
             "clinorule": tr("clinorule traverses"), "borehole_surveys": tr("borehole surveys"),
             "traverse_type_unknown": tr("traverses of an unknown kind"),
             # R02-18: the results file of version 9
             "other_files": tr("the other data inside the file"), "other_data": tr("unknown data"),
             "set_statistics": tr("the statistics of the sets (computed here)"), "user_planes": tr("the user planes"),
             "traverses": tr("the traverses"), "spacing_statistics": tr("the spacing statistics"),
             "persistence_statistics": tr("the persistence statistics")}
    return texts.get(key, key)


def import_names():
    """The names of the sets an import makes, in the language of the window (RF-18)."""

    from ogr_suprablock.core.joints.importing import ImportNames

    return ImportNames(tr("Joint set {n}"), tr("Unassigned joints"), tr("User planes"))


class ImportEditor(QWidget):
    """The options of an import (RF-18) over a file already read, with what they would bring, live.
    :meth:`values` gives the arguments of ``joints_import`` of the API; :attr:`report` what the core makes
    of them (its ``joints``, for the dialog of the orientations)."""

    changed = Signal()

    def __init__(self, joints: dict, data, path: str, parent=None) -> None:
        super().__init__(parent)
        self.joints = JOINTS.read(joints, "joints")
        self.data = data
        self.path = str(path)
        self.planes = QComboBox()
        for key, text in (("poles", tr("Every pole")), ("means", tr("The mean plane of each set of the file")),
                          ("user", tr("The user planes"))):
            self.planes.addItem(text, key)
        self.keep_sets = QCheckBox(tr("Keep the joint sets of the file"))
        self.keep_sets.setChecked(True)
        self.unassigned = QCheckBox(tr("Import the poles without a set into a set apart"))
        self.unassigned.setChecked(True)
        self.target = QComboBox()
        self.target.addItem(tr("A new joint set"), "")
        for family in self.joints.families:
            self.target.addItem(swatch(family.colour), family.name, family.key)
        self.replace = QComboBox()
        self.replace.addItem(tr("Replace them"), True)
        self.replace.addItem(tr("Add to them"), False)
        self.property = QComboBox()
        for prop in self.joints.properties:
            self.property.addItem(swatch(prop.colour), prop.name, prop.key)
        self.terzaghi = QCheckBox(tr("Terzaghi weighting"))
        self.report_label = QLabel()
        self.report_label.setWordWrap(True)
        summary = data.summary()
        # review R01-23, RF-3: each count in the singular when it is one
        poles = tr("1 pole") if summary.poles == 1 else tr("{poles} poles").format(poles=summary.poles)
        sets = tr("1 joint set") if summary.sets == 1 else tr("{sets} joint sets").format(sets=summary.sets)
        user = (tr("1 user plane") if summary.user_planes == 1 else
                tr("{user} user planes").format(user=summary.user_planes))
        found = tr("{name}: {poles}, {sets}, {user}").format(name=Path(self.path).name, poles=poles, sets=sets,
                                                             user=user)
        form = QFormLayout()
        form.addRow(_heading(found))
        form.addRow(tr("Planes to import:"), self.planes)
        form.addRow("", self.keep_sets)
        form.addRow("", self.unassigned)
        form.addRow(tr("Into the joint set:"), self.target)
        form.addRow(tr("Existing joints:"), self.replace)
        form.addRow(tr("Joint property:"), self.property)
        form.addRow("", self.terzaghi)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(form)
        layout.addWidget(self.report_label, 1)
        for combo in (self.planes, self.target, self.replace, self.property):
            combo.currentIndexChanged.connect(self._update)
        for box in (self.keep_sets, self.unassigned, self.terzaghi):
            box.toggled.connect(self._update)
        self._update()

    def values(self) -> dict:
        names = import_names()
        return {"path": self.path, "planes": self.planes.currentData(), "keep_sets": self.keep_sets.isChecked(),
                "target": self.target.currentData(), "replace": self.replace.currentData(),
                "unassigned": self.unassigned.isChecked(), "property": self.property.currentData(),
                "terzaghi": self.terzaghi.isChecked(),
                "names": {"joint_set": names.joint_set, "unassigned": names.unassigned, "user_planes": names.user_planes}}

    def options(self):
        from ogr_suprablock.core.joints.importing import ImportOptions

        values = self.values()
        return ImportOptions(values["planes"], values["keep_sets"], values["target"], values["replace"],
                             values["unassigned"], values["property"], values["terzaghi"], import_names())

    def _update(self, *_args) -> None:
        from ogr_suprablock.core.joints.importing import imported

        keep, planes = self.keep_sets.isChecked(), self.planes.currentData()
        self.unassigned.setEnabled(keep and planes == "poles")
        _say(self.unassigned, "" if self.unassigned.isEnabled() else
             tr("Only when the joint sets of the file are kept and every pole is imported"))
        self.target.setEnabled(not keep)
        _say(self.target, "" if not keep else tr("Untick «Keep the joint sets of the file» to choose a set"))
        self.terzaghi.setEnabled(planes == "means")
        _say(self.terzaghi, "" if planes == "means" else tr("Only with the mean planes of the sets"))
        self.report = imported(self.joints, self.data, self.options())
        self.report_label.setText(self.report_text())
        self.changed.emit()

    def report_text(self) -> str:
        report = self.report
        lines = []
        if report.joints is not None:
            # R01-19, RF-3: one orientation and one set in the singular, whole sentences (as the repeated ones below)
            many = report.orientations != 1
            if report.families > 1:
                lines.append(tr("{orientations} orientations will come in {families} new joint sets.").format(
                    orientations=report.orientations, families=report.families))
            elif report.families == 1:
                lines.append(tr("{orientations} orientations will come in 1 new joint set.").format(
                    orientations=report.orientations) if many else tr("1 orientation will come in 1 new joint set."))
            else:
                lines.append((tr("{orientations} orientations will come into «{name}».") if many else
                              tr("1 orientation will come into «{name}».")).format(
                    orientations=report.orientations, name=self.target.currentText()))
        else:
            lines.append(report.reason.render(tr))
        if report.repeated == 1:
            lines.append(tr("1 orientation already in its set is left out."))
        elif report.repeated:
            lines.append(tr("{count} orientations already in their set are left out.").format(count=report.repeated))
        if report.skipped:
            lines.append(tr("Rows not read: {lines}.").format(lines=", ".join(str(i.line) for i in report.skipped)))
        if report.notices:
            lines.append(tr("Rows read with a notice: {lines}.").format(
                lines=", ".join(str(i.line) for i in report.notices)))
        if report.not_imported:
            lines.append(tr("Not imported: {items}.").format(
                items=", ".join(_not_imported_text(k) for k in report.not_imported)))
        return "\n".join(lines)

    def invalid_reason(self) -> str:
        return "" if self.report.joints is not None else self.report.reason.render(tr)


def import_dialog(parent, joints: dict, path: str, units=None):
    """The import dialog over ``joints`` (as the API writes them) and the file ``path``; None, having said
    why, when the file cannot be read."""

    from ogr_suprablock.core.joints.importing import read_joint_file
    from ogr_suprablock.core.messages import ProjectError
    from ogr_suprablock.gui import questions

    try:
        data = read_joint_file(path)
    except ProjectError as error:
        questions.tell_error(parent, tr("Import Joints"), error.said.render(tr))
        return None
    return EditorDialog(ImportEditor(joints, data, path), lambda: tr("Import Joints"), parent)


def open_import(window, got: dict, path: str):
    """The dialog of «Joints > Import Joints…»: its values go to ``joints_import`` of the API."""

    return import_dialog(window, got["joints"], path)


__all__ = ["ImportEditor", "JointOrientationsEditor", "JointPropertiesPage", "combinations_text", "import_dialog",
           "note_label", "open_import", "open_orientations", "open_properties"]
