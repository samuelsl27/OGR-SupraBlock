# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«Analysis > Project Settings…» (spec 001, RF-23 to RF-27; plan, «Ajustes del proyecto»).

A tree of pages on the left and the page on the right. Each spec adds its page to :data:`PAGES`;
spec 001 brings «Units» and «Analysis», spec 004 the design factor of safety in «Analysis» and the pages
«Wedge» and «Design standard» (RF-1, RF-16, RF-17), spec 005 the orientation definition of the planar
failure in «Analysis» (RF-17), spec 006 the page «Toppling» (RF-1), spec 012 the page «Statistics» (RF-1). A page
with no field is not shown (with
no analysis registered, «Analysis» has none); a page that depends on another one links to it when the dialog
is built (``link``). The dialog edits a copy: accepting makes one step of the history,
«Project settings» (RF-18). A page says it changed with ``changed`` and why it is not valid with
``problem()``; the dialog greys OK with the first reason (B6).
"""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QRadioButton,
    QSpinBox,
    QStackedWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ogr_coreblock.design import NONE, STANDARDS, DesignStandard
from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color
from ogr_suprablock.api import units as unit_systems
from ogr_suprablock.core.messages import say
from ogr_suprablock.core.project.compute import ANALYSES


class UnitsPage(QWidget):
    """The six systems of OGR-CoreBlock 012, and the units they give (RF-23, RF-25)."""

    title = "Units"
    changed = Signal()

    def __init__(self, settings: dict) -> None:
        super().__init__()
        layout = QFormLayout(self)
        self.system = QComboBox()
        for key in unit_systems.UNIT_KEYS:
            self.system.addItem(tr(unit_systems.label(key)), key)
        self.system.currentIndexChanged.connect(self._show_units)
        layout.addRow(tr("Units"), self.system)
        self.units = QLabel()
        self.units.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addRow(tr("Resulting units"), self.units)
        self.set_values(settings)

    def _show_units(self) -> None:
        listed = unit_systems.unit_list(self.system.currentData())
        self.units.setText("\n".join(tr("{quantity}: {unit}").format(quantity=tr(name), unit=symbol)
                                     for name, symbol in listed))

    def set_values(self, settings: dict) -> None:
        self.system.setCurrentIndex(self.system.findData(settings["units"]))
        self._show_units()

    def values(self) -> dict:
        return {"units": self.system.currentData()}

    def problem(self) -> str:
        return ""


class AnalysisPage(QWidget):
    """One box per registered analysis (RF-23, RF-24, RF-27; specs 004 and 005 register the wedge and the
    planar failure), the design factor of safety (spec 004, RF-16): a number greater than 0, checked while
    it is written, and the orientation definition of the planar failure (spec 005, RF-17): grey, saying
    why, while the planar analysis is not ticked; and whether the angle of Barton-Bandis is limited to 70°
    (R01-04, RF-5), for every failure."""

    title = "Analysis"
    changed = Signal()

    def __init__(self, settings: dict) -> None:
        # imported here: the editors of OGR-CoreBlock bring the statistics and the charts with them (spec 001,
        # start in less than 3 s)
        from ogr_coreblock.ui.editors.fields import ValueBox

        super().__init__()
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.design_fs = ValueBox(minimum=0.0, include_minimum=False)
        self.design_fs.setDecimals(3)
        self.design_fs.setSingleStep(0.1)
        self.design_fs.setToolTip(tr("The factor of safety the required support pressure brings each block to"))
        form.addRow(tr("Design factor of safety:"), self.design_fs)
        layout.addLayout(form)
        layout.addWidget(QLabel(tr("Analyses to compute:")))
        self.boxes: dict[str, QCheckBox] = {}
        for key, analysis in ANALYSES.items():
            box = QCheckBox(tr(analysis.name))
            box.toggled.connect(self.changed)
            self.boxes[key] = box
            layout.addWidget(box)
        self.orientation = None
        if "planar" in ANALYSES:
            orientation = QFormLayout()
            self.orientation = QComboBox()
            self.orientation.addItem(tr("Use true dip"), "true_dip")
            self.orientation.addItem(tr("Use apparent dip"), "apparent_dip")
            self.orientation.setToolTip(tr("True dip: the 3D block of each plane. Apparent dip: each plane "
                                           "projected on the dip direction of the slope face and extruded along "
                                           "the slope (the equivalent 2D block)"))
            orientation.addRow(tr("Orientation definition:"), self.orientation)
            layout.addLayout(orientation)
            self.orientation.currentIndexChanged.connect(self.changed)
            self.boxes["planar"].toggled.connect(self._gate)
        # R01-04, RF-5: the limit of the angle of Barton-Bandis, for every failure
        self.barton_bandis = QCheckBox(tr("Limit the Barton-Bandis angle to 70°"))
        self.barton_bandis.setToolTip(tr("φr + JRC·log(JCS/σn) grows without limit at low normal stress; Barton and "
                                         "Choubey (1977) and Hoek (2007) advise not to pass 70°"))
        self.barton_bandis.toggled.connect(self.changed)
        layout.addWidget(self.barton_bandis)
        self.barton_bandis_note = QLabel(tr("Untick it only to repeat a case computed without the limit, such as "
                                            "Miller (1988): between 70° and 90° the factor of safety soars, and from "
                                            "90° on 70° is used."))
        self.barton_bandis_note.setWordWrap(True)
        layout.addWidget(self.barton_bandis_note)
        self.design_fs.valueChanged.connect(self.changed)
        self.design_fs.reason_changed.connect(self.changed)
        self.warning = QLabel()
        self.warning.setWordWrap(True)
        self.warning.setStyleSheet(f"color: {theme_color('accent')}")  # review R01-23, RF-2: the red of the theme
        layout.addWidget(self.warning)
        layout.addStretch(1)
        self.set_values(settings)

    def has_fields(self) -> bool:
        return bool(self.boxes)

    def _gate(self, *_args) -> None:
        """The orientation definition only moves the planar failure (spec 005, B6)."""

        if self.orientation is None:
            return
        on = self.boxes["planar"].isChecked()
        self.orientation.setEnabled(on)
        reason = "" if on else tr("Only the planar analysis uses it: tick «Planar»")
        self.orientation.setProperty("disabled_reason", reason)
        self.orientation.setToolTip(reason or tr("True dip: the 3D block of each plane. Apparent dip: each plane "
                                                 "projected on the dip direction of the slope face and extruded "
                                                 "along the slope (the equivalent 2D block)"))

    def set_values(self, settings: dict) -> None:
        for key, box in self.boxes.items():
            box.setChecked(settings["analyses"].get(key, True))
        if self.orientation is not None:
            index = self.orientation.findData(settings.get("orientation_definition", "true_dip"))
            self.orientation.setCurrentIndex(max(index, 0))
            self._gate()
        self.barton_bandis.setChecked(bool(settings.get("barton_bandis_limit", True)))
        self._loaded_fs = float(settings.get("design_fs", 1.0))
        self.design_fs.set_internal(self._loaded_fs)
        self._shown_fs = self.design_fs.value()

    def values(self) -> dict:
        # an untouched box gives back its datum to the last bit (it shows 3 decimals)
        fs = self._loaded_fs if self.design_fs.value() == self._shown_fs else self.design_fs.internal_value()
        values = {"analyses": {key: box.isChecked() for key, box in self.boxes.items()}, "design_fs": fs,
                  "barton_bandis_limit": self.barton_bandis.isChecked()}
        if self.orientation is not None:
            values["orientation_definition"] = self.orientation.currentData()
        return values

    def problem(self) -> str:
        if self.design_fs.invalid_reason():
            return tr("{field}: {reason}").format(field=tr("Design factor of safety"), reason=self.design_fs.invalid_reason())
        if self.boxes and not any(box.isChecked() for box in self.boxes.values()):
            return say("settings.no_analysis", path=tr("Analyses")).render(tr)
        return ""


class WedgePage(QWidget):
    """The shape of the block of the wedge analysis and the socket wedges (spec 004, RF-1): the box is
    off, saying why, but with a basal joint. Both are grey, saying why, while the wedge analysis is not ticked in
    «Analysis» (review R01-40, RF-1), as the page «Toppling»."""

    title = "Wedge"
    changed = Signal()

    def __init__(self, settings: dict) -> None:
        super().__init__()
        layout = QFormLayout(self)
        self.shape = QComboBox()
        self.shape.addItem(tr("Wedge"), "wedge")
        self.shape.addItem(tr("Basal joint"), "basal_joint")
        layout.addRow(tr("Block shape:"), self.shape)
        self.sockets = QCheckBox(tr("Include socket wedges"))
        layout.addRow("", self.sockets)
        self.note = QLabel(tr("With a basal joint the slope length and the bench width must be given, and the "
                              "basal joint set appears in «Joints > Orientations…»."))
        self.note.setWordWrap(True)
        layout.addRow("", self.note)
        self.on = True
        self.shape.currentIndexChanged.connect(self._gate)
        self.shape.currentIndexChanged.connect(self.changed)
        self.sockets.toggled.connect(self.changed)
        self.set_values(settings)

    def has_fields(self) -> bool:
        return "wedge" in ANALYSES

    def link(self, pages) -> None:
        """Enabled while «Wedge» is ticked in «Analysis» (B6; review R01-40, RF-1)."""

        analysis = next((p for p in pages if isinstance(p, AnalysisPage)), None)
        box = analysis.boxes.get("wedge") if analysis is not None else None
        if box is not None:
            box.toggled.connect(self.gate)
            self.gate(box.isChecked())

    def gate(self, on: bool) -> None:
        self.on = on
        self._gate()

    def _gate(self, *_args) -> None:
        off = "" if self.on else tr("Only the wedge analysis uses it: tick «Wedge» in «Analysis»")
        self.shape.setEnabled(self.on)
        self.shape.setToolTip(off)
        self.shape.setProperty("disabled_reason", off)
        basal = self.shape.currentData() == "basal_joint"
        self.sockets.setEnabled(self.on and basal)
        reason = off or ("" if basal else tr("Only with a basal joint: a tetrahedral wedge always reaches the crest"))
        self.sockets.setToolTip(reason)
        self.sockets.setProperty("disabled_reason", reason)
        self.note.setVisible(basal)

    def set_values(self, settings: dict) -> None:
        self.shape.setCurrentIndex(max(self.shape.findData(settings.get("wedge_shape", "wedge")), 0))
        self.sockets.setChecked(bool(settings.get("socket_wedges", False)))
        self._gate()

    def values(self) -> dict:
        return {"wedge_shape": self.shape.currentData(), "socket_wedges": self.sockets.isChecked()}

    def problem(self) -> str:
        return ""


class TopplingPage(QWidget):
    """The generation of the toppling blocks (spec 006, RF-1), the toppling model (spec 018, RF-1) and whether the bolts
    inside the blocks act as a force couple (spec 009, RF-14) and give their tensile capacity alone (R02-15, RF-4): grey,
    saying why, while the toppling analysis is not ticked in «Analysis», the box of the couple while the project has no
    bolt, and the other while it has none with more limits than its tension (``settings["has_bolts"]`` and
    ``settings["has_strength_bolts"]``, which the window adds)."""

    title = "Toppling"
    changed = Signal()

    def __init__(self, settings: dict) -> None:
        super().__init__()
        layout = QFormLayout(self)
        self.generation = QComboBox()
        self.generation.addItem(tr("Equal area"), "equal_area")
        self.generation.addItem(tr("Goodman and Bray"), "goodman_bray")
        layout.addRow(tr("Block generation:"), self.generation)
        self.note = QLabel(tr("Equal area: the top of each block cuts the slope surface in its middle, so the "
                              "blocks fill the section. Goodman and Bray: the heights of their paper (1976), "
                              "which may jump when the spacing changes."))
        self.note.setWordWrap(True)
        layout.addRow("", self.note)
        # spec 018, RF-1: the toppling model
        self.model = QComboBox()
        self.model.addItem(tr("Block toppling"), "block")
        self.model.addItem(tr("Block flexure toppling"), "block_flexure")
        layout.addRow(tr("Toppling model:"), self.model)
        self.model_note = QLabel(tr("Block toppling: the blocks topple or slide on a stepped base (Goodman and Bray "
                                    "1976). Block flexure toppling: on a straight base perpendicular to the joint, "
                                    "blocks that topple or slide alternate with columns that bend or shear through "
                                    "the intact rock (Amini, Majdi and Veshadi 2012); the moment the columns resist "
                                    "is calibrated against finite element results."))
        self.model_note.setWordWrap(True)
        layout.addRow("", self.model_note)
        self.couple = QCheckBox(tr("Internal bolts act as a force couple"))
        layout.addRow("", self.couple)
        # R02-15, RF-4: the rule of the program of reference, to compare
        self.tension = QCheckBox(tr("Bolts with their tensile capacity alone"))
        layout.addRow("", self.tension)
        self.tension_note = QLabel(tr("To compare with programs that do so. It leaves out the pullout, the plate and the "
                                      "anchor of each bolt, so the factor of safety may be too high: do not use it to "
                                      "design."))
        self.tension_note.setWordWrap(True)
        layout.addRow("", self.tension_note)
        self.has_strength_bolts = bool(settings.get("has_strength_bolts", True))
        self.has_bolts = bool(settings.get("has_bolts", True))
        self.generation.currentIndexChanged.connect(self.changed)
        self.model.currentIndexChanged.connect(self.changed)
        self.couple.toggled.connect(self.changed)
        self.tension.toggled.connect(self.changed)
        self.set_values(settings)
        self.gate(True)

    def has_fields(self) -> bool:
        return "toppling" in ANALYSES

    def link(self, pages) -> None:
        """Enabled while «Toppling» is ticked in «Analysis» (B6)."""

        analysis = next((p for p in pages if isinstance(p, AnalysisPage)), None)
        box = analysis.boxes.get("toppling") if analysis is not None else None
        if box is not None:
            box.toggled.connect(self.gate)
            self.gate(box.isChecked())

    def gate(self, on: bool) -> None:
        reason = "" if on else tr("Only the toppling analysis uses it: tick «Toppling» in «Analysis»")
        for box in (self.generation, self.model):
            box.setEnabled(on)
            box.setToolTip(reason)
            box.setProperty("disabled_reason", reason)
        # the couple moves nothing without bolts (rule 7; spec 009, RF-14)
        couple = on and self.has_bolts
        why = reason or ("" if self.has_bolts else tr("Only with bolts: add them in «Support»"))
        self.couple.setEnabled(couple)
        self.couple.setToolTip(why)
        self.couple.setProperty("disabled_reason", why)
        # nor the tensile capacity alone without a bolt that has other limits (R02-15, RF-4)
        why = reason or ("" if self.has_strength_bolts else
                         tr("Only with bolts that are neither a simple force nor user-defined: add them in «Support»"))
        self.tension.setEnabled(on and self.has_strength_bolts)
        self.tension.setToolTip(why)
        self.tension.setProperty("disabled_reason", why)

    def set_values(self, settings: dict) -> None:
        index = self.generation.findData(settings.get("block_generation", "equal_area"))
        self.generation.setCurrentIndex(max(index, 0))
        self.model.setCurrentIndex(max(self.model.findData(settings.get("toppling_model", "block")), 0))
        self.couple.setChecked(bool(settings.get("bolt_force_couple", False)))
        self.tension.setChecked(bool(settings.get("bolt_tension_only", False)))

    def values(self) -> dict:
        return {"block_generation": self.generation.currentData(), "toppling_model": self.model.currentData(),
                "bolt_force_couple": self.couple.isChecked(), "bolt_tension_only": self.tension.isChecked()}

    def problem(self) -> str:
        return ""


class SelectingNumber(QSpinBox):
    """A whole number that selects its text when it takes the focus (B8)."""

    def focusInEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().focusInEvent(event)
        from PySide6.QtCore import QTimer

        QTimer.singleShot(0, self.selectAll)


class StatisticsPage(QWidget):
    """The analysis type, the sampling method, the number of samples and the seed of a probabilistic analysis (spec
    012, RF-1, RF-9): the sampling grey, saying why, while the analysis is deterministic, and the seed while it is
    variable."""

    title = "Statistics"
    changed = Signal()

    def __init__(self, settings: dict) -> None:
        super().__init__()
        from ogr_suprablock.core.project.sections import MOST_SAMPLES

        layout = QFormLayout(self)
        self.kind = QComboBox()
        self.kind.addItem(tr("Deterministic"), False)
        self.kind.addItem(tr("Probabilistic"), True)
        layout.addRow(tr("Analysis type:"), self.kind)
        self.sampling = QComboBox()
        self.sampling.addItem(tr("Latin Hypercube"), "latin_hypercube")
        self.sampling.addItem(tr("Monte Carlo"), "monte_carlo")
        layout.addRow(tr("Sampling method:"), self.sampling)
        self.samples = SelectingNumber()
        self.samples.setRange(1, MOST_SAMPLES)
        self.samples.setGroupSeparatorShown(False)
        layout.addRow(tr("Number of samples:"), self.samples)
        self.constant = QRadioButton(tr("Constant seed:"))
        self.variable = QRadioButton(tr("Variable seed based on time"))
        group = QButtonGroup(self)
        group.addButton(self.constant)
        group.addButton(self.variable)
        self.seed = SelectingNumber()
        self.seed.setRange(0, 2 ** 31 - 1)
        seed_row = QHBoxLayout()
        seed_row.addWidget(self.constant)
        seed_row.addWidget(self.seed, 1)
        layout.addRow(tr("Random numbers:"), seed_row)
        layout.addRow("", self.variable)
        self.note = QLabel(tr("With the same seed and the same data the analysis gives the same results; the seed "
                              "used is kept with them, also when it is variable."))
        self.note.setWordWrap(True)
        layout.addRow("", self.note)
        for signal in (self.kind.currentIndexChanged, self.sampling.currentIndexChanged, self.samples.valueChanged,
                       self.constant.toggled, self.seed.valueChanged):
            signal.connect(self._gate)
            signal.connect(self.changed)
        self.set_values(settings)

    def has_fields(self) -> bool:
        """Only with a failure that can be sampled (specs 004–006)."""

        return any(key in ANALYSES for key in ("wedge", "planar", "toppling"))

    def _gate(self, *_args) -> None:
        on = bool(self.kind.currentData())
        reason = "" if on else tr("Only in a probabilistic analysis: choose it in «Analysis type»")
        for widget in (self.sampling, self.samples, self.constant, self.variable):
            widget.setEnabled(on)
            widget.setToolTip(reason)
            widget.setProperty("disabled_reason", reason)
        seed_on = on and self.constant.isChecked()
        why = reason or ("" if self.constant.isChecked() else tr("The seed is taken from the clock at each "
                                                                 "calculation"))
        self.seed.setEnabled(seed_on)
        self.seed.setToolTip(why)
        self.seed.setProperty("disabled_reason", why)

    def set_values(self, settings: dict) -> None:
        self.kind.setCurrentIndex(1 if settings.get("probabilistic", False) else 0)
        self.sampling.setCurrentIndex(max(self.sampling.findData(settings.get("sampling", "latin_hypercube")), 0))
        self.samples.setValue(int(settings.get("samples", 1000)))
        constant = bool(settings.get("constant_seed", True))
        self.constant.setChecked(constant)
        self.variable.setChecked(not constant)
        self.seed.setValue(int(settings.get("seed", 10116)))
        self._gate()

    def values(self) -> dict:
        return {"probabilistic": bool(self.kind.currentData()), "sampling": self.sampling.currentData(),
                "samples": self.samples.value(), "constant_seed": self.constant.isChecked(), "seed": self.seed.value()}

    def problem(self) -> str:
        return ""


def _standard(data: dict, predefined: bool = True) -> DesignStandard:
    """A standard as the API writes it (``settings_get``)."""

    if predefined and data.get("predefined"):
        return STANDARDS[data["name"]]
    return DesignStandard(data["name"], tuple(data["factors"]))


def _written(standard: DesignStandard, predefined: bool = True) -> dict:
    data = {"name": standard.name}
    if predefined:
        data["predefined"] = bool(standard.predefined)
    data["factors"] = [float(v) for v in standard.factors]
    return data


class DesignStandardPage(QWidget):
    """The design standard of the project with the editor of OGR-CoreBlock 016c (spec 004, RF-17): the
    predefined ones and those of the user, which are kept in the project."""

    title = "Design standard"
    changed = Signal()

    def __init__(self, settings: dict) -> None:
        super().__init__()
        self.layout_ = QVBoxLayout(self)
        self.layout_.setContentsMargins(0, 0, 0, 0)
        self.editor = None
        self.set_values(settings)

    def has_fields(self) -> bool:
        return bool(ANALYSES)  # a standard changes the result of an analysis

    def set_values(self, settings: dict) -> None:
        # imported here: the editors of OGR-CoreBlock bring the statistics with them (spec 001, start)
        from ogr_coreblock.ui.editors.standards import DesignStandardEditor

        users = [_standard(s, False) for s in settings.get("user_standards", [])]
        chosen = settings.get("design_standard") or _written(NONE)
        if self.editor is not None:
            self.layout_.removeWidget(self.editor)
            self.editor.deleteLater()
        from ogr_suprablock.gui.factor_uses import FACTOR_USES

        # what each factor acts on, under the table and in its rows (review R01-20, RF-2; OGR-CoreBlock 016, RF-34)
        self.editor = DesignStandardEditor(users, chosen["name"], factor_uses=FACTOR_USES)
        # the long names of Eurocode 7 would widen the dialog past 1366 px: the list of «Start from» shows
        # what fits, and the whole name in its drop-down (B8; spec 001, 1366 × 768)
        self.editor.base_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.editor.base_combo.setMinimumContentsLength(16)
        self.editor.changed.connect(self.changed)
        self.layout_.addWidget(self.editor)

    def values(self) -> dict:
        choice = self.editor.values()
        return {"design_standard": _written(choice.selected),
                "user_standards": [_written(s, False) for s in choice.standards]}

    def problem(self) -> str:
        return self.editor.invalid_reason()


#: the pages of the dialog, in order; each spec adds its own
PAGES: list[Callable[[dict], QWidget]] = [UnitsPage, AnalysisPage, WedgePage, TopplingPage, StatisticsPage,
                                          DesignStandardPage]
#: the factory settings «Restore original program defaults» puts back (RF-26; specs 004 to 006)
FACTORY = {"units": unit_systems.DEFAULT_UNITS, "design_fs": 1.0, "design_standard": _written(NONE),
           "wedge_shape": "wedge", "socket_wedges": False, "orientation_definition": "true_dip",
           "block_generation": "equal_area", "toppling_model": "block", "bolt_force_couple": False,
           "bolt_tension_only": False,  # R02-15
           # spec 012, RF-1
           "probabilistic": False, "sampling": "latin_hypercube", "samples": 1000, "constant_seed": True, "seed": 10116,
           "barton_bandis_limit": True}  # R01-04


class ProjectSettingsDialog(QDialog):
    """``settings`` is what ``settings_get`` gives. ``on_defaults(values)`` stores the user's
    defaults and ``on_forget()`` forgets them (the window passes them; RF-26)."""

    def __init__(self, parent, settings: dict, on_defaults: Callable[[dict], None],
                 on_forget: Callable[[], None]) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Project Settings"))
        self._on_defaults, self._on_forget = on_defaults, on_forget
        self.pages: list[QWidget] = []
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.stack = QStackedWidget()
        for make in PAGES:
            page = make(settings)
            if hasattr(page, "has_fields") and not page.has_fields():
                page.deleteLater()
                continue
            self.pages.append(page)
            self.stack.addWidget(page)
            QTreeWidgetItem(self.tree, [tr(page.title)])
            page.changed.connect(self._check)
        for page in self.pages:
            if hasattr(page, "link"):
                page.link(self.pages)
        self.tree.currentItemChanged.connect(lambda *_: self.stack.setCurrentIndex(
            self.tree.indexOfTopLevelItem(self.tree.currentItem())))
        self.tree.setCurrentItem(self.tree.topLevelItem(0))
        self.tree.setMaximumWidth(180)

        body = QHBoxLayout()
        body.addWidget(self.tree)
        body.addWidget(self.stack, 1)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.ok = self.buttons.button(QDialogButtonBox.StandardButton.Ok)
        self.ok.setText(tr("OK"))
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("Cancel"))
        self.defaults = QPushButton(tr("Defaults…"))
        menu = QMenu(self.defaults)
        self.make_default = menu.addAction(tr("Make current settings the default"))
        self.make_default.triggered.connect(lambda: self._on_defaults(self.values()))
        self.restore = menu.addAction(tr("Restore original program defaults"))
        self.restore.triggered.connect(self.restore_factory)
        self.defaults.setMenu(menu)
        self.buttons.addButton(self.defaults, QDialogButtonBox.ButtonRole.ResetRole)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(body, 1)
        layout.addWidget(self.buttons)
        self._check()
        # review R01-39: the pages scroll instead of growing the dialog (choosing a standard added rows and moved OK);
        # OGR-GUI's, as OGR-CoreBlock's EditorDialog (its spec 016, RF-38)
        from ogr_ui.dialog_size import hold_buttons

        self.scroll = hold_buttons(self, self.stack, QSize(520, 340))

    def page(self, title: str) -> QWidget | None:
        return next((p for p in self.pages if p.title == title), None)

    def values(self) -> dict:
        merged: dict = {}
        for page in self.pages:
            merged.update(page.values())
        return merged

    def _check(self) -> None:
        """RF-24: a page that is not valid says why, and OK says it too while it is disabled."""

        problems = [p.problem() for p in self.pages]
        for page, problem in zip(self.pages, problems):
            if hasattr(page, "warning"):
                page.warning.setText(problem)
        first = next((p for p in problems if p), "")
        self.ok.setEnabled(not first)
        self.ok.setToolTip(first)

    def restore_factory(self) -> None:
        values = {**FACTORY, "analyses": {key: True for key in ANALYSES},
                  "user_standards": self.values().get("user_standards", [])}  # the user's standards are kept
        for page in self.pages:
            page.set_values(values)
        self._check()
        self._on_forget()

    def accept(self) -> None:
        if not self.ok.isEnabled():
            return
        super().accept()

