# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The rules that highlight data in a histogram or a scatter plot (spec 014, RF-4; decision 7).

A rule is a variable, an operator (<, ≤, >, ≥ or a closed range) and a value, or two for the range. A datum is
highlighted when its row meets every rule; a row without the value of a rule (NaN) does not meet it.

Units: the values of a rule in the internal unit of its variable.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np

from ogr_suprablock.core.messages import FieldError

#: the operators, as the file of a request writes them
OPERATORS = ("<", "<=", ">", ">=", "range")
#: how each one is written in a chart
SYMBOLS = {"<": "<", "<=": "≤", ">": ">", ">=": "≥"}


@dataclass(frozen=True)
class Rule:
    variable: str
    operator: str
    value: float
    upper: float | None = None

    def as_dict(self) -> dict:
        return {"variable": self.variable, "operator": self.operator, "value": self.value, "upper": self.upper}


def _number(given, path: str) -> float:
    if isinstance(given, bool) or not isinstance(given, (int, float)):
        raise FieldError("field.type", path, expected="a number", found=type(given).__name__)
    if not math.isfinite(float(given)):
        raise FieldError("field.not_finite", path, found=str(given))
    return float(given)


def read_rule(given: Mapping, path: str) -> Rule:
    """A rule as a request writes it (``variable``, ``operator``, ``value`` and, for a range, ``upper``), checked; an
    error names the field by its ``path``."""

    if not isinstance(given, Mapping):
        raise FieldError("field.type", path, expected="an object", found=type(given).__name__)
    key = given.get("variable")
    if not isinstance(key, str) or not key:
        raise FieldError("field.type", f"{path}.variable", expected="a text", found=type(key).__name__)
    operator = given.get("operator")
    if operator not in OPERATORS:
        raise FieldError("field.choice", f"{path}.operator", found=str(operator), allowed=", ".join(OPERATORS))
    low = _number(given.get("value"), f"{path}.value")
    upper = None
    if operator == "range":
        upper = _number(given.get("upper"), f"{path}.upper")
        if low > upper:
            raise FieldError("charts.range", f"{path}.upper", low=f"{low:g}", found=f"{upper:g}")
    return Rule(key, operator, low, upper)


def meets(rule: Rule, values: np.ndarray) -> np.ndarray:
    """Whether each value meets ``rule`` (NaN never does)."""

    with np.errstate(invalid="ignore"):
        if rule.operator == "<":
            return values < rule.value
        if rule.operator == "<=":
            return values <= rule.value
        if rule.operator == ">":
            return values > rule.value
        if rule.operator == ">=":
            return values >= rule.value
        return (values >= rule.value) & (values <= rule.upper)


def matches(rules: Sequence[Rule], columns: Mapping[str, np.ndarray], count: int) -> np.ndarray:
    """Whether each of the ``count`` rows meets every rule; ``columns`` the values of each variable of the rules."""

    out = np.ones(count, dtype=bool)
    for rule in rules:
        out &= meets(rule, np.asarray(columns[rule.variable], dtype=float))
    return out
