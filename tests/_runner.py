# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Test runner of OGR SupraBlock (spec 001, RF-1): the runner of ``ogr_coreblock.testing``,
pointed at this repository. No copy and no pytest (AGENTS.md).

The runner is OGR-CoreBlock's (its spec C-001): in parallel by default, in series every 100
commits, timing tests at the end and on their own, windows destroyed between tests, modal dialogs
failing, the user's settings never touched. This file only says what this repository is.

    python tests/_runner.py              # serial or parallel, as due
    python tests/_runner.py --serial     # one process, one test after another
    python tests/_runner.py --parallel   # parallel even if a serial run is due
    python tests/_runner.py -j 8         # parallel with 8 processes
    python tests/_runner.py --dev-core   # against a tree of the core: no evidence of a version

A run is evidence only with the core of the tag ``pyproject.toml`` pins, installed. A change of
the core that has no tag yet is tried against its tree, and that run is no evidence:

    PYTHONPATH=../../CoreBlock/OGR-CoreBlock python tests/_runner.py --dev-core
"""

from __future__ import annotations

import sys
from pathlib import Path

_TESTS = Path(__file__).resolve().parent
_ROOT = _TESTS.parent
# This tree first, before any installed copy can answer for it: the suite measures the tree it is
# run from.
sys.path.insert(0, str(_ROOT))

try:
    from ogr_coreblock.testing import runner
except ImportError as missing:
    raise SystemExit(
        f"OGR SupraBlock's tests need the runner of OGR-CoreBlock (ogr_coreblock.testing): {missing}.\n"
        "Install the program with the core it pins:  python -m pip install -e \".[mcp]\"") from None

#: what this repository says of itself (C-001, RF-33): its packages, the core it pins, its records
CONFIG = {
    "own": ("ogr_suprablock",),
    "shared": ("ogr_coreblock",),
    "pinned": {"ogr_coreblock": runner.pinned_from_pyproject(_ROOT / "pyproject.toml", "ogr-coreblock")},
    "label": "ogr-suprablock",
}


def main(argv: list[str] | None = None) -> int:
    return runner.cli(_TESTS, argv, **CONFIG)


if __name__ == "__main__":
    sys.exit(main())
