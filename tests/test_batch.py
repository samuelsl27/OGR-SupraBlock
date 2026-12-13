# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017, RF-12 to RF-18 (decisions 18 to 24, 26): the batch calculation through the API and the command line."""

from __future__ import annotations

import math
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

from _batch import read_sections, read_workbook, save, tutorial_1
from _shared import ROOT

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.ops.batch import BASAL_COLUMNS
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.project.model import default_project

DATA = Path(__file__).resolve().parent / "data"


@contextmanager
def _folder():
    path = Path(tempfile.mkdtemp(prefix="ogr-suprablock-batch-"))
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def _flat():
    """A slope face of 20°: no joint daylights, no block forms in any failure."""

    project = default_project("metric_kpa")
    slope = project.section("slope")
    return project.with_section("slope", replace(slope, face=replace(slope.face, dip=20.0)))


def _expected(path: Path, analysis: str) -> tuple[list, list]:
    """The header and the cells the batch must write for ``analysis`` of the project at ``path``: the table of spec 010
    with every column and every row, computed apart (RF-6), «N/A» where there is no value or no basal joint."""

    from ogr_suprablock.core.views.columns import rows

    workspace = Workspace(auto_compute=True)
    pid = call(workspace, "project_open", path=str(path))["project_id"]
    table = call(workspace, "results_table", project_id=pid, analysis=analysis, columns="all", filtered=False)
    data = workspace.get(pid).results[analysis].data
    keys = [c["key"] for c in table["columns"]]
    cells = []
    for row, source in zip(table["rows"], rows(analysis, data)):
        no_basal = analysis == "wedge" and source.get("basal") is None
        cells.append(["N/A" if v is None or (no_basal and k in BASAL_COLUMNS) else
                      t if isinstance(v, float) and math.isinf(v) else v
                      for k, v, t in zip(keys, row["cells"], row["texts"])])
    return [c["header"] for c in table["columns"]], cells


def _same(found: str, expected) -> bool:
    if isinstance(expected, str):
        return found == expected
    return float(found) == float(expected)  # every digit (repr): bit for bit


def _stamp(path: Path) -> tuple[bytes, int]:
    return path.read_bytes(), path.stat().st_mtime_ns


def test_rf12_rf13_rf15_each_project_gives_its_results_whole_and_no_project_changes():
    with _folder() as folder:
        projects = folder / "projects"
        projects.mkdir()
        default = save(default_project("metric_kpa"), folder / "default.ogrsb")
        first = save(tutorial_1(), projects / "a tutorial 1.ogrsb")
        second = save(_flat(), projects / "b flat.ogrsb")
        (projects / "notes.txt").write_text("not a project", encoding="utf-8")
        before = {p: _stamp(p) for p in (default, first, second)}
        steps = []
        result = call(Workspace(), "batch_run", paths=[str(default), str(projects)],
                      output_folder=str(folder / "out"), progress=lambda done, total: steps.append((done, total)))
        assert steps == [(1, 3), (2, 3), (3, 3)]  # RF-16: by file
        assert not result["cancelled"] and result["kind"] == "xlsx"
        assert [p["name"] for p in result["projects"]] == ["default", "a tutorial 1", "b flat"]  # the folder's .ogrsb
        assert [p["state"] for p in result["projects"]] == ["computed"] * 3
        assert {p: _stamp(p) for p in before} == before  # RF-15: byte for byte, and not even touched
        for entry, path in zip(result["projects"], (default, first, second)):
            assert Path(entry["results"]) == folder / "out" / f"{path.stem} results.xlsx"
            sheets = read_workbook(Path(entry["results"]).read_bytes())
            assert list(sheets) == ["Wedge", "Planar", "Toppling"]  # RF-13: a sheet per active failure
            for sheet, analysis in zip(sheets.values(), ("wedge", "planar", "toppling")):
                header, cells = _expected(path, analysis)
                assert sheet[0] == header
                if not cells:  # RF-14: no block, one row of N/A
                    assert sheet[1:] == [["N/A"] * len(header)], (path, analysis)
                    continue
                assert len(sheet) == len(cells) + 1
                for got, want in zip(sheet[1:], cells):
                    assert all(_same(g, w) for g, w in zip(got, want)), (path, analysis, got, want)
        # RF-14: the default wedge has no basal joint: N/A, never a zero
        wedge = read_workbook(Path(result["projects"][0]["results"]).read_bytes())["Wedge"]
        basal = [i for i, h in enumerate(wedge[0]) if "Basal" in h]
        assert basal and all(wedge[1][i] == "N/A" for i in basal)
        flat = result["projects"][2]
        assert all(f["min_fs"] is None and f["blocks"] == 0 and f["reason"] for f in flat["failures"].values())
        assert any(w.startswith("Wedge: ") for w in flat["warnings"])
        # the summary: a row per project, the least FS and its block of each failure
        summary = read_workbook(Path(result["summary"]).read_bytes())["Batch Compute"]
        assert Path(result["summary"]) == folder / "out" / "batch summary.xlsx"
        head = summary[0]
        assert head[:4] == ["Project", "Project File", "State", "Analysis"] and head[-2:] == ["Results File",
                                                                                            "Warnings"]
        row = dict(zip(head, summary[2]))
        workspace = Workspace()
        pid = call(workspace, "project_open", path=str(first))["project_id"]
        for analysis, name in (("wedge", "Wedge"), ("planar", "Planar"), ("toppling", "Toppling")):
            table = call(workspace, "results_table", project_id=pid, analysis=analysis)
            assert float(row[f"{name}: Minimum Factor of Safety"]) == table["min_fs"]
            assert int(row[f"{name}: Critical Block"]) == table["critical"]
            assert row[f"{name}: Probability of Failure"] == "N/A"
        assert row["State"] == "Computed" and row["Analysis"] == "Deterministic"
        assert dict(zip(head, summary[3]))["Wedge: Minimum Factor of Safety"] == "N/A"


