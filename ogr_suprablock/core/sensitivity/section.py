# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The ``sensitivity`` section of the project: the last sensitivity analysis of each failure, to repeat it (spec 011,
RF-15; plan, «Sección `sensitivity`, formato 11»)::

    {"wedge": {"intervals": 100, "rows": [{"variable": "joint.4.cohesion", "from": 0.0, "to": 10.0}]},
     "planar": null, "toppling": null}

The values are internal (kPa, m, degrees). The key of a variable is a text: the file does not ask whether the model
still has it (joint 4 may be deleted); the dialog drops the rows whose variable is gone. Nothing of it changes a result:
its fingerprint of the model is empty; the fingerprint of the document has it (it is saved and undone). The section
appeared in format version 11: a file of an earlier version takes the default (``fileformat``).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from ogr_suprablock.core.messages import TYPE_NAMES, FieldError, Term
from ogr_suprablock.core.project.sections import expect_number, expect_object, expect_text, register
from ogr_suprablock.core.sensitivity.rows import Row, check_intervals, check_row

ANALYSES = ("wedge", "planar", "toppling")


@dataclass(frozen=True)
class Run:
    """The data of a sensitivity analysis: the number of intervals and the rows."""

    intervals: int
    rows: tuple[Row, ...]


@dataclass(frozen=True)
class Sensitivity:
    """The last sensitivity analysis of each failure, None when it has none."""

    wedge: Run | None = None
    planar: Run | None = None
    toppling: Run | None = None

    def run(self, analysis: str) -> Run | None:
        return getattr(self, analysis)

    def with_run(self, analysis: str, run: Run | None) -> "Sensitivity":
        return replace(self, **{analysis: run})


def check_run(run: Run, path: str) -> None:
    check_intervals(run.intervals, f"{path}.intervals")
    if not run.rows:
        raise FieldError("sensitivity.no_rows", f"{path}.rows")
    for i, row in enumerate(run.rows):
        if not row.variable:
            raise FieldError("sensitivity.no_variable", f"{path}.rows[{i}].variable", found="")
        check_row(row, f"{path}.rows[{i}]")


def _read_run(data: Any, path: str) -> Run | None:
    if data is None:
        return None
    given = expect_object(data, path, ("intervals", "rows"))
    rows = given["rows"]
    if not isinstance(rows, list):
        raise FieldError("field.type", f"{path}.rows", expected=Term(TYPE_NAMES[list]), found=type(rows).__name__)
    read = []
    for i, item in enumerate(rows):
        row = expect_object(item, f"{path}.rows[{i}]", ("variable", "from", "to"))
        read.append(Row(expect_text(row["variable"], f"{path}.rows[{i}].variable"),
                        expect_number(row["from"], f"{path}.rows[{i}].from"),
                        expect_number(row["to"], f"{path}.rows[{i}].to")))
    run = Run(given["intervals"], tuple(read))
    check_run(run, path)
    return run


def write_run(run: Run | None) -> dict | None:
    if run is None:
        return None
    return {"intervals": int(run.intervals),
            "rows": [{"variable": r.variable, "from": float(r.start), "to": float(r.stop)} for r in run.rows]}


class SensitivitySection:
    key = "sensitivity"
    since = 11

    def default(self) -> Sensitivity:
        return Sensitivity()

    def read(self, data: Any, path: str) -> Sensitivity:
        given = expect_object(data, path, ANALYSES)
        return Sensitivity(**{a: _read_run(given[a], f"{path}.{a}") for a in ANALYSES})

    def write(self, value: Sensitivity) -> dict:
        return {a: write_run(value.run(a)) for a in ANALYSES}

    def fingerprint_data(self, value: Sensitivity) -> dict:
        return {}


SENSITIVITY = SensitivitySection()
register(SENSITIVITY)
