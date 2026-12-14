# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The samples computed in several processes (spec 012, RF-8; decision 2, the owner's; plan, «Procesos en paralelo»).

Measured on the development PC: a sample of tutorial 5 costs ~27 ms for the three failures on one core, because each
analysis computes the blocks of one model in small batches of NumPy, which keep the GIL (threads do not help). The
samples are independent, so they are split in tasks of :data:`CHUNK` samples and computed in a pool of processes, at
most the logical processors less one and never more than :data:`MOST`. The pool is made the first time it is needed
and kept (starting it costs about 2 s on Windows, which imports the package in every process); it is closed when the
program ends. A program that ends at once (killed, or aborted by Qt) runs no ``atexit``, and each process waited for
work for ever, on a queue it holds both ends of: each process now watches its parent and ends with it (review R01-36,
RF-4; :func:`_watch_parent`).

Each task takes the model written as the project file writes it (plain JSON, read again and kept in the process by
its digest) and the values of its samples, and gives back for each sample what :func:`run.evaluate_samples` gives. The
results are put back in the order of the samples, so the result is the same, bit for bit, as in series. Progress and
Cancel are read between tasks; a cancelled run cancels the tasks not started and leaves no process working for it.

Below :data:`THRESHOLD` samples, or with one process (``OGR_SUPRABLOCK_WORKERS=1``), the samples are computed here, one
after another.
"""

from __future__ import annotations

import atexit
import hashlib
import json
import os
import threading
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from typing import Callable, Sequence

#: samples per task
CHUNK = 25
#: the fewest samples worth the pool (each process costs about 2 s to start)
THRESHOLD = 200
#: the most processes
MOST = 16

_LOCK = threading.Lock()
_EXECUTOR: ProcessPoolExecutor | None = None
_EXECUTOR_WORKERS = 0
#: the projects a process has read, by the digest of their model
_PROJECTS: dict[str, object] = {}


def workers() -> int:
    """How many processes: ``OGR_SUPRABLOCK_WORKERS`` if it is set, or the logical processors less one, from 1 to
    :data:`MOST`."""

    given = os.environ.get("OGR_SUPRABLOCK_WORKERS")
    if given:
        try:
            return max(1, int(given))
        except ValueError:
            pass
    return max(1, min((os.cpu_count() or 2) - 1, MOST))


def _executor(count: int) -> ProcessPoolExecutor:
    global _EXECUTOR, _EXECUTOR_WORKERS
    with _LOCK:
        if _EXECUTOR is None or _EXECUTOR_WORKERS != count:
            if _EXECUTOR is not None:
                _EXECUTOR.shutdown(wait=False, cancel_futures=True)
            import multiprocessing

            _EXECUTOR = ProcessPoolExecutor(count, mp_context=multiprocessing.get_context("spawn"),
                                            initializer=_watch_parent)
            _EXECUTOR_WORKERS = count
        return _EXECUTOR


def _watch_parent() -> None:
    """In each process of the pool, as it starts: a thread that waits for the program that made it to end, however it
    ends, and then ends this process (review R01-36, RF-4).

    ``multiprocessing.parent_process()`` holds what the process was given to know its parent: on Windows a handle of
    the parent process, elsewhere a pipe whose other end only the parent holds. Waiting on it costs nothing."""

    import multiprocessing

    parent = multiprocessing.parent_process()
    if parent is None:
        return

    def wait() -> None:
        parent.join()
        os._exit(0)

    threading.Thread(target=wait, name="ogr-suprablock-parent", daemon=True).start()


def shutdown() -> None:
    """Close the pool (at the end of the program, and in the tests that want no process left)."""

    global _EXECUTOR, _EXECUTOR_WORKERS
    with _LOCK:
        if _EXECUTOR is not None:
            _EXECUTOR.shutdown(wait=True, cancel_futures=True)
        _EXECUTOR, _EXECUTOR_WORKERS = None, 0


atexit.register(shutdown)


def written_model(project) -> tuple[str, dict]:
    """The project as plain JSON: its units and its sections as the file writes them."""

    from ogr_suprablock.core.project.sections import SECTIONS

    return project.units, {key: SECTIONS[key].write(value) for key, value in project.sections.items()}


def project_of(model: tuple[str, dict]):
    """The project of :func:`written_model`, read again (kept by its digest in this process)."""

    units, sections = model
    digest = hashlib.sha256(json.dumps([units, sections], sort_keys=True).encode("utf-8")).hexdigest()
    if digest not in _PROJECTS:
        from ogr_suprablock.core.project import compute  # noqa: F401  (registers the analyses)
        from ogr_suprablock.core.project.model import Project
        from ogr_suprablock.core.project.sections import SECTIONS

        if len(_PROJECTS) >= 4:
            _PROJECTS.pop(next(iter(_PROJECTS)))
        _PROJECTS[digest] = Project(units, {key: SECTIONS[key].read(data, key) for key, data in sections.items()})
    return _PROJECTS[digest]


def _task(model, analysis: str, names: Sequence[str], values: Sequence[Sequence[float]], first: int) -> list:
    from ogr_suprablock.core.probabilistic.run import evaluate_samples

    return evaluate_samples(project_of(model), analysis, names, values, first)


def evaluate(project, analysis: str, names: Sequence[str], values, cancelled: Callable[[], bool] = lambda: False,
             progress: Callable[[int, int], None] | None = None, count: int | None = None) -> list:
    """What :func:`run.evaluate_samples` gives for every sample of ``values`` (N, C), in their order; in the pool when
    there are :data:`THRESHOLD` samples or more and more than one process. Raises ``CalculationCancelled`` when
    ``cancelled()`` becomes true; ``progress(done, N)`` after each task (or sample, in series), and whatever it raises
    (the window's Cancel) goes up after the tasks not started are cancelled."""

    from ogr_suprablock.core.probabilistic.run import evaluate_samples
    from ogr_suprablock.core.project.compute import CalculationCancelled

    rows = [list(map(float, v)) for v in values]
    total = len(rows)
    count = workers() if count is None else count
    if total < THRESHOLD or count <= 1:
        out = []
        for i, row in enumerate(rows):
            if cancelled():
                raise CalculationCancelled()
            out.extend(evaluate_samples(project, analysis, names, [row], i + 1))
            if progress is not None:
                progress(i + 1, total)
        return out
    model = written_model(project)
    executor = _executor(count)
    futures = {}
    for start in range(0, total, CHUNK):
        futures[executor.submit(_task, model, analysis, tuple(names), rows[start:start + CHUNK], start + 1)] = start
    results: dict[int, list] = {}
    pending = set(futures)
    try:
        while pending:
            if cancelled():
                raise CalculationCancelled()
            done, pending = wait(pending, timeout=0.2, return_when=FIRST_COMPLETED)
            for future in done:
                results[futures[future]] = future.result()
            if done and progress is not None:
                progress(min(total, sum(len(r) for r in results.values())), total)
    finally:
        for future in pending:
            future.cancel()
    return [item for start in sorted(results) for item in results[start]]
