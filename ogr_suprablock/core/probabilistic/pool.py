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
RF-4), with OGR-CoreBlock's ``watch_parent`` (spec C-018) as the initializer of the pool.

Each task takes the model written as the project file writes it (plain JSON, read again and kept in the process by
its digest) and the values of its samples, and gives back for each sample what :func:`run.evaluate_samples` gives. The
results are put back in the order of the samples, so the result is the same, bit for bit, as in series. Progress and
Cancel are read between tasks; a cancelled run cancels the tasks not started and leaves no process working for it.

Below :data:`THRESHOLD` samples, or with one process (``OGR_SUPRABLOCK_WORKERS=1``), the samples are computed here, one
after another.

Processes that do not start or stop (review R01-26). With «spawn» each process runs the main module of the program
again before it takes its work; a script of the API without ``if __name__ == "__main__":`` reached its own calculation
in every process, which failed there, went on with the script (writing what the script writes, 16 times) and, if the
script then raised, died: the pool broke, the failures said only «A process in the process pool was terminated
abruptly», and the broken pool was kept, so every later calculation failed the same. Now:

- a process still starting that reaches a calculation with processes ends there, at once and without a word, with
  :data:`UNGUARDED_EXIT` (RF-2): the script goes no further in it;
- a pool that breaks (a process that does not start or stops) is let go, the next calculation opens a new one (RF-3),
  and the samples it did not give back are computed here, in their order, so the result is the same as in series
  (RF-1); the cause goes to the result (``notes``) and to the error output (a ``RuntimeWarning``);
- when a process ended with :data:`UNGUARDED_EXIT`, the script is remembered (:data:`_UNGUARDED`) and its later
  calculations are computed here without opening processes that would end the same way (RF-2).

