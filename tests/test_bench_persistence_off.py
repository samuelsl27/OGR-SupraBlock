# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R01-37: with the bench design on and the persistence analysis off, the joints are infinite.

The persistence acts only when «Persistence analysis» is ticked (RF-1): the bench design alone computes each angle
as the probabilistic analysis of that angle, with no sampled position of the intersection nor joint lengths (the
identity of spec 013, NFR d), and so does the probabilistic analysis computed with it. The scaling stays blocked by
the bench design (spec 015, RF-14). The fingerprint carries the persistence only when it acts, so a result computed
with the defect is not shown as current. The results of the bench say how the first analysis was computed (RF-3) and
the dialog greys the persistence without it (RF-2).
"""

from __future__ import annotations

from dataclasses import replace

from ogr_suprablock.core.bench.design import run_bench, second
from ogr_suprablock.core.bench.model import LARGE, SMALL, Bench, Design, JointLength, Persistence, bench_on, persistence_on
from ogr_suprablock.core.bench.persistence import limit_of
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.run import run
from ogr_suprablock.core.probabilistic.variables import random_variables
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.scale.model import scale_blocked

#: a bench of one angle, the face's own (65°) and its bench width (7.5 m): the probabilistic analysis of that angle
ONE_ANGLE = Design(active=True, minimum=65.0, maximum=65.0, bench_width=7.5)


def _project(samples=20, bench=None, probabilistic=True):
    """The default slope (four joints, six pairs; bench width 7.5 m) with a friction that varies."""

    project = default_project("metric_kpa")
    joints = project.section("joints")
    prop = replace(joints.properties[0], distributions={"friction_angle": Distribution("normal", 5.0, 15.0, 15.0)})
    project = project.with_section("joints", replace(joints, properties=(prop,) + tuple(joints.properties[1:])))
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=probabilistic,
                                                       samples=samples))
    return project.with_section("bench", bench or Bench())


def _keys(project):
    return [v.key for v in random_variables(project)[0]]


def _counts(summary):
    return summary["generated"], summary["valid"], summary["failed"], summary["probability_of_failure"]


# ------------------------------------------------------------ T1: the persistence acts only when ticked (RF-1)


def test_the_persistence_acts_only_when_it_is_ticked():
    for persistence, design, acts, section in ((False, False, False, False), (True, False, True, True),
                                               (False, True, False, True), (True, True, True, True)):
        project = _project(bench=Bench(Persistence(active=persistence), Design(active=design)))
        assert persistence_on(project) is acts and bench_on(project) is section, (persistence, design)
        assert (limit_of(project) is not None) is acts, (persistence, design)
        deterministic = _project(bench=Bench(Persistence(active=persistence), Design(active=design)),
                                 probabilistic=False)
        assert not persistence_on(deterministic) and not bench_on(deterministic)


def test_the_bench_alone_samples_no_position_nor_joint_length():
    """The column «Position of the intersection on the face» of the evidence, and the lengths, only with the
    persistence; the second analysis keeps its large spacing and infinite joints (spec 013, RF-14)."""

    exponential = Distribution("exponential", 0.0, 5.0, 10.0)
    given = Persistence(False, "persistence", LARGE, JointLength(True, 25.0, exponential))
    project = _project(bench=Bench(given, Design(active=True)))
    assert _keys(project) == ["property.p1.friction_angle"]
    assert _keys(project.with_section("bench", Bench(replace(given, active=True), Design(active=True)))) == [
        "property.p1.friction_angle", "persistence.joint_1", "persistence.position"]
    other = second(project)
    assert _keys(other) == ["property.p1.friction_angle", "persistence.position"]
    assert limit_of(other).spacing == LARGE and limit_of(other).joints == (None, None)


def test_one_angle_of_the_bench_without_persistence_is_the_probabilistic_analysis():
    """Spec 013, NFR (d), with the persistence off: the default (large spacing) is not applied."""

    project = _project(bench=Bench(Persistence(), ONE_ANGLE))
    data = run(project, "wedge", count=2)
    [item, _vertical] = data["bench"]["angles"]
    plain = run(_project(), "wedge", count=2)["probabilistic"]["summary"]
    assert (item["generated"], item["valid"], item["failed"], item["probability_of_failure"]) == _counts(plain)
    # the probabilistic analysis computed with the bench is that of the model, without the position
    assert _counts(data["probabilistic"]["summary"]) == _counts(plain)
    assert all(w["scaled_by"] != "persistence" for w in data["wedges"])


def test_with_the_persistence_on_the_bench_still_applies_it():
    """Large spacing and a short joint, ticked: the bench of one angle counts what the probabilistic analysis with that
    persistence counts, fewer valid wedges than without it."""

    short = Persistence(True, "persistence", LARGE, JointLength(True, 6.0, None), JointLength(True, 6.0, None))
    project = _project(bench=Bench(short, ONE_ANGLE))
    data = run(project, "wedge", count=2)
    [item, _vertical] = data["bench"]["angles"]
    assert (item["generated"], item["valid"], item["failed"], item["probability_of_failure"]) == _counts(
        data["probabilistic"]["summary"])
    plain = run(_project(), "wedge", count=2)["probabilistic"]["summary"]
    assert item["valid"] < plain["valid"]
    small = run(_project(bench=Bench(replace(short, spacing=SMALL), ONE_ANGLE)), "wedge", count=2)
    assert small["bench"]["angles"][0]["valid"] >= item["valid"]


def test_the_scaling_stays_blocked_by_the_bench_design():
    project = _project(bench=Bench(Persistence(), Design(active=True)))
    assert scale_blocked(project).code == "scale.blocked_persistence"


def test_the_fingerprint_carries_the_persistence_only_when_it_acts():
    """A result computed with the persistence wrongly applied must not stay current: the fingerprint of the bench alone
    changes with the correction; with the persistence ticked nothing changes."""

    from ogr_suprablock.core.bench.section import write_design, write_persistence
    from ogr_suprablock.core.probabilistic.variables import fingerprint_data

    alone = _project(bench=Bench(Persistence(), Design(active=True)))
    assert fingerprint_data(alone)["bench"] == {"persistence": None, "design": write_design(Design(active=True))}
    ticked = _project(bench=Bench(Persistence(active=True), Design(active=True)))
    assert fingerprint_data(ticked)["bench"] == {"persistence": write_persistence(Persistence(active=True)),
                                                 "design": write_design(Design(active=True))}
    # the spacing does nothing without the persistence: changing it does not make the result stale (rule 7: no
    # setting that does nothing is part of the model's identity)
    other = alone.with_section("bench", Bench(Persistence(spacing=SMALL), Design(active=True)))
    assert model_fingerprint(other) == model_fingerprint(alone)
    assert model_fingerprint(ticked) != model_fingerprint(alone)


def test_the_bench_says_how_its_first_analysis_was_computed():
    project = _project(bench=Bench(Persistence(), ONE_ANGLE))
    assert run_bench(project, "wedge", count=2)["persistence_applied"] is False
    ticked = project.with_section("bench", Bench(Persistence(active=True), ONE_ANGLE))
    assert run_bench(ticked, "wedge", count=2)["persistence_applied"] is True


# ------------------------------------------------------------ T3: the results say it (RF-3)


def _workspace(project):
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project.document import Document

    workspace = Workspace(auto_compute=False)
    return workspace, workspace.add(Document(project))


def test_the_tables_say_how_the_first_analysis_was_computed():
    from ogr_suprablock.api.ops import call

    workspace, pid = _workspace(_project(samples=6))
    one = {"active": True, "minimum": 70.0, "maximum": 70.0, "cells": 4}
    call(workspace, "bench_set", project_id=pid, design=one, compute=True)
    table = call(workspace, "bench_table", project_id=pid, analysis="wedge")
    assert table["persistence_applied"] is False
    assert table["first_note"] == ("First analysis without the persistence analysis: infinite joints, as the "
                                   "probabilistic analysis of each angle.")
    uniform = {"kind": "uniform", "std": 0.0, "relative_minimum": 2.0, "relative_maximum": 2.0}
    call(workspace, "bench_set", project_id=pid, compute=True,
         persistence={"active": True, "spacing": "small", "length": "trace_length",
                      "joint_1": {"active": True, "mean": 6.0, "distribution": uniform},
                      "joint_2": {"active": True, "mean": 9.0}})
    table = call(workspace, "bench_table", project_id=pid, analysis="wedge")
    assert table["persistence_applied"] is True
    assert table["first_note"] == ("First analysis with the persistence analysis: small (ubiquitous joints) joint "
                                   "spacing, joint length as trace length; joint 1 of mean 6.00 m, sampled; joint "
                                   "2 of 9.00 m.")
    planar = call(workspace, "bench_table", project_id=pid, analysis="planar")
    assert planar["first_note"].endswith("; joint 1 (the sliding plane) of mean 6.00 m, sampled.")
    toppling = call(workspace, "bench_table", project_id=pid, analysis="toppling")
    assert toppling["first_note"] is None and toppling["persistence_applied"] is False  # spec 013, RF-7
    call(workspace, "settings_set", project_id=pid, units="imperial_psf")
    feet = call(workspace, "bench_table", project_id=pid, analysis="wedge")
    assert "joint 1 of mean 19.69 ft, sampled; joint 2 of 29.53 ft" in feet["first_note"]


def test_a_result_written_before_the_correction_says_the_persistence_it_applied():
    """A result without ``persistence_applied`` was computed with the persistence written, ticked or not."""

    from ogr_suprablock.api.ops.bench import first_note
    from ogr_suprablock.core.bench.section import write_persistence

    old = {"persistence": write_persistence(Persistence())}
    assert first_note(old, "wedge", "metric_kpa", 2, str) == (
        "First analysis with the persistence analysis: large joint spacing, joint length as persistence; joint 1 "
        "infinite; joint 2 infinite.")


# ------------------------------------------------------------ T3 and T4 in the window (RF-2, RF-3)


def test_the_window_greys_the_persistence_and_says_how_the_bench_was_computed():
    from _gui import program
    from ogr_ui.i18n import set_language

    from ogr_suprablock.gui.bench.dialog import BenchEditor

    with program() as app:
        window = app.new_project()
        window.document.edit("Probabilistic", _project(samples=6))
        window.changed()
        app.set_auto_compute(False)
        editor = window.open_bench_dialog("design").findChild(BenchEditor)
        editor.design.setChecked(True)
        for widget in (editor.length, editor.spacing, *editor.joints.values(),
                       editor.boxes["persistence.joint_1.mean"]):
            assert not widget.isEnabled() and "infinite" in widget.property("disabled_reason")
        editor.persistence.setChecked(True)
        assert editor.length.isEnabled() and editor.spacing.isEnabled() and editor.joints["joint_1"].isEnabled()
        assert not editor.boxes["persistence.joint_1.mean"].isEnabled()  # until the joint is ticked
        editor.persistence.setChecked(False)
        assert not editor.spacing.isEnabled()
        editor.window().reject()
        window.apply_bench({"design": {"active": True, "minimum": 70.0, "maximum": 70.0, "cells": 4}})
        app.set_auto_compute(True)
        window.do_bench_results()
        results = window.bench_window
        results.refresh()
        assert results.note.text().startswith("First analysis without the persistence analysis")
        assert "second analysis" in results.note.text()
        set_language("es")
        try:
            results.refresh()
            assert results.note.text().startswith("Primer análisis sin análisis de persistencia")
        finally:
            set_language("en")
        results.close()
