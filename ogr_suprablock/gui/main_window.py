# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The main window of one project (spec 001, RF-9 to RF-11, RF-15 to RF-22, RF-29 to RF-32,
RF-34).

One window per project, all in one process (RF-13; the controller is ``gui.app``). The window holds
no model: it shows the document the API keeps and edits it through the operations of the API
(RF-35), so a window can be rebuilt (a change of language, RF-33) without losing anything.
"""

from __future__ import annotations

import math
from pathlib import Path

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QLabel, QMainWindow, QMenu, QMessageBox, QToolButton
from shiboken6 import isValid

from ogr_ui import command_search, disabled_reasons, themes
from ogr_ui.background import TaskCancelled, run_task
from ogr_ui.i18n import tr
from ogr_ui.numbers import format_number
from ogr_ui.widgets.status_bar import ElidingStatusBar
from ogr_suprablock.api.ops import call
from ogr_suprablock.api.ops.results import lower_limit_note_of
from ogr_suprablock.core.messages import ProjectError, Said, Term, said_of, say
from ogr_suprablock.core.project.compute import ANALYSES
from ogr_suprablock.core.project.document import State
from ogr_suprablock.core.slope.crack import crack_warnings
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.toppling.warnings import toppling_warnings
from ogr_suprablock.core.water.model import project_water_problems
from ogr_suprablock.gui import questions
from ogr_suprablock.gui.actions import ACTIONS, ICONS, TOOLBAR, gate, menus_in_use
from ogr_suprablock.gui.app_icon import app_icon
from ogr_suprablock.gui.dialog_place import open_placed
from ogr_suprablock.gui.history_dialog import HistoryDialog, step_names
from ogr_suprablock.gui.joint_panel import JointPanel
from ogr_suprablock.gui.project_settings import ProjectSettingsDialog
from ogr_suprablock.gui.status_labels import NotesLabel, StatusLabel
from ogr_suprablock.gui.views.common import all_excluded_title, analysis_icon, analysis_name, excluded_by_filter
from ogr_suprablock.gui.views.controller import ViewsController


#: how long after the window is shown the 3D views start loading (spec 010, decision 9): the window paints first
LOAD_DELAY_MS = 300


def text_of(said: Said) -> str:
    """A message of the core in the language of the interface."""

    return said.render(tr)


class ProjectFile:
    """What ``ogr_ui.file_folders`` reads of a window's project: its file (review R01-15, RF-2).

    The project of a window is ``window.document`` (the API keeps it); without ``window.project.file_path`` the file
    dialogs never started in the folder of the project, and went to Documents."""

    def __init__(self, window: "MainWindow") -> None:
        self._window = window

    @property
    def file_path(self):
        return self._window.document.path



def rows_exported(rows: int) -> str:
    """Review R01-23, RF-3: what a table or a chart exported says, in the singular for one row."""

    return tr("1 row exported to {name}") if rows == 1 else tr("{rows} rows exported to {name}")

class MainWindow(QMainWindow):
    def __init__(self, app, project_id: str) -> None:
        super().__init__()
        self.app = app
        self.project_id = project_id
        # spec 020, RF-3: the program's icon also in a window built without the controller of python -m (its dialogs
        # and the report window take their parent's)
        self.setWindowIcon(app_icon())
        #: True while the controller closes this window itself (exit, a new language): no question
        self.closing_quietly = False
        self.actions_by_key: dict[str, QAction] = {}
        self.menus: dict[str, QMenu] = {}
        self.history_dialog: HistoryDialog | None = None
        #: the dialog of the bolt patterns while it is aside for a click in a view (R02-17, RF-2)
        self._locating = None
        self._orders_off: list[QAction] = []
        #: the folder used last in this window, this session (``ogr_ui.file_folders``; R01-15, RF-2)
        self._own_folder: str | None = None
        self._build_actions()
        self._build_menus()
        self._build_toolbar()
        self._build_status_bar()
        self._build_joint_panel()
        # spec 010: the tabs of the views, the table and the legend in the centre
        self.views = ViewsController(self)
        self.setCentralWidget(self.views.central)
        self._shown_once = False
        self.reasons = disabled_reasons.install(self)
        self.resize(1280, 800)
        self.refresh()

    # -------------------------------------------------------- what it shows

    @property
    def document(self):
        return self.app.workspace.get(self.project_id)

    # -------------------------------------------------------- where the file dialogs start (R01-15, RF-2)

    @property
    def project(self) -> ProjectFile:
        """For ``ogr_ui.file_folders``: the file of the project, whose folder is the second place a dialog starts."""

        return ProjectFile(self)

    @property
    def _last_folder(self) -> str | None:
        """For ``ogr_ui.file_folders``, which reads it first: the folder used last in this window; without one, and
        without a file of the project (whose folder comes next), the folder used last in the program, in this
        session or an earlier one."""

        if self._own_folder:
            return self._own_folder
        return self.app.last_folder() if self.document.path is None else None

    @_last_folder.setter
    def _last_folder(self, folder) -> None:
        # ``file_folders.remember_folder`` and the folder dialogs of ``gui.questions`` set it
        self._own_folder = str(folder) if folder else None
        self.app.set_last_folder(self._own_folder)

    def busy(self) -> bool:
        """A calculation of this window is running, or one of its dialogs is open: rebuilding it
        now (a new language) would lose them (spec 001, «Casos límite»)."""

        if getattr(self, "task_worker", None) is not None or self._locating is not None:
            return True
        dialogs = (getattr(self, "settings_dialog", None), self.history_dialog, getattr(self, "slope_dialog", None),
                   getattr(self, "joint_dialog", None), getattr(self, "water_dialog", None),
                   getattr(self, "load_dialog", None), getattr(self, "support_dialog", None),
                   getattr(self, "views_dialog", None), getattr(self, "contour_dialog", None),
                   getattr(self, "sensitivity_dialog", None), getattr(self, "chart_dialog", None),
                   getattr(self, "summary_dialog", None), getattr(self, "report_window", None),  # spec 016
                   getattr(self, "page_dialog", None),  # review R02-25
                   getattr(self, "batch_dialog", None),  # spec 017
                   getattr(self, "critical_crack_dialog", None))  # review R01-35
        # a dialog deletes itself when it closes: what is left of it is no open dialog
        return any(dialog is not None and isValid(dialog) and dialog.isVisible() for dialog in dialogs)

    def project_name(self) -> str:
        document = self.document
        if document.path is not None:
            return document.path.name
        if document.name:  # an example (R02-22, RF-3)
            return document.name
        return tr("Project {number}").format(number=self.project_id.lstrip("p"))

    # -------------------------------------------------------- building

    def _build_actions(self) -> None:
        for spec in ACTIONS:
            if spec.common:
                # made by OGR-GUI with its text, Ctrl+K as a window shortcut, and added to the window
                action = command_search.install(self).action
            else:
                action = QAction(tr(spec.text), self)
                if spec.shortcut:
                    action.setShortcut(QKeySequence(spec.shortcut))
                    # the window's shortcut: it answers wherever the focus is in the window (B7, RF-34)
                    action.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
                action.setCheckable(spec.checkable)
                action.triggered.connect(getattr(self, f"do_{spec.key}"))
                self.addAction(action)  # shortcuts work even with the menu bar hidden
                # its English name for the command search, whatever the language shown (RF-28)
                action.setProperty(command_search.TR_KEY, spec.text)
                if spec.words:  # R01-19, RF-5: found by them too, in English and in the language shown
                    action.setProperty(command_search.SEARCH_WORDS, list(spec.words))
            if spec.tip:
                action.setStatusTip(tr(spec.tip))
                action.setProperty("tip", tr(spec.tip))
            action.setData(spec.key)
            self.actions_by_key[spec.key] = action

    def _build_menus(self) -> None:
        bar = self.menuBar()
        for key, title in menus_in_use():
            menu = bar.addMenu(tr(title))
            menu.setObjectName(f"menu_{key}")
            self.menus[key] = menu
        for spec in ACTIONS:
            menu = self.menus[spec.menu]
            if spec.separator_before:
                menu.addSeparator()
            menu.addAction(self.actions_by_key[spec.key])
            if spec.key == "open":
                self.recent_menu = menu.addMenu(tr("Open Recent"))
                self.recent_menu.aboutToShow.connect(self._fill_recent)
                self._fill_recent()
                self._build_examples(menu)
        self.menus["window"].aboutToShow.connect(self._fill_window_menu)
        self._fill_window_menu()
        # spec 010, B7: the orders of the 3D view in view, in the menu «View» (those of its context menu)
        self.view3d_menu = QMenu(tr("3D View"), self)
        self.view3d_menu.setObjectName("menu_view3d")
        self.menus["view"].insertMenu(self.actions_by_key["show_section_2d"], self.view3d_menu)
        self.view3d_menu.aboutToShow.connect(self._fill_view3d_menu)

    def _build_toolbar(self) -> None:
        self.toolbar = self.addToolBar(tr("Main"))
        self.toolbar.setObjectName("main_toolbar")
        self.toolbar.setMovable(False)
        for key in TOOLBAR:
            self.toolbar.addAction(self.actions_by_key[key])
        self.set_toolbar_icons()
        # the history of the model as the drop down of Undo (RF-18)
        self.undo_menu = QMenu(self)
        self.undo_menu.aboutToShow.connect(self._fill_undo_menu)
        button = self.toolbar.widgetForAction(self.actions_by_key["undo"])
        if isinstance(button, QToolButton):
            button.setMenu(self.undo_menu)
            button.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        self.actions_by_key["show_toolbar"].setChecked(True)

    def set_toolbar_icons(self) -> None:
        """R01-15, RF-5: the suite's icon of each order of the tool bar, built in the theme now active (an icon keeps
        the colours it was built with: the controller calls this again when the theme changes)."""

        from ogr_ui.resources.icons import icon

        for key, name in ICONS.items():
            self.actions_by_key[key].setIcon(icon(name))

    def set_status_icons(self) -> None:
        """Review R01-23, RF-1: the icon of each failure in the status bar, drawn in the theme now active (the
        controller calls this again when the theme changes, as :meth:`set_toolbar_icons`)."""

        for key in ("wedge", "planar", "toppling"):
            self.status_slot(f"{key}_icon").setPixmap(analysis_icon(key))

    def _build_status_bar(self) -> None:
        bar = ElidingStatusBar(self)
        self.setStatusBar(bar)
        # review R01-36, RF-1: no label of the bar asks for its whole text as the least width of the window
        #: the state of the calculation (RF-32)
        self.calc_label = StatusLabel()
        self.calc_label.setObjectName("calc_state")
        #: what each analysis says when it is disabled or failed (RF-21, RF-27); how many, and a click to see them all,
        #: when they do not fit (R01-36, RF-3)
        self.notes_label = NotesLabel()
        self.notes_label.setObjectName("analysis_notes")
        self.notes_label.clicked.connect(self.do_calculation_warnings)
        bar.addPermanentWidget(self.notes_label)
        bar.addPermanentWidget(self.calc_label)
        #: the places other specs fill (FS of each failure, block viewed, filter, coordinates: spec 010)
        self.status_slots: dict[str, QLabel] = {}
        self.actions_by_key["show_status_bar"].setChecked(True)
        # spec 010, RF-22: the factor of safety of each failure with its icon, the block in view, the filter, what is
        # under the pointer and the mode of the data tips, in this order
        for key in ("wedge", "planar", "toppling"):
            self.status_slot(f"{key}_icon").setVisible(False)
            self.status_slot(key).setVisible(False)
        self.set_status_icons()
        # mode_filter: spec 015, RF-3; minimum_size: review R01-12, RF-2
        for key in ("support", "viewing", "filter", "mode_filter", "minimum_size", "hover"):
            self.status_slot(key).setVisible(False)

    def _build_joint_panel(self) -> None:
        """The orientations of the joints in a side panel (spec 003, RF-24)."""

        self.joint_panel = JointPanel(self)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.joint_panel)
        action = self.actions_by_key["show_joint_panel"]
        action.setChecked(True)
        self.joint_panel.visibilityChanged.connect(
            lambda _visible: action.setChecked(not self.joint_panel.isHidden()))
        self.actions_by_key["show_excluded_joints"].setChecked(True)  # review R02-21, RF-2

    def status_slot(self, key: str) -> QLabel:
        """A permanent place of the status bar, made the first time a spec asks for it (RF-32), left of the
        state of the calculation and in the order they are asked for (the wedge, the planar failure, the toppling)."""

        if key not in self.status_slots:
            # review R01-36, RF-1: a text that never widens the window; an icon is a picture of its own size
            label = QLabel() if key.endswith("_icon") else StatusLabel()
            label.setObjectName(f"slot_{key}")
            self.statusBar().insertPermanentWidget(len(self.status_slots), label)
            self.status_slots[key] = label
        return self.status_slots[key]

    # -------------------------------------------------------- refreshing (RF-15, RF-18, RF-29, RF-32)

    def refresh(self) -> None:
        document = self.document
        self._refresh_properties_limit()
        self._drop_surface_question()  # review R02-23, RF-7
        self.setWindowTitle(tr("{name}[*] — OGR SupraBlock").format(name=self.project_name()))
        self.setWindowModified(document.modified)
        history = document.history
        undo, redo = self.actions_by_key["undo"], self.actions_by_key["redo"]
        gate(undo, history.can_undo(), tr("There is nothing to undo"))
        undo.setText(tr("Undo: {step}").format(step=tr(history.undo_name())) if history.can_undo() else tr("Undo"))
        gate(redo, history.can_redo(), tr("There is nothing to redo"))
        redo.setText(tr("Redo: {step}").format(step=tr(history.redo_name())) if history.can_redo() else tr("Redo"))
        for action, short in ((undo, tr("Undo")), (redo, tr("Redo"))):
            action.setIconText(short)  # the tool bar keeps its short name; the step is in its tip
            action.setToolTip(action.text())
        gate(self.actions_by_key["history"], bool(history.steps()), tr("The model has not been changed yet"))
        # review R01-25, RF-8: a spot bolt needs a bolt property and a 3D view to click on
        placing = self.actions_by_key["place_spot_bolt"]
        gate(placing, bool(document.project.section("support").bolt_properties),
             tr("There is no bolt property: define one in «Support > Bolt Properties…»"))
        gate(self.actions_by_key["open_location"], document.path is not None,
             tr("The project has never been saved: it has no folder yet"))
        if not ANALYSES:
            gate(self.actions_by_key["compute"], False, tr("There is no analysis to compute yet"))
        else:
            gate(self.actions_by_key["compute"], bool(document.out_of_date()),
                 tr("The results already belong to the model"))
        self.actions_by_key["auto_compute"].setChecked(self.app.auto_compute)
        self.show_theme()
        # the phreatic surface (spec 007, RF-21): added once, then edited and deleted
        surface = bool(document.project.section("water").phreatic_surface)
        gate(self.actions_by_key["phreatic_add"], not surface,
             tr("There is already a phreatic surface: edit it with «Edit Phreatic Surface…»"))
        for key in ("phreatic_edit", "phreatic_delete"):
            gate(self.actions_by_key[key], surface, tr("There is no phreatic surface: add it with «Add Phreatic "
                                                       "Surface…»"))
        if hasattr(self, "joint_panel"):
            self.joint_panel.refresh()
        self._show_calculation()
        if self.history_dialog is not None:
            self.history_dialog.refresh()
        summary = getattr(self, "summary_window", None)
        if summary is not None:  # spec 012, RF-19: it follows the results
            from shiboken6 import isValid

            if isValid(summary) and summary.isVisible():
                summary.refresh()
        if hasattr(self, "views") and self.views.alive():
            self.views.refresh()
            self.refresh_actions()
            self._refresh_scale_dialog()  # spec 015: the current values follow the results

    def _show_calculation(self, computing: bool = False) -> None:
        document = self.document
        states = document.states()
        if computing:
            state = tr("Computing…")
        elif any(s in (State.STALE, State.MISSING) for s in states.values()):
            state = tr("Results not computed")
        else:
            state = tr("Ready")
        self.calc_label.setText(state)
        notes = []
        for key, s in states.items():
            if s is State.DISABLED:
                notes.append(text_of(say("compute.disabled", analysis=Term(ANALYSES[key].name))))
            elif s is State.FAILED:
                notes.append(text_of(document.results[key].error))
        # what the water says while it is computed: the phreatic surface missing (spec 007, RF-13), «percent filled»
        # without its crack or with the toppling (review R01-30, RF-3)
        notes += [text_of(said) for said in project_water_problems(document.project)]
        # review R01-25, RF-3: a load the design standard makes nil, said beside the results
        from ogr_suprablock.core.loads.blocks import project_cancelled_loads

        notes += [text_of(said) for said in project_cancelled_loads(document.project)]
        # what the toppling warns: upslope toppling, point loads left out (spec 008, RF-14, RF-17), each warning once
        # with its joints or how many samples (review R01-36, RF-2: one per sample made the window too wide to be)
        toppling = document.results.get("toppling")
        if states.get("toppling") is State.CURRENT and toppling is not None and toppling.data:
            notes += [text_of(said) for said in toppling_warnings(toppling.data)]
        # review R01-26, RF-5: the samples computed in this process because the processes did not start or stopped,
        # said once although the three failures say it
        from ogr_suprablock.core.probabilistic.pool import processes_notes

        for key, found in document.results.items():
            if states.get(key) is State.CURRENT and found is not None and found.data:
                notes += [text for text in (text_of(said) for said in processes_notes(found.data)) if text not in notes]
        # R01-34, RF-2: the wedges and planar blocks the tension crack does not reach, computed without it, said once
        for key in ("wedge", "planar"):
            found = document.results.get(key)
            if states.get(key) is State.CURRENT and found is not None and found.data:
                notes += [text_of(said) for said in crack_warnings(key, found.data)]
                # R02-08, RF-1: the spot bolts that go through none of its blocks
                notes += [text_of(said_of(warning)) for warning in found.data.get("warnings") or ()]
        # what the optimization of the bolt pattern says (spec 009, RF-17, RF-18)
        optimization = self._optimization(states)
        if optimization is not None and optimization.get("reason"):
            reason = optimization["reason"]
            notes.append(text_of(said_of(reason)))  # review R01-05, RF-4: with the block, a message in it
        self.notes_label.set_notes(notes)
        # review R01-36, RF-3: every warning in a list, from the menu as from a click on them
        gate(self.actions_by_key["calculation_warnings"], bool(notes), tr("The calculation has given no warning"))
        dialog = getattr(self, "warnings_dialog", None)
        if dialog is not None and isValid(dialog) and dialog.isVisible():
            dialog.set_notes(notes)
        self._show_wedge(states)
        self._show_planar(states)
        self._show_toppling(states)
        self._show_spacing(optimization)
        self._show_mode_filter()  # spec 015, RF-3
        self._show_minimum_size(states)  # review R01-12, RF-2

    def _show_wedge(self, states) -> None:
        """The minimum FS of the wedges in the status bar, with its criterion (spec 004, RF-5, RF-11, RF-13,
        RF-17; B5, B11): «no wedge is formed» with the most frequent reason in its tip, «stable without
        limit», and «(over-design factor)» with a design standard. Shown only while the result belongs to
        the model."""

        data = self._current_data(states, "wedge")
        if data is None:
            return
        tip = ""
        if data.get("min_fs") is None:
            text = tr("Wedge: no wedge is formed") if not excluded_by_filter(data) else \
                all_excluded_title("wedge", data)
            tip = self._reason_of(data)
        elif math.isinf(data["min_fs"]):
            text = tr("Wedge: stable without limit")
        else:
            text = tr("Wedge FS: {fs}").format(fs=format_number(data["min_fs"], 3))
            critical = next((w for w in data["wedges"] if w["id"] == data["critical"]), None)
            if critical is not None:
                if self._several_sets():  # review R02-21, RF-1: each by its set and its number in it
                    tip = tr("Critical wedge: {joints}").format(
                        joints="; ".join(self._joint_name(j) for j in critical["joints"]))
                else:
                    tip = tr("Critical wedge: joints {joints}").format(
                        joints=", ".join(str(j) for j in critical["joints"]))
        self._show_slot("wedge", data, text, tip)

    def _several_sets(self) -> bool:
        return len(self.document.project.section("joints").families) > 1

    def _joint_name(self, number: int) -> str:
        """A joint by its set and its number in it, with several sets (review R02-21, RF-1)."""

        from ogr_suprablock.core.views.columns import context, joint_text

        return joint_text(number, context(self.document.project)).shown(tr)

    def _show_planar(self, states) -> None:
        """The minimum FS of the planar blocks in the status bar, as that of the wedges (spec 005, RF-14,
        RF-15; B5, B11), and «(2D equivalent)» with the apparent dip."""

        data = self._current_data(states, "planar")
        if data is None:
            return
        tip = ""
        if data.get("min_fs") is None:
            text = tr("Planar: no planar block is formed") if not excluded_by_filter(data) else \
                all_excluded_title("planar", data)
            tip = self._reason_of(data)
        elif math.isinf(data["min_fs"]):
            text = tr("Planar: stable without limit")
        else:
            text = tr("Planar FS: {fs}").format(fs=format_number(data["min_fs"], 3))
            critical = next((b for b in data["blocks"] if b["id"] == data["critical"]), None)
            if critical is not None:
                if self._several_sets():  # review R02-21, RF-1
                    tip = tr("Critical planar block: {joint}").format(joint=self._joint_name(critical["joint"]))
                else:
                    tip = tr("Critical planar block: joint {joint}").format(joint=critical["joint"])
        if data.get("orientation_definition") == "apparent_dip":
            text += " " + tr("(2D equivalent)")
            note = tr("With the apparent dip each plane is projected on the dip direction of the slope face: the "
                      "equivalent 2D block.")
            tip = f"{tip}\n{note}" if tip else note
        self._show_slot("planar", data, text, tip)

    def _show_toppling(self, states) -> None:
        """The minimum FS of the toppling in the status bar, as that of the wedges (spec 006, RF-20, RF-21; B5,
        B11): «≥» or «≤» when it stopped at a limit, and in its tip the critical joint and its blocks by mode."""

        data = self._current_data(states, "toppling")
        if data is None:
            return
        tip = ""
        if data.get("min_fs") is None:
            text = tr("Toppling: no toppling block is formed")
            tip = self._reason_of(data)
        else:
            fs = format_number(data["min_fs"], 3)
            limited = data.get("limited")
            if limited == "upper":
                text = tr("Toppling FS: ≥ {fs}").format(fs=fs)
            elif limited == "lower":
                text = tr("Toppling FS: ≤ {fs}").format(fs=fs)
            else:
                text = tr("Toppling FS: {fs}").format(fs=fs)
            critical = next((o for o in data["orientations"] if o["id"] == data["critical"]), None)
            joint = None
            if critical is not None:  # review R02-21, RF-1: with several sets, by its set and its number in it
                joint = self._joint_name(critical["joint"]) if self._several_sets() else critical["joint"]
            if critical is not None and "blocks" not in critical:  # a sampled joint keeps no blocks (spec 012)
                tip = tr("Critical toppling joint: {joint}, of sample {sample}").format(joint=joint,
                                                                                      sample=critical.get("sample"))
            elif critical is not None and critical.get("model") == "block_flexure":  # spec 018, RF-12
                modes = [b["mode"] for b in critical["blocks"]]
                tip = tr("Critical toppling joint: {joint}; blocks: {toppling} toppling, {sliding} sliding, "
                         "{flexural} bending, {shearing} shearing, {stable} stable").format(
                    joint=joint, toppling=modes.count("toppling"), sliding=modes.count("sliding"),
                    flexural=modes.count("flexural"), shearing=modes.count("shearing"), stable=modes.count("stable"))
            elif critical is not None:
                modes = [b["mode"] for b in critical["blocks"]]
                tip = tr("Critical toppling joint: {joint}; blocks: {toppling} toppling, {sliding} sliding, "
                         "{stable} stable").format(joint=joint, toppling=modes.count("toppling"),
                                                   sliding=modes.count("sliding"), stable=modes.count("stable"))
            if limited is not None:
                note = tr("The factor of safety of the toppling is kept between 0.1 and 25.")
                tip = f"{tip}\n{note}" if tip else note
            if critical is not None and limited == "lower":  # review R01-28, RF-2: which block fails and why
                why = lower_limit_note_of(critical, tr)
                tip = f"{tip}\n{why}" if why else tip
        self._show_slot("toppling", data, text, tip)

    def _optimization(self, states, current: bool = True):
        """The optimization of the bolt pattern of the current results (spec 009, RF-16), or None; without ``current``,
        that of the last ones, whatever model they are of (R02-14, RF-2)."""

        for key in ("wedge", "planar", "toppling"):
            result = self.document.results.get(key)
            if (states.get(key) is State.CURRENT or not current) and result is not None and result.data:
                found = result.data.get("optimization")
                if found is not None:
                    return found
        return None

    def _show_spacing(self, optimization) -> None:
        """«Bolt pattern spacing: Sh × Sv» in the status bar while a pattern is optimized (spec 009, RF-16)."""

        slot = self.status_slot("support")
        if optimization is None or optimization.get("horizontal_spacing") is None:
            slot.setVisible(False)
            return
        from ogr_suprablock.gui.support_dialogs import spacing_text

        slot.setText(spacing_text(optimization))
        reason = optimization.get("reason")
        slot.setToolTip(text_of(said_of(reason)) if reason else
                        tr("The largest spacing with which every block reaches the design factor of safety"))
        slot.setVisible(True)

    def _current_data(self, states, key: str):
        """The result of the analysis ``key`` while it belongs to the model; its slot hidden otherwise."""

        if key not in states:
            return None
        result = self.document.results.get(key)
        if states[key] is not State.CURRENT or result is None or result.data is None:
            self.status_slot(key).setVisible(False)
            if f"{key}_icon" in self.status_slots:
                self.status_slots[f"{key}_icon"].setVisible(False)
            return None
        return result.data

    @staticmethod
    def _reason_of(data) -> str:
        reason = data.get("reason")
        return text_of(Said(reason["code"], reason.get("fields", {}))) if reason else ""

    def _show_slot(self, key: str, data, text: str, tip: str) -> None:
        """The slot of a failure with «(over-design factor)» when there is a design standard (spec 004,
        RF-17)."""

        if data.get("over_design"):
            text += " " + tr("(over-design factor)")
            note = tr("With a design standard the factor of safety is an over-design factor: it must be greater "
                      "than 1.")
            tip = f"{tip}\n{note}" if tip else note
        slot = self.status_slot(key)
        slot.setText(text)
        slot.setToolTip(tip)
        slot.setVisible(True)
        if f"{key}_icon" in self.status_slots:
            self.status_slots[f"{key}_icon"].setVisible(True)

    # -------------------------------------------------------- the API, and what follows a change

    def run_raw(self, name: str, **arguments):
        """An operation of the API on this project; its error goes up (the report window says it: spec 016)."""

        return call(self.app.workspace, name, project_id=self.project_id, **arguments)

    def run(self, name: str, **arguments):
        """An operation of the API on this project; its error is said, and None returned."""

        try:
            return call(self.app.workspace, name, project_id=self.project_id, **arguments)
        except ProjectError as error:
            self.statusBar().showMessage(text_of(error.said), 10000)
            return None

    def changed(self) -> None:
        """After every change of the model: compute what is out of date if the user wants it
        (RF-19, RF-20), then show it."""

        if self.app.auto_compute:
            self.recompute()
        else:
            self.refresh()

    def recompute(self) -> None:
        """RF-19, RF-22: the quick analyses here, the long ones in the background with Cancel."""

        out = self.document.out_of_date()
        from ogr_suprablock.core.support.optimize import optimizing

        searching = optimizing(self.document.project)  # spec 009, RF-16: the search of the spacing may be long
        # spec 012, RF-8: a probabilistic analysis is always long (in the background, with its progress and Cancel)
        sampling = self.document.project.section("settings").probabilistic
        long = [k for k in out if ANALYSES[k].may_be_long or searching or sampling]
        quick = [k for k in out if k not in long]
        self._show_calculation(computing=True)
        if quick:
            self.run("compute", analyses=quick)
        if long:
            try:
                run_task(self, lambda progress: call(self.app.workspace, "compute", project_id=self.project_id,
                                                     analyses=long, progress=progress), tr("Computing"))
            except TaskCancelled:
                self.statusBar().showMessage(text_of(say("compute.cancelled")), 10000)
        self.refresh()

    # -------------------------------------------------------- File (RF-9 to RF-11, RF-17)

    def do_new(self) -> None:
        self.app.new_project()

    def do_open(self) -> None:
        path = questions.open_path(self)
        if path:
            self.app.open_paths([path], self)

    def do_open_location(self) -> None:
        if self.document.path is not None:
            questions.reveal(self.document.path.parent)

    def do_save(self) -> bool:
        return self.save(as_new=False)

    def do_save_as(self) -> bool:
        return self.save(as_new=True)

    def save(self, as_new: bool) -> bool:
        """RF-10, RF-11: save, asking where when there is no file yet; a file changed on disk asks
        before it is replaced; a file that cannot be written says why and offers another."""

        document = self.document
        path = None
        if as_new or document.path is None:
            path = questions.save_path(self, document.path.name if document.path else self.project_name())
            if not path:
                return False
        error = self._save_to(path, overwrite=False)
        if error is not None and error.code == "file.changed_on_disk":
            answer = questions.ask_changed_on_disk(self, document.path.name)
            if answer == questions.SAVE_AS:
                return self.save(as_new=True)
            if answer != questions.OVERWRITE:
                return False
            error = self._save_to(None, overwrite=True)
        if error is not None:
            questions.tell_error(self, tr("Save"), text_of(error))
            return False if as_new else self.save(as_new=True)
        self.app.add_recent(self.document.path)
        self.statusBar().showMessage(tr("Saved {name}").format(name=self.document.path.name), 5000)
        self.refresh()
        return True

    def _save_to(self, path, overwrite: bool) -> Said | None:
        try:
            call(self.app.workspace, "project_save", project_id=self.project_id, path=path, overwrite=overwrite)
        except ProjectError as error:
            return error.said
        return None

    # -------------------------------------------------------- the summary, the report, the outputs (spec 016)

    def do_project_summary(self):
        """RF-1: the project summary, applied as one step by the API; «Defaults…» keeps the author and the company."""

        from ogr_coreblock.ui.editors.fields import EditorDialog

        from ogr_suprablock.gui.report.summary_dialog import SummaryEditor

        found = self.run("summary_get")
        if found is None:
            return None
        editor = SummaryEditor(found)
        editor.make_default.connect(self._summary_default)
        editor.forget_default.connect(self._forget_summary_default)
        dialog = EditorDialog(editor, lambda: tr("Project Summary"), self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(self.apply_summary)
        self.summary_dialog = dialog
        open_placed(dialog)
        return dialog

    def _summary_default(self, author: str, company: str) -> None:
        self.app.save_summary_defaults(author, company)
        self.statusBar().showMessage(tr("New projects will take this author and company"), 8000)

    def _forget_summary_default(self) -> None:
        self.app.forget_summary_defaults()
        self.statusBar().showMessage(tr("New projects will have no author nor company"), 8000)

    def apply_summary(self, values: dict) -> None:
        if self.run("summary_set", **values) is not None:
            self.refresh()

    def do_report_generator(self):
        """RF-3: the report window of this project (one: a second order brings it to the front)."""

        from ogr_suprablock.gui.report.window import ReportWindow

        window = getattr(self, "report_window", None)
        if window is not None and isValid(window) and window.isVisible():
            window.raise_()
            window.activateWindow()
            window.fill()
            return window
        window = ReportWindow(self)
        window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.report_window = window
        window.show()
        window.fill()  # once it is seen: it says that it prepares the report (R01-10, RF-5)
        return window

    def print_footer(self) -> str:
        """RF-2: the project summary at the foot of a printed view, or the text of «Page Setup…» (review R02-25,
        RF-5)."""

        page = self.document.project.section("report").view_page
        if page.own_footer:
            return page.footer.strip()

        from ogr_suprablock.api.report.builder import footer_text
        from ogr_suprablock.api.report.context import Context

        return footer_text(Context(self.app.workspace, self.project_id, tr))

    def do_print_view(self) -> bool:
        """RF-13: the view or the chart in view on paper, with a preview and the summary at its foot."""

        from ogr_suprablock.gui.report.printing import paint_view

        self.views.ensure_loaded()
        image, footer = self.views.image(), self.print_footer()
        header = self.document.project.section("report").view_page.header.strip()  # review R02-25, RF-5
        return bool(questions.print_preview(self, lambda device: paint_view(device, image, footer, header)))

    def do_page_setup(self):
        """Review R02-25, RF-5: the header and the footer of the printed views; one step of the history."""

        from ogr_coreblock.ui.editors import EditorDialog

        from ogr_suprablock.gui.report.page_setup import PageSetupEditor

        editor = PageSetupEditor(self.document.project.section("report").view_page)
        dialog = EditorDialog(editor, lambda: tr("Page Setup"), self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(self.apply_page_setup)
        self.page_dialog = dialog
        open_placed(dialog)
        return dialog

    def apply_page_setup(self, values: dict) -> None:
        if self.run("report_options_set", view_page=values) is not None:
            self.refresh()

    def do_export_geometry(self) -> bool:
        """RF-12: the slope, the blocks, their joints, the water and the bolts to DXF or OBJ."""

        path, blocks, separate = questions.geometry_file(self, Path(self.project_name()).stem)
        if not path:
            return False
        viewed = dict(getattr(self.views.state, "viewed", {}) or {})
        done = self.run("geometry_export", path=path, blocks=blocks, viewed=viewed, separate=separate)
        if done is None:
            return False
        self.statusBar().showMessage(tr("3D geometry written to {name}").format(name=Path(path).name), 8000)
        return True

    def do_batch_compute(self) -> None:
        """«Batch Compute…» (spec 017, RF-12): the dialog of the queue, not modal."""

        from ogr_suprablock.gui.batch_dialog import BatchDialog

        dialog = BatchDialog(self)
        self.batch_dialog = dialog
        open_placed(dialog, modal=False)

    def do_close(self) -> None:
        self.close()

    def do_preferences(self) -> None:
        self.app.show_preferences(self)

    def do_exit(self) -> None:
        self.app.exit()

    def _fill_recent(self) -> None:
        self.recent_menu.clear()
        recent = self.app.recent_files()
        if not recent:
            empty = self.recent_menu.addAction(tr("No recent files"))
            gate(empty, False, tr("No project has been opened or saved yet"))
            return
        for path in recent:
            action = self.recent_menu.addAction(Path(path).name)
            action.setStatusTip(path)
            action.setData(path)
            action.triggered.connect(lambda _=False, p=path: self.app.open_recent(p, self))

    def _build_examples(self, menu: QMenu) -> None:
        """R02-22, RF-1: the example models by failure; the status bar says what was published of each, and where."""

        self.examples_menu = menu.addMenu(tr("Open Example"))
        self.examples_menu.setObjectName("menu_examples")
        failure = None
        for example in call(self.app.workspace, "example_list")["examples"]:
            if failure not in (None, example["failure"]):
                self.examples_menu.addSeparator()
            failure = example["failure"]
            action = self.examples_menu.addAction(tr(example["title"]))
            action.setStatusTip(" ".join(tr(example[k]) for k in ("published", "source") if example[k]))
            action.setData(example["key"])
            action.triggered.connect(lambda _=False, key=example["key"]: self.app.open_example(key, self))

    # -------------------------------------------------------- Edit (RF-18)

    def do_undo(self) -> None:
        if self.run("undo", compute=False) is not None:
            self.changed()

    def do_redo(self) -> None:
        if self.run("redo", compute=False) is not None:
            self.changed()

    def go_to_step(self, index: int) -> None:
        if self.run("history_go_to", index=index, compute=False) is not None:
            self.changed()

    def do_history(self) -> None:
        if self.history_dialog is None:
            self.history_dialog = HistoryDialog(self)
            self.history_dialog.destroyed.connect(lambda *_: setattr(self, "history_dialog", None))
        open_placed(self.history_dialog, modal=False)
        self.history_dialog.raise_()

    def _fill_undo_menu(self) -> None:
        self.undo_menu.clear()
        history = self.document.history
        names = step_names(history)
        for index in range(len(names) - 1, -1, -1):  # the newest first
            action = self.undo_menu.addAction(names[index])
            action.setCheckable(True)
            action.setChecked(index == history.index)
            action.triggered.connect(lambda _=False, i=index: self.go_to_step(i))

    # -------------------------------------------------------- View

    def do_show_toolbar(self, shown: bool) -> None:
        self.toolbar.setVisible(shown)

    def do_show_status_bar(self, shown: bool) -> None:
        self.statusBar().setVisible(shown)

    def do_show_joint_panel(self, shown: bool) -> None:
        self.joint_panel.setVisible(shown)

    def do_show_excluded_joints(self, shown: bool) -> None:
        self.joint_panel.show_excluded(shown)

    def do_dark_theme(self, on: bool) -> None:
        """Review R02-25, RF-2: as «Preferences…» does, in every window and kept for the next session."""

        self.app.change_theme("dark" if on else "light")

    def show_theme(self) -> None:
        """The mark of «Dark Theme» says the theme active, wherever it was changed (review R02-25, RF-2)."""

        self.actions_by_key["dark_theme"].setChecked(themes.current_theme(self.app.qapp) == "dark")

    # -------------------------------------------------------- Analysis (RF-19 to RF-27)

    def do_compute(self) -> None:
        self.recompute()

    def do_auto_compute(self, on: bool) -> None:
        self.app.set_auto_compute(on)

    def do_calculation_warnings(self) -> None:
        """Every warning of the calculation in a list that is not modal and follows the results (review R01-36,
        RF-3): the status bar says only how many when they do not fit."""

        if not self.notes_label.notes:
            return
        from ogr_suprablock.gui.warnings_dialog import WarningsDialog

        dialog = getattr(self, "warnings_dialog", None)
        if dialog is None or not isValid(dialog):
            dialog = self.warnings_dialog = WarningsDialog(self)
        dialog.set_notes(self.notes_label.notes)
        open_placed(dialog, modal=False)
        dialog.raise_()

    def do_project_settings(self) -> None:
        settings = self.run("settings_get")
        if settings is None:
            return
        # the box of the force couple moves nothing without bolts (spec 009, RF-14)
        # nor that of their tensile capacity alone without one that has other limits (R02-15, RF-4)
        support = self.document.project.section("support")
        settings = {**settings, "has_bolts": support.has_bolts(), "has_strength_bolts": support.has_strength_bolts()}
        dialog = ProjectSettingsDialog(self, settings, self.app.save_user_defaults, self.app.forget_user_defaults)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.accepted.connect(lambda: self.apply_settings(dialog.values()))
        self.settings_dialog = dialog
        open_placed(dialog)

    #: more samples than these ask first (spec 012, casos límite), with the time a sample takes on one process
    MANY_SAMPLES, SECONDS_PER_SAMPLE = 100_000, 0.03

    def active_analyses(self) -> tuple[str, ...]:
        """The analyses on in the settings: the dialogs grey the data only the others use (review R01-40, RF-1)."""

        return tuple(self.document.project.section("settings").active())

    def probabilistic(self) -> bool:
        """Whether the analysis of the project is probabilistic (spec 012)."""

        return bool(self.document.project.section("settings").probabilistic)

    def apply_settings(self, values: dict) -> None:
        samples = int(values.get("samples", 0) or 0)
        if values.get("probabilistic") and samples > self.MANY_SAMPLES:
            from ogr_suprablock.core.probabilistic.pool import workers

            minutes = samples * self.SECONDS_PER_SAMPLE / workers() / 60.0
            if not questions.ask_many_samples(self, samples, minutes):
                return
        summary = self.run("settings_set", compute=False, **values)
        if summary is not None:
            self.changed()
            if "automatic_length" in summary:  # review R02-04, RF-3: the automatic length followed the units
                said = summary["automatic_length"]
                self.statusBar().showMessage(text_of(say(said["code"], **said["fields"])), 15000)

    # -------------------------------------------------------- Slope (spec 002, RF-13 to RF-22)

    # The editors of OGR-CoreBlock 016 bring statistics and charts with them (≈ 2.5 s of imports): they
    # are imported when a slope dialog is first opened, not at start (spec 001, «Rendimiento»).

    def do_slope_geometry(self) -> None:
        from ogr_suprablock.gui.slope_dialogs import SlopeGeometryEditor

        self._open_slope(lambda got: SlopeGeometryEditor(got["slope"], got["units"],
                                                         probabilistic=got["probabilistic"],
                                                         swept=got["bench_design"],
                                                         analyses=self.active_analyses()),
                         lambda: tr("Slope Geometry"), "slope_geometry_set")

    def do_slope_properties(self) -> None:
        from ogr_suprablock.gui.slope_dialogs import SlopePropertiesEditor

        filled = self._filled_block()
        # the material and the water of the slope (spec 007, RF-22)
        # spec 018, RF-3: the intact rock only with the block flexure toppling
        flexure = self.document.project.section("settings").toppling_model == "block_flexure"
        self._open_slope(lambda got: SlopePropertiesEditor(got["slope"], got["units"], got["water"],
                                                           probabilistic=got["probabilistic"], flexure=flexure,
                                                           analyses=self.active_analyses(), filled=filled),
                         lambda: tr("Slope Properties"), "slope_properties_set")

    def _filled_block(self) -> dict | None:
        """Review R02-23, RF-4: the critical planar block, to say where the water «percent filled» comes to in it: its
        joint and its heights (``planar_heights``). None without a deterministic result of the model as it is."""

        data = self.views.current("planar")
        if not data or "probabilistic" in data:
            return None
        row = next((r for r in data["blocks"] if r["id"] == data["critical"]), None)
        if row is None:
            return None
        from ogr_suprablock.core.views.geometry import planar_heights

        heights = planar_heights(self.document.project, row)
        return None if heights is None else {**heights, "block": self._joint_name(row["joint"])}

    def _open_slope(self, make, title, operation: str) -> None:
        """The dialog of OGR-CoreBlock 016 around the editor, modal to this window (RF-19: the model
        and the units do not change under it) and without waiting (``open``)."""

        from ogr_coreblock.ui.editors.fields import EditorDialog

        got = self.run("slope_get")
        if got is None:
            return
        got = {**got, "probabilistic": self.probabilistic(),  # spec 012, RF-2: the buttons of the distributions
               # spec 013, RF-17: the bench design does not sample the dip of the face nor the bench width
               "bench_design": self.probabilistic() and self.document.project.section("bench").design.active}
        dialog = EditorDialog(make(got), title, self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(lambda values: self.apply_slope(operation, values))
        self.slope_dialog = dialog
        open_placed(dialog)

    def apply_slope(self, operation: str, values: dict) -> None:
        """Apply or OK: one step of the history through the API (RF-18), then compute and show."""

        if self.run(operation, compute=False, **values) is not None:
            self.changed()

    # -------------------------------------------------------- The phreatic surface (spec 007, RF-18 to RF-21)

    def do_phreatic_add(self) -> None:
        """Spec 010, RF-26: the points are clicked on the 2D section of the tab of an analysis (from «All Analyses»,
        that of the active one); «t» opens the table of spec 007 (RF-18) with the two points at the elevation of the
        groundwater."""

        if not self.views.start_phreatic():
            self._open_surface(self._default_surface())
        self.refresh_actions()

    def _default_surface(self) -> list:
        """Spec 007, RF-18: two points at the elevation of the groundwater, from the toe of the slope to one height of
        the slope behind the crest. The toe, which the program computes, with the decimals of the coordinates (review
        R01-18, RF-3: it proposed -7.279404685); the elevation and the height, which the user gave, as they are."""

        project = self.document.project
        slope = project.section("slope")
        geometry = slope_geometry(slope)
        height = slope.face.height
        toe = -height / math.tan(math.radians(geometry.face_angle)) if geometry.face_angle is not None else -height
        elevation = project.section("water").groundwater.elevation
        return [(self.proposed(toe), elevation), (height, elevation)]

    def proposed(self, value: float) -> float:
        """A coordinate the program proposes (a point it computes or a click), in m, rounded to the decimals of the
        coordinates of the project in its length unit (review R01-18, RF-3); what the user types is not rounded."""

        from ogr_coreblock.units import Quantity

        from ogr_suprablock.gui.slope_dialogs import units_of

        project = self.document.project
        units = units_of(project.units)
        places = int(project.section("views").display["decimals"]["coordinate"])
        return units.internal(round(units.shown(float(value), Quantity.COORDINATE), places), Quantity.COORDINATE)

    def surface_drawn(self, points) -> None:
        """Spec 010, RF-26: the points clicked on the 2D section, as proposed (review R01-18, RF-3), put in one step."""

        self.apply_surface({"points": [[self.proposed(x), self.proposed(z)] for x, z in points]})

    def do_phreatic_edit(self) -> None:
        self._open_surface(list(self.document.project.section("water").phreatic_surface))

    def _open_surface(self, points) -> None:
        """The table of the points in the dialog of OGR-CoreBlock 016, modal to this window, applied through the API."""

        from ogr_coreblock.ui.editors.fields import EditorDialog

        from ogr_suprablock.gui.slope_dialogs import units_of
        from ogr_suprablock.gui.water_dialogs import PhreaticSurfaceEditor

        editor = PhreaticSurfaceEditor(points, units_of(self.document.project.units),
                                       method=self.document.project.section("water").groundwater.method)
        dialog = EditorDialog(editor, lambda: tr("Phreatic Surface"), self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        # review R01-18, RF-1: the method that uses the surface is offered once, when the table closes (OK, or Apply
        # and then Cancel): while it is open the question could not be answered
        put = {"surface": False}

        def applied(values) -> None:
            put["surface"] = self.apply_surface(values, offer=False) or put["surface"]

        dialog.applied.connect(applied)
        dialog.finished.connect(lambda _result: put["surface"] and self.offer_surface_method())
        self.water_dialog = dialog
        open_placed(dialog)

    def apply_surface(self, values: dict, offer: bool = True) -> bool:
        """The phreatic surface in one step through the API; whether it was put. With ``offer``, the method that uses
        it is offered if the one chosen does not (review R01-18, RF-1)."""

        if self.run("phreatic_surface_set", compute=False, **values) is None:
            return False
        self.changed()
        if offer:
            self.offer_surface_method()
        return True

    def offer_surface_method(self) -> None:
        """Review R01-18, RF-1: a phreatic surface put while the method of the groundwater does not use it (it was
        drawn with «Elevation» and the factor of safety did not change, without a word). A question that blocks
        nothing (B9; no modal dialog in tested code) offers «Water surface» as its own step of the history, which Undo
        takes back leaving the surface; or keeping the method, which may be chosen on purpose. One at a time."""

        from ogr_suprablock.core.water.model import WATER_SURFACE
        from ogr_suprablock.gui.water_dialogs import METHOD_NAMES

        water = self.document.project.section("water")
        method = water.groundwater.method
        if method == WATER_SURFACE or len(water.phreatic_surface) < 2:
            return
        box = getattr(self, "surface_question", None)
        if box is not None and isValid(box) and box.isVisible():
            return
        name = tr(METHOD_NAMES[method])
        box = QMessageBox(QMessageBox.Icon.Question, tr("Phreatic Surface"),
                          tr("The groundwater method is «{method}»: the phreatic surface is not used in the "
                             "calculation. Only the method «Water surface» uses it.").format(method=name),
                          QMessageBox.StandardButton.NoButton, self)
        use = box.addButton(tr("Use «Water surface»"), QMessageBox.ButtonRole.AcceptRole)
        box.addButton(tr("Keep «{method}»").format(method=name), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(use)
        box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        box.setWindowModality(Qt.WindowModality.NonModal)
        box.buttonClicked.connect(lambda button: button is use and self._use_surface_method())
        self.surface_question, self._asked_method = box, method
        open_placed(box, modal=False)

    def _drop_surface_question(self) -> None:
        """Review R02-23, RF-7: the question of :meth:`offer_surface_method` goes when what it says is no longer true: the
        method is another one, or there is no surface. It stayed saying that the method was «Elevation» with «Water
        surface» already chosen."""

        box = getattr(self, "surface_question", None)
        if box is None or not isValid(box) or not box.isVisible():
            return
        water = self.document.project.section("water")
        if water.groundwater.method != self._asked_method or len(water.phreatic_surface) < 2:
            box.close()

    def _use_surface_method(self) -> None:
        from ogr_suprablock.core.water.model import WATER_SURFACE

        water = self.document.project.section("water")
        if water.groundwater.method == WATER_SURFACE or len(water.phreatic_surface) < 2:
            return  # changed meanwhile: nothing left to offer
        if self.run("slope_properties_set", water={"groundwater": {"method": WATER_SURFACE}},
                    compute=False) is not None:
            self.changed()

    def do_phreatic_delete(self) -> None:
        """RF-20: without confirmation; Undo brings it back (B9)."""

        if self.run("phreatic_surface_delete", compute=False) is not None:
            self.changed()

    # -------------------------------------------------------- Loading (spec 008, RF-22)

    def do_pressure_loads(self) -> None:
        from ogr_suprablock.gui.load_dialogs import PressureEditor

        standard = self.document.project.section("settings").design_standard
        self._open_loads(lambda got, units: PressureEditor(got["loads"], units, got["design"],
                                                           normals=got.get("normal_directions"), standard=standard,
                                                           probabilistic=self.probabilistic()),
                         lambda: tr("Pressure Loading"), "pressure_loads_set")

    def do_seismic_load(self) -> None:
        from ogr_suprablock.gui.load_dialogs import SeismicEditor

        self._open_loads(lambda got, units: SeismicEditor(got["loads"], units,
                                                          probabilistic=self.probabilistic()),
                         lambda: tr("Seismic Loading"), "seismic_load_set")

    def do_point_loads(self) -> None:
        from ogr_suprablock.gui.load_dialogs import PointLoadsEditor

        height = self.document.project.section("slope").face.height
        self._open_loads(lambda got, units: PointLoadsEditor(got["loads"], units, height, got["design"],
                                                             probabilistic=self.probabilistic(),
                                                             normals=got.get("normal_directions"),
                                                             standard=self.document.project.section(
                                                                 "settings").design_standard),
                         lambda: tr("Define Point Loads"), "point_loads_set")

    def do_force_application(self) -> None:
        from ogr_suprablock.gui.load_dialogs import ForceApplicationEditor

        flexure = self.document.project.section("settings").toppling_model == "block_flexure"  # spec 018, RF-4
        # review R01-40, RF-1: only the toppling uses the point of application
        toppling = "toppling" in self.active_analyses()
        self._open_loads(lambda got, units: ForceApplicationEditor(got["loads"], units,
                                                                   probabilistic=self.probabilistic(),
                                                                   flexure=flexure, toppling=toppling),
                         lambda: tr("Point of Force Application"), "force_application_set")

    def _open_loads(self, make, title, operation: str) -> None:
        """The editor in the dialog of OGR-CoreBlock 016, modal to this window, applied through the API (RF-21)."""

        from ogr_coreblock.ui.editors.fields import EditorDialog

        from ogr_suprablock.gui.slope_dialogs import units_of

        got = self.run("loads_get")
        if got is None:
            return
        dialog = EditorDialog(make(got, units_of(got["units"])), title, self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(lambda values: self.apply_loads(operation, values))
        self.load_dialog = dialog
        open_placed(dialog)

    def apply_loads(self, operation: str, values: dict) -> None:
        if self.run(operation, compute=False, **values) is not None:
            self.changed()

    # -------------------------------------------------------- Support (spec 009, RF-4, RF-7, RF-9, RF-10, RF-23)

    def do_bolt_properties(self) -> None:
        from ogr_suprablock.gui.support_dialogs import BoltPropertiesPage

        standard = self.document.project.section("settings").design_standard
        self._open_support(lambda got, units: BoltPropertiesPage(got, units, standard), lambda: tr("Bolt properties"),
                           "bolt_properties_set")

    def do_bolt_statistics(self) -> None:
        """Review R01-31, RF-4: the variables of the bolt properties in use in one table, applied as «Bolt
        properties»."""

        from ogr_suprablock.gui.probabilistic.bolt_statistics import BoltStatisticsEditor

        self._open_support(lambda got, units: BoltStatisticsEditor(got, units), lambda: tr("Bolt Statistics"),
                           "bolt_properties_set")

    def edit_bolt(self, source: str) -> None:
        """R02-17, RF-3: the dialog of the pattern or the spot bolt ``source`` («pattern:1»), with it chosen. A result
        older than the model may name one that is no longer there: the dialog opens as from the menu."""

        kind, _, number = source.partition(":")
        key = "bolt_patterns" if kind == "pattern" else "spot_bolts"
        if not self.actions_by_key[key].isEnabled():
            return
        dialog = self.do_bolt_patterns() if kind == "pattern" else self.do_spot_bolts()
        if dialog is not None and int(number) <= dialog.editor.list.count():
            dialog.editor.list.setCurrentRow(int(number) - 1)

    def do_bolt_patterns(self):
        from ogr_suprablock.gui.support_dialogs import BoltPatternsEditor

        # review R01-05, RF-5: the spacing the last calculation applied, with what the optimization said
        states = self.document.states()
        optimization, last = self._optimization(states), self._optimization(states, current=False)
        dialog = self._open_support(lambda got, units: BoltPatternsEditor(got, units, probabilistic=self.probabilistic(),
                                                                          optimization=optimization, last=last),
                                    lambda: tr("Bolt Patterns"), "bolt_patterns_set")
        if dialog is not None:
            dialog.editor.location_requested.connect(self.choose_pattern_location)
        return dialog

    # -------------------------------------------------------- the place of a pattern with a click (R02-17, RF-2)

    def choose_pattern_location(self) -> None:
        """«Select Location…» of the bolt patterns: the dialog goes aside, with what is typed in it, until a left click
        on the slope face or the upper face of a 3D view, or Esc. Meanwhile, as while it is open, nothing changes the
        model: the menus, the tool bar and the joint panel are off, and the orders too, for their shortcuts."""

        self.do_place_spot_bolt(False)
        self._locating, self._dialog_place = self.support_dialog, self.support_dialog.pos()
        self._locating.hide()
        self._orders_off = [a for a in self.actions_by_key.values() if a.isEnabled()]
        for action in self._orders_off:
            action.setEnabled(False)
        for widget in (self.menuBar(), self.toolbar, self.joint_panel):
            widget.setEnabled(False)
        self._pick_in_views(self.locate_pattern, self.leave_pattern_location)
        self.activateWindow()
        self.statusBar().showMessage(tr("Click on the slope face or the upper face of a 3D view: a bolt of the first row "
                                        "of the pattern goes there; Esc cancels"))

    def locate_pattern(self, start, direction) -> bool:
        """RF-2: the pattern shown in the dialog, through the point of the slope the line of sight (``start``,
        ``direction``) meets first; off the slope it says so and goes on waiting (RF-2b). Whether it was placed."""

        from ogr_suprablock.core.support.layout import spot_on_slope

        place = spot_on_slope(self.document.project.section("slope"), start, direction)
        if place is None:
            self.statusBar().showMessage(tr("That is not the slope face nor the upper face: click on one of them; Esc "
                                            "cancels"))
            return False
        self._locating.editor.set_location(place.face, place.horizontal, place.vertical)
        self.leave_pattern_location()
        return True

    def leave_pattern_location(self) -> None:
        """The dialog of the patterns back where it was."""

        dialog, self._locating = self._locating, None
        self._pick_in_views(None)
        for item in (*self._orders_off, self.menuBar(), self.toolbar, self.joint_panel):
            item.setEnabled(True)
        self.statusBar().clearMessage()
        if dialog is not None and isValid(dialog):
            dialog.open()
            dialog.move(self._dialog_place)

    def _pick_in_views(self, pick, leave=None) -> None:
        """Give each left click on a 3D view to ``pick`` (its line of sight: start, direction) until it is None, with a
        cross as the pointer and Esc calling ``leave`` (review R01-25, RF-8; R02-17, RF-2)."""

        for pane in self.views.panes():
            pane.pick = pick
            if pane.view is not None:
                if pick is not None:
                    pane.view.canvas.setCursor(Qt.CursorShape.CrossCursor)
                else:
                    pane.view.canvas.unsetCursor()
        self._leave_pick = leave
        if not hasattr(self, "_leave_placing"):
            from PySide6.QtGui import QShortcut

            self._leave_placing = QShortcut(QKeySequence(Qt.Key.Key_Escape), self, lambda: self._leave_pick())
        self._leave_placing.setEnabled(pick is not None)

    # -------------------------------------------------------- a spot bolt with a click (review R01-25, RF-8)

    def do_place_spot_bolt(self, checked: bool | None = None) -> None:
        """«Support > Place Spot Bolt»: the next left click on the slope face or the upper face of a 3D view puts a
        spot bolt there; Esc, or the order again, leaves."""

        action = self.actions_by_key["place_spot_bolt"]
        placing = action.isChecked() if checked is None else bool(checked)
        if action.isChecked() != placing:
            action.setChecked(placing)
        self._pick_in_views(self.place_spot_bolt if placing else None, lambda: self.do_place_spot_bolt(False))
        if placing:
            self.statusBar().showMessage(tr("Click on the slope face or the upper face of a 3D view to place a spot "
                                            "bolt; Esc cancels"))
        else:
            self.statusBar().clearMessage()

    def place_spot_bolt(self, start, direction) -> bool:
        """The spot bolt at the point of the slope the line of sight (``start``, ``direction``) meets first, normal to
        its face, with the first bolt property; said in the status bar. A line off the slope adds nothing and says so.
        Whether a bolt was placed."""

        from ogr_suprablock.core.support.layout import spot_on_slope
        from ogr_suprablock.gui.slope_dialogs import units_of

        project = self.document.project
        place = spot_on_slope(project.section("slope"), start, direction)
        if place is None:
            self.statusBar().showMessage(tr("That is not the slope face nor the upper face: click on one of them; Esc "
                                            "cancels"))
            return False
        got = self.run("support_get")
        if got is None:
            return False
        bolts = list(got["support"]["spot_bolts"])
        bolts.append({"face": place.face, "horizontal": place.horizontal, "vertical": place.vertical,
                      "orientation": "normal"})
        if self.run("spot_bolts_set", compute=False, bolts=bolts) is None:
            return False
        self.do_place_spot_bolt(False)
        self.changed()
        units = units_of(project.units)
        from ogr_coreblock.units import Quantity

        face = tr("slope face") if place.face == "slope_face" else tr("upper face")
        self.statusBar().showMessage(tr("Spot bolt {number} placed on the {face}: {along} along the crest, {down} "
                                        "from the crest").format(
            number=len(bolts), face=face, along=units.text(place.horizontal, Quantity.LENGTH),
            down=units.text(place.vertical, Quantity.LENGTH)), 15000)
        return True

    def do_spot_bolts(self):
        from ogr_suprablock.gui.support_dialogs import SpotBoltsEditor

        return self._open_support(SpotBoltsEditor, lambda: tr("Spot Bolts"), "spot_bolts_set")

    def do_shotcrete(self) -> None:
        from ogr_suprablock.gui.support_dialogs import ShotcretePage

        self._open_support(ShotcretePage, lambda: tr("Shotcrete properties"), "shotcrete_set")

    def _open_support(self, make, title, operation: str):
        """The editor in the dialog of OGR-CoreBlock 016, modal to this window, applied through the API (RF-22); the
        dialog, or None when the support could not be read."""

        from ogr_coreblock.ui.editors.fields import EditorDialog

        from ogr_suprablock.gui.slope_dialogs import units_of

        got = self.run("support_get")
        if got is None:
            return None
        dialog = EditorDialog(make(got, units_of(got["units"])), title, self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(lambda values: self.apply_support(operation, values))
        self.support_dialog = dialog
        open_placed(dialog)
        return dialog

    def apply_support(self, operation: str, values: dict) -> None:
        if self.run(operation, compute=False, **values) is None:
            return
        self.changed()
        # R02-14, RF-2c: «Apply» leaves the dialog open, and the calculation may have found another spacing
        editor = getattr(self.support_dialog, "editor", None)
        if hasattr(editor, "set_optimization") and isValid(editor):  # the program may close while it computes
            states = self.document.states()
            editor.set_optimization(self._optimization(states), self._optimization(states, current=False))

    # -------------------------------------------------------- Joints (spec 003, RF-1 to RF-23)

    # As the slope's, the dialogs are imported when first opened (the common editors bring statistics
    # and charts), opened with ``open()``, modal to this window, and applied through the API.

    def do_joint_orientations(self) -> None:
        from ogr_suprablock.gui.joint_dialogs import open_orientations

        got = self.run("joints_get")
        if got is not None:
            project = self.document.project
            basal = project.section("settings").block_shape == "basal_joint"  # spec 004, RF-18
            self._open_joints(open_orientations(self, got, project.section("slope"), basal, self.probabilistic(),
                                                analyses=self.active_analyses()),
                              "joint_orientations_set")

    def do_joint_properties(self) -> None:
        from ogr_suprablock.gui.joint_dialogs import open_properties

        got = self.run("joints_get")
        if got is not None:
            method = self.document.project.section("water").groundwater.method  # spec 007, RF-23
            self._open_joints(open_properties(self, got, method, self.probabilistic(), self.barton_bandis_angle()),
                              "joint_properties_set")

    def barton_bandis_angle(self) -> float | None:
        """The largest angle of Barton-Bandis the project computes with (R01-04): 70°, or None without the limit."""

        from ogr_suprablock.core.wedge.analysis import max_angle

        return max_angle(self.document.project.section("settings").barton_bandis_limit)

    def do_joint_import(self) -> None:
        from ogr_suprablock.gui.joint_dialogs import open_import

        path = questions.joint_file(self)
        if not path:
            return
        got = self.run("joints_get")
        dialog = open_import(self, got, path) if got is not None else None
        if dialog is not None:
            self._open_joints(dialog, "joints_import")

    def _refresh_properties_limit(self) -> None:
        """R01-04: the editor of joint properties, if open, draws with the limit of now (an agent may change it)."""

        from shiboken6 import isValid

        dialog = getattr(self, "joint_dialog", None)
        page = getattr(dialog, "editor", None) if dialog is not None and isValid(dialog) else None
        editor = getattr(page, "editor", None)
        if editor is not None and hasattr(editor, "set_max_angle"):
            angle = self.barton_bandis_angle()
            if editor.max_angle() != angle:
                editor.set_max_angle(angle)

    def _open_joints(self, dialog, operation: str) -> None:
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(lambda values: self.apply_joints(operation, values))
        self.joint_dialog = dialog
        open_placed(dialog)

    def apply_joints(self, operation: str, values: dict) -> None:
        """Apply or OK: one step of the history through the API (RF-20), then compute and show."""

        if self.run(operation, compute=False, **values) is not None:
            self.changed()

    # -------------------------------------------------------- Window and Help

    def _fill_window_menu(self) -> None:
        menu = self.menus["window"]
        menu.clear()
        # the orders of the table first (spec 010, RF-9), then the open projects
        for spec in ACTIONS:
            if spec.menu == "window":
                if spec.separator_before:
                    menu.addSeparator()
                menu.addAction(self.actions_by_key[spec.key])
        menu.addSeparator()
        for window in self.app.windows():
            action = menu.addAction(window.project_name())
            action.setCheckable(True)
            action.setChecked(window is self)
            action.setStatusTip(tr("Bring this project's window to the front"))
            action.triggered.connect(lambda _=False, w=window: self.app.activate(w))

    # -------------------------------------------------------- Views and results (spec 010)

    def setVisible(self, visible: bool) -> None:  # noqa: N802 (Qt API)
        # the area of the tabs activates each tab as it is shown: that is not the user choosing one (RF-3)
        views = getattr(self, "views", None)
        if views is None or not isValid(views.area):
            return super().setVisible(visible)
        shown = views.area.active_key() or "all"
        views._building = True
        try:
            super().setVisible(visible)
        finally:
            views._building = False
        if visible and isValid(views.area):
            views.area.show_key(shown)

    def showEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().showEvent(event)
        if not self._shown_once:
            self._shown_once = True
            # VTK in the background once the window is on screen and has painted (decision 9)
            self.views.schedule_loading(LOAD_DELAY_MS)

    def _fill_view3d_menu(self) -> None:
        menu = self.view3d_menu
        menu.clear()
        pane = self._active_pane()
        if pane is None or pane.view is None:
            empty = menu.addAction(tr("No 3D view"))
            gate(empty, False, tr("The 3D view is being prepared, or the active tab has none"))
            return
        pane.view.fill_menu(menu)
        # R01-09, RF-3: the two framings of the program in the place of «Zoom to fit all» and «Zoom to fit» of
        # OGR-CoreBlock, the same orders under the names of the program (they stay in the context menu of the view)
        core = pane.view.actions()
        menu.insertAction(core["zoom_fit"], self.actions_by_key["zoom_slope"])
        menu.insertAction(core["zoom_fit"], self.actions_by_key["zoom_block"])
        menu.removeAction(core["zoom_fit"])
        menu.removeAction(core["zoom_fit_all"])

    def _active_pane(self):
        key = self.views.area.active_key()
        if key == "all":
            return self.views.all.panes.get(self.views.state.active)
        tab = self.views.tabs.get(key)
        return tab.pane if tab is not None else None

    def refresh_actions(self) -> None:
        """What the orders of the views can do now, and why not (B6)."""

        actions = self.actions_by_key
        views = self.views
        project = self.document.project
        display = project.section("views").display
        tab = views.active_tab()
        section = actions["show_section_2d"]
        gate(section, tab is not None, tr("Only in the tab of an analysis"))
        section.setChecked(tab is not None and tab.section_shown())
        for key in ("reset_block", "reset_all_blocks"):
            gate(actions[key], views.loaded, tr("The 3D view is being prepared"))
        pane = self._active_pane()
        for key in ("zoom_slope", "zoom_block"):  # R01-09, RF-3
            gate(actions[key], pane is not None and pane.view is not None,
                 tr("The 3D view is being prepared, or the active tab has none"))
        from ogr_suprablock.gui.views.common import is_dry

        dry = is_dry(project)
        for key in ("water_contours", "contour_options"):
            gate(actions[key], not dry, tr("The model is dry"))
        if not dry and display["view3d"]["wireframe"]:  # R02-28: as OGR-CoreBlock does with its own «Show contours»
            gate(actions["water_contours"], False, tr("The wireframe has no faces to show the contours on"))
        actions["water_contours"].setChecked(bool(display["view3d"]["water_contours"]))
        for mode in ("none", "min", "max"):
            actions[f"data_tips_{mode}"].setChecked(display["data_tips"] == mode)
        actions["kinematic_limits"].setChecked(bool(display["stereonet"]["kinematic_limits"]))
        has_rows = bool(views.kept_rows(views.state.active))
        gate(actions["show_min_fs"], has_rows, tr("The analysis in view has no block to show"))
        has_table = views.current(views.state.active) is not None if views.state.active in views.tabs else False
        for key in ("export_table", "export_all", "export_all_columns"):
            gate(actions[key], has_table, tr("The analysis in view has no results that belong to the model"))
        gate(actions["clear_filter"], project.section("views").active_filter() is not None, tr("No filter is applied"))
        toppling = views.current("toppling")
        gate(actions["toppling_details"], bool(toppling and toppling.get("orientations")),
             tr("There is no toppling joint with blocks"))
        # R02-12, RF-4: the bolts of the wedge or the planar block in view
        active = views.state.active
        bolted = views.viewed_row(active) if active in ("wedge", "planar") else None
        bolted = bolted is not None and bool((bolted.get("support") or {}).get("bolts"))
        gate(actions["export_block_bolts"], bolted,
             tr("No bolt acts on the block in view") if active in ("wedge", "planar")
             else tr("Only in the tab of the wedge or of the planar failure"))
        gate(actions["force_diagrams"], project.section("support").has_bolts(), tr("The project has no bolts"))  # R02-11
        actions["force_diagrams"].setChecked(bool(display["results"]["force_diagrams"]))
        gate(actions["load_layout"], views.has_layout(), tr("No layout has been saved yet"))
        # spec 016, RF-12: the geometry needs a block whose results belong to the model
        blocks = any(views.current(a) and (views.current(a).get({"wedge": "wedges", "planar": "blocks",
                                                                 "toppling": "orientations"}[a]))
                     for a in ("wedge", "planar", "toppling") if a in ANALYSES)
        gate(actions["export_geometry"], blocks, tr("There is no block whose results belong to the model: compute "
                                                    "first"))
        self._gate_sensitivity()
        gate(actions["phreatic_add"], not project.section("water").phreatic_surface and not views.drawing(),
             tr("There is already a phreatic surface: edit it with «Edit Phreatic Surface…»")
             if project.section("water").phreatic_surface else tr("The phreatic surface is being drawn"))

    def run_views(self, name: str, **arguments):
        """An operation of the views (columns, filters, display options): one step, no calculation (RF-30)."""

        if self.run(name, **arguments) is not None:
            self.refresh()
            return True
        return False

    def do_show_section_2d(self, shown: bool) -> None:
        self.views.toggle_section(shown)

    def do_reset_block(self) -> None:
        self.views.reset_translation(every=False)

    def do_reset_all_blocks(self) -> None:
        self.views.reset_translation(every=True)

    def do_zoom_slope(self) -> None:
        self._frame("slope")

    def do_zoom_block(self) -> None:
        self._frame("block")

    def _frame(self, target: str) -> None:
        """R01-09, RF-3: the active 3D view framed on ``target`` from now on."""

        pane = self._active_pane()
        if pane is not None and pane.view is not None:
            pane.frame(target)

    def do_water_contours(self, shown: bool) -> None:
        self.run_views("display_options_set", display={"view3d": {"water_contours": bool(shown)}})

    def do_force_diagrams(self, shown: bool) -> None:
        """R02-11, RF-3: the force diagram of each bolt on it, in the 3D view and in the section."""

        self.run_views("display_options_set", display={"results": {"force_diagrams": bool(shown)}})

    def do_kinematic_limits(self, shown: bool) -> None:
        self.run_views("display_options_set", display={"stereonet": {
            **dict(self.document.project.section("views").display["stereonet"]), "kinematic_limits": bool(shown)}})

    def _data_tips(self, mode: str) -> None:
        self.run_views("display_options_set", display={"data_tips": mode})

    def do_data_tips_none(self, _checked=False) -> None:
        self._data_tips("none")

    def do_data_tips_min(self, _checked=False) -> None:
        self._data_tips("min")

    def do_data_tips_max(self, _checked=False) -> None:
        self._data_tips("max")

    def do_copy_view(self) -> None:
        self.views.ensure_loaded()
        self.views.copy()
        self.statusBar().showMessage(tr("The view is in the clipboard"), 5000)

    def do_display_options(self) -> None:
        from ogr_coreblock.ui.editors.fields import EditorDialog

        from ogr_suprablock.core.views.model import display_copy
        from ogr_suprablock.gui.views.display_dialog import DisplayEditor

        editor = DisplayEditor(display_copy(self.document.project.section("views")))
        editor.make_default.connect(self.app.save_display_defaults)
        editor.restore_factory.connect(self.app.forget_display_defaults)
        self._open_views_dialog(editor, lambda: tr("Display Options"),
                                lambda values: self.run_views("display_options_set", display=values))

    def do_contour_options(self) -> None:
        from ogr_ui.contours import ContourField, ContourSettings
        from ogr_ui.dialogs.contour_options_dialog import ContourOptionsDialog

        stored = dict(self.document.project.section("views").display["contours"])
        settings = ContourSettings.from_dict(stored) if stored else ContourSettings.automatic("water_pressure")
        settings.field = "water_pressure"
        dialog = ContourOptionsDialog(settings, (ContourField("water_pressure", "Water pressure", fit_percentile=1.0),),
                                      parent=self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.accepted.connect(lambda: self.run_views("display_options_set",
                                                       display={"contours": dialog.settings.to_dict()}))
        self.contour_dialog = dialog
        open_placed(dialog)

    def _open_views_dialog(self, editor, title, apply) -> None:
        from ogr_coreblock.ui.editors.fields import EditorDialog

        dialog = EditorDialog(editor, title, self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(apply)
        self.views_dialog = dialog
        open_placed(dialog)

    def do_show_min_fs(self) -> None:
        self.views.show_minimum()

    def do_show_mean_fs(self) -> None:
        """Spec 012, RF-16: the block of the means of the active failure."""

        self.views.show_mean()
        self.refresh_actions()

    def do_joint_statistics(self) -> None:
        """Spec 012, RF-5: the variables of every joint property in one table, applied as «Joint properties»."""

        from ogr_coreblock.ui.editors.fields import EditorDialog

        from ogr_suprablock.gui.probabilistic.joint_statistics import JointStatisticsEditor
        from ogr_suprablock.gui.slope_dialogs import units_of

        got = self.run("joints_get")
        if got is None:
            return
        dialog = EditorDialog(JointStatisticsEditor(got["joints"], units_of(got["units"])),
                                    lambda: tr("Joint Statistics"), self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(lambda values: self.apply_joints("joint_properties_set", values))
        self.joint_statistics_dialog = dialog
        open_placed(dialog)

    def do_probabilistic_summary(self) -> None:
        """Spec 012, RF-19: the summary of each failure, in a window that is not modal and follows the results."""

        from ogr_suprablock.gui.probabilistic.summary import SummaryWindow

        window = getattr(self, "summary_window", None)
        from shiboken6 import isValid

        if window is None or not isValid(window):
            window = SummaryWindow(self)
            self.summary_window = window
        window.refresh()
        window.show()
        window.raise_()

    # -------------------------------------------------------- persistence and bench design (spec 013)

    def do_persistence_analysis(self) -> None:
        self.open_bench_dialog("persistence")

    def do_bench_design(self) -> None:
        self.open_bench_dialog("design")

    def open_bench_dialog(self, tab: str):
        """The dialog of the persistence and the bench design open at ``tab`` (RF-1, RF-8, decision 16), applied as one
        step by the API."""

        from ogr_coreblock.ui.editors.fields import EditorDialog

        from ogr_suprablock.gui.bench.dialog import BenchEditor
        from ogr_suprablock.gui.slope_dialogs import units_of

        got = self.run("bench_get", translate=tr)
        if got is None:
            return None
        editor = BenchEditor(got, units_of(got["units"]), tab)
        dialog = EditorDialog(editor, lambda: tr("Persistence Analysis and Bench Design"), self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(self.apply_bench)
        self.bench_dialog = dialog
        open_placed(dialog)
        return dialog

    def apply_bench(self, values: dict) -> None:
        if self.run("bench_set", compute=False, **values) is not None:
            self.changed()

    def do_bench_results(self) -> None:
        """Spec 013, RF-19: the tables of the bench design, in a window that is not modal."""

        from shiboken6 import isValid

        from ogr_suprablock.gui.bench.results import BenchResultsWindow

        window = getattr(self, "bench_window", None)
        if window is None or not isValid(window):
            window = BenchResultsWindow(self)
            self.bench_window = window
        window.refresh()
        window.show()
        window.raise_()

    # -------------------------------------------------------- the mode filter and the scaling (spec 015)

    def do_mode_filter(self):
        """RF-1: the dialog of the failure mode filter, applied as one step by the API."""

        from ogr_coreblock.ui.editors.fields import EditorDialog

        from ogr_suprablock.gui.scale.filter_dialog import ModeFilterEditor

        found = self.run("mode_filter_get")
        if found is None:
            return None
        from ogr_suprablock.gui.slope_dialogs import units_of

        # review R01-12: the minimum size is shown in the units of the project
        dialog = EditorDialog(ModeFilterEditor(found, units_of(found["units"])),
                                    lambda: tr("Failure Mode Filter"), self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(self.apply_mode_filter)
        self.mode_filter_dialog = dialog
        open_placed(dialog)
        return dialog

    def apply_mode_filter(self, values: dict) -> None:
        if self.run("mode_filter_set", compute=False, **values) is not None:
            self.changed()

    def _scale_reason(self) -> str:
        """Why «Scale Block…» cannot open now, or "" (RF-7, RF-14): another view active, the persistence acting."""

        from ogr_suprablock.core.scale.model import scale_blocked, scaling_on

        analysis = self.views.state.active
        if analysis not in ("wedge", "planar") or analysis not in self.views.analyses():
            return tr("Click the view of the wedge or of the planar failure first: the blocks of the active view are "
                      "scaled")
        project = self.document.project
        blocked = scale_blocked(project)
        if blocked is not None and not scaling_on(project):  # scaled anyway: open, to press «Maximize»
            return text_of(blocked)
        return ""

    def _scale_got(self, analysis: str):
        viewed = self.views.viewed_row(analysis)
        return self.run("scale_get", analysis=analysis, block_id=viewed["id"] if viewed else None, translate=tr)

    def do_scale_block(self):
        """RF-7, RF-13: the dialog of the scaling of the failure of the active view, applied as one step by the API;
        its current values follow the results."""

        from ogr_coreblock.ui.editors.fields import EditorDialog

        from ogr_suprablock.gui.scale.scale_dialog import TITLES, ScaleEditor
        from ogr_suprablock.gui.slope_dialogs import units_of

        reason = self._scale_reason()
        if reason:
            self.statusBar().showMessage(reason, 10000)
            return None
        analysis = self.views.state.active
        got = self._scale_got(analysis)
        if got is None:
            return None
        editor = ScaleEditor(got, units_of(got["units"]))
        dialog = EditorDialog(editor, lambda: tr(TITLES[analysis]), self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(lambda values: self.apply_scale(analysis, values))
        editor.maximize.connect(lambda: self.apply_scale(analysis, {"maximize": True}))
        self.scale_dialog = dialog
        open_placed(dialog)
        return dialog

    def apply_scale(self, analysis: str, values: dict) -> None:
        if self.run("scale_set", analysis=analysis, compute=False, **values) is not None:
            self.changed()
            self._refresh_scale_dialog()

    def _refresh_scale_dialog(self) -> None:
        """The current values of the dialog of the scaling again, if it is open (the reference updates them on
        Apply)."""

        from shiboken6 import isValid

        dialog = getattr(self, "scale_dialog", None)
        if dialog is None or not isValid(dialog) or not dialog.isVisible():
            return
        editor = dialog.editor
        got = self._scale_got(editor.analysis)
        if got is not None:
            editor.refresh(got)

    def _show_mode_filter(self) -> None:
        """RF-3: «Mode filter: excludes …» in the status bar while the filter excludes something."""

        from ogr_suprablock.core.modes.model import OPTION_NAMES, excludes

        found = excludes(self.document.project.section("mode_filter"))
        slot = self.status_slot("mode_filter")
        if not found:
            slot.setVisible(False)
            return
        names = ", ".join(tr(OPTION_NAMES[key]).lower() for key in found)
        slot.setText(tr("Mode filter: excludes {modes}").format(modes=names))
        slot.setToolTip(tr("The blocks of these modes count as invalid: «Analysis > Failure Mode Filter…»"))
        slot.setVisible(True)

    def _show_minimum_size(self, states) -> None:
        """Review R01-12, RF-2: «Minimum size: N blocks left out» in the status bar while a minimum is ticked, N of the
        current results of the wedge and the planar failure (every sample of a probabilistic one); each failure in
        its tip."""

        slot = self.status_slot("minimum_size")
        if not self.document.project.section("mode_filter").minimum.active():
            slot.setVisible(False)
            return
        counts = {}
        for key in ("wedge", "planar"):
            result = self.document.results.get(key)
            if key in states and states[key] is State.CURRENT and result is not None and result.data is not None:
                left = result.data.get("excluded") or ()
                counts[key] = sum(1 for r in left if r.get("excluded_by") == "minimum_size")
        if not counts:
            slot.setVisible(False)
            return
        total = sum(counts.values())
        slot.setText(tr("Minimum size: 1 block left out") if total == 1 else
                     tr("Minimum size: {count} blocks left out").format(count=total))
        parts = "; ".join(f"{analysis_name(key)}: {count}" for key, count in counts.items())
        slot.setToolTip(tr("{parts}. They count as valid blocks that do not fail: «Analysis > Failure Mode Filter…»")
                        .format(parts=parts))
        slot.setVisible(True)

    def do_table_columns(self) -> None:
        from ogr_suprablock.gui.views.columns_dialog import ColumnsEditor

        views = self.document.project.section("views")
        analysis = self.views.state.active if self.views.state.active in ("wedge", "planar", "toppling") else "wedge"
        editor = ColumnsEditor({k: list(v) for k, v in views.columns.items()}, analysis)

        def apply(values):
            current = self.document.project.section("views").columns
            for key, columns in values.items():
                if list(current[key]) != columns:
                    self.run("table_columns_set", analysis=key, columns=columns)
            self.refresh()

        self._open_views_dialog(editor, lambda: tr("Table Columns"), apply)

    def do_result_filters(self) -> None:
        from ogr_suprablock.core.views.section import VIEWS
        from ogr_suprablock.gui.views.filters_dialog import FiltersEditor

        got = self.run("views_get")
        if got is None:
            return
        written = got["views"]

        def counter(found):
            return call(self.app.workspace, "filter_counts", project_id=self.project_id, filter=found)

        editor = FiltersEditor(written["filters"], written["applied"], got["fields"], counter)
        self._open_views_dialog(editor, lambda: tr("Result Filters"),
                                lambda values: self.run_views("result_filters_set", **values))

    def do_clear_filter(self) -> None:
        self.run_views("result_filter_apply", filter_name=None)

    def _export(self, filtered: bool, columns: str | None = None) -> None:
        analysis = self.views.state.active
        name = {"wedge": tr("Wedge Results"), "planar": tr("Planar Results"),
                "toppling": tr("Toppling Results")}.get(analysis, "results")
        path = questions.table_file(self, name)
        if not path:
            return
        done = self.run("results_export", analysis=analysis, path=path, filtered=filtered, columns=columns,
                        translate=tr)
        if done is not None:
            self.statusBar().showMessage(rows_exported(done["rows"]).format(rows=done["rows"],
                                                                                     name=Path(path).name), 8000)

    def do_export_table(self) -> None:
        self._export(filtered=True)

    def do_export_all(self) -> None:
        self._export(filtered=False)

    def do_export_all_columns(self) -> None:
        """R02-24, RF-2: everything the table has, without touching the columns shown."""

        self._export(filtered=False, columns="all")

    def do_toppling_details(self) -> None:
        from ogr_suprablock.gui.views.table import TopplingDetails

        if self.views.toppling_dialog is None:
            dialog = TopplingDetails(self)
            dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            dialog.destroyed.connect(lambda *_: setattr(self.views, "toppling_dialog", None))
            dialog.export_requested.connect(self._export_toppling)
            self.views.toppling_dialog = dialog
        try:
            table = self.views.toppling_table()
            self.views.toppling_dialog.set_table(table)
        except ProjectError as error:
            self.views.toppling_dialog.set_table(None, text_of(error.said))
        open_placed(self.views.toppling_dialog, modal=False)
        self.views.toppling_dialog.raise_()

    def do_export_block_bolts(self) -> None:
        """R02-12, RF-4: the bolts of the wedge or the planar block in view to CSV or Excel."""

        analysis = self.views.state.active
        block = self.views.state.viewed.get(analysis)
        path = questions.table_file(self, tr("Bolts of block {block}").format(block=block))
        if path:
            done = self.run("block_bolts_export", analysis=analysis, path=path, block_id=block, translate=tr)
            if done is not None:
                self.statusBar().showMessage(rows_exported(done["rows"]).format(rows=done["rows"],
                                                                                name=Path(path).name), 8000)

    def _export_toppling(self) -> None:
        path = questions.table_file(self, tr("Toppling Block Details"))
        if path:
            self.run("toppling_blocks_export", path=path, orientation_id=self.views.state.viewed.get("toppling"),
                     translate=tr)

    def do_stereonet(self) -> None:
        self.views.open_stereonet()
        self.refresh_actions()

    def do_tile_vertically(self) -> None:
        self.views.area.tile(vertical=True)

    def do_tile_horizontally(self) -> None:
        self.views.area.tile(vertical=False)

    def do_cascade(self) -> None:
        self.views.area.cascade()

    def do_reset_layout(self) -> None:
        self.views.area.reset()

    def do_save_layout(self) -> None:
        self.views.save_layout()
        self.refresh_actions()
        self.statusBar().showMessage(tr("Layout saved"), 5000)

    def do_load_layout(self) -> None:
        self.views.load_layout()

    # -------------------------------------------------------- the sensitivity analysis (spec 011)

    # -------------------------------------------------------- the critical tension crack (review R01-35)

    def _critical_crack_reason(self) -> str:
        """Why the critical tension crack cannot be searched now, or an empty text (RF-5, B6)."""

        views = self.views
        if self.probabilistic():  # as the sensitivity analysis (spec 011, RF-18)
            return tr("Only in a deterministic analysis")
        if not self.document.project.section("slope").tension_crack.exists:
            return tr("Tick «Tension crack exists» in «Slope > Geometry…» first")
        if "planar" not in views.tabs:
            return tr("The planar failure is not computed: tick it in «Analysis > Project Settings…»")
        if views.current("planar") is None:
            return tr("Compute first: the results in view do not belong to the model")
        if views.viewed_row("planar") is None:
            return tr("The planar analysis has no block in view")
        return ""

    def do_critical_crack(self):
        """Search in the background, with progress and Cancel, the critical crack of the planar block in view (RF-1),
        and show it in a dialog that can put it in the model (RF-2). Gives the dialog, or None."""

        from ogr_coreblock.units import Quantity
        from ogr_coreblock.units.display import write

        from ogr_suprablock.api.ops.results import decimals_of
        from ogr_suprablock.api.ops.sensitivity import block_title, shown, unit_symbol
        from ogr_suprablock.gui.critical_crack_dialog import CriticalCrackDialog

        reason = self._critical_crack_reason()
        if reason:
            self.statusBar().showMessage(reason, 8000)
            return None
        row = self.views.viewed_row("planar")

        def search(progress):
            return call(self.app.workspace, "critical_crack", project_id=self.project_id, block_id=row["id"],
                        progress=progress)

        try:
            found = run_task(self, search, tr("Critical Tension Crack"))
        except TaskCancelled:
            self.statusBar().showMessage(tr("The search of the critical tension crack was cancelled: nothing has "
                                            "changed"), 10000)
            return None
        except ProjectError as error:
            self.statusBar().showMessage(text_of(error.said), 10000)
            return None
        project = self.document.project
        units, decimals = project.units, decimals_of(project)
        symbol = unit_symbol(units, "length")

        def length(value: float) -> str:
            return f"{write(shown(value, 'length', units), decimals.of(Quantity.LENGTH), '')} {symbol}".strip()

        fs_places = decimals.of(Quantity.SAFETY_FACTOR)
        lines = []
        if found["distance"] is not None:
            lines.append(tr("Distance from crest: {distance}").format(distance=length(found["distance"])))
        if found["fs"] is not None:
            lines.append(tr("Factor of safety: {fs}").format(fs=write(found["fs"], fs_places, "")))
        if found["reason"] is not None:
            lines.append(text_of(said_of(found["reason"])))
        lines.append(tr("Searched from {start} to {end} behind the crest, with the dip of the crack and the rest of "
                        "the model as they are").format(start=length(found["range"][0]),
                                                        end=length(found["range"][1])))
        crack = project.section("slope").tension_crack
        note = tr("The tension crack is the slope's: its distance changes for the wedges too. It now is {distance}") \
            .format(distance=length(crack.distance))
        dialog = CriticalCrackDialog(block_title("planar", row, tr), lines, note, found["distance"], self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.used.connect(self.use_critical_crack)
        self.critical_crack_dialog = dialog
        open_placed(dialog)
        return dialog

    def use_critical_crack(self, distance: float) -> None:
        """RF-2: the distance found becomes that of the crack, one step «Slope geometry»; then compute and show."""

        self.apply_slope("slope_geometry_set", {"tension_crack": {"distance": float(distance)}})

    def chart_actions(self) -> list:
        """The orders of a chart, for the bar and the context menu of its tab (RF-14)."""

        keys = ("change_chart_data", None, "copy_chart_data", "copy_chart_image", "export_chart_data", None,
                "zoom_chart", "close_chart")
        return [self.actions_by_key[k] if k else None for k in keys]

    def _sensitivity_reason(self, analysis: str) -> str:
        """Why the analysis of ``analysis`` cannot be swept now, or an empty text (RF-1, B6)."""

        views = self.views
        if self.probabilistic():  # spec 012, RF-18
            return tr("Only in a deterministic analysis")
        if analysis not in views.tabs:
            return tr("No analysis is active")
        if views.current(analysis) is None:
            return tr("Compute first: the results in view do not belong to the model")
        if views.viewed_row(analysis) is None:
            return tr("The analysis in view has no block to analyse")
        return ""

    def _gate_sensitivity(self) -> None:
        actions = self.actions_by_key
        reason = self._sensitivity_reason(self.views.state.active)
        gate(actions["sensitivity"], not reason, reason)
        reason = self._critical_crack_reason()  # review R01-35, RF-5
        gate(actions["critical_crack"], not reason, reason)
        # spec 012, RF-5, RF-16, RF-19: what only a probabilistic analysis has
        probabilistic = self.probabilistic()
        only = tr("Only in a probabilistic analysis: choose it in «Project Settings > Statistics»")
        gate(actions["joint_statistics"], probabilistic, only)
        gate(actions["bolt_statistics"], probabilistic, only)  # review R01-31, RF-4
        data = self.views.current(self.views.state.active) if self.views.state.active in self.views.tabs else None
        sampled = bool(data and "probabilistic" in data)
        gate(actions["show_mean_fs"], sampled, only if not probabilistic else
             tr("Compute first: the results in view do not belong to the model"))
        summarised = any(self.views.current(a) and "probabilistic" in self.views.current(a) for a in self.views.tabs)
        gate(actions["probabilistic_summary"], summarised, only if not probabilistic else
             tr("Compute first: the results in view do not belong to the model"))
        # spec 013, RF-1, RF-8, RF-19
        for key in ("persistence_analysis", "bench_design"):
            gate(actions[key], probabilistic, only)
        # spec 015, RF-7, RF-14
        reason = self._scale_reason()
        gate(actions["scale_block"], not reason, reason)
        benched = any(self.views.current(a) and "bench" in self.views.current(a) for a in self.views.tabs)
        gate(actions["bench_results"], benched, only if not probabilistic else
             tr("There is no bench design in the results of the model: tick it in «Analysis > Bench Design…» and "
                "compute"))
        chart = self.views.active_chart() is not None
        for key in ("change_chart_data", "copy_chart_data", "copy_chart_image", "export_chart_data", "zoom_chart",
                    "close_chart"):
            gate(actions[key], chart, tr("Only in the tab of a chart"))
        # spec 014, RF-1, RF-12, RF-15: the charts of the results
        for kind, key in (("histogram", "histogram"), ("scatter", "scatter_plot"), ("cumulative", "cumulative_plot"),
                          ("bench", "bench_chart")):
            reason = self._chart_reason(kind)
            gate(actions[key], not reason, reason)
        actions["chart_options"].setChecked(self.views.state.chart_panel)

    def _sensitivity_choices(self) -> dict:
        """What the dialog offers: the variables of the block in view of each failure that can be swept (RF-3)."""

        choices = {}
        for analysis in self.views.analyses():
            if self._sensitivity_reason(analysis):
                continue
            try:
                choices[analysis] = call(self.app.workspace, "sensitivity_variables", project_id=self.project_id,
                                         analysis=analysis, block_id=self.views.viewed_row(analysis)["id"], translate=tr)
            except ProjectError:
                continue
        return choices

    def open_sensitivity_dialog(self, analysis: str, initial: dict | None = None):
        """The dialog of the sensitivity analysis of ``analysis`` (RF-3), with ``initial`` rows if given (RF-14)."""

        from ogr_coreblock.ui.editors.fields import EditorDialog
        from ogr_coreblock.units.display import Decimals

        from ogr_suprablock.gui.sensitivity.dialog import SensitivityEditor
        from ogr_suprablock.gui.slope_dialogs import units_of

        choices = self._sensitivity_choices()
        if not choices:
            self.statusBar().showMessage(self._sensitivity_reason(analysis), 8000)
            return None
        project = self.document.project
        units = units_of(project.units)
        units = type(units)(system=units.system, decimals=Decimals(**dict(project.section("views").display["decimals"])))
        editor = SensitivityEditor(choices, analysis, units, initial)
        dialog = EditorDialog(editor, lambda: tr("Sensitivity Analysis"), self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(self.run_sensitivity)
        self.sensitivity_dialog = dialog
        open_placed(dialog)
        return dialog

    def do_sensitivity(self) -> None:
        self.open_sensitivity_dialog(self.views.state.active)

    def run_sensitivity(self, values: dict) -> bool:
        """The sweep in the background with progress and Cancel (RF-12), and its chart (RF-8); a cancelled one changes
        nothing."""

        def sweep(progress):
            return call(self.app.workspace, "sensitivity_run", project_id=self.project_id, analysis=values["analysis"],
                        variables=values["rows"], intervals=values["intervals"], block_id=values["block_id"],
                        progress=progress, translate=tr)

        try:
            result = run_task(self, sweep, tr("Sensitivity Analysis"))
        except TaskCancelled:
            self.statusBar().showMessage(tr("The sensitivity analysis was cancelled: nothing has changed"), 10000)
            return False
        except ProjectError as error:
            self.statusBar().showMessage(text_of(error.said), 10000)
            return False
        self.refresh()
        self.views.open_sensitivity(result)
        self.refresh_actions()
        return True

    def do_change_chart_data(self) -> None:
        tab = self.views.active_chart()
        if tab is None:
            return
        if hasattr(tab, "kind"):  # spec 014: a chart of the results
            self.open_chart_dialog(tab.kind, tab.request)
            return
        result = tab.result
        initial = {"intervals": result["intervals"],
                   "rows": [{"variable": c["variable"], "from": c["from"], "to": c["to"]} for c in result["curves"]]}
        self.open_sensitivity_dialog(tab.analysis, initial)

    def _chart_table(self):
        tab = self.views.active_chart()
        if tab is None:
            return None, None
        return tab, self.run("chart_table", chart=tab.result, translate=tr)

    def do_copy_chart_data(self) -> None:
        from PySide6.QtGui import QGuiApplication

        _tab, table = self._chart_table()
        if table is None:
            return
        lines = ["\t".join(table["header"])] + ["\t".join(row) for row in table["texts"]]
        QGuiApplication.clipboard().setText("\n".join(lines) + "\n")
        self.statusBar().showMessage(tr("The data of the chart are in the clipboard"), 5000)

    def do_copy_chart_image(self) -> None:
        from PySide6.QtGui import QGuiApplication

        tab = self.views.active_chart()
        if tab is not None:
            QGuiApplication.clipboard().setImage(tab.chart.image())
            self.statusBar().showMessage(tr("The chart is in the clipboard"), 5000)

    def do_export_chart_data(self) -> None:
        tab = self.views.active_chart()
        if tab is None:
            return
        path = questions.table_file(self, tr("Sensitivity") if not hasattr(tab, "kind") else tr("Chart"))
        if not path:
            return
        done = self.run("chart_export", chart=tab.result, path=path, translate=tr)
        if done is not None:
            self.statusBar().showMessage(rows_exported(done["rows"]).format(rows=done["rows"],
                                                                                     name=Path(path).name), 8000)

    def do_zoom_chart(self) -> None:
        tab = self.views.active_chart()
        if tab is not None:
            tab.chart.zoom_all()

    def do_close_chart(self) -> None:
        self.views.close_chart()
        self.refresh_actions()

    # -------------------------------------------------------- the charts of the results (spec 014)

    def _chart_choices(self, kind: str) -> dict:
        """The failures a chart ``kind`` can draw now, each with what ``chart_variables`` gives (RF-1, RF-12, RF-15)."""

        choices = {}
        rows_key = {"wedge": "wedges", "planar": "blocks", "toppling": "orientations"}
        for analysis in self.views.analyses():
            data = self.views.current(analysis)
            if not data:
                continue
            if kind == "bench":
                if "bench" not in data:
                    continue
            elif not data.get(rows_key[analysis]) or (kind == "cumulative" and "probabilistic" not in data):
                continue
            try:
                choices[analysis] = call(self.app.workspace, "chart_variables", project_id=self.project_id,
                                         analysis=analysis, translate=tr)
            except ProjectError:
                continue
        return choices

    def _chart_reason(self, kind: str) -> str:
        """Why the chart ``kind`` cannot be drawn now, or an empty text (B6)."""

        views = self.views
        analyses = views.analyses()
        if not analyses:
            return tr("No analysis is active")
        current = {a: views.current(a) for a in analyses if views.current(a) is not None}
        if not current:
            return tr("Compute first: the results in view do not belong to the model")
        only = tr("Only in a probabilistic analysis: choose it in «Project Settings > Statistics»")
        if kind == "cumulative" and not any("probabilistic" in d for d in current.values()):
            return only
        if kind == "bench" and not any("bench" in d for d in current.values()):
            return only if not self.probabilistic() else \
                tr("There is no bench design in the results of the model: tick it in «Analysis > Bench Design…» and "
                   "compute")
        if kind != "bench" and not any(d.get(k) for d in current.values()
                                       for k in ("wedges", "blocks", "orientations")):
            return tr("No analysis forms a block to plot")
        return ""

    def open_chart_dialog(self, kind: str, initial: dict | None = None):
        """The dialog of the chart ``kind`` (RF-1), with what ``initial`` asks if given (RF-3, «Change Chart Data…»)."""

        from ogr_coreblock.ui.editors.fields import EditorDialog
        from ogr_coreblock.units.display import Decimals

        from ogr_suprablock.gui.charts.dialogs import TITLES, ChartEditor
        from ogr_suprablock.gui.slope_dialogs import units_of

        choices = self._chart_choices(kind)
        if not choices:
            self.statusBar().showMessage(self._chart_reason(kind), 8000)
            return None
        project = self.document.project
        units = units_of(project.units)
        units = type(units)(system=units.system, decimals=Decimals(**dict(project.section("views").display["decimals"])))
        active = self.views.state.active
        editor = ChartEditor(kind, choices, units, active, initial)
        dialog = EditorDialog(editor, lambda: tr(TITLES[kind]), self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(lambda values, kind=kind: self.run_chart(kind, values))
        self.chart_dialog = dialog
        open_placed(dialog)
        return dialog

    def run_chart(self, kind: str, request: dict) -> bool:
        """RF-1: the chart in its tab; one the API refuses opens nothing and says why."""

        try:
            self.views.open_plot(kind, request)
        except ProjectError as error:
            self.statusBar().showMessage(text_of(error.said), 10000)
            return False
        self.refresh_actions()
        return True

    def do_histogram(self) -> None:
        self.open_chart_dialog("histogram")

    def do_scatter_plot(self) -> None:
        self.open_chart_dialog("scatter")

    def do_cumulative_plot(self) -> None:
        self.open_chart_dialog("cumulative")

    def do_bench_chart(self) -> None:
        self.open_chart_dialog("bench")

    def do_chart_options(self, shown: bool) -> None:
        self.views.show_chart_panels(shown)

    def open_surface_table(self, points) -> None:
        """«t» while drawing the phreatic surface (RF-26): the table of spec 007 with the points clicked, or the two of
        RF-18 of spec 007 when there are fewer than two."""

        if len(points) >= 2:
            self._open_surface([(self.proposed(x), self.proposed(z)) for x, z in points])  # review R01-18, RF-3
        else:
            self._open_surface(self._default_surface())
        self.refresh_actions()

    def do_about(self) -> None:
        box = QMessageBox(QMessageBox.Icon.Information, tr("About OGR SupraBlock"), self.app.about_text(),
                          QMessageBox.StandardButton.Ok, self)
        box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.about_box = box
        box.open()

    # -------------------------------------------------------- closing (RF-15)

    def changeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        # R01-15, RF-1 and RF-3: the controller keeps the order in which its windows are used
        if event.type() == QEvent.Type.ActivationChange and self.isActiveWindow():
            self.app.window_used(self)
        super().changeEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if self.closing_quietly or self.app.may_close(self):
            event.accept()
            self.app.forget(self)
        else:
            event.ignore()

