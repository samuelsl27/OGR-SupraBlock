# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The window's side of the channel with the MCP server (spec 017, RF-5, RF-8; decisions 14, 15; spec 019).

Spec 019: the channel and its queue are OGR-CoreBlock's (``ui.agent_bridge.AgentBridge``, C-017). The calls of the
agent run in the window's thread, one at a time and in their order, with the same ``call`` as the window's actions —
an edit is a step of the window's history, which Ctrl+Z undoes —; the long ones with the window's dialog of progress
and its Cancel. While the user computes, the agent's calls wait (RF-6); a cancel of the agent stops only what the
agent started (RF-5). Here is what the channel needs of this application (:class:`_Host`): its projects, its
windows, and how a project is shown, closed or redrawn after a call.
"""

from __future__ import annotations

from ogr_coreblock.ui.agent_bridge import AgentBridge

from ogr_suprablock.api.program import PROGRAM


class _Host:
    """``SupraBlockApp`` as the channel of OGR-CoreBlock takes it."""

    def __init__(self, app) -> None:
        self.app = app

    @property
    def workspace(self):
        return self.app.workspace

    def windows(self) -> list:
        return self.app.windows()

    def show_project(self, project_id) -> None:
        """A project made or opened by the agent, in its window: a new one computed as after a change of its own."""

        window = next((w for w in self.app.windows() if w.project_id == project_id), None)
        if window is not None:
            self.app.activate(window)
        elif project_id in self.app.workspace.documents:
            self.app._show(project_id).changed()

    def close_quietly(self, window) -> None:
        """The project the agent closed goes with its window, without asking to save it (the agent decided)."""

        window.closing_quietly = True
        window.close()

    def changed(self, window) -> None:
        window.changed()

    def refresh(self, window) -> None:
        window.refresh()


def agent_bridge(app, run_task=None) -> AgentBridge:
    """The channel of the windows of ``app`` (``gui.app.SupraBlockApp``); ``run_task`` replaces OGR-GUI's dialog of
    progress (the tests give one of their own)."""

    return AgentBridge(_Host(app), PROGRAM, run_task=run_task)
