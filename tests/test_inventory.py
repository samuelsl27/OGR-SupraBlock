# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-35: every action of the window is an operation of the API or says why it is not."""

from __future__ import annotations

from contextlib import contextmanager

from _fakes import PLANAR, WEDGE, analyses
from _gui import program

from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.project.fingerprint import document_fingerprint
from ogr_suprablock.gui.actions import ACTION_KEYS
from ogr_suprablock.gui.inventory import MAPPED, UI_ONLY


def test_the_inventory_covers_every_action_once():
    assert set(MAPPED) | set(UI_ONLY) == set(ACTION_KEYS)
    assert not set(MAPPED) & set(UI_ONLY)
    assert set(MAPPED.values()) <= set(OPERATIONS)
    assert all(reason.strip() for reason in UI_ONLY.values())


@contextmanager
def _one_clock():
    """Every project made meanwhile created at the same second. ``summary.created`` is the second a new project is
    made (spec 016, RF-1), and the window starts about a second after the API makes its project: across the turn of a
    second the two projects differed only in it. The test is about the edit, not the clock."""

    from ogr_suprablock.core.summary import model

    keep = model.now_text
    stamp = keep()
    model.now_text = lambda: stamp
    try:
        yield
    finally:
        model.now_text = keep


def test_the_same_edit_by_the_api_and_by_the_window_gives_the_same_project():
    with analyses(WEDGE, PLANAR), _one_clock():
        workspace = Workspace()
        pid = call(workspace, "project_new")["project_id"]
        call(workspace, "settings_set", project_id=pid, units="imperial_ksf", analyses={"planar": False})
        by_api = workspace.get(pid)
        with program() as app:
            window = app.new_project()
            window.apply_settings({"units": "imperial_ksf", "analyses": {"wedge": True, "planar": False}})
            by_window = window.document
            assert document_fingerprint(by_window.project) == document_fingerprint(by_api.project)
            assert by_window.history.steps() == by_api.history.steps() == ["Project settings"]
            assert by_window.states() == by_api.states()
