# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017, RF-4, RF-7 to RF-11 (decisions 11 to 17): the MCP server, driven through the SDK's client in memory (the
protocol, the schemas and the validation crossed without a process), and its command. Spec 019: the server is
OGR-CoreBlock's; files are read from any folder and written only inside the working folder (RF-4, RF-9)."""

from __future__ import annotations

import ast
import asyncio
import inspect
import json
import logging
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from _shared import ROOT

from ogr_coreblock.automation.bridge import Router

from ogr_suprablock.api import catalog
from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.program import PROGRAM
from ogr_suprablock.api.workspace import Workspace

OWN_TOOLS = {"server_info", "job_get", "job_cancel", "job_list"}
OPEN_ENDED = {"mode_filter_set", "summary_set", "report_options_set"}


@contextmanager
def _folder():
    path = Path(tempfile.mkdtemp(prefix="ogr-suprablock-mcp-"))
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def _server(workdir=None, router=None):
    from ogr_suprablock.mcp_server.server import build_server

    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    server = build_server(router or Router(PROGRAM, Workspace(auto_compute=True), window=False), workdir=workdir)
    root.handlers[:], root.level = handlers, level  # building a server may configure the log (rule 5)
    return server


def _session(server, script):
    """Run ``script(client)`` (a coroutine function) on a client in memory of ``server``."""

    from mcp import Client

    async def main():
        async with Client(server) as client:
            return await script(client)

    return asyncio.run(main())


async def _call(client, name, arguments=None):
    result = await client.call_tool(name, arguments or {})
    text = result.content[0].text if result.content and hasattr(result.content[0], "text") else ""
    if result.is_error:
        # the SDK writes «Error executing tool <name>: » before the message of the tool
        return {"error": text.split(": ", 1)[1] if text.startswith("Error executing tool") else text}
    return json.loads(text)


def test_rf7_every_operation_has_its_tool_and_every_parameter_its_description_and_rf4_the_units():
    server = _server()

    async def script(client):
        return (await client.list_tools()).tools

    tools = {t.name: t for t in _session(server, script)}
    assert set(tools) == set(OPERATIONS) | OWN_TOOLS
    for name in OPERATIONS:
        tool = tools[name]
        assert "Values in internal units: kN, kPa, m, kN/m3, degrees." in tool.description, name
        assert "Example: " in tool.description, name
        properties = tool.input_schema.get("properties", {})
        expected = {p.name for p in list(inspect.signature(OPERATIONS[name]).parameters.values())[1:]
                    if p.name not in catalog.HIDDEN and p.kind is not inspect.Parameter.VAR_KEYWORD}
        if name in OPEN_ENDED:
            expected |= {"fields"}
        assert set(properties) == expected, (name, set(properties) ^ expected)
        for key, schema in properties.items():
            assert schema.get("description", "").strip() not in ("", f"«{key}»."), (name, key)
        assert "project_id" not in tool.input_schema.get("required", []), name
        assert bool(tool.annotations.read_only_hint) == (catalog.KINDS[name] == "read"), name
    assert tools["project_close"].annotations.destructive_hint
    for name in OWN_TOOLS:
        assert tools[name].description


