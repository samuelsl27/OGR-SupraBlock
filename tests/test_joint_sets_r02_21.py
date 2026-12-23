# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-21: with several joint sets, a joint is shown by its set and its number in it, in the results and in the report;
its number in the project is what the filters and the exports read; the joints panel marks or hides the sets out of the
analysis (RF-1 to RF-4).

The reference is the program of reference: tutorial 8 with the sets 2, 4 and 6 of its file of poles. The joint of its
critical planar block is the 44 of set 4 and that of its critical toppling, the 2 of set 6."""

from __future__ import annotations

import csv
import json
import shutil
import tempfile
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

from _gui import program, qapp
from PySide6.QtCore import Qt

from ogr_ui.i18n import set_language
from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.views.columns import column, context, slope_context, sort_key, value
from ogr_suprablock.core.views.filters import Condition

SETS = ("Bedding", "Shear", "Old faults")


@contextmanager
def _folder():
    path = Path(tempfile.mkdtemp(prefix="ogr-suprablock-sets-"))
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def _project():
    """The four joints of the default project in two sets, with one more dipping as the first (two wedges, the planar
    block and the toppling form), and between them a set of two joints out of the analysis: the joints 1 and 2, 3 and 4
    and 5 to 7 of the project."""

    project = default_project("metric_kpa")
    joints = project.section("joints")
    [family] = joints.families
    one, two, three, four = family.orientations
    parts = ((one, replace(one, dip=50.0)), (three, four), (three, four, two))
    families = tuple(replace(family, key=f"f{i}", name=name, included=i != 2, orientations=orientations)
                     for i, (name, orientations) in enumerate(zip((SETS[0], SETS[2], SETS[1]), parts), start=1))
    return project.with_section("joints", replace(joints, families=families))


def _computed(project=None):
    workspace = Workspace()
    pid = call(workspace, "project_new")["project_id"]
    if project is not None:
        workspace.get(pid).edit("Sets", project)
    call(workspace, "compute", project_id=pid)
    return workspace, pid


def _column(table, key, of="texts"):
    at = [c["key"] for c in table["columns"]].index(key)
    return [row[of][at] for row in table["rows"]]


# ------------------------------------------------------------ RF-1: the joint by its set


def test_rf1_the_table_shows_the_set_and_keeps_the_number_of_the_project():
    workspace, pid = _computed(_project())
    wedge = call(workspace, "results_table", project_id=pid, analysis="wedge")
    pairs = set(zip(_column(wedge, "joint_1"), _column(wedge, "joint_2")))
    assert {("Bedding: Joint 1", "Shear: Joint 3"), ("Bedding: Joint 2", "Shear: Joint 3")} <= pairs, pairs
    numbers = {"Bedding: Joint 1": "Joint 1", "Bedding: Joint 2": "Joint 2", "Shear: Joint 1": "Joint 5",
               "Shear: Joint 2": "Joint 6", "Shear: Joint 3": "Joint 7"}
    for key in ("joint_1", "joint_2"):
        assert [numbers[text] for text in _column(wedge, key)] == _column(wedge, key, "cells")
    planar = call(workspace, "results_table", project_id=pid, analysis="planar")
    assert (_column(planar, "joint"), _column(planar, "joint", "cells")) == (["Shear: Joint 1"], ["Joint 5"])


def test_rf1_with_one_set_nothing_changes():
    workspace, pid = _computed()
    for analysis, key in (("wedge", "joint_1"), ("planar", "joint"), ("toppling", "joint")):
        table = call(workspace, "results_table", project_id=pid, analysis=analysis)
        assert _column(table, key) == _column(table, key, "cells") and _column(table, key)[0].startswith("Joint ")
    assert call(workspace, "toppling_blocks", project_id=pid)["name"] == "Joint 4 (ID 1)"


def test_rf1_the_details_the_toppling_and_the_report_name_the_set():
    workspace, pid = _computed(_project())
    items = {i["key"]: i for i in call(workspace, "result_details", project_id=pid, analysis="planar")["items"]}
    assert (items["joint"]["text"], items["joint"]["value"]) == ("Shear: Joint 1", "Joint 5")
    assert items["joint"]["note"] == "Joint 5 in the list of joints of the project"
    assert "joint_set" not in items and "joint_in_set" not in items  # said already
    blocks = call(workspace, "toppling_blocks", project_id=pid)
    assert (blocks["name"], blocks["joint"]) == ("Shear: Joint 2 (ID 1)", 6)
    from ogr_suprablock.gui.report.translate import report_translator

    for language, heading, header in (
            ("en", "Toppling Analysis Current Block Data - Shear: Joint 2 (ID 1)", "No. in set"),
            ("es", " - Shear: Junta 2 (ID 1)", "N.º en la familia")):
        text = call(workspace, "report_html", project_id=pid, language=language,
                    translate=report_translator(language) if language != "en" else None)["html"]
        assert heading in text and header in text, language


def test_rf1_a_set_renamed_is_seen_without_computing_again():
    workspace, pid = _computed(_project())
    families = call(workspace, "joints_get", project_id=pid)["joints"]["families"]
    families[2]["name"] = "{Fault} 7"  # a name of the user is never a template
    call(workspace, "joint_orientations_set", project_id=pid, families=families, compute=False)
    planar = call(workspace, "results_table", project_id=pid, analysis="planar")  # refused if it were out of date
    assert _column(planar, "joint") == ["{Fault} 7: Joint 1"]


def test_rf1_a_filter_reads_the_number_of_the_project():
    project = _project()
    row, ctx = {"id": 1, "joint": 5, "fs": 1.0}, context(project)
    assert Condition("joint", "=", "Joint 5").matches("planar", row, ctx)  # a filter saved before stays good
    assert not Condition("joint", "=", "Shear: Joint 1").matches("planar", row, ctx)
    assert Condition("joint_set", "=", "Shear").matches("planar", row, ctx)  # RF-1b
    assert not Condition("joint_set", "=", "Bedding").matches("planar", row, ctx)
    assert Condition("joint_in_set", "<=", 1).matches("planar", row, ctx)
    assert not Condition("joint_set", "=", "Shear").matches("planar", row, {})  # without a project, no set


def test_rf1_a_sample_keeps_no_names_and_shows_them():
    project = _project()
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=True, samples=3,
                                                       constant_seed=True))
    workspace, pid = _computed(project)
    data = workspace.get(pid).results["planar"].data
    assert data["blocks"] and all(set(r["context"]) == set(slope_context(project)) for r in data["blocks"])
    assert set(_column(call(workspace, "results_table", project_id=pid, analysis="planar"), "joint")) == \
        {"Shear: Joint 1"}
    json.dumps(data["blocks"])


# ------------------------------------------------------------ RF-1b: the columns and the export


def _csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def test_rf1b_the_export_has_the_number_the_set_and_the_number_in_it():
    with _folder() as folder:
        path = folder / "p.csv"
        workspace, pid = _computed(_project())
        call(workspace, "results_export", project_id=pid, analysis="planar", path=str(path))
        [row] = _csv(path)
        assert (row["Joint"], row["Joint Set"], row["Joint Number in Set"]) == ("Joint 5", "Shear", "1")
        call(workspace, "results_export", project_id=pid, analysis="wedge", path=str(path))
        header = list(_csv(path)[0])
        at = header.index("Joint 1")
        assert header[at:at + 6] == ["Joint 1", "Joint 1 Set", "Joint 1 Number in Set", "Joint 2", "Joint 2 Set",
                                     "Joint 2 Number in Set"]
        call(workspace, "results_export", project_id=pid, analysis="planar", path=str(path), columns=["id", "joint"])
        assert list(_csv(path)[0]) == ["ID", "Joint"]  # the columns asked for and no other
        # a column of the set already in view is not written twice
        call(workspace, "table_columns_set", project_id=pid, analysis="planar", columns=["id", "joint_set", "joint"])
        call(workspace, "results_export", project_id=pid, analysis="planar", path=str(path))
        assert list(_csv(path)[0]) == ["ID", "Joint Set", "Joint", "Joint Number in Set"]
        workspace, pid = _computed()
        call(workspace, "results_export", project_id=pid, analysis="planar", path=str(path))
        assert "Joint Set" not in _csv(path)[0]  # one set: as always


# ------------------------------------------------------------ RF-4: the order


def test_rf4_a_column_of_text_sorts_with_its_numbers_in_order():
    texts = ["Joint 83", "Joint 9", None, "Joint 10"]
    assert sorted(texts, key=sort_key) == ["Joint 9", "Joint 10", "Joint 83", None]
    assert sorted(texts, key=lambda t: sort_key(t, True), reverse=True) == ["Joint 83", "Joint 10", "Joint 9", None]
    with program() as app:
        window = app.new_project()
        window.document.edit("Sets", _project())
        window.changed()
        window.views.activate("wedge")
        model = window.views.table.model
        at = [c["key"] for c in model.columns].index("joint_1")
        window.views.table.view.sortByColumn(at, Qt.SortOrder.DescendingOrder)
        shown = [r["cells"][at] for r in model.rows]
        assert len(shown) > 1 and shown == sorted(shown, reverse=True), shown


# ------------------------------------------------------------ the window: RF-1, RF-2, RF-2b, RF-3


def _window(app):
    window = app.new_project()
    window.document.edit("Sets", _project())
    window.changed()
    qapp().processEvents()
    return window


def test_rf1_the_window_names_the_set_in_both_languages():
    with program() as app:
        for language, joint, note, tip in (
            ("en", "Joint", "Joint 5 in the list of joints of the project", "Critical planar block: Shear: Joint 1"),
            ("es", "Junta", "Junta 5 en la lista de juntas del proyecto", "Bloque plano crítico: Shear: Junta 1")):
            set_language(language)
            window = _window(app)
            views = window.views
            views.activate("planar")
            model = views.table.model
            index = model.index(0, [c["key"] for c in model.columns].index("joint"))
            assert index.data() == f"Shear: {joint} 1"
            assert index.data(Qt.ItemDataRole.ToolTipRole) == note  # on the critical row too
            assert window.status_slots["planar"].toolTip().startswith(tip)
            views.activate("toppling")
            name = f"Shear: {joint} 2 (ID 1)"
            assert views.all.panes["toppling"].footer.text() == name
            assert window.status_slots["viewing"].text().endswith(f", {name}")
            assert name in views._tip("toppling", views.viewed_row("toppling"))
            assert f"Shear: {joint} 2; " in window.status_slots["toppling"].toolTip()
            assert f"Bedding: {joint} " in window.status_slots["wedge"].toolTip()


def test_rf2_the_panel_marks_the_sets_out_of_the_analysis_and_hides_them():
    with program() as app:
        window = _window(app)
        table = window.joint_panel.table
        assert [table.item(r, 1).text() for r in range(7)] == \
            ["Bedding"] * 2 + ["Old faults (not in the analysis)"] * 2 + ["Shear"] * 3
        assert [table.item(r, 1).font().italic() for r in range(7)] == [False, False, True, True, False, False, False]
        assert not any(table.isRowHidden(r) for r in range(7))
        action = window.actions_by_key["show_excluded_joints"]
        assert action.isChecked()
        action.trigger()
        assert [table.isRowHidden(r) for r in range(7)] == [False, False, True, True, False, False, False]
        assert table.item(4, 0).text() == "5"  # no number changes
        window.joint_panel.apply(5, dip=31.0)  # what is hidden stays hidden after an edit
        qapp().processEvents()
        assert table.isRowHidden(2) and table.item(4, 2).text() == "31"
        app.change_language("es")
        qapp().processEvents()
        [window] = app.windows()
        assert window.joint_panel.table.isRowHidden(2)
        assert not window.actions_by_key["show_excluded_joints"].isChecked()
        window.actions_by_key["show_excluded_joints"].trigger()
        assert window.joint_panel.table.item(2, 1).text() == "Old faults (fuera del análisis)"
        assert not window.joint_panel.table.isRowHidden(2)


def test_rf2b_the_panel_gives_the_number_in_the_set_with_several():
    with program() as app:
        window = app.new_project()
        table = window.joint_panel.table
        at = table.columnCount() - 1
        assert table.isColumnHidden(at)
        window = _window(app)
        table = window.joint_panel.table
        assert not table.isColumnHidden(at) and table.horizontalHeaderItem(at).text() == "No. in set"
        assert table.horizontalHeader().visualIndex(at) == 2  # after the set
        assert [table.item(r, at).text() for r in range(7)] == ["1", "2", "1", "2", "1", "2", "3"]
        assert not table.item(0, at).flags() & Qt.ItemFlag.ItemIsEditable


def test_rf3_the_button_that_assigns_does_not_read_as_a_label():
    from ogr_suprablock.gui.joint_dialogs import JointOrientationsEditor

    with program() as app:
        for language, text in (("en", "Assign to selected rows"), ("es", "Asignar a las filas seleccionadas")):
            set_language(language)
            window = _window(app)
            editor = _editor(JointOrientationsEditor, window)
            assert editor.table.actions()["assign_property"].text() == text


def _editor(kind, window):
    project = window.document.project
    return kind(window.run("joints_get")["joints"], project.units, project.section("slope"))


# ------------------------------------------------------------ against the program of reference


def test_tutorial_8_names_the_joints_the_program_of_reference_names():
    """Its file of poles with the sets 2, 4 and 6 in the analysis (published: 0.357, 0.342 and 0.880)."""

    from test_joints_import import sample

    path = sample("Tutorial 8", "Tutorial 8")
    workspace = Workspace()
    pid = call(workspace, "project_new")["project_id"]
    call(workspace, "joints_import", project_id=pid, path=str(path), compute=False)
    families = call(workspace, "joints_get", project_id=pid)["joints"]["families"]
    for index, family in enumerate(families):
        family["included"] = index in (1, 3, 5)
        family["name"] = f"Set {index + 1}"
    call(workspace, "joint_orientations_set", project_id=pid, families=families, compute=True)
    for analysis, fs, joint, number in (("planar", 0.342, "Set 4: Joint 44", "Joint 83"),
                                        ("toppling", 0.880, "Set 6: Joint 2", "Joint 142")):
        details = call(workspace, "result_details", project_id=pid, analysis=analysis)
        items = {i["key"]: i for i in details["items"]}
        assert abs(items["fs"]["value"] - fs) < 5e-4
        assert (items["joint"]["text"], items["joint"]["value"]) == (joint, number)
    assert abs(call(workspace, "results_table", project_id=pid, analysis="wedge")["min_fs"] - 0.357) < 5e-4


def test_the_value_of_a_joint_is_a_text_without_a_project():
    assert value(column("wedge", "joint_1"), {"joints": (3, 4)}).english() == "Joint 3"
    assert value(column("wedge", "joint_1_set"), {"joints": (3, 4)}) is None
