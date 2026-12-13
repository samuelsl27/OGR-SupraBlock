# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The window's side of the channel with the MCP server (spec 017, RF-5, RF-8; decisions 14, 15; as OGR InfraBlock's
spec 015).

The channel (``api.bridge.BridgeServer``) receives the calls in a thread of its own; here each one goes to a queue and
a signal wakes the window's thread, which runs them one at a time, in the order they came, with the same ``call`` of
its actions — so an edit is a step of the window's history, which Ctrl+Z undoes (RF-5, B9), and what the user does in
the window goes to the same thread: nothing is lost — and then shows what changed: a project made or opened in its
window, one closed with its window, a change in the window of its project (computed as after a change of the window's
own). The long calculations run with the window's dialog of progress, which has Cancel; a «cancel» from the server
stops the one running, as that Cancel does.
"""

from __future__ import annotations

import inspect
import queue
import threading

from ogr_ui.background import TaskCancelled, run_task
from ogr_ui.i18n import tr
from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import QApplication

import ogr_suprablock
from ogr_suprablock.api.bridge import BridgeServer
from ogr_suprablock.api.catalog import KINDS, LONG
from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.workspace import ApiError
from ogr_suprablock.core.messages import say


class _Request:
    def __init__(self, data: dict) -> None:
        self.data = data
        self.done = threading.Event()
        self.result = None
        self.error: BaseException | None = None


class AgentBridge(QObject):
    """The channel of the program ``app`` (``gui.app.SupraBlockApp``)."""

    _wake = Signal()

    def __init__(self, app) -> None:
        super().__init__()
        self.app = app
        self._queue: queue.Queue[_Request] = queue.Queue()
        self._busy = False
        self._wake.connect(self._drain, Qt.ConnectionType.QueuedConnection)
        self.server = BridgeServer(self._handle, version=ogr_suprablock.__version__)

    def start(self) -> None:
        self.server.start()

    def close(self) -> None:
        self.server.close()

    # -------------------------------------------------------- the channel's thread

    def _handle(self, data: dict):
        if "cancel" in data:
            # at once, not queued: it must stop the calculation that holds the queue (RF-10)
            for window in self.app.windows():
                if data["cancel"] in (None, window.project_id):
                    window.cancel_calculation()
            return {"cancelled": data["cancel"]}
        request = _Request(data)
        self._queue.put(request)
        self._wake.emit()
        request.done.wait()
        if request.error is not None:
            raise request.error
        return request.result

    # -------------------------------------------------------- the window's thread

    def _drain(self) -> None:
        """The requests waiting, one at a time (decision 15); one that comes while a calculation runs waits for it."""

        if self._busy:
            return
        self._busy = True
        try:
            while True:
                try:
                    request = self._queue.get_nowait()
                except queue.Empty:
                    return
                try:
                    request.result = self.dispatch(request.data["op"], dict(request.data.get("kwargs") or {}))
                except BaseException as error:  # noqa: BLE001  (every failure goes back to the server)
                    request.error = error
                finally:
                    request.done.set()
        finally:
            self._busy = False

    def _window(self, project_id):
        windows = self.app.windows()
        if project_id is None:
            active = QApplication.activeWindow()
            return active if active in windows else (windows[0] if windows else None)
        return next((w for w in windows if w.project_id == project_id), None)

    def dispatch(self, name: str, kwargs: dict):
        result = self._long(name, kwargs) if name in LONG else call(self.app.workspace, name, **kwargs)
        self._show(name, kwargs, result)
        return result

    def _long(self, name: str, kwargs: dict):
        """A long calculation with the window's dialog of progress and its Cancel (decision 15)."""

        window = self._window(kwargs.get("project_id"))
        takes = inspect.signature(OPERATIONS[name]).parameters
        if window is None or "progress" not in takes:
            return call(self.app.workspace, name, **kwargs)
        if "translate" in takes:
            kwargs.setdefault("translate", tr)  # the files the window writes are in its language (decision 26)

        def task(progress):
            worker = getattr(window, "task_worker", None)
            extra = {}
            if "cancelled" in takes and worker is not None:
                extra["cancelled"] = worker.stop.is_set
            return call(self.app.workspace, name, progress=progress, **kwargs, **extra)

        try:
            return run_task(window, task, tr("Computing"))
        except TaskCancelled:
            raise ApiError(say("compute.cancelled")) from None

    def _show(self, name: str, kwargs: dict, result) -> None:
        """What changed, in its window."""

        if name in ("project_new", "project_open") and isinstance(result, dict):
            project_id = result.get("project_id")
            window = self._window(project_id)
            if window is None and project_id in self.app.workspace.documents:
                window = self.app._show(project_id)
                window.changed()
            elif window is not None:
                self.app.activate(window)
            return
        if name == "project_close":
            window = self._window(kwargs.get("project_id"))
            if window is not None:
                window.closing_quietly = True
                window.close()
            return
        window = self._window(kwargs.get("project_id")) if "project_id" in kwargs else None
        if window is None:
            return
        kind = KINDS.get(name, "read")
        if kind in ("edit", "history"):
            window.changed()
        elif kind in ("compute", "project", "file") or name in LONG:
            window.refresh()