def test_rf7_rf8_rf9_the_tools_work_say_where_they_act_keep_to_their_folder_and_say_their_errors():
    with _folder() as base:
        folder = base / "work"
        folder.mkdir()
        elsewhere = base / "elsewhere.ogrsb"  # a project of the user outside the working folder
        source = Workspace(auto_compute=False)
        call(source, "project_save", project_id=call(source, "project_new")["project_id"], path=str(elsewhere))
        (base / "joints.csv").write_bytes(catalog.FILES["joints.csv"].encode("utf-8"))
        before = elsewhere.read_bytes()
        server = _server(workdir=folder)

        async def script(client):
            info = await _call(client, "server_info")
            assert info["calls_go_to"] == "server" and info["window"] is None
            assert Path(info["workdir"]) == folder.resolve()
            assert info["tools"] == len(OPERATIONS) + len(OWN_TOOLS) and info["open_projects"] == []
            new = await _call(client, "project_new")
            await _call(client, "slope_geometry_set", {"face": {"dip": 60.0}})
            table = await _call(client, "results_table", {"analysis": "wedge"})
            assert table["rows"] and isinstance(table["min_fs"], float)
            refused = await _call(client, "joint_orientation_set", {"number": 1, "dip": 95.0})
            assert refused["error"].startswith("[field.between] joints.families[0].orientations[0].dip: ")
            assert refused["error"].endswith("; field: joints.families[0].orientations[0].dip; value: 95")
            # RF-9 of spec 017, RF-4 of spec 019: relative paths from its folder; a file is written only inside it
            saved = await _call(client, "project_save", {"path": "slope.ogrsb"})
            assert Path(saved["path"]).resolve() == (folder / "slope.ogrsb").resolve() and (folder / "slope.ogrsb").is_file()
            for arguments in ({"path": str(base / "out.ogrsb")}, {"path": "../out.ogrsb"}):
                outside = await _call(client, "project_save", arguments)
                assert outside["error"].startswith("[mcp.outside_workdir]"), outside
                assert "files are written only inside it" in outside["error"], outside
            outside = await _call(client, "batch_run", {"paths": ["slope.ogrsb"], "output_folder": str(base / "out")})
            assert outside["error"].startswith("[mcp.outside_workdir]")
            exported = await _call(client, "results_export", {"analysis": "wedge", "path": str(base / "wedge.csv")})
            assert exported["error"].startswith("[mcp.outside_workdir]")
            # … and read from any folder: a project, joints, the projects of a batch
            imported = await _call(client, "joints_import", {"path": str(base / "joints.csv")})
            assert "error" not in imported, imported
            batch = await _call(client, "batch_run", {"paths": [".", str(elsewhere)], "output_folder": "results",
                                                      "kind": "csv"})
            assert [p["state"] for p in batch["projects"]] == ["computed", "computed"]
            assert (folder / "results" / "slope results.csv").is_file()
            assert (folder / "results" / "elsewhere results.csv").is_file()
            opened = await _call(client, "project_open", {"path": str(elsewhere)})
            assert opened["project_id"] and Path(opened["path"]).resolve() == elsewhere.resolve(), opened
            # saving it where it came from is writing outside
            again = await _call(client, "project_save", {"project_id": opened["project_id"]})
            assert again["error"].startswith("[mcp.outside_workdir]"), again
            await _call(client, "project_close", {"project_id": opened["project_id"], "discard": True})
            assert sorted(p.name for p in base.iterdir()) == ["elsewhere.ogrsb", "joints.csv", "work"]
            assert elsewhere.read_bytes() == before  # read, never written
            await _call(client, "project_new")
            both = await _call(client, "results_table", {"analysis": "wedge"})
            assert both["error"].startswith("[api.project_needed]")
            converted = await _call(client, "units_convert", {"values": 1.0, "quantity": "length",
                                                              "units": "imperial_psf"})
            assert converted["unit"] == "ft"
            guide = await client.read_resource("ogr-suprablock://guide")
            assert "## Units" in guide.contents[0].text
            undo = await _call(client, "undo", {"project_id": new["project_id"]})
            assert undo["redo"] == "Import joints"  # the last step: the joints read from outside
            infinite = await _call(client, "project_summary", {"project_id": new["project_id"]})
            json.dumps(infinite)  # every answer is JSON (an infinite factor is «inf»)
            return True

        assert _session(server, script)


def test_rf10_a_long_calculation_is_a_job_with_its_state_progress_and_a_cancel_that_stops():
    server = _server(router=Router(PROGRAM, Workspace(auto_compute=False), window=False))
    server.state.jobs.wait_seconds = 0.0  # every long call answers its job at once

    async def script(client):
        pid = (await _call(client, "project_new"))["project_id"]
        started = await _call(client, "compute", {"project_id": pid, "everything": True})
        assert started["state"] == "running" and started["job_id"] == "j1"
        for _ in range(500):
            state = await _call(client, "job_get", {"job_id": "j1"})
            if state["state"] != "running":
                break
            time.sleep(0.02)
        assert state["state"] == "done" and state["result"]["results"]["wedge"]["state"] == "current"
        # a probabilistic analysis of many samples, cancelled: it stops and the results stay as they were
        await _call(client, "joint_properties_set", {"project_id": pid, "properties": [
            {**catalog._PROPERTY, "statistics": {"distributions": {"friction_angle": {
                "kind": "normal", "std": 3.0, "relative_minimum": 9.0, "relative_maximum": 9.0}},
                "correlate": False, "correlation": -0.5}}]})
        await _call(client, "settings_set", {"project_id": pid, "probabilistic": True, "samples": 100000})
        long = await _call(client, "compute", {"project_id": pid})
        cancelled = await _call(client, "job_cancel", {"job_id": long["job_id"]})
        assert cancelled["state"] == "cancelled", cancelled
        listed = await _call(client, "job_list")
        assert [j["state"] for j in listed["jobs"]] == ["done", "cancelled"]
        summary = await _call(client, "project_summary", {"project_id": pid})
        assert summary["results"]["wedge"]["state"] != "current"  # nothing kept of the cancelled one
        missing = await _call(client, "job_get", {"job_id": "j9"})
        assert missing["error"].startswith("[job.unknown]")
        return True

    previous = os.environ.get("OGR_SUPRABLOCK_WORKERS")
    os.environ["OGR_SUPRABLOCK_WORKERS"] = "1"  # in this process: the cancel is seen between samples (rule 5)
    try:
        assert _session(server, script)
    finally:
        if previous is None:
            del os.environ["OGR_SUPRABLOCK_WORKERS"]
        else:
            os.environ["OGR_SUPRABLOCK_WORKERS"] = previous


