# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The calculation of a probabilistic analysis of one failure (spec 012, RF-7 to RF-12, RF-16; plan, «El anfitrión del
cálculo elige el camino», «Resultado JSON»).

The N samples are drawn (``variables.draw``); each is the deterministic model with its values (``sample_project``),
computed by the same ``compute`` of its failure (specs 004–009) with every combination of joints: the rows of the blocks
it forms are those of the deterministic result of that model, with the number of the sample (``sample``, from 1), the
values sampled (``sampled``) and what the columns of the table read from the slope (``context``: the height, the angle
of the face in section and the unit weight of that sample; decision 11). The row of a toppling joint is kept without its
list of blocks, which :func:`full_row` computes again when that sample is seen (decision 1).

The result has the shape of the deterministic one (the views, the table, the filter and the stereonet of spec 010 read
it as they are), with one row per block sampled, numbered 1…M, and ``probabilistic``: the method, the samples, the seed
used, the variables and their values, the blocks generated, the whole deterministic result of the mean model (the
«mean block», RF-10) and the summary (``summary.summary``). The critical row is the least factor of all the blocks (the
«minimum FS block», RF-16).

A sample whose values the model does not admit (a height of 0, a friction angle of 90°: ``sample_problem``) forms no
block: its combinations count as generated and invalid, as many as the mean model tries.
"""

from __future__ import annotations

import time
from collections import Counter
from typing import Callable, Mapping, Sequence

from ogr_suprablock.core.probabilistic.summary import ROWS_KEY, factor, summary
from ogr_suprablock.core.probabilistic.variables import Samples, draw, sample_problem, sample_project

#: the failures a probabilistic analysis samples (specs 004–006)
FAILURES = tuple(ROWS_KEY)

_PHASE = {"value": ""}


def current_phase() -> str:
    """The failure being sampled (the window's progress says it: RF-8), with ``.bench`` while its bench design is
    computed (spec 013, RF-18); empty when none."""

    return _PHASE["value"]


def chosen_seed(project):
    """``project`` with the seed it is computed with (RF-9, decision 9): its constant seed, or one from the clock
    chosen now, once for the three failures."""

    from dataclasses import replace

    settings = project.section("settings")
    if settings.constant_seed:
        return project
    seed = int(time.time_ns() % 2 ** 31)
    return project.with_section("settings", replace(settings, constant_seed=True, seed=seed))


def _context(project) -> dict:
    from ogr_suprablock.core.views.columns import slope_context

    return slope_context(project)


def tried(data: Mapping, analysis: str) -> int:
    """The combinations a result of ``analysis`` tried: the blocks formed, those the mode filter excluded (spec 015,
    RF-2: generated and invalid) and those that formed none. With a basal joint a combination may form several wedges
    (R03-03): the result says how many it tried."""

    if data.get("combinations") is not None:
        return int(data["combinations"])
    return len(data.get(ROWS_KEY[analysis]) or []) + len(data.get("excluded") or []) + len(data.get("skipped") or [])


def evaluate_samples(project, analysis: str, names: Sequence[str], values: Sequence[Sequence[float]],
                     first: int) -> list[tuple[list[dict], list[dict], int | None, dict | None]]:
    """For each sample of ``values`` (numbered from ``first``): the rows of the blocks it forms, those the mode filter
    excludes (spec 015), the combinations its failure tries (None when its values are not admitted) and why it forms
    none."""

    from ogr_suprablock.core.project.compute import ANALYSES

    compute = ANALYSES[analysis].compute
    key = ROWS_KEY[analysis]
    out = []
    for offset, row_values in enumerate(values):
        sample = sample_project(project, names, row_values)
        problem = sample_problem(sample)
        if problem is not None:
            out.append(([], [], None, problem.as_dict()))
            continue
        data = compute(sample, lambda: False, None)
        sampled = dict(zip(names, map(float, row_values)))
        context = _context(sample)
        kept, excluded = [], []
        for rows, into in ((data.get(key) or [], kept), (data.get("excluded") or [], excluded)):
            for row in rows:
                row = {**row, "sample": first + offset, "sampled": sampled, "context": context}
                if analysis == "toppling":
                    row.pop("blocks", None)  # decision 1: computed again when the sample is seen
                into.append(row)
        out.append((kept, excluded, tried(data, analysis), data.get("reason")))
    return out


def run(project, analysis: str, cancelled: Callable[[], bool] = lambda: False,
        progress: Callable[[int, int], None] | None = None, count: int | None = None) -> dict:
    """The probabilistic result of ``analysis`` for ``project`` (its seed constant: the host of the calculation gives
    the one chosen, :func:`chosen_seed`). ``count``: the processes (``pool.workers()`` by default).

    ``probabilistic.notes``: what the processes said, each once (review R01-26: the samples, or those of the bench
    design, computed in this process, and why); empty when they gave everything back."""

    from ogr_suprablock.core.probabilistic.pool import evaluate
    from ogr_suprablock.core.project.compute import ANALYSES, CalculationCancelled

    _PHASE["value"] = analysis
    notes: list = []
    try:
        samples = draw(project)
        mean_model = sample_project(project, (), ())
        if cancelled():
            raise CalculationCancelled()
        mean = ANALYSES[analysis].compute(mean_model, cancelled, None)
        found = evaluate(project, analysis, samples.names, samples.values, cancelled, progress, count, notes)
        bench = None
        from ogr_suprablock.core.bench.model import design_on

        if design_on(project):  # spec 013, RF-10: the bench design of this failure
            from ogr_suprablock.core.bench.design import run_bench

            _PHASE["value"] = f"{analysis}.bench"
            bench = run_bench(project, analysis, cancelled, progress, count, notes)
    finally:
        _PHASE["value"] = ""
    data = assemble(analysis, mean, samples, found)
    data["probabilistic"]["notes"] = [said.as_dict() for said in notes]
    if bench is not None:
        data["bench"] = bench
    return data


def assemble(analysis: str, mean: Mapping, samples: Samples, found: Sequence) -> dict:
    """The result of :func:`run` from the mean result and what each sample gave."""

    key = ROWS_KEY[analysis]
    attempts = tried(mean, analysis)
    rows, excluded, generated, reasons = [], [], 0, Counter()
    for sample_rows, sample_excluded, combinations, reason in found:
        rows.extend(sample_rows)
        excluded.extend(sample_excluded)
        generated += attempts if combinations is None else combinations
        if not sample_rows and not sample_excluded and reason:
            reasons[(reason["code"], tuple(sorted(reason.get("fields", {}).items())))] += 1
    for number, row in enumerate(rows + excluded, start=1):
        row["id"] = number  # the blocks the mode filter excludes after those it admits (spec 015, decision 9)
    data = {k: v for k, v in mean.items()
            if k not in (key, "skipped", "critical", "min_fs", "reason", "limited", "excluded")}
    data.update({key: rows, "skipped": [], "critical": None, "min_fs": None, "reason": None, "excluded": excluded})
    if analysis == "toppling":
        data["limited"] = None
    if rows:
        lowest = min(factor(r) for r in rows)
        critical = next(r for r in rows if factor(r) <= lowest + 1e-12 * abs(lowest))
        data["critical"], data["min_fs"] = critical["id"], critical.get("fs")
        if analysis == "toppling":
            data["limited"] = critical.get("limited")
    elif excluded:  # spec 015, RF-5: every block formed is excluded by the mode filter (or the minimum size, R01-12)
        from ogr_suprablock.core.modes.filtering import all_excluded

        data["reason"] = all_excluded(excluded).as_dict()
    elif reasons:
        (code, fields), _ = reasons.most_common(1)[0]
        data["reason"] = {"code": code, "message": "", "fields": dict(fields)}
        from ogr_suprablock.core.messages import Said

        data["reason"]["message"] = Said(code, dict(fields)).english
    elif mean.get("reason"):
        data["reason"] = mean["reason"]
    data["probabilistic"] = {
        "method": samples.method, "samples": int(len(samples.values)), "seed": int(samples.seed),
        "generated": int(generated), "variables": [c.as_dict() for c in samples.columns],
        "values": [[float(v) for v in row] for row in samples.values], "mean": dict(mean),
        "no_variables": not samples.columns}
    data["probabilistic"]["summary"] = summary(data, analysis)
    if analysis in ("wedge", "planar"):  # R02-08, RF-1b: of the samples, not those of the mean model
        from ogr_suprablock.core.support.warnings import spot_bolt_warnings

        data["warnings"] = [said.as_dict() for said in spot_bolt_warnings(analysis, data)]
    return data


# ------------------------------------------------------------ a sample seen (RF-16)

_SAMPLES: dict = {}


def sample_model(project, data: Mapping, sample: int):
    """The model of the sample ``sample`` (from 1) of a probabilistic result of ``project``, made again with its values
    (kept for the last few)."""

    from ogr_suprablock.core.project.fingerprint import model_fingerprint

    found = data["probabilistic"]
    key = (model_fingerprint(project), int(found["seed"]), int(sample))
    if key not in _SAMPLES:
        if len(_SAMPLES) >= 16:
            _SAMPLES.pop(next(iter(_SAMPLES)))
        names = [v["key"] for v in found["variables"]]
        _SAMPLES[key] = sample_project(project, names, found["values"][int(sample) - 1])
    return _SAMPLES[key]


def full_row(project, data: Mapping, analysis: str, row: Mapping) -> Mapping:
    """``row`` whole: a toppling joint of a sample with its blocks, computed again on the model of its sample (decision
    1); any other row as it is."""

    if analysis != "toppling" or "blocks" in row or "sample" not in row:
        return row
    from ogr_suprablock.core.project.compute import ANALYSES

    model = sample_model(project, data, row["sample"])
    computed = ANALYSES["toppling"].compute(model, lambda: False, None)
    same = next((r for r in computed.get("orientations") or [] if r.get("joint") == row.get("joint")), None)
    return {**row, "blocks": same.get("blocks", []) if same is not None else []}
