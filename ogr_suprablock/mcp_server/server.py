# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The MCP tools: one per operation of the API, made from the operation (spec 017, RF-4, RF-7 to RF-11; spec 019).

Spec 019: the server is OGR-CoreBlock's (``automation.mcp.server``, C-017), made from this program
(``api.program.PROGRAM``: its operations, catalogue and messages) and what it says of itself
(``mcp_server.guide.DESCRIPTION``). Each tool takes the signature of its operation, a description (its docstring, the
line of units and its first example) and the hints of its kind; the calls go to the window of the program when it is
open, else to the server's own projects; files are read from any folder and written only inside the working folder;
the long calls are jobs. This module imports the SDK; the package does not.
"""

from __future__ import annotations

from pathlib import Path

from mcp.server.mcpserver import MCPServer
from ogr_coreblock.automation.bridge import Router
from ogr_coreblock.automation.mcp.server import build_server as _build_server

from ogr_suprablock.api.program import PROGRAM
from ogr_suprablock.mcp_server.guide import DESCRIPTION, UNITS_LINE

__all__ = ["UNITS_LINE", "build_server"]


def build_server(router: Router | None = None, workdir: str | Path | None = None, window: bool = True) -> MCPServer:
    """An ``MCPServer`` with a tool per operation of the API and those of the server, over ``router`` (by default:
    the window when it is open and ``window`` is true, else a workspace of its own that computes after each change).
    ``server.state`` holds its jobs, its working folder and the names of its tools (``registered``)."""

    return _build_server(PROGRAM, DESCRIPTION, router=router, workdir=workdir, window=window)
