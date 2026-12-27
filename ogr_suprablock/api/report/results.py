# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The sections of the report with the results (spec 016, RF-4, RF-5, RF-7; plan, «Capas y archivos»).

- the summary of the results: the minimum factor of safety of each failure (or its probability of failure), its
  critical block and the forces that can only raise its factor (B11), the mode filter and the limits of the scaling
  used (spec 015), the sampling and the seed used (spec 012), the blocks stable without limit kept apart (B11);
- the data of the block in view of each failure (the critical one unless the window says another), as the details of
  spec 010 give them, and the blocks of the toppling joint; with bolts, the bolts of the wedge or the planar block and
  their sums (R02-12, RF-4);
- the table of the blocks of each failure with the filter applied (spec 010, RF-14): the N of least factor when there
  are more (the whole table goes to CSV).

A failure whose results do not belong to the model says so instead of its numbers.
"""

from __future__ import annotations

from typing import Mapping

from ogr_suprablock.api.ops.results import (
    NAMES,
    block_bolts,
    angle_limit_of,
    crack_note_of,
    favourable_names,
    lower_limit_note_of,
    modes_note_of,
    result_details,
    results_table,
    toppling_blocks,
)
from ogr_suprablock.api.ops.support import search_of, search_text
from ogr_suprablock.api.report import html
from ogr_suprablock.api.report.context import Context
from ogr_suprablock.api.report.inputs import mode_filter_text, scale_text
from ogr_suprablock.api.report.texts import CHOICES, RESULT_TEXTS
from ogr_suprablock.core.messages import Said
from ogr_suprablock.core.project.compute import ANALYSES
from ogr_suprablock.core.project.document import State
from ogr_suprablock.core.views.columns import context, toppling_row_name

FAILURES = ("wedge", "planar", "toppling")



def _counted(key: str, count: int) -> str:
    """Review R01-23, RF-3: the key of a note of the report in the singular when it counts one block."""

    return f"{key}_one" if count == 1 else key

def _name(ctx: Context, analysis: str) -> str:
    return ctx.t(CHOICES[analysis])


def _rows_of(analysis: str, data: Mapping) -> list:
    return list(data.get({"wedge": "wedges", "planar": "blocks", "toppling": "orientations"}[analysis]) or [])


def _state(ctx: Context, analysis: str):
    """(state, data or None, message or None) of ``analysis``."""

    document = ctx.document
    state = document.state_of(analysis)
    result = document.results.get(analysis)
    if state is State.CURRENT:
        return state, result.data, None
    if state is State.DISABLED:
        return state, None, ctx.t(RESULT_TEXTS["disabled"])
    if state is State.FAILED:
        return state, None, ctx.t(RESULT_TEXTS["failed"]).format(message=result.error.render(ctx.t))
    return state, None, ctx.t(RESULT_TEXTS["not_current"])


def _reason(ctx: Context, data: Mapping) -> str:
    reason = data.get("reason")
    text = ctx.t(RESULT_TEXTS["no_blocks"])
    if reason:
        text += ": " + Said(reason["code"], reason.get("fields", {})).render(ctx.t)
    return text


def _left_out(data: Mapping) -> int:
    """The blocks of a result under the minimum size (review R01-12)."""

    return sum(1 for r in data.get("excluded") or () if r.get("excluded_by") == "minimum_size")


def _active(ctx: Context) -> list[str]:
    settings = ctx.project.section("settings")
    return [a for a in FAILURES if a in ANALYSES and settings.analyses.get(a)]


def favourable_line(ctx: Context, row: Mapping) -> str:
    found = favourable_names(row.get("favourable", ()), ctx.t)
    if not found:
        return ctx.t(RESULT_TEXTS["favourable_none"])
    return ctx.t(RESULT_TEXTS["favourable"]).format(items=", ".join(found))


def _critical_row(analysis: str, data: Mapping) -> Mapping | None:
    critical = data.get("critical")
    return next((r for r in _rows_of(analysis, data) if r.get("id") == critical), None)


def _probability(value) -> str:
    return "—" if value is None else f"{float(value):.4f} ({100.0 * float(value):.2f} %)"


def results_summary(ctx: Context) -> str | None:
    analyses = _active(ctx)
    if not analyses:
        return None
    t = ctx.t
    search = search_of(ctx.document)
    body = []
    for analysis in analyses:
        name = _name(ctx, analysis)
        body.append(html.heading(2, name))
        state, data, message = _state(ctx, analysis)
        if data is None:
            body.append(html.paragraph(message, "warning"))
            continue
        if not _rows_of(analysis, data):
            body.append(html.paragraph(_reason(ctx, data), "warning"))
            left = _left_out(data)
            if left:  # review R01-12, RF-2: how many the minimum size leaves out, also when it leaves out every one
                body.append(html.paragraph(ctx.t(RESULT_TEXTS[_counted("minimum_size", left)]).format(count=left),
                                           "note"))
            continue
        rows = []
        probabilistic = data.get("probabilistic")
        if probabilistic is not None:
            from ogr_suprablock.core.probabilistic.summary import default_cap, summary

            cap = default_cap(analysis)  # review R02-09, RF-1
            found = summary(data, analysis, cap)
            cap_text, kind = ("", "") if cap is None else (f"{cap:g}", "_capped")
            design = ctx.number(found["design_fs"], "safety_factor")
            rows += [(t(RESULT_TEXTS["probability"]).format(analysis=name, design=design),
                      _probability(found["probability_of_failure"])),
                     (t(RESULT_TEXTS["sliding"]).format(analysis=name),  # R01-08, RF-4
                      _probability(found["probability_of_sliding"])),
                     (t(RESULT_TEXTS["generated"]), str(found["generated"])),
                     (t(RESULT_TEXTS["valid"]), str(found["valid"])),
                     (t(RESULT_TEXTS["failed_blocks"]), str(found["failed"])),
                     *([(t(RESULT_TEXTS["discarded"]), str(found["discarded"]))]  # review R01-12, RF-2
                       if found.get("discarded") else []),
                     (t(RESULT_TEXTS[f"mean_fs{kind}"]).format(cap=cap_text), ctx.number(found["mean"], "safety_factor")),
                     (t(RESULT_TEXTS[f"std_fs{kind}"]).format(cap=cap_text), ctx.number(found["std"], "safety_factor")),
                     (t(RESULT_TEXTS["reliability"]), ctx.number(found["reliability_normal"]))]
        # «lower»: the name inside a sentence, for the languages that write it so («análisis de cuña»)
        rows += [(t(RESULT_TEXTS["min_fs"]).format(analysis=name, lower=name.lower()),
                  ctx.number(data.get("min_fs"), "safety_factor")),
                 (t(RESULT_TEXTS["critical"]), str(data.get("critical")))]
        body.append(html.pairs(rows))
        if search is not None and search["state"] == "not_found":  # R03-04, RF-3: beside the factor of safety
            body.append(html.paragraph(search_text(ctx.document, t), "warning"))
        critical = _critical_row(analysis, data)
        if critical is not None:
            body.append(html.paragraph(favourable_line(ctx, critical), "note"))
            angle = angle_limit_of(analysis, data, critical, ctx.t)  # R01-04, RF-2
            if angle:
                body.append(html.paragraph(angle, "note"))
            crack = crack_note_of(critical, ctx.t)  # R01-34, RF-2
            if crack:
                body.append(html.paragraph(crack, "note"))
            lower = lower_limit_note_of(critical, ctx.t)  # review R01-28, RF-2
            if lower:
                body.append(html.paragraph(lower, "note"))
            modes = modes_note_of(analysis, critical, ctx.t)  # R02-06, RF-3
            if modes:
                body.append(html.paragraph(modes, "note"))
        if probabilistic is not None:
            if found["by_combination"]:  # R03-03, RF-6
                body.append(html.paragraph(t(RESULT_TEXTS["by_combination"]), "note"))
            if found["infinite"]:
                body.append(html.paragraph(t(RESULT_TEXTS[_counted(f"infinite{kind}", found["infinite"])]).format(
                    count=found["infinite"]), "note"))
            if found.get("capped"):  # review R02-09, RF-1b
                body.append(html.paragraph(t(RESULT_TEXTS[_counted("capped", found["capped"])]).format(
                    count=found["capped"], cap=cap_text), "note"))
            body.append(html.paragraph(t(RESULT_TEXTS[_counted("sampling", probabilistic["samples"])]).format(
                method=ctx.choice(probabilistic["method"]), samples=probabilistic["samples"],
                seed=probabilistic["seed"]), "note"))
        used = data.get("mode_filter") or {}
        if used.get("applied") and used.get("excludes"):
            body.append(html.paragraph(t(RESULT_TEXTS["mode_filter"]).format(
                modes=mode_filter_text(ctx, used["excludes"])), "note"))
        left = _left_out(data)
        if left:  # review R01-12, RF-2: how many the minimum size leaves out
            body.append(html.paragraph(t(RESULT_TEXTS[_counted("minimum_size", left)]).format(count=left), "note"))
        limits = (data.get("scale") or {}).get("limits") or {}
        if limits:
            body.append(html.paragraph(t(RESULT_TEXTS["scaling"]).format(limits=scale_text(ctx, limits)), "note"))
    return "".join(body)


def block_data(ctx: Context, viewed: Mapping | None = None) -> str | None:
    viewed = viewed or {}
    t = ctx.t
    body = []
    for analysis in _active(ctx):
        _state_, data, _message = _state(ctx, analysis)
        if data is None or not _rows_of(analysis, data):
            continue
        block = viewed.get(analysis) or data.get("critical")
        try:
            details = result_details(ctx.workspace, ctx.project_id, analysis, block, ctx.t)
        except Exception:  # the block in view is no longer in the result: the critical one
            block = data.get("critical")
            details = result_details(ctx.workspace, ctx.project_id, analysis, block, ctx.t)
        name = _name(ctx, analysis)
        row = next((r for r in _rows_of(analysis, data) if r.get("id") == block), {})
        if analysis == "toppling" and "joint" in row:  # review R01-27, RF-1: a row of the toppling is a joint
            where = context(ctx.project)
            if where["several_sets"]:  # review R02-21, RF-1: by its set and its number in it
                heading = t(RESULT_TEXTS["block_data_toppling_set"]).format(
                    analysis=name, joint=toppling_row_name(row, where).shown(t))
            else:
                heading = t(RESULT_TEXTS["block_data_toppling"]).format(analysis=name, lower=name.lower(),
                                                                        joint=row["joint"], block=block)
        else:
            heading = t(RESULT_TEXTS["block_data"]).format(analysis=name, lower=name.lower(), block=block)
        body.append(html.heading(2, heading))
        rows = [(f"{item['name']} ({item['unit']})" if item["unit"] else item["name"], item["text"])
                for item in details["items"]]
        body.append(html.pairs(rows))
        body.append(html.paragraph(favourable_line(ctx, row), "note"))
        if details.get("angle_limit"):  # R01-04, RF-2
            body.append(html.paragraph(details["angle_limit"], "note"))
        if details.get("crack_note"):  # R01-34, RF-2
            body.append(html.paragraph(details["crack_note"], "note"))
        if details.get("waviness_note"):  # review R01-27, RF-4
            body.append(html.paragraph(details["waviness_note"], "note"))
        if details.get("lower_limit_note"):  # review R01-28, RF-2
            body.append(html.paragraph(details["lower_limit_note"], "note"))
        if details.get("modes_note"):  # R02-06, RF-3
            body.append(html.paragraph(details["modes_note"], "note"))
        if analysis in ("wedge", "planar") and any(i["key"] == "bolt_count" for i in details["items"]):
            bolts = block_bolts(ctx.workspace, ctx.project_id, analysis, block, ctx.t)  # R02-12, RF-4
            body.append(html.heading(3, bolts["title"]))
            if bolts["rows"]:
                body.append(ctx.grid([c["header"] for c in bolts["columns"]], [r["texts"] for r in bolts["rows"]],
                                     numbers=tuple(i for i, c in enumerate(bolts["columns"])
                                                   if c["quantity"] != "text")))
            body.append(html.paragraph(bolts["summary"], "note"))
        if analysis == "toppling":
            table = toppling_blocks(ctx.workspace, ctx.project_id, block, ctx.t)
            body.append(html.heading(3, table["title"]))
            body.append(html.paragraph(table["note"], "note"))  # review R01-27, RF-5
            body.append(ctx.grid([c["header"] for c in table["columns"]], [r["texts"] for r in table["rows"]],
                                  numbers=tuple(range(1, len(table["columns"])))))
    return "".join(body) or None


def block_table(ctx: Context) -> str | None:
    t = ctx.t
    limit = ctx.project.section("report").table_rows
    body = []
    for analysis in _active(ctx):
        _state_, data, _message = _state(ctx, analysis)
        if data is None or not _rows_of(analysis, data):
            continue
        table = results_table(ctx.workspace, ctx.project_id, analysis, translate=ctx.t)
        body.append(html.heading(2, t(RESULT_TEXTS["table_of"]).format(analysis=_name(ctx, analysis))))
        if table["filter"]:
            body.append(html.paragraph(t(RESULT_TEXTS["filter"]).format(name=table["filter"]), "note"))
        rows = table["rows"]
        if len(rows) > limit:
            keys = [c["key"] for c in table["columns"]]
            if "fs" in keys:
                at = keys.index("fs")
                rows = sorted(rows, key=lambda r: (r["cells"][at] is None, r["cells"][at] if r["cells"][at] is not None
                                                   else 0.0))
            rows = rows[:limit]
            body.append(html.paragraph(t(RESULT_TEXTS[_counted("table_rows", limit)]).format(shown=limit,
                                                                                         total=len(table["rows"])),
                                       "note"))
        if table["message"]:
            body.append(html.paragraph(table["message"], "note"))
        numbers = tuple(i for i, c in enumerate(table["columns"]) if c["quantity"] not in ("text",))
        body.append(ctx.grid([c["header"] for c in table["columns"]], [r["texts"] for r in rows], numbers))
    return "".join(body) or None


__all__ = ["results_summary", "block_data", "block_table", "NAMES"]
