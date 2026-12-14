# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012, RF-7 to RF-12, RF-16: the calculation of the samples, the host of the calculation and the processes in
parallel."""

from __future__ import annotations

import math
from dataclasses import replace

from _probabilistic import tutorial_5

from ogr_suprablock.core.probabilistic import pool
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.run import full_row, run, sample_model
from ogr_suprablock.core.project.compute import ANALYSES, CalculationCancelled, compute
from ogr_suprablock.core.project.model import default_project


def _fixed(project):
    """``project`` with every deviation null: each sample is the deterministic model (NFR e)."""

    slope = project.section("slope")
    joints = project.section("joints")
    fixed = Distribution("normal", 3.0, 0.0, 0.0)
    properties = tuple(replace(p, distributions={k: fixed for k, _ in p.distributions}) for p in joints.properties)
    families = tuple(replace(f, orientations=tuple(replace(o, fisher=0.0) for o in f.orientations))
                     for f in joints.families)
    return project.with_section("slope", replace(slope, distributions={k: fixed for k, _ in slope.distributions})) \
        .with_section("joints", replace(joints, properties=properties, families=families))


def test_with_every_deviation_null_each_sample_is_the_deterministic_model():
    """NFR (e): identity with specs 004–006; the probability of failure is 0 or 1 per combination."""

    project = _fixed(tutorial_5(samples=4))
    deterministic = project.with_section("settings", replace(project.section("settings"), probabilistic=False))
    for analysis, key in (("wedge", "wedges"), ("planar", "blocks"), ("toppling", "orientations")):
        data = run(project, analysis)
        expected = ANALYSES[analysis].compute(deterministic, lambda: False, None)
        assert data["probabilistic"]["no_variables"] and data["probabilistic"]["values"] == [[]] * 4
        rows = data[key]
        assert len(rows) == 4 * len(expected[key]) and [r["sample"] for r in rows[:len(expected[key])]] == \
            [1] * len(expected[key])
        assert [r["id"] for r in rows] == list(range(1, len(rows) + 1))
        for row, same in zip(rows, expected[key] * 4):
            assert abs(row["fs"] - same["fs"]) <= 1e-12 * abs(same["fs"]), analysis
        summary = data["probabilistic"]["summary"]
        assert summary["generated"] == 4 * (len(expected[key]) + len(expected["skipped"]))
        failing = sum(1 for r in expected[key] if r["fs"] < 1.0)
        assert summary["failed"] == 4 * failing and summary["valid"] == 4 * len(expected[key])


def test_the_rows_carry_their_sample_its_values_and_its_slope():
    project = tutorial_5(samples=12)
    data = run(project, "wedge")
    found = data["probabilistic"]
    assert found["method"] == "latin_hypercube" and found["samples"] == 12 and found["seed"] == 10116
    assert [v["key"] for v in found["variables"]] == [
        "slope.face.dip", "slope.upper_face.dip", "property.p1.friction_angle", "property.p2.cohesion",
        "property.p2.friction_angle", "orientation.f1.1.dip", "orientation.f1.1.dip_direction",
        "orientation.f1.3.dip", "orientation.f1.3.dip_direction"]
    row = data["wedges"][0]
    values = found["values"][row["sample"] - 1]
    assert row["sampled"]["slope.face.dip"] == values[0]
    model = sample_model(project, data, row["sample"])
    assert model.section("slope").face.dip == values[0]
    assert row["context"]["slope_height"] == 20.0 and row["context"]["unit_weight"] == 26.0
    critical = next(r for r in data["wedges"] if r["id"] == data["critical"])
    assert data["min_fs"] == critical["fs"] and abs(critical["fs"] - min(r["fs"] for r in data["wedges"])) < 1e-12
    mean = found["mean"]
    for wedge, expected in zip(mean["wedges"], (1.31387316799146, 0.83909963117728, 0.83909963117728)):
        assert abs(wedge["fs"] - expected) < 1e-9  # the mean block (RF-10): the deterministic model


def test_a_toppling_row_is_kept_without_its_blocks_and_made_whole_when_seen():
    project = tutorial_5(samples=3)
    data = run(project, "toppling")
    row = data["orientations"][1]
    assert "blocks" not in row and row["sample"] == 2
    whole = full_row(project, data, "toppling", row)
    model = sample_model(project, data, 2)
    expected = ANALYSES["toppling"].compute(model, lambda: False, None)["orientations"][0]
    assert whole["blocks"] == expected["blocks"] and whole["fs"] == row["fs"] == expected["fs"]


def test_no_sample_forms_a_block_says_why():
    project = tutorial_5(samples=5)
    joints = project.section("joints")
    family = joints.families[0]
    # every joint dips into the slope (the face dips to 045): no planar block
    flat = replace(family, orientations=tuple(replace(o, dip_direction=225.0, fisher=None) for o in family.orientations))
    data = run(project.with_section("joints", replace(joints, families=(flat,))), "planar")
    assert data["blocks"] == [] and data["critical"] is None and data["min_fs"] is None
    assert data["reason"]["code"] and data["probabilistic"]["summary"]["valid"] == 0
    assert data["probabilistic"]["summary"]["generated"] == 20


def test_a_sample_the_model_does_not_admit_forms_no_block():
    project = tutorial_5(samples=40)
    slope = project.section("slope")
    project = project.with_section("slope", replace(slope, distributions={
        "face.height": Distribution("uniform", 0.0, 25.0, 0.0)}))  # from −5 m to 20 m: some heights are not > 0
    data = run(project, "planar")
    heights = [v[0] for v in data["probabilistic"]["values"]]
    bad = sum(1 for h in heights if h <= 0.0)
    assert bad > 0 and data["probabilistic"]["summary"]["generated"] == 40 * 4
    assert len({r["sample"] for r in data["blocks"]}) == 40 - bad


def test_cancelling_stops_the_calculation():
    project = tutorial_5(samples=30)
    calls = []

    def cancelled():
        calls.append(1)
        return len(calls) > 3

    try:
        run(project, "planar", cancelled)
    except CalculationCancelled:
        pass
    else:
        raise AssertionError("not cancelled")


def test_the_host_samples_the_three_failures_with_one_seed_even_a_variable_one():
    project = tutorial_5(samples=6)
    results = compute(project)
    seeds = {k: r.data["probabilistic"]["seed"] for k, r in results.items()}
    assert seeds == {"wedge": 10116, "planar": 10116, "toppling": 10116}
    variable = project.with_section("settings", replace(project.section("settings"), constant_seed=False))
    results = compute(variable)
    seeds = {r.data["probabilistic"]["seed"] for r in results.values()}
    assert len(seeds) == 1
    values = {str(r.data["probabilistic"]["values"]) for r in results.values()}
    assert len(values) == 1  # the same samples in the three failures
    assert all(r.is_current(variable) for r in results.values())
    deterministic = compute(default_project("metric_kpa"))
    assert all("probabilistic" not in r.data for r in deterministic.values())


def test_in_parallel_the_result_is_the_one_in_series_bit_for_bit():
    """Decision 2: the samples in processes give the same result as in series (300 samples, so the pool is used)."""

    project = tutorial_5(samples=300)
    series = run(project, "planar", count=1)
    parallel = run(project, "planar", count=4)
    try:
        assert parallel == series
    finally:
        pool.shutdown()


def test_cancelling_in_parallel_leaves_no_task_working():
    project = tutorial_5(samples=400)
    seen = []

    def progress(done, total):
        seen.append(done)
        if done >= 50:
            raise CalculationCancelled()

    try:
        run(project, "wedge", progress=progress, count=3)
    except CalculationCancelled:
        pass
    else:
        raise AssertionError("not cancelled")
    finally:
        pool.shutdown()
    assert seen and seen[-1] < 400
    assert math.isfinite(seen[-1])


#: a program that starts the pool with two processes, says their numbers and waits to be killed (review R01-36)
_PROGRAM = """
import sys, time
from ogr_suprablock.core.probabilistic import pool
executor = pool._executor(2)
for future in [executor.submit(time.sleep, 0.5) for _ in range(4)]:
    future.result()
