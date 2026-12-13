# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Long calculations as jobs with a state, a progress and a cancel (spec 017, RF-10; decision 16; as OGR InfraBlock's
spec 015).

A job runs a function in a thread of its own: ``function(cancelled, progress)``, where ``cancelled()`` becomes true
when the job is cancelled and ``progress(done, total)`` says how far it is. Its state is ``running``, then ``done``
(with its result), ``failed`` (with its error) or ``cancelled``. The MCP server answers a long call with its result
when it ends within a short wait, and with its job otherwise; ``get``, ``cancel`` and ``listing`` are its tools.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from ogr_suprablock.api.errors import error_info
from ogr_suprablock.api.workspace import ApiError
from ogr_suprablock.core.messages import ProjectError, say
from ogr_suprablock.core.project.compute import CalculationCancelled

#: decision 16: a long call answers its result when it ends within this wait, its job otherwise
WAIT_SECONDS = 2.0
RUNNING, DONE, FAILED, CANCELLED = "running", "done", "failed", "cancelled"


@dataclass
class Job:
    id: str
    operation: str
    state: str = RUNNING
    done: int | None = None
    total: int | None = None
    result: Any = None
    error: ProjectError | None = None
    started: float = field(default_factory=time.monotonic)
    finished: float | None = None
    stop: threading.Event = field(default_factory=threading.Event)
    ended: threading.Event = field(default_factory=threading.Event)
    #: what cancels it besides its flag (the window's Cancel, through the channel)
    on_cancel: Callable[[], None] | None = None

    def as_dict(self) -> dict:
        out: dict[str, Any] = {"job_id": self.id, "operation": self.operation, "state": self.state,
                               "progress": None if self.total is None else {"done": self.done, "total": self.total},
                               "seconds": round((self.finished or time.monotonic()) - self.started, 3)}
        if self.state in (DONE, CANCELLED) and self.result is not None:
            out["result"] = self.result
        elif self.state == FAILED and self.error is not None:
            out["error"] = error_info(self.error)
        return out


class Jobs:
    """The jobs of a server, by their id («j1», «j2»…)."""

    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._next = 1
        self._lock = threading.Lock()
        #: decision 16: how long a call waits for its job before it answers the job
        self.wait_seconds = WAIT_SECONDS

    def start(self, operation: str, function: Callable[[Callable[[], bool], Callable[[int, int], None]], Any],
              on_cancel: Callable[[], None] | None = None) -> Job:
        with self._lock:
            job = Job(f"j{self._next}", operation, on_cancel=on_cancel)
            self._next += 1
            self._jobs[job.id] = job

        def progress(done: int, total: int) -> None:
            job.done, job.total = int(done), int(total)

        def run() -> None:
            try:
                job.result = function(job.stop.is_set, progress)
                job.state = CANCELLED if job.stop.is_set() and _cancelled_result(job.result) else DONE
            except CalculationCancelled:
                job.state = CANCELLED
            except ProjectError as error:
                job.state, job.error = FAILED, error
            except Exception as error:  # noqa: BLE001  (RF-3: said with its type, never lost in a thread)
                job.state = FAILED
                job.error = ApiError(say("api.internal", operation=operation, kind=type(error).__name__,
                                         detail=str(error)))
            finally:
                job.finished = time.monotonic()
                job.ended.set()

        threading.Thread(target=run, name=f"ogr-suprablock-{job.id}", daemon=True).start()
        return job

    def wait(self, job: Job, seconds: float | None = None) -> bool:
        """Whether ``job`` ended within ``seconds`` (by default, the wait of the server)."""

        return job.ended.wait(self.wait_seconds if seconds is None else seconds)

    def get(self, job_id: str) -> Job:
        try:
            return self._jobs[job_id]
        except KeyError:
            raise ApiError(say("job.unknown", job_id=job_id)) from None

    def cancel(self, job_id: str) -> Job:
        """Ask ``job_id`` to stop; a job that ended stays as it ended."""

        job = self.get(job_id)
        if job.state == RUNNING:
            job.stop.set()
            if job.on_cancel is not None:
                job.on_cancel()
        return job

    def listing(self) -> list[Job]:
        return list(self._jobs.values())


def _cancelled_result(result: Any) -> bool:
    """A run that stopped and said so (a batch): its result is kept and its state is «cancelled»."""

    return isinstance(result, dict) and bool(result.get("cancelled"))
