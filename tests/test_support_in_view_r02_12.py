# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-12: the support of each wedge and planar block in view: its bolts, their sums and its shotcrete in the details,
the table, the report and the export (RF-1, RF-1b, RF-2, RF-4; RF-3 is R02-03's).

The numbers are external (rule 1): the batch results of the program of reference (15 digits), whose name is not
written (rule 9), of its tutorial 4 with the shotcrete of its §4 (0.2 m, 1000 kPa, 26 kN/m³): the traces of joints 1
and 2 on the slope face and the area of the face of each wedge, with the force (T1 + T2)·t·τ and the weight γ·t·A of
its help on the shotcrete; and the pattern of 2 m of its §3.2 (a simple force of 100 kN, active), whose driving and
resisting forces are those of the program of reference (``test_support_validation``): the table of the bolts of a
wedge adds up to the sums of its result.
"""

from __future__ import annotations

import math

import numpy as np

from ogr_suprablock.core.support.model import Shotcrete, Support
from ogr_suprablock.core.views.columns import (
    COLUMNS,
    block_bolt_context,
    block_bolt_rows,
    column,
    sliding_vector,
    value,
)

from test_support_validation import _pattern, _tutorial_4

#: the batch results of the program of reference with the shotcrete: per wedge (its joints), the trace lengths of
#: joint 1 and joint 2 (the longer of their traces on the slope face and on the upper face), the area of the slope face
#: (m, m²) and its factor of safety
SHOTCRETE_BATCH = {(1, 3): (21.3790812422158, 22.4387663288177, 97.1135746279383, 3.85328120925023),
                   (3, 4): (10.7030480664787, 51.0202274773261, 236.593297716562, 2.15008765076132),
                   (1, 4): (10.4713716381673, 50.0562193135044, 249.005157164122, 2.16453740579195)}
#: … the planar block (joint 4): the area of its slope face and its factor of safety, which the shotcrete raises
PLANAR_BATCH = (810.377147183514, 0.837050641026065)
THICKNESS, STRENGTH, UNIT_WEIGHT = 0.2, 1000.0, 26.0

_CACHE: dict = {}


def _shotcrete() -> dict:
    if "shotcrete" not in _CACHE:
        _CACHE["shotcrete"] = _tutorial_4(Support(shotcrete=Shotcrete(True, THICKNESS, STRENGTH, UNIT_WEIGHT)))
    return _CACHE["shotcrete"]


def _bolted() -> dict:
    if "bolted" not in _CACHE:
        _CACHE["bolted"] = _tutorial_4(_pattern(2.0))
    return _CACHE["bolted"]


def _close(found, expected, relative=1e-9):
    assert abs(found - expected) <= relative * abs(expected), (found, expected)


# ------------------------------------------------------------ T1: the columns and the table of the bolts


def test_the_shotcrete_of_tutorial_4_is_that_of_the_batch_of_the_reference():
    """RF-2: the traces on the slope face, the force (T1 + T2)·t·τ and the weight γ·t·A of the shotcrete of each wedge,
    from the batch results of the program of reference (1e-9). Its trace lengths are the longer of the traces on the
    face and on the upper face: those of the wedges of joints 1–3 and 3–4 are on the face; in the wedge of joints 1–4
    the trace of joint 1 on the upper face is the longer, and the shotcrete takes the shorter one on the face, as the
    factor of safety of the program of reference shows (the force of the shotcrete is in it). The planar block takes
    the trace of its sliding plane only (spec 009, decision 6): that of joint 4 from the toe to the crest, as in the
    wedge of joints 3 and 4."""

    data = _shotcrete()
    for wedge in data["wedge"]["wedges"]:
        joints = tuple(wedge["joints"])
        t1, t2, area, fs = SHOTCRETE_BATCH[joints]
        face_1 = value(column("wedge", "face_trace_joint_1"), wedge)
        face_2 = value(column("wedge", "face_trace_joint_2"), wedge)
        _close(face_2, t2)
        if joints == (1, 4):
            assert face_1 < t1 - 0.4, face_1
        else:
            _close(face_1, t1)
        traces = value(column("wedge", "shotcrete_traces"), wedge)
        _close(traces, face_1 + face_2)
        _close(value(column("wedge", "shotcrete_force"), wedge), traces * THICKNESS * STRENGTH)
        _close(value(column("wedge", "shotcrete_weight"), wedge), UNIT_WEIGHT * THICKNESS * area)
        _close(wedge["fs"], fs)
        assert value(column("wedge", "bolt_count"), wedge) == 0
        assert value(column("wedge", "bolt_force_active"), wedge) == 0.0
    [block] = data["planar"]["blocks"]
    area, fs = PLANAR_BATCH
    trace = SHOTCRETE_BATCH[(3, 4)][1]
    _close(value(column("planar", "shotcrete_traces"), block), trace)
    _close(value(column("planar", "shotcrete_force"), block), trace * THICKNESS * STRENGTH)
    _close(value(column("planar", "shotcrete_weight"), block), UNIT_WEIGHT * THICKNESS * area)
    _close(block["fs"], fs)


def test_the_bolts_of_a_wedge_add_up_to_its_sums():
    """RF-1: the wedge of joints 3 and 4 with the pattern of 2 m: 69 bolts of 100 kN, active; the vectors of its table
    add up to its active and passive sums, and their forces against the sliding to that sum along −ŝ."""

    data = _bolted()
    wedge = next(w for w in data["wedge"]["wedges"] if tuple(w["joints"]) == (3, 4))
    assert value(column("wedge", "bolt_count"), wedge) == 69
    _close(value(column("wedge", "bolt_force_active"), wedge), 6900.0)
    assert value(column("wedge", "bolt_force_passive"), wedge) == 0.0
    assert value(column("wedge", "shotcrete_force"), wedge) == 0.0
    rows = block_bolt_rows(wedge)
    ctx = block_bolt_context(wedge, data["wedge"]["support"])
    assert [r["number"] for r in rows] == list(range(1, 70))
    columns = {c.key: c for c in COLUMNS["block_bolts"]}
    total = np.sum([r["force"] for r in rows], axis=0)
    sums = np.add(wedge["support"]["active"], wedge["support"]["passive"])
    assert np.allclose(total, sums, rtol=0.0, atol=1e-9)
    s = np.array(sliding_vector(wedge))
    against = sum(value(columns["against"], r, ctx) for r in rows)
    _close(against, -float(sums @ s))
    assert against > 0.0  # the active bolts hold the wedge back
    first = rows[0]
    assert value(columns["source"], first, ctx).english() == "Pattern 1"
    assert value(columns["property"], first, ctx).english() == "Simple"
    assert value(columns["kind"], first, ctx).english() == "Active bolt"
    assert value(columns["failure"], first, ctx).english() == "Simple force"
    assert value(columns["deformation"], first, ctx).english() == "Mode " + first["deformation"]
    assert value(columns["capacity"], first, ctx) == value(columns["force"], first, ctx) == 100.0
    assert value(columns["efficiency"], first, ctx) == 1.0
    _close(value(columns["inside"], first, ctx) + value(columns["anchored"], first, ctx), 20.0)


def test_a_block_without_a_direction_of_sliding_has_no_force_against_it():
    """RF-1: a stable block (no trend nor plunge) gives no force against the sliding; a source and a property name
    as the user wrote it, in any language."""

    against = column("block_bolts", "against")
    bolt = {"source": "spot_bolt:2", "property": "k", "force": [1.0, 0.0, 0.0], "active": False, "failure": "",
            "deformation": "", "efficiency": math.nan}
    still = block_bolt_context({"sliding": {"trend": None, "plunge": None}}, {"bolt_properties": [
        {"key": "k", "name": "Bolts"}]})
    assert value(against, bolt, still) is None
    assert value(column("block_bolts", "source"), bolt, still).render(lambda t: t.replace("Spot bolt", "Bulón suelto")) == "Bulón suelto 2"
    assert value(column("block_bolts", "property"), bolt, still).render(lambda t: "Bulones") == "Bolts"
    assert value(column("block_bolts", "deformation"), bolt, still) is None
    assert value(column("block_bolts", "efficiency"), bolt, still) is None
    assert value(column("block_bolts", "failure"), bolt, still).english() == "No failure"
    assert value(column("block_bolts", "kind"), bolt, still).english() == "Passive bolt"
    moving = block_bolt_context({"sliding": {"trend": 90.0, "plunge": 0.0}}, None)
    assert abs(value(against, bolt, moving) + 1.0) < 1e-12  # pushes along the sliding: −1 kN
    assert value(column("block_bolts", "property"), bolt, moving).english() == "k"  # no names: its key
    assert value(column("wedge", "bolt_count"), {"support": {"bolts": [], "bolt_count": 7}}) == 7
    assert value(column("wedge", "bolt_count"), {}) is None


# ------------------------------------------------------------ T2: the API (RF-1, RF-1b, RF-4)


def _workspace(support: Support | None = None):
    """A workspace with the project of tutorial 4 and ``support``, computed."""

    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project.document import Document
    from ogr_suprablock.core.project.model import default_project

    import test_toppling_analysis as tutorial

    project = default_project("metric_kpa").with_section("slope", tutorial.TUTORIAL_1)
    project = project.with_section("joints", tutorial.TUTORIAL_1_JOINTS)
    if support is not None:
        project = project.with_section("support", support)
    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(project))
    from ogr_suprablock.api.ops import call

    call(workspace, "compute", project_id=pid)
    return workspace, pid


def _wedge_id(workspace, pid, joints) -> int:
    from ogr_suprablock.api.ops import call

    table = call(workspace, "results_table", project_id=pid, analysis="wedge", columns=["id", "joint_1", "joint_2"])
    names = tuple(f"Joint {j}" for j in joints)
    return next(r["id"] for r in table["rows"] if tuple(r["texts"][1:]) == names)


def test_the_table_of_the_bolts_of_a_block_through_the_api():
    """RF-1, RF-4: the bolts of the wedge of joints 3 and 4 with the pattern of 2 m, one row per bolt in the units of
    the project, with their sums, in English and in Spanish; its export to CSV and Excel."""

    import csv
    import tempfile
    from pathlib import Path

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.gui.report.translate import report_translator

    workspace, pid = _bolted_workspace()
    block = _wedge_id(workspace, pid, (3, 4))
    table = call(workspace, "block_bolts", project_id=pid, analysis="wedge", block_id=block)
    keys = [c["key"] for c in table["columns"]]
    assert keys == [c.key for c in COLUMNS["block_bolts"]]
    headers = {c["key"]: c["header"] for c in table["columns"]}
    assert headers["force"] == "Force (kN)" and headers["inside"] == "Length in the Block (m)"
    assert headers["against"] == "Force Against the Sliding (kN)" and headers["efficiency"] == "Efficiency"
    assert table["count"] == len(table["rows"]) == 69 and not table["omitted"]
    assert [r["id"] for r in table["rows"]] == list(range(1, 70))
    first = dict(zip(keys, table["rows"][0]["texts"]))
    assert first["source"] == "Pattern 1" and first["property"] == "Simple" and first["kind"] == "Active bolt"
    assert first["failure"] == "Simple force" and first["force"] == "100.00"
    assert table["title"] == f"Bolts of block {block}"
    assert table["summary"] == "69 bolts: active 6900.00 kN, passive 0.00 kN; against the sliding 3223.92 kN", \
        table["summary"]
    spanish = call(workspace, "block_bolts", project_id=pid, analysis="wedge", block_id=block,
                   translate=report_translator("es"))
    assert {c["key"]: c["header"] for c in spanish["columns"]}["against"] == "Fuerza contra el deslizamiento (kN)"
    assert dict(zip(keys, spanish["rows"][0]["texts"]))["kind"] == "Bulón activo"
    assert spanish["summary"].startswith("69 bulones: activos 6900.00 kN")
    with tempfile.TemporaryDirectory() as folder:
        done = call(workspace, "block_bolts_export", project_id=pid, analysis="wedge", block_id=block,
                    path=str(Path(folder) / "bolts.csv"))
        assert done["rows"] == 69 and done["columns"] == len(keys)
        with open(done["path"], encoding="utf-8-sig", newline="") as handle:
            text = handle.read()
        dialect = csv.Sniffer().sniff(text.splitlines()[0])
        lines = list(csv.reader(text.splitlines(), dialect))
        assert lines[0][keys.index("force")] == "Force (kN)" and len(lines) >= 70
        done = call(workspace, "block_bolts_export", project_id=pid, analysis="wedge", block_id=block,
                    path=str(Path(folder) / "bolts.xlsx"))
        assert done["rows"] == 69 and Path(done["path"]).stat().st_size > 0


_WORKSPACES: dict = {}


def _bolted_workspace():
    if "bolted" not in _WORKSPACES:
        _WORKSPACES["bolted"] = _workspace(_pattern(2.0))
    return _WORKSPACES["bolted"]


def test_the_details_show_the_support_only_when_the_calculation_had_it():
    """RF-1, RF-2: the details of a block without support have no row of it; with the pattern, those of the bolts;
    with the shotcrete, those of the shotcrete (the traces, the force and the weight in the units of the project)."""

    from ogr_suprablock.api.ops import call

    bolts = {"bolt_count", "bolt_force_active", "bolt_force_passive"}
    shotcrete = {"face_trace_joint_1", "face_trace_joint_2", "shotcrete_traces", "shotcrete_force",
                 "shotcrete_weight"}
    workspace, pid = _workspace()
    keys = {i["key"] for i in call(workspace, "result_details", project_id=pid, analysis="wedge")["items"]}
    assert not keys & (bolts | shotcrete)
    planar = {i["key"] for i in call(workspace, "result_details", project_id=pid, analysis="planar")["items"]}
    assert not planar & (bolts | shotcrete)
    workspace, pid = _bolted_workspace()
    block = _wedge_id(workspace, pid, (3, 4))
    items = {i["key"]: i for i in call(workspace, "result_details", project_id=pid, analysis="wedge",
                                       block_id=block)["items"]}
    assert bolts <= set(items) and not set(items) & shotcrete
    assert items["bolt_count"]["text"] == "69" and items["bolt_force_active"]["text"] == "6900.00"
    assert items["bolt_force_active"]["unit"] == "kN"
    workspace, pid = _workspace(Support(shotcrete=Shotcrete(True, THICKNESS, STRENGTH, UNIT_WEIGHT)))
    block = _wedge_id(workspace, pid, (3, 4))
    items = {i["key"]: i for i in call(workspace, "result_details", project_id=pid, analysis="wedge",
                                       block_id=block)["items"]}
    assert shotcrete <= set(items) and not set(items) & bolts
    assert items["shotcrete_traces"]["text"] == "61.72" and items["shotcrete_traces"]["unit"] == "m"
    assert items["shotcrete_force"]["text"] == "12344.66" and items["shotcrete_weight"]["text"] == "1230.29"
    assert items["face_trace_joint_1"]["text"] == "10.70" and items["shotcrete_weight"]["note"]
    planar = {i["key"] for i in call(workspace, "result_details", project_id=pid, analysis="planar")["items"]}
    assert {"shotcrete_traces", "shotcrete_force", "shotcrete_weight"} <= planar
    assert not planar & {"face_trace_joint_1", "face_trace_joint_2"}


def test_a_block_without_its_list_of_bolts_says_how_many_and_why():
    """RF-1b: more than 5000 bolts in the blocks of a failure: a block other than the critical one keeps its count and
    its sums, not its list (spec 009); its table is empty and says so. A block without bolts says that none acts;
    the toppling is refused, saying where its bolts are."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import ApiError

    workspace, pid = _workspace(_pattern(2.0))
    data = workspace.get(pid).results["wedge"].data
    row = next(w for w in data["wedges"] if tuple(w["joints"]) == (1, 3))
    row["support"]["bolt_count"] = len(row["support"]["bolts"])
    row["support"]["bolts"] = []
    row["support"]["bolts_omitted"] = True
    table = call(workspace, "block_bolts", project_id=pid, analysis="wedge", block_id=row["id"])
    assert table["rows"] == [] and table["omitted"] and table["count"] == 25
    assert table["summary"].startswith("This block has 25 bolts: their list is kept only for the critical block")
    assert "more than 5000; active 2500.00 kN" in table["summary"], table["summary"]
    workspace, pid = _workspace()
    table = call(workspace, "block_bolts", project_id=pid, analysis="planar")
    assert table["rows"] == [] and table["count"] == 0 and table["summary"] == "No bolt acts on this block"
    try:
        call(workspace, "block_bolts", project_id=pid, analysis="toppling")
    except ApiError as error:
        assert error.said.code == "views.toppling_bolts"
    else:
        raise AssertionError("the toppling has no table of bolts")


# ------------------------------------------------------------ T3: the window (RF-1, RF-4)


def _window_with(app, support: Support | None):
    """A window with the project of tutorial 4 and ``support``, computed, the wedge of joints 3 and 4 in view."""

    from ogr_suprablock.api.ops import call

    import test_toppling_analysis as tutorial

    window = app.new_project()
    document = window.document
    project = document.project.with_section("slope", tutorial.TUTORIAL_1)
    project = project.with_section("joints", tutorial.TUTORIAL_1_JOINTS)
    if support is not None:
        project = project.with_section("support", support)
    document.edit("Model", project)
    call(window.app.workspace, "compute", project_id=window.project_id)
    window.changed()
    views = window.views
    views.activate("wedge")
    views.choose("wedge", _wedge_id(window.app.workspace, window.project_id, (3, 4)))
    window.refresh_actions()
    return window


def test_the_details_show_the_bolts_of_the_block_and_the_order_exports_them():
    """RF-1, RF-4: «Result Details» of the wedge of joints 3 and 4 with the pattern of 2 m: its 69 bolts in a table,
    sorted by a number when asked, and their sums; «Export Block Bolts…» in the menu Results, enabled, and in the
    context menu of the table. Without bolts the part is hidden and the order says why; in Spanish too."""

    from _gui import program
    from ogr_ui.i18n import set_language
    from PySide6.QtCore import Qt

    from ogr_suprablock.gui.actions import ACTIONS

    assert next(a for a in ACTIONS if a.key == "export_block_bolts").menu == "results"
    with program() as app:
        window = _window_with(app, _pattern(2.0))
        details = window.views.tab("wedge").details
        assert not details.bolts.isHidden() and not details.bolts_summary.isHidden()
        assert details.bolts.rowCount() == 69
        assert details.bolts_summary.text().startswith("69 bolts: active 6900.00 kN")
        headers = [details.bolts.horizontalHeaderItem(c).text() for c in range(details.bolts.columnCount())]
        assert headers[:3] == ["Bolt", "Source", "Bolt Property"] and "Force (kN)" in headers
        against = headers.index("Force Against the Sliding (kN)")
        assert details.bolts.horizontalHeaderItem(against).toolTip()
        details.bolts.sortItems(against, Qt.SortOrder.DescendingOrder)
        column = [float(row[against]) for row in details.bolt_texts()]
        assert column == sorted(column, reverse=True)
        action = window.actions_by_key["export_block_bolts"]
        assert action.isEnabled()
        from PySide6.QtWidgets import QMenu

        details.bolts_menu_requested.emit(details.bolts.mapToGlobal(details.bolts.rect().center()))
        [menu] = [m for m in window.views.area.findChildren(QMenu) if m.isVisible()]
        assert menu.actions() == [action]
        menu.close()
        names = {i: details.table.item(i, 0).text() for i in range(details.table.rowCount())}
        assert "Number of Bolts" in names.values() and "Shotcrete Force" not in names.values()
        window = _window_with(app, None)
        details = window.views.tab("wedge").details
        assert details.bolts.isHidden() and details.bolts_title.isHidden() and details.bolts_summary.isHidden()
        action = window.actions_by_key["export_block_bolts"]
        assert not action.isEnabled() and action.statusTip() == "No bolt acts on the block in view"
        window.views.activate("toppling")
        window.refresh_actions()
        assert action.statusTip() == "Only in the tab of the wedge or of the planar failure"
        set_language("es")
        try:
            app.rebuild_windows()
            window = _window_with(app, _pattern(2.0))
            details = window.views.tab("wedge").details
            assert details.bolts_summary.text().startswith("69 bulones: activos 6900.00 kN")
            assert details.bolts_title.text() == "Bulones del bloque " + str(
                _wedge_id(window.app.workspace, window.project_id, (3, 4)))
        finally:
            set_language("en")


# ------------------------------------------------------------ T4: the report (RF-4)


def test_the_report_gives_the_support_of_the_block_in_view():
    """RF-4: the data of the critical wedge in the report with the pattern of 2 m: its number of bolts and its sums
    among its data, and the table of its bolts with their sums under them; with the shotcrete, its traces, force and
    weight; without support, neither."""

    import html as html_module
    import re

    from ogr_suprablock.api.ops import call

    def text(workspace, pid) -> str:
        found = call(workspace, "report_html", project_id=pid)["html"].split("<body>", 1)[1]
        return html_module.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", found)))

    workspace, pid = _bolted_workspace()
    critical = workspace.get(pid).results["wedge"].data["critical"]
    report = text(workspace, pid)
    assert f"Bolts of block {critical} " in report and "Number of Bolts 69 " in report
    assert "69 bolts: active 6900.00 kN, passive 0.00 kN" in report
    assert "Force Against the Sliding (kN)" in report and "Simple force" in report
    workspace, pid = _workspace(Support(shotcrete=Shotcrete(True, THICKNESS, STRENGTH, UNIT_WEIGHT)))
    report = text(workspace, pid)
    assert "Shotcrete Force (kN) 12344.66 " in report and "Shotcrete Weight (kN) 1230.29 " in report
    assert "Bolts of block" not in report and "Number of Bolts" not in report
    workspace, pid = _workspace()
    report = text(workspace, pid)
    assert "Shotcrete Force" not in report and "Bolts of block" not in report
