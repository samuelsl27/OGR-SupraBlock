# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The table of results, its export, the details of a block, the views of the project and the geometry of a block
(spec 010, RF-10 to RF-17, RF-23, RF-25, RF-30, RF-31; plan, «API»).

The table is the catalogue of :mod:`ogr_suprablock.core.views.columns` applied to the current result of a failure:
the cells in the unit system of the project (the value converted, and its text with the decimals of the display
options), the header with its unit, the filter applied (RF-14) and the critical row (RF-12). Texts are English unless
the caller gives ``translate`` (the window gives ``tr``). A change of the views is one step of the history with its
name and never leaves a result out of date (RF-30). Spec 017 exposes these by MCP.
"""

from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import numpy as np
from ogr_coreblock.units import Quantity
from ogr_coreblock.units.convert import from_internal
from ogr_coreblock.units.display import Decimals, write

from ogr_suprablock.api import units as unit_systems
from ogr_suprablock.api.ops.project import project_summary
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import Said, Term, say
from ogr_suprablock.core.project.compute import ANALYSES
from ogr_suprablock.core.project.document import State
from ogr_suprablock.core.views.columns import (
    BASAL_KEYS,
    BOLT_KEYS,
    COLUMNS,
    JOINT_NUMBER_NOTE,
    SET_COLUMNS,
    SHOTCRETE_KEYS,
    ROUNDING,
    WHOLE,
    HELD_TEXT,
    Column,
    HeldInfinity,
    Text,
    block_bolt_context,
    block_bolt_rows,
    column,
    context,
    probabilistic_columns,
    rows,
    mode_name,
    toppling_block_rows,
    toppling_row_name,
    value,
)
from ogr_suprablock.core.views.filters import (
    NamedFilter,
    QuickFilter,
    check_names,
    counts,
    filter_fields,
    filter_file,
    read_filter,
    read_filter_file,
    write_filter,
)
from ogr_suprablock.core.views.model import Views, check_views, display_copy, read_display
from ogr_suprablock.core.views.section import VIEWS

#: the names of the steps (texts of the interface, RF-30)
COLUMNS_STEP = "Table columns"
FILTERS_STEP = "Result filters"
DISPLAY_STEP = "Display options"
#: the title of the table of each failure (RF-10)
TITLES = {"wedge": "Wedge Results", "planar": "Planar Results", "toppling": "Toppling Results",
          "toppling_blocks": "Toppling Block Details"}
#: the English names of the failures
NAMES = {"wedge": "Wedge", "planar": "Planar", "toppling": "Toppling"}
#: the title of the column of the blocks the mode filter excludes (spec 015, RF-4; a text of the interface)
EXCLUDED_TITLE = "Excluded By"
#: the forces that can only raise the factor of safety, by the key the results give them (B11; specs 004–009), named
#: for the details of a block and the report (spec 016, RF-7, decision 12; texts of the interface)
FAVOURABLE_NAMES = {"cohesion": "cohesion", "ponded_water": "ponded water", "pressure": "pressure loads",
                    "point_loads": "point loads", "seismic": "seismic load", "passive_support": "passive support",
                    "shotcrete": "shotcrete", "active_bolts": "active bolts"}

#: R01-04, RF-2: the joints of a block whose angle of Barton-Bandis passes 70°, by failure and by the key its results
#: give them (``angle_above_70``), and the sentence that names them, with the limit and without it (texts of the
#: interface)
ANGLE_FACE_NAMES = {"wedge": {"joint_1": "joint 1", "joint_2": "joint 2", "basal": "basal joint"},
                    "planar": {"joint": "sliding plane"},
                    "toppling": {"joint": "toppling joints", "base": "base of the blocks"}}
ANGLE_TEXTS = {"limited": "Barton-Bandis angle limited to 70° on: {faces}",
               "not_limited": "Barton-Bandis angle above 70° and not limited (70° from 90° on) on: {faces}"}

#: R01-34, RF-2: the sentence that says the tension crack does not go through a wedge or a planar block, computed
#: without it (a text of the interface)
CRACK_TEXTS = {"outside": "The tension crack does not reach this block: it is computed without it"}

#: review R01-27, RF-4: the sentence that says the shear strength of a block includes the waviness of its faces in
#: contact, each with its angle (a text of the interface)
WAVINESS_TEXTS = {"note": "The shear strength includes the waviness: {faces}"}

#: review R01-27, RF-5: the blocks of a toppling joint are those of its section: their weights and forces are those of a
#: slice of slope one unit of length wide (the row of the joint gives the totals over the length of the analysis) and
#: their areas those of the section (a text of the interface; ``{length}``: the symbol of the unit of length)
TOPPLING_BLOCKS_NOTE = "Weights and forces of a slice of slope 1 {length} wide; areas in the section"

#: review R01-28, RF-2: the sentence that says which block of a toppling joint fails at the lower limit of the factor of
#: safety, in which mode and why, by the cause the core gives (``lower_limit``; texts of the interface, without units:
#: the water by the ratio of its push on the base to that of the weight)
LOWER_LIMIT_TEXTS = {
    "water": "Block {block} fails ({mode}) even at the lower limit of the factor of safety, {lowest}: the water pushes "
             "its base {ratio} times as hard as its weight presses it, and lifts it",
    "lifted": "Block {block} fails ({mode}) even at the lower limit of the factor of safety, {lowest}: the forces on it "
              "lift it off its base",
    "strength": "Block {block} fails ({mode}) even at the lower limit of the factor of safety, {lowest}: it does not "
                "stand with its strengths multiplied by {times}",
}

#: R02-06, RF-3: the sentence that says what the mode of a toppling block is when the slope stands (factor of safety above
#: 1) and when the factor of safety is at its upper limit (texts of the interface)
MODES_TEXTS = {
    "stable": "The slope stands: the mode of each block, and the volume and the weight that fail, are those of the limit "
              "state, with the strengths divided by the factor of safety",
    "upper": "The factor of safety reaches its upper limit, {highest}: no block is at limiting equilibrium; the mode of "
             "each block is the one it has with the strengths divided by {highest}",
}

#: R02-12, RF-1, RF-1b: the title of the table of the bolts of a wedge or a planar block, the line of its sums and why it
#: has no rows (texts of the interface; the values with their units)
BLOCK_BOLT_TEXTS = {
    "title": "Bolts of block {block}",
    "sums": "{count} bolts: active {active}, passive {passive}; against the sliding {against}",
    "sums_one": "1 bolt: active {active}, passive {passive}; against the sliding {against}",
    "none": "No bolt acts on this block",
    "omitted": "This block has {count} bolts: their list is kept only for the critical block when the blocks of the "
               "failure carry more than {most}; active {active}, passive {passive}",
    "omitted_one": "This block has 1 bolt: its list is kept only for the critical block when the blocks of the failure "
                   "carry more than {most}; active {active}, passive {passive}",
}

Translate = Callable[[str], str]


def _same(text: str) -> str:
    return text


def favourable_names(keys, translate: Translate | None = None) -> list[str]:
    """The names of the favourable forces ``keys`` of a row (B11), in the language of ``translate``."""

    translate = translate or _same
    return [translate(FAVOURABLE_NAMES[k]) if k in FAVOURABLE_NAMES else str(k) for k in keys]


def angle_limit_text(analysis: str, faces, limited: bool, translate: Translate | None = None) -> str:
    """R01-04, RF-2: the sentence that names the joints ``faces`` of a block of ``analysis`` whose angle of Barton-Bandis
    passes 70°, ``limited`` to 70° by the option of the project or not; empty without any."""

    if not faces:
        return ""
    translate = translate or _same
    names = ANGLE_FACE_NAMES.get(analysis, {})
    shown = ", ".join(translate(names[f]) if f in names else str(f) for f in faces)
    return translate(ANGLE_TEXTS["limited" if limited else "not_limited"]).format(faces=shown)


def angle_limit_of(analysis: str, data: Mapping, row: Mapping, translate: Translate | None = None) -> str:
    """:func:`angle_limit_text` of a row of a result ``data`` (a result saved before R01-04 says nothing)."""

    return angle_limit_text(analysis, row.get("angle_above_70") or (), bool(data.get("barton_bandis_limit", True)),
                            translate)


def crack_note_of(row: Mapping, translate: Translate | None = None) -> str:
    """R01-34, RF-2: the sentence that says the tension crack does not reach the block of ``row``, empty when it
    does (or the row is of a result saved before R01-34, or of the toppling, which has no crack)."""

    return (translate or _same)(CRACK_TEXTS["outside"]) if row.get("crack_outside") else ""


def waviness_note_of(analysis: str, row: Mapping, write: Callable[[float], str] = lambda a: f"{a:g}",
                     translate: Translate | None = None) -> str:
    """Review R01-27, RF-4: the sentence that says the shear strength of the faces in contact of a wedge or a planar
    block includes their waviness (the term σn·tan i; Miller 1988), each named as in the note of Barton-Bandis with its
    angle written by ``write``; empty when none has any (or the row is of the toppling, which has no such column, or
    of a wedge saved before R01-27, whose faces do not keep it)."""

    translate = translate or _same
    if analysis == "planar":
        faces = [("joint", row.get("waviness"))] if (row.get("normal_force") or 0.0) > 0.0 else []
    elif analysis == "wedge":
        faces = [(f.get("role"), f.get("waviness")) for f in row.get("faces", ())
                 if (f.get("normal_force") or 0.0) > 0.0]
    else:
        return ""
    names = ANGLE_FACE_NAMES[analysis]
    shown = [f"{translate(names[role]) if role in names else role}, i = {write(angle)}°"
             for role, angle in faces if angle]
    return translate(WAVINESS_TEXTS["note"]).format(faces="; ".join(shown)) if shown else ""


def lower_limit_note_of(row: Mapping, translate: Translate | None = None) -> str:
    """Review R01-28, RF-2: the sentence that says which block of the toppling joint of ``row`` fails at the lower limit
    of the factor of safety, in which mode and why; empty when the joint is not at that limit (RF-3), or the row is of a
    wedge, of a planar block or of a result saved before R01-28, which do not keep it."""

    found = row.get("lower_limit")
    if not found or found.get("cause") not in LOWER_LIMIT_TEXTS:
        return ""
    from ogr_suprablock.core.toppling.analysis import LOWEST

    translate = translate or _same
    ratio = found.get("uplift_ratio")
    return translate(LOWER_LIMIT_TEXTS[found["cause"]]).format(
        block=found["block"], mode=translate(mode_name(found["mode"])).lower(), lowest=f"{LOWEST:g}",
        times=f"{1.0 / LOWEST:g}", ratio=f"{ratio:.2f}" if ratio is not None else "")


def modes_note_of(analysis: str, row: Mapping, translate: Translate | None = None) -> str:
    """R02-06, RF-3: the sentence that says what the mode of the blocks of the toppling joint of ``row`` is when its
    factor of safety is above 1 (those of the limit state, with the strengths divided by it) or at its upper limit (no
    block at limiting equilibrium); empty otherwise, and for a wedge or a planar block."""

    if analysis != "toppling":
        return ""
    fs, limited = row.get("fs"), row.get("limited")
    translate = translate or _same
    if limited == "upper":
        from ogr_suprablock.core.toppling.analysis import HIGHEST

        return translate(MODES_TEXTS["upper"]).format(highest=f"{HIGHEST:g}")
    if limited is None and isinstance(fs, (int, float)) and fs > 1.0:
        return translate(MODES_TEXTS["stable"])
    return ""


def _views(project) -> Views:
    return project.section("views")


def decimals_of(project) -> Decimals:
    return Decimals(**dict(_views(project).display["decimals"]))


def _quantity(name: str) -> Quantity | None:
    return None if name in ("id", "text") else Quantity[name.upper()]


def unit_of(col: Column, units: str) -> str:
    q = _quantity(col.quantity)
    return unit_systems.system(units).symbol(q) if q is not None else ""


def header_of(col: Column, units: str, translate: Translate = _same) -> str:
    """The title of a column with its unit («Wedge Volume (m³)»)."""

    unit = unit_of(col, units)
    return f"{translate(col.title)} ({unit})" if unit else translate(col.title)


def cell(col: Column, found: Any, units: str, decimals: Decimals, translate: Translate = _same) -> tuple[Any, str]:
    """(value in the units of the project, its text) of a cell: ∞ is «∞ (stable)» (B11), a value the row lacks is «—»
    and empty, a text is translated; a joint is «Joint 83» in its value and is shown with its set (review R02-21)."""

    if found is None:
        return None, "—"
    if isinstance(found, Text):
        return found.render(translate), found.shown(translate)  # a joint is shown with its set (review R02-21)
    if col.quantity == "id":
        return int(found), str(int(found))
    if isinstance(found, HeldInfinity):  # review R01-05, RF-1: stable, but by its support
        return math.inf, translate(HELD_TEXT)
    number = float(found)
    if abs(number) < ROUNDING:  # spec 016, decision 14: what is left of a sum that is zero
        number = 0.0
    if col.key in WHOLE and math.isfinite(number):
        return int(round(number)), str(int(round(number)))
    if math.isinf(number) and number > 0:
        return number, translate("∞ (stable)")
    q = _quantity(col.quantity)
    converted = float(from_internal(number, q, unit_systems.system(units)))
    return converted, str(write(converted, decimals.of(q), ""))


def current_data(document, analysis: str) -> Mapping:
    """The result of ``analysis`` if it belongs to the model, or why there is none."""

    state = document.state_of(analysis) if analysis in ANALYSES else None
    result = document.results.get(analysis)
    if state is State.FAILED and result is not None and result.error is not None:
        raise ApiError(result.error)  # review R01-26, RF-4: why it failed, not that there is no result
    if state is not State.CURRENT or result is None or result.data is None:
        raise ApiError(say("views.no_result", analysis=Term(NAMES.get(analysis, analysis))))
    return result.data


def _column_keys(project, analysis: str, columns) -> list[str]:
    if columns == "all":
        return [c.key for c in COLUMNS[analysis]]
    if columns is None:
        keys = list(_views(project).columns[analysis])
        if analysis == "wedge" and project.section("settings").block_shape == "basal_joint":
            # R03-03, RF-2: which of the wedges of the pair each row is, after its joints
            at = max((keys.index(k) + 1 for k in ("joint_1", "joint_2") if k in keys), default=len(keys))
            keys[at:at] = [k for k in BASAL_KEYS if k not in keys]
        return keys
    for key in columns:
        if column(analysis, key) is None:
            raise ApiError(say("views.unknown_column", path="columns", analysis=analysis, found=key))
    return list(columns)


def _critical(found: list[Mapping]) -> int | None:
    numbers = [r for r in found if r.get("fs") is not None]
    if not numbers:
        return None
    least = min(r["fs"] for r in numbers)
    lowest = next(r for r in numbers if r["fs"] <= least + 1e-9 * abs(least))  # a tie: the first (specs 004–006)
    return lowest.get("id", lowest.get("index"))


def _column_cells(col: Column, found: list, units: str, decimals: Decimals, translate: Translate) -> tuple[list, list]:
    """The values and texts of a whole column at once (one conversion per column: spec 010, «Rendimiento»)."""

    q = _quantity(col.quantity)
    if q is None:
        pairs = [cell(col, v, units, decimals, translate) for v in found]
        return [p[0] for p in pairs], [p[1] for p in pairs]
    numbers = np.array([np.nan if v is None or isinstance(v, Text) else float(v) for v in found], dtype=float)
    numbers[np.abs(numbers) < ROUNDING] = 0.0  # spec 016, decision 14: what is left of a sum that is zero
    converted = np.asarray(from_internal(numbers, q, unit_systems.system(units)), dtype=float).reshape(-1)
    texts = list(np.asarray(write(converted, decimals.of(q), "")).reshape(-1)) if len(found) else []
    values, out = [], []
    stable = translate("∞ (stable)")
    held = translate(HELD_TEXT)  # review R01-05, RF-1
    for v, number, text in zip(found, converted, texts):
        if v is None:
            values.append(None)
            out.append("—")
        elif isinstance(v, HeldInfinity):
            values.append(math.inf)
            out.append(held)
        elif math.isinf(float(v)) and float(v) > 0:
            values.append(math.inf)
            out.append(stable)
        elif col.key in WHOLE:  # spec 016, decision 14: a count has no decimals
            values.append(int(round(float(number))))
            out.append(str(int(round(float(number)))))
        else:
            values.append(float(number))
            out.append(str(text))
    return values, out


def _table(project, analysis: str, table_rows: list[Mapping], keys: list[str], translate: Translate, ctx,
           extra: tuple[Column, ...] = ()) -> dict:
    units = project.units
    decimals = decimals_of(project)
    cols = [column(analysis, k) for k in keys]
    if extra:  # spec 012, RF-16: the sample after the identifier, the values sampled at the end
        at = keys.index("id") + 1 if "id" in keys else 0
        cols = cols[:at] + list(extra[:1]) + cols[at:] + list(extra[1:])
    columns_cells = [_column_cells(col, [value(col, row, ctx) for row in table_rows], units, decimals, translate)
                     for col in cols]
    out_rows = []
    for i, row in enumerate(table_rows):
        out_rows.append({"id": row.get("id", row.get("index", row.get("number"))), "cells": [c[0][i] for c in columns_cells],
                         "texts": [c[1][i] for c in columns_cells]})
    return {"units": units, "columns": [{"key": c.key, "title": translate(c.title), "unit": unit_of(c, units),
                                         "header": header_of(c, units, translate), "quantity": c.quantity,
                                         # review R01-27, RF-3: what the value includes, empty for most
                                         "note": translate(c.note) if c.note else ""}
                                        for c in cols],
            "rows": out_rows}


def results_table(workspace: Workspace, project_id: str, analysis: str, columns: Sequence[str] | str | None = None,
                  filtered: bool = True, translate: Translate | None = None, excluded: bool = False) -> dict:
    """RF-10, RF-12, RF-14, RF-15: the table of the current result of ``analysis``: its columns (those of the views by
    default, ``"all"`` for every one) with their units, its rows (those that pass the filter applied unless
    ``filtered`` is false), the critical row of the whole result and of the rows shown, and why there is no row. With
    ``excluded`` (spec 015, RF-4), the blocks the mode filter excludes after them, with ``excluded`` true and the
    column «Excluded By» saying the mode; ``excluded_count`` says how many there are either way."""

    from ogr_suprablock.core.modes.model import EXCLUDED_NAMES  # the modes and the minimum size (R01-12)

    translate = translate or _same
    document = workspace.get(project_id)
    project = document.project
    data = current_data(document, analysis)
    views = _views(project)
    active = views.active_filter() if filtered else None
    ctx = context(project)
    found = rows(analysis, data)
    shown = [r for r in found if active is None or active.matches(analysis, r, ctx)]
    left_out = list(data.get("excluded") or [])
    extra = [r for r in left_out if active is None or active.matches(analysis, r, ctx)] if excluded else []
    out = _table(project, analysis, shown + extra, _column_keys(project, analysis, columns), translate, ctx,
                 probabilistic_columns(data, translate))
    for row in out["rows"]:
        row["excluded"] = False
    if extra:
        out["columns"].append({"key": "excluded_by", "title": translate(EXCLUDED_TITLE), "unit": "",
                               "header": translate(EXCLUDED_TITLE), "quantity": "text"})
        for row, source in zip(out["rows"], shown + extra):
            reason = source.get("excluded_by")
            text = translate(EXCLUDED_NAMES[reason]) if reason in EXCLUDED_NAMES else ""
            row["cells"].append(text or None)
            row["texts"].append(text)
            row["excluded"] = "excluded_by" in source
    message = None
    if not found:
        reason = data.get("reason")
        message = Said(reason["code"], reason.get("fields", {})).render(translate) if reason else None
    elif not shown:
        message = say("views.all_filtered").render(translate)
    title = translate(TITLES[analysis])
    if active is not None:
        title += " " + translate("(filtered)")
    return {"analysis": analysis, "title": title, **out, "critical": data.get("critical"),
            "critical_shown": _critical(shown), "total": len(found), "shown": len(shown),
            "excluded_count": len(left_out),
            "filter": (translate(active.name) if isinstance(active.name, Term) else active.name)
            if active is not None else None, "message": message, "min_fs": data.get("min_fs")}


def results_export(workspace: Workspace, project_id: str, analysis: str, path: str, kind: str | None = None,
                   filtered: bool = True, columns: Sequence[str] | str | None = None,
                   translate: Translate | None = None) -> dict:
    """RF-16: the table to CSV or to Excel (by ``kind`` or by the suffix of ``path``), the whole values in the units of
    the project and the units in the header. A joint goes by its number in the project; with several joint sets and the
    columns of the views (no ``columns``), its set and its number in it go beside it."""

    if columns is None:  # review R02-21, RF-1b
        project = workspace.get(project_id).project
        columns = _column_keys(project, analysis, None)
        if len(project.section("joints").families) > 1:
            columns = _with_sets(columns)
    table = results_table(workspace, project_id, analysis, columns, filtered, translate)
    header = [c["header"] for c in table["columns"]]
    cells = [[c if not (isinstance(c, float) and math.isinf(c)) else t for c, t in zip(r["cells"], r["texts"])]
             for r in table["rows"]]
    from ogr_suprablock.api.export import write_table  # imported when used: not at start (spec 001, «Rendimiento»)

    written = write_table(path, header, cells, kind, table["title"])
    return {"path": str(written), "rows": len(cells), "columns": len(header)}


def _with_sets(keys: Sequence[str]) -> list[str]:
    """``keys`` with the columns of the set of each joint after it, those not there already (review R02-21, RF-1b)."""

    out = []
    for key in keys:
        out.append(key)
        out.extend(k for k in SET_COLUMNS.get(key, ()) if k not in keys)
    return out


def _find(data: Mapping, analysis: str, block_id) -> Mapping:
    for row in rows(analysis, data):
        if row.get("id") == block_id:
            return row
    raise ApiError(say("views.no_block", analysis=Term(NAMES[analysis]), block=block_id))


def result_details(workspace: Workspace, project_id: str, analysis: str, block_id: int | None = None,
                   translate: Translate | None = None) -> dict:
    """RF-17: every datum of a block (the critical one by default), with its name, its value, its text and its unit,
    and what in it is favourable: the forces that can only raise its factor of safety."""

    translate = translate or _same
    document = workspace.get(project_id)
    project = document.project
    data = current_data(document, analysis)
    block_id = data.get("critical") if block_id is None else block_id
    row = _find(data, analysis, block_id)
    ctx = context(project)
    decimals = decimals_of(project)
    items = []
    hidden = _support_hidden(data, row)  # R02-12: no rows of a support the calculation had not got
    hidden |= {k for keys in SET_COLUMNS.values() for k in keys}  # R02-21: the joint is written with its set
    for col in COLUMNS[analysis] + probabilistic_columns(data, translate):  # spec 012: the sample and its values
        if col.key in hidden:
            continue
        v, text = cell(col, value(col, row, ctx), project.units, decimals, translate)
        note = translate(col.note) if col.note else ""  # review R01-27, RF-3
        if col.key in SET_COLUMNS and text != v and v is not None:  # review R02-21, RF-1
            note = translate(JOINT_NUMBER_NOTE).format(joint=v)
        items.append({"key": col.key, "name": translate(col.title), "value": v, "text": text,
                      "unit": unit_of(col, project.units),
                      "note": note})
    return {"analysis": analysis, "block": block_id, "items": items, "favourable": list(row.get("favourable", ())),
            # R01-04, RF-2: the joints whose angle of Barton-Bandis passes 70°, whether it is limited and the sentence
            # that says so, empty without any (not in the text above, which is the contract of the MCP server, spec 019)
            "angle_above_70": list(row.get("angle_above_70") or ()),
            "barton_bandis_limit": bool(data.get("barton_bandis_limit", True)),
            "angle_limit": angle_limit_of(analysis, data, row, translate),
            # R01-34, RF-2: the tension crack does not reach the block, computed without it, and the sentence that says
            # so, empty when it does
            "crack_outside": bool(row.get("crack_outside")), "crack_note": crack_note_of(row, translate),
            # review R01-27, RF-4: the strength of the faces in contact includes their waviness, with its angles
            "waviness_note": waviness_note_of(analysis, row, lambda angle: cell(
                column("planar", "waviness"), angle, project.units, decimals, translate)[1], translate),
            # review R01-28, RF-2: at the lower limit of the toppling, which block fails, how and why
            "lower_limit_note": lower_limit_note_of(row, translate),
            # R02-06, RF-3: with the slope standing or at the upper limit, what the mode of a block is
            "modes_note": modes_note_of(analysis, row, translate)}


def _support_hidden(data: Mapping, row: Mapping) -> frozenset:
    """The columns of the support a block's details leave out (R02-12, plan decision 2): those of the bolts when the
    result was computed without patterns nor spot bolts, those of the shotcrete when without shotcrete. A result that
    does not say its support (none of spec 009 does not) is judged by the block."""

    support = data.get("support")
    if support is not None:
        bolts = bool(support.get("patterns") or support.get("spot_bolts"))
        shotcrete = bool((support.get("shotcrete") or {}).get("apply"))
    else:
        found = row.get("support") or {}
        bolts = bool(found.get("bolts") or found.get("bolt_count"))
        shotcrete = bool(any((found.get("shotcrete") or {}).get("force") or ()))
    return frozenset((() if bolts else BOLT_KEYS) + (() if shotcrete else SHOTCRETE_KEYS))


def block_bolts(workspace: Workspace, project_id: str, analysis: str, block_id: int | None = None,
                translate: Translate | None = None) -> dict:
    """R02-12, RF-1, RF-1b: the bolts that act on a wedge or a planar block (the critical one by default), one row per
    bolt: its source, property, kind, modes, lengths, capacity, efficiency, force and force against the sliding of the
    block, in the units of the project; ``count`` and ``summary``, how many there are and their sums (active, passive,
    against the sliding), or why the list is empty; ``omitted``, whether the result did not keep it (more than 5000
    bolts in the blocks of the failure: only the critical block keeps its list). The toppling gives the bolts of each
    block in ``toppling_blocks``."""

    translate = translate or _same
    if analysis == "toppling":
        raise ApiError(say("views.toppling_bolts"))
    document = workspace.get(project_id)
    project = document.project
    data = current_data(document, analysis)
    block_id = data.get("critical") if block_id is None else block_id
    row = _find(data, analysis, block_id)
    from ogr_suprablock.core.support.section import SUPPORT

    support = data.get("support") or SUPPORT.write(project.section("support"))
    ctx = block_bolt_context(row, support)
    found = block_bolt_rows(row)
    table = _table(project, "block_bolts", found, [c.key for c in COLUMNS["block_bolts"]], translate, ctx)
    units, decimals = project.units, decimals_of(project)

    def written(col: Column, number) -> str:
        text = cell(col, number, units, decimals, translate)[1]
        unit = unit_of(col, units)
        return f"{text} {unit}" if unit and number is not None else text

    count = value(column(analysis, "bolt_count"), row) or 0
    active = written(column(analysis, "bolt_force_active"), value(column(analysis, "bolt_force_active"), row))
    passive = written(column(analysis, "bolt_force_passive"), value(column(analysis, "bolt_force_passive"), row))
    omitted = bool((row.get("support") or {}).get("bolts_omitted")) and not found
    if omitted:
        from ogr_suprablock.core.wedge.analysis import MOST_BOLTS

        summary = translate(BLOCK_BOLT_TEXTS["omitted_one" if count == 1 else "omitted"]).format(count=count, most=MOST_BOLTS, active=active,
                                                                passive=passive)
    elif not found:
        summary = translate(BLOCK_BOLT_TEXTS["none"])
    else:
        against_col = column("block_bolts", "against")
        parts = [value(against_col, r, ctx) for r in found]
        against = written(against_col, None if any(p is None for p in parts) else sum(parts))
        key = "sums_one" if count == 1 else "sums"
        summary = translate(BLOCK_BOLT_TEXTS[key]).format(count=count, active=active, passive=passive,
                                                          against=against)
    return {"analysis": analysis, "block": block_id,
            "title": translate(BLOCK_BOLT_TEXTS["title"]).format(block=block_id),
            "count": int(count), "omitted": omitted, "summary": summary, **table}


def block_bolts_export(workspace: Workspace, project_id: str, analysis: str, path: str, block_id: int | None = None,
                       kind: str | None = None, translate: Translate | None = None) -> dict:
    """R02-12, RF-4: the bolts of a wedge or a planar block (the critical one by default) to CSV or to Excel (by
    ``kind`` or by the suffix of ``path``), in the units of the project with the units in the header."""

    table = block_bolts(workspace, project_id, analysis, block_id, translate)
    header = [c["header"] for c in table["columns"]]
    cells = [r["cells"] for r in table["rows"]]
    from ogr_suprablock.api.export import write_table

    written = write_table(path, header, cells, kind, table["title"])
    return {"path": str(written), "rows": len(cells), "columns": len(header)}


def toppling_blocks(workspace: Workspace, project_id: str, orientation_id: int | None = None,
                    translate: Translate | None = None) -> dict:
    """RF-25: the blocks of a toppling joint (the critical one by default), one row per block from the toe."""

    translate = translate or _same
    document = workspace.get(project_id)
    project = document.project
    data = current_data(document, "toppling")
    if not rows("toppling", data):
        raise ApiError(say("views.no_toppling"))
    orientation_id = data.get("critical") if orientation_id is None else orientation_id
    orientation = _find(data, "toppling", orientation_id)
    if "probabilistic" in data:  # spec 012, decision 1: a sampled joint has its blocks computed again
        from ogr_suprablock.core.probabilistic.run import full_row

        orientation = full_row(project, data, "toppling", orientation)
    keys = [c.key for c in COLUMNS["toppling_blocks"]]
    # R02-24, RF-1: each block with the one above, whose force it takes
    table = _table(project, "toppling_blocks", toppling_block_rows(orientation["blocks"]), keys, translate, {})
    return {"orientation": orientation_id, "joint": orientation["joint"], "title": translate(TITLES["toppling_blocks"]),
            # review R01-27, RF-1: the joint by its number in the table of joints, with the ID of its row; with several
            # joint sets, by its set and its number in it (review R02-21, RF-1)
            "name": toppling_row_name(orientation, context(project)).shown(translate),
            # review R01-27, RF-5: per unit length of slope
            "note": translate(TOPPLING_BLOCKS_NOTE).format(
                length=unit_systems.system(project.units).symbol(Quantity.LENGTH)),
            **table}


def toppling_blocks_export(workspace: Workspace, project_id: str, path: str, orientation_id: int | None = None,
                           kind: str | None = None, translate: Translate | None = None) -> dict:
    """RF-25: the blocks of a toppling joint (the critical one by default) to CSV or to Excel (by ``kind`` or by the
    suffix of ``path``), in the units of the project with the units in the header."""

    table = toppling_blocks(workspace, project_id, orientation_id, translate)
    header = [c["header"] for c in table["columns"]]
    cells = [r["cells"] for r in table["rows"]]
    from ogr_suprablock.api.export import write_table

    written = write_table(path, header, cells, kind, table["title"])
    return {"path": str(written), "rows": len(cells), "columns": len(header)}


# ------------------------------------------------------------ the views of the project (RF-13, RF-23, RF-30)


def views_get(workspace: Workspace, project_id: str) -> dict:
    """The views as the file writes them, the fields a filter may name and, for the filter applied, how many rows of
    each current result pass (RF-13: «Matching blocks»)."""

    document = workspace.get(project_id)
    project = document.project
    views = _views(project)
    results = {a: document.results[a].data for a in ANALYSES
               if document.state_of(a) is State.CURRENT and document.results.get(a) is not None}
    return {"views": VIEWS.write(views), "fields": filter_fields(),
            "counts": counts(views.active_filter(), results, context(project))}


def filter_counts(workspace: Workspace, project_id: str, filter: Mapping) -> dict:
    """How many rows of each current result a filter (as the file writes it) lets pass, before it is saved."""

    document = workspace.get(project_id)
    found = read_filter(dict(filter), "filter")
    results = {a: document.results[a].data for a in ANALYSES
               if document.state_of(a) is State.CURRENT and document.results.get(a) is not None}
    return counts(found, results, context(document.project))


def _edit(workspace: Workspace, project_id: str, step: str, views: Views) -> dict:
    document = workspace.get(project_id)
    check_views(views)
    document.edit(step, document.project.with_section("views", views))
    return {**project_summary(workspace, project_id), "views": VIEWS.write(views)}


def table_columns_set(workspace: Workspace, project_id: str, analysis: str, columns: Sequence[str]) -> dict:
    """RF-10, RF-30: the columns shown of ``analysis``, in their order, as one step «Table columns»."""

    views = _views(workspace.get(project_id).project)
    keys = _column_keys(workspace.get(project_id).project, analysis, list(columns))
    return _edit(workspace, project_id, COLUMNS_STEP, replace(views, columns={**views.columns, analysis: tuple(keys)}))


def result_filters_set(workspace: Workspace, project_id: str, filters: Sequence[Mapping],
                       applied: str | None = None) -> dict:
    """RF-13, RF-30: the named filters (as the file writes them) and, if given, the one applied ("" none), as one step
    «Result filters»; the filter applied that is no longer there stops being applied."""

    views = _views(workspace.get(project_id).project)
    read = tuple(read_filter(dict(f), f"filters[{i}]") for i, f in enumerate(filters))
    check_names(read, "filters")
    name = views.applied if applied is None else applied
    if name and not any(f.name == name for f in read):
        if applied is not None:
            raise ApiError(say("views.no_filter", name=name))
        name = ""
    quick = views.quick if applied is None else None
    return _edit(workspace, project_id, FILTERS_STEP, replace(views, filters=read, applied=name, quick=quick))


def result_filter_apply(workspace: Workspace, project_id: str, filter_name: str | None) -> dict:
    """RF-13, RF-14: apply the named filter ``filter_name`` (None or "" clears the filter), as one step «Result
    filters»."""

    views = _views(workspace.get(project_id).project)
    name = filter_name or ""
    if name and views.filter(name) is None:
        raise ApiError(say("views.no_filter", name=name))
    return _edit(workspace, project_id, FILTERS_STEP, replace(views, applied=name, quick=None))


def quick_filter_apply(workspace: Workspace, project_id: str, fs: Sequence | None = None,
                       volume: Sequence | None = None, weight: Sequence | None = None) -> dict:
    """RF-13: the quick filter, closed intervals [low, high] in internal units with None for an open end; all None
    clears it. One step «Result filters»."""

    views = _views(workspace.get(project_id).project)
    ends = {k: tuple(v) if v is not None else (None, None) for k, v in (("fs", fs), ("volume", volume),
                                                                       ("weight", weight))}
    quick = QuickFilter(**ends)
    return _edit(workspace, project_id, FILTERS_STEP,
                 replace(views, quick=None if quick.is_empty() else quick, applied="" if not quick.is_empty()
                         else views.applied))


def result_filter_export(workspace: Workspace, project_id: str, filter_name: str, path: str) -> dict:
    """RF-13: the named filter ``filter_name`` to a ``.ogrsbfilter`` file."""

    found = _views(workspace.get(project_id).project).filter(filter_name)
    if found is None:
        raise ApiError(say("views.no_filter", name=filter_name))
    Path(path).write_bytes(filter_file(found))
    return {"path": str(path), "filter": write_filter(found)}


def result_filter_import(workspace: Workspace, project_id: str, path: str) -> dict:
    """RF-13: the filter of a ``.ogrsbfilter`` file added to the project (renamed «name (2)»… if the name is taken),
    as one step «Result filters»."""

    path = Path(path)
    try:
        data = path.read_bytes()
    except OSError as error:
        raise ApiError(say("file.cannot_read", name=path.name, reason=error.strerror or str(error))) from None
    found = read_filter_file(data, path.name)
    views = _views(workspace.get(project_id).project)
    taken = {f.name for f in views.filters}
    name, n = found.name, 2
    while name in taken:
        name, n = f"{found.name} ({n})", n + 1
    added = NamedFilter(name, found.root)
    out = _edit(workspace, project_id, FILTERS_STEP, replace(views, filters=views.filters + (added,)))
    return {**out, "imported": name}


def display_options_set(workspace: Workspace, project_id: str, display: Mapping) -> dict:
    """RF-23, RF-30: the display options (the whole group, as the file writes it; a group or a field it lacks keeps its
    value), as one step «Display options»."""

    views = _views(workspace.get(project_id).project)
    merged = display_copy(views)
    for group, given in dict(display).items():
        if isinstance(given, Mapping) and isinstance(merged.get(group), dict) and group not in ("contours",):
            merged[group] = {**merged[group], **given}
        else:
            merged[group] = given
    read = read_display(merged, "display")
    return _edit(workspace, project_id, DISPLAY_STEP, replace(views, display=read))


def block_view(workspace: Workspace, project_id: str, analysis: str, block_id: int | None = None) -> dict:
    """RF-31: the geometry of a block (the critical one by default) to draw it: its polyhedron (or the toppling blocks)
    in global axes and its 2D section in the frame of spec 007, internal units."""

    # review R01-16, RF-2: the section gives too its bolts and the level of the water given by an elevation (the text
    # above is the description of the tool, fixed by the contract of spec 017)

    from ogr_suprablock.core.views import geometry, section2d

    document = workspace.get(project_id)
    project = document.project
    data = current_data(document, analysis)
    block_id = data.get("critical") if block_id is None else block_id
    row = _find(data, analysis, block_id)

    def solid(p):
        return {"vertices": p.vertices.tolist(), "faces": [list(f) for f in p.faces], "roles": list(p.roles),
                "volume": p.volume}

    # review R01-03, RF-1: a row of a sample is drawn with the model of its sample (spec 012, RF-16)
    model = geometry.sample_of(project, row, data)
    if analysis == "toppling":
        if "probabilistic" in data:  # spec 012, decision 1: a sampled joint has its blocks computed again
            from ogr_suprablock.core.probabilistic.run import full_row

            row = full_row(project, data, "toppling", row)
        blocks = [{"index": b.index, "mode": b.mode, **solid(b.polyhedron)}
                  for b in geometry.toppling_blocks(model, row)]
        section = section2d.toppling_section(model, row)
        found: dict = {"blocks": blocks}
    else:
        polyhedron = geometry.block_polyhedron(project, analysis, row, data)
        section = section2d.block_section(model, analysis, row, polyhedron)
        found = {"block": solid(polyhedron)}
    return {"analysis": analysis, "id": block_id, **found,
            "section": {"blocks": [{"mode": m, "outline": list(o)} for m, o in section.blocks],
                        "profile": list(section.profile),
                        "dimensions": [{"title": d.title, "value": d.value, "quantity": d.quantity}
                                       for d in section.dimensions],
                        "forces": [{"kind": f.kind, "point": list(f.point), "vector": list(f.vector)}
                                   for f in section.forces],
                        "thrust_line": list(section.thrust_line),
                        # review R01-16, RF-2: the bolts that act on the block and the level of the water by elevation
                        "bolts": [{"head": list(b.head), "end": list(b.end), "failure": b.failure}
                                  for b in section.bolts],
                        "water_level": [[list(a), list(b)] for a, b in section.water_level]}}
