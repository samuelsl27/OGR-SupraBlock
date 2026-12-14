# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017, RF-6 and «Validación numérica» (a), decision 9: one path of calculation. The default project and tutorial 1
give the same numbers, bit for bit, through the API, the window, the MCP server (the SDK's client in memory) and the
file of the batch."""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path

from _batch import read_sections, save, tutorial_1
from _gui import folder, program
from ogr_coreblock.automation.bridge import Router

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.program import PROGRAM
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.project.model import default_project

FAILURES = ("wedge", "planar", "toppling")


def _table(workspace, pid, analysis) -> list[list]:
    return [row["cells"] for row in call(workspace, "results_table", project_id=pid, analysis=analysis,
                                         columns="all", filtered=False)["rows"]]


def _by_api(path: Path) -> dict:
    workspace = Workspace(auto_compute=True)
    pid = call(workspace, "project_open", path=str(path))["project_id"]
    return {a: _table(workspace, pid, a) for a in FAILURES}


def _by_window(path: Path) -> dict:
    with program() as app:
        [window] = app.open_paths([str(path)])
        assert window.document.out_of_date() == ()  # the window computed it, as after a change of its own
        return {a: _table(app.workspace, window.project_id, a) for a in FAILURES}


def _by_mcp(path: Path) -> dict:
    from mcp import Client

    from ogr_suprablock.mcp_server.server import build_server

    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    server = build_server(Router(PROGRAM, Workspace(auto_compute=True), window=False), workdir=path.parent)
    root.handlers[:], root.level = handlers, level

    async def main():
        async with Client(server) as client:
            await client.call_tool("project_open", {"path": path.name})
            out = {}
            for analysis in FAILURES:
                found = await client.call_tool("results_table", {"analysis": analysis, "columns": "all",
                                                                 "filtered": False})
                out[analysis] = [row["cells"] for row in json.loads(found.content[0].text)["rows"]]
            return out

    return asyncio.run(main())


def _by_batch(path: Path, where: Path) -> dict:
    result = call(Workspace(), "batch_run", paths=[str(path)], output_folder=str(where / "batch"), kind="csv")
    tables = read_sections(Path(result["projects"][0]["results"]))
    titles = {"wedge": "Wedge Results", "planar": "Planar Results", "toppling": "Toppling Results"}
    return {a: tables[titles[a]][1] for a in FAILURES}


def _same(a, b) -> bool:
    """Two cells equal: numbers bit for bit (JSON and CSV write every digit), texts as they are, «inf» of the MCP
    server and «N/A» of the batch for the values a row does not have."""

    if b == "N/A":  # the batch: a value the row lacks, or a basal column of a wedge without one (0 in the table)
        return a is None or a == 0.0
    if isinstance(a, float) or isinstance(b, float):
        if isinstance(b, str) and b in ("inf", "∞ (stable)"):
            return a == float("inf")
        if a is None:
            return b in (None, "N/A")
        return float(a) == float(b)
    if a is None:
        return b in (None, "N/A")
    if isinstance(a, int) and isinstance(b, str):
        return str(a) == b
    return a == b


def test_rf6_the_api_the_window_the_mcp_server_and_the_batch_give_the_same_numbers():
    with folder() as where:
        for name, project in (("default", default_project("metric_kpa")), ("tutorial 1", tutorial_1())):
            path = save(project, where / f"{name}.ogrsb")
            api = _by_api(path)
            for other, found in (("window", _by_window(path)), ("mcp", _by_mcp(path)),
                                 ("batch", _by_batch(path, where))):
                for analysis in FAILURES:
                    assert len(found[analysis]) == len(api[analysis]), (name, other, analysis)
                    for mine, theirs in zip(api[analysis], found[analysis]):
                        assert all(_same(a, b) for a, b in zip(mine, theirs)), (name, other, analysis, mine, theirs)
