# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""An open project: the model and its history, its file, and its results (spec 001, RF-11, RF-12,
RF-15, RF-18, RF-19, RF-27).

It lives outside any window: the API keeps documents, and the window shows one. Rebuilding a window
(a change of language, RF-33) loses nothing.
"""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Mapping

from ogr_suprablock.core.project.compute import ANALYSES, Result, active_analyses
from ogr_suprablock.core.project.fingerprint import document_fingerprint
from ogr_suprablock.core.project.history import History
from ogr_suprablock.core.project.model import Project


class State(str, Enum):
    """Where the result of a registered analysis stands for the model in use."""

    CURRENT = "current"
    STALE = "stale"  # computed for another model or other versions (RF-12, RF-20)
    FAILED = "failed"  # computed for this model, with an error (RF-21)
    MISSING = "missing"  # never computed
    DISABLED = "disabled"  # unticked in the project settings (RF-27)


class Document:
    def __init__(self, project: Project, path: Path | None = None,
                 results: Mapping[str, Result] | None = None, disk_digest: str | None = None,
                 name: str | None = None) -> None:
        self.history = History(project)
        self.path = Path(path) if path is not None else None
        #: what a project without a file is called: the title of the example it was opened from (R02-22, RF-3)
        self.name = name
        self.results: dict[str, Result] = dict(results or {})
        #: the SHA-256 of the file as it was read or written last (RF-11)
        self.disk_digest = disk_digest
        self._saved = document_fingerprint(project)

    # -------------------------------------------------------- the model and its history (RF-15, RF-18)

    @property
    def project(self) -> Project:
        return self.history.current

    @property
    def modified(self) -> bool:
        """Something saved differs from the file (or from the new project): undoing back to the
        saved state leaves it unmodified (decision 29). Results do not count."""

        return document_fingerprint(self.project) != self._saved

    def mark_saved(self, path: Path, disk_digest: str) -> None:
        self.path = Path(path)
        self.disk_digest = disk_digest
        self._saved = document_fingerprint(self.project)

    def edit(self, name: str, project: Project) -> bool:
        """One named step, unless ``project`` saves the same as the one in use (a dialog accepted
        with no change adds nothing to the history). True when a step was added."""

        if document_fingerprint(project) == document_fingerprint(self.project):
            return False
        self.history.push(name, project)
        return True

    # -------------------------------------------------------- the results (RF-12, RF-19, RF-21, RF-27)

    def state_of(self, key: str) -> State:
        if key not in active_analyses(self.project):
            return State.DISABLED
        result = self.results.get(key)
        if result is None:
            return State.MISSING
        if not result.is_current(self.project):
            return State.STALE
        return State.FAILED if result.error is not None else State.CURRENT

    def states(self) -> dict[str, State]:
        return {key: self.state_of(key) for key in ANALYSES}

    def out_of_date(self) -> tuple[str, ...]:
        """The active analyses whose result does not belong to the model in use."""

        return tuple(k for k, s in self.states().items() if s in (State.STALE, State.MISSING))

    def store(self, results: Mapping[str, Result]) -> None:
        self.results.update(results)
