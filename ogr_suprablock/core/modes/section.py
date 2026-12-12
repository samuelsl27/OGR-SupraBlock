# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The ``mode_filter`` section of the project (spec 015, RF-16; plan, «Modelo de datos»)::

    {"applied": false, "both": true, "joint_1": true, "joint_2": true, "basal": true, "joint_1_basal": true,
     "joint_2_basal": true, "stable": true, "upslope": true, "lose_contact": true}

Its fingerprint is what changes a result: the options it excludes, empty when it is not applied or excludes nothing
(decision 12). The section appeared in format version 14: a file of an earlier version takes the default
(``fileformat``).
"""

from __future__ import annotations

from typing import Any

from ogr_suprablock.core.modes.model import OPTIONS, ModeFilter, excludes
from ogr_suprablock.core.project.sections import expect_bool, expect_object, register

_KEYS = ("applied",) + OPTIONS


class ModeFilterSection:
    key = "mode_filter"
    since = 14

    def default(self) -> ModeFilter:
        return ModeFilter()

    def read(self, data: Any, path: str) -> ModeFilter:
        given = expect_object(data, path, _KEYS)
        return ModeFilter(**{key: expect_bool(given[key], f"{path}.{key}") for key in _KEYS})

    def write(self, value: ModeFilter) -> dict:
        return {key: bool(getattr(value, key)) for key in _KEYS}

    def fingerprint_data(self, value: ModeFilter) -> dict:
        found = excludes(value)
        return {"excludes": list(found)} if found else {}


MODE_FILTER = ModeFilterSection()
register(MODE_FILTER)
