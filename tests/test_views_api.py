# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010, RF-10 to RF-17, RF-23, RF-25, RF-30, RF-31: the table of results, its export, the details of a block, the
views of the project and the geometry of a block through the API, without a window.

Validation (spec 010, «Requisitos no funcionales», decision 7): the tables of tutorials 1 and 3 give the rows of the
batch output of tutorial 7 of the program of reference (``../Referencias/Ejemplos/``, matched by their joints: the
reference numbers them otherwise in its window and in its batch) at 1e-9 relative, and their texts with the decimals
of the display options; the exported CSV gives the whole values."""

from __future__ import annotations

import csv
import io
import math
import shutil
import tempfile
from pathlib import Path

from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.ops.results import COLUMNS_STEP, DISPLAY_STEP, FILTERS_STEP
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project

from test_views_export import read_xlsx
from test_water_validation import TUTORIAL_3_PLANAR, TUTORIAL_3_WATER, TUTORIAL_3_WEDGES
from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS, TUTORIAL_1_TABLE

#: the planar block of tutorial 1 in the batch output of tutorial 7: FS, V, W, D, R, required pressure
TUTORIAL_1_PLANAR = (0.70020753820971, 4091.79462268172, 106386.660189725, 75226.7288479433, 52674.3226141877,
                     27.8295190235028)


def _close(found, expected):
    assert abs(found - expected) <= 1e-9 * max(abs(expected), 1.0), (found, expected)


def _workspace(water=None):
    project = default_project("metric_kpa").with_section("slope", TUTORIAL_1).with_section("joints", TUTORIAL_1_JOINTS)
    if water is not None:
        project = project.with_section("water", water)
    workspace = Workspace(auto_compute=False)
    project_id = workspace.add(Document(project))
    call(workspace, "compute", project_id=project_id)
    return workspace, project_id


def _by_joints(table):
    keys = [c["key"] for c in table["columns"]]
    out = {}
    for row in table["rows"]:
        values = dict(zip(keys, row["cells"]))
        texts = dict(zip(keys, row["texts"]))
        joints = tuple(int(values[k].split()[-1]) for k in ("joint_1", "joint_2"))
        out[joints] = (values, texts)
    return out


def _refused(workspace, name, **arguments) -> ProjectError:
    try:
        call(workspace, name, **arguments)
    except ProjectError as error:
        return error
    raise AssertionError(f"{name} accepted {arguments}")


def test_the_operations_are_in_the_table():
    assert {"results_table", "results_export", "result_details", "toppling_blocks", "toppling_blocks_export",
            "block_view", "views_get", "filter_counts", "table_columns_set", "result_filters_set",
            "result_filter_apply", "quick_filter_apply", "result_filter_export", "result_filter_import",
            "display_options_set"} <= set(OPERATIONS)
    assert (COLUMNS_STEP, FILTERS_STEP, DISPLAY_STEP) == ("Table columns", "Result filters", "Display options")


# ------------------------------------------------------------ T8: the table (validation)


def test_tutorial_1_as_the_batch_output_of_tutorial_7():
    workspace, project_id = _workspace()
    table = call(workspace, "results_table", project_id=project_id, analysis="wedge")
    assert [c["header"] for c in table["columns"]] == [
        "ID", "Factor of Safety", "Wedge Volume (m³)", "Wedge Weight (kN)", "Driving Force (kN)",
        "Resisting Force (kN)", "Required Support Pressure (kPa)", "Joint 1", "Joint 2"]
    rows = _by_joints(table)
    assert len(rows) == 3
    for joints, fs, volume, weight, driving, resisting, pressure, *_ in TUTORIAL_1_TABLE:
        values, texts = rows[joints]
        for key, expected in (("fs", fs), ("volume", volume), ("weight", weight), ("driving_force", driving),
                              ("resisting_force", resisting), ("required_pressure", pressure)):
            _close(values[key], expected)
        assert texts["fs"] == f"{fs:.3f}" and texts["volume"] == f"{volume:.2f}"
    assert table["critical"] == table["critical_shown"] and table["message"] is None
    planar = call(workspace, "results_table", project_id=project_id, analysis="planar", columns="all")
    values = dict(zip([c["key"] for c in planar["columns"]], planar["rows"][0]["cells"]))
    for key, expected in zip(("fs", "volume", "weight", "driving_force", "resisting_force", "required_pressure"),
                             TUTORIAL_1_PLANAR):
        _close(values[key], expected)
    # decision 7: the reference writes «Slope Angle» 0 for the planar block; here it is the angle of the face
    assert values["slope_angle"] == 70.0


def test_tutorial_3_exported_to_csv_and_excel_gives_the_whole_values():
    workspace, project_id = _workspace(TUTORIAL_3_WATER)
    folder = Path(tempfile.mkdtemp(prefix="ogr-views-"))
    try:
        call(workspace, "results_export", project_id=project_id, analysis="wedge", path=str(folder / "w.csv"),
             columns="all")
        text = (folder / "w.csv").read_bytes().decode("utf-8-sig")
        lines = list(csv.reader(io.StringIO(text)))
        header = lines[0]
        assert "Normal Force (Joint 1) (kN)" in header and "Line of Intersection (Trend) (°)" in header
        for line in lines[1:]:
            row = dict(zip(header, line))
            joints = (int(row["Joint 1"].split()[-1]), int(row["Joint 2"].split()[-1]))
            fs, driving, resisting, normal, stress, strength, pressure = TUTORIAL_3_WEDGES[joints]
            _close(float(row["Factor of Safety"]), fs)
            _close(float(row["Driving Force (kN)"]), driving)
            _close(float(row["Resisting Force (kN)"]), resisting)
            _close(float(row["Normal Force (Joint 2) (kN)"]), normal[1])
            _close(float(row["Required Support Pressure (kPa)"]), pressure)
        call(workspace, "results_export", project_id=project_id, analysis="planar", path=str(folder / "p.xlsx"),
             columns="all")
        cells = read_xlsx((folder / "p.xlsx").read_bytes())
        row = dict(zip(cells[0], cells[1]))
        _close(row["Factor of Safety"], TUTORIAL_3_PLANAR["fs"])
        _close(row["Normal Stress (kPa)"], TUTORIAL_3_PLANAR["normal_stress"])
        _close(row["Resisting Force (kN)"], TUTORIAL_3_PLANAR["resisting_force"])
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def test_the_filter_applies_to_the_table_and_says_when_all_are_out():
    workspace, project_id = _workspace()
    call(workspace, "result_filters_set", project_id=project_id,
         filters=[{"name": "FS < 1", "root": {"mode": "and", "items": [{"field": "fs", "operator": "<",
                                                                          "value": 1.0}]}},
                  {"name": "huge", "root": {"mode": "and", "items": [{"field": "volume", "operator": ">",
                                                                        "value": 1e9}]}}],
         applied="FS < 1")
    table = call(workspace, "results_table", project_id=project_id, analysis="wedge")
    assert table["shown"] == 2 and table["total"] == 3 and table["filter"] == "FS < 1"
    assert table["title"] == "Wedge Results (filtered)"
    assert call(workspace, "results_table", project_id=project_id, analysis="wedge", filtered=False)["shown"] == 3
    call(workspace, "result_filter_apply", project_id=project_id, filter_name="huge")
    empty = call(workspace, "results_table", project_id=project_id, analysis="wedge")
    assert empty["rows"] == [] and empty["message"] == "All blocks are filtered out"
    assert empty["critical"] is not None and empty["critical_shown"] is None
    call(workspace, "quick_filter_apply", project_id=project_id, fs=[None, 0.9])
    quick = call(workspace, "results_table", project_id=project_id, analysis="wedge")
    assert quick["filter"] == "Quick filter" and quick["shown"] == 2
    call(workspace, "quick_filter_apply", project_id=project_id)
    assert call(workspace, "results_table", project_id=project_id, analysis="wedge")["filter"] is None  # one at a time


def test_the_details_of_a_block_and_the_toppling_blocks():
    workspace, project_id = _workspace()
    details = call(workspace, "result_details", project_id=project_id, analysis="wedge", block_id=2)
    items = {i["key"]: i for i in details["items"]}
    assert items["volume"]["unit"] == "m³" and items["slope_height"]["value"] == 20.0
    assert items["joint_2"]["text"] == "Joint 4" and "favourable" in details
    blocks = call(workspace, "toppling_blocks", project_id=project_id)
    assert blocks["rows"] and blocks["columns"][0]["key"] == "index"
    assert {c["key"] for c in blocks["columns"]} >= {"mode", "thrust_height", "base_tension"}
    assert _refused(workspace, "result_details", project_id=project_id, analysis="wedge",
                    block_id=99).said.code == "views.no_block"


def test_a_result_out_of_date_is_refused_and_infinity_is_stable():
    workspace, project_id = _workspace()
    document = workspace.get(project_id)
    call(workspace, "slope_properties_set", project_id=project_id, compute=False,
         material={"unit_weight": 25.0})
    assert document.out_of_date()
    assert _refused(workspace, "results_table", project_id=project_id,
                    analysis="wedge").said.code == "views.no_result"
    from ogr_suprablock.api.ops.results import cell
    from ogr_suprablock.core.views.columns import column
    from ogr_coreblock.units.display import Decimals

    assert cell(column("wedge", "fs"), math.inf, "metric_kpa", Decimals()) == (math.inf, "∞ (stable)")


# ------------------------------------------------------------ T9: the views of the project


def test_each_change_of_the_views_is_one_step_undone_and_leaves_the_results_current():
    workspace, project_id = _workspace()
    document = workspace.get(project_id)
    call(workspace, "table_columns_set", project_id=project_id, analysis="wedge", columns=["id", "fs", "height"])
    assert document.history.undo_name() == COLUMNS_STEP and not document.out_of_date()
    table = call(workspace, "results_table", project_id=project_id, analysis="wedge")
    assert [c["key"] for c in table["columns"]] == ["id", "fs", "height"]
    call(workspace, "display_options_set", project_id=project_id, display={"decimals": {"safety_factor": 5}})
    assert document.history.undo_name() == DISPLAY_STEP and not document.out_of_date()
    assert len(call(workspace, "results_table", project_id=project_id, analysis="wedge")["rows"][0]["texts"][1]
               .split(".")[1]) == 5
    call(workspace, "undo", project_id=project_id)
    assert len(call(workspace, "results_table", project_id=project_id, analysis="wedge")["rows"][0]["texts"][1]
               .split(".")[1]) == 3
    assert _refused(workspace, "table_columns_set", project_id=project_id, analysis="wedge",
                    columns=["colour"]).said.code == "views.unknown_column"
    assert _refused(workspace, "display_options_set", project_id=project_id,
                    display={"colours": {"block": "red"}}).said.code == "field.colour"


def test_a_filter_exported_imports_the_same_and_a_deleted_one_stops_applying():
    workspace, project_id = _workspace()
    one = {"name": "J1", "root": {"mode": "or", "items": [{"field": "joint_1", "operator": "=", "value": "Joint 1"}]}}
    call(workspace, "result_filters_set", project_id=project_id, filters=[one], applied="J1")
    folder = Path(tempfile.mkdtemp(prefix="ogr-views-"))
    try:
        path = str(folder / "j1.ogrsbfilter")
        call(workspace, "result_filter_export", project_id=project_id, filter_name="J1", path=path)
        imported = call(workspace, "result_filter_import", project_id=project_id, path=path)
        assert imported["imported"] == "J1 (2)"
        views = call(workspace, "views_get", project_id=project_id)
        assert views["views"]["filters"][1]["root"] == one["root"] and views["counts"]["wedge"] == (2, 3)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    call(workspace, "result_filters_set", project_id=project_id, filters=[])
    assert call(workspace, "views_get", project_id=project_id)["views"]["applied"] == ""
    assert call(workspace, "filter_counts", project_id=project_id, filter=one)["wedge"] == (2, 3)


def test_the_geometry_of_a_block():
    workspace, project_id = _workspace()
    view = call(workspace, "block_view", project_id=project_id, analysis="wedge")
    assert view["block"]["faces"] and abs(view["block"]["volume"] - 418.170372062323) < 1e-6
    assert any(d["title"] == "Slope Height" for d in view["section"]["dimensions"])
    toppling = call(workspace, "block_view", project_id=project_id, analysis="toppling")
    assert toppling["blocks"] and toppling["section"]["thrust_line"] is not None