def test_decision11_the_command_says_its_version_and_refuses_a_folder_that_is_not_there():
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    done = subprocess.run([sys.executable, "-m", "ogr_suprablock.mcp_server", "--version"], capture_output=True,
                          text=True, timeout=60, env=env)
    assert done.returncode == 0 and done.stdout == "" and done.stderr.startswith("ogr-suprablock-mcp ")
    bad = subprocess.run([sys.executable, "-m", "ogr_suprablock.mcp_server", "--workdir", str(ROOT / "nowhere")],
                         capture_output=True, text=True, timeout=60, env=env)
    assert bad.returncode == 2 and "is not a folder" in bad.stderr and bad.stdout == ""
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'ogr-suprablock-mcp = "ogr_suprablock.mcp_server.cli:main"' in pyproject


def test_rf8_with_a_window_the_tools_act_on_it():
    from ogr_coreblock.automation.bridge import BridgeServer

    from ogr_suprablock import __version__

    window_projects = Workspace(auto_compute=False)
    channel = BridgeServer(PROGRAM, lambda request: call(window_projects, request["op"], **request["kwargs"]))
    channel.start()
    try:
        server = _server(router=Router(PROGRAM, Workspace()))  # it finds the window by itself

        async def script(client):
            info = await _call(client, "server_info")
            assert info["calls_go_to"] == "window" and info["window"]["version"] == __version__
            assert info["window"]["title"] == "OGR SupraBlock"
            new = await _call(client, "project_new")
            assert new["project_id"] in window_projects.documents
            return True

        assert _session(server, script)
    finally:
        channel.close()


#: RF-11: the modules of the standard library and the clients that make network calls
NETWORK = ("socket", "ssl", "http", "urllib", "ftplib", "smtplib", "requests", "httpx", "aiohttp", "websockets")


def test_rf11_the_server_and_the_channel_make_no_network_call():
    """Their code imports no network module, the channel is a pipe or a Unix socket, and a whole session of the server
    opens no connection that leaves the machine (asyncio's own pair of sockets on Windows is a loopback one: it is the
    event loop's, and it never leaves the machine)."""

    import ogr_coreblock.automation

    package = ROOT / "ogr_suprablock"
    automation = Path(ogr_coreblock.automation.__file__).parent  # spec 019: the channel and the jobs are the core's
    files = sorted((package / "mcp_server").glob("*.py")) + [package / "api" / name for name in
                                                             ("catalog.py", "program.py")] \
        + sorted(automation.rglob("*.py"))
    assert len(files) > 12
    for path in files:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            for name in names:
                assert name.split(".")[0] not in NETWORK, (path.name, name)
    from ogr_coreblock.automation.bridge import new_address

    assert new_address(PROGRAM)[1] in ("AF_PIPE", "AF_UNIX")
    opened = []
    connect, create = socket.socket.connect, socket.create_connection

    def outside(address) -> bool:
        return str(address[0]) not in ("127.0.0.1", "::1", "localhost")

    def watched_connect(self, address):
        if self.family in (socket.AF_INET, socket.AF_INET6) and outside(address):
            opened.append(address)
        return connect(self, address)

    def watched_create(address, *args, **kwargs):
        if outside(address):
            opened.append(address)
        return create(address, *args, **kwargs)

    socket.socket.connect, socket.create_connection = watched_connect, watched_create
    try:
        server = _server(router=Router(PROGRAM, Workspace()))

        async def script(client):
            await _call(client, "server_info")
            await _call(client, "project_new")
            await _call(client, "results_table", {"analysis": "planar"})
            return True

        assert _session(server, script)
    finally:
        socket.socket.connect, socket.create_connection = connect, create
    assert opened == []