One thread of BLAS in each process (spec 012, decision 18; found at review R01-19 and told by OGR InfraBlock, its
R01-30). Each process that imports NumPy and SciPy reserved room for one thread of BLAS per thread of the machine:
1.6 GB committed each, 25 GB with 16 processes, for samples that compute small batches and gain nothing from those
threads. ``OPENBLAS_NUM_THREADS`` and its kin are read once, when NumPy is imported, so they must be in the environment
the process is created with: :func:`one_blas_thread` puts :data:`BLAS_THREADS` in this process's environment while the
pool is made and given its tasks (Python creates its processes as tasks are asked for, not with the pool) and puts back
what was there after. This process has its BLAS loaded already and does not read them again.
"""

from __future__ import annotations

import atexit
import hashlib
import json
import multiprocessing
import os
import sys
import threading
import time
import warnings
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool
from contextlib import contextmanager
from typing import Callable, Sequence

from ogr_coreblock.processes import watch_parent

#: samples per task
CHUNK = 25
#: the fewest samples worth the pool (each process costs about 2 s to start)
THRESHOLD = 200
#: the most processes
MOST = 16
#: the exit code of a process that ended because it was running again a script without the guard (review R01-26)
UNGUARDED_EXIT = 86
#: how long (s) the processes of a broken pool are waited for to say how they ended
_ENDED_SECONDS = 5.0

_LOCK = threading.Lock()
_EXECUTOR: ProcessPoolExecutor | None = None
_EXECUTOR_WORKERS = 0
#: the projects a process has read, by the digest of their model
_PROJECTS: dict[str, object] = {}
#: the script without the guard that the processes run again, once one of them has ended for it (review R01-26, RF-2)
_UNGUARDED: str | None = None
#: what has gone to the error output already (review R01-26: each text once in a process)
_WARNED: set[str] = set()
#: the environment a process of the pool is created with: one thread of BLAS (decision 18 of spec 012), as OGR FEM2D and
#: OGR InfraBlock do
BLAS_THREADS = {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
_BLAS_LOCK = threading.Lock()
#: how many are inside :func:`one_blas_thread` (two calculations may ask for processes at once), and what the
#: environment held before the first went in
_blas_users = 0
_blas_saved: dict[str, str | None] = {}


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


@contextmanager
def one_blas_thread():
    """:data:`BLAS_THREADS` in this process's environment while it lasts, so that the processes created inside start with
    one thread of BLAS (decision 18 of spec 012); the environment as it was when the last one inside leaves."""

    global _blas_users
    with _BLAS_LOCK:
        if _blas_users == 0:
            _blas_saved.clear()
            _blas_saved.update({key: os.environ.get(key) for key in BLAS_THREADS})
            os.environ.update(BLAS_THREADS)
        _blas_users += 1
    try:
        yield
    finally:
        with _BLAS_LOCK:
            _blas_users -= 1
            if _blas_users == 0:
                for key, value in _blas_saved.items():
                    if value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = value
                _blas_saved.clear()


def _executor(count: int) -> ProcessPoolExecutor:
    global _EXECUTOR, _EXECUTOR_WORKERS
    with _LOCK:
        if _EXECUTOR is None or _EXECUTOR_WORKERS != count:
            if _EXECUTOR is not None:
                _EXECUTOR.shutdown(wait=False, cancel_futures=True)
            import multiprocessing

            _EXECUTOR = ProcessPoolExecutor(count, mp_context=multiprocessing.get_context("spawn"),
                                            initializer=watch_parent)
            _EXECUTOR_WORKERS = count
        return _EXECUTOR


def _let_go(executor: ProcessPoolExecutor) -> None:
    """Forget ``executor``, broken, so that the next calculation opens a new pool (review R01-26, RF-3)."""

    global _EXECUTOR, _EXECUTOR_WORKERS
    with _LOCK:
        if _EXECUTOR is executor:
            _EXECUTOR, _EXECUTOR_WORKERS = None, 0
    executor.shutdown(wait=False, cancel_futures=True)


def shutdown() -> None:
    """Close the pool (at the end of the program, and in the tests that want no process left), and forget the script
    without the guard and what went to the error output (review R01-26)."""

    global _EXECUTOR, _EXECUTOR_WORKERS, _UNGUARDED
    with _LOCK:
        if _EXECUTOR is not None:
            _EXECUTOR.shutdown(wait=True, cancel_futures=True)
        _EXECUTOR, _EXECUTOR_WORKERS = None, 0
        _UNGUARDED = None
        _WARNED.clear()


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


def starting() -> bool:
    """Whether this process is still starting: a process of «spawn» runs the main module of its parent again before it
    takes its work, and the standard library marks it meanwhile (``current_process()._inheriting``, the mark it reads
    itself to refuse to start a process from one that is starting, ``multiprocessing.spawn``). False if it ever stops
    marking it: then the process fails at its own pool, as before review R01-26."""

    return bool(getattr(multiprocessing.current_process(), "_inheriting", False))


def main_script() -> str:
    """What the processes run again when they start: the main module, by its name (``python -m``) or its file, as
    ``multiprocessing.spawn`` takes it; the command line if it has neither."""

    main = sys.modules.get("__main__")
    name = getattr(getattr(main, "__spec__", None), "name", None)
    return name or getattr(main, "__file__", None) or " ".join(sys.argv) or "python"


def processes_notes(data) -> list:
    """What a probabilistic result says of its processes (review R01-26, RF-5): its ``probabilistic.notes`` as
    messages; none for a deterministic result or one written before them."""

    from ogr_suprablock.core.messages import said_of

    found = ((data or {}).get("probabilistic") or {}).get("notes") or []
    return [said_of(note) for note in found]


def _note(notes: list | None, said) -> None:
    """``said`` in ``notes`` (once) and in the error output, once in this process: a ``RuntimeWarning`` that points, from
    Python 3.12, at the line of the script that asked for the calculation (the first outside this program and
    OGR-CoreBlock); before, at the calculation."""

    if notes is not None and all((s.code, s.fields) != (said.code, said.fields) for s in notes):
        notes.append(said)
    text = said.english
    if text in _WARNED:
        return
    _WARNED.add(text)
    if sys.version_info >= (3, 12):
        import ogr_coreblock

        import ogr_suprablock

        skipped = tuple(os.path.dirname(package.__file__) for package in (ogr_suprablock, ogr_coreblock))
        warnings.warn(text, RuntimeWarning, skip_file_prefixes=skipped)
    else:
        warnings.warn(text, RuntimeWarning, stacklevel=3)


def _cause(processes: Sequence, error: BaseException):
    """Why the pool broke: a process ended with :data:`UNGUARDED_EXIT` (the script without the guard, remembered), or
    ``error``. The processes are waited for at most :data:`_ENDED_SECONDS` (the pool ends them itself once broken)."""

    from ogr_suprablock.core.messages import say

    global _UNGUARDED
    end = time.monotonic() + _ENDED_SECONDS
    while True:
        codes = [process.exitcode for process in processes]
        if UNGUARDED_EXIT in codes:
            _UNGUARDED = main_script()
            return say("processes.unguarded", script=_UNGUARDED)
        if all(code is not None for code in codes) or time.monotonic() > end:
            return say("processes.stopped", reason=str(error) or type(error).__name__)
        time.sleep(0.05)


def evaluate(project, analysis: str, names: Sequence[str], values, cancelled: Callable[[], bool] = lambda: False,
             progress: Callable[[int, int], None] | None = None, count: int | None = None,
             notes: list | None = None) -> list:
    """What :func:`run.evaluate_samples` gives for every sample of ``values`` (N, C), in their order; in the pool when
    there are :data:`THRESHOLD` samples or more and more than one process. Raises ``CalculationCancelled`` when
    ``cancelled()`` becomes true; ``progress(done, N)`` after each task (or sample, in series), and whatever it raises
    (the window's Cancel) goes up after the tasks not started are cancelled.

    Review R01-26: the samples the pool does not give back (a process that does not start or stops) are computed here,
    and why goes to ``notes`` (messages, each once) and to the error output; a process still starting ends here with
    :data:`UNGUARDED_EXIT` (see the module)."""

    from ogr_suprablock.core.messages import say
    from ogr_suprablock.core.probabilistic.run import evaluate_samples
    from ogr_suprablock.core.project.compute import CalculationCancelled

    rows = [list(map(float, v)) for v in values]
    total = len(rows)
    count = workers() if count is None else count
    results: dict[int, list] = {}

    def here(starts: Sequence[int]) -> list:
        """The tasks of ``starts`` computed in this process, one sample after another; then everything, in order."""

        done = sum(len(r) for r in results.values())
        for start in starts:
            found = []
            for i in range(start, min(total, start + CHUNK)):
                if cancelled():
                    raise CalculationCancelled()
                found.extend(evaluate_samples(project, analysis, names, [rows[i]], i + 1))
                done += 1
                if progress is not None:
                    progress(done, total)
            results[start] = found
        return [item for start in sorted(results) for item in results[start]]

    starts = list(range(0, total, CHUNK))
    if total < THRESHOLD or count <= 1:
        return here(starts)
    if starting():  # review R01-26, RF-2: a script without the guard, run again by this process: it goes no further
        raise SystemExit(UNGUARDED_EXIT)
    if _UNGUARDED is not None:  # RF-2: its processes would end the same way
        _note(notes, say("processes.unguarded", script=_UNGUARDED))
        return here(starts)
    model = written_model(project)
    futures: dict = {}
    refused: BaseException | None = None
    with one_blas_thread():  # decision 18: the processes are created here, as the tasks are given
        for _ in range(2):  # RF-3: a pool broken since it was last used (a process ended while it waited) is replaced
            executor = _executor(count)
            try:
                futures = {executor.submit(_task, model, analysis, tuple(names), rows[start:start + CHUNK],
                                           start + 1): start for start in starts}
                refused = None
                break
            except BrokenProcessPool as error:
                _let_go(executor)
                refused = error
    if refused is not None:  # a new pool broken at once as well: everything here (RF-1)
        _note(notes, say("processes.stopped", reason=str(refused) or type(refused).__name__))
        return here(starts)
    processes = list(getattr(executor, "_processes", {}).values())
    broken: BaseException | None = None
    pending = set(futures)
    try:
        while pending and broken is None:
            if cancelled():
                raise CalculationCancelled()
            done, pending = wait(pending, timeout=0.2, return_when=FIRST_COMPLETED)
            for future in done:
                try:
                    results[futures[future]] = future.result()
                except BrokenProcessPool as error:  # RF-1: what is left is computed here, below
                    broken = error
            if done and broken is None and progress is not None:
                progress(min(total, sum(len(r) for r in results.values())), total)
    finally:
        for future in pending:
            future.cancel()
    if broken is None:
        return [item for start in sorted(results) for item in results[start]]
    _let_go(executor)
    _note(notes, _cause(processes, broken))
    return here([start for start in starts if start not in results])