def test_rf16_rf17_a_project_that_fails_is_noted_and_the_batch_goes_on_and_the_same_file_is_computed_once():
    with _folder() as folder:
        good = save(default_project("metric_kpa"), folder / "good.ogrsb")
        broken = folder / "broken.ogrsb"
        broken.write_text("{not json", encoding="utf-8")
        later = folder / "later.ogrsb"
        later.write_text((DATA / "format_v1.ogrsb").read_text(encoding="utf-8").replace('"format_version": 1',
                                                                                         '"format_version": 999'),
                         encoding="utf-8")
        old = folder / "old.ogrsb"
        shutil.copyfile(DATA / "format_v1.ogrsb", old)
        old_bytes = old.read_bytes()
        result = call(Workspace(), "batch_run", paths=[str(good), str(broken), str(later), str(folder / "none.ogrsb"),
                                                     str(folder / "notes.txt"), str(old), str(good)],
                      output_folder=str(folder / "out"), kind="csv")
        states = [p["state"] for p in result["projects"]]
        assert states == ["computed", "not_opened", "not_opened", "not_opened", "not_opened", "computed",
                          "duplicate"], states
        reasons = [p["reason"] for p in result["projects"]]
        assert "not valid JSON" in reasons[1] and "format version 999" in reasons[2]
        assert "is not a project file" in reasons[4] and "already in the queue" in reasons[6]
        assert old.read_bytes() == old_bytes  # an old format, converted in memory only
        sections = read_sections(Path(result["summary"]))
        rows = sections["Batch Compute"][1]
        assert [r[2] for r in rows] == ["Computed", "Not opened", "Not opened", "Not opened", "Not opened",
                                        "Computed", "Duplicate"]
        tables = read_sections(Path(result["projects"][0]["results"]))
        assert list(tables) == ["Wedge Results", "Planar Results", "Toppling Results"]  # RF-13: a section each


def test_rf16_cancel_stops_between_projects_and_the_summary_is_written():
    with _folder() as folder:
        paths = [save(default_project("metric_kpa"), folder / f"p{i}.ogrsb") for i in range(3)]
        done = []
        result = call(Workspace(), "batch_run", paths=[str(p) for p in paths], output_folder=str(folder / "out"),
                      cancelled=lambda: len(done) >= 1, progress=lambda d, t: done.append(d))
        assert result["cancelled"] and [p["state"] for p in result["projects"]] == ["computed", "not_computed",
                                                                                   "not_computed"]
        assert Path(result["summary"]).is_file() and not (folder / "out" / "p1 results.xlsx").exists()


def test_decision18_the_queue_and_the_folder_of_output_are_checked_before_anything():
    workspace = Workspace()
    with _folder() as folder:
        path = save(default_project("metric_kpa"), folder / "p.ogrsb")
        for arguments, code in (({"paths": [], "output_folder": str(folder)}, "batch.empty"),
                                ({"paths": [str(path)], "output_folder": ""}, "batch.no_output"),
                                ({"paths": [str(path)], "output_folder": str(folder), "kind": "ods"}, "field.choice"),
                                ({"paths": [str(path)], "output_folder": str(path)}, "batch.output_not_writable")):
            try:
                call(workspace, "batch_run", **arguments)
            except ApiError as error:
                assert error.said.code == code, (arguments, error.said.code)
            else:
                raise AssertionError(arguments)
        assert sorted(p.name for p in folder.iterdir()) == ["p.ogrsb"]  # nothing written


