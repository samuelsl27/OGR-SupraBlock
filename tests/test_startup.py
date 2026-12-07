# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, non-functional requirement: from the start to the window with the default project in
less than 3 s on the development PC.

A timing test (C-001, RF-29): the runner runs it at the end, on its own. It starts a new process off
screen that quits as soon as its first window is shown, and measures the whole process."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time

TIMED = ("test_the_program_shows_its_window_in_less_than_3_s",)


def test_the_program_shows_its_window_in_less_than_3_s():
    settings = tempfile.mkdtemp(prefix="ogr-suprablock-start-")
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", OGR_SUPRABLOCK_QUIT_AFTER_SHOW="1",
               OGR_SETTINGS_DIR=settings)
    try:
        began = time.perf_counter()
        done = subprocess.run([sys.executable, "-m", "ogr_suprablock"], capture_output=True, text=True, env=env,
                              timeout=60)
        seconds = time.perf_counter() - began
    finally:
        shutil.rmtree(settings, ignore_errors=True)
    assert done.returncode == 0, done.stderr
    assert "shown after" in done.stdout, done.stdout + done.stderr
    assert seconds < 3.0, f"{seconds:.2f} s"
