# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The filters of the results (spec 010, RF-13 to RF-15; plan, «Filtro como árbol»).

A filter is a tree: a :class:`Group` «and» or «or» of :class:`Condition` (a column of :mod:`.columns`, an operator and
a value) and of other groups, as the advanced filter of the help of the program of reference. The field «analysis»
names the failure. A field a failure does not have lets none of its blocks pass (the help: a field that does not apply
matches none). The quick filter is three closed intervals, of the factor of safety, the volume and the weight; the
volume and the weight only for the wedge and the planar failure (RF-13). One filter is applied at a time: a named one
of the project or the quick one. A filter only says which rows are seen: it never computes again, and the probability
of failure does not use it (RF-14).

A filter file, ``.ogrsbfilter``, is JSON: ``{"format": "ogrsbfilter", "format_version": 1, "filter": {...}}``.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from ogr_suprablock.core.messages import TYPE_NAMES, FieldError, ProjectError, Term, say
from ogr_suprablock.core.views.columns import ANALYSES, COLUMNS, Text, column, rows, value

OPERATORS = ("=", "!=", "<", "<=", ">", ">=")
TEXT_OPERATORS = ("=", "!=")
MODES = ("and", "or")
#: the field that names the failure
ANALYSIS_FIELD = "analysis"
FILE_FORMAT = "ogrsbfilter"
FILE_SUFFIX = ".ogrsbfilter"
#: two numbers this close (relative) are equal
_EQUAL = 1e-9


def filter_fields() -> dict[str, str]:
    """Every field a condition may name → its English title, the failure first and then the columns of the three
    failures in their order (a column several failures have is named once)."""

    out = {ANALYSIS_FIELD: "Analysis"}
    for analysis in ANALYSES:
        for col in COLUMNS[analysis]:
            out.setdefault(col.key, col.title)
    return out


def is_text_field(key: str) -> bool:
    if key == ANALYSIS_FIELD:
        return True
    found = [column(a, key) for a in ANALYSES]
    return any(c is not None and c.quantity == "text" for c in found)


@dataclass(frozen=True)
class Condition:
    field: str
    operator: str
    value: Any

    def matches(self, analysis: str, row: Mapping, ctx: Mapping) -> bool:
        if self.field == ANALYSIS_FIELD:
            found: Any = analysis
        else:
            col = column(analysis, self.field)
            if col is None:
                return False
            found = value(col, row, ctx)
            if found is None:
                return False
        if isinstance(found, Text):
            found = found.english()
        if isinstance(found, str):
            same = found == str(self.value)
            return same if self.operator == "=" else (not same if self.operator == "!=" else False)
        number, wanted = float(found), float(self.value)
        if math.isnan(number):
            return False
        equal = number == wanted or (math.isfinite(number) and abs(number - wanted) <= _EQUAL * max(abs(wanted), 1.0))
        return {"=": equal, "!=": not equal, "<": number < wanted and not equal, "<=": number < wanted or equal,
                ">": number > wanted and not equal, ">=": number > wanted or equal}[self.operator]


@dataclass(frozen=True)
class Group:
    mode: str = "and"
    items: tuple = ()

    def matches(self, analysis: str, row: Mapping, ctx: Mapping) -> bool:
        if not self.items:
            return True
        found = (item.matches(analysis, row, ctx) for item in self.items)
        return all(found) if self.mode == "and" else any(found)


@dataclass(frozen=True)
class NamedFilter:
    name: str
    root: Group = Group()

    def matches(self, analysis: str, row: Mapping, ctx: Mapping) -> bool:
        return self.root.matches(analysis, row, ctx)


Interval = tuple  # (low or None, high or None), closed


@dataclass(frozen=True)
class QuickFilter:
    """Closed intervals of the factor of safety, the volume and the weight; None leaves that end open."""

    fs: Interval = (None, None)
    volume: Interval = (None, None)
    weight: Interval = (None, None)

    name = Term("Quick filter")

    def is_empty(self) -> bool:
        return all(end is None for end in (*self.fs, *self.volume, *self.weight))

    def matches(self, analysis: str, row: Mapping, ctx: Mapping) -> bool:
        keys = ("fs",) if analysis == "toppling" else ("fs", "volume", "weight")
        for key in keys:
            low, high = getattr(self, key)
            if low is None and high is None:
                continue
            found = value(column(analysis, key), row, ctx)
            if found is None:
                return False
            found = float(found)
            if (low is not None and found < low) or (high is not None and found > high):
                return False
        return True


def passing(active, analysis: str, data: Mapping | None, ctx: Mapping | None = None) -> list[Mapping]:
    """The rows of a result that ``active`` lets pass (all of them without a filter)."""

    found = rows(analysis, data)
    if active is None:
        return found
    return [row for row in found if active.matches(analysis, row, ctx or {})]


def counts(active, results: Mapping[str, Mapping | None], ctx: Mapping | None = None) -> dict[str, tuple[int, int]]:
    """failure → (rows that pass, rows) for the editor of filters (RF-13: «Matching blocks»)."""

    return {analysis: (len(passing(active, analysis, data, ctx)), len(rows(analysis, data)))
            for analysis, data in results.items()}


