# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-29, RF-31, RF-34: the table of actions."""

from __future__ import annotations

from _gui import qapp
from PySide6.QtGui import QAction

from ogr_suprablock.gui.actions import ACTION_KEYS, ACTIONS, MENUS, TOOLBAR, gate, menus_in_use


def test_every_action_has_a_known_menu_and_a_unique_key():
    known = {key for key, _ in MENUS}
    assert all(spec.menu in known for spec in ACTIONS)
    assert len(set(ACTION_KEYS)) == len(ACTION_KEYS)
    assert all(spec.text and spec.tip for spec in ACTIONS), "every action says what it does"


def test_the_toolbar_has_the_buttons_of_rf_30_in_their_order():
    assert TOOLBAR == ("new", "open", "save", "undo", "redo", "compute", "project_settings", "find_command")
    assert set(TOOLBAR) <= set(ACTION_KEYS)


def test_the_menus_follow_the_work_flow_and_none_is_empty():
    assert [title for _, title in MENUS] == ["File", "Edit", "View", "Analysis", "Slope", "Joints", "Loading",
                                             "Support", "Results", "Window", "Help"]
    shown = [key for key, _ in menus_in_use()]
    # «Slope» since spec 002, «Joints» since spec 003, «Loading» since spec 008, «Support» since spec 009, «Results»
    # since spec 010
    assert shown == ["file", "edit", "view", "analysis", "slope", "joints", "loading", "support", "results", "window",
                     "help"]
    order = [key for key, _ in MENUS]
    assert shown == sorted(shown, key=order.index)


def test_a_closed_gate_says_why_and_an_open_one_says_what_it_does():
    qapp()
    action = QAction("Save")
    action.setProperty("tip", "Save the project")
    gate(action, False, "The project has never been saved")
    assert not action.isEnabled() and action.statusTip() == "The project has never been saved"
    gate(action, True, "The project has never been saved")
    assert action.isEnabled() and action.statusTip() == "Save the project"
