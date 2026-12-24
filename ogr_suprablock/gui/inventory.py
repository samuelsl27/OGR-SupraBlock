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
    "page_setup": "report_options_set",  # review R02-25: its «view_page»
    "undo": "undo",
    "redo": "redo",
    "history": "history_go_to",
    "compute": "compute",
    # spec 017
    "batch_compute": "batch_run",
    "project_settings": "settings_set",
    "slope_geometry": "slope_geometry_set",
    "slope_properties": "slope_properties_set",
    "phreatic_add": "phreatic_surface_set",
    "phreatic_edit": "phreatic_surface_set",
    "phreatic_delete": "phreatic_surface_delete",
    "joint_orientations": "joint_orientations_set",
    "joint_properties": "joint_properties_set",
    "joint_statistics": "joint_properties_set",
    "bolt_statistics": "bolt_properties_set",  # review R01-31
    "show_mean_fs": "probabilistic_sample",
    "probabilistic_summary": "probabilistic_summary",
    # spec 013
    "persistence_analysis": "bench_set",
    "bench_design": "bench_set",
    "bench_results": "bench_table",
    # spec 015
    "scale_block": "scale_set",
    "mode_filter": "mode_filter_set",
    "joint_import": "joints_import",
    "pressure_loads": "pressure_loads_set",
    "seismic_load": "seismic_load_set",
    "point_loads": "point_loads_set",
    "force_application": "force_application_set",
    "bolt_properties": "bolt_properties_set",
    "bolt_patterns": "bolt_patterns_set",
    "spot_bolts": "spot_bolts_set",
    "place_spot_bolt": "spot_bolts_set",  # review R01-25, RF-8: the place clicked as its position
    "shotcrete": "shotcrete_set",
    # spec 010
    "water_contours": "display_options_set",
    "contour_options": "display_options_set",
    "display_options": "display_options_set",
    "data_tips_none": "display_options_set",
    "data_tips_min": "display_options_set",
    "data_tips_max": "display_options_set",
    "show_min_fs": "results_table",
    "table_columns": "table_columns_set",
    "result_filters": "result_filters_set",
    "clear_filter": "result_filter_apply",
    "export_table": "results_export",
    "export_all": "results_export",
    "export_all_columns": "results_export",  # R02-24
    "toppling_details": "toppling_blocks",
    "force_diagrams": "display_options_set",  # R02-11
    "export_block_bolts": "block_bolts_export",  # R02-12
    "kinematic_limits": "display_options_set",
    # spec 011
    "sensitivity": "sensitivity_run",
    "critical_crack": "critical_crack",  # review R01-35
    # spec 014 (the chart orders of spec 011 serve any chart)
    "histogram": "chart_histogram",
    "scatter_plot": "chart_scatter",
    "cumulative_plot": "chart_cumulative",
    "bench_chart": "chart_bench",
    "copy_chart_data": "chart_table",
    "export_chart_data": "chart_export",
    # spec 016
    "project_summary": "summary_set",
    "report_generator": "report_html",
    "export_geometry": "geometry_export",
}

UI_ONLY: dict[str, str] = {
    "find_command": "it finds and runs the other actions of the menus, each of them in this inventory",
    "open_location": "it opens the system's file explorer; nothing of the project changes",
    "preferences": "the language and the theme belong to the program, not to a project",
    "dark_theme": "the theme belongs to the program, not to a project",
    "show_toolbar": "it shows or hides a part of the window",
    "show_status_bar": "it shows or hides a part of the window",
    "show_joint_panel": "it shows or hides a part of the window; what the panel edits is joint_orientation_set",
    "show_excluded_joints": "it shows or hides rows of the joints panel; whether a set is in the analysis is "
                            "joint_orientations_set",
    "auto_compute": "a preference of the user; the API computes after each edit when its workspace says so, "
                    "or when asked (compute)",
    "about": "the versions of the program are what project_summary and the package give",
    "show_section_2d": "it shows or hides a part of the window; block_view gives the section",
    "reset_block": "it moves a block drawn in a view; nothing of the project changes",
    "reset_all_blocks": "it moves the blocks drawn in the views; nothing of the project changes",
    "zoom_slope": "it frames a view; nothing of the project changes",
    "zoom_block": "it frames a view; nothing of the project changes",
    "copy_view": "a picture of a view to the clipboard; block_view gives what it draws",
    "stereonet": "it opens a tab of the window; the joints and the results are in joints_get and results_table",
    "tile_vertically": "it arranges the tabs of the window",
    "tile_horizontally": "it arranges the tabs of the window",
    "cascade": "it arranges the tabs of the window",
    "reset_layout": "it arranges the tabs of the window",
    "save_layout": "the layout of the tabs is a preference of the user, not of a project",
    "load_layout": "the layout of the tabs is a preference of the user, not of a project",
    "copy_chart_image": "a picture of a chart to the clipboard; sensitivity_run and chart_* give what it draws",
    "change_chart_data": "it opens again the dialog of the chart in view; the chart is sensitivity_run or chart_*",
    "chart_options": "it shows or hides a part of the window; the options of a chart belong to the window",
    "zoom_chart": "it frames a chart of the window; nothing of the project changes",
    "close_chart": "it closes a tab of the window; nothing of the project changes",
    "print_view": "a picture of a view on paper; block_view and chart_* give what it draws, summary_get its foot",
    # review R01-36
    "calculation_warnings": "it lists what the status bar says of the results; project_summary gives each message "
                            "and the warnings of the wedges, of the planar blocks and of each toppling joint",
}
