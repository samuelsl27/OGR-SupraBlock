# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Named operations without a window (spec 001, RF-35): what the window does, the API does.

No Qt, no ``gui``, no ``mcp``: the MCP server and the batch runs of spec 017 expose these same
operations. Values come in and go out in internal units; ``api.units`` writes them in the project's
system of units (the frontier of OGR-CoreBlock 012).
"""
