# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The suite's checks that OGR-CoreBlock owns, found without copying them (spec 001, RF-2).

The forbidden names of rule 9 live in one place for the three Block repositories. The request of
2026-12-07 (Block prompts folder) asks OGR-CoreBlock to ship them as ``ogr_coreblock.testing``;
until the pinned core has it, a ``--dev-core`` run takes them from the ``tests/test_rule9.py`` of
the OGR-CoreBlock tree on ``PYTHONPATH`` (plan 001, «Runner provisional sin copia»; task T30 removes
this fallback).
"""

from __future__ import annotations

import importlib
import importlib.util
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parent.parent


def rule9() -> ModuleType:
    """A module with ``versioned_files(root)``, ``violations(root, files, metadata)`` and
    ``binary_metadata(path, data)``."""

    try:
        return importlib.import_module("ogr_coreblock.testing.rule9")
    except ImportError:
        pass
    spec = importlib.util.find_spec("ogr_coreblock")
    tree = Path(spec.origin).resolve().parent.parent if spec and spec.origin else None
    source = tree / "tests" / "test_rule9.py" if tree else None
    if source is None or not source.is_file():
        raise AssertionError("rule 9 needs ogr_coreblock.testing or, with --dev-core, the OGR-CoreBlock tree "
                             "on PYTHONPATH (AGENTS.md)")
    loaded = importlib.util.spec_from_file_location("_coreblock_rule9", source)
    module = importlib.util.module_from_spec(loaded)
    loaded.loader.exec_module(module)
    return module
