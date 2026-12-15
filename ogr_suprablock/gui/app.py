# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The controller of the program: its windows, its preferences and its look (spec 001, RF-5, RF-13,
RF-16, RF-17, RF-20, RF-26, RF-33; plan, «Una ventana por proyecto dentro de un proceso»).

One workspace of the API holds every open project; one window shows each. The documents live in the
workspace, not in the windows, so the windows can be rebuilt in another language with the same
projects, histories and results (RF-33, as OGR Data does).

The preferences that outlive a session (language, theme, automatic computation, recent files, the
user's default settings) are kept by ``ogr_ui.Preferences``, which the tests point at a folder of
their own (``OGR_SETTINGS_DIR``, rule 5).
"""

from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import QTimer

import ogr_coreblock
import ogr_ui
from ogr_ui import qt_catalog, themes
from ogr_ui.dialogs.preferences_dialog import PreferencesDialog
from ogr_ui.i18n import current_language, set_language, tr
from ogr_ui.user_prefs import Preferences

import ogr_suprablock
from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError, say
from ogr_suprablock.gui import questions
from ogr_suprablock.gui.main_window import MainWindow, text_of

APPLICATION = "OGR SupraBlock"
FILE_STEM = "ogr-suprablock"
RECENT_KEY, RECENT_MAX = "recent_files", 8
AUTO_COMPUTE_KEY = "auto_compute"
DEFAULTS_KEY = "project_defaults"
#: the display options the user made the default (spec 010, RF-23, decision 4), apart from the settings
DISPLAY_DEFAULTS_KEY = "display_defaults"
#: the author and the company the user made the default (spec 016, RF-1)
SUMMARY_DEFAULTS_KEY = "summary_defaults"
#: how often an exit or a new language waiting for a window looks again (a cancelled calculation
#: returns at its next step; a dialog closes when the user closes it)
WAIT_MS = 100


#: what the progress of a calculation says in each failure a probabilistic analysis samples (spec 012, RF-8)
PHASE_TEXTS = {"wedge": "Wedge: samples", "planar": "Planar: samples", "toppling": "Toppling: samples",
               # spec 013, RF-18: the samples of every bench face angle of the bench design
               "wedge.bench": "Wedge, bench design: samples", "planar.bench": "Planar, bench design: samples",
               "toppling.bench": "Toppling, bench design: samples"}


def install_progress_phases() -> None:
    """The progress of the calculations says which failure is being sampled (``ogr_ui.background``)."""

    from ogr_ui.background import install_progress

    def phase() -> str:
        # imported when a calculation reports, not at start (spec 001, «Rendimiento»)
        from ogr_suprablock.core.probabilistic.run import current_phase

        return current_phase()

    install_progress(phase=phase, phase_texts=PHASE_TEXTS)


def preferences() -> Preferences:
    return Preferences(APPLICATION, FILE_STEM)


class SupraBlockApp:
    def __init__(self, qapp, prefs: Preferences | None = None) -> None:
        self.qapp = qapp
        self.prefs = prefs or preferences()
        # the window decides when to compute (quick here, long in the background: RF-22)
        self.workspace = Workspace(auto_compute=False)
        install_progress_phases()
        self._windows: list[MainWindow] = []
        self._preferences_dialog = None

    # -------------------------------------------------------- preferences (RF-17, RF-20, RF-26)

    def _get(self, key: str, default=None):
        return self.prefs.settings().value(key, default)

    def _set(self, key: str, value) -> None:
        settings = self.prefs.settings()
        if value is None:
            settings.remove(key)
        else:
            settings.setValue(key, value)
        settings.sync()

    @property
    def auto_compute(self) -> bool:
        return str(self._get(AUTO_COMPUTE_KEY, "true")).lower() != "false"

    def set_auto_compute(self, on: bool) -> None:
        self._set(AUTO_COMPUTE_KEY, "true" if on else "false")
        for window in self.windows():
            if on:
                window.recompute()  # what became out of date while it was off (RF-20)
            else:
                window.refresh()

    def recent_files(self) -> list[str]:
        value = self._get(RECENT_KEY, [])
        if isinstance(value, str):
            value = [value] if value else []
        return [str(v) for v in value][:RECENT_MAX]

    def add_recent(self, path) -> None:
        path = str(Path(path).resolve())
        recent = [p for p in self.recent_files() if Path(p) != Path(path)]
        self._set(RECENT_KEY, [path, *recent][:RECENT_MAX])

    def remove_recent(self, path) -> None:
        self._set(RECENT_KEY, [p for p in self.recent_files() if p != str(path)])

    def _json(self, key: str) -> dict | None:
        text = self._get(key)
        try:
            value = json.loads(text) if text else None
        except (TypeError, ValueError):
            return None
        return value if isinstance(value, dict) else None

    def user_defaults(self) -> dict | None:
        """The settings and the display options the user made the default (spec 001, RF-26; spec 010, RF-23)."""

        value = self._json(DEFAULTS_KEY)
        display = self._json(DISPLAY_DEFAULTS_KEY)
        if display is not None:
            value = {**(value or {}), "views": {"display": display}}
        summary = self._json(SUMMARY_DEFAULTS_KEY)
        if summary is not None:  # spec 016, RF-1: the author and the company of a new project
            value = {**(value or {}), "summary": {k: str(summary.get(k, "")) for k in ("author", "company")}}
        return value

    def save_summary_defaults(self, author: str, company: str) -> None:
        """«Defaults…» of the project summary (spec 016, RF-1)."""

        self._set(SUMMARY_DEFAULTS_KEY, json.dumps({"author": author, "company": company}))

    def forget_summary_defaults(self) -> None:
        self._set(SUMMARY_DEFAULTS_KEY, None)

    def save_display_defaults(self, display: dict) -> None:
        """«Make current settings the default» of the display options (spec 010, RF-23)."""

        self._set(DISPLAY_DEFAULTS_KEY, json.dumps(display))

    def forget_display_defaults(self) -> None:
        self._set(DISPLAY_DEFAULTS_KEY, None)

    def save_user_defaults(self, values: dict) -> None:
        """«Make current settings the default» with the values of the dialog (RF-26)."""

        settings = {"analyses": dict(values.get("analyses", {}))}
        if "design_fs" in values:  # spec 004: the design and the wedge settings too
            settings["design"] = {"factor_of_safety": values["design_fs"], "standard": values["design_standard"],
                                  "user_standards": values["user_standards"]}
            settings["wedge"] = {"block_shape": values["wedge_shape"], "socket_wedges": values["socket_wedges"]}
        if "orientation_definition" in values:  # spec 005: the orientation definition of the planar failure
            settings["planar"] = {"orientation_definition": values["orientation_definition"]}
        if "block_generation" in values:  # spec 006: the generation of the toppling blocks
            settings["toppling"] = {"block_generation": values["block_generation"]}
            if "toppling_model" in values:  # spec 018, RF-1
                settings["toppling"]["toppling_model"] = values["toppling_model"]
        if "barton_bandis_limit" in values:  # R01-04, RF-5
            settings["strength"] = {"barton_bandis_limit": bool(values["barton_bandis_limit"])}
        stored = {"units": values["units"], "settings": settings}
        self._set(DEFAULTS_KEY, json.dumps(stored))

    def forget_user_defaults(self) -> None:
        self._set(DEFAULTS_KEY, None)

    # -------------------------------------------------------- projects (RF-5, RF-13, RF-16)

    def windows(self) -> list[MainWindow]:
        return list(self._windows)

    def _show(self, project_id: str) -> MainWindow:
        window = MainWindow(self, project_id)
        self._windows.append(window)
        window.show()
        return window

    def new_project(self) -> MainWindow:
        # the joint set and the property of a new project are named in the language of the window
        # (spec 003, decision 9; «Joint property %d» is the name the common editor gives a new one)
        names = {"joint_set": tr("Joint set {n}").format(n=1), "joint_property": tr("Joint property %d") % 1}
        summary = call(self.workspace, "project_new", defaults=self.user_defaults(), compute=False, names=names)
        window = self._show(summary["project_id"])
        window.changed()
        return window

    def open_paths(self, paths, parent=None) -> list[MainWindow]:
        """RF-8, RF-9, RF-13: each file in its window; one already open is brought to the front; one
        that cannot be read says why and leaves the open projects as they were."""

        shown = []
        for path in paths:
            try:
                summary = call(self.workspace, "project_open", path=str(path), compute=False)
            except ProjectError as error:
                questions.tell_error(parent, tr("Open"), text_of(error.said))
                continue
            if summary["already_open"]:
                window = self.window_of(summary["project_id"])
                self.activate(window)
            else:
                window = self._show(summary["project_id"])
                if "converted" in summary:
                    converted = say("file.converted", **summary["converted"]["fields"])
                    window.statusBar().showMessage(text_of(converted), 15000)
                window.changed()
            self.add_recent(path)
            shown.append(window)
        return shown

    def open_recent(self, path: str, parent: MainWindow) -> None:
        if not Path(path).is_file():
            self.remove_recent(path)
            parent.statusBar().showMessage(
                tr("«{name}» is no longer there: taken off the list").format(name=Path(path).name), 10000)
            return
        self.open_paths([path], parent)

    def window_of(self, project_id: str) -> MainWindow:
        return next(w for w in self._windows if w.project_id == project_id)

    def activate(self, window: MainWindow) -> None:
        window.show()
        window.raise_()
        window.activateWindow()

    def may_close(self, window: MainWindow) -> bool:
        """RF-15: a project with unsaved changes asks once: save, don't save, or cancel."""

        if not window.document.modified:
            return True
        answer = questions.ask_unsaved(window, window.project_name())
        if answer == questions.SAVE:
            return window.save(as_new=False)
        return answer == questions.DISCARD

    def forget(self, window: MainWindow) -> None:
        """A window has closed: its project too, unless the window is being rebuilt."""

        if window in self._windows:
            self._windows.remove(window)
        if not getattr(window, "rebuilding", False) and window.project_id in self.workspace.documents:
            call(self.workspace, "project_close", project_id=window.project_id, discard=True)

    def exit(self) -> bool:
        """RF-16: cancel the calculations running, then ask project by project; Cancel in any stops
        the exit and closes nothing.

        A calculation runs in a local event loop of its window (``ogr_ui.background.run_task``), so
        an Exit from another window arrives while it is still on the stack: closing its window then
        would pull the project from under it. The calculations are asked to stop, and the exit comes
        back once they have returned (False now: nothing has closed yet)."""

        running = [w for w in self.windows() if getattr(w, "task_worker", None) is not None]
        if running:
            for window in running:
                window.task_worker.stop.set()
            QTimer.singleShot(WAIT_MS, self.exit)
            return False
        for window in self.windows():
            if not self.may_close(window):
                return False
        for window in self.windows():
            window.closing_quietly = True
            window.close()
        return True

    # -------------------------------------------------------- look (RF-33)

    def show_preferences(self, parent: MainWindow) -> None:
        dialog = PreferencesDialog(parent, active_theme=themes.current_theme(self.qapp))
        dialog.language_changed.connect(self.change_language)
        dialog.theme_changed.connect(self.change_theme)
        self._preferences_dialog = dialog
        dialog.open()

    def change_theme(self, name: str) -> None:
        themes.apply_theme(self.qapp, name)
        self.prefs.save_theme(name)

    def change_language(self, code: str) -> None:
        """The new language at once: every window is built again with the same project, history,
        results, size and place (RF-33; as OGR Data, without retranslating widget by widget)."""

        set_language(code)
        qt_catalog.switch_qt_translator(self.qapp, code)
        self.prefs.save_language(code)
        self.rebuild_windows()

    def rebuild_windows(self, windows: list[MainWindow] | None = None) -> None:
        """Build again ``windows`` (every one by default) in the language now set. A window with a
        dialog open or a calculation running waits until it has neither, and is rebuilt then
        (spec 001, «Casos límite»): a rebuild would lose the dialog or the calculation."""

        active = self.qapp.activeWindow()
        waiting = []
        for old in (self.windows() if windows is None else [w for w in windows if w in self._windows]):
            if old.busy():
                waiting.append(old)
                continue
            new = MainWindow(self, old.project_id)
            new.restoreGeometry(old.saveGeometry())
            new.toolbar.setVisible(old.toolbar.isVisible())
            new.actions_by_key["show_toolbar"].setChecked(old.toolbar.isVisible())
            new.statusBar().setVisible(old.statusBar().isVisible())
            new.actions_by_key["show_status_bar"].setChecked(old.statusBar().isVisible())
            new.joint_panel.setVisible(not old.joint_panel.isHidden())
            new.actions_by_key["show_joint_panel"].setChecked(not old.joint_panel.isHidden())
            new.views.adopt(old.views)  # the failure active and the block in view of each (spec 010)
            new.refresh()
            self._windows[self._windows.index(old)] = new
            if old.isVisible():
                new.show()
                if not old.isMaximized():  # restoreGeometry keeps a window inside the screen it guesses
                    new.resize(old.size())
                    new.move(old.pos())
            old.rebuilding = True
            old.closing_quietly = True
            old.close()
            old.deleteLater()
            if old is active:
                self.activate(new)
        if waiting:
            QTimer.singleShot(WAIT_MS, lambda: self.rebuild_windows(waiting))

    def about_text(self) -> str:
        return tr("OGR SupraBlock {program}\nOGR-CoreBlock {core}\nOGR-GUI {gui}\n\n"
                  "Rock slope stability against planar, wedge and toppling failure.\n"
                  "© 2026 Samuel Sáez López (UPCT). AGPL-3.0-or-later.").format(
            program=ogr_suprablock.__version__, core=ogr_coreblock.__version__, gui=ogr_ui.__version__)


def apply_saved_look(qapp, prefs: Preferences) -> None:
    """The language and the theme of the last session, before any window is built."""

    language = prefs.saved_language()
    if language and language != current_language():
        set_language(language)
    qt_catalog.switch_qt_translator(qapp, current_language())
    theme = prefs.saved_theme()
    if theme:
        themes.apply_theme(qapp, theme)
