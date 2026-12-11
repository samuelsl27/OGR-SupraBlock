# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Every action of the window, declared once (spec 001, RF-17, RF-29 to RF-31, RF-34; plan,
«Acciones declaradas en una tabla»).

The menus, the tool bar and the inventory of the API (``gui.inventory``) are built from this table,
so an action can never be forgotten outside a menu (rule 3); the command search (OGR-GUI's) reads
the menus, so it finds every action of the table. The texts are English keys of ``tr()``; the
shortcuts are the window's, so they answer wherever the focus is (B7).
"""

from __future__ import annotations

from dataclasses import dataclass

#: The menus in the order of the work flow (RF-31). A menu with no action yet is not shown: its spec
#: brings it (002: Slope, done; 003: Joints, done; 008: Loading, done; 009: Support, done; 010: Results).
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
    checkable: bool = False
    separator_before: bool = False
    #: the action is a common piece of OGR-GUI, which makes it (text, shortcut, what it does); the
    #: table says what it is, so that menus, tool bar and inventory treat it as any other
    common: bool = False


ACTIONS: tuple[ActionSpec, ...] = (
    ActionSpec("new", "New", "file", "Ctrl+N", "Create the default project in a new window"),
    ActionSpec("open", "Open…", "file", "Ctrl+O", "Open a project file"),
    ActionSpec("open_location", "Open File Location", "file", "",
               "Open the folder of the project's file in the file explorer"),
    ActionSpec("save", "Save", "file", "Ctrl+S", "Save the project", separator_before=True),
    ActionSpec("save_as", "Save As…", "file", "Ctrl+Shift+S", "Save the project in another file"),
    ActionSpec("close", "Close", "file", "Ctrl+W", "Close this project", separator_before=True),
    ActionSpec("preferences", "Preferences…", "file", "", "Language and theme of the program",
               separator_before=True),
    ActionSpec("exit", "Exit", "file", "Ctrl+Q", "Close every project and leave the program", separator_before=True),
    ActionSpec("undo", "Undo", "edit", "Ctrl+Z", "Undo the last change of the model"),
    ActionSpec("redo", "Redo", "edit", "Ctrl+Y", "Redo the change undone last"),
    ActionSpec("history", "History…", "edit", "", "Every change of the model, to go back to any of them"),
    # ogr_ui.command_search (RF-28): its text and Ctrl+K are OGR-GUI's, with their Spanish
    ActionSpec("find_command", "Find Command...", "view", "Ctrl+K", "Find a menu command by its name and run it.",
               common=True),
    ActionSpec("show_toolbar", "Toolbar", "view", "", "Show or hide the toolbar", checkable=True,
               separator_before=True),
    ActionSpec("show_status_bar", "Status Bar", "view", "", "Show or hide the status bar", checkable=True),
    # spec 003, RF-24: the orientations of the joints always at hand (B3)
    ActionSpec("show_joint_panel", "Joints Panel", "view", "", "Show or hide the panel of the joint orientations",
               checkable=True),
    ActionSpec("compute", "Compute", "analysis", "F9", "Compute the results that do not belong to the model"),
    ActionSpec("auto_compute", "Auto Compute", "analysis", "",
               "Compute again after every change of the model", checkable=True),
    ActionSpec("project_settings", "Project Settings…", "analysis", "",
               "Units and analyses of the project", separator_before=True),
    # spec 002: the slope (RF-13, RF-15)
    ActionSpec("slope_geometry", "Geometry…", "slope", "",
               "Slope face, upper face, overall base inclination and tension crack, with a figure"),
    ActionSpec("slope_properties", "Properties…", "slope", "", "Unit weight of the rock and water of the slope"),
    # spec 007: the phreatic surface (RF-18 to RF-21)
    ActionSpec("phreatic_add", "Add Phreatic Surface…", "slope", "",
               "Give the points of the phreatic surface, which the method «Water surface» uses", separator_before=True),
    ActionSpec("phreatic_edit", "Edit Phreatic Surface…", "slope", "",
               "The points of the phreatic surface in a table, with paste and import"),
    ActionSpec("phreatic_delete", "Delete Phreatic Surface", "slope", "", "Delete the phreatic surface (Undo brings it "
               "back)"),
    # spec 003: the joints (RF-23)
    ActionSpec("joint_orientations", "Orientations…", "joints", "",
               "Joint sets, their orientations and their settings for planar and toppling failure"),
    ActionSpec("joint_properties", "Properties…", "joints", "", "Strength of the joints: model, parameters and waviness"),
    ActionSpec("joint_import", "Import…", "joints", "",
               "Joint orientations from a file of a stereonet program or a CSV table", separator_before=True),
    # spec 008: the loads (RF-22)
    ActionSpec("pressure_loads", "Pressure…", "loading", "",
               "A pressure on the slope face and on the upper face, with its direction, active or passive"),
    ActionSpec("seismic_load", "Seismic…", "loading", "", "The pseudo-static seismic load and its direction"),
    ActionSpec("point_loads", "Point Loads…", "loading", "", "Point loads with their direction and where they act"),
    ActionSpec("force_application", "Point of Force Application…", "loading", "",
               "Toppling: the height at which a sliding block pushes the one below", separator_before=True),
    # spec 009: the support (RF-23)
    ActionSpec("bolt_properties", "Bolt Properties…", "support", "",
               "Types of bolt, their capacities, active or passive, efficiency and shear"),
    ActionSpec("bolt_patterns", "Bolt Patterns…", "support", "",
               "Patterns of bolts on the slope face or the upper face, and the optimization of their spacing",
               separator_before=True),
    ActionSpec("spot_bolts", "Spot Bolts…", "support", "", "Single bolts at a point of the slope face or the upper face"),
    ActionSpec("shotcrete", "Shotcrete…", "support", "", "Shotcrete on the slope face: thickness, shear strength and "
               "unit weight", separator_before=True),
    ActionSpec("about", "About OGR SupraBlock", "help", "", "The versions of the program and of its parts"),
)

ACTION_KEYS = tuple(spec.key for spec in ACTIONS)

#: the tool bar, in the order of RF-30 (Undo with its history as a drop-down)
TOOLBAR: tuple[str, ...] = ("new", "open", "save", "undo", "redo", "compute", "project_settings", "find_command")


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
