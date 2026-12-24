# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The sweep of a sensitivity analysis (spec 011, RF-7, RF-9 to RF-11, RF-13; plan, «Cada punto es un modelo con el dato
cambiado», «Solo la combinación del bloque», «El sostenimiento se resuelve una vez»).

The range of each variable is divided into the number of intervals; at each of the intervals + 1 values the model
with that datum changed (the project is an immutable value: the one given never changes, RF-13) is computed by the
analysis of the block with the options its ``compute`` gives (the settings, the water, the loads, the support), for the
joints of the block only. The support whose spacing is optimized is resolved once, with the model given, and stays
the same at every point; with a variable of the support (a bolt property, review R01-31, RF-2; the shotcrete or a
pattern, R02-13), each point takes that support with the datum changed.

Each point says its state: ``ok`` with its factor of safety; ``none`` when the block is not formed; ``invalid`` when
the value is outside the range of its datum (an open end, the friction angle at 90°: RF-10); ``stable`` when the block
is stable without limit, or the toppling search stops at its upper limit (spec 006): out of the scale (RF-11, B11).
The values at which a curve crosses the design factor of safety are interpolated linearly between two points with a
value (RF-9); consecutive points at it are a stretch (``stretches``, R02-24, RF-3). The lowest point of each curve is its ``minimum`` (review R01-35, RF-3).

Units: internal, as the analyses.
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Callable, Sequence

from ogr_suprablock.core.messages import FieldError, Term
from ogr_suprablock.core.project.compute import CalculationCancelled
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.sensitivity.rows import (  # noqa: F401  (the rows and their checks are also said from here)
    DEFAULT_INTERVALS,
    FEWEST_INTERVALS,
    MOST_INTERVALS,
    Row,
    check_intervals,
    check_row,
    values,
)
from ogr_suprablock.core.sensitivity.variables import Block, apply, find, variable

#: the states of a point (RF-10, RF-11)
OK, NONE, INVALID, STABLE = "ok", "none", "invalid", "stable"


def _options(project, block: Block, support):
    """The options the ``compute`` of the analysis of ``block`` gives, for its joints only and the support given."""

    settings = project.section("settings")
    common = {"water": project.section("water"), "loads": project.section("loads"), "support": support,
              "bolt_details": False}
    if block.analysis in ("wedge", "planar"):  # spec 015: the mode filter and the scaling act here too (decision 11)
        from ogr_suprablock.core.scale.model import extra_options

        common.update(extra_options(project, block.analysis))
    if block.analysis == "wedge":
        from ogr_suprablock.core.wedge.analysis import options_of

        return replace(options_of(settings), only=(tuple(block.joints),), **common)
    if block.analysis == "planar":
        from ogr_suprablock.core.planar.analysis import options_of

        return replace(options_of(settings), only=(block.joint,), **common)
    from ogr_suprablock.core.toppling.analysis import options_of

    common.pop("bolt_details")  # the toppling gives no bolt one by one
    return replace(options_of(settings), only=(block.joint,), **common)


def _results(project, block: Block, support) -> dict:
    slope, joints = project.section("slope"), project.section("joints")
    options = _options(project, block, support)
    if block.analysis == "wedge":
        from ogr_suprablock.core.wedge.analysis import wedge_results

        return wedge_results(slope, joints, options)
    if block.analysis == "planar":
        from ogr_suprablock.core.planar.analysis import planar_results

        return planar_results(slope, joints, options)
    from ogr_suprablock.core.toppling.analysis import toppling_results

    return toppling_results(slope, joints, options)


def block_row(project, block: Block, support) -> dict | None:
    """The row of ``block`` in the result of its analysis of ``project`` (its joints only, with the options its
    ``compute`` gives and ``support``), None when it is not formed. The search of the critical tension crack reads its
    crack from it (review R01-35)."""

    return find(_results(project, block, support), block)


def evaluate(project, block: Block, support) -> tuple[float | None, str]:
    """The factor of safety of ``block`` in ``project`` and the state of the point."""

    row = block_row(project, block, support)
    if row is None:
        return None, NONE
    fs = row.get("fs")
    if fs is None or not math.isfinite(fs) or row.get("limited") == "upper":
        return None, STABLE
    return float(fs), OK


def _support_at(support, key: str, value: float):
    """The support resolved once (spec 011), with the datum ``key`` at ``value`` when it is one of the support (review
    R01-31, plan, decision 7; R02-13, plan, decision 3)."""

    if not key.startswith(("bolt.", "support.")):
        return support
    from ogr_suprablock.core.support.model import with_support_value

    return with_support_value(support, key, value)


#: two factors of safety this close (relative) are the same: a curve whose points all are has no minimum (R01-35), and a
#: point this close to the design factor is at it (R02-24, RF-3)
FLAT = 1e-9


