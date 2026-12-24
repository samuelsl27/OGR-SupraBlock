# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R02-18: joints from the projects of version 7 and the results file of version 9 of the stereonet program.

OGR-CoreBlock 011 reads them (v0.1.28). Here: what the import of this program gives with them, against the results the
tutorials of the reference program publish with those very files, and against the same examples in version 8. The files
are third-party material, never versioned (rule 9): they are looked for under ``../Referencias/`` by their folder and
name, and the test is skipped with the reason when they are not there."""

from __future__ import annotations

import io
import unittest
import zipfile

import numpy as np
from _gui import answers, folder, program, qapp

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.joints.importing import read_joint_file
from ogr_suprablock.core.messages import ProjectError
from ogr_ui.i18n import set_language
from test_joints_import import REFERENCES

SAMPLES = REFERENCES / "Ejemplos" / "Estereografico"
#: the examples of version 7 whose poles are imported (the other three have only rows this program leaves out)
EXAMPLES = ("EXAMPCAV", "EXAMPFLD", "EXAMPLE", "EXAMPMIN", "EXAMPPIT", "EXAMPROS", "EXAMPSTR", "Joint Spacing")


def _sample(kind: str, stem: str):
    """The sample ``stem`` of a folder. Beside each results file is the project of version 9 it came from, which is
    not read: the results file is the one that is."""

    for path in sorted((SAMPLES / kind).glob(f"{stem}.*")):
        if path.stem == stem:
            if kind != "Resultados_v9":
                return path
            try:
                read_joint_file(path)
            except ProjectError:
                continue
            return path
    raise unittest.SkipTest(f"the sample {stem!r} is not under {SAMPLES / kind}")


def _imported(path, **options):
    workspace = Workspace()
    pid = call(workspace, "project_new")["project_id"]
    report = call(workspace, "joints_import", project_id=pid, path=str(path), compute=False, **options)["import"]
    return workspace, pid, report


def _families(workspace, pid) -> list[dict]:
    return call(workspace, "joints_get", project_id=pid)["joints"]["families"]


# ------------------------------------------------------------ RF-1: the results file of version 9


def test_rf1_the_results_of_the_tutorial_of_one_list_are_those_of_its_project():
    from test_joints_import import sample

    results = _sample("Resultados_v9", "Tutorial 2")
    project = sample("Tutorial 2", "Tutorial 2")
    planes = []
    for path in (results, project):
        workspace, pid, report = _imported(path, keep_sets=False, target="f1", replace=True)
        assert (report["orientations"], report["repeated"]) == (111, 3)
        [family] = _families(workspace, pid)
        planes.append([(o["dip"], o["dip_direction"]) for o in family["orientations"]])
    assert np.allclose(planes[0], planes[1], rtol=0, atol=1e-9)


def test_rf1_the_results_of_the_tutorial_of_several_sets_give_its_published_factors_of_safety():
    """Published: 0.342, 0.342 and 0.814 with every set; 0.357, 0.342 and 0.880 with the sets 2, 4 and 6."""

    workspace, pid, report = _imported(_sample("Resultados_v9", "Tutorial 8"))
    assert (report["orientations"], report["repeated"], report["skipped"]) == (283, 20, [])
    families = _families(workspace, pid)
    assert [len(f["orientations"]) for f in families] == [22, 16, 1, 45, 57, 14, 79, 49]
    for chosen, published in ((range(8), (0.342, 0.342, 0.814)), ((1, 3, 5), (0.357, 0.342, 0.880))):
        for index, family in enumerate(families):
            family["included"] = index in chosen
        call(workspace, "joint_orientations_set", project_id=pid, families=families, compute=True)
        for analysis, fs in zip(("wedge", "planar", "toppling"), published):
            got = call(workspace, "results_table", project_id=pid, analysis=analysis)["min_fs"]
            assert abs(got - fs) <= 5e-4, (list(chosen), analysis, got, fs)


# ------------------------------------------------------------ RF-2: the projects of version 7


def test_rf2_the_examples_of_version_7_give_what_the_same_ones_give_in_version_8():
    for stem in EXAMPLES:
        old, new = (read_joint_file(_sample(kind, stem)) for kind in ("Version_7", "Version_8"))
        assert old.version.startswith("7.") and new.version.startswith("8."), stem
        assert len(old.dip) > 0
        for name in ("dip", "dip_direction", "quantity", "terzaghi"):
            assert np.array_equal(getattr(old, name), getattr(new, name), equal_nan=True), (stem, name)
        assert _imported(_sample("Version_7", stem), keep_sets=False)[2]["orientations"] > 0, stem


# ------------------------------------------------------------ RF-3, RF-4: what is refused, and what is said


def _refusal(reason: str, found: str | None):
    """What the import says when the core refuses a file with ``reason``."""

    from ogr_coreblock.io import JointImport, JointImportError

    def refuse(*_args, **_kwargs):
        raise JointImportError(reason, found)

    before = JointImport.__dict__["from_file"]
    JointImport.from_file = staticmethod(refuse)
    try:
        read_joint_file("joints")
    except ProjectError as error:
        return error.said
    finally:
        JointImport.from_file = before
    raise AssertionError("read")


def test_rf4_a_damaged_file_and_one_without_a_version_say_so_in_both_languages():
    from ogr_suprablock.i18n import spanish

    damaged, missing = _refusal("archive_damaged", "data"), _refusal("version_unknown", None)
    assert (damaged.code, damaged.english) == ("import.archive_damaged", "joints: the file is damaged or incomplete (data)")
    assert (missing.code, missing.english) == ("import.version_missing",
                                               "joints: the file does not say its version, so it is not read")
    assert _refusal("version_unknown", "6.0").code == "import.version_unknown"
    assert damaged.render(spanish().__getitem__) == "joints: el fichero está dañado o incompleto (data)"
    assert missing.render(spanish().__getitem__) == "joints: el fichero no dice su versión y no se lee"


def test_rf3_a_results_file_cut_in_half_is_refused_as_damaged():
    raw = _sample("Resultados_v9", "Tutorial 2").read_bytes()
    with folder() as where:
        path = where / "cut"
        path.write_bytes(raw[:len(raw) // 2])
        try:
            read_joint_file(path)
        except ProjectError as error:
            assert error.said.code == "import.archive_damaged", error.said
        else:
            raise AssertionError("read")


def test_rf3_a_damaged_project_is_refused_as_damaged():
    """OGR-CoreBlock v0.1.29: before, the error of the ZIP library went through."""

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("data", "a line of the project\n" * 50)
    whole = buffer.getvalue()
    start = 30 + len("data")
    broken = whole[:start] + bytes([whole[start] ^ 0xFF]) + whole[start + 1:]
    with folder() as where:
        for name, raw in (("cut", whole[:len(whole) // 2]), ("broken", broken)):
            path = where / name
            path.write_bytes(raw)
            try:
                read_joint_file(path)
            except ProjectError as error:
                assert error.said.code == "import.archive_damaged", (name, error.said)
            else:
                raise AssertionError(name)


def test_rf4_every_key_of_a_results_file_that_is_not_imported_has_its_words():
    from ogr_suprablock.gui.joint_dialogs import _not_imported_text

    keys = ("other_files", "other_data", "set_statistics", "user_planes", "traverses", "spacing_statistics",
            "persistence_statistics")
    with program():
        english = [_not_imported_text(k) for k in keys]
        set_language("es")
        spanish = [_not_imported_text(k) for k in keys]
    for key, one, other in zip(keys, english, spanish):
        assert "_" not in one and one != key and other != one, (key, one, other)


def test_rf4_the_dialog_says_what_a_results_file_brings_and_what_is_left_out():
    path = _sample("Resultados_v9", "Tutorial 8")
    with program() as app:
        for language, lines in (("en", ["283 orientations will come in 8 new joint sets.",
                                        "20 orientations already in their set are left out.",
                                        "Not imported: the other data inside the file, the statistics of the sets "
                                        "(computed here)."]),
                                ("es", ["Entrarán 283 orientaciones en 8 familias nuevas.",
                                        "Se dejan fuera 20 orientaciones que ya están en su familia.",
                                        "No se importa: los otros datos que lleva dentro, las estadísticas de las "
                                        "familias (se calculan aquí)."])):
            set_language(language)
            window = app.new_project()
            with answers(joint_file=lambda w: str(path)):
                window.do_joint_import()
            dialog = window.joint_dialog
            assert dialog.editor.report_label.text().splitlines() == lines
            dialog.reject()
            qapp().processEvents()
