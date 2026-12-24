# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-19, RF-1 to RF-4: the program says which files of joints it reads.

Found by hand: the dialog of «Joints > Import…» offered «CSV tables (*.csv)» first, so the project of the stereonet
program, which it reads well, was not seen unless the filter was changed; the command search did not find the order by
«import joints»; and the summary of the import said «111 orientations will come in 1 new joint sets»."""

from __future__ import annotations

import re
import unittest
from fnmatch import fnmatch
from pathlib import Path

from _gui import answers, folder, program, qapp
from PySide6.QtWidgets import QFileDialog

from ogr_ui import command_search
from ogr_ui.i18n import set_language
from ogr_ui.testing import commands
from ogr_suprablock.gui import questions

REFERENCES = Path(__file__).resolve().parent.parent.parent / "Referencias"


def _patterns(name_filter: str) -> list[str]:
    """The patterns of a filter of a file dialog, as Qt takes them: those of its last parenthesis."""

    found = re.search(r"\(([^()]*)\)\s*$", name_filter)
    assert found, name_filter
    return found.group(1).split()


def _filters(window) -> list[str]:
    """The filters the dialog of importing joints is opened with, the first the one chosen."""

    asked = []
    before = QFileDialog.getOpenFileName

    def answer(parent, title, start, filters):
        asked.append(filters)
        return "", ""

    QFileDialog.getOpenFileName = staticmethod(answer)
    try:
        assert questions.joint_file(window) == ""
    finally:
        QFileDialog.getOpenFileName = before
    [filters] = asked
    return filters.split(";;")


def _sample() -> Path | None:
    """The stereonet project of the tutorial of one list, found by its folder and its content (rule 9: its extension
    is not written here); None if the references are not there."""

    if REFERENCES.is_dir():
        for path in sorted(REFERENCES.rglob("Tutorial 2.*")):
            if path.stem == "Tutorial 2" and path.parent.name.startswith("Tutorial 2") \
                    and path.read_bytes()[:4] == b"PK\x03\x04":
                return path
    return None


# ------------------------------------------------------------ RF-1: the filters of the dialog


def test_rf1_the_filter_chosen_shows_every_file_and_says_the_tables_and_the_projects_it_reads():
    with program() as app:
        window = app.new_project()
        first, second = _filters(window)
        assert first == "Joint files: CSV tables and stereonet projects and results (*)"
        assert _patterns(first) == ["*"] and _patterns(second) == ["*.csv"]
        assert second == "CSV tables (*.csv)"
        sample = _sample()
        for name in ["joints.csv", "a project", "joints.txt"] + ([sample.name] if sample else []):
            assert fnmatch(name, _patterns(first)[0]), name
        set_language("es")
        window = app.new_project()
        first, second = _filters(window)
        assert first == "Ficheros de juntas: tablas CSV y proyectos y resultados estereográficos (*)"
        assert second == "Tablas CSV (*.csv)"
        assert _patterns(first) == ["*"] and _patterns(second) == ["*.csv"]


# ------------------------------------------------------------ RF-2: the name of the order


def test_rf2_the_command_search_finds_the_order_by_import_joints():
    with program() as app:
        window = app.new_project()
        action = window.actions_by_key["joint_import"]
        assert action.text() == "Import Joints…"
        assert "stereonet" in action.statusTip() and "CSV" in action.statusTip()
        for text in ("import joints", "joints import", "import"):
            assert "Import Joints…" in commands.names(commands.find(window, text)), text
        set_language("es")
        window = app.new_project()
        action = window.actions_by_key["joint_import"]
        assert action.text() == "Importar juntas…"
        assert "redes estereográficas" in action.statusTip() and "CSV" in action.statusTip()
        for text in ("importar juntas", "juntas importar", "importar", "import joints"):
            assert "Importar juntas…" in commands.names(commands.find(window, text)), text


def test_rf5_the_command_search_finds_the_order_by_the_files_it_reads():
    """RF-5, with OGR-GUI's ``search_words`` (its spec 010, in the v0.2.4): «CSV», «stereonet» and, in Spanish,
    «estereográfica» find the order, after what is found by its name, and the words are not shown."""

    with program() as app:
        window = app.new_project()
        action = window.actions_by_key["joint_import"]
        assert list(action.property(command_search.SEARCH_WORDS)) == ["CSV", "stereonet"]
        for text in ("csv", "stereonet", "import csv", "joints stereonet"):
            assert "Import Joints…" in commands.names(commands.find(window, text)), text
        assert "Import Joints…" not in commands.names(commands.find(window, "dips"))
        # «stereonet» finds «Results > Stereonet» by its name first, and the import after it
        found = commands.names(commands.find(window, "stereonet"))
        assert found.index("Import Joints…") == len(found) - 1, found
        set_language("es")
        window = app.new_project()
        for text in ("csv", "estereografica", "red estereográfica", "importar csv", "stereonet"):
            assert "Importar juntas…" in commands.names(commands.find(window, text)), text
        assert all("red estereográfica" not in name for name in commands.names(commands.find(window, "csv")))


# ------------------------------------------------------------ RF-3: one orientation, one set


def _summary(window, where, text: str, into: str = "") -> list[str]:
    path = where / "joints.csv"
    path.write_text(text, encoding="utf-8")
    with answers(joint_file=lambda w: str(path)):
        window.do_joint_import()
    dialog = window.joint_dialog
    editor = dialog.editor
    if into:
        editor.keep_sets.setChecked(False)
        editor.target.setCurrentIndex(editor.target.findData(into))
    lines = editor.report_label.text().splitlines()
    dialog.reject()
    qapp().processEvents()
    return lines


def test_rf3_one_orientation_and_one_set_are_said_in_the_singular():
    with program() as app, folder() as where:
        window = app.new_project()
        assert _summary(window, where, "Dip;Dip direction;Set\n45;125;A\n") == [
            "1 orientation will come in 1 new joint set."]
        assert _summary(window, where, "Dip;Dip direction;Set\n45;125;A\n50;130;A\n") == [
            "2 orientations will come in 1 new joint set."]
        assert _summary(window, where, "Dip;Dip direction;Set\n45;125;A\n50;130;B\n") == [
            "2 orientations will come in 2 new joint sets."]
        assert _summary(window, where, "Dip;Dip direction;Set\n45;125;A\n", into="f1") == [
            "1 orientation will come into «Joint set 1»."]
        assert _summary(window, where, "Dip;Dip direction;Set\n45;125;A\n50;130;B\n", into="f1") == [
            "2 orientations will come into «Joint set 1»."]
        set_language("es")
        window = app.new_project()
        assert _summary(window, where, "Dip;Dip direction;Set\n45;125;A\n") == [
            "Entrará 1 orientación en 1 familia nueva."]
        assert _summary(window, where, "Dip;Dip direction;Set\n45;125;A\n50;130;A\n") == [
            "Entrarán 2 orientaciones en 1 familia nueva."]
        assert _summary(window, where, "Dip;Dip direction;Set\n45;125;A\n", into="f1") == [
            "Entrará 1 orientación en «Familia 1»."]


def test_rf1_rf3_the_project_of_the_tutorial_of_one_list_is_read_as_it_comes():
    """The tutorial of the review, with the filter as the dialog opens: its 114 poles, 111 in one new set and 3 left
    out (the same as the finished project of the tutorial, ``test_joints_import``)."""

    sample = _sample()
    if sample is None:
        raise unittest.SkipTest(f"the tutorial of one list is not under {REFERENCES}")
    with program() as app:
        window = app.new_project()
        first, _second = _filters(window)
        assert fnmatch(sample.name, _patterns(first)[0])
        with answers(joint_file=lambda w: str(sample)):
            window.do_joint_import()
        dialog = window.joint_dialog
        assert dialog.editor.report_label.text().splitlines()[:2] == [
            "111 orientations will come in 1 new joint set.", "3 orientations already in their set are left out."]
        dialog.reject()
        qapp().processEvents()
        set_language("es")
        window = app.new_project()
        with answers(joint_file=lambda w: str(sample)):
            window.do_joint_import()
        dialog = window.joint_dialog
        assert dialog.editor.report_label.text().splitlines()[:2] == [
            "Entrarán 111 orientaciones en 1 familia nueva.", "Se dejan fuera 3 orientaciones que ya están en su familia."]
        dialog.reject()
        qapp().processEvents()


# ------------------------------------------------------------ RF-4: what the API reads


def test_rf4_the_description_of_the_import_says_the_files_it_reads():
    from ogr_suprablock.api.ops.joints import joints_import
    from ogr_suprablock.mcp_server.guide import GUIDE

    text = " ".join(joints_import.__doc__.split())
    assert "CSV table" in text and "stereonet program" in text and "recognised by its content" in text
    assert "version 7 or 8" in text and "results file of its version 9" in text  # R02-18
    assert "`joints_import` from a CSV table, a stereonet project or its results file" in " ".join(GUIDE.split())
