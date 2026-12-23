# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 006, RF-1, RF-2, RF-22: the toppling analysis registered, its block generation, version 6 of the
file and the API."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from _fakes import UNIT_KEYS, analyses

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.compute import ANALYSES, compute
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.project.sections import SETTINGS
from ogr_suprablock.core.toppling.analysis import TopplingOptions, options_of, toppling_results

from test_toppling_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

DATA = Path(__file__).resolve().parent / "data"
ALL = {"wedge": True, "planar": True, "toppling": True}


def _error(function, *args) -> FieldError:
    try:
        function(*args)
    except FieldError as error:
        return error
    raise AssertionError("accepted")


def _tutorial_1(generation="equal_area"):
    project = default_project("metric_kpa").with_section("slope", TUTORIAL_1).with_section("joints", TUTORIAL_1_JOINTS)
    settings = replace(project.section("settings"), block_generation=generation)
    return project.with_section("settings", settings)


def test_the_toppling_analysis_is_registered_after_the_planar_with_the_equal_area():
    assert list(ANALYSES) == ["wedge", "planar", "toppling"] and ANALYSES["toppling"].name == "Toppling"
    settings = SETTINGS.default()
    assert dict(settings.analyses) == ALL and settings.block_generation == "equal_area"


def test_the_block_generation_reads_back_and_a_wrong_one_is_refused_by_its_path():
    value = replace(SETTINGS.default(), block_generation="goodman_bray")
    written = SETTINGS.write(value)
    assert written["toppling"] == {"block_generation": "goodman_bray", "toppling_model": "block",  # spec 018
                                   "bolt_force_couple": False, "bolt_tension_only": False}  # spec 009
    assert SETTINGS.read(written, "model.settings") == value
    written["toppling"]["block_generation"] = "random"
    error = _error(SETTINGS.read, written, "model.settings")
    assert error.path == "model.settings.toppling.block_generation" and error.said.code == "field.choice"
    del written["toppling"]
    error = _error(SETTINGS.read, written, "model.settings")
    assert error.path == "model.settings.toppling" and error.said.code == "field.missing"


def test_the_block_generation_is_in_the_fingerprint_and_moves_the_result():
    """Rule 7: tutorial 1 has another FS with the generation of Goodman and Bray (RF-7, RF-8)."""

    equal, goodman = _tutorial_1(), _tutorial_1("goodman_bray")
    assert model_fingerprint(equal) != model_fingerprint(goodman)
    one = compute(equal)["toppling"].data
    other = compute(goodman)["toppling"].data
    assert other["generation"] == "goodman_bray" and abs(one["min_fs"] - other["min_fs"]) > 1e-3
    assert one == toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS)
    assert other == toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS, TopplingOptions(generation="goodman_bray"))


def test_the_files_of_earlier_versions_open_with_the_toppling_analysis_and_the_equal_area():
    """RF-2: versions 1 to 5 open converted (the toppling analysis active, equal area); version 6 keeps them, and
    it is the conversion of the sample of version 5 (spec 007 made version 7 the current one: both are converted
    to the same file)."""

    for version in (1, 2, 3, 4, 5):
        loaded = fileformat.from_bytes((DATA / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
        settings = loaded.project.section("settings")
        assert loaded.converted_from == version and dict(settings.analyses) == ALL
        assert settings.block_generation == "equal_area"
    with analyses():
        six = fileformat.from_bytes((DATA / "format_v6.ogrsb").read_bytes(), UNIT_KEYS)
        assert six.converted_from == 6 and six.project.section("settings").block_generation == "equal_area"
        old = fileformat.from_bytes((DATA / "format_v5.ogrsb").read_bytes(), UNIT_KEYS)
        assert fileformat.to_bytes(old.project, old.results, "0.0.0", "0.0.0") == \
            fileformat.to_bytes(six.project, six.results, "0.0.0", "0.0.0")


def test_a_file_keeps_the_generation_of_goodman_and_bray_and_its_result():
    project = _tutorial_1("goodman_bray")
    data = fileformat.to_bytes(project, compute(project), "0.1.0", "0.1.0")
    loaded = fileformat.from_bytes(data, UNIT_KEYS)
    assert loaded.project == project and loaded.results["toppling"].is_current(project)
    assert loaded.results["toppling"].data == compute(project)["toppling"].data
    assert '"block_generation": "goodman_bray"' in data.decode("utf-8")


# ------------------------------------------------------------ the API (RF-1, RF-22)


def _workspace():
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace

    workspace = Workspace()
    return workspace, call(workspace, "project_new")["project_id"]


def test_the_api_reads_and_changes_the_block_generation_in_one_step():
    from ogr_suprablock.api.ops import call

    workspace, pid = _workspace()
    assert call(workspace, "settings_get", project_id=pid)["block_generation"] == "equal_area"
    call(workspace, "settings_set", project_id=pid, block_generation="goodman_bray", compute=False)
    document = workspace.get(pid)
    assert document.history.steps() == ["Project settings"]
    assert document.project.section("settings").block_generation == "goodman_bray"
    assert "toppling" in document.out_of_date()  # the result no longer belongs to the model
    summary = call(workspace, "compute", project_id=pid)
    assert summary["results"]["toppling"]["data"]["generation"] == "goodman_bray"
    call(workspace, "undo", project_id=pid)
    assert workspace.get(pid).project.section("settings").block_generation == "equal_area"


def test_the_api_refuses_an_unknown_block_generation_and_leaves_the_model():
    from ogr_suprablock.api.ops import call

    workspace, pid = _workspace()
    try:
        call(workspace, "settings_set", project_id=pid, block_generation="random")
    except FieldError as error:
        assert error.path == "settings.toppling.block_generation" and error.said.code == "field.choice"
    else:
        raise AssertionError("accepted")
    assert workspace.get(pid).history.steps() == []


def test_the_result_of_the_api_is_that_of_the_core():
    """RF-22: what the API gives is the analysis of the core on the same data: the default project, FS 0.85."""

    from ogr_suprablock.api.ops import call

    workspace, pid = _workspace()
    project = workspace.get(pid).project
    data = call(workspace, "project_summary", project_id=pid)["results"]["toppling"]["data"]
    assert data == toppling_results(project.section("slope"), project.section("joints"),
                                    replace(options_of(project.section("settings")), loads=project.section("loads")))  # R01-25
    assert abs(data["min_fs"] - 0.85) < 0.005
