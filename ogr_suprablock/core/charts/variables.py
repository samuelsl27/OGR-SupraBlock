# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What can be plotted of a result and its value in each row (spec 014, RF-6 to RF-8, RF-13; decision 4).

The variables of a failure are the numeric columns of its table of results (spec 010: the factor of safety and every
datum of the block, without the identifier nor the texts) and, in a probabilistic result, the data sampled (spec 012),
each with its quantity. The value of a row is that of its column: NaN where the row has none (a basal joint force of a
wedge without basal joint) and, for the factor of safety, ∞ where the block is stable without limit or the search of the
toppling stops at its upper limit (``factor`` of spec 012; B11). With a cap (RF-6, spec 012 RF-14), the factors above it
and the infinite ones take the cap.

Units: the values in the internal unit of their quantity (m, m², m³, kN, kPa, kN/m³, degrees; factors without unit).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Mapping, Sequence

import numpy as np

from ogr_suprablock.core.messages import FieldError, Said, Term
from ogr_suprablock.core.probabilistic.summary import factor
from ogr_suprablock.core.views.columns import COLUMNS, Column, Text, value

#: the key of the factor of safety
FS = "fs"
#: the quantities that are not plotted: the identifier and the texts
_NOT_PLOTTED = ("id", "text")
#: the prefix of the key of a datum sampled (as the columns of spec 012)
SAMPLED = "sampled:"


@dataclass(frozen=True)
class Variable:
    """A variable of a chart: ``key`` (a column of spec 010, or ``sampled:<key>``), its ``title`` (an English key of
    ``tr()``; a datum sampled carries the message of its name in ``name``), its ``quantity`` (a name of OGR-CoreBlock
    012, or ``safety_factor``, ``dimensionless``…), the ``power`` of a compound unit (the a of the power curve) and the
    ``column`` that reads it from a row."""

    key: str
    title: str
    quantity: str
    column: Column
    power: float = 1.0
    name: Said | None = None

    @property
    def sampled(self) -> bool:
        return self.key.startswith(SAMPLED)

    def render(self, translate: Callable[[str], str] = lambda text: text) -> str:
        """Its name in the language of ``translate``."""

        return self.name.render(translate) if self.name is not None else translate(self.title)


def _sampled(data: Mapping | None) -> list[Variable]:
    found = (data or {}).get("probabilistic")
    if not found:
        return []
    out = []
    for item in found["variables"]:
        name = item["name"]
        fields = {k: Term(v) if k in name.get("terms", ()) else v for k, v in name["fields"].items()}
        said = Said(name["code"], fields)
        quantity = item["quantity"] or "dimensionless"

        def read(row, _context, key=item["key"]):
            return (row.get("sampled") or {}).get(key)

        key = SAMPLED + item["key"]
        out.append(Variable(key, said.english, quantity, Column(key, said.english, quantity, read),
                            float(item.get("power", 1.0)), said))
    return out


def chart_variables(analysis: str, data: Mapping | None) -> tuple[Variable, ...]:
    """The variables that can be plotted of a result of ``analysis`` (RF-8, decision 4)."""

    columns = [Variable(c.key, c.title, c.quantity, c) for c in COLUMNS[analysis] if c.quantity not in _NOT_PLOTTED]
    return tuple(columns + _sampled(data))


def variable(analysis: str, data: Mapping | None, key: str, path: str = "variable") -> Variable:
    """The variable ``key`` of a result of ``analysis``, or a :class:`FieldError` by its ``path``."""

    found = next((v for v in chart_variables(analysis, data) if v.key == key), None)
    if found is None:
        raise FieldError("charts.unknown_variable", path, analysis=Term(analysis.capitalize()), found=str(key))
    return found


def values(var: Variable, rows: Sequence[Mapping], context: Mapping | None = None, cap: float | None = None) \
        -> np.ndarray:
    """The value of ``var`` in each row: NaN where it has none, ∞ for a factor of safety stable without limit; with
    ``cap`` the factors of safety above it (and the infinite ones) take it (RF-6)."""

    if var.key == FS:
        out = np.array([factor(r) for r in rows], dtype=float)
        if cap is not None:
            out = np.where(np.isnan(out), np.nan, np.minimum(out, float(cap)))
        return out
    found = []
    for row in rows:
        v = value(var.column, row, context or {})
        found.append(np.nan if v is None or isinstance(v, Text) else float(v))
    return np.array(found, dtype=float)
