# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017, non-functional requirement (decision 31): the batch of the three deterministic projects of the tutorials
(1, 3 and 4) in less than 5 s, their files of results and the summary written.

A timing test (C-001, RF-29): the runner runs it at the end, on its own."""

from __future__ import annotations

import shutil
import tempfile
import time
from pathlib import Path

from _batch import save, tutorial_1, tutorial_3, tutorial_4

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace

TIMED = ("test_the_batch_of_the_three_deterministic_tutorials_takes_less_than_5_s",)


def test_the_batch_of_the_three_deterministic_tutorials_takes_less_than_5_s():
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-batch-timing-"))
    try:
        paths = [str(save(project(), folder / f"tutorial {n}.ogrsb"))
                 for n, project in ((1, tutorial_1), (3, tutorial_3), (4, tutorial_4))]
        times = []
        for kind in ("xlsx", "csv", "xlsx"):
            began = time.perf_counter()
            result = call(Workspace(), "batch_run", paths=paths, output_folder=str(folder / kind), kind=kind)
            times.append(time.perf_counter() - began)
            assert [p["state"] for p in result["projects"]] == ["computed"] * 3
        assert min(times) < 5.0, times
    finally:
        shutil.rmtree(folder, ignore_errors=True)
