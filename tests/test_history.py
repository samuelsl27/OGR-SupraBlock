# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-15, RF-18, RF-19: the fingerprints, the history and «modified»."""

from __future__ import annotations

from _fakes import PLANAR, WEDGE, analyses

from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.fingerprint import document_fingerprint, model_fingerprint
from ogr_suprablock.core.project.history import LIMIT, History
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.project.sections import Settings


def test_the_step_past_the_limit_drops_the_oldest():
    history = History(0)
    for n in range(1, LIMIT + 2):
        history.push(f"step {n}", n)
    assert LIMIT == 200 and len(history.steps()) == LIMIT
    assert history.steps()[0] == "step 2" and history.steps()[-1] == f"step {LIMIT + 1}"
    while history.can_undo():
        history.undo()
    assert history.current == 1  # the state after the dropped step is now the first


def test_undo_redo_and_going_to_a_point():
    history = History("a")
    history.push("to b", "b")
    history.push("to c", "c")
    assert history.undo_name() == "to c" and history.undo() == "b"
    assert history.redo_name() == "to c" and history.redo() == "c"
    assert history.go_to(0) == "a" and not history.can_undo()
    history.push("to d", "d")  # what could be redone is gone
    assert history.steps() == ["to d"] and not history.can_redo()
    for wrong in (lambda: History(1).undo(), lambda: History(1).redo(), lambda: History(1).go_to(5)):
        try:
            wrong()
        except IndexError:
            pass
        else:
            raise AssertionError("an impossible move was accepted")


def test_undoing_back_to_the_saved_state_leaves_the_project_unmodified():
    with analyses(WEDGE, PLANAR):
        document = Document(default_project("metric_kpa"))
        assert not document.modified
        off = document.project.with_section("settings", Settings({"wedge": False, "planar": True}))
        assert document.edit("Project settings", off) and document.modified
        document.history.undo()
        assert not document.modified
        assert not document.edit("Project settings", document.project)  # no change, no step
        assert document.history.steps() == ["Project settings"]


def test_units_change_the_fingerprint_of_the_document_but_not_the_one_of_the_model():
    with analyses(WEDGE):
        metric = default_project("metric_kpa")
        imperial = metric.with_units("imperial_psf")
        assert model_fingerprint(imperial) == model_fingerprint(metric)
        assert document_fingerprint(imperial) != document_fingerprint(metric)
        document = Document(metric)
        document.edit("Project settings", imperial)
        assert document.modified


def test_each_document_has_its_own_history():
    with analyses(WEDGE, PLANAR):
        one, two = Document(default_project("metric_kpa")), Document(default_project("metric_kpa"))
        one.edit("Project settings", one.project.with_units("metric_mpa"))
        assert one.history.can_undo() and not two.history.can_undo()
