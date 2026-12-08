# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 003, non-functional requirement: 20 orientations in one set (190 pairs) are applied, computed
and redrawn in less than 400 ms (B2). In this spec what is redrawn is the window (its status bar and the
panel of the joints); the views measure theirs in spec 010.

A timing test (C-001, RF-29): the runner runs it at the end, on its own."""

from __future__ import annotations

import time

from _gui import program, qapp

TIMED = ("test_applying_20_orientations_takes_less_than_400_ms",)


def test_applying_20_orientations_takes_less_than_400_ms():
    with program() as app:
        window = app.new_project()
        window.do_joint_orientations()  # the first opening imports the editors: not part of a change
        dialog = window.joint_dialog
        editor = dialog.editor
        editor.table.append_rows(16)
        qapp().processEvents()
        times = []
        for limits in (21.0, 22.0, 23.0, 24.0, 25.0):
            editor.planar_limits.set_internal(limits)
            began = time.perf_counter()
            dialog.apply()
            qapp().processEvents()
            times.append(time.perf_counter() - began)
        dialog.reject()
        joints = window.document.project.section("joints")
        assert len(joints.families[0].orientations) == 20 and joints.families[0].planar_lateral_limits == 25.0
        assert window.joint_panel.table.rowCount() == 20
        assert len(window.document.history.steps()) == 5
        assert max(times) < 0.4, [f"{t * 1000:.0f} ms" for t in times]
