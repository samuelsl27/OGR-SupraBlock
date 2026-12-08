# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-28, RF-29, RF-30, RF-34: the command search, OGR-GUI's (``ogr_ui.command_search``),
put in the window.

Driven as the user does, with the keyboard and without a screen (``ogr_ui.testing.commands``).
"""

from __future__ import annotations

from _gui import answers, folder, program, qapp
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QApplication, QPushButton
from PySide6.QtTest import QTest

from ogr_ui import command_search
from ogr_ui.i18n import set_language
from ogr_ui.testing import commands
from ogr_suprablock.gui.actions import ACTIONS, TOOLBAR


def _search_action(window):
    return window.actions_by_key["find_command"]


def test_it_is_in_view_on_the_toolbar_and_answers_ctrl_k():
    with program() as app:
        window = app.new_project()
        action = _search_action(window)
        assert action is command_search.install(window).action, "the window's action is the common piece's"
        assert action in window.menus["view"].actions() and action in window.toolbar.actions()
        assert window.toolbar.actions()[-1] is action, "last on the toolbar (RF-30)"
        assert action.shortcut() == QKeySequence("Ctrl+K")
        assert action.shortcutContext() == Qt.ShortcutContext.WindowShortcut and action in window.actions()
        spec = next(s for s in ACTIONS if s.key == "find_command")
        assert (spec.text, spec.shortcut) == (action.property(command_search.TR_KEY), "Ctrl+K"), \
            "the table says what the piece is"
        assert TOOLBAR[-1] == "find_command"


def test_no_other_action_takes_ctrl_k():
    # two actions with one shortcut: Qt runs neither (OGR-GUI's answer to the request)
    shortcuts = [s.shortcut for s in ACTIONS if s.shortcut]
    assert len(shortcuts) == len(set(shortcuts)), shortcuts


def test_it_finds_compute_in_spanish_and_in_english_and_a_disabled_one_says_why():
    with program() as app:
        window = app.new_project()
        assert "Compute" in commands.names(commands.find(window, "compute"))
        set_language("es")
        window = app.new_project()
        assert "Calcular" in commands.names(commands.find(window, "calculo"))
        assert "Calcular" in commands.names(commands.find(window, "compute")), "the English name finds it too"
        shown = commands.type_in(window, "calculo")
        entry = next(e for e in shown if e.name == "Calcular")
        # the new project is computed at once (spec 004 registers the wedge): Compute is disabled, and
        # says why (RF-29)
        assert not entry.enabled and entry.reason == "Los resultados ya corresponden al modelo"
        assert commands.choose(window, "Calcular") is False
        assert command_search.install(window).isVisible(), "a disabled command does not close the search"
        commands.escape(window)
        assert not command_search.install(window).isVisible() and window.isVisible()


def test_a_recent_file_is_found_and_an_enabled_command_runs():
    with program() as app, folder() as where:
        window = app.new_project()
        path = where / "talud norte.ogrsb"
        with answers(save_path=lambda w, name: str(path)):
            window.do_save_as()
        found = sorted((e.name, e.where) for e in commands.find(window, "norte"))
        # the recent file, and the open project in Window: two dynamic menus, both read
        assert found == [("talud norte.ogrsb", "File › Open Recent"), ("talud norte.ogrsb", "Window")], found
        assert window.toolbar.isVisible()
        commands.type_in(window, "toolbar")
        assert commands.choose(window, "Toolbar") is True
        qapp().processEvents()
        assert not window.toolbar.isVisible() and not window.actions_by_key["show_toolbar"].isChecked()


def test_escape_closes_only_the_search_and_gives_the_focus_back():
    with program() as app:
        window = app.new_project()
        window.activateWindow()
        assert QTest.qWaitForWindowActive(window)
        editor = QPushButton("child", window)
        window.setCentralWidget(editor)
        editor.setFocus()
        qapp().processEvents()
        commands.press_ctrl_k(editor)
        assert command_search.install(window).isVisible()
        commands.escape(window)
        qapp().processEvents()
        assert window.isVisible() and not command_search.install(window).isVisible()
        assert QApplication.focusWidget() is editor


def test_ctrl_k_answers_after_a_dialog_is_closed():
    with program() as app:
        window = app.new_project()
        window.activateWindow()
        assert QTest.qWaitForWindowActive(window)
        window.do_project_settings()
        window.settings_dialog.reject()
        # the system gives the activation back to the window when a dialog closes; the off-screen
        # platform has no window manager to do it (OGR-GUI's answer to the request)
        window.windowHandle().requestActivate()
        qapp().processEvents()
        commands.press_ctrl_k(QApplication.focusWidget() or window)
        assert command_search.install(window).isVisible()
        commands.escape(window)
