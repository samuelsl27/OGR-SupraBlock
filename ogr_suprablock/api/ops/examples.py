# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""List and open the example models installed with the program (R02-22, RF-3 to RF-5)."""

from __future__ import annotations

from dataclasses import asdict
from typing import Mapping

from ogr_suprablock.api import units as unit_systems
from ogr_suprablock.api.ops.project import project_summary, recompute
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core import examples
from ogr_suprablock.core.project.document import Document


def example_list(workspace: Workspace) -> dict:
    """The example models installed with the program, published cases of planar, wedge and toppling failure: the key
    example_open takes, the failure, the title, what the model is, how it was built, its published result, the
    program's and the source."""

    return {"examples": [asdict(e) for e in examples.examples()]}


def example_open(workspace: Workspace, key: str, compute: bool | None = None,
                 texts: Mapping[str, str] | None = None) -> dict:
    """Open an example model (example_list gives their keys) as a new project without a file: saving it asks for a path,
    and the installed file never changes. The same example may be opened several times. ``texts``: its texts and the
    names of its joints and bolts in the language of the caller, {English: text}; English without them."""

    project = examples.translated(examples.load(key, unit_systems.UNIT_KEYS), texts or {})
    project = unit_systems.fit_automatic_length(project)
    title = project.section("summary").title
    project_id = workspace.add(Document(project, name=title))
    recompute(workspace, project_id, compute)
    return {**project_summary(workspace, project_id), "example": key, "title": title}
