# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""OGR SupraBlock as OGR-CoreBlock's automation sees it (spec 019, RF-1, RF-2; OGR-CoreBlock C-017).

Its table of operations, its messages, its catalogue, the cancel of its calculations and its error: what the call by
name, the jobs, the channel with the window and the MCP server of the core take. No Qt, VTK nor SDK of MCP.
"""

from __future__ import annotations

from ogr_coreblock.automation.program import Program

from ogr_suprablock import __version__
from ogr_suprablock.api.catalog import CATALOG
from ogr_suprablock.api.ops import OPERATIONS
from ogr_suprablock.api.workspace import ApiError
from ogr_suprablock.core.messages import CATALOGUE
from ogr_suprablock.core.project.compute import CalculationCancelled

PROGRAM = Program(
    name="ogr-suprablock", title="OGR SupraBlock", version=__version__, operations=OPERATIONS, messages=CATALOGUE,
    catalog=CATALOG, cancelled=(CalculationCancelled,),
    # the exports take the window's translator through «translate» (spec 017, decision 26)
    translator_argument="translate", error=ApiError,
)
