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
#: brings it (002: Slope, done; 003: Joints, done; 008: Loading, done; 009: Support, done; 010: Results, done; 011 adds
#: its chart to Results; 014 its charts).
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
    #: English words, keys of tr(), that the command search finds it by after its name, never shown (OGR-GUI's
    #: ``search_words``; review R01-19, RF-5): for an order whose name does not say all it does
    words: tuple[str, ...] = ()


#: what the force diagrams are (R02-11, RF-1b), also said by the display options
FORCE_DIAGRAMS_TIP = ("Draw on each bolt the tensile force available along it, by its failure mode, without its "
                      "orientation efficiency nor its shear capacity")

ACTIONS: tuple[ActionSpec, ...] = (
    ActionSpec("new", "New", "file", "Ctrl+N", "Create the default project in a new window"),
    ActionSpec("open", "Open…", "file", "Ctrl+O", "Open a project file"),
    ActionSpec("open_location", "Open File Location", "file", "",
               "Open the folder of the project's file in the file explorer"),
    ActionSpec("save", "Save", "file", "Ctrl+S", "Save the project", separator_before=True),
    ActionSpec("save_as", "Save As…", "file", "Ctrl+Shift+S", "Save the project in another file"),
    # spec 016: the project summary, the report and the other outputs (RF-1, RF-3, RF-12, RF-13)
    ActionSpec("project_summary", "Project Summary…", "file", "", "Title, analysis, author, company and comments of the "
               "project, for the report and the printed pages", separator_before=True),
    ActionSpec("report_generator", "Report Generator…", "file", "", "The report of the project: choose its sections, "
               "look at its pages and export it to PDF or HTML"),
    ActionSpec("export_geometry", "Export 3D Geometry…", "file", "", "The slope, the blocks, their joints, the water "
               "and the bolts to DXF or OBJ"),
    # review R02-25, RF-5
    ActionSpec("page_setup", "Page Setup…", "file", "", "The header and the footer of the printed views and charts"),
    ActionSpec("print_view", "Print…", "file", "Ctrl+P", "Print the view or the chart in view, with the project "
               "summary at its foot"),
    # spec 017: the batch calculation (RF-12)
    ActionSpec("batch_compute", "Batch Compute…", "file", "", "Compute several saved projects and write their results "
               "to Excel or CSV, without changing them", separator_before=True),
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
    ActionSpec("show_excluded_joints", "Joint Sets Not in the Analysis", "view", "",  # review R02-21, RF-2
               "Show or hide, in the joints panel, the joints of the sets that are not in the analysis",
               checkable=True),
    # review R02-25, RF-2: the theme of the preferences, in one click
    ActionSpec("dark_theme", "Dark Theme", "view", "", "Dark or light theme, in every window of the program",
               checkable=True, separator_before=True),
    # spec 010: the views (RF-4, RF-7, RF-22 to RF-24, RF-28, RF-29)
    ActionSpec("show_section_2d", "2D Section", "view", "", "Show or hide the 2D section beside the 3D view of the "
               "tab of an analysis", checkable=True, separator_before=True),
    ActionSpec("reset_block", "Reset Block Translation", "view", "", "Put the blocks of the active view back in their "
               "place"),
    ActionSpec("reset_all_blocks", "Reset All Block Translation", "view", "", "Put the blocks of every view back in "
               "their place"),
    # R01-09, RF-3: the whole slope or the block in the active 3D view (also in «View > 3D View»)
    ActionSpec("zoom_slope", "Zoom to Slope", "view", "", "Frame the whole slope, its blocks and its water in the "
               "active 3D view", separator_before=True),
    ActionSpec("zoom_block", "Zoom to Block", "view", "", "Frame the blocks in the active 3D view"),
    ActionSpec("water_contours", "Show Water Contours", "view", "", "Colour the faces of the block with the pressure "
               "of the water", checkable=True, separator_before=True),
    ActionSpec("contour_options", "Contour Options…", "view", "", "Range, intervals and colour table of the water "
               "contours"),
    ActionSpec("display_options", "Display Options…", "view", "", "Decimals, colours and what the 3D and 2D views "
               "draw", separator_before=True),
    ActionSpec("data_tips_none", "Data Tips: None", "view", "", "Say nothing of what is under the pointer",
               checkable=True),
    ActionSpec("data_tips_min", "Data Tips: Minimum", "view", "", "Name what is under the pointer", checkable=True),
    ActionSpec("data_tips_max", "Data Tips: Maximum", "view", "", "Give the data of what is under the pointer",
               checkable=True),
    ActionSpec("copy_view", "Copy to Clipboard", "view", "Ctrl+Shift+C", "Copy the active view as a picture",
               separator_before=True),
    ActionSpec("compute", "Compute", "analysis", "F9", "Compute the results that do not belong to the model"),
    ActionSpec("auto_compute", "Auto Compute", "analysis", "",
               "Compute again after every change of the model", checkable=True),
    # review R01-36, RF-3: the warnings the status bar can only count
    ActionSpec("calculation_warnings", "Calculation Warnings…", "analysis", "",
               "Every warning of the last calculation, in a list"),
    ActionSpec("project_settings", "Project Settings…", "analysis", "",
               "Units and analyses of the project", separator_before=True),
    # spec 011: the sensitivity analysis (RF-1)
    ActionSpec("sensitivity", "Sensitivity Analysis…", "analysis", "",
               "Vary data between two values and draw the factor of safety of the block in view", separator_before=True),
    # review R01-35: the critical tension crack of the planar block in view (RF-1, RF-5)
    ActionSpec("critical_crack", "Critical Tension Crack…", "analysis", "",
               "Find the distance of the tension crack from the crest that gives the lowest factor of safety of the "
               "planar block in view"),
    # spec 015: the scaling of the blocks (RF-7)
    ActionSpec("scale_block", "Scale Block…", "analysis", "",
               "Scale the blocks of the active view down to the trace length, persistence, volume or weight seen"),
    # spec 013: the persistence analysis and the bench design (RF-1, RF-8)
    ActionSpec("persistence_analysis", "Persistence Analysis…", "analysis", "",
               "Joints of finite length: the blocks that can form, or the size they can have"),
    ActionSpec("bench_design", "Bench Design…", "analysis", "",
               "Sweep the bench face angle: probability of failure, minimum bench width and backbreak cells"),
    # spec 015: the failure mode filter (RF-1)
    ActionSpec("mode_filter", "Failure Mode Filter…", "analysis", "",
               "Leave out the wedges and planar blocks of the failure modes not ticked: they count as invalid"),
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
    # spec 012: the variables of the joint properties in one table (RF-5)
    ActionSpec("joint_statistics", "Joint Statistics…", "joints", "",
               "The distributions of the parameters of every joint property, in one table"),
    # R01-19: «Import Joints…», not «Import…», and the words of the files it reads (RF-5)
    ActionSpec("joint_import", "Import Joints…", "joints", "",
               "Joint orientations from a file of a stereonet program or a CSV table", separator_before=True,
               words=("CSV", "stereonet")),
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
    # review R01-31, RF-4: the distributions of the parameters of the bolt properties, as «Joint Statistics…»
    ActionSpec("bolt_statistics", "Bolt Statistics…", "support", "",
               "The distributions of the capacities of every bolt property in use, in one table"),
    ActionSpec("bolt_patterns", "Bolt Patterns…", "support", "",
               "Patterns of bolts on the slope face or the upper face, and the optimization of their spacing",
               separator_before=True),
    ActionSpec("spot_bolts", "Spot Bolts…", "support", "", "Single bolts at a point of the slope face or the upper face"),
    # review R01-25, RF-8: a spot bolt where the slope is clicked in a 3D view
    ActionSpec("place_spot_bolt", "Place Spot Bolt", "support", "", "Click on the slope face or the upper face of a 3D "
               "view to put a spot bolt there, normal to the face; Esc cancels", checkable=True),
    ActionSpec("shotcrete", "Shotcrete…", "support", "", "Shotcrete on the slope face: thickness, shear strength and "
               "unit weight", separator_before=True),
    # spec 010: the results (RF-10, RF-12, RF-13, RF-16, RF-19, RF-21, RF-25)
    ActionSpec("show_min_fs", "Show Minimum FS Block", "results", "", "Show the block of least factor of safety among "
               "those the filter lets pass"),
    # spec 012: the block of the means and the summary of a probabilistic analysis (RF-16, RF-19)
    ActionSpec("show_mean_fs", "Show Mean FS Block", "results", "", "Show the block of the means of the data, the "
               "deterministic model of a probabilistic analysis"),
    ActionSpec("probabilistic_summary", "Probabilistic Summary…", "results", "", "Probability of failure, counts, "
               "statistics of the factor of safety and reliability index of each failure"),
    # spec 013: the tables of the bench design (RF-19)
    ActionSpec("bench_results", "Bench Design Results…", "results", "", "For each bench face angle, the probability "
               "of failure, the normalized frequency and the minimum bench width; for each backbreak cell, its "
               "probabilities"),
    ActionSpec("table_columns", "Table Columns…", "results", "", "Choose and order the columns of the table of each "
               "analysis", separator_before=True),
    ActionSpec("result_filters", "Result Filters…", "results", "", "Named filters of the results, with conditions on "
               "any column"),
    ActionSpec("clear_filter", "Clear Filter", "results", "", "Show every block again"),
    ActionSpec("export_table", "Export Table…", "results", "", "The rows of the table that pass the filter to CSV or "
               "Excel", separator_before=True),
    ActionSpec("export_all", "Export All Rows…", "results", "", "Every row of the table to CSV or Excel, whatever the "
               "filter"),
    # R02-24, RF-2
    ActionSpec("export_all_columns", "Export All Rows and Columns…", "results", "", "Every row and every column of the "
               "table to CSV or Excel, whatever the filter and the columns shown"),
    ActionSpec("toppling_details", "Toppling Block Details…", "results", "", "Every block of the toppling joint in "
               "view, from the toe"),
    # R02-12, RF-4: the table of the bolts of the block in view
    ActionSpec("export_block_bolts", "Export Block Bolts…", "results", "", "The bolts that act on the wedge or the "
               "planar block in view to CSV or Excel"),
    # R02-11: the force diagram of each bolt on the model
    ActionSpec("force_diagrams", "Show Force Diagrams", "results", "", FORCE_DIAGRAMS_TIP, checkable=True),
    ActionSpec("stereonet", "Stereonet", "results", "", "The stereonet of the slope, the joints and the failures in a "
               "tab", separator_before=True),
    ActionSpec("kinematic_limits", "Show Kinematic Limits", "results", "", "The lateral limits and the friction cones "
               "in the stereonet", checkable=True),
    # spec 014: the charts of the results (RF-1, RF-2)
    ActionSpec("histogram", "Histogram…", "results", "", "The histogram of a datum or a result of the blocks, with its "
               "statistics, the best fit and the highlight of data; double-click it to see the nearest block",
               separator_before=True),
    ActionSpec("scatter_plot", "Scatter Plot…", "results", "", "A datum or a result of the blocks against another, with "
               "the regression line; double-click it to see the nearest block"),
    ActionSpec("cumulative_plot", "Cumulative Plot…", "results", "", "The cumulative distribution of a datum or a "
               "result of the blocks of a probabilistic analysis; double-click it to see the nearest block"),
    ActionSpec("bench_chart", "Bench Design Chart…", "results", "", "The results of the bench design against the bench "
               "face angle or the backbreak cell"),
    ActionSpec("chart_options", "Chart Options", "results", "", "Show or hide the panel of the options of the charts",
               checkable=True),
    # spec 011: the chart of a sensitivity analysis (RF-14), any chart since spec 014 (RF-3)
    ActionSpec("change_chart_data", "Change Chart Data…", "results", "", "The data of the chart in view, to draw it "
               "again", separator_before=True),
    ActionSpec("copy_chart_data", "Copy Chart Data", "results", "", "The points of the chart in view to the clipboard, as "
               "a table"),
    ActionSpec("copy_chart_image", "Copy Chart Image", "results", "", "The chart in view to the clipboard, as a picture"),
    ActionSpec("export_chart_data", "Export Chart Data…", "results", "", "The points of the chart in view to CSV or "
               "Excel"),
    ActionSpec("zoom_chart", "Zoom All", "results", "", "The whole chart in view"),
    ActionSpec("close_chart", "Close Chart", "results", "", "Close the tab of the chart in view"),
    # spec 010: the layout of the tabs (RF-9)
    ActionSpec("tile_vertically", "Tile Vertically", "window", "", "The tabs side by side"),
    ActionSpec("tile_horizontally", "Tile Horizontally", "window", "", "The tabs one above the other"),
    ActionSpec("cascade", "Cascade", "window", "", "The tabs one over the other, shifted"),
    ActionSpec("reset_layout", "Reset Layout", "window", "", "Back to one tab at a time"),
    ActionSpec("save_layout", "Save Layout", "window", "", "Keep the layout of the tabs for later", separator_before=True),
    ActionSpec("load_layout", "Load Layout", "window", "", "Put back the layout kept"),
    ActionSpec("about", "About OGR SupraBlock", "help", "", "The versions of the program and of its "
               "parts, its author and its licence"),
)

ACTION_KEYS = tuple(spec.key for spec in ACTIONS)

#: the tool bar, in the order of RF-30 (Undo with its history as a drop-down)
TOOLBAR: tuple[str, ...] = ("new", "open", "save", "undo", "redo", "compute", "project_settings", "find_command")
#: the icon of each order of the tool bar: the key of the suite's catalogue (``ogr_ui.resources.icons``), so that the
#: same order looks the same in every program (review R01-15, RF-5)
ICONS: dict[str, str] = {"new": "new_project", "open": "open_project", "save": "save", "undo": "undo", "redo": "redo",
                         "compute": "compute", "project_settings": "project_settings", "find_command": "find_command"}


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
