# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012, decision 18: the processes of the probabilistic analysis start with one thread of BLAS.

Found at review R01-19 and told by OGR InfraBlock (its R01-30): each process of the pool reserved room for one thread
of BLAS per thread of the machine when it imported NumPy and SciPy (1.6 GB committed each). The limit is read only
when NumPy is imported, so it has to be in the environment the process is created with, and this process's
environment has to be as it was afterwards (rule 5)."""

from __future__ import annotations

import os
from concurrent.futures import Future

from ogr_suprablock.core.probabilistic import pool
from ogr_suprablock.core.project.model import default_project


def _environment() -> dict:
    return {key: os.environ.get(key) for key in pool.BLAS_THREADS}


def test_decision18_one_blas_thread_while_inside_and_the_environment_as_it_was_after():
    before = _environment()
    saved = os.environ.get("OPENBLAS_NUM_THREADS")
    try:
        os.environ["OPENBLAS_NUM_THREADS"] = "7"  # what the user had is put back
        os.environ.pop("MKL_NUM_THREADS", None)  # and what was not there is taken away
        with pool.one_blas_thread():
            assert _environment() == pool.BLAS_THREADS
            with pool.one_blas_thread():  # two calculations at once: the last to leave puts it back
                assert _environment() == pool.BLAS_THREADS
            assert _environment() == pool.BLAS_THREADS
        assert os.environ.get("OPENBLAS_NUM_THREADS") == "7"
        assert "MKL_NUM_THREADS" not in os.environ
    finally:
        for key, value in {**before, "OPENBLAS_NUM_THREADS": saved}.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    assert _environment() == before


class _Recorder:
    """A pool that runs nothing and writes down the environment it was made and given each task with."""

    def __init__(self) -> None:
        self.made = _environment()
        self.given: list[dict] = []

    def submit(self, task, model, analysis, names, rows, first):
        self.given.append(_environment())
        future = Future()
        future.set_result([None] * len(rows))
        return future


def test_decision18_the_pool_is_made_and_given_its_tasks_with_one_blas_thread():
    """Python creates the processes of the pool as the tasks are given (from 3.9, ``_adjust_process_count`` in
    ``submit``): the limit has to be there when the pool is made and while it is given every task, and gone after."""

    before = _environment()
    made: list[_Recorder] = []

    def executor(count: int) -> _Recorder:
        made.append(_Recorder())
        return made[-1]

    real = pool._executor
    pool._executor = executor
    try:
        project = default_project("metric_kpa")
        found = pool.evaluate(project, "wedge", (), [[0.0]] * pool.THRESHOLD, count=2)
    finally:
        pool._executor = real
        pool.shutdown()
    assert found == [None] * pool.THRESHOLD
    [recorder] = made
    assert recorder.made == pool.BLAS_THREADS
    assert len(recorder.given) == len(range(0, pool.THRESHOLD, pool.CHUNK))
    assert all(given == pool.BLAS_THREADS for given in recorder.given)
    assert _environment() == before


def test_decision18_a_process_of_the_pool_starts_with_one_blas_thread():
    """A real process of the pool, created as :func:`pool.evaluate` creates them, sees the limit in its environment
    from its start (before it imports NumPy)."""

    before = _environment()
    try:
        with pool.one_blas_thread():
            executor = pool._executor(1)
            futures = {key: executor.submit(os.getenv, key) for key in pool.BLAS_THREADS}
        seen = {key: future.result(timeout=120) for key, future in futures.items()}
    finally:
        pool.shutdown()
    assert seen == pool.BLAS_THREADS
    assert _environment() == before
