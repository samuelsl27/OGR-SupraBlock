# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The open projects of the API (spec 001, RF-13, RF-35).

A workspace keeps documents by an id («p1», «p2»…). The window keeps one workspace for all its
windows, so a file already open is found by its path (RF-13); the MCP server of spec 017 keeps its
own.
"""

from __future__ import annotations

import os
from pathlib import Path

from ogr_suprablock.core.messages import ProjectError, say
from ogr_suprablock.core.project.document import Document


class ApiError(ProjectError):
    """An operation that cannot be done, with its message."""


def _same_file(a: Path, b: Path) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


class Workspace:
    def __init__(self, auto_compute: bool = True) -> None:
        #: compute after every edit when an operation does not say otherwise (RF-19, RF-20)
        self.auto_compute = auto_compute
        self.documents: dict[str, Document] = {}
        self._next = 1

    def add(self, document: Document) -> str:
        project_id = f"p{self._next}"
        self._next += 1
        self.documents[project_id] = document
        return project_id

    def get(self, project_id: str) -> Document:
        try:
            return self.documents[project_id]
        except KeyError:
            raise ApiError(say("api.no_project", project_id=project_id)) from None

    def find(self, path: Path) -> str | None:
        """The id of the open project saved at ``path``, if there is one (RF-13)."""

        for project_id, document in self.documents.items():
            if document.path is not None and _same_file(document.path, Path(path)):
                return project_id
        return None

    def remove(self, project_id: str) -> None:
        self.get(project_id)
        del self.documents[project_id]
