# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 005, RF-16 to RF-18: the planar analysis registered, its orientation definition, version 5 of the
file and the API."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from _fakes import UNIT_KEYS, analyses

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.compute import ANALYSES, compute
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.project.sections import SETTINGS

from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

DATA = Path(__file__).resolve().parent / "data"


def _error(function, *args) -> FieldError:
    try:
        function(*args)
    except FieldError as error:
        return error
    raise AssertionError("accepted")


def _tutorial_1(orientation="true_dip"):
    project = default_project("metric_kpa").with_section("slope", TUTORIAL_1).with_section("joints", TUTORIAL_1_JOINTS)
    settings = replace(project.section("settings"), orientation_definition=orientation)
    return project.with_section("settings", settings)


def test_the_planar_analysis_is_registered_after_the_wedge_with_the_true_dip():
    assert list(ANALYSES)[:2] == ["wedge", "planar"] and ANALYSES["planar"].name == "Planar"
    settings = SETTINGS.default()
    assert dict(settings.analyses)["planar"] is True
    assert settings.orientation_definition == "true_dip"


def test_the_orientation_definition_reads_back_and_a_wrong_one_is_refused_by_its_path():
    value = replace(SETTINGS.default(), orientation_definition="apparent_dip")
    written = SETTINGS.write(value)
    assert written["planar"] == {"orientation_definition": "apparent_dip"}
    assert SETTINGS.read(written, "model.settings") == value
    written["planar"]["orientation_definition"] = "plunge"
    error = _error(SETTINGS.read, written, "model.settings")
    assert error.path == "model.settings.planar.orientation_definition" and error.said.code == "field.choice"
    del written["planar"]
    error = _error(SETTINGS.read, written, "model.settings")
    assert error.path == "model.settings.planar" and error.said.code == "field.missing"


def test_the_orientation_definition_is_in_the_fingerprint_and_moves_the_result():
    """Rule 7: the planar block of tutorial 1 has another FS with the apparent dip (RF-5, RF-6)."""

    true, apparent = _tutorial_1(), _tutorial_1("apparent_dip")
    assert model_fingerprint(true) != model_fingerprint(apparent)
    one = compute(true)["planar"].data
    other = compute(apparent)["planar"].data
    assert other["orientation_definition"] == "apparent_dip" and abs(one["min_fs"] - other["min_fs"]) > 1e-3
    assert one == planar_results(TUTORIAL_1, TUTORIAL_1_JOINTS)
    assert other == planar_results(TUTORIAL_1, TUTORIAL_1_JOINTS, PlanarOptions(orientation="apparent_dip"))


def test_the_files_of_earlier_versions_open_with_the_planar_analysis_and_the_true_dip():
    """RF-18: versions 1 to 4 open converted (the planar analysis active, the true dip); the sample of version
    5 is the conversion of that of version 4 (spec 006 made it convert to version 6 too)."""

    for version in (1, 2, 3, 4):
        loaded = fileformat.from_bytes((DATA / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
        settings = loaded.project.section("settings")
        assert loaded.converted_from == version and dict(settings.analyses) == {"wedge": True, "planar": True,
                                                                                "toppling": True}
        assert settings.orientation_definition == "true_dip"
    with analyses():
        current = (DATA / f"format_v{fileformat.CURRENT_VERSION}.ogrsb").read_bytes()
        assert fileformat.from_bytes((DATA / "format_v5.ogrsb").read_bytes(), UNIT_KEYS).converted_from == 5
        old = fileformat.from_bytes((DATA / "format_v4.ogrsb").read_bytes(), UNIT_KEYS)
        assert fileformat.to_bytes(old.project, old.results, "0.0.0", "0.0.0") == current


def test_a_file_keeps_the_apparent_dip():
    project = _tutorial_1("apparent_dip")
    data = fileformat.to_bytes(project, compute(project), "0.1.0", "0.1.0")
    loaded = fileformat.from_bytes(data, UNIT_KEYS)
    assert loaded.project == project and loaded.results["planar"].is_current(project)
    assert '"orientation_definition": "apparent_dip"' in data.decode("utf-8")


# ------------------------------------------------------------ the API (RF-16, RF-17)


def _workspace():
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace

    workspace = Workspace()
    return workspace, call(workspace, "project_new")["project_id"]


def test_the_api_reads_and_changes_the_orientation_definition_in_one_step():
    from ogr_suprablock.api.ops import call

    workspace, pid = _workspace()
    assert call(workspace, "settings_get", project_id=pid)["orientation_definition"] == "true_dip"
    summary = call(workspace, "settings_set", project_id=pid, orientation_definition="apparent_dip", compute=False)
    document = workspace.get(pid)
    assert document.history.steps() == ["Project settings"]
    assert document.project.section("settings").orientation_definition == "apparent_dip"
    assert "planar" in document.out_of_date()  # the result no longer belongs to the model
    summary = call(workspace, "compute", project_id=pid)
    assert summary["results"]["planar"]["data"]["orientation_definition"] == "apparent_dip"
    call(workspace, "undo", project_id=pid)
    assert workspace.get(pid).project.section("settings").orientation_definition == "true_dip"


def test_the_api_refuses_an_unknown_orientation_definition_and_leaves_the_model():
    from ogr_suprablock.api.ops import call

    workspace, pid = _workspace()
    try:
        call(workspace, "settings_set", project_id=pid, orientation_definition="plunge")
    except FieldError as error:
        assert error.path == "settings.planar.orientation_definition" and error.said.code == "field.choice"
    else:
        raise AssertionError("accepted")
    assert workspace.get(pid).history.steps() == []


def test_the_result_of_the_api_is_that_of_the_core():
    """RF-16: what the API gives is the analysis of the core on the same data."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.core.planar.analysis import options_of

    workspace, pid = _workspace()
    project = workspace.get(pid).project
    data = call(workspace, "project_summary", project_id=pid)["results"]["planar"]["data"]
    assert data == planar_results(project.section("slope"), project.section("joints"),
                                  replace(options_of(project.section("settings")), loads=project.section("loads")))  # R01-25
    assert abs(data["min_fs"] - 1.213) < 0.0005
