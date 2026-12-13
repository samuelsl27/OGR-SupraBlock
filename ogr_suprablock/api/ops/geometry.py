# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The export of the 3D geometry without a window (spec 016, RF-12, RF-15, RF-17).

:func:`geometry_export` writes the slope, the blocks (the one in view of each active failure, or every block of its
filtered table), their joints, the phreatic surface and the bolts to a DXF or OBJ file (by ``kind`` or the suffix of
``path``), in the length unit of the project. Spec 017 exposes it by MCP.
"""

from __future__ import annotations

from pathlib import Path
from typing import Mapping

from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import say

KINDS = ("dxf", "obj")
BLOCKS = ("viewed", "table")


def geometry_export(workspace: Workspace, project_id: str, path: str, kind: str | None = None,
                    blocks: str = "viewed", viewed: Mapping | None = None, separate: bool = False) -> dict:
    """RF-12: ``blocks`` «viewed» (the block in view of each failure, ``viewed`` or the critical one) or «table»
    (every block that passes the result filter applied); ``separate``: each failure with its own slope, beside the
    one before along the crest (decision 13), else every piece in its own coordinates. A file that cannot be written
    says why (RF-15)."""

    from ogr_suprablock.api.geometry_export import collect, dxf_text, obj_text
    from ogr_suprablock.api.ops.report import write_text
    from ogr_suprablock.core.project.compute import ANALYSES
    from ogr_suprablock.core.project.document import State
    from ogr_suprablock.core.views.columns import context, rows as rows_of

    kind = (kind or Path(path).suffix.lstrip(".") or "dxf").lower()
    if kind not in KINDS:
        raise ApiError(say("geometry.unknown_format", path="kind", found=kind))
    if blocks not in BLOCKS:
        raise ApiError(say("geometry.unknown_blocks", path="blocks", found=blocks))
    viewed = dict(viewed or {})
    document = workspace.get(project_id)
    project = document.project
    active = project.section("views").active_filter()
    ctx = context(project)
    results, chosen = {}, {}
    for analysis in ("wedge", "planar", "toppling"):
        if analysis not in ANALYSES or document.state_of(analysis) is not State.CURRENT:
            continue
        data = document.results[analysis].data
        found = list(rows_of(analysis, data))
        if not found:
            continue
        if blocks == "table":
            picked = [r for r in found if active is None or active.matches(analysis, r, ctx)]
        else:
            wanted = viewed.get(analysis) or data.get("critical")
            picked = [r for r in found if r.get("id") == wanted][:1]
        if picked:
            results[analysis], chosen[analysis] = data, picked
    if not chosen:
        raise ApiError(say("geometry.nothing"))
    pieces = collect(project, results, chosen, bool(separate))
    text = dxf_text(pieces, project.units) if kind == "dxf" else obj_text(pieces, project.units)
    written = write_text(path, text)
    return {"path": str(written), "kind": kind, "layers": [p.name for p in pieces],
            "blocks": {a: [r["id"] for r in rs] for a, rs in chosen.items()}}
