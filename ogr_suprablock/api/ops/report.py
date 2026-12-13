# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The report without a window (spec 016, RF-4, RF-8 to RF-10, RF-15, RF-17, RF-18; plan, «API»).

- :func:`report_options_get`: the ``report`` section as the file writes it;
- :func:`report_options_set`: change it, one step of the history «Report options»;
- :func:`report_html`: the report as HTML (``api.report.builder.build``), with the sections in it and those that hide
  themselves;
- :func:`report_save`: the report written to an HTML file; a file that cannot be written says why (RF-15).

The PDF needs the window (Qt lays the pages out): ``gui.report.pages``. Texts English unless the caller gives
``translate``. Spec 017 exposes these by MCP.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Mapping, Sequence

from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import say

#: the name of the step (a text of the interface)
STEP = "Report options"


def report_options_get(workspace: Workspace, project_id: str) -> dict:
    """RF-18: the options of the report as the file writes them."""

    from ogr_suprablock.core.report.section import REPORT

    return REPORT.write(workspace.get(project_id).project.section("report"))


def report_options_set(workspace: Workspace, project_id: str, **fields) -> dict:
    """RF-18: one step «Report options» with the fields given (``sections`` may give only some boxes; the others
    stay), read again whole and checked by their path."""

    from ogr_suprablock.core.report.section import REPORT

    document = workspace.get(project_id)
    project = document.project
    current = REPORT.write(project.section("report"))
    if isinstance(fields.get("sections"), Mapping):
        fields = {**fields, "sections": {**current["sections"], **fields["sections"]}}
    found = REPORT.read({**current, **fields}, "report")
    document.edit(STEP, project.with_section("report", found))
    return report_options_get(workspace, project_id)


def report_html(workspace: Workspace, project_id: str, translate: Callable[[str], str] | None = None,
                language: str = "en", figures: Sequence = (), cover_png: bytes | None = None,
                viewed: Mapping | None = None, pages: Mapping[str, int] | None = None,
                progress: Callable | None = None) -> dict:
    """RF-2 to RF-8, RF-10: the report as HTML. ``figures``: (caption, PNG bytes) pairs or ``Figure`` of the window;
    ``viewed``: the block in view of each failure; ``pages``: the page of each section for the table of contents."""

    from ogr_suprablock.api.report.builder import Figure, build

    found = [f if isinstance(f, Figure) else Figure(str(f[0]), bytes(f[1])) for f in figures]
    return build(workspace, project_id, translate, language, found, cover_png, viewed, pages, progress)


def write_text(path: str | Path, text: str) -> Path:
    """``text`` to ``path`` in UTF-8 (any path, ASCII or not); a file that cannot be written raises ``ApiError`` with
    the reason of the system (RF-15)."""

    target = Path(path)
    try:
        target.write_bytes(text.encode("utf-8"))
    except OSError as error:
        raise ApiError(say("report.not_written", name=target.name or str(target),
                           reason=error.strerror or str(error))) from None
    return target


def report_save(workspace: Workspace, project_id: str, path: str, translate: Callable[[str], str] | None = None,
                language: str = "en", figures: Sequence = (), cover_png: bytes | None = None,
                viewed: Mapping | None = None) -> dict:
    """RF-9, RF-15: the report written to ``path`` as a self-contained HTML file (its pictures inside)."""

    found = report_html(workspace, project_id, translate, language, figures, cover_png, viewed)
    written = write_text(path, found["html"])
    return {"path": str(written), "bytes": written.stat().st_size, "sections": [s["key"] for s in found["sections"]]}
