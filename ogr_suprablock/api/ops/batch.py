# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The batch calculation: a queue of projects, each computed and its results written (spec 017, RF-12 to RF-17;
decisions 18 to 23, 26).

Each project is opened in a workspace of the batch (never in those of the window: the file does not change and
nothing is saved), its active failures are computed (the probabilistic analysis too) and its results go to one file
in the folder of output chosen: a sheet (Excel) or a section (CSV) per active failure, with the rows and every column
of the table of spec 010 — the same «Export all» writes — and «N/A» where a value does not exist or does not apply. A
summary gives a row per project. A project that does not open or fails is noted with its reason and the batch goes
on; Cancel stops between projects (and within the calculation of one) and the summary is written all the same.

As the reference program (its help, «Batch Compute», and its tutorial 7): a file of results per model, a section or a
sheet per failure, a row per block (per sample block in a probabilistic analysis), «N/A» where no block forms or the
datum does not apply. Better than it: one folder of output, chosen, instead of folders next to the projects.
"""

from __future__ import annotations

import math
import os
import tempfile
from pathlib import Path
from typing import Callable, Sequence

from ogr_suprablock.api.ops.compute import compute as compute_op
from ogr_suprablock.api.ops.project import project_close, project_open
from ogr_suprablock.api.ops.results import NAMES, TITLES, current_data, results_table
from ogr_suprablock.api.ops.support import applied_spacings, search_of, search_text, written_spacings
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import ProjectError, Said, say
from ogr_suprablock.core.project.compute import CalculationCancelled, Cancelled, Progress, active_analyses
from ogr_suprablock.core.project.document import State
from ogr_suprablock.core.views.columns import rows as result_rows

Translate = Callable[[str], str]
SUFFIX = ".ogrsb"
KINDS = ("xlsx", "csv")
#: decision 21: the states of a project of the batch (texts of the interface)
STATES = {"computed": "Computed", "failed": "Calculation failed", "not_opened": "Not opened",
          "not_written": "Not written", "not_computed": "Not computed", "duplicate": "Duplicate"}
#: decision 20: the columns of the summary (texts of the interface); «{failure}» is the name of each failure
#: (R03-04: the spacing of the patterns the project was computed with goes before the file of its results)
COLUMNS = ("Project", "Project File", "State", "Analysis", "Bolt Pattern Spacing", "Results File", "Warnings")
FAILURE_COLUMNS = ("{failure}: Minimum Factor of Safety", "{failure}: Critical Block",
                   "{failure}: Probability of Failure")
#: the kinds of analysis (texts of the interface)
ANALYSIS_TYPES = {False: "Deterministic", True: "Probabilistic"}
#: RF-14: what a value that does not exist or does not apply is written as (a text of the interface)
NOT_APPLICABLE = "N/A"
#: decision 19: the columns of the basal joint of a wedge, «N/A» when the wedge has none
BASAL_COLUMNS = frozenset({"area_basal", "force_basal", "stress_basal", "strength_basal", "trace_basal",
                           "persistence_basal", "basal_joint"})
SUMMARY_NAME = "batch summary"
RESULTS_NAME = "{name} results"
#: the failures in the order of the work flow (specs 004–006)
FAILURES = ("wedge", "planar", "toppling")


def _same(text: str) -> str:
    return text


def _key(path: Path) -> str:
    try:
        return os.path.normcase(str(path.resolve()))
    except OSError:
        return os.path.normcase(os.path.abspath(path))


def queue(paths: Sequence[str | Path]) -> list[Path]:
    """RF-12: the projects of ``paths``: a file as it is, a folder by its .ogrsb files (not those of its folders), in
    the order given (a folder's in the order of their names)."""

    if isinstance(paths, (str, Path)):
        paths = [paths]
    out: list[Path] = []
    for item in paths:
        path = Path(item)
        if path.is_dir():
            out += sorted((p for p in path.iterdir() if p.is_file() and p.suffix.lower() == SUFFIX),
                          key=lambda p: p.name.lower())
        else:
            out.append(path)
    return out


def _check_folder(folder: Path) -> None:
    """Decision 18: the folder of output is made if it is not there, and a file is written and taken away in it; when
    it cannot be, the batch does not start and says why."""

    try:
        folder.mkdir(parents=True, exist_ok=True)
        descriptor, name = tempfile.mkstemp(prefix=".ogr-suprablock-", dir=folder)
        os.close(descriptor)
        os.remove(name)
    except OSError as error:
        raise ApiError(say("batch.output_not_writable", folder=str(folder),
                           reason=error.strerror or str(error))) from None


def _write(path: Path, data: bytes) -> None:
    try:
        path.write_bytes(data)
    except OSError as error:
        raise ApiError(say("report.not_written", name=path.name, reason=error.strerror or str(error))) from None


def _text(said: Said | dict, translate: Translate) -> str:
    if isinstance(said, dict):
        said = Said(said["code"], dict(said.get("fields", {})))
    return said.render(translate)


def _failure_table(workspace: Workspace, project_id: str, analysis: str, translate: Translate) -> tuple[list, list, str]:
    """(header, rows, reason) of the results of ``analysis``: every column of the table of spec 010, every row, the
    values in the units of the project; «N/A» where there is no value (RF-14). A failure that forms no block has one
    row of «N/A», and ``reason`` says why."""

    document = workspace.get(project_id)
    data = current_data(document, analysis)
    table = results_table(workspace, project_id, analysis, columns="all", filtered=False, translate=translate)
    header = [c["header"] for c in table["columns"]]
    keys = [c["key"] for c in table["columns"]]
    na = translate(NOT_APPLICABLE)
    found = result_rows(analysis, data)
    if not found:
        reason = table["message"] or ""
        return header, [[na] * len(header)], reason
    out = []
    for row, source in zip(table["rows"], found):
        no_basal = analysis == "wedge" and source.get("basal") is None
        cells = []
        for key, value, text in zip(keys, row["cells"], row["texts"]):
            if value is None or (no_basal and key in BASAL_COLUMNS):
                cells.append(na)
            elif isinstance(value, float) and math.isinf(value):
                cells.append(text)  # «∞ (stable)», as the export of spec 010
            else:
                cells.append(value)
        out.append(cells)
    return header, out, ""


def _failure_summary(workspace: Workspace, project_id: str, analysis: str) -> dict:
    """Decision 20: the least factor of safety and its block, and the probability of failure in a probabilistic
    result."""

    data = current_data(workspace.get(project_id), analysis)
    out = {"min_fs": data.get("min_fs"), "critical": data.get("critical"), "probability_of_failure": None,
           "blocks": len(result_rows(analysis, data))}
    if "probabilistic" in data:
        from ogr_suprablock.core.probabilistic.summary import summary

        out["probability_of_failure"] = summary(data, analysis).get("probability_of_failure")
    return out


def _results(own: Workspace, project_id: str, entry: dict, translate: Translate) -> list:
    """The sheets of the results of a project and what its entry says of each failure (RF-13, RF-14, RF-17)."""

    document = own.get(project_id)
    project = document.project
    entry["analysis_type"] = "probabilistic" if project.section("settings").probabilistic else "deterministic"
    sheets = []
    failed = False
    states = document.states()
    for analysis in active_analyses(project):
        if analysis not in FAILURES:
            continue
        name = translate(NAMES[analysis])
        if states.get(analysis) is State.FAILED:
            failed = True
            entry["warnings"].append(_text(document.results[analysis].error, translate))
            sheets.append((name, translate(TITLES[analysis]), [translate("ID")], [[translate(NOT_APPLICABLE)]]))
            entry["failures"][analysis] = {"min_fs": None, "critical": None, "probability_of_failure": None,
                                           "blocks": 0, "reason": _text(document.results[analysis].error, _same)}
            continue
        header, rows, reason = _failure_table(own, project_id, analysis, translate)
        found = _failure_summary(own, project_id, analysis)
        found["reason"] = reason or None
        if reason:
            entry["warnings"].append(f"{name}: {reason}")
        entry["failures"][analysis] = found
        sheets.append((name, translate(TITLES[analysis]), header, rows))
    entry["applied_spacings"] = applied_spacings(document)  # R03-04, RF-5
    entry["spacing_text"] = "; ".join(written_spacings(project, s) for s in entry["applied_spacings"] or ())
    search = search_of(document)
    if search is not None and search["state"] in ("not_found", "without_bolts"):
        entry["warnings"].append(search_text(document, translate))
    entry["state"] = "failed" if failed else "computed"
    return sheets


def _summary_rows(entries: list[dict], translate: Translate) -> tuple[list, list]:
    na = translate(NOT_APPLICABLE)
    header = [translate(c) for c in COLUMNS[:4]]
    for analysis in FAILURES:
        name = translate(NAMES[analysis])
        header += [translate(c).format(failure=name) for c in FAILURE_COLUMNS]
    header += [translate(c) for c in COLUMNS[4:]]
    rows = []
    for entry in entries:
        kind = entry.get("analysis_type")
        row = [entry["name"], entry["path"], translate(STATES[entry["state"]]),
               translate(ANALYSIS_TYPES[kind == "probabilistic"]) if kind else na]
        for analysis in FAILURES:
            found = entry["failures"].get(analysis)
            if found is None:
                row += [na, na, na]
                continue
            fs = found["min_fs"]
            row += [na if fs is None else translate("∞ (stable)") if math.isinf(fs) else fs,
                    na if found["critical"] is None else found["critical"],
                    na if found["probability_of_failure"] is None else found["probability_of_failure"]]
        why = list(entry["warnings"]) + ([entry["reason"]] if entry.get("reason") else [])
        row += [entry["spacing_text"] or na, entry["results"] or na, "; ".join(why)]
        rows.append(row)
    return header, rows


def batch_run(workspace: Workspace, paths: Sequence[str], output_folder: str | None = None, kind: str = "xlsx",
              translate: Translate | None = None, cancelled: Cancelled | None = None,
              progress: Progress | None = None) -> dict:
    """RF-12 to RF-17: every project of ``paths`` (.ogrsb files, or folders whose .ogrsb files are taken) opened
    apart, computed (its active failures; the probabilistic analysis too) and its results written to
    «<output_folder>/<name> results.xlsx» (a sheet per active failure) or «… .csv» (a section per failure), as
    ``kind`` says: a row per block (per block of each sample in a probabilistic analysis) with every column of the
    table of results and the units in the header, in the units of the project; «N/A» where a value does not exist or
    does not apply. «<output_folder>/batch summary.xlsx» (or .csv): a row per project with its state, the least factor
    of safety and its block or the probability of failure of each failure, the spacing of its bolt patterns applied in
    the calculation (that of the search when it is optimized), its file of results and its warnings. No
    project changes; a project that does not open or fails is noted with its reason and the batch goes on; the same
    file twice is computed once. A cancelled batch leaves the rest «Not computed» and writes the summary."""

    translate = translate or _same
    cancelled = cancelled or (lambda: False)
    if kind not in KINDS:
        raise ApiError(say("field.choice", path="kind", found=str(kind), allowed=", ".join(KINDS)))
    files = queue(paths)
    if not files:
        raise ApiError(say("batch.empty"))
    if output_folder is None or not str(output_folder).strip():
        raise ApiError(say("batch.no_output"))
    folder = Path(output_folder)
    _check_folder(folder)
    from ogr_suprablock.api.export import csv_sections_bytes, workbook_bytes  # when used: not at start (spec 001)

    own = Workspace(auto_compute=False)
    entries: list[dict] = []
    seen: dict[str, str] = {}
    names_used: set[str] = set()
    stopped = False
    for index, path in enumerate(files):
        entry = {"name": path.stem, "path": str(path), "state": "not_computed", "results": None, "reason": None,
                 "analysis_type": None, "failures": {}, "warnings": [], "applied_spacings": None, "spacing_text": ""}
        entries.append(entry)
        key = _key(path)
        if key in seen:
            entry["state"] = "duplicate"
            entry["reason"] = _text(say("batch.duplicate", name=path.name), translate)
        elif stopped or cancelled():
            stopped = True
        elif not path.is_file() or path.suffix.lower() != SUFFIX:
            entry["state"] = "not_opened"
            entry["reason"] = _text(say("batch.not_a_project", name=path.name), translate)
        else:
            seen[key] = path.name
            stopped = _one(own, path, folder, kind, entry, names_used, translate, cancelled,
                           workbook_bytes, csv_sections_bytes)
        if progress is not None:
            progress(index + 1, len(files))
    header, rows = _summary_rows(entries, translate)
    summary = folder / f"{translate(SUMMARY_NAME)}.{kind}"
    title = translate("Batch Compute")
    _write(summary, workbook_bytes([(title, header, rows)]) if kind == "xlsx"
           else csv_sections_bytes([(title, header, rows)]))
    return {"output_folder": str(folder), "summary": str(summary), "kind": kind, "cancelled": stopped,
            "projects": [{**e, "state_text": translate(STATES[e["state"]])} for e in entries]}


def _one(own: Workspace, path: Path, folder: Path, kind: str, entry: dict, names_used: set[str],
         translate: Translate, cancelled: Cancelled, workbook_bytes, csv_sections_bytes) -> bool:
    """One project of the queue; True when the batch was cancelled during it."""

    try:
        project_id = project_open(own, path, compute=False)["project_id"]
    except ProjectError as error:
        entry["state"] = "not_opened"
        entry["reason"] = _text(error.said, translate)
        return False
    try:
        try:
            compute_op(own, project_id, everything=True, cancelled=cancelled)
        except CalculationCancelled:
            entry["state"] = "not_computed"
            return True
        sheets = _results(own, project_id, entry, translate)
        stem = translate(RESULTS_NAME).format(name=path.stem)
        name, n = stem, 2
        while name.lower() in names_used:
            name = translate(RESULTS_NAME).format(name=f"{path.stem} ({n})")
            n += 1
        names_used.add(name.lower())
        target = folder / f"{name}.{kind}"
        data = workbook_bytes([(sheet, header, rows) for sheet, _title, header, rows in sheets]) if kind == "xlsx" \
            else csv_sections_bytes([(title, header, rows) for _sheet, title, header, rows in sheets])
        try:
            _write(target, data)
        except ProjectError as error:
            entry["state"] = "not_written"
            entry["reason"] = _text(error.said, translate)
            return False
        entry["results"] = str(target)
        return False
    finally:
        project_close(own, project_id, discard=True)


#: the texts this module writes (for the test of texts, rule 2)
TEXTS = (*STATES.values(), *COLUMNS, *FAILURE_COLUMNS, *ANALYSIS_TYPES.values(), NOT_APPLICABLE, SUMMARY_NAME,
         RESULTS_NAME, "Batch Compute", "ID")
