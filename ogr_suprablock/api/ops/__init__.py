# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The operations of the API, one module per area (spec 001, RF-35).

Every operation takes the workspace first and named arguments, and returns a dict that a person or
an agent can read (English messages, internal units, the unit system named). :data:`OPERATIONS` is
their table: the window uses them (its inventory says which one each action uses) and the MCP server
of spec 017 exposes them.
"""

from __future__ import annotations

import inspect
from typing import Callable

from ogr_suprablock.api.ops.bench import bench_get, bench_set, bench_table
from ogr_suprablock.api.ops.charts import (
    chart_bench,
    chart_cumulative,
    chart_export,
    chart_histogram,
    chart_scatter,
    chart_table,
    chart_variables,
)
from ogr_suprablock.api.ops.compute import compute
from ogr_suprablock.api.ops.history import history, history_go_to, redo, undo
from ogr_suprablock.api.ops.joints import (
    joint_orientation_set,
    joint_orientations_set,
    joint_properties_set,
    joints_get,
    joints_import,
)
from ogr_suprablock.api.ops.loads import (
    force_application_set,
    loads_get,
    point_loads_set,
    pressure_loads_set,
    seismic_load_set,
)
from ogr_suprablock.api.ops.batch import batch_run
from ogr_suprablock.api.ops.project import (
    project_close,
    project_list,
    project_new,
    project_open,
    project_save,
    project_summary,
    project_validate,
)
from ogr_suprablock.api.ops.results import (
    block_view,
    display_options_set,
    filter_counts,
    quick_filter_apply,
    result_details,
    result_filter_apply,
    result_filter_export,
    result_filter_import,
    result_filters_set,
    results_export,
    results_table,
    table_columns_set,
    toppling_blocks,
    toppling_blocks_export,
    views_get,
)
from ogr_suprablock.api.ops.probabilistic import probabilistic_sample, probabilistic_summary, random_variables_get
from ogr_suprablock.api.ops.scale import mode_filter_get, mode_filter_set, scale_get, scale_set
from ogr_suprablock.api.ops.settings import settings_get, settings_set
from ogr_suprablock.api.ops.sensitivity import (
    sensitivity_export,
    sensitivity_run,
    sensitivity_table,
    sensitivity_variables,
)
from ogr_suprablock.api.ops.support import (
    bolt_patterns_set,
    bolt_properties_set,
    shotcrete_set,
    spot_bolts_set,
    support_get,
)
from ogr_suprablock.api.ops.slope import slope_geometry_set, slope_get, slope_properties_set
from ogr_suprablock.api.ops.summary import summary_get, summary_set
from ogr_suprablock.api.ops.report import report_html, report_options_get, report_options_set, report_save
from ogr_suprablock.api.ops.geometry import geometry_export
from ogr_suprablock.api.ops.units import units_convert
from ogr_suprablock.api.ops.water import phreatic_surface_delete, phreatic_surface_set, water_get, water_pressure
from ogr_suprablock.api.workspace import ApiError
from ogr_suprablock.core.messages import ProjectError, say
from ogr_suprablock.core.project.compute import CalculationCancelled

OPERATIONS: dict[str, Callable] = {
    "project_new": project_new,
    "project_open": project_open,
    "project_save": project_save,
    "project_close": project_close,
    "project_list": project_list,
    "project_validate": project_validate,
    "project_summary": project_summary,
    "settings_get": settings_get,
    "settings_set": settings_set,
    "slope_get": slope_get,
    "slope_geometry_set": slope_geometry_set,
    "slope_properties_set": slope_properties_set,
    "water_get": water_get,
    "phreatic_surface_set": phreatic_surface_set,
    "phreatic_surface_delete": phreatic_surface_delete,
    "water_pressure": water_pressure,
    "joints_get": joints_get,
    "joint_orientations_set": joint_orientations_set,
    "joint_properties_set": joint_properties_set,
    "joint_orientation_set": joint_orientation_set,
    "joints_import": joints_import,
    "loads_get": loads_get,
    "pressure_loads_set": pressure_loads_set,
    "seismic_load_set": seismic_load_set,
    "point_loads_set": point_loads_set,
    "force_application_set": force_application_set,
    "support_get": support_get,
    "bolt_properties_set": bolt_properties_set,
    "bolt_patterns_set": bolt_patterns_set,
    "spot_bolts_set": spot_bolts_set,
    "shotcrete_set": shotcrete_set,
    "compute": compute,
    # spec 010: the views and the results
    "results_table": results_table,
    "results_export": results_export,
    "result_details": result_details,
    "toppling_blocks": toppling_blocks,
    "toppling_blocks_export": toppling_blocks_export,
    "block_view": block_view,
    "views_get": views_get,
    "filter_counts": filter_counts,
    "table_columns_set": table_columns_set,
    "result_filters_set": result_filters_set,
    "result_filter_apply": result_filter_apply,
    "quick_filter_apply": quick_filter_apply,
    "result_filter_export": result_filter_export,
    "result_filter_import": result_filter_import,
    "display_options_set": display_options_set,
    # spec 011: the sensitivity analysis
    "sensitivity_variables": sensitivity_variables,
    "sensitivity_run": sensitivity_run,
    "sensitivity_table": sensitivity_table,
    "sensitivity_export": sensitivity_export,
    # spec 012: the probabilistic analysis
    "random_variables": random_variables_get,
    "probabilistic_summary": probabilistic_summary,
    "probabilistic_sample": probabilistic_sample,
    # spec 013: the persistence and the bench design
    "bench_get": bench_get,
    "bench_set": bench_set,
    "bench_table": bench_table,
    # spec 014: the charts
    "chart_variables": chart_variables,
    "chart_histogram": chart_histogram,
    "chart_scatter": chart_scatter,
    "chart_cumulative": chart_cumulative,
    "chart_bench": chart_bench,
    "chart_table": chart_table,
    "chart_export": chart_export,
    # spec 015: the mode filter and the scaling of the blocks
    "mode_filter_get": mode_filter_get,
    "mode_filter_set": mode_filter_set,
    "scale_get": scale_get,
    "scale_set": scale_set,
    # spec 016: the project summary
    "summary_get": summary_get,
    "summary_set": summary_set,
    # spec 016: the report and the 3D geometry
    "report_options_get": report_options_get,
    "report_options_set": report_options_set,
    "report_html": report_html,
    "report_save": report_save,
    "geometry_export": geometry_export,
    "history": history,
    "history_go_to": history_go_to,
    "undo": undo,
    "redo": redo,
    # spec 017: the units asked for
    "units_convert": units_convert,
    # spec 017: the batch calculation
    "batch_run": batch_run,
}


def _check_arguments(name: str, operation: Callable, arguments: dict) -> None:
    """Spec 017, RF-3 (decision 6): an argument the operation does not take, or one it needs and was not given, is said
    by its name before the operation runs."""

    every = list(inspect.signature(operation).parameters.values())[1:]
    variable = (inspect.Parameter.VAR_KEYWORD, inspect.Parameter.VAR_POSITIONAL)
    parameters = [p for p in every if p.kind not in variable]
    names = [p.name for p in parameters]
    open_ended = any(p.kind is inspect.Parameter.VAR_KEYWORD for p in every)  # «summary_set(**fields)»
    for argument in arguments:
        if argument not in names and not open_ended:
            raise ApiError(say("api.argument_unknown", operation=name, argument=argument,
                               arguments=", ".join(names) or "—"))
    for p in parameters:
        if p.default is inspect.Parameter.empty and p.name not in arguments:
            raise ApiError(say("api.argument_missing", operation=name, argument=p.name))


def call(workspace, name: str, **arguments):
    """Run the operation ``name``: what the window's actions, the MCP server and the batch go through.

    Spec 017, RF-3 (decision 6): never an unhandled exception. A wrong argument is said by its name; an error of the
    project (a value refused by its path, a file that cannot be read…) goes up as it is; anything else becomes
    ``api.internal`` with its type. A cancelled calculation goes up as it is: the caller asked for it."""

    try:
        operation = OPERATIONS[name]
    except KeyError:
        raise ApiError(say("api.unknown_operation", name=name)) from None
    _check_arguments(name, operation, arguments)
    try:
        return operation(workspace, **arguments)
    except (ProjectError, CalculationCancelled):
        raise
    except Exception as error:  # noqa: BLE001  (decision 6: said with its type, never unhandled)
        raise ApiError(say("api.internal", operation=name, kind=type(error).__name__, detail=str(error))) from error
