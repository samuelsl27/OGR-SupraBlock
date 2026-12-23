# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The ``views`` section of the project (spec 010, RF-30; plan, «Sección `views` del proyecto, formato 10»)::

    {"columns": {"wedge": [keys…], "planar": […], "toppling": […]},
     "filters": [{"name", "root": {"mode", "items": […]}}, …],
     "applied": "name" or "",
     "quick": null or {"fs": [low, high], "volume": […], "weight": […]},
     "display": {"decimals", "colours", "view3d", "view2d", "results", "contours", "stereonet", "data_tips"}}

Nothing of it changes a result: its fingerprint of the model is empty, so a change of the views leaves every result
current; the fingerprint of the document has it (it is saved and undone). The section appeared in format version
10: a file of an earlier version takes the defaults (``fileformat``).
"""

from __future__ import annotations

from typing import Any

from ogr_suprablock.core.messages import TYPE_NAMES, FieldError, Term
from ogr_suprablock.core.project.sections import expect_object, expect_text, register
from ogr_suprablock.core.views.columns import ANALYSES
from ogr_suprablock.core.views.filters import read_filter, read_quick, write_filter, write_quick
from ogr_suprablock.core.views.model import Views, check_views, read_display, thaw


class ViewsSection:
    key = "views"
    since = 10

    def default(self) -> Views:
        return Views()

    def read(self, data: Any, path: str) -> Views:
        given = expect_object(data, path, ("columns", "filters", "applied", "quick", "display"))
        columns = expect_object(given["columns"], f"{path}.columns", ANALYSES)
        read_columns = {}
        for analysis in ANALYSES:
            keys = columns[analysis]
            if not isinstance(keys, list):
                raise FieldError("field.type", f"{path}.columns.{analysis}", expected=Term(TYPE_NAMES[list]),
                                 found=type(keys).__name__)
            read_columns[analysis] = tuple(expect_text(k, f"{path}.columns.{analysis}[{i}]")
                                           for i, k in enumerate(keys))
        if not isinstance(given["filters"], list):
            raise FieldError("field.type", f"{path}.filters", expected=Term(TYPE_NAMES[list]),
                             found=type(given["filters"]).__name__)
        filters = tuple(read_filter(f, f"{path}.filters[{i}]") for i, f in enumerate(given["filters"]))
        views = Views(read_columns, filters, expect_text(given["applied"], f"{path}.applied"),
                      read_quick(given["quick"], f"{path}.quick"), read_display(given["display"], f"{path}.display"))
        check_views(views, path)
        return views

    def write(self, value: Views) -> dict:
        return {"columns": {a: list(value.columns[a]) for a in ANALYSES},
                "filters": [write_filter(f) for f in value.filters],
                "applied": value.applied, "quick": write_quick(value.quick), "display": thaw(value.display)}

    def fingerprint_data(self, value: Views) -> dict:
        return {}


VIEWS = ViewsSection()
register(VIEWS)
