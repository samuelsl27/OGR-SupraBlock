# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Every action of the window, declared once (spec 001, RF-17, RF-29 to RF-31, RF-34; plan,
«Acciones declaradas en una tabla»).

The menus, the tool bar, the inventory of the API (``gui.inventory``) and, when it arrives from
OGR-GUI, the command search are built from this table, so an action can never be forgotten outside
a menu (rule 3). The texts are English keys of ``tr()``; the shortcuts are the window's, so they
answer wherever the focus is (B7).
"""

from __future__ import annotations

from dataclasses import dataclass

#: The menus in the order of the work flow (RF-31). A menu with no action yet is not shown: its spec
#: brings it (002: Slope; 003: Joints; 008: Loading; 009: Support; 010: Results).
MENUS: tuple[tuple[str, str], ...] = (
    ("file", "File"),
    ("edit", "Edit"),
    ("view", "View"),
    ("analysis", "Analysis"),
    ("slope", "Slope"),
    ("joints", "Joints"),
    ("loading", "Loading"),
    ("support", "Support"),
    ("results", "Results"),
    ("window", "Window"),
    ("help", "Help"),
)
#: menus whose entries are made while the program runs (the open projects): never empty
DYNAMIC_MENUS = ("window",)


@dataclass(frozen=True)
class ActionSpec:
    key: str
    text: str  # English, a key of tr(); «…» when it opens a dialog
    menu: str
    shortcut: str = ""
    tip: str = ""  # what the status bar says while the pointer is on it
    toolbar: bool = False
    checkable: bool = False
    separator_before: bool = False


ACTIONS: tuple[ActionSpec, ...] = (
    ActionSpec("new", "New", "file", "Ctrl+N", "Create the default project in a new window", toolbar=True),
    ActionSpec("open", "Open…", "file", "Ctrl+O", "Open a project file", toolbar=True),
    ActionSpec("open_location", "Open File Location", "file", "",
               "Open the folder of the project's file in the file explorer"),
    ActionSpec("save", "Save", "file", "Ctrl+S", "Save the project", toolbar=True, separator_before=True),
    ActionSpec("save_as", "Save As…", "file", "Ctrl+Shift+S", "Save the project in another file"),
    ActionSpec("close", "Close", "file", "Ctrl+W", "Close this project", separator_before=True),
    ActionSpec("preferences", "Preferences…", "file", "", "Language and theme of the program",
               separator_before=True),
    ActionSpec("exit", "Exit", "file", "Ctrl+Q", "Close every project and leave the program", separator_before=True),
    ActionSpec("undo", "Undo", "edit", "Ctrl+Z", "Undo the last change of the model", toolbar=True),
    ActionSpec("redo", "Redo", "edit", "Ctrl+Y", "Redo the change undone last", toolbar=True),
    ActionSpec("history", "History…", "edit", "", "Every change of the model, to go back to any of them"),
    ActionSpec("show_toolbar", "Toolbar", "view", "", "Show or hide the toolbar", checkable=True),
    ActionSpec("show_status_bar", "Status Bar", "view", "", "Show or hide the status bar", checkable=True),
    ActionSpec("compute", "Compute", "analysis", "F9", "Compute the results that do not belong to the model",
               toolbar=True),
    ActionSpec("auto_compute", "Auto Compute", "analysis", "",
               "Compute again after every change of the model", checkable=True),
    ActionSpec("project_settings", "Project Settings…", "analysis", "",
               "Units and analyses of the project", toolbar=True, separator_before=True),
    ActionSpec("about", "About OGR SupraBlock", "help", "", "The versions of the program and of its parts"),
)

ACTION_KEYS = tuple(spec.key for spec in ACTIONS)


def menus_in_use() -> tuple[tuple[str, str], ...]:
    """The menus this build shows: those with an action, and the dynamic ones (RF-31)."""

    used = {spec.menu for spec in ACTIONS}
    return tuple((key, title) for key, title in MENUS if key in used or key in DYNAMIC_MENUS)


def gate(action, enabled: bool, reason: str) -> None:
    """Enable ``action``, or disable it saying why (B6, RF-29).

    Like ``ogr_ui.disabled_reasons.gate``, whose filter puts the reason on the status bar, but an
    enabled action keeps the tip of what it does (``tip`` property) instead of losing it."""

    action.setEnabled(bool(enabled))
    action.setStatusTip((action.property("tip") or "") if enabled else reason)
