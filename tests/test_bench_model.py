# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 013, RF-2, RF-3, RF-6, RF-9, RF-10, RF-21: the ``bench`` section (persistence and bench design), its checks,
the series of bench face angles, the bench width with the inter-ramp angle, what keeps it off and format version 13."""

from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path

from _fakes import UNIT_KEYS, analyses

from ogr_suprablock.core.bench.model import (
    INTER_RAMP,
    SMALL,
    TRACE_LENGTH,
    Bench,
    Design,
    JointLength,
    Persistence,
    angles,
    bench_width,
    blocked,
    design_on,
    persistence_on,
)
from ogr_suprablock.core.bench.section import BENCH
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.fingerprint import document_fingerprint, model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import TensionCrack

DATA = Path(__file__).resolve().parent / "data"


def _error(data, path_end):
    try:
        BENCH.read(data, "model.bench")
    except FieldError as error:
        assert error.path.endswith(path_end), (error.path, path_end)
        return error.said.code
    raise AssertionError("no error")


# ------------------------------------------------------------ T1: the section


def test_the_defaults_are_those_of_the_dialog_of_the_reference():
    """RF-3, RF-9: 25 m without distribution, joints infinite; bench width 7 m or IRA 65°, 20 cells, 45° to 90° by 5°,
    80 %, swelling 1.5 and repose 38° (Gibson et al. 2006)."""

    bench = default_project("metric_kpa").section("bench")
    assert bench == Bench()
    p, d = bench.persistence, bench.design
    assert not p.active and p.length == "persistence" and p.spacing == "large" and p.position == 0.5
    assert p.joint_1 == JointLength(False, 25.0, None) and p.joint_2 == JointLength(False, 25.0, None)
    assert (d.active, d.option, d.bench_width, d.inter_ramp, d.cells) == (False, "bench_width", 7.0, 65.0, 20)
    assert (d.minimum, d.maximum, d.interval, d.threshold, d.swelling, d.repose) == (45.0, 90.0, 5.0, 80.0, 1.5, 38.0)


def test_the_section_is_written_and_read_back():
    bench = Bench(Persistence(True, TRACE_LENGTH, SMALL, JointLength(True, 40.0, Distribution("exponential", 0, 20, 40)),
                              JointLength(False, 10.0, None), 0.3),
                  Design(True, INTER_RAMP, 6.0, 55.0, 12, 50.0, 85.0, 7.5, 75.0, 1.3, 35.0))
    assert BENCH.read(BENCH.write(bench), "model.bench") == bench
    assert BENCH.fingerprint_data(bench) == {}


def test_a_wrong_field_is_named_by_its_path():
    good = BENCH.write(Bench())

    def changed(group, key, value):
        data = {g: dict(v) for g, v in good.items()}
        data[group][key] = value
        return data

    assert _error(changed("design", "cells", 0), "design.cells") == "bench.cells"
    assert _error(changed("design", "cells", 201), "design.cells") == "bench.cells"
    assert _error(changed("design", "maximum", 40.0), "design.maximum") == "bench.range"
    assert _error(changed("design", "maximum", 95.0), "design.maximum") == "bench.angle"
    assert _error(changed("design", "interval", 0.0), "design.interval") == "bench.positive"
    assert _error(changed("design", "threshold", 0.0), "design.threshold") == "bench.threshold"
    assert _error(changed("design", "swelling", 0.9), "design.swelling") == "bench.swelling"
    assert _error(changed("design", "repose", 90.0), "design.repose") == "bench.angle"
    assert _error(changed("design", "inter_ramp", 0.0), "design.inter_ramp") == "bench.angle"
    assert _error(changed("design", "option", "ramp"), "design.option") == "field.choice"
    assert _error(changed("persistence", "spacing", "tiny"), "persistence.spacing") == "field.choice"
    assert _error(changed("persistence", "position", 1.5), "persistence.position") == "bench.position"
    joint = dict(good["persistence"]["joint_1"], mean=0.0)
    assert _error(changed("persistence", "joint_1", joint), "persistence.joint_1.mean") == "bench.positive"
    joint = dict(good["persistence"]["joint_2"], distribution={"kind": "gauss", "std": 1.0, "relative_minimum": 1.0,
                                                               "relative_maximum": 1.0})
    assert _error(changed("persistence", "joint_2", joint), "persistence.joint_2.distribution.kind")


# ------------------------------------------------------------ the series and the bench width (RF-10)


def test_the_series_of_angles_always_ends_at_the_maximum():
    assert angles(Design()) == (45.0, 50.0, 55.0, 60.0, 65.0, 70.0, 75.0, 80.0, 85.0, 90.0)
    assert angles(Design(minimum=45.0, maximum=88.0, interval=10.0)) == (45.0, 55.0, 65.0, 75.0, 85.0, 88.0)
    assert angles(Design(minimum=60.0, maximum=60.0)) == (60.0,)


def test_the_bench_width_with_the_inter_ramp_angle():
    """B = H (cot IRA − cot α): one bench height H between the face and the inter-ramp line; none when α ≤ IRA."""

    design = Design(option=INTER_RAMP, inter_ramp=45.0)
    assert math.isclose(bench_width(design, 15.0, 90.0), 15.0)
    assert math.isclose(bench_width(design, 10.0, 60.0), 10.0 * (1.0 - 1.0 / math.sqrt(3.0)))
    assert bench_width(design, 10.0, 45.0) is None and bench_width(design, 10.0, 40.0) is None
    assert bench_width(Design(), 10.0, 40.0) == 7.0


# ------------------------------------------------------------ what keeps it off (RF-6) and when it acts (RF-1)


def test_the_tension_crack_and_the_basal_joint_keep_the_persistence_off():
    project = default_project("metric_kpa")
    assert blocked(project) is None
    slope = project.section("slope")
    cracked = project.with_section("slope", replace(slope, tension_crack=TensionCrack(exists=True)))
    assert blocked(cracked).code == "bench.blocked_crack"
    basal = project.with_section("settings", replace(project.section("settings"), block_shape="basal_joint"))
    assert blocked(basal).code == "bench.blocked_basal"


def test_the_persistence_acts_only_in_a_probabilistic_analysis():
    project = default_project("metric_kpa")
    on = project.with_section("bench", Bench(Persistence(active=True), Design(active=True)))
    assert not persistence_on(on) and not design_on(on)
    probabilistic = on.with_section("settings", replace(on.section("settings"), probabilistic=True))
    assert persistence_on(probabilistic) and design_on(probabilistic)
    # with the bench design on, the persistence of its first analysis is that of the other tab only when ticked:
    # unticked, infinite joints (R01-37, which corrects decision 16)
    only_design = probabilistic.with_section("bench", Bench(Persistence(active=False), Design(active=True)))
    assert not persistence_on(only_design) and design_on(only_design)


# ------------------------------------------------------------ format 13 (RF-21)


def test_the_files_of_earlier_versions_open_without_persistence_nor_bench():
    assert fileformat.CURRENT_VERSION == 30
    with analyses():  # the samples were written with no analysis registered
        for version in range(1, 13):
            loaded = fileformat.from_bytes((DATA / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
            assert loaded.converted_from == version and loaded.project.section("bench") == Bench(), version
        current = (DATA / "format_v30.ogrsb").read_bytes()
        assert fileformat.from_bytes(current, UNIT_KEYS).converted_from is None
        twelve = fileformat.from_bytes((DATA / "format_v12.ogrsb").read_bytes(), UNIT_KEYS)
        assert fileformat.to_bytes(twelve.project, twelve.results, "0.0.0", "0.0.0") == current


def test_the_bench_changes_the_document_but_not_a_deterministic_model():
    project = default_project("metric_kpa")
    changed = project.with_section("bench", Bench(Persistence(active=True), Design(active=True, cells=10)))
    assert model_fingerprint(changed) == model_fingerprint(project)
    assert document_fingerprint(changed) != document_fingerprint(project)


def test_the_section_is_registered_last():
    from ogr_suprablock.core.project.sections import SECTIONS

    assert list(SECTIONS)[-5] == "bench" and BENCH.since == 13  # specs 015 and 016 add two each after it
