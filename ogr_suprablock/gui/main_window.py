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

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QLabel, QMainWindow, QMenu, QMessageBox, QToolButton
from shiboken6 import isValid

from ogr_ui import command_search, disabled_reasons
from ogr_ui.background import TaskCancelled, run_task
from ogr_ui.i18n import tr
from ogr_ui.numbers import format_number
from ogr_ui.widgets.status_bar import ElidingStatusBar
from ogr_suprablock.api.ops import call
from ogr_suprablock.core.messages import ProjectError, Said, Term, say
from ogr_suprablock.core.project.compute import ANALYSES
from ogr_suprablock.core.project.document import State
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.water.model import water_problems
from ogr_suprablock.gui import questions
from ogr_suprablock.gui.actions import ACTIONS, TOOLBAR, gate, menus_in_use
from ogr_suprablock.gui.history_dialog import HistoryDialog, step_names
from ogr_suprablock.gui.joint_panel import JointPanel
from ogr_suprablock.gui.project_settings import ProjectSettingsDialog


def text_of(said: Said) -> str:
    """A message of the core in the language of the interface."""

    return said.render(tr)


class MainWindow(QMainWindow):
    def __init__(self, app, project_id: str) -> None:
        super().__init__()
        self.app = app
        self.project_id = project_id
        #: True while the controller closes this window itself (exit, a new language): no question
        self.closing_quietly = False
        self.actions_by_key: dict[str, QAction] = {}
        self.menus: dict[str, QMenu] = {}
        self.history_dialog: HistoryDialog | None = None
        self._build_actions()
        self._build_menus()
        self._build_toolbar()
        self._build_status_bar()
        self._build_joint_panel()
        self.reasons = disabled_reasons.install(self)
        self.resize(1100, 700)
        self.refresh()

    # -------------------------------------------------------- what it shows

    @property
    def document(self):
        return self.app.workspace.get(self.project_id)

    def busy(self) -> bool:
        """A calculation of this window is running, or one of its dialogs is open: rebuilding it
        now (a new language) would lose them (spec 001, «Casos límite»)."""

        if getattr(self, "task_worker", None) is not None:
            return True
        dialogs = (getattr(self, "settings_dialog", None), self.history_dialog, getattr(self, "slope_dialog", None),
                   getattr(self, "joint_dialog", None), getattr(self, "water_dialog", None),
                   getattr(self, "load_dialog", None))
        # a dialog deletes itself when it closes: what is left of it is no open dialog
        return any(dialog is not None and isValid(dialog) and dialog.isVisible() for dialog in dialogs)

    def project_name(self) -> str:
        document = self.document
        if document.path is not None:
            return document.path.name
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
        self.menus["window"].aboutToShow.connect(self._fill_window_menu)
        self._fill_window_menu()

    def _build_toolbar(self) -> None:
        self.toolbar = self.addToolBar(tr("Main"))
        self.toolbar.setObjectName("main_toolbar")
        self.toolbar.setMovable(False)
        for key in TOOLBAR:
            self.toolbar.addAction(self.actions_by_key[key])
        # the history of the model as the drop down of Undo (RF-18)
        self.undo_menu = QMenu(self)
        self.undo_menu.aboutToShow.connect(self._fill_undo_menu)
        button = self.toolbar.widgetForAction(self.actions_by_key["undo"])
        if isinstance(button, QToolButton):
            button.setMenu(self.undo_menu)
            button.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        self.actions_by_key["show_toolbar"].setChecked(True)

    def _build_status_bar(self) -> None:
        bar = ElidingStatusBar(self)
        self.setStatusBar(bar)
        #: the state of the calculation (RF-32)
        self.calc_label = QLabel()
        self.calc_label.setObjectName("calc_state")
        #: what each analysis says when it is disabled or failed (RF-21, RF-27)
        self.notes_label = QLabel()
        self.notes_label.setObjectName("analysis_notes")
        bar.addPermanentWidget(self.notes_label)
        bar.addPermanentWidget(self.calc_label)
        #: the places other specs fill (FS of each failure, block viewed, filter, coordinates: spec 010)
        self.status_slots: dict[str, QLabel] = {}
        self.actions_by_key["show_status_bar"].setChecked(True)

    def _build_joint_panel(self) -> None:
        """The orientations of the joints in a side panel (spec 003, RF-24)."""

        self.joint_panel = JointPanel(self)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.joint_panel)
        action = self.actions_by_key["show_joint_panel"]
        action.setChecked(True)
        self.joint_panel.visibilityChanged.connect(
            lambda _visible: action.setChecked(not self.joint_panel.isHidden()))

    def status_slot(self, key: str) -> QLabel:
        """A permanent place of the status bar, made the first time a spec asks for it (RF-32), left of the
        state of the calculation and in the order they are asked for (the wedge, the planar failure, the toppling)."""

        if key not in self.status_slots:
            label = QLabel()
            label.setObjectName(f"slot_{key}")
            self.statusBar().insertPermanentWidget(len(self.status_slots), label)
            self.status_slots[key] = label
        return self.status_slots[key]

    # -------------------------------------------------------- refreshing (RF-15, RF-18, RF-29, RF-32)

    def refresh(self) -> None:
        document = self.document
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
        gate(self.actions_by_key["open_location"], document.path is not None,
             tr("The project has never been saved: it has no folder yet"))
        if not ANALYSES:
            gate(self.actions_by_key["compute"], False, tr("There is no analysis to compute yet"))
        else:
            gate(self.actions_by_key["compute"], bool(document.out_of_date()),
                 tr("The results already belong to the model"))
        self.actions_by_key["auto_compute"].setChecked(self.app.auto_compute)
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
        # what the water says while it is computed: the phreatic surface missing (spec 007, RF-13)
        notes += [text_of(said) for said in water_problems(document.project.section("water"))]
        # what the toppling warns: upslope toppling, point loads left out (spec 008, RF-14, RF-17)
        toppling = document.results.get("toppling")
        if states.get("toppling") is State.CURRENT and toppling is not None and toppling.data:
            for orientation in toppling.data.get("orientations", []):
                notes += [text_of(Said(w["code"], w.get("fields", {}))) for w in orientation.get("warnings", [])]
        # what the optimization of the bolt pattern says (spec 009, RF-17, RF-18)
        optimization = self._optimization(states)
        if optimization is not None and optimization.get("reason"):
            reason = optimization["reason"]
            notes.append(text_of(Said(reason["code"], reason.get("fields", {}))))
        self.notes_label.setText(" · ".join(notes))
        self.notes_label.setVisible(bool(notes))
        self._show_wedge(states)
        self._show_planar(states)
        self._show_toppling(states)
        self._show_spacing(optimization)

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
            text = tr("Wedge: no wedge is formed")
            tip = self._reason_of(data)
        elif math.isinf(data["min_fs"]):
            text = tr("Wedge: stable without limit")
        else:
            text = tr("Wedge FS: {fs}").format(fs=format_number(data["min_fs"], 3))
            critical = next((w for w in data["wedges"] if w["id"] == data["critical"]), None)
            if critical is not None:
                tip = tr("Critical wedge: joints {joints}").format(joints=", ".join(str(j) for j in critical["joints"]))
        self._show_slot("wedge", data, text, tip)

    def _show_planar(self, states) -> None:
        """The minimum FS of the planar blocks in the status bar, as that of the wedges (spec 005, RF-14,
        RF-15; B5, B11), and «(2D equivalent)» with the apparent dip."""

        data = self._current_data(states, "planar")
        if data is None:
            return
        tip = ""
        if data.get("min_fs") is None:
            text = tr("Planar: no planar block is formed")
            tip = self._reason_of(data)
        elif math.isinf(data["min_fs"]):
            text = tr("Planar: stable without limit")
        else:
            text = tr("Planar FS: {fs}").format(fs=format_number(data["min_fs"], 3))
            critical = next((b for b in data["blocks"] if b["id"] == data["critical"]), None)
            if critical is not None:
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
            if critical is not None:
                modes = [b["mode"] for b in critical["blocks"]]
                tip = tr("Critical toppling joint: {joint}; blocks: {toppling} toppling, {sliding} sliding, "
                         "{stable} stable").format(joint=critical["joint"], toppling=modes.count("toppling"),
                                                   sliding=modes.count("sliding"), stable=modes.count("stable"))
            if limited is not None:
                note = tr("The factor of safety of the toppling is kept between 0.1 and 25.")
                tip = f"{tip}\n{note}" if tip else note
        self._show_slot("toppling", data, text, tip)

    def _optimization(self, states):
        """The optimization of the bolt pattern of the current results (spec 009, RF-16), or None."""

        for key in ("wedge", "planar", "toppling"):
            result = self.document.results.get(key)
            if states.get(key) is State.CURRENT and result is not None and result.data:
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
        slot.setToolTip(text_of(Said(reason["code"], reason.get("fields", {}))) if reason else
                        tr("The largest spacing with which every block reaches the design factor of safety"))
        slot.setVisible(True)

    def _current_data(self, states, key: str):
        """The result of the analysis ``key`` while it belongs to the model; its slot hidden otherwise."""

        if key not in states:
            return None
        result = self.document.results.get(key)
        if states[key] is not State.CURRENT or result is None or result.data is None:
            self.status_slot(key).setVisible(False)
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

    # -------------------------------------------------------- the API, and what follows a change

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
        long = [k for k in out if ANALYSES[k].may_be_long or searching]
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
        self.history_dialog.show()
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

    # -------------------------------------------------------- Analysis (RF-19 to RF-27)

    def do_compute(self) -> None:
        self.recompute()

    def do_auto_compute(self, on: bool) -> None:
        self.app.set_auto_compute(on)

    def do_project_settings(self) -> None:
        settings = self.run("settings_get")
        if settings is None:
            return
        # the box of the force couple moves nothing without bolts (spec 009, RF-14)
        settings = {**settings, "has_bolts": self.document.project.section("support").has_bolts()}
        dialog = ProjectSettingsDialog(self, settings, self.app.save_user_defaults, self.app.forget_user_defaults)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.accepted.connect(lambda: self.apply_settings(dialog.values()))
        self.settings_dialog = dialog
        dialog.open()

    def apply_settings(self, values: dict) -> None:
        if self.run("settings_set", compute=False, **values) is not None:
            self.changed()

    # -------------------------------------------------------- Slope (spec 002, RF-13 to RF-22)

    # The editors of OGR-CoreBlock 016 bring statistics and charts with them (≈ 2.5 s of imports): they
    # are imported when a slope dialog is first opened, not at start (spec 001, «Rendimiento»).

    def do_slope_geometry(self) -> None:
        from ogr_suprablock.gui.slope_dialogs import SlopeGeometryEditor

        self._open_slope(lambda got: SlopeGeometryEditor(got["slope"], got["units"]), lambda: tr("Slope Geometry"),
                         "slope_geometry_set")

    def do_slope_properties(self) -> None:
        from ogr_suprablock.gui.slope_dialogs import SlopePropertiesEditor

        # the material and the water of the slope (spec 007, RF-22)
        self._open_slope(lambda got: SlopePropertiesEditor(got["slope"], got["units"], got["water"]),
                         lambda: tr("Slope Properties"), "slope_properties_set")

    def _open_slope(self, make, title, operation: str) -> None:
        """The dialog of OGR-CoreBlock 016 around the editor, modal to this window (RF-19: the model
        and the units do not change under it) and without waiting (``open``)."""

        from ogr_coreblock.ui.editors.fields import EditorDialog

        got = self.run("slope_get")
        if got is None:
            return
        dialog = EditorDialog(make(got), title, self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(lambda values: self.apply_slope(operation, values))
        self.slope_dialog = dialog
        dialog.open()

    def apply_slope(self, operation: str, values: dict) -> None:
        """Apply or OK: one step of the history through the API (RF-18), then compute and show."""

        if self.run(operation, compute=False, **values) is not None:
            self.changed()

    # -------------------------------------------------------- The phreatic surface (spec 007, RF-18 to RF-21)

    def do_phreatic_add(self) -> None:
        """RF-18: the table with two points at the elevation of the groundwater, from the toe of the slope to one height
        of the slope behind the crest."""

        project = self.document.project
        slope = project.section("slope")
        geometry = slope_geometry(slope)
        height = slope.face.height
        toe = -height / math.tan(math.radians(geometry.face_angle)) if geometry.face_angle is not None else -height
        elevation = project.section("water").groundwater.elevation
        self._open_surface([(toe, elevation), (height, elevation)])

    def do_phreatic_edit(self) -> None:
        self._open_surface(list(self.document.project.section("water").phreatic_surface))

    def _open_surface(self, points) -> None:
        """The table of the points in the dialog of OGR-CoreBlock 016, modal to this window, applied through the API."""

        from ogr_coreblock.ui.editors.fields import EditorDialog

        from ogr_suprablock.gui.slope_dialogs import units_of
        from ogr_suprablock.gui.water_dialogs import PhreaticSurfaceEditor

        editor = PhreaticSurfaceEditor(points, units_of(self.document.project.units))
        dialog = EditorDialog(editor, lambda: tr("Phreatic Surface"), self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(lambda values: self.apply_surface(values))
        self.water_dialog = dialog
        dialog.open()

    def apply_surface(self, values: dict) -> None:
        if self.run("phreatic_surface_set", compute=False, **values) is not None:
            self.changed()

    def do_phreatic_delete(self) -> None:
        """RF-20: without confirmation; Undo brings it back (B9)."""

        if self.run("phreatic_surface_delete", compute=False) is not None:
            self.changed()

    # -------------------------------------------------------- Loading (spec 008, RF-22)

    def do_pressure_loads(self) -> None:
        from ogr_suprablock.gui.load_dialogs import PressureEditor

        self._open_loads(lambda got, units: PressureEditor(got["loads"], units, got["design"]),
                         lambda: tr("Pressure Loading"), "pressure_loads_set")

    def do_seismic_load(self) -> None:
        from ogr_suprablock.gui.load_dialogs import SeismicEditor

        self._open_loads(lambda got, units: SeismicEditor(got["loads"], units), lambda: tr("Seismic Loading"),
                         "seismic_load_set")

    def do_point_loads(self) -> None:
        from ogr_suprablock.gui.load_dialogs import PointLoadsEditor

        height = self.document.project.section("slope").face.height
        self._open_loads(lambda got, units: PointLoadsEditor(got["loads"], units, height, got["design"]),
                         lambda: tr("Define Point Loads"), "point_loads_set")

    def do_force_application(self) -> None:
        from ogr_suprablock.gui.load_dialogs import ForceApplicationEditor

        self._open_loads(lambda got, units: ForceApplicationEditor(got["loads"], units),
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
        dialog.open()

    def apply_loads(self, operation: str, values: dict) -> None:
        if self.run(operation, compute=False, **values) is not None:
            self.changed()

    # -------------------------------------------------------- Support (spec 009, RF-4, RF-7, RF-9, RF-10, RF-23)

    def do_bolt_properties(self) -> None:
        from ogr_suprablock.gui.support_dialogs import BoltPropertiesPage

        standard = self.document.project.section("settings").design_standard
        self._open_support(lambda got, units: BoltPropertiesPage(got, units, standard), lambda: tr("Bolt properties"),
                           "bolt_properties_set")

    def do_bolt_patterns(self) -> None:
        from ogr_suprablock.gui.support_dialogs import BoltPatternsEditor

        self._open_support(BoltPatternsEditor, lambda: tr("Bolt Patterns"), "bolt_patterns_set")

    def do_spot_bolts(self) -> None:
        from ogr_suprablock.gui.support_dialogs import SpotBoltsEditor

        self._open_support(SpotBoltsEditor, lambda: tr("Spot Bolts"), "spot_bolts_set")

    def do_shotcrete(self) -> None:
        from ogr_suprablock.gui.support_dialogs import ShotcretePage

        self._open_support(ShotcretePage, lambda: tr("Shotcrete properties"), "shotcrete_set")

    def _open_support(self, make, title, operation: str) -> None:
        """The editor in the dialog of OGR-CoreBlock 016, modal to this window, applied through the API (RF-22)."""

        from ogr_coreblock.ui.editors.fields import EditorDialog

        from ogr_suprablock.gui.slope_dialogs import units_of

        got = self.run("support_get")
        if got is None:
            return
        dialog = EditorDialog(make(got, units_of(got["units"])), title, self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(lambda values: self.apply_support(operation, values))
        self.support_dialog = dialog
        dialog.open()

    def apply_support(self, operation: str, values: dict) -> None:
        if self.run(operation, compute=False, **values) is not None:
            self.changed()

    # -------------------------------------------------------- Joints (spec 003, RF-1 to RF-23)

    # As the slope's, the dialogs are imported when first opened (the common editors bring statistics
    # and charts), opened with ``open()``, modal to this window, and applied through the API.

    def do_joint_orientations(self) -> None:
        from ogr_suprablock.gui.joint_dialogs import open_orientations

        got = self.run("joints_get")
        if got is not None:
            project = self.document.project
            basal = project.section("settings").block_shape == "basal_joint"  # spec 004, RF-18
            self._open_joints(open_orientations(self, got, project.section("slope"), basal), "joint_orientations_set")

    def do_joint_properties(self) -> None:
        from ogr_suprablock.gui.joint_dialogs import open_properties

        got = self.run("joints_get")
        if got is not None:
            method = self.document.project.section("water").groundwater.method  # spec 007, RF-23
            self._open_joints(open_properties(self, got, method), "joint_properties_set")

    def do_joint_import(self) -> None:
        from ogr_suprablock.gui.joint_dialogs import open_import

        path = questions.joint_file(self)
        if not path:
            return
        got = self.run("joints_get")
        dialog = open_import(self, got, path) if got is not None else None
        if dialog is not None:
            self._open_joints(dialog, "joints_import")

    def _open_joints(self, dialog, operation: str) -> None:
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.applied.connect(lambda values: self.apply_joints(operation, values))
        self.joint_dialog = dialog
        dialog.open()

    def apply_joints(self, operation: str, values: dict) -> None:
        """Apply or OK: one step of the history through the API (RF-20), then compute and show."""

        if self.run(operation, compute=False, **values) is not None:
            self.changed()

    # -------------------------------------------------------- Window and Help

    def _fill_window_menu(self) -> None:
        menu = self.menus["window"]
        menu.clear()
        for window in self.app.windows():
            action = menu.addAction(window.project_name())
            action.setCheckable(True)
            action.setChecked(window is self)
            action.setStatusTip(tr("Bring this project's window to the front"))
            action.triggered.connect(lambda _=False, w=window: self.app.activate(w))

    def do_about(self) -> None:
        box = QMessageBox(QMessageBox.Icon.Information, tr("About OGR SupraBlock"), self.app.about_text(),
                          QMessageBox.StandardButton.Ok, self)
        box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.about_box = box
        box.open()

    # -------------------------------------------------------- closing (RF-15)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if self.closing_quietly or self.app.may_close(self):
            event.accept()
            self.app.forget(self)
        else:
            event.ignore()

