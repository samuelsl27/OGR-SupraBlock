# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The rows of a sensitivity analysis, their checks and their values (spec 011, RF-3, RF-7): what the sweep and the
section of the project share, with nothing of the calculation imported (the section is registered while the model is
being imported)."""

from __future__ import annotations

import math
from dataclasses import dataclass

from ogr_suprablock.core.messages import FieldError

#: the number of intervals (RF-3)
FEWEST_INTERVALS, MOST_INTERVALS = 1, 1000
DEFAULT_INTERVALS = 100


@dataclass(frozen=True)
class Row:
    """A variable of a sweep and its range, internal units (``start`` may be greater than ``stop``)."""

    variable: str
    start: float
    stop: float


def values(start: float, stop: float, intervals: int) -> list[float]:
    """The intervals + 1 values from ``start`` to ``stop``, both ends exact (RF-7)."""

    return [start + (stop - start) * i / intervals if i < intervals else stop for i in range(intervals + 1)]


def check_intervals(intervals, path: str) -> int:
    if isinstance(intervals, bool) or not isinstance(intervals, int) or \
            not FEWEST_INTERVALS <= intervals <= MOST_INTERVALS:
        raise FieldError("sensitivity.intervals", path, found=f"{intervals}")
    return intervals


def check_row(row: Row, path: str) -> None:
    """«From» and «to» finite and different (RF-3)."""

    for name, value in (("from", row.start), ("to", row.stop)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise FieldError("field.not_finite", f"{path}.{name}", found=f"{value}")
    if row.start == row.stop:
        raise FieldError("sensitivity.same_ends", path)
