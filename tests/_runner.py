# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Test runner of OGR SupraBlock (spec 001, RF-1): a thin wrapper, no copy.

The suite's runner is OGR-CoreBlock's (spec C-001): in parallel by default, in
series every 100 commits, timing tests at the end and on their own, windows
destroyed between tests, the user's settings never touched. This file only
points it at this repository's ``tests/`` folder.

Where the runner comes from (plan 001, «Runner provisional sin copia»):

1. ``ogr_coreblock.testing.runner``, when the pinned OGR-CoreBlock has it (the
   request of 2026-12-07 in the Block prompts folder);
2. until then, and only with ``--dev-core``, the ``tests/_runner.py`` of the
   OGR-CoreBlock tree that ``PYTHONPATH`` points at. Such a run is no evidence
   of a version (AGENTS.md), and says so before and after its totals.

    PYTHONPATH=../../CoreBlock/OGR-CoreBlock python tests/_runner.py --dev-core
    python tests/_runner.py --serial | --parallel | -j N     (passed through)
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent
DEV_CORE = "--dev-core"

#: how to go on when there is no runner to use
HOW = ("Until OGR-CoreBlock v0.1.0 is pinned, run against its tree:\n"
       "  PYTHONPATH=../../CoreBlock/OGR-CoreBlock python tests/_runner.py --dev-core\n"
       "(PowerShell: $env:PYTHONPATH='..\\..\\CoreBlock\\OGR-CoreBlock'; "
       ".venv\\Scripts\\python tests\\_runner.py --dev-core)")


def _packaged_runner():
    """``ogr_coreblock.testing.runner`` if the installed or given core has it, else None."""

    try:
        return importlib.import_module("ogr_coreblock.testing.runner")
    except ImportError:
        return None


def _tree_runner():
    """The ``tests/_runner.py`` of the OGR-CoreBlock tree on ``PYTHONPATH``, and the tree, or
    (None, reason)."""

    spec = importlib.util.find_spec("ogr_coreblock")
    if spec is None or spec.origin is None:
        return None, "ogr_coreblock cannot be imported: PYTHONPATH does not point at the OGR-CoreBlock tree"
    tree = Path(spec.origin).resolve().parent.parent
    runner = tree / "tests" / "_runner.py"
    if not runner.is_file():
        return None, f"ogr_coreblock comes from {tree}, which is not an OGR-CoreBlock tree (no tests/_runner.py)"
    sys.path.insert(0, str(runner.parent))
    loaded = importlib.util.spec_from_file_location("_coreblock_runner", runner)
    module = importlib.util.module_from_spec(loaded)
    loaded.loader.exec_module(module)
    return module, str(tree)


def _with_tests(argv: list[str]) -> list[str]:
    """The arguments for the core's runner, pointed at this repository's tests unless told
    otherwise (``--tests`` is passed through: the runner's own tests use a fake folder)."""

    if any(a == "--tests" or a.startswith("--tests=") for a in argv):
        return argv
    return [*argv, "--tests", str(TESTS)]


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    dev_core = DEV_CORE in argv
    argv = [a for a in argv if a != DEV_CORE]
    packaged = None if dev_core else _packaged_runner()
    if packaged is not None:
        return packaged.main(_with_tests(argv))
    if not dev_core:
        print("OGR SupraBlock's tests need the suite runner of OGR-CoreBlock, which the installed "
              "core does not have (ogr_coreblock.testing).\n" + HOW, file=sys.stderr)
        return 1
    packaged = _packaged_runner()
    module, where = (packaged, "the package ogr_coreblock.testing") if packaged else _tree_runner()
    if module is None:
        print(f"--dev-core: {where}.\n" + HOW, file=sys.stderr)
        return 1
    note = (f"--dev-core: against the OGR-CoreBlock tree ({where}); this run is no evidence of a "
            "version of the core (AGENTS.md)")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(note, flush=True)
    code = module.main(_with_tests(argv))
    print(note, flush=True)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
