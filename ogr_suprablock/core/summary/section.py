# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The ``summary`` section of the project (spec 016, RF-1; plan, «Modelo de datos»)::

    {"title": "", "analysis": "", "author": "", "company": "", "created": "2026-12-12T10:30:00",
     "comments": ["", "", "", "", ""]}

It changes no result: it stays out of the fingerprint of the model altogether (``results_independent``, decision 5),
so that a file of version 14 keeps its results current. The section appeared in format version 15: a file of an
earlier version takes the default, without a date (``fileformat``).
"""

from __future__ import annotations

from typing import Any

from ogr_suprablock.core.messages import TYPE_NAMES, FieldError, Term
from ogr_suprablock.core.project.sections import _type_name, expect_object, expect_text, register
from ogr_suprablock.core.summary.model import COMMENT_LINES, TEXT_FIELDS, Summary, check_summary

_KEYS = TEXT_FIELDS + ("created", "comments")


class SummarySection:
    key = "summary"
    since = 15
    #: it changes no result: out of the fingerprint of the model (decision 5)
    results_independent = True

    def default(self) -> Summary:
        return Summary()

    def read(self, data: Any, path: str) -> Summary:
        given = expect_object(data, path, _KEYS)
        comments = given["comments"]
        if not isinstance(comments, list):
            raise FieldError("field.type", f"{path}.comments", expected=Term(TYPE_NAMES[list]),
                             found=_type_name(comments))
        if len(comments) != COMMENT_LINES:
            raise FieldError("field.count", f"{path}.comments", count=COMMENT_LINES, found=len(comments))
        summary = Summary(**{key: expect_text(given[key], f"{path}.{key}") for key in TEXT_FIELDS + ("created",)},
                          comments=tuple(expect_text(c, f"{path}.comments[{i}]") for i, c in enumerate(comments)))
        check_summary(summary, path)
        return summary

    def write(self, value: Summary) -> dict:
        return {**{key: getattr(value, key) for key in TEXT_FIELDS}, "created": value.created,
                "comments": list(value.comments)}

    def fingerprint_data(self, value: Summary) -> dict:
        return {}


SUMMARY = SummarySection()
register(SUMMARY)
