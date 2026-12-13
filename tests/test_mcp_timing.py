# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017, non-functional requirement (decision 31): the MCP server starts in less than 2 s — from a new process,
its modules imported and its tools and its guide made, ready to answer.

A timing test (C-001, RF-29): the runner runs it at the end, on its own."""

from __future__ import annotations

import os
import subprocess
import sys

from _shared import ROOT

TIMED = ("test_the_mcp_server_starts_in_less_than_2_s",)

PROBE = """
import time
began = time.perf_counter()
from ogr_suprablock.mcp_server.server import build_server
server = build_server(window=False)
assert len(server.registered_tools) > 80
print(f"{time.perf_counter() - began:.3f}")
"""


def test_the_mcp_server_starts_in_less_than_2_s():
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    times = []
    for _ in range(3):
        done = subprocess.run([sys.executable, "-c", PROBE], capture_output=True, text=True, timeout=120, env=env)
        assert done.returncode == 0, done.stderr
        times.append(float(done.stdout.strip().splitlines()[-1]))
    assert min(times) < 2.0, times
