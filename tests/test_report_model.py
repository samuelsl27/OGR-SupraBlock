# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, RF-1, RF-18: the ``summary`` and ``report`` sections, their checks, the fingerprints (decision 5) and
format version 15."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from _fakes import UNIT_KEYS, analyses

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.fingerprint import document_fingerprint, model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.report.model import SECTIONS, Comment, ReportOptions
from ogr_suprablock.core.report.section import REPORT
from ogr_suprablock.core.summary.model import Summary
from ogr_suprablock.core.summary.section import SUMMARY

DATA = Path(__file__).resolve().parent / "data"


def _error(section, data, path_end):
    try:
        section.read(data, f"model.{section.key}")
    except FieldError as error:
        assert error.path.endswith(path_end), (error.path, path_end)
        return error.said.code
    raise AssertionError("no error")


def test_the_defaults_and_the_round_trip():
    assert SUMMARY.default() == Summary() and Summary().created == "" and len(Summary().comments) == 5
    options = REPORT.default()
    assert list(options.sections) == list(SECTIONS) and all(options.sections.values())
    assert (options.style, options.page_size, options.table_rows, options.language) == ("sans", "a4", 50, "")
    summary = Summary("Cut 3", "Wedges", "S. Sáez", "UPCT", "2026-12-12T10:30:00", ("one", "", "", "", "ñ"))
    assert SUMMARY.read(SUMMARY.write(summary), "model.summary") == summary
    report = replace(options, sections={**options.sections, "toc": False}, style="serif",
                     comments=(Comment("slope", "Checked on site"),), header="Draft", footer=False,
                     watermark="DRAFT", page_breaks=True, page_size="letter", table_rows=10, language="es",
                     cover_image=False)
    assert REPORT.read(REPORT.write(report), "model.report") == report


def test_each_refusal_names_its_field():
    written = SUMMARY.write(Summary())
    assert _error(SUMMARY, {**written, "comments": ["a"] * 6}, "comments") == "field.count"
    assert _error(SUMMARY, {**written, "created": "yesterday"}, "created") == "summary.date"
    assert _error(SUMMARY, {**written, "author": 3}, "author") == "field.type"
    assert _error(SUMMARY, {**written, "colour": "#ffffff"}, "colour") == "field.unknown"
    report = REPORT.write(ReportOptions())
    assert _error(REPORT, {**report, "sections": {**report["sections"], "index": True}}, "index") == "field.unknown"
    missing = dict(report["sections"])
    del missing["water"]
    assert _error(REPORT, {**report, "sections": missing}, "water") == "field.missing"
    assert _error(REPORT, {**report, "comments": [{"after": "nowhere", "text": ""}]}, "after") == "field.choice"
    assert _error(REPORT, {**report, "style": "gothic"}, "style") == "field.choice"
    assert _error(REPORT, {**report, "page_size": "a3"}, "page_size") == "field.choice"
    assert _error(REPORT, {**report, "language": "fr"}, "language") == "field.choice"
    assert _error(REPORT, {**report, "table_rows": 0}, "table_rows") == "field.between"


def test_they_change_the_document_but_not_the_model():
    project = default_project("metric_kpa")
    changed = project.with_section("summary", Summary(title="Cut 3")).with_section(
        "report", ReportOptions(style="serif"))
    assert model_fingerprint(changed) == model_fingerprint(project)
    assert document_fingerprint(changed) != document_fingerprint(project)


def test_the_files_of_earlier_versions_open_with_the_defaults():
    assert fileformat.CURRENT_VERSION == 25
    with analyses():  # the samples were written with no analysis registered
        for version in range(1, 15):
            loaded = fileformat.from_bytes((DATA / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
            assert loaded.converted_from == version, version
            assert loaded.project.section("summary") == Summary(), version
            assert loaded.project.section("report") == ReportOptions(), version
        current = (DATA / "format_v25.ogrsb").read_bytes()
        assert fileformat.from_bytes(current, UNIT_KEYS).converted_from is None
        fourteen = fileformat.from_bytes((DATA / "format_v14.ogrsb").read_bytes(), UNIT_KEYS)
        assert fileformat.to_bytes(fourteen.project, fourteen.results, "0.0.0", "0.0.0") == current


def test_a_result_of_a_file_of_version_14_stays_current():
    """Decision 5: the two sections stay out of the fingerprint of the model, so the fingerprint a version 14 wrote
    (without them) is the one of the model it opens as."""

    project = default_project("metric_kpa")
    results = compute(project, keys=("wedge",))
    data = json.loads(fileformat.to_bytes(project, results, "0.0.0", "0.0.0").decode("utf-8"))
    data["format_version"] = 14
    del data["model"]["summary"], data["model"]["report"]
    loaded = fileformat.from_bytes(json.dumps(data).encode("utf-8"), UNIT_KEYS)
    assert loaded.converted_from == 14 and loaded.project == project
    assert loaded.results["wedge"].is_current(loaded.project)


def test_the_sections_are_registered_last():
    from ogr_suprablock.core.project.sections import SECTIONS as REGISTERED

    assert list(REGISTERED)[-2:] == ["summary", "report"] and SUMMARY.since == REPORT.since == 15
    assert SUMMARY.results_independent and REPORT.results_independent
