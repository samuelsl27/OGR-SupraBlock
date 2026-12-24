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
from shiboken6 import isValid

import ogr_coreblock
import ogr_ui
from ogr_ui import qt_catalog, themes
from ogr_ui.dialogs.preferences_dialog import PreferencesDialog
from ogr_ui.i18n import current_language, set_language, tr
from ogr_ui.user_prefs import Preferences

import ogr_suprablock
from ogr_suprablock.api import units
from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core import examples
from ogr_suprablock.core.messages import ProjectError, say
from ogr_suprablock.gui import questions, window_places
from ogr_suprablock.gui.app_icon import app_icon
from ogr_suprablock.gui.dialog_place import open_placed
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
#: the folder of the last file used in the program, for the file dialogs of a window without one (R01-15, RF-2)
LAST_FOLDER_KEY = "last_folder"
#: how long after a new language or theme the activations of the windows are not the user's (R01-15, RF-3): the
#: system activates a window it shows when it gets round to it, after the controller has put the one in front
SETTLE_MS = 300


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
        # spec 020, RF-3: the program's icon for every window and dialog, those without a parent too
        qapp.setWindowIcon(app_icon())
        # the window decides when to compute (quick here, long in the background: RF-22)
        self.workspace = Workspace(auto_compute=False)
        install_progress_phases()
        self._windows: list[MainWindow] = []
        #: the project windows in the order they were last active, the one in front last (R01-15, RF-1, RF-3)
        self._used: list[MainWindow] = []
        #: while the windows are rebuilt or restyled their activations are not the user's (R01-15, RF-3)
        self._settling = False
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
        self.set_last_folder(str(Path(path).parent))  # a project opened or saved is a folder used (R01-15, RF-2)

    def last_folder(self) -> str | None:
        """The folder used last in the program, in this session or an earlier one, if it is still there (R01-15,
        RF-2)."""

        value = self._get(LAST_FOLDER_KEY)
        return value if isinstance(value, str) and value and Path(value).is_dir() else None

    def set_last_folder(self, folder) -> None:
        if folder:
            self._set(LAST_FOLDER_KEY, str(folder))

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

    def window_used(self, window: MainWindow) -> None:
        """``window`` has become the active one: the last of the order of use (R01-15, RF-1, RF-3)."""

        if self._settling or window not in self._windows:
            return
        if window in self._used:
            self._used.remove(window)
        self._used.append(window)

    def used_window(self) -> MainWindow | None:
        """The project window used last that is still open: the last one activated, or the last one shown if none
        has been (R01-15, RF-1)."""

        for window in reversed(self._used):
            if window in self._windows:
                return window
        return self._windows[-1] if self._windows else None

    def _in_order_of_use(self) -> list[MainWindow]:
        """The open project windows, the one used last at the end."""

        used = [w for w in self._used if w in self._windows]
        return [w for w in self._windows if w not in used] + used

    def _show(self, project_id: str) -> MainWindow:
        window = MainWindow(self, project_id)
        # R01-15, RF-1: the size and the state of the project window used last, or of the last one closed
        used = self.used_window()
        window_places.place_project_window(window, used, None if used is not None else self._saved_geometry())
        self._windows.append(window)
        window.show()
        return window

    def restore_window(self, window, key: str, default) -> bool:
        """R01-15, RF-1: ``window`` (the report, the bench results), not shown yet, with the size and the state it
        was closed with; ``default`` (a ``QSize``) the first time."""

        return window_places.restore_size_and_state(window, self._get(key), default)

    def keep_window(self, window, key: str) -> None:
        """R01-15, RF-1: the size and the state of ``window`` as it closes, for the next one."""

        self._set(key, window_places.size_and_state(window))

    def _saved_geometry(self):
        from PySide6.QtCore import QByteArray

        value = self._get(window_places.MAIN_KEY)
        return value if isinstance(value, QByteArray) else None

    def new_project(self) -> MainWindow:
        # the joint set and the property of a new project are named in the language of the window
        # (spec 003, decision 9; «Joint property %d» is the name the common editor gives a new one)
        names = {"joint_set": tr("Joint set {n}").format(n=1), "joint_property": tr("Joint property %d") % 1,
                 "joint_property_2": tr("Joint property %d") % 2}  # review R01-25, RF-7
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
                texts = []
                if "converted" in summary:
                    texts.append(text_of(say("file.converted", **summary["converted"]["fields"])))
                if "automatic_length" in summary:  # review R01-25, RF-5; R02-04, RF-4: the results change, said longer
                    said = summary["automatic_length"]
                    texts.append(text_of(say(said["code"], **said["fields"])))
                if texts:
                    window.statusBar().showMessage(" ".join(texts), 15000 * len(texts))
                window.changed()
            self.add_recent(path)
            shown.append(window)
        return shown

    def open_example(self, key: str, parent=None) -> MainWindow | None:
        """R02-22, RF-3, RF-4: an example model as a new project without a file, in its window and in the language of
        the window. It is not a file of the user: it is not in the recent ones."""

        try:
            english = examples.texts(examples.load(key, units.UNIT_KEYS))
            summary = call(self.workspace, "example_open", key=key, compute=False, texts={t: tr(t) for t in english if t})
        except ProjectError as error:
            questions.tell_error(parent, tr("Open Example"), text_of(error.said))
            return None
        window = self._show(summary["project_id"])
        window.changed()
        window.statusBar().showMessage(
            tr("An example: File > Project Summary says what it is and its published result"), 15000)
        return window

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
        if window in self._used:
            self._used.remove(window)
        if not getattr(window, "rebuilding", False):
            # R01-15, RF-1: the next session opens as the last project window closed
            self._set(window_places.MAIN_KEY, window_places.geometry_of(window))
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
        # R01-15, RF-1: the one used last closes last, and it is the one the next session opens as
        for window in self._in_order_of_use():
            window.closing_quietly = True
            window.close()
        return True

    # -------------------------------------------------------- look (RF-33)

    def show_preferences(self, parent: MainWindow) -> None:
        dialog = PreferencesDialog(parent, active_theme=themes.current_theme(self.qapp))
        dialog.language_changed.connect(self.change_language)
        dialog.theme_changed.connect(self.change_theme)
        self._preferences_dialog = dialog
        open_placed(dialog)

    def change_theme(self, name: str) -> None:
        front = self.used_window()
        self._settling = True
        themes.apply_theme(self.qapp, name)  # review R01-23, RF-2: OGR-GUI tells Qt the colour scheme too
        self.prefs.save_theme(name)
        for window in self.windows():
            window.set_toolbar_icons()  # R01-15, RF-5: an icon keeps the colours of the theme it was built with
            window.set_status_icons()  # review R01-23, RF-1: the icons of the failures too
            window.views.refresh_stereonet()  # review R01-24, RF-3: its colours, readable on the new canvas
            window.show_theme()  # review R02-25, RF-2
        dialog = self._preferences_dialog
        if dialog is not None and isValid(dialog):  # open: it would put the theme before back when it is saved
            dialog.cbo_theme.setCurrentIndex(dialog.cbo_theme.findData(name))
        self._restack(front)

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

        # R01-15, RF-3: the one in front is the one the user used last, not the active one (the dialog of the
        # preferences, or none while it closes)
        front = self.used_window()
        rebuilt, settling = False, self._settling
        # closing a window makes the system activate another at once: not the user's choice
        self._settling = True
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
            shown = old.actions_by_key["show_excluded_joints"].isChecked()  # review R02-21, RF-2
            new.actions_by_key["show_excluded_joints"].setChecked(shown)
            new.joint_panel.show_excluded(shown)
            new.views.adopt(old.views)  # the failure active and the block in view of each (spec 010)
            new.refresh()
            self._windows[self._windows.index(old)] = new
            if old in self._used:  # the same place in the order of use
                self._used[self._used.index(old)] = new
            if front is old:
                front = new
            if old.isVisible():
                new.show()
                if not old.isMaximized():  # restoreGeometry keeps a window inside the screen it guesses
                    new.resize(old.size())
                    new.move(old.pos())
            old.rebuilding = True
            old.closing_quietly = True
            old.close()
            old.deleteLater()
            rebuilt = True
        if rebuilt:  # a pass that only waits leaves the windows alone: the user is in one of their dialogs
            self._restack(front)
        else:
            self._settling = settling
        if waiting:
            QTimer.singleShot(WAIT_MS, lambda: self.rebuild_windows(waiting))

    def _restack(self, front: MainWindow | None) -> None:
        """R01-15, RF-3: the windows raised in their order of use and ``front`` active, now and again once the
        system has activated what it showed (``SETTLE_MS``); the activations in between are not the user's."""

        self._settling = True
        order = self._in_order_of_use()
        for window in order:
            if window is not front and isValid(window) and window.isVisible():
                window.raise_()
        if front is not None and front in self._windows:
            self.activate(front)

        def settle() -> None:
            self._settling = False
            # the order of use as it was: whatever the system activated meanwhile was not the user's choice
            self._used = [w for w in order if w in self._windows]
            if front is None or front not in self._windows or not isValid(front):
                return
            active = self.qapp.activeWindow()
            if active is not front and (active is None or active in self._windows):
                self.activate(front)
            self.window_used(front)

        QTimer.singleShot(SETTLE_MS, settle)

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
    # the style of the suite (OGR-GUI 0.2.7, spec 015): the arrows of the numeric fields and the chosen row of a list.
    # Once, at start, and before the theme: the palette the light theme keeps is the style's
    themes.install_style(qapp)
    saved = prefs.saved_theme()
    if saved:
        themes.apply_theme(qapp, saved)  # review R01-23, RF-2
