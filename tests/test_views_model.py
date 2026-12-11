# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010, RF-23 and RF-30: the ``views`` section of the project, its display options and format version 10."""

from __future__ import annotations

import dataclasses
from pathlib import Path

from _fakes import UNIT_KEYS, analyses
from ogr_coreblock.units.display import Decimals

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.fingerprint import document_fingerprint, model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.project.sections import SECTIONS
from ogr_suprablock.core.views.filters import Condition, Group, NamedFilter, QuickFilter
from ogr_suprablock.core.views.model import DECIMALS, Views, default_display, display_copy
from ogr_suprablock.core.views.section import VIEWS

DATA = Path(__file__).resolve().parent / "data"


def _some() -> Views:
    display = default_display()
    display["decimals"]["safety_factor"] = 4
    display["colours"]["block"] = "#123456"
    display["view2d"]["force_scale"] = 2.0
    display["contours"] = {"palette": "Turbo", "intervals": 8}
    return Views({"wedge": ("id", "fs"), "planar": ("id",), "toppling": ("fs", "id")},
                 (NamedFilter("FS < 1", Group("and", (Condition("fs", "<", 1.0),))),), "FS < 1", None, display)


def test_the_decimals_are_those_of_ogr_coreblock_012():
    assert DECIMALS == {f.name: f.default for f in dataclasses.fields(Decimals)}


def test_the_section_is_registered_last_and_reads_back():
    assert list(SECTIONS)[-2:] == ["views", "sensitivity"] and VIEWS.since == 10  # spec 011 adds «sensitivity»
    some = _some()
    assert VIEWS.read(VIEWS.write(some), "model.views") == some
    assert VIEWS.read(VIEWS.write(Views()), "model.views") == Views()
    quick = dataclasses.replace(Views(), quick=QuickFilter(fs=(None, 1.0)))
    assert VIEWS.read(VIEWS.write(quick), "model.views").active_filter() == QuickFilter(fs=(None, 1.0))
    assert some.active_filter().name == "FS < 1" and Views().active_filter() is None


def test_a_bad_value_is_refused_by_its_path():
    def refused(change, code, where):
        written = VIEWS.write(Views())
        change(written)
        try:
            VIEWS.read(written, "model.views")
        except FieldError as error:
            assert error.said.code == code, (error.said.code, error.path)
            assert error.path.endswith(where), error.path
            return
        raise AssertionError("not refused")

    refused(lambda w: w["display"]["decimals"].update(length=9), "field.between", "decimals.length")
    refused(lambda w: w["display"]["colours"].update(block="orange"), "field.colour", "colours.block")
    refused(lambda w: w["display"]["view2d"].update(force_scale=0.0), "field.between", "view2d.force_scale")
    refused(lambda w: w["display"]["view3d"].update(edges=1), "field.type", "view3d.edges")
    refused(lambda w: w["display"].update(data_tips="all"), "field.choice", "data_tips")
    refused(lambda w: w["columns"].update(wedge=["id", "colour"]), "views.unknown_column", "columns.wedge[1]")
    refused(lambda w: w["columns"].update(planar=[]), "views.no_columns", "columns.planar")
    refused(lambda w: w.update(applied="nothing"), "views.no_filter", "applied")
    refused(lambda w: w["display"]["view3d"].update(shine=True), "field.unknown", "view3d.shine")


def test_the_views_never_leave_a_result_out_of_date_but_are_saved():
    project = default_project("metric_kpa")
    changed = project.with_section("views", _some())
    assert model_fingerprint(changed) == model_fingerprint(project)
    assert document_fingerprint(changed) != document_fingerprint(project)


def test_the_files_of_earlier_versions_open_with_the_default_views():
    assert fileformat.CURRENT_VERSION == 12  # spec 011 adds the sensitivity analyses after the views
    with analyses():  # the samples were written with no analysis registered
        for version in range(1, 11):
            loaded = fileformat.from_bytes((DATA / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
            assert loaded.converted_from == version and loaded.project.section("views") == Views(), version
        current = (DATA / "format_v12.ogrsb").read_bytes()
        assert fileformat.from_bytes(current, UNIT_KEYS).converted_from is None
        nine = fileformat.from_bytes((DATA / "format_v9.ogrsb").read_bytes(), UNIT_KEYS)
        assert fileformat.to_bytes(nine.project, nine.results, "0.0.0", "0.0.0") == current


def test_a_copy_of_the_display_options_is_plain_and_does_not_touch_the_project():
    views = Views()
    copy = display_copy(views)
    copy["colours"]["block"] = "#000000"
    assert views.colour("block") == "#ff8c00" and views.option("view2d", "dimensions") is True
