# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-12, RF-19, RF-21, RF-22, RF-27: the host of the calculation, with analyses that
exist only in the tests."""

from __future__ import annotations

from dataclasses import replace

from _fakes import BROKEN, CALLS, LONG, PLANAR, WEDGE, analyses

from ogr_suprablock.core.project.compute import CalculationCancelled, compute, versions
from ogr_suprablock.core.project.document import Document, State
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.project.sections import Settings


def test_only_the_active_analyses_are_computed():
    with analyses(WEDGE, PLANAR):
        project = default_project("metric_kpa").with_section("settings", Settings({"wedge": False, "planar": True}))
        results = compute(project)
        assert list(results) == ["planar"] and CALLS == ["planar"]
        document = Document(project)
        document.store(results)
        assert document.states() == {"wedge": State.DISABLED, "planar": State.CURRENT}


def test_a_failing_analysis_keeps_its_error_and_the_others_go_on():
    with analyses(WEDGE, BROKEN, PLANAR):
        results = compute(default_project("metric_kpa"))
        assert CALLS == ["wedge", "broken", "planar"]
        assert results["broken"].error.code == "compute.failed"
        assert results["broken"].error.english == "Broken: the calculation failed: the block is empty"
        assert results["wedge"].data["fs"] == 1.25 and results["planar"].error is None
        document = Document(default_project("metric_kpa"))
        document.store(results)
        assert document.state_of("broken") is State.FAILED


def test_a_result_of_another_model_or_other_versions_is_out_of_date():
    with analyses(WEDGE, PLANAR):
        project = default_project("metric_kpa")
        document = Document(project)
        assert document.out_of_date() == ("wedge", "planar")  # never computed
        document.store(compute(project))
        assert document.out_of_date() == ()
        document.edit("Project settings", project.with_section("settings", Settings({"wedge": True, "planar": False})))
        # the settings are part of the model: the wedge's result belongs to the model before
        assert document.states() == {"wedge": State.STALE, "planar": State.DISABLED}
        document.history.undo()
        program, core = versions()
        document.results["wedge"] = replace(document.results["wedge"], program=program + "-older")
        document.results["planar"] = replace(document.results["planar"], ogr_coreblock=core + "-older")
        assert document.states() == {"wedge": State.STALE, "planar": State.STALE}
        # the unit system is out of the model's fingerprint: changing it leaves results current
        document.store(compute(document.project))
        document.edit("Project settings", document.project.with_units("imperial_psf"))
        assert document.out_of_date() == ()


def test_a_cancelled_calculation_raises_and_the_previous_result_stays_out_of_date():
    with analyses(LONG, WEDGE):
        project = default_project("metric_kpa")
        document = Document(project)
        document.store(compute(project))
        document.edit("Project settings", project.with_section("settings", Settings({"long": True, "wedge": False})))
        asked = []

        def cancelled():
            asked.append(1)
            return len(asked) > 5

        try:
            compute(document.project, cancelled=cancelled)
        except CalculationCancelled:
            pass
        else:
            raise AssertionError("the calculation was not cancelled")
        assert document.results["long"].data == {"fs": 2.0}
        assert document.state_of("long") is State.STALE
