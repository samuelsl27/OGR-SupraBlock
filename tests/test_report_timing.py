# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, non-functional requirement: the report of the default project, without figures, is made in less than
3 s: its HTML twice (the second with the pages of the index) and its two layouts, as the report window does.

A timing test (C-001, RF-29): the runner runs it at the end, on its own."""

from __future__ import annotations

import time

from _gui import qapp

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project

TIMED = ("test_the_report_of_the_default_project_takes_less_than_3_s",)


def test_the_report_of_the_default_project_takes_less_than_3_s():
    from ogr_suprablock.gui.report.pages import ReportPages

    qapp()
    workspace = Workspace(auto_compute=True)
    pid = workspace.add(Document(default_project("metric_kpa")))
    call(workspace, "compute", project_id=pid)
    options = workspace.get(pid).project.section("report")
    times = []
    for _ in range(3):
        began = time.perf_counter()
        found = call(workspace, "report_html", project_id=pid)
        pages = ReportPages(found, options)
        found = call(workspace, "report_html", project_id=pid, pages=pages.section_pages())
        pages = ReportPages(found, options)
        assert pages.page_count() >= 3
        times.append(time.perf_counter() - began)
    assert min(times) < 3.0, times