def stretches(xs: Sequence[float], fs: Sequence[float | None], level: float) -> list[list[float]]:
    """Where a curve is at ``level`` (R02-24, RF-3), each as [first, last] along the sweep: consecutive points at it, or
    a single value (first = last), a point or the linear crossing between two consecutive points (RF-9). At it is within
    :data:`FLAT`: the last figure of a curve that runs along the level goes up and down, and it does not cross it."""

    out: list[list[float]] = []
    running = False  # the point before is at the level
    before: tuple[float, float] | None = None  # the point before, when it has a value off the level
    for x, f in zip(xs, fs):
        x = float(x)
        if f is None:
            running, before = False, None
        elif abs(f - level) <= FLAT * max(1.0, abs(level)):
            if running:
                out[-1][1] = x
            else:
                out.append([x, x])
            running, before = True, None
        else:
            if before is not None and (before[1] - level) * (f - level) < 0.0:
                at = before[0] + (level - before[1]) / (f - before[1]) * (x - before[0])
                out.append([at, at])
            running, before = False, (x, f)
    return out


def crossings(xs: Sequence[float], fs: Sequence[float | None], level: float) -> list[float]:
    """The values at which a curve crosses ``level``: linear between two consecutive points with a value (RF-9), and the
    ends of each stretch at it (:func:`stretches`)."""

    return [x for low, high in stretches(xs, fs, level) for x in ((low,) if low == high else (low, high))]


def lowest(xs: Sequence[float], fs: Sequence[float | None], states: Sequence[str]) -> dict | None:
    """The lowest point of a curve with a value (review R01-35, RF-3): ``{"value", "fs"}``, the first if two are equal;
    None with fewer than two points with a value or when they all are the same factor of safety (a flat curve: none is
    the lowest)."""

    points = [(float(x), float(f)) for x, f, s in zip(xs, fs, states) if s == OK and f is not None]
    if len(points) < 2:
        return None
    least = min(f for _, f in points)
    if max(f for _, f in points) - least <= FLAT * max(1.0, abs(least)):
        return None
    value = next(x for x, f in points if f == least)
    return {"value": value, "fs": least}


def sweep(project, block: Block, rows: Sequence[Row], intervals: int = DEFAULT_INTERVALS,
          cancelled: Callable[[], bool] = lambda: False, progress: Callable[[int, int], None] | None = None,
          translate: Callable[[str], str] = lambda text: text) -> dict:
    """The curves of ``block`` for ``rows`` (RF-7, RF-9 to RF-11). Raises :class:`FieldError` for a bad row and
    :class:`CalculationCancelled` when ``cancelled()`` becomes true (RF-12); ``project`` never changes (RF-13).
    ``translate`` writes the names of the variables (the window gives ``tr``)."""

    from ogr_suprablock.core.support.optimize import resolved_support

    check_intervals(intervals, "intervals")
    if not rows:
        raise FieldError("sensitivity.no_rows", "rows")
    found = []
    for i, row in enumerate(rows):
        check_row(row, f"rows[{i}]")
        var = variable(project, block, row.variable)
        if var is None:
            raise FieldError("sensitivity.no_variable", f"rows[{i}].variable", found=row.variable)
        found.append(var)
    design_fs = float(project.section("settings").design_fs)
    support, _optimization = resolved_support(project, cancelled)
    total, done = len(rows) * (intervals + 1), 0
    curves = []
    for row, var in zip(rows, found):
        xs = values(float(row.start), float(row.stop), intervals)
        fs, states = [], []
        for x in xs:
            if cancelled():
                raise CalculationCancelled()
            if var.valid(x):
                value, state = evaluate(apply(project, var.key, x), block, _support_at(support, var.key, x))
            else:
                value, state = None, INVALID
            fs.append(value)
            states.append(state)
            done += 1
            if progress is not None:
                progress(done, total)
        # the name as a message, with the fields that are texts of the interface: the window writes it again in its
        # language (a chart kept when the language changes)
        name = {**var.name.as_dict(), "terms": sorted(k for k, v in var.name.fields.items() if isinstance(v, Term))}
        curves.append({"variable": var.key, "name": name, "label": var.name.render(translate),
                       "quantity": var.quantity, "power": var.power, "from": float(row.start), "to": float(row.stop),
                       "current": var.current, "values": xs, "fs": fs, "states": states,
                       "crossings": crossings(xs, fs, design_fs),
                       "stretches": stretches(xs, fs, design_fs),  # R02-24, RF-3
                       "minimum": lowest(xs, fs, states),  # review R01-35, RF-3
                       "missing": sum(s in (NONE, INVALID) for s in states),
                       "stable": sum(s == STABLE for s in states)})
    return {"analysis": block.analysis, "block": block.as_dict(), "design_fs": design_fs, "intervals": intervals,
            "model_fingerprint": model_fingerprint(project), "curves": curves}