# ------------------------------------------------------------ writing and reading


def write_item(item) -> dict:
    if isinstance(item, Condition):
        return {"field": item.field, "operator": item.operator, "value": item.value}
    return {"mode": item.mode, "items": [write_item(i) for i in item.items]}


def write_filter(found: NamedFilter) -> dict:
    return {"name": found.name, "root": write_item(found.root)}


def write_quick(quick: QuickFilter | None):
    if quick is None:
        return None
    return {"fs": list(quick.fs), "volume": list(quick.volume), "weight": list(quick.weight)}


def _number(data: Any, path: str) -> float:
    if isinstance(data, bool) or not isinstance(data, (int, float)):
        raise FieldError("field.type", path, expected=Term(TYPE_NAMES[float]), found=str(data))
    if isinstance(data, float) and math.isnan(data):
        raise FieldError("field.not_finite", path, found=str(data))
    return float(data)


def _object(data: Any, path: str, keys: tuple[str, ...]) -> dict:
    if not isinstance(data, dict):
        raise FieldError("field.type", path, expected=Term(TYPE_NAMES[dict]), found=type(data).__name__)
    for key in data:
        if key not in keys:
            raise FieldError("field.unknown", f"{path}.{key}")
    for key in keys:
        if key not in data:
            raise FieldError("field.missing", f"{path}.{key}")
    return data


def read_item(data: Any, path: str):
    if isinstance(data, dict) and "mode" in data:
        data = _object(data, path, ("mode", "items"))
        if data["mode"] not in MODES:
            raise FieldError("field.choice", f"{path}.mode", found=str(data["mode"]), allowed=", ".join(MODES))
        if not isinstance(data["items"], list):
            raise FieldError("field.type", f"{path}.items", expected=Term(TYPE_NAMES[list]),
                             found=type(data["items"]).__name__)
        return Group(data["mode"], tuple(read_item(item, f"{path}.items[{i}]") for i, item in enumerate(data["items"])))
    data = _object(data, path, ("field", "operator", "value"))
    field_ = data["field"]
    if field_ not in filter_fields():
        raise FieldError("views.unknown_field", f"{path}.field", found=str(field_))
    operator = data["operator"]
    if operator not in OPERATORS:
        raise FieldError("field.choice", f"{path}.operator", found=str(operator), allowed=", ".join(OPERATORS))
    if is_text_field(field_):
        if operator not in TEXT_OPERATORS:
            raise FieldError("views.text_operator", f"{path}.operator", found=operator)
        if not isinstance(data["value"], str):
            raise FieldError("field.type", f"{path}.value", expected=Term(TYPE_NAMES[str]), found=str(data["value"]))
        if field_ == ANALYSIS_FIELD and data["value"] not in ANALYSES:
            raise FieldError("field.choice", f"{path}.value", found=data["value"], allowed=", ".join(ANALYSES))
        return Condition(field_, operator, data["value"])
    return Condition(field_, operator, _number(data["value"], f"{path}.value"))


def read_filter(data: Any, path: str) -> NamedFilter:
    data = _object(data, path, ("name", "root"))
    if not isinstance(data["name"], str) or not data["name"].strip():
        raise FieldError("views.filter_name", f"{path}.name")
    root = read_item(data["root"], f"{path}.root")
    if not isinstance(root, Group):
        root = Group("and", (root,))
    return NamedFilter(data["name"].strip(), root)


def read_quick(data: Any, path: str) -> QuickFilter | None:
    if data is None:
        return None
    data = _object(data, path, ("fs", "volume", "weight"))
    ends = {}
    for key in ("fs", "volume", "weight"):
        pair = data[key]
        if not isinstance(pair, list) or len(pair) != 2:
            raise FieldError("field.count", f"{path}.{key}", count=2, found=str(pair))
        ends[key] = tuple(None if v is None else _number(v, f"{path}.{key}[{i}]") for i, v in enumerate(pair))
    return QuickFilter(**ends)


def check_names(filters: Iterable[NamedFilter], path: str) -> None:
    seen = set()
    for i, found in enumerate(filters):
        if not found.name.strip():
            raise FieldError("views.filter_name", f"{path}[{i}].name")
        if found.name in seen:
            raise FieldError("views.filter_repeated", f"{path}[{i}].name", name=found.name)
        seen.add(found.name)


def filter_file(found: NamedFilter) -> bytes:
    """The bytes of a ``.ogrsbfilter`` with one filter (RF-13)."""

    document = {"format": FILE_FORMAT, "format_version": 1, "filter": write_filter(found)}
    return (json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def read_filter_file(data: bytes, name: str) -> NamedFilter:
    """The filter of the bytes of a ``.ogrsbfilter``; a file that is not one says so (and why, by its path)."""

    try:
        document = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise ProjectError(say("views.not_a_filter", name=name)) from None
    if not isinstance(document, dict) or document.get("format") != FILE_FORMAT:
        raise ProjectError(say("views.not_a_filter", name=name))
    if document.get("format_version") != 1:
        raise ProjectError(say("file.newer", found=document.get("format_version"), current=1))
    return read_filter(document.get("filter"), "filter")
