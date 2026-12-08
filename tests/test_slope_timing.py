# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 002, non-functional requirement: applying a change of the slope and redrawing what there is
takes less than 400 ms (B2). In this spec what is redrawn is the window (its status bar); the views
measure theirs in spec 010.

A timing test (C-001, RF-29): the runner runs it at the end, on its own."""

from __future__ import annotations

import time

from _gui import program, qapp

TIMED = ("test_applying_a_change_of_the_slope_takes_less_than_400_ms",)


def test_applying_a_change_of_the_slope_takes_less_than_400_ms():
    with program() as app:
        window = app.new_project()
        window.do_slope_geometry()  # the first opening imports the editors: not part of a change
        dialog = window.slope_dialog
        qapp().processEvents()
        times = []
        for height in (16.0, 17.0, 18.0, 19.0, 20.0):
            dialog.editor.boxes["face.height"].set_internal(height)
            began = time.perf_counter()
            dialog.apply()
            qapp().processEvents()
            times.append(time.perf_counter() - began)
        dialog.reject()
        assert window.document.project.section("slope").face.height == 20.0
        assert len(window.document.history.steps()) == 5
        assert max(times) < 0.4, [f"{t * 1000:.0f} ms" for t in times]
