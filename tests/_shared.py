# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The suite's checks that OGR-CoreBlock owns (spec 001, RF-2, RF-3).

The forbidden names of rule 9 and the licence header of rule 4 live in one place for the three
Block repositories: ``ogr_coreblock.testing`` (C-001, RF-41 to RF-44). Nothing is read from the
core's ``tests/`` folder (task T30).
"""

from __future__ import annotations

from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parent.parent


def rule9() -> ModuleType:
    """``ogr_coreblock.testing.rule9``: ``versioned_files(root)``, ``violations(root, files,
    metadata)`` and ``binary_metadata(path, data)``."""

    from ogr_coreblock.testing import rule9 as module

    return module
