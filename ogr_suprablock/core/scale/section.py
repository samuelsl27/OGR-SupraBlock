# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The ``scale`` section of the project (spec 015, RF-16; plan, «Modelo de datos»)::

    {"wedge": {"trace_length": {"joint_1": {"active": false, "value": 10.0}, "joint_2": …, "tension_crack": …,
                                "basal": …},
               "persistence": {"joint_1": …, "joint_2": …, "tension_crack": …, "basal": …},
               "volume": {"active": false, "value": 100.0}, "weight": {"active": false, "value": 2600.0}},
     "planar": {"persistence": {"joint": …, "tension_crack": …}, "volume": …, "weight": …}}

Values internal (m, m³, kN). Its fingerprint is the limits ticked: a value not ticked changes no result (decision 12).
The section appeared in format version 14: a file of an earlier version takes the default (``fileformat``).
"""

from __future__ import annotations

from typing import Any

from ogr_suprablock.core.project.sections import expect_bool, expect_number, expect_object, register
from ogr_suprablock.core.scale.model import FAILURES, PARAMETERS, FailureScale, Limit, Scale, check_scale


def _read_limit(data: Any, path: str) -> Limit:
    given = expect_object(data, path, ("active", "value"))
    return Limit(expect_bool(given["active"], f"{path}.active"), expect_number(given["value"], f"{path}.value"))


def _groups(analysis: str) -> dict[str, tuple[str, ...]]:
    """The keys of the file of a failure: each measure with its roles (none for the volume and the weight)."""

    out: dict[str, list[str]] = {}
    for key in PARAMETERS[analysis]:
        measure, _, role = key.partition(".")
        out.setdefault(measure, [])
        if role:
            out[measure].append(role)
    return {measure: tuple(roles) for measure, roles in out.items()}


def read_failure(data: Any, path: str, analysis: str) -> FailureScale:
    groups = _groups(analysis)
    given = expect_object(data, path, tuple(groups))
    limits = []
    for measure, roles in groups.items():
        if roles:
            inner = expect_object(given[measure], f"{path}.{measure}", roles)
            limits += [(f"{measure}.{role}", _read_limit(inner[role], f"{path}.{measure}.{role}")) for role in roles]
        else:
            limits.append((measure, _read_limit(given[measure], f"{path}.{measure}")))
    return FailureScale(tuple(limits))


def write_failure(value: FailureScale, analysis: str) -> dict:
    out: dict[str, Any] = {}
    for key, limit in value.limits:
        written = {"active": bool(limit.active), "value": float(limit.value)}
        measure, _, role = key.partition(".")
        if role:
            out.setdefault(measure, {})[role] = written
        else:
            out[measure] = written
    return out


class ScaleSection:
    key = "scale"
    since = 14

    def default(self) -> Scale:
        return Scale()

    def read(self, data: Any, path: str) -> Scale:
        given = expect_object(data, path, FAILURES)
        scale = Scale(**{analysis: read_failure(given[analysis], f"{path}.{analysis}", analysis)
                         for analysis in FAILURES})
        check_scale(scale, path)
        return scale

    def write(self, value: Scale) -> dict:
        return {analysis: write_failure(value.of(analysis), analysis) for analysis in FAILURES}

    def fingerprint_data(self, value: Scale) -> dict:
        found = {analysis: value.of(analysis).active() for analysis in FAILURES}
        return {analysis: limits for analysis, limits in found.items() if limits}


SCALE = ScaleSection()
register(SCALE)
