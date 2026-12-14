# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""``ogr-suprablock-mcp``: the MCP server over stdio (spec 017, RF-7, RF-9; decision 11; spec 019).

OGR-CoreBlock's command line (``automation.mcp.cli``) with this program: ``--workdir``, ``--no-window``,
``--log-file`` and ``--version``. Nothing is written to the standard output: over stdio that stream is the protocol.
Without the SDK of MCP it says which extra to install and ends with 3; with a ``--workdir`` that is not a folder, 2.
"""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    from ogr_coreblock.automation.mcp.cli import main as run

    from ogr_suprablock.api.program import PROGRAM
    from ogr_suprablock.mcp_server.guide import DESCRIPTION

    return run(PROGRAM, DESCRIPTION, sys.argv[1:] if argv is None else argv,
               summary="rock slope stability: planar, wedge and toppling failure")
