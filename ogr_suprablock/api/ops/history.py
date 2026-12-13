# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Undo, redo and the named history (spec 001, RF-18, RF-35)."""

from __future__ import annotations

from ogr_suprablock.api.ops.project import project_summary, recompute
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import say


def history(workspace: Workspace, project_id: str) -> dict:
    """The names of the steps, oldest first, and where the project stands (0: before any)."""

    document = workspace.get(project_id)
    return {"steps": document.history.steps(), "index": document.history.index}


def undo(workspace: Workspace, project_id: str, compute: bool | None = None) -> dict:
    """Undo the last change of the model (the step ``project_summary`` names as ``undo``); what was computed for that
    model comes back with it."""

    document = workspace.get(project_id)
    if not document.history.can_undo():
        raise ApiError(say("api.nothing_to_undo"))
    document.history.undo()
    recompute(workspace, project_id, compute)
    return project_summary(workspace, project_id)


def redo(workspace: Workspace, project_id: str, compute: bool | None = None) -> dict:
    """Redo the change undone last (the step ``project_summary`` names as ``redo``)."""

    document = workspace.get(project_id)
    if not document.history.can_redo():
        raise ApiError(say("api.nothing_to_redo"))
    document.history.redo()
    recompute(workspace, project_id, compute)
    return project_summary(workspace, project_id)


def history_go_to(workspace: Workspace, project_id: str, index: int, compute: bool | None = None) -> dict:
    """Back or forward to the state after step ``index`` (0: as opened or created)."""

    document = workspace.get(project_id)
    try:
        document.history.go_to(index)
    except IndexError:
        raise ApiError(say("api.no_step", index=index)) from None
    recompute(workspace, project_id, compute)
    return project_summary(workspace, project_id)
