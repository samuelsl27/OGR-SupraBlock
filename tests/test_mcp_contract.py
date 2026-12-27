# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spec 019, RF-3 (E3 of OGR-CoreBlock's C-017): what an agent sees of the MCP server stays as it was.

``data/mcp_contract_017.json`` is the contract (tools: name, schema, description, annotations; resources) of the server
of spec 017 (``df074ab``), saved with ``automation.mcp.contract`` before the server moved to the core. Only the texts of
the four tools of the server itself may change: they lose the spec they cited and say the new rule of the paths."""

from __future__ import annotations

import json
import logging

from _shared import ROOT

SAVED = ROOT / "tests" / "data" / "mcp_contract_017.json"
#: the tools of the server itself, whose text the core writes
OWN_TOOLS = ("server_info", "job_get", "job_cancel", "job_list")
#: the arguments a later change added to a tool, by its name: the rest of the tool stays as it was (R01-04: the limit of
#: the angle of Barton-Bandis among the project settings; R02-15: the bolts of the toppling at their tensile capacity alone; R01-13: the full range of the
#: factor of safety)
ADDED = {"settings_set": ("barton_bandis_limit", "bolt_tension_only"), "chart_cumulative": ("full_range",),
         "chart_scatter": ("full_range",),
         "chart_bench": ("zero_cell",),  # R02-24
         "probabilistic_summary": ("uncapped",),  # R02-09
         # R02-13: the distributions of the pressures and of the seismic coefficients
         "pressure_loads_set": ("distributions",), "seismic_load_set": ("distributions",),
         "slope_geometry_set": ("crack_statistics",)}  # R02-25: the Fisher distribution of the crack
#: the tools a later change added (R01-35: the critical tension crack of a planar block; R02-12: the bolts of a block and
#: their export; R02-22: the example models); the rest stay as they were
NEW_TOOLS = ("critical_crack", "block_bolts", "block_bolts_export", "example_list", "example_open",
             "report_image_add", "report_image_delete")  # R02-25
#: the arguments whose schema a later change rewrote, and whether it rewrote the description of the tool, by its name
#: (R01-13: the cumulative plot is drawn at every value by default, its intervals, ``bins``, are optional; the scatter
#: and the cumulative plots say the range of the factor of safety they show at first; R01-25: the pressures and the point
#: loads may be normal to their face, which a new one is, and reading the loads and the support gives the directions of
#: the normals)
CHANGED = {"chart_cumulative": (("bins",), True), "chart_scatter": ((), True),
           "pressure_loads_set": (("slope_face", "upper_face"), True), "point_loads_set": (("loads",), True),
           "slope_geometry_set": (("upper_face",), True), "loads_get": ((), True), "support_get": ((), True),
           "project_new": ((), True),  # R01-25: a new project names its two joint properties
           "joints_import": ((), True),  # R01-19: the import says the files it reads
           # R01-31: the bolt properties say their statistics, and the examples give them and the spacing's
           "bolt_properties_set": ((), True), "joint_orientations_set": ((), True),
           # R01-27: the details of a block no longer end in an internal code
           "result_details": ((), True),
           # R01-41: the ratio of a sliding block is the block flexure toppling's only
           "force_application_set": (("sliding",), True),
           # R02-04: a change of units takes the automatic slope length with it; R03-03: what the basal joint gives
           "settings_set": (("wedge_shape",), True),
           # R02-10: the ponded water that enters the joints
           "slope_properties_set": ((), True),
           # R02-13: its distributions
           "seismic_load_set": ((), True),
           # R02-19: its example says what is random of a property and its shear strength
           "joint_properties_set": ((), True),
           # and the factor of a sample is only in its values
           "probabilistic_sample": ((), True),
           # R02-09: the statistics of the wedge and the planar failure take the cap of 100 by default
           "probabilistic_summary": ((), True),
           # R02-21: the exported table gives the set of each joint and its number in it
           "results_export": ((), True),
           # R02-25: the pictures, the colour and the font of the report; the chart in the workbook
           "report_options_get": ((), True), "report_options_set": (("fields",), True), "chart_export": ((), True),
           "sensitivity_export": ((), True),
           # R03-04: the summary gives the spacing of the bolt patterns applied in the calculation
           "batch_run": ((), True)}


def _without_added(name: str, tool: dict) -> dict:
    """``tool`` without the arguments :data:`ADDED` gives it, each of which must be there."""

    added = ADDED.get(name, ())
    if not added:
        return tool
    properties = dict(tool["inputSchema"]["properties"])
    for argument in added:
        assert argument in properties, (name, argument)
        del properties[argument]
    return {**tool, "inputSchema": {**tool["inputSchema"], "properties": properties}}


def _without_changed(name: str, tool: dict) -> dict:
    """``tool`` without what :data:`CHANGED` says a later change rewrote: the schema of those arguments (each of which
    must still be there) and, if so, the description."""

    arguments, description = CHANGED.get(name, ((), False))
    if not arguments and not description:
        return tool
    properties = dict(tool["inputSchema"]["properties"])
    for argument in arguments:
        assert argument in properties, (name, argument)
        properties[argument] = None
    out = {**tool, "inputSchema": {**tool["inputSchema"], "properties": properties}}
    if description:
        out.pop("description")
    return out


def _contract() -> dict:
    from ogr_coreblock.automation.mcp.contract import contract

    from ogr_suprablock.mcp_server.server import build_server

    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    try:
        return contract(build_server(window=False))
    finally:
        root.handlers[:], root.level = handlers, level  # rule 5


def test_rf3_the_tools_and_the_guide_are_those_of_spec_017_but_the_texts_of_the_server():
    saved = json.loads(SAVED.read_text(encoding="utf-8"))
    now = _contract()
    assert now["resources"] == saved["resources"]
    before = {tool["name"]: tool for tool in saved["tools"]}
    after = {tool["name"]: tool for tool in now["tools"]}
    assert all(name in after for name in NEW_TOOLS)
    assert all(after[name]["annotations"].get("openWorldHint") is False for name in NEW_TOOLS)
    after = {name: tool for name, tool in after.items() if name not in NEW_TOOLS}
    assert sorted(after) == sorted(before) and len(after) == 85
    for name, tool in after.items():
        tool = _without_changed(name, _without_added(name, tool))
        if name in OWN_TOOLS:
            assert {k: v for k, v in tool.items() if k != "description"} == \
                {k: v for k, v in before[name].items() if k != "description"}, name
        else:
            assert tool == _without_changed(name, before[name]), name
    assert all(tool["annotations"].get("openWorldHint") is False for tool in after.values())
    # RF-9 of spec 019: the server says the rule of the paths
    assert "files are written only inside it" in after["server_info"]["description"]
