# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001: the main window, off screen.

RF-3 (menus), RF-5, RF-9 to RF-11, RF-13, RF-15 to RF-22, RF-30 to RF-32, RF-34. Every question
the window would wait for is answered by the test (``_gui.answers``)."""

from __future__ import annotations

import json
import os
import stat
from pathlib import Path

from _fakes import BROKEN, CALLS, LONG, ON_STEP, PLANAR, WEDGE, analyses
from _gui import answers, folder, program, qapp, recorder
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QPushButton

import ogr_coreblock
import ogr_ui
from ogr_ui.testing import menus

import ogr_suprablock
from ogr_suprablock.gui import questions


def _menu_titles(window) -> list[str]:
    return [a.text() for a in window.menuBar().actions()]


# ------------------------------------------------------------ T14: start and menus


def test_the_program_starts_with_the_default_project_and_every_action_in_a_menu():
    with program() as app:
        window = app.new_project()
        assert window.isVisible() and window.windowTitle().startswith("Project 1[*]")
        assert window.document.project.units == "metric_kpa" and not window.isWindowModified()
        assert menus.unreachable(window, window.actions_by_key) == []
        assert menus.silent_disabled(window, window.actions_by_key) == []
        assert menus.silent_disabled(window) == []
        assert _menu_titles(window) == ["File", "Edit", "View", "Analysis", "Window", "Help"]
        file_menu = [a.text() for a in window.menus["file"].actions() if not a.isSeparator()]
        assert file_menu == ["New", "Open…", "Open Recent", "Open File Location", "Save", "Save As…", "Close",
                             "Preferences…", "Exit"]
        assert window.calc_label.text() == "Ready"  # no analysis registered: nothing to compute


def test_about_gives_the_versions():
    with program() as app:
        text = app.about_text()
        for version in (ogr_suprablock.__version__, ogr_coreblock.__version__, ogr_ui.__version__):
            assert version in text
        window = app.new_project()
        window.do_about()
        assert window.about_box.isVisible() and "OGR-CoreBlock" in window.about_box.text()


# ------------------------------------------------------------ T15: File


def test_open_file_location_waits_for_a_saved_file():
    with program() as app, folder() as where:
        window = app.new_project()
        action = window.actions_by_key["open_location"]
        assert not action.isEnabled() and "never been saved" in action.statusTip()
        shown = []
        with answers(save_path=lambda w, name: str(where / "talud.ogrsb"), reveal=shown.append):
            assert window.do_save()
            action.trigger()
        assert action.isEnabled() and shown == [where]
        assert window.windowTitle().startswith("talud.ogrsb")


def test_a_broken_file_says_why_and_leaves_the_open_projects():
    with program() as app, folder() as where:
        window = app.new_project()
        bad = where / "bad.ogrsb"
        bad.write_text('{"format": "ogrsb", "format_version": 1, "written_by": {}}', encoding="utf-8")
        tell = recorder()
        with answers(tell_error=tell):
            assert app.open_paths([bad], window) == []
        assert len(tell.told) == 1 and "units: the field is missing" in tell.told[0]
        assert app.windows() == [window] and len(app.workspace.documents) == 1


def test_a_file_changed_on_disk_asks_before_it_is_replaced():
    with program() as app, folder() as where:
        window = app.new_project()
        path = where / "a.ogrsb"
        with answers(save_path=lambda w, name: str(path)):
            window.do_save()
        theirs = path.read_bytes().replace(b'"metric_kpa"', b'"metric_mpa"')
        path.write_bytes(theirs)
        asked = []
        with answers(ask_changed_on_disk=lambda w, name: asked.append(name) or questions.CANCEL):
            assert not window.do_save()
        assert asked == ["a.ogrsb"] and path.read_bytes() == theirs
        with answers(ask_changed_on_disk=lambda w, name: questions.OVERWRITE):
            assert window.do_save()
        assert b'"metric_kpa"' in path.read_bytes()


def test_a_file_that_cannot_be_written_says_why_and_offers_save_as():
    with program() as app, folder() as where:
        window = app.new_project()
        path = where / "locked.ogrsb"
        with answers(save_path=lambda w, name: str(path)):
            window.do_save()
        os.chmod(path, stat.S_IREAD)
        try:
            offered, tell = [], recorder()
            with answers(tell_error=tell, save_path=lambda w, name: offered.append(name) or ""):
                assert not window.do_save()
            assert len(tell.told) == 1 and "locked.ogrsb cannot be saved" in tell.told[0]
            assert offered == ["locked.ogrsb"]
        finally:
            os.chmod(path, stat.S_IREAD | stat.S_IWRITE)


# ------------------------------------------------------------ T16: recent files


def test_recent_files_keep_eight_and_drop_a_missing_one_saying_so():
    with program() as app, folder() as where:
        window = app.new_project()
        paths = []
        for n in range(9):
            path = where / f"p{n}.ogrsb"
            with answers(save_path=lambda w, name, p=path: str(p)):
                window.do_save_as()
            paths.append(path)
        recent = app.recent_files()
        assert len(recent) == 8 and Path(recent[0]).name == "p8.ogrsb" and "p0.ogrsb" not in str(recent)
        assert Path(os.environ["OGR_SETTINGS_DIR"], "ogr-suprablock.ini").is_file()
        paths[5].unlink()
        app.open_recent(str(paths[5].resolve()), window)
        assert "p5.ogrsb» is no longer there" in window.statusBar().currentMessage()
        assert len(app.recent_files()) == 7
        window._fill_recent()
        assert [a.text() for a in window.recent_menu.actions()][0] == "p8.ogrsb"


# ------------------------------------------------------------ T17: projects, closing and exit


def test_a_file_already_open_brings_its_window_and_the_window_menu_lists_the_projects():
    with program() as app, folder() as where:
        window = app.new_project()
        path = where / "a.ogrsb"
        with answers(save_path=lambda w, name: str(path)):
            window.do_save()
        assert app.open_paths([path]) == [window] and len(app.windows()) == 1
        second = app.new_project()
        second._fill_window_menu()
        entries = [(a.text(), a.isChecked()) for a in second.menus["window"].actions()]
        assert entries == [("a.ogrsb", False), ("Project 2", True)]


def test_closing_asks_only_for_changes_of_the_model():
    with analyses(WEDGE, PLANAR):
        with program() as app:
            window = app.new_project()
            window.actions_by_key["show_toolbar"].trigger()  # a change of display only
            asked = []
            with answers(ask_unsaved=lambda w, name: asked.append(name) or questions.CANCEL):
                window.apply_settings({"units": "metric_mpa", "analyses": {"wedge": True, "planar": True}})
                window.do_undo()  # back to the state of the new project
                assert window.close()
            assert asked == [] and app.windows() == [] and app.workspace.documents == {}


def test_exit_asks_project_by_project_and_cancel_closes_nothing():
    with program() as app:
        one, two = app.new_project(), app.new_project()
        for window in (one, two):
            window.apply_settings({"units": "metric_mpa"})
        asked = []

        def answer(w, name):
            asked.append(name)
            return questions.DISCARD if name == "Project 1" else questions.CANCEL

        with answers(ask_unsaved=answer):
            assert not app.exit()
        assert asked == ["Project 1", "Project 2"] and len(app.windows()) == 2
        with answers(ask_unsaved=lambda w, name: questions.DISCARD):
            assert app.exit()
        assert app.windows() == [] and app.workspace.documents == {}


# ------------------------------------------------------------ T19: undo


def test_undo_names_its_step_and_the_drop_down_goes_back():
    with program() as app:
        window = app.new_project()
        undo = window.actions_by_key["undo"]
        assert not undo.isEnabled() and undo.statusTip() == "There is nothing to undo"
        window.apply_settings({"units": "metric_mpa"})
        window.apply_settings({"units": "imperial_psf"})
        assert undo.isEnabled() and undo.text() == "Undo: Project settings"
        window._fill_undo_menu()
        steps = window.undo_menu.actions()
        assert [a.text() for a in steps] == ["Project settings", "Project settings", "Project as opened or created"]
        assert steps[0].isChecked()
        steps[2].trigger()
        assert window.document.project.units == "metric_kpa" and window.actions_by_key["redo"].isEnabled()
        window.do_history()
        assert window.history_dialog.isVisible() and window.history_dialog.steps.count() == 3
        window.history_dialog._go(window.history_dialog.steps.item(1))
        assert window.document.project.units == "metric_mpa"


# ------------------------------------------------------------ T20: the calculation and the status bar


def test_without_auto_compute_results_wait_for_compute():
    with analyses(WEDGE, PLANAR):
        with program() as app:
            app.set_auto_compute(False)
            window = app.new_project()
            assert CALLS == [] and window.calc_label.text() == "Results not computed"
            compute = window.actions_by_key["compute"]
            assert compute.isEnabled() and compute.shortcut().toString() == "F9"
            compute.trigger()
            assert CALLS == ["wedge", "planar"] and window.calc_label.text() == "Ready"
            assert not compute.isEnabled() and compute.statusTip() == "The results already belong to the model"
            window.apply_settings({"analyses": {"wedge": True, "planar": False}})
            assert window.calc_label.text() == "Results not computed"
            assert window.notes_label.text() == "Planar: analysis disabled in the project settings"
            window.actions_by_key["auto_compute"].trigger()  # on again: what was out of date is computed
            assert app.auto_compute and window.calc_label.text() == "Ready" and CALLS[-1] == "wedge"


def test_a_failing_analysis_is_said_on_the_status_bar():
    with analyses(WEDGE, BROKEN):
        with program() as app:
            window = app.new_project()
            assert window.notes_label.text() == "Broken: the calculation failed: the block is empty"
            assert window.calc_label.text() == "Ready"


def test_a_long_analysis_runs_in_the_background_and_cancel_leaves_the_old_result():
    with analyses(LONG, WEDGE):
        with program() as app:
            window = app.new_project()
            assert window.document.state_of("long").value == "current"
            window._tasks_threaded = True  # the background thread, even off screen (ogr_ui.background)
            stops = []

            def cancel():  # what the Cancel button of the progress dialog does
                worker = getattr(window, "task_worker", None)
                if worker is not None and not stops:
                    stops.append(1)
                    worker.stop.set()

            ON_STEP.append(cancel)
            window.apply_settings({"analyses": {"long": True, "wedge": False}})
            assert stops == [1]
            assert "cancelled" in window.statusBar().currentMessage()
            assert window.document.state_of("long").value == "stale"
            assert window.calc_label.text() == "Results not computed"


# ------------------------------------------------------------ T23: no order depends on the focus


def test_shortcuts_answer_with_the_focus_anywhere_and_after_a_dialog():
    with program() as app:
        window = app.new_project()
        window.activateWindow()
        assert QTest.qWaitForWindowActive(window)
        # a widget of the window that is not a text field (a text field keeps Ctrl+Z for its own text)
        editor = QPushButton("child", window)
        window.setCentralWidget(editor)
        editor.setFocus()
        qapp().processEvents()
        window.apply_settings({"units": "metric_mpa"})
        window.do_project_settings()
        window.settings_dialog.reject()
        qapp().processEvents()
        # the system gives the activation back to the window when a dialog closes; the off-screen
        # platform has no window manager to do it
        window.activateWindow()
        assert QTest.qWaitForWindowActive(window)
        editor.setFocus()
        QTest.keyClick(editor, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        qapp().processEvents()
        assert window.document.project.units == "metric_kpa", "Ctrl+Z did not reach the window"
        QTest.keyClick(editor, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier)
        assert window.document.project.units == "metric_mpa", "Ctrl+Y did not reach the window"
        for spec_key in ("new", "save", "compute", "undo", "redo", "close", "exit"):
            action = window.actions_by_key[spec_key]
            assert action.shortcutContext() == Qt.ShortcutContext.WindowShortcut and action in window.actions()


def test_the_window_saves_what_the_api_saves():
    with program() as app, folder() as where:
        window = app.new_project()
        path = where / "w.ogrsb"
        with answers(save_path=lambda w, name: str(path)):
            window.do_save()
        document = json.loads(path.read_text(encoding="utf-8"))
        assert document["format"] == "ogrsb" and document["units"] == "metric_kpa"
