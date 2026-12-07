# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-1: the test runner is OGR-CoreBlock's, through a thin wrapper.

The wrapper is run in a process of its own on a folder with one passing test,
so the suite does not run itself."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WRAPPER = Path(__file__).resolve().parent / "_runner.py"


def _core_tree() -> Path | None:
    """The OGR-CoreBlock tree this process uses, if it is a tree (``--dev-core``)."""

    import ogr_coreblock

    tree = Path(ogr_coreblock.__file__).resolve().parent.parent
    return tree if (tree / "tests" / "_runner.py").is_file() else None


def _run(args: list[str], pythonpath: str | None) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    if pythonpath is not None:
        env["PYTHONPATH"] = pythonpath
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run([sys.executable, str(WRAPPER), *args], capture_output=True, text=True,
                          encoding="utf-8", env=env, timeout=120)


def _one_test_folder() -> Path:
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-runner-"))
    (folder / "test_one.py").write_text("def test_passes():\n    assert True\n", encoding="utf-8")
    return folder


def test_without_a_runner_it_fails_and_says_how_to_go_on():
    # Without PYTHONPATH the program sees only the installed core: none until v0.1.0 (installed with
    # --no-deps), or one without ogr_coreblock.testing. The wrapper must not pass in silence.
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    has_it = subprocess.run([sys.executable, "-c", "import ogr_coreblock.testing.runner"],
                            capture_output=True, env=env, timeout=60).returncode == 0
    if has_it:
        import unittest

        raise unittest.SkipTest("the installed core already has ogr_coreblock.testing (task T30)")
    folder = _one_test_folder()
    try:
        done = _run(["--tests", str(folder)], pythonpath=None)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "--dev-core" in done.stderr


def test_with_dev_core_it_runs_and_says_so_before_and_after_the_totals():
    tree = _core_tree()
    if tree is None:
        import unittest

        raise unittest.SkipTest("not run against an OGR-CoreBlock tree (--dev-core)")
    folder = _one_test_folder()
    try:
        done = _run(["--dev-core", "--serial", "--tests", str(folder)], pythonpath=str(tree))
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    assert done.returncode == 0, done.stdout + done.stderr
    lines = done.stdout.splitlines()
    notes = [i for i, line in enumerate(lines) if line.startswith("--dev-core:")]
    totals = [i for i, line in enumerate(lines) if "Passed: 1" in line]
    assert len(notes) == 2 and totals, done.stdout
    assert notes[0] < totals[0] < notes[1], done.stdout
    assert "no evidence" in lines[notes[0]]
