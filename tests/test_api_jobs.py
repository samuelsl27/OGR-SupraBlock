# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017, RF-10 (decision 16): long calculations as jobs with a state, a progress and a cancel that stops."""

from __future__ import annotations

import threading

from ogr_suprablock.api.jobs import Jobs
from ogr_suprablock.api.workspace import ApiError
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project.compute import CalculationCancelled


def test_rf10_a_job_says_its_progress_and_ends_with_its_result():
    jobs = Jobs()
    halfway, go_on = threading.Event(), threading.Event()

    def work(cancelled, progress):
        progress(1, 4)
        halfway.set()
        go_on.wait(5)
        progress(4, 4)
        return {"answer": 42}

    job = jobs.start("compute", work)
    assert halfway.wait(5)
    running = job.as_dict()
    assert running["state"] == "running" and running["progress"] == {"done": 1, "total": 4}
    assert running["job_id"] == "j1" and "result" not in running
    go_on.set()
    assert jobs.wait(job, 5)
    done = jobs.get("j1").as_dict()
    assert done["state"] == "done" and done["result"] == {"answer": 42} and done["progress"]["done"] == 4
    assert [j.id for j in jobs.listing()] == ["j1"]
    quick = jobs.start("compute", lambda cancelled, progress: {"fast": True})
    assert jobs.wait(quick, 5) and quick.id == "j2"


def test_rf10_cancel_stops_the_calculation_and_a_failure_is_said():
    jobs = Jobs()
    started, told = threading.Event(), []

    def long(cancelled, progress):
        started.set()
        while not cancelled():
            threading.Event().wait(0.01)
        raise CalculationCancelled()

    job = jobs.start("sensitivity_run", long, on_cancel=lambda: told.append("window"))
    assert started.wait(5)
    jobs.cancel(job.id)
    assert jobs.wait(job, 5) and job.as_dict()["state"] == "cancelled" and told == ["window"]
    jobs.cancel(job.id)  # an ended job stays as it ended
    assert told == ["window"]

    def refused(cancelled, progress):
        raise FieldError("field.positive", "settings.samples", found="0")

    failed = jobs.start("compute", refused)
    jobs.wait(failed, 5)
    error = failed.as_dict()["error"]
    assert failed.state == "failed" and error["field"] == "settings.samples" and error["code"] == "field.positive"
    broken = jobs.start("compute", lambda cancelled, progress: 1 / 0)
    jobs.wait(broken, 5)
    assert broken.as_dict()["error"]["code"] == "api.internal"
    stopped_run = jobs.start("batch_run", lambda cancelled, progress: {"cancelled": True, "summary": "s.xlsx"})
    jobs.wait(stopped_run, 5)
    assert stopped_run.state == "done"  # nobody cancelled it: its own word is its result
    try:
        jobs.get("j99")
    except ApiError as error:
        assert error.said.code == "job.unknown"
    else:
        raise AssertionError("no job j99")
