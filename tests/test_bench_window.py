# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 013 in the window, off screen: the orders and their grey (RF-1, RF-8, RF-19), the dialog of two tabs and its
effect on the model (RF-2 to RF-9), the persistence kept off by a tension crack (RF-6), the note of the slope (RF-17),
and the window of the results with its two tables and Copy (RF-11 to RF-16, RF-19), in English and Spanish."""

from __future__ import annotations

from dataclasses import replace

from _gui import program, qapp
from PySide6.QtGui import QGuiApplication

from ogr_ui.i18n import set_language
from ogr_ui.testing import menus

from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.slope.model import TensionCrack


def _probabilistic(window, samples=12):
    project = window.document.project
    joints = project.section("joints")
    prop = replace(joints.properties[0], distributions={"friction_angle": Distribution("normal", 5.0, 15.0, 15.0)})
    project = project.with_section("joints", replace(joints, properties=(prop,) + tuple(joints.properties[1:])))
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=True,
                                                       samples=samples))
    window.document.edit("Probabilistic", project)
    window.changed()


def test_the_orders_are_in_the_menus_and_grey_in_a_deterministic_analysis():
    with program() as app:
        window = app.new_project()
        texts = menus.menu_texts(window)
        assert {"Persistence Analysis…", "Bench Design…", "Bench Design Results…"} <= texts
        for key in ("persistence_analysis", "bench_design", "bench_results"):
            action = window.actions_by_key[key]
            assert not action.isEnabled() and "probabilistic" in action.statusTip(), key
        _probabilistic(window)
        assert window.actions_by_key["persistence_analysis"].isEnabled()
        assert window.actions_by_key["bench_design"].isEnabled()
        assert not window.actions_by_key["bench_results"].isEnabled()
        assert "Bench Design" in window.actions_by_key["bench_results"].statusTip()
        assert menus.silent_disabled(window, window.actions_by_key) == []


def test_each_order_opens_its_tab_and_applies_one_step():
    with program() as app:
        window = app.new_project()
        _probabilistic(window)
        app.set_auto_compute(False)
        dialog = window.open_bench_dialog("design")
        from ogr_suprablock.gui.bench.dialog import BenchEditor

        editor = dialog.findChild(BenchEditor)
        assert editor.tabs.currentIndex() == 1
        assert not editor.boxes["design.minimum"].isEnabled()  # until «Bench design» is ticked (B6)
        editor.design.setChecked(True)
        editor.cells.setValue(10)
        editor.boxes["design.minimum"].set_internal(60.0)
        assert editor.boxes["design.minimum"].isEnabled() and not editor.boxes["design.inter_ramp"].isEnabled()
        assert editor.invalid_reason() == ""
        editor.boxes["design.maximum"].set_internal(50.0)
        assert "minimum" in editor.invalid_reason()
        editor.boxes["design.maximum"].set_internal(80.0)
        dialog.accept()
        bench = window.document.project.section("bench")
        assert bench.design.active and bench.design.cells == 10 and bench.design.minimum == 60.0
        assert window.document.history.steps()[-1] == "Bench design"
        dialog = window.open_bench_dialog("persistence")
        editor = dialog.findChild(BenchEditor)
        assert editor.tabs.currentIndex() == 0
        editor.persistence.setChecked(True)
        editor.spacing.setCurrentIndex(editor.spacing.findData("small"))
        editor.joints["joint_1"].setChecked(True)
        editor.boxes["persistence.joint_1.mean"].set_internal(12.0)
        assert not editor.boxes["persistence.joint_2.mean"].isEnabled()
        dialog.accept()
        found = window.document.project.section("bench").persistence
        assert found.active and found.spacing == "small" and found.joint_1.active and found.joint_1.mean == 12.0


def test_a_tension_crack_keeps_both_off_and_says_why():
    with program() as app:
        window = app.new_project()
        _probabilistic(window)
        project = window.document.project
        slope = project.section("slope")
        window.document.edit("Crack", project.with_section("slope", replace(slope, tension_crack=TensionCrack(
            exists=True))))
        from ogr_suprablock.gui.bench.dialog import BenchEditor

        editor = window.open_bench_dialog("persistence").findChild(BenchEditor)
        for box in (editor.persistence, editor.design):
            assert not box.isEnabled() and "tension crack" in box.property("disabled_reason")


def test_the_slope_says_what_the_bench_design_does_not_sample():
    from ogr_suprablock.gui.slope_dialogs import SlopeGeometryEditor

    with program() as app:
        window = app.new_project()
        _probabilistic(window)
        slope = window.run("slope_get")
        assert SlopeGeometryEditor(slope["slope"], slope["units"], probabilistic=True).swept_note is None
        editor = SlopeGeometryEditor(slope["slope"], slope["units"], probabilistic=True, swept=True)
        assert "bench design" in editor.swept_note.text()


def test_the_results_window_has_its_two_tables_and_copies_them():
    with program() as app:
        window = app.new_project()
        _probabilistic(window)
        window.apply_bench({"design": {"active": True, "minimum": 70.0, "maximum": 80.0, "interval": 10.0,
                                       "cells": 4}})
        assert window.actions_by_key["bench_results"].isEnabled()
        window.do_bench_results()
        results = window.bench_window
        assert results.failure.count() >= 2 and results.failure.currentData() == "wedge"
        assert results.angles.rowCount() == 2 and results.angles.horizontalHeaderItem(1).text() == "Bench width (m)"
        assert results.cells.rowCount() == 4 and "second analysis" in results.note.text()
        assert "Steepest bench face angle" in results.recommended.text()
        results.angle.setCurrentIndex(1)
        assert results.cells.rowCount() == 4
        results.copy()
        text = QGuiApplication.clipboard().text()
        assert text.startswith("Bench face angle (°)\t") and "Backbreak cell (m)" in text
        toppling = results.failure.findData("toppling")
        if toppling >= 0:
            results.failure.setCurrentIndex(toppling)
            assert results.cells.rowCount() == 0 and "only swept" in results.note.text()
        set_language("es")
        try:
            results.refresh()
            results.failure.setCurrentIndex(results.failure.findData("wedge"))
            assert results.angles.horizontalHeaderItem(1).text() == "Anchura de berma (m)"
        finally:
            set_language("en")
        results.close()
        qapp().processEvents()