print("READY", *executor._processes, flush=True)
time.sleep(120)
"""


def _alive_handles(pids):
    """A handle to wait on each process of ``pids`` (Windows), or the numbers themselves elsewhere."""

    import sys

    if sys.platform != "win32":
        return list(pids)
    import _winapi

    synchronize = 0x00100000
    return [_winapi.OpenProcess(synchronize, False, pid) for pid in pids]


def _ended_within(handles, seconds: float) -> bool:
    import os
    import sys
    import time

    end = time.monotonic() + seconds
    if sys.platform == "win32":
        import _winapi

        try:
            for handle in handles:
                left = max(0, int((end - time.monotonic()) * 1000))
                if _winapi.WaitForSingleObject(handle, left) != _winapi.WAIT_OBJECT_0:
                    return False
            return True
        finally:
            for handle in handles:
                _winapi.CloseHandle(handle)
    while time.monotonic() < end:
        try:
            for pid in handles:
                os.kill(pid, 0)
        except ProcessLookupError:
            handles = [p for p in handles if _exists(p)]
            if not handles:
                return True
        time.sleep(0.1)
    return False


def _exists(pid: int) -> bool:
    import os

    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def test_the_processes_of_the_pool_end_with_a_program_killed_at_once():
    """Review R01-36, RF-4: a program that ends at once (killed, or aborted by Qt: no ``atexit``) leaves none of the
    processes of its pool; they used to wait for work for ever, 16 of them, 670 MB."""

    import subprocess
    import sys

    program = subprocess.Popen([sys.executable, "-c", _PROGRAM], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               text=True)
    handles = []
    try:
        line = program.stdout.readline().split()
        assert line and line[0] == "READY", line
        pids = [int(p) for p in line[1:]]
        assert len(pids) == 2
        handles = _alive_handles(pids)
    finally:
        program.kill()
        program.wait(30)
        program.stdout.close()
    assert _ended_within(handles, 5.0), "a process of the pool outlived its program"
