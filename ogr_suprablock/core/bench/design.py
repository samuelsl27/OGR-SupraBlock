# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The calculation of the bench design of one failure (spec 013, RF-10, RF-14, RF-15, RF-18; plan, «El diseño de banco
va dentro del probabilístico de cada rotura»).

For each bench face angle of the series (and 90°, the reference of the normalized frequency, when the series does not
have it), the model with that dip of the slope face and the bench width of the option (the fixed one, or that of the
inter-ramp angle; an angle not steeper than it is skipped and said) is computed sample by sample with the calculation
of spec 012 (the same samples for every angle: the dip of the face is not a variable while the bench design is on,
decision 15):

1. the **first analysis**, with the persistence given (its spacing and its joints) when it is ticked, and infinite
   joints without it, as the probabilistic analysis of each angle (R01-37): the probabilities, the volume, the
   minimum bench width and the occurrence of each backbreak cell;
2. in the wedge and the planar failure, the **second analysis**, separate from the first (RF-15): large spacing and
   infinite joints, so that nearly every block the geometry admits is formed in its cell, for the probability of
   sliding of each cell.

The toppling has no joint 1 and 2 nor a block with its own backbreak: only the first analysis, swept (decision 9).
Only the counts by angle and by cell are kept (decision 19).
"""

from __future__ import annotations

from dataclasses import replace
from typing import Callable

from ogr_suprablock.core.bench.aggregate import BLOCKS, angle_summary, finish
from ogr_suprablock.core.bench.model import LARGE, VERTICAL, JointLength, angles, bench_width, persistence_on
from ogr_suprablock.core.bench.section import write_persistence
from ogr_suprablock.core.messages import say

_SAME = 1e-9


def angled(project, angle: float, width: float):
    """``project`` with the bench face at ``angle`` and the bench ``width`` behind its crest (RF-10)."""

    slope = project.section("slope")
    face = replace(slope.face, dip=float(angle))
    upper = replace(slope.upper_face, use_default_bench_width=False, bench_width=float(width))
    return project.with_section("slope", replace(slope, face=face, upper_face=upper))


def second(project):
    """``project`` for the second analysis (RF-14, RF-15): large spacing and infinite joints."""

    bench = project.section("bench")
    infinite = replace(bench.persistence, active=True, spacing=LARGE, joint_1=JointLength(False, 25.0, None),
                       joint_2=JointLength(False, 25.0, None))
    return project.with_section("bench", replace(bench, persistence=infinite))


def _series(design) -> list[tuple[float, bool]]:
    found = [(a, True) for a in angles(design)]
    if not any(abs(a - VERTICAL) <= _SAME for a, _ in found):
        found.append((VERTICAL, False))  # the reference of the normalized frequency (RF-11)
    return found


def _rows_and_generated(project, analysis: str, samples, cancelled, progress, count,
                        notes: list | None = None) -> tuple[list, int]:
    """The valid blocks of every sample of ``samples`` on ``project`` and the blocks they tried. The blocks under the
    minimum size are valid blocks that never fail (review R01-12, RF-1): they come among the rows, with their
    ``excluded_by``, whose factor is ∞ for the counts (``probabilistic.summary.factor``). ``notes``: what the processes
    say (review R01-26; ``pool.evaluate``)."""

    from ogr_suprablock.core.probabilistic.pool import evaluate
    from ogr_suprablock.core.probabilistic.variables import sample_project
    from ogr_suprablock.core.project.compute import ANALYSES

    from ogr_suprablock.core.probabilistic.run import tried

    mean = ANALYSES[analysis].compute(sample_project(project, (), ()), cancelled, None)
    attempts = tried(mean, analysis)  # with the blocks the mode filter excludes (spec 015, RF-2)
    found = evaluate(project, analysis, samples.names, samples.values, cancelled, progress, count, notes)
    rows, generated = [], 0
    for sample_rows, excluded, combinations, _ in found:
        rows.extend(sample_rows)
        rows.extend(r for r in excluded if r.get("excluded_by") == "minimum_size")
        generated += attempts if combinations is None else combinations
    return rows, generated


def run_bench(project, analysis: str, cancelled: Callable[[], bool] = lambda: False,
              progress: Callable[[int, int], None] | None = None, count: int | None = None,
              notes: list | None = None) -> dict:
    """The bench design of ``analysis`` for ``project`` (probabilistic, its seed constant, the bench design on).
    ``notes``: what the processes say (review R01-26; ``pool.evaluate``)."""

    from ogr_suprablock.core.probabilistic.variables import draw

    bench = project.section("bench")
    design = bench.design
    settings = project.section("settings")
    design_fs = float(settings.design_fs)
    height = float(project.section("slope").face.height)
    series = _series(design)
    blocks = analysis in BLOCKS
    first_samples = draw(project)
    second_samples = draw(second(project)) if blocks else None
    runs = sum(1 for a, _ in series if bench_width(design, height, a) is not None) * (2 if blocks else 1)
    per_run = len(first_samples.values)
    done = [0]

    def step(found: int, _total: int) -> None:
        if progress is not None:
            progress(min(done[0] + found, runs * per_run), runs * per_run)

    items = []
    for angle, in_series in series:
        width = bench_width(design, height, angle)
        if width is None:
            items.append({"angle": float(angle), "bench_width": None, "in_series": in_series, "normalized": None,
                          "skipped": say("bench.no_bench", angle=f"{angle:g}", ira=f"{design.inter_ramp:g}").as_dict(),
                          "minimum_width": None, "failed": 0})
            continue
        model = angled(project, angle, width)
        rows, generated = _rows_and_generated(model, analysis, first_samples, cancelled, step, count, notes)
        done[0] += per_run
        other = None
        if blocks:
            other = _rows_and_generated(second(model), analysis, second_samples, cancelled, step, count, notes)
            done[0] += per_run
        item = angle_summary(analysis, angle, width, design, design_fs, rows, generated, other)
        item["in_series"] = in_series
        items.append(item)
    found = finish(items, design)
    persistence = bench.persistence
    return {"option": design.option, "threshold": float(design.threshold), "cells": int(design.cells),
            "swelling": float(design.swelling), "repose": float(design.repose),
            "persistence": write_persistence(persistence),
            # R01-37, RF-3: whether the first analysis applied it (a result without this key applied it always)
            "persistence_applied": persistence_on(project), "second": blocks, "angles": items, **found}
