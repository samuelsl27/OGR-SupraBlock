# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-26: the processes of the probabilistic analysis that do not start or stop, and the script without
``if __name__ == "__main__":``.

Found by the review: a script of the API without the guard that computed a probabilistic analysis of 500 samples ended
in «Wedge: there is no result that belongs to the model». Each process of the pool ran the script again, as «spawn»
does, and stopped at its own calculation; the pool broke, every failure said only «A process in the process pool was
terminated abruptly», and the broken pool stayed: every later calculation failed the same until the program ended.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import warnings
from concurrent.futures import wait
from concurrent.futures.process import BrokenProcessPool
from dataclasses import replace
from pathlib import Path

from _probabilistic import tutorial_5

from ogr_suprablock.core.probabilistic import pool
from ogr_suprablock.core.probabilistic.run import run


def _without_notes(data: dict) -> dict:
    return {**data, "probabilistic": {k: v for k, v in data["probabilistic"].items() if k != "notes"}}


def _runtime_warnings(seen) -> list[str]:
    return [str(w.message) for w in seen if issubclass(w.category, RuntimeWarning)]


def test_a_pool_broken_before_a_calculation_is_replaced_by_a_new_one():
    """RF-3: a pool a process of which ended while it waited for work (here, a task that ends its process) used to stay
    broken for every later calculation; now the next calculation opens a new one and gives the result in series."""

    project = tutorial_5(samples=pool.THRESHOLD)
    series = run(project, "wedge", count=1)
    try:
        broken = pool._executor(2)
        future = broken.submit(os._exit, 3)
        wait([future], timeout=120)
        assert isinstance(future.exception(), BrokenProcessPool)
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            parallel = run(project, "wedge", count=2)
        assert pool._EXECUTOR is not None and pool._EXECUTOR is not broken
    finally:
        pool.shutdown()
    assert series["probabilistic"]["notes"] == []
    assert parallel == series
    assert not _runtime_warnings(seen)


def test_the_samples_of_a_process_that_stops_are_computed_here():
    """RF-1: a process ended halfway (as the system ends one short of memory): the samples the pool did not give back
    are computed in this process, in their order, so the result is the one in series bit for bit; the result and the
    error output say why, and the pool is let go (RF-3)."""

    project = tutorial_5(samples=pool.THRESHOLD)
    series = run(project, "wedge", count=1)
    ended = []

    def progress(done, total):
        executor = pool._EXECUTOR
        if not ended and executor is not None and done < total:
            process = next(iter(executor._processes.values()))
            process.terminate()
            ended.append(process)

    try:
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            parallel = run(project, "wedge", progress=progress, count=2)
        assert ended and pool._EXECUTOR is None
    finally:
        pool.shutdown()
    assert _without_notes(parallel) == _without_notes(series)
    notes = parallel["probabilistic"]["notes"]
    assert [n["code"] for n in notes] == ["processes.stopped"]
    assert _runtime_warnings(seen) == [notes[0]["message"]]


def test_the_bench_design_says_it_was_computed_here_too():
    """RF-2: while the script that started the calculation is one without the guard, the samples of the bench design
    are computed in this process as well, and the result says so once."""

    from test_bench_design import _project

    from ogr_suprablock.core.bench.model import Design

    project = _project(samples=20, design=Design(active=True, minimum=80.0, maximum=80.0, interval=10.0))
    threshold = pool.THRESHOLD
    try:
        pool.THRESHOLD = 20  # these 20 samples would go to the pool
        pool._UNGUARDED = "script.py"
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            data = run(project, "wedge", count=2)
        assert pool._EXECUTOR is None
    finally:
        pool.THRESHOLD = threshold
        pool.shutdown()
    assert pool._UNGUARDED is None  # shutdown() forgets it (rule 5)
    assert "bench" in data
    notes = data["probabilistic"]["notes"]
    assert [n["code"] for n in notes] == ["processes.unguarded"] and "script.py" in notes[0]["message"]


#: a script without ``if __name__ == "__main__":`` that computes a probabilistic analysis twice; the processes of the
#: pool run it again when they start
_SCRIPT = """
import json, sys
print("BEFORE", flush=True)
from ogr_suprablock.api.client import Api
from ogr_suprablock.core.probabilistic import pool
api = Api(auto_compute=False)
p = api.project_open(path=sys.argv[1])["project_id"]
first = api.compute(p, everything=True)["results"]["wedge"]
second = api.compute(p, everything=True)["results"]["wedge"]
print("AFTER", json.dumps({"state": first["state"], "second": second["state"], "message": first.get("message"),
                           "notes": first["data"]["probabilistic"]["notes"],
                           "fs": [r["fs"] for r in first["data"]["wedges"]], "no_pool": pool._EXECUTOR is None}),
      flush=True)
"""


