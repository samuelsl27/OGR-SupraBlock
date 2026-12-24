# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-5, RF-12, RF-13, RF-26, RF-35: the API without a window."""

from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import replace
from pathlib import Path

from _fakes import CALLS, PLANAR, WEDGE, analyses

from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import FieldError, ProjectError


def _error(fn, **arguments) -> ProjectError:
    try:
        fn(**arguments)
    except ProjectError as error:
        return error
    raise AssertionError("no error")


def _folder() -> Path:
    return Path(tempfile.mkdtemp(prefix="ogr-suprablock-api-"))


def test_the_table_has_every_operation_of_spec_001():
    spec_001 = {"project_new", "project_open", "project_save", "project_close", "project_validate",
                "project_summary", "settings_get", "settings_set", "compute", "history", "history_go_to", "undo",
                "redo"}
    spec_002 = {"slope_get", "slope_geometry_set", "slope_properties_set"}
    spec_003 = {"joints_get", "joint_orientations_set", "joint_properties_set", "joint_orientation_set",
                "joints_import"}
    spec_007 = {"water_get", "phreatic_surface_set", "phreatic_surface_delete", "water_pressure"}
    spec_008 = {"loads_get", "pressure_loads_set", "seismic_load_set", "point_loads_set", "force_application_set"}
    spec_009 = {"support_get", "bolt_properties_set", "bolt_patterns_set", "spot_bolts_set", "shotcrete_set"}
    spec_010 = {"results_table", "results_export", "result_details", "toppling_blocks", "toppling_blocks_export",
                "block_view", "views_get", "filter_counts", "table_columns_set", "result_filters_set",
                "result_filter_apply", "quick_filter_apply", "result_filter_export", "result_filter_import",
                "display_options_set"}
    spec_011 = {"sensitivity_variables", "sensitivity_run", "sensitivity_table", "sensitivity_export"}
    spec_012 = {"random_variables", "probabilistic_summary", "probabilistic_sample"}
    spec_013 = {"bench_get", "bench_set", "bench_table"}
    spec_014 = {"chart_variables", "chart_histogram", "chart_scatter", "chart_cumulative", "chart_bench", "chart_table",
                "chart_export"}
    spec_015 = {"mode_filter_get", "mode_filter_set", "scale_get", "scale_set"}
    spec_016 = {"summary_get", "summary_set", "report_options_get", "report_options_set", "report_html", "report_save",
                "geometry_export"}
    spec_017 = {"project_list", "units_convert", "batch_run"}
    review_r01_35 = {"critical_crack"}
    review_r02_12 = {"block_bolts", "block_bolts_export"}
    review_r02_22 = {"example_list", "example_open"}
    review_r02_25 = {"report_image_add", "report_image_delete"}
    assert set(OPERATIONS) == spec_001 | spec_002 | spec_003 | spec_007 | spec_008 | spec_009 | spec_010 | spec_011 | \
        spec_012 | spec_013 | spec_014 | spec_015 | spec_016 | spec_017 | review_r01_35 | review_r02_12 | review_r02_22 | \
        review_r02_25
    assert _error(call, workspace=Workspace(), name="explode").said.code == "api.unknown_operation"


def test_a_new_project_is_the_default_one_computed():
    with analyses(WEDGE, PLANAR):
        workspace = Workspace()
        new = call(workspace, "project_new")
        assert new["units"] == "metric_kpa" and new["analyses"] == {"wedge": True, "planar": True}
        assert {k: v["state"] for k, v in new["results"].items()} == {"wedge": "current", "planar": "current"}
        assert not new["modified"] and new["path"] is None and new["undo"] is None
        later = call(Workspace(auto_compute=False), "project_new")
        assert later["out_of_date"] == ["wedge", "planar"]


def test_the_users_defaults_are_used_but_not_the_ones_this_version_does_not_know():
    with analyses(WEDGE, PLANAR):
        mine = {"units": "imperial_psf", "settings": {"analyses": {"wedge": True, "planar": False}}}
        new = call(Workspace(), "project_new", defaults=mine)
        assert new["units"] == "imperial_psf" and new["analyses"] == {"wedge": True, "planar": False}
        odd = call(Workspace(), "project_new", defaults={"units": "cubits"})
        assert odd["units"] == "metric_kpa"


