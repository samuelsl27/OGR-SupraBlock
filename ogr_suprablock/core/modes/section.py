# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The ``mode_filter`` section of the project (spec 015, RF-16; plan, «Modelo de datos»)::

    {"applied": false, "both": true, "joint_1": true, "joint_2": true, "basal": true, "joint_1_basal": true,
     "joint_2_basal": true, "stable": true, "upslope": true, "lose_contact": true,
     "minimum": {"volume": {"active": false, "value": 0.1}, "weight": {"active": false, "value": 1.0}}}

Its fingerprint is what changes a result: the options it excludes, empty when it is not applied or excludes nothing
(decision 12), and the minimums ticked (review R01-12). The section appeared in format version 14 and its minimum in 19:
a file of an earlier version takes the defaults (``fileformat``). A minimum is a finite number above 0 (m³, kN).
"""

from __future__ import annotations

from typing import Any

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.modes.model import OPTIONS, SIZE_MEASURES, MinimumSize, ModeFilter, SizeLimit, excludes
from ogr_suprablock.core.project.sections import expect_bool, expect_number, expect_object, register

_KEYS = ("applied",) + OPTIONS


def _read_limit(data: Any, path: str) -> SizeLimit:
    given = expect_object(data, path, ("active", "value"))
    value = expect_number(given["value"], f"{path}.value")
    if not value > 0.0:
        raise FieldError("field.positive", f"{path}.value", found=f"{value:g}")
    return SizeLimit(expect_bool(given["active"], f"{path}.active"), value)


def read_minimum(data: Any, path: str) -> MinimumSize:
    given = expect_object(data, path, SIZE_MEASURES)
    return MinimumSize(**{m: _read_limit(given[m], f"{path}.{m}") for m in SIZE_MEASURES})


def write_minimum(value: MinimumSize) -> dict:
    return {m: {"active": bool(value.of(m).active), "value": float(value.of(m).value)} for m in SIZE_MEASURES}


class ModeFilterSection:
    key = "mode_filter"
    since = 14

    def default(self) -> ModeFilter:
        return ModeFilter()

    def read(self, data: Any, path: str) -> ModeFilter:
        given = expect_object(data, path, _KEYS + ("minimum",))
        return ModeFilter(**{key: expect_bool(given[key], f"{path}.{key}") for key in _KEYS},
                          minimum=read_minimum(given["minimum"], f"{path}.minimum"))

    def write(self, value: ModeFilter) -> dict:
        return {**{key: bool(getattr(value, key)) for key in _KEYS}, "minimum": write_minimum(value.minimum)}

    def fingerprint_data(self, value: ModeFilter) -> dict:
        found = excludes(value)
        out: dict = {"excludes": list(found)} if found else {}
        minimum = value.minimum.active()
        if minimum:  # review R01-12: only a minimum ticked changes a result
            out["minimum"] = minimum
        return out


MODE_FILTER = ModeFilterSection()
register(MODE_FILTER)
