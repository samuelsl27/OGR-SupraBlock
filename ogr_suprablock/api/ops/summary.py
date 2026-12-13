# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The project summary without a window (spec 016, RF-1, RF-17; plan, «El API ya tiene `project_summary`»).

- :func:`summary_get`: the ``summary`` section as the file writes it (title, analysis, author, company, created,
  comments);
- :func:`summary_set`: change it, one step of the history «Project summary»; the date of creation is not changed here
  (``project_new`` gives it).

``project_summary`` of spec 001 is something else: the state of the project. Spec 017 exposes these by MCP.
"""

from __future__ import annotations

from ogr_suprablock.api.workspace import Workspace

#: the name of the step (a text of the interface)
STEP = "Project summary"


def summary_get(workspace: Workspace, project_id: str) -> dict:
    """RF-1: the project summary as the file writes it."""

    from ogr_suprablock.core.summary.section import SUMMARY

    return SUMMARY.write(workspace.get(project_id).project.section("summary"))


def summary_set(workspace: Workspace, project_id: str, **fields) -> dict:
    """RF-1: one step «Project summary» with the fields given (``title``, ``analysis``, ``author``, ``company``,
    ``comments``: five texts); the others stay. Read again whole and checked by their path."""

    from ogr_suprablock.core.summary.section import SUMMARY

    document = workspace.get(project_id)
    project = document.project
    current = SUMMARY.write(project.section("summary"))
    written = {**current, **{k: v for k, v in fields.items() if k != "created"}}
    found = SUMMARY.read(written, "summary")
    document.edit(STEP, project.with_section("summary", found))
    return summary_get(workspace, project_id)
