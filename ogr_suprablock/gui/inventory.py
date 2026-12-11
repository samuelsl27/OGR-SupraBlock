# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the window does, the API does (spec 001, RF-35; as the inventory of OGR FEM2D).

Every action of the window is either an operation of the API (:data:`MAPPED`) or something only an
interface has, with the reason (:data:`UI_ONLY`). A test checks that the two cover the table of
actions and that every operation named exists; the MCP server of spec 017 exposes the same
operations.
"""

from __future__ import annotations

MAPPED: dict[str, str] = {
    "new": "project_new",
    "open": "project_open",
    "save": "project_save",
    "save_as": "project_save",
    "close": "project_close",
    "exit": "project_close",
    "undo": "undo",
    "redo": "redo",
    "history": "history_go_to",
    "compute": "compute",
    "project_settings": "settings_set",
    "slope_geometry": "slope_geometry_set",
    "slope_properties": "slope_properties_set",
    "phreatic_add": "phreatic_surface_set",
    "phreatic_edit": "phreatic_surface_set",
    "phreatic_delete": "phreatic_surface_delete",
    "joint_orientations": "joint_orientations_set",
    "joint_properties": "joint_properties_set",
    "joint_import": "joints_import",
    "pressure_loads": "pressure_loads_set",
    "seismic_load": "seismic_load_set",
    "point_loads": "point_loads_set",
    "force_application": "force_application_set",
    "bolt_properties": "bolt_properties_set",
    "bolt_patterns": "bolt_patterns_set",
    "spot_bolts": "spot_bolts_set",
    "shotcrete": "shotcrete_set",
}

UI_ONLY: dict[str, str] = {
    "find_command": "it finds and runs the other actions of the menus, each of them in this inventory",
    "open_location": "it opens the system's file explorer; nothing of the project changes",
    "preferences": "the language and the theme belong to the program, not to a project",
    "show_toolbar": "it shows or hides a part of the window",
    "show_status_bar": "it shows or hides a part of the window",
    "show_joint_panel": "it shows or hides a part of the window; what the panel edits is joint_orientation_set",
    "auto_compute": "a preference of the user; the API computes after each edit when its workspace says so, "
                    "or when asked (compute)",
    "about": "the versions of the program are what project_summary and the package give",
}