def test_a_script_without_the_guard_computes_here_once_and_says_why():
    """RF-1, RF-2: the script runs to its end once (the processes stop when they reach the calculation, before they
    print or write anything after it), its result is the one in series, the result and the error output say that the
    script needs ``if __name__ == "__main__":``, and its second calculation opens no process again."""

    from ogr_suprablock.core.project.compute import versions
    from ogr_suprablock.core.project.fileformat import to_bytes, write_file

    project = tutorial_5(samples=pool.THRESHOLD)
    settings = project.section("settings")
    project = project.with_section("settings", replace(settings, analyses={**dict(settings.analyses), "planar": False,
                                                                          "toppling": False}))
    series = [r["fs"] for r in run(project, "wedge", count=1)["wedges"]]
    with tempfile.TemporaryDirectory() as folder:
        model = Path(folder) / "model.ogrsb"
        write_file(model, to_bytes(project, {}, *versions()))
        script = Path(folder) / "unguarded.py"
        script.write_text(_SCRIPT, encoding="utf-8")
        environment = {**os.environ, "OGR_SUPRABLOCK_WORKERS": "2", "OGR_SETTINGS_DIR": folder,
                       "PYTHONIOENCODING": "utf-8"}
        done = subprocess.run([sys.executable, str(script), str(model)], cwd=folder, env=environment,
                              capture_output=True, text=True, encoding="utf-8", timeout=600)
    assert done.returncode == 0, done.stderr
    lines = done.stdout.splitlines()
    after = [line for line in lines if line.startswith("AFTER")]
    assert len(after) == 1, done.stdout
    # the main process and at most the two processes of the first calculation; none for the second one
    assert 1 <= sum(line == "BEFORE" for line in lines) <= 3, done.stdout
    found = json.loads(after[0].split(" ", 1)[1])
    assert found["state"] == "current" and found["second"] == "current", found
    assert found["no_pool"]
    assert [n["code"] for n in found["notes"]] == ["processes.unguarded"]
    assert "unguarded.py" in found["notes"][0]["message"]
    assert found["fs"] == series
    assert done.stderr.count('if __name__ == "__main__":') == 1, done.stderr
    if sys.version_info >= (3, 12):  # the warning points at the line of the script that asked for the calculation
        line = next(i for i, text in enumerate(_SCRIPT.splitlines(), start=1) if text.startswith("first ="))
        assert f"unguarded.py:{line}: RuntimeWarning" in done.stderr, done.stderr


def test_reading_a_failed_analysis_says_why_it_failed():
    """RF-4: the table of an analysis whose calculation failed says why, not that there is no result; one out of date
    still says that there is none."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.messages import ProjectError, Term, say
    from ogr_suprablock.core.project.compute import Result, versions
    from ogr_suprablock.core.project.document import Document
    from ogr_suprablock.core.project.fingerprint import model_fingerprint
    from ogr_suprablock.core.project.model import default_project

    project = default_project("metric_kpa")
    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(project))
    failed = Result(model_fingerprint(project), *versions(),
                    error=say("compute.failed", analysis=Term("Wedge"), reason="the processes stopped"))
    workspace.get(pid).store({"wedge": failed})

    def refused(name: str, **arguments):
        try:
            call(workspace, name, project_id=pid, **arguments)
        except ProjectError as error:
            return error.said
        raise AssertionError(f"{name} was not refused")

    said = refused("results_table", analysis="wedge")
    assert said.code == "compute.failed" and "the processes stopped" in said.english
    assert refused("results_table", analysis="planar").code == "views.no_result"  # never computed


def test_the_window_says_when_the_samples_were_computed_here():
    """RF-5: a probabilistic result computed in this process says so among the warnings of the calculation, once
    although the three failures say it."""

    from _gui import program, qapp

    from ogr_suprablock.core.messages import say
    from ogr_suprablock.core.project.compute import compute

    note = say("processes.stopped", reason="a process ended").as_dict()
    with program() as app:
        window = app.new_project()
        document = window.document
        document.edit("Test", tutorial_5(samples=4))
        computed = compute(document.project)
        document.store({key: replace(result, data={**result.data, "probabilistic": {
            **result.data["probabilistic"], "notes": [note]}}) for key, result in computed.items()})
        window.refresh()
        qapp().processEvents()
        notes = window.notes_label.notes
    assert notes.count(note["message"]) == 1, notes
