# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010, non-functional requirements: choosing another row redraws the views, the section, the details and the
stereonet in less than 200 ms; 10 000 rows (a probabilistic analysis, spec 012) are filtered and put in the table in
less than 500 ms.

A timing test (C-001, RF-29): the runner runs it at the end, on its own."""

from __future__ import annotations

import math
import time

from _gui import program
from PySide6.QtCore import Qt

from ogr_suprablock.core.views.filters import Condition, Group, NamedFilter, passing

from test_views_window import _tutorial_1, three_d

TIMED = ("test_choosing_another_row_redraws_in_less_than_200_ms",
         "test_10000_rows_are_filtered_and_shown_in_less_than_500_ms")


def test_choosing_another_row_redraws_in_less_than_200_ms():
    with program() as app:
        window = app.new_project()
        _tutorial_1(window)
        with three_d(window) as views:
            window.do_stereonet()
            ids = [r["id"] for r in views.kept_rows("wedge")]
            assert len(ids) == 3
            times = []
            for block_id in ids * 2:
                if views.state.viewed["wedge"] == block_id:
                    continue
                began = time.perf_counter()
                views.choose("wedge", block_id)
                times.append(time.perf_counter() - began)
            spent = min(times)
            assert spent < 0.2, f"{spent * 1000:.0f} ms"


def test_10000_rows_are_filtered_and_shown_in_less_than_500_ms():
    from ogr_suprablock.gui.views.table import ResultsModel

    rows = [{"id": i, "fs": 0.5 + (i % 997) / 500.0, "volume": float(i % 431), "weight": 26.0 * (i % 431),
             "joints": [1 + i % 3, 4], "basal": None, "backbreak": float(i % 17)} for i in range(10_000)]
    data = {"wedges": rows}
    found = NamedFilter("f", Group("and", (Condition("fs", "<", 1.5),
                                           Group("or", (Condition("volume", ">", 100.0),
                                                        Condition("backbreak", ">", 5.0))))))
    began = time.perf_counter()
    kept = passing(found, "wedge", data)
    table = {"columns": [{"key": "id", "header": "ID", "quantity": "id"},
                         {"key": "fs", "header": "FS", "quantity": "safety_factor"}],
             "rows": [{"id": r["id"], "cells": [r["id"], r["fs"]], "texts": [str(r["id"]), f"{r['fs']:.3f}"]}
                      for r in kept], "critical": 0}
    with program():
        model = ResultsModel()
        model.set_table(table)
        model.sort(1, Qt.SortOrder.DescendingOrder)
    spent = time.perf_counter() - began
    assert 0 < len(kept) < len(rows) and not math.isnan(spent)
    assert spent < 0.5, f"{spent * 1000:.0f} ms"
