# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-1: the test runner is OGR-CoreBlock's (``ogr_coreblock.testing.runner``), through
a thin wrapper that says what this repository is.

The wrapper is run in a process of its own on a folder with one passing test (the runner's hidden
``--tests``), so the suite does not run itself."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import ogr_coreblock

WRAPPER = Path(__file__).resolve().parent / "_runner.py"


def _run(args: list[str], *, dev_core_env: bool = False) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    if not dev_core_env:  # a run inside a --dev-core run inherits it (RF-38 of C-001): undo that here
        env.pop("OGR_COREBLOCK_DEV_CORE", None)
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run([sys.executable, str(WRAPPER), *args], capture_output=True, text=True,
                          encoding="utf-8", env=env, timeout=120)


def _one_test_folder() -> Path:
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-runner-"))
    (folder / "test_one.py").write_text("def test_passes():\n    assert True\n", encoding="utf-8")
    return folder


def _from_a_tree() -> bool:
    """Whether this process runs against a tree of the core whose version is not the pinned one,
    that is, inside a ``--dev-core`` run."""

    from ogr_coreblock.testing import runner

    pinned = runner.pinned_from_pyproject(WRAPPER.parent.parent / "pyproject.toml", "ogr-coreblock")
    return ogr_coreblock.__version__ != pinned


def test_with_dev_core_it_runs_and_says_so_before_and_after_the_totals():
    folder = _one_test_folder()
    try:
        done = _run(["--dev-core", "--serial", "--tests", str(folder)])
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    assert done.returncode == 0, done.stdout + done.stderr
    lines = done.stdout.splitlines()
    notes = [i for i, line in enumerate(lines) if line.startswith("DEV CORE")]
    totals = [i for i, line in enumerate(lines) if "Passed: 1" in line]
    assert len(notes) == 2 and totals, done.stdout
    assert notes[0] < totals[0] < notes[1], done.stdout
    assert "not evidence of a version" in lines[notes[0]]
    assert lines[0].startswith("tree: ") and any(line.startswith("shared: ogr_coreblock") for line in lines)


def test_without_dev_core_a_core_that_is_not_the_pinned_one_is_refused():
    # The version pinned in pyproject.toml is what this repository says it supports: a run against
    # any other must not pass as one of it (RF-37 of C-001; AGENTS.md, rule 10).
    if not _from_a_tree():
        import unittest

        raise unittest.SkipTest("the core in use is the pinned one (task T32 done)")
    folder = _one_test_folder()
    try:
        done = _run(["--serial", "--tests", str(folder)])
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    assert done.returncode == 2, done.stdout + done.stderr
    assert "Not run" in done.stdout and "Passed" not in done.stdout, done.stdout
    assert "--dev-core" in done.stdout


def test_the_wrapper_only_says_what_this_repository_is():
    import importlib.util

    loaded = importlib.util.spec_from_file_location("_suprablock_runner", WRAPPER)
    module = importlib.util.module_from_spec(loaded)
    loaded.loader.exec_module(module)
    assert module.CONFIG["own"] == ("ogr_suprablock",) and module.CONFIG["shared"] == ("ogr_coreblock",)
    assert module.CONFIG["label"] == "ogr-suprablock"
    # the tag pyproject.toml pins, read from it (a range would give None: no pin, every run refused)
    pinned = module.CONFIG["pinned"]
    assert list(pinned) == ["ogr_coreblock"] and re.fullmatch(r"\d+\.\d+\.\d+", pinned["ogr_coreblock"] or ""), pinned