def test_decision26_from_the_window_the_files_are_in_its_language_and_two_projects_of_one_name_do_not_collide():
    from ogr_suprablock.i18n import spanish

    words = spanish()
    with _folder() as folder:
        (folder / "a").mkdir()
        (folder / "b").mkdir()
        one = save(default_project("metric_kpa"), folder / "a" / "talud.ogrsb")
        two = save(default_project("metric_kpa"), folder / "b" / "talud.ogrsb")
        result = call(Workspace(), "batch_run", paths=[str(one), str(two)], output_folder=str(folder / "out"),
                      kind="csv", translate=lambda text: words.get(text, text))
        names = sorted(p.name for p in (folder / "out").iterdir())
        assert names == ["resumen del lote.csv", "talud (2) resultados.csv", "talud resultados.csv"], names
        assert [p["state_text"] for p in result["projects"]] == ["Calculado", "Calculado"]
        tables = read_sections(folder / "out" / "talud resultados.csv")
        assert list(tables) == ["Resultados de la cuña", "Resultados de la plana", "Resultados del vuelco"], list(tables)
        summary = read_sections(folder / "out" / "resumen del lote.csv")
        assert summary["Cálculo por lotes"][0][:3] == ["Proyecto", "Fichero del proyecto", "Estado"]


def test_rf13_a_probabilistic_project_gives_a_row_per_block_of_each_sample_and_its_probability():
    with _folder() as folder:
        project = default_project("metric_kpa")
        settings = replace(project.section("settings"), probabilistic=True, samples=12, sampling="monte_carlo")
        joints = project.section("joints")
        from ogr_suprablock.core.probabilistic.distribution import Distribution

        prop = replace(joints.properties[0], distributions={"friction_angle": Distribution("normal", 3.0, 9.0, 9.0)})
        project = project.with_section("settings", settings).with_section("joints", replace(joints, properties=(prop,)))
        path = save(project, folder / "random.ogrsb")
        result = call(Workspace(), "batch_run", paths=[str(path)], output_folder=str(folder), kind="csv")
        entry = result["projects"][0]
        assert entry["analysis_type"] == "probabilistic"
        tables = read_sections(Path(entry["results"]))
        workspace = Workspace()
        pid = call(workspace, "project_open", path=str(path))["project_id"]
        summary = call(workspace, "probabilistic_summary", project_id=pid)["summaries"]
        for title, analysis in (("Wedge Results", "wedge"), ("Planar Results", "planar")):
            header, rows = tables[title]
            assert header[1] == "Sample"
            table = call(workspace, "results_table", project_id=pid, analysis=analysis, filtered=False)
            assert len(rows) == table["total"] and [int(r[1]) for r in rows] == [r["cells"][1] for r in table["rows"]]
            assert entry["failures"][analysis]["probability_of_failure"] == \
                summary[analysis]["probability_of_failure"]


def test_rf18_the_batch_runs_from_the_command_line():
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    with _folder() as folder:
        path = save(default_project("metric_kpa"), folder / "slope.ogrsb")
        broken = folder / "broken.ogrsb"
        broken.write_text("{", encoding="utf-8")
        done = subprocess.run([sys.executable, "-m", "ogr_suprablock", "--batch", str(path), "--output",
                               str(folder / "out"), "--format", "csv"], capture_output=True, text=True, timeout=120,
                              env=env)
        assert done.returncode == 0, done.stderr
        assert "slope: Computed" in done.stdout and (folder / "out" / "slope results.csv").is_file()
        failed = subprocess.run([sys.executable, "-m", "ogr_suprablock.api.batch_cli", str(path), str(broken),
                                 "--output", str(folder / "out2")], capture_output=True, text=True, timeout=120,
                                env=env)
        assert failed.returncode == 1 and "broken: Not opened" in failed.stdout
        assert (folder / "out2" / "slope results.xlsx").is_file()
        bad = subprocess.run([sys.executable, "-m", "ogr_suprablock.api.batch_cli", str(path)], capture_output=True,
                             text=True, timeout=120, env=env)
        assert bad.returncode == 2 and "--output" in bad.stderr
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'ogr-suprablock-batch = "ogr_suprablock.api.batch_cli:main"' in pyproject