def test_settings_save_open_and_a_file_already_open():
    folder = _folder()
    try:
        with analyses(WEDGE, PLANAR):
            workspace = Workspace()
            pid = call(workspace, "project_new")["project_id"]
            changed = call(workspace, "settings_set", project_id=pid, units="imperial_ksf", analyses={"planar": False})
            assert changed["modified"] and changed["undo"] == "Project settings"
            assert call(workspace, "settings_get", project_id=pid)["unit_list"][0] == ("Length", "ft")
            path = folder / "talud.ogrsb"
            saved = call(workspace, "project_save", project_id=pid, path=str(path))
            assert not saved["modified"] and saved["path"] == str(path)
            again = call(workspace, "project_open", path=str(path))
            assert again["already_open"] and again["project_id"] == pid
            other = Workspace()
            opened = call(other, "project_open", path=str(path))
            assert not opened["already_open"] and opened["units"] == "imperial_ksf"
            assert opened["results"]["wedge"]["state"] == "current" and CALLS.count("wedge") == 2
            assert opened["results"]["planar"]["state"] == "disabled"
            assert call(other, "project_validate", path=str(path))["valid"]
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_saved_results_of_another_model_are_out_of_date_and_recomputed_when_asked():
    folder = _folder()
    try:
        with analyses(WEDGE, PLANAR):
            workspace = Workspace(auto_compute=False)
            pid = call(workspace, "project_new", compute=True)["project_id"]
            path = folder / "a.ogrsb"
            call(workspace, "project_save", project_id=pid, path=str(path))
            document = json.loads(path.read_text(encoding="utf-8"))
            document["results"]["wedge"]["model_fingerprint"] = "another model"
            path.write_text(json.dumps(document), encoding="utf-8")
            CALLS.clear()
            stale = call(Workspace(auto_compute=False), "project_open", path=str(path))
            assert stale["results"]["wedge"]["state"] == "stale" and stale["out_of_date"] == ["wedge"]
            assert CALLS == []
            fresh = call(Workspace(), "project_open", path=str(path))
            assert fresh["results"]["wedge"]["state"] == "current" and CALLS == ["wedge"]
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_refusals_of_the_api():
    folder = _folder()
    try:
        with analyses(WEDGE, PLANAR):
            workspace = Workspace()
            pid = call(workspace, "project_new")["project_id"]
            assert _error(call, workspace=workspace, name="project_save", project_id=pid).said.code == "api.no_path"
            units = _error(call, workspace=workspace, name="settings_set", project_id=pid, units="cubits")
            assert isinstance(units, FieldError) and units.path == "units"
            none = _error(call, workspace=workspace, name="settings_set", project_id=pid,
                          analyses={"wedge": False, "planar": False})
            assert none.said.code == "settings.no_analysis"
            call(workspace, "settings_set", project_id=pid, units="metric_mpa")
            assert _error(call, workspace=workspace, name="project_close", project_id=pid).said.code == "api.unsaved"
            assert call(workspace, "project_close", project_id=pid, discard=True)["closed"]
            assert _error(call, workspace=workspace, name="undo", project_id=pid).said.code == "api.no_project"
            bad = folder / "bad.ogrsb"
            bad.write_text("{ broken", encoding="utf-8")
            assert _error(call, workspace=workspace, name="project_open", path=str(bad)).said.code == "file.not_json"
            assert workspace.documents == {}
            report = call(workspace, "project_validate", path=str(bad))
            assert not report["valid"] and report["error"]["code"] == "file.not_json"
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_a_file_changed_on_disk_is_not_overwritten_unless_asked():
    folder = _folder()
    try:
        with analyses(WEDGE):
            workspace = Workspace()
            pid = call(workspace, "project_new")["project_id"]
            path = folder / "a.ogrsb"
            call(workspace, "project_save", project_id=pid, path=str(path))
            path.write_bytes(path.read_bytes().replace(b"metric_kpa", b"metric_mpa"))
            error = _error(call, workspace=workspace, name="project_save", project_id=pid)
            assert error.said.code == "file.changed_on_disk"
            call(workspace, "project_save", project_id=pid, overwrite=True)
            assert b"metric_kpa" in path.read_bytes()
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_undo_redo_and_the_history():
    with analyses(WEDGE, PLANAR):
        workspace = Workspace()
        pid = call(workspace, "project_new")["project_id"]
        call(workspace, "settings_set", project_id=pid, units="metric_mpa")
        call(workspace, "settings_set", project_id=pid, analyses={"wedge": False})
        assert call(workspace, "history", project_id=pid) == {"steps": ["Project settings"] * 2, "index": 2}
        assert call(workspace, "undo", project_id=pid)["analyses"]["wedge"]
        assert call(workspace, "redo", project_id=pid)["redo"] is None
        back = call(workspace, "history_go_to", project_id=pid, index=0)
        assert back["units"] == "metric_kpa" and not back["modified"]
        assert _error(call, workspace=workspace, name="history_go_to", project_id=pid, index=9).said.code == "api.no_step"
        assert _error(call, workspace=workspace, name="undo", project_id=pid).said.code == "api.nothing_to_undo"


def test_compute_on_demand_without_auto_compute():
    with analyses(WEDGE, PLANAR):
        workspace = Workspace(auto_compute=False)
        pid = call(workspace, "project_new")["project_id"]
        assert CALLS == []
        done = call(workspace, "compute", project_id=pid)
        assert done["out_of_date"] == [] and CALLS == ["wedge", "planar"]
        call(workspace, "compute", project_id=pid)
        assert CALLS == ["wedge", "planar"]  # nothing out of date: nothing computed
        call(workspace, "compute", project_id=pid, everything=True)
        assert CALLS == ["wedge", "planar"] * 2
        document = workspace.get(pid)
        document.results["wedge"] = replace(document.results["wedge"], model_fingerprint="old")
        assert call(workspace, "project_summary", project_id=pid)["results"]["wedge"]["state"] == "stale"
