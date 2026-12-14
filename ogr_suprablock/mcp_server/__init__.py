# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The MCP server of OGR SupraBlock: one tool per operation of the API (spec 017, RF-7 to RF-11).

A thin layer over ``ogr_suprablock.api``, published with the official MCP SDK (``mcp``, MIT) over stdio::

    pip install "ogr-suprablock[mcp]"
    ogr-suprablock-mcp --workdir C:\\path\\to\\projects

Importable without the SDK (nothing here imports ``mcp``), so the command can say how to install the extra instead of
failing. With the program's window open, the calls act on its projects (OGR-CoreBlock's channel, spec 019).
"""
