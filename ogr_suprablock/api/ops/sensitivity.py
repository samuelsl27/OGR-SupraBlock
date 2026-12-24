# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The sensitivity analysis by the API (spec 011, RF-13 to RF-16; plan, «Tabla de la gráfica en la API»).

- :func:`sensitivity_variables`: the variables of the block of a failure (its critical one, or the one of an
  identifier) with their values, ranges, quantities and the range proposed, and the rows of its last analysis that the
  block still has;
- :func:`sensitivity_run`: the sweep; when it ends it is kept in the project as one step «Sensitivity analysis» that
  leaves every result current (RF-13, RF-15); a cancelled one keeps nothing;
- :func:`sensitivity_table` and :func:`sensitivity_export`: the points as a table (the percent of the range, and the
  value and the factor of safety of each variable) in the units of the project, to copy or to write to CSV or Excel.

Values are internal unless said; texts English unless the caller gives ``translate`` (the window gives ``tr``). Spec
017 exposes these by MCP.
"""

from __future__ import annotations

import math
from typing import Callable, Mapping, Sequence

from ogr_coreblock.units import Quantity
from ogr_coreblock.units.convert import from_internal
from ogr_coreblock.units.display import write

from ogr_suprablock.api import units as unit_systems
from ogr_suprablock.api.ops.results import current_data, decimals_of
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import FieldError, Term, say
from ogr_suprablock.core.sensitivity.rows import DEFAULT_INTERVALS, Row
from ogr_suprablock.core.sensitivity.section import Run, write_run
from ogr_suprablock.core.sensitivity.sweep import STABLE, sweep
from ogr_suprablock.core.sensitivity.variables import ANALYSES, block_of, rows_of, variables

Translate = Callable[[str], str]

#: the name of the step (a text of the interface, RF-15)
STEP = "Sensitivity analysis"
#: the English names of the failures
NAMES = {"wedge": "Wedge", "planar": "Planar", "toppling": "Toppling"}
#: the texts of the titles and of the table (texts of the interface)
TEXTS = {
    "one": "Factor of Safety vs. {variable} ({analysis})",
    "many": "Factor of Safety vs. Percent of Range ({analysis})",
    # review R01-13, RF-3: the titles with the axes exchanged
    "one_swapped": "{variable} vs. Factor of Safety ({analysis})",
    "many_swapped": "Percent of Range vs. Factor of Safety ({analysis})",
    "wedge": "Block {id}: joints {first} and {second}",
    "basal": "Block {id}: joints {first} and {second}, basal joint B{basal}",
    "planar": "Block {id}: joint {joint}",
    "toppling": "Toppling joint {joint}",
    "percent": "Percent of Range (%)",
    "fs": "Factor of Safety: {variable}",
    "stable": "∞ (stable)",
    "fs_axis": "Factor of Safety",  # review R02-25, RF-4
}


def _same(text: str) -> str:
    return text


def _analysis(analysis: str) -> str:
    if analysis not in ANALYSES:
        raise ApiError(say("field.choice", path="analysis", found=str(analysis), allowed=", ".join(ANALYSES)))
    return analysis


def _row(document, analysis: str, block_id) -> Mapping:
    """The row of ``block_id`` of the current result of ``analysis``, or its critical one."""

    data = current_data(document, analysis)
    rows = rows_of(analysis, data)
    wanted = data.get("critical") if block_id is None else block_id
    row = next((r for r in rows if r.get("id") == wanted), None)
    if row is None:
        raise ApiError(say("views.no_block", analysis=Term(NAMES[analysis]), block="—" if wanted is None else wanted))
    return row


def block_title(analysis: str, row: Mapping, translate: Translate = _same) -> str:
    """Which block, in words (RF-2)."""

    if analysis == "wedge":
        first, second = row["joints"]
        if row.get("basal") is not None:
            return translate(TEXTS["basal"]).format(id=row["id"], first=first, second=second, basal=row["basal"])
        return translate(TEXTS["wedge"]).format(id=row["id"], first=first, second=second)
    return translate(TEXTS[analysis]).format(id=row["id"], joint=row["joint"])


def unit_symbol(units: str, quantity: str, power: float = 1.0) -> str:
    """The symbol of the unit of a variable in the system ``units`` (empty without unit; the a of the power curve
    takes ^(1−b), as the editors of OGR-CoreBlock write it)."""

    symbol = unit_systems.system(units).symbol(_quantity(quantity))
    return symbol + "^(1−b)" if symbol and power != 1.0 and quantity == "stress" else symbol


def _quantity(name: str) -> Quantity:
    return Quantity[name.upper()] if name else Quantity.DIMENSIONLESS


def shown(value: float | None, quantity: str, units: str, power: float = 1.0) -> float | None:
    """An internal value in the unit of the project."""

    if value is None:
        return None
    return float(from_internal(value, _quantity(quantity), unit_systems.system(units), power))


def sensitivity_variables(workspace: Workspace, project_id: str, analysis: str, block_id: int | None = None,
                          translate: Translate | None = None) -> dict:
    """RF-3 to RF-6, RF-16: the variables of the block ``block_id`` (by default the critical one) of the current result
    of ``analysis``, and the rows of its last sensitivity analysis it still has (RF-15)."""

    translate = translate or _same
    document = workspace.get(project_id)
    project = document.project
    row = _row(document, _analysis(analysis), block_id)
    block = block_of(analysis, row)
    found = variables(project, block)
    keys = {v.key for v in found}
    saved = project.section("sensitivity").run(analysis)
    if saved is not None:
        kept = tuple(r for r in saved.rows if r.variable in keys)
        saved = Run(saved.intervals, kept) if kept else None
    units = project.units
    return {"analysis": analysis, "block_id": row["id"], "block": block.as_dict(),
            "title": block_title(analysis, row, translate), "units": units,
            "variables": [{**v.as_dict(), "label": v.name.render(translate),
                           "unit": unit_symbol(units, v.quantity, v.power)} for v in found],
            "saved": write_run(saved), "design_fs": float(project.section("settings").design_fs)}


def _rows(given: Sequence[Mapping]) -> list[Row]:
    out = []
    if not isinstance(given, (list, tuple)):
        raise ApiError(say("sensitivity.no_rows", path="variables"))
    for i, item in enumerate(given):
        if not isinstance(item, Mapping) or not {"variable", "from", "to"} <= set(item):
            raise ApiError(say("field.missing", path=f"variables[{i}]"))
        out.append(Row(str(item["variable"]), item["from"], item["to"]))
    return out


def titles(variable: str | None, analysis: str, translate: Translate) -> tuple[str, str]:
    """The title of a sweep of one ``variable`` (its name) or of several (None) of the failure named ``analysis``, and
    the same with the axes exchanged (review R01-13, RF-3: the vertical axis first)."""

    if variable is not None:
        return (translate(TEXTS["one"]).format(variable=variable, analysis=analysis),
                translate(TEXTS["one_swapped"]).format(variable=variable, analysis=analysis))
    return (translate(TEXTS["many"]).format(analysis=analysis),
            translate(TEXTS["many_swapped"]).format(analysis=analysis))


def sensitivity_run(workspace: Workspace, project_id: str, analysis: str, variables: Sequence[Mapping],
                    intervals: int = DEFAULT_INTERVALS, block_id: int | None = None, save: bool = True,
                    cancelled: Callable[[], bool] | None = None, progress: Callable[[int, int], None] | None = None,
                    translate: Translate | None = None) -> dict:
    """RF-7 to RF-13, RF-15, RF-16: the sweep of the block ``block_id`` (by default the critical one) of ``analysis``
    for ``variables`` ([{"variable", "from", "to"}], internal units) in ``intervals``. With ``save`` the rows are kept in
    the project as the step «Sensitivity analysis» once the sweep ends; a cancelled sweep raises
    ``CalculationCancelled`` and keeps nothing. ``cancelled`` and ``progress`` are for the window's background task."""

    translate = translate or _same
    document = workspace.get(project_id)
    project = document.project
    if project.section("settings").probabilistic:  # spec 012, RF-18
        raise ApiError(say("probabilistic.only_deterministic"))
    row = _row(document, _analysis(analysis), block_id)
    block = block_of(analysis, row)
    rows = _rows(variables)
    try:
        data = sweep(project, block, rows, intervals, cancelled or (lambda: False), progress, translate)
    except FieldError as error:
        raise ApiError(error.said) from None
    units = project.units
    for curve in data["curves"]:
        curve["unit"] = unit_symbol(units, curve["quantity"], curve["power"])
    name = translate(NAMES[analysis])
    title, swapped = titles(data["curves"][0]["label"] if len(data["curves"]) == 1 else None, name, translate)
    data.update(block_id=row["id"], title=title, title_swapped=swapped, subtitle=block_title(analysis, row, translate),
                units=units)
    if save:
        sensitivity = project.section("sensitivity").with_run(analysis, Run(int(intervals), tuple(rows)))
        document.edit(STEP, project.with_section("sensitivity", sensitivity))
    return data


def sensitivity_table(workspace: Workspace, project_id: str, chart: Mapping, translate: Translate | None = None) -> dict:
    """RF-14: the points of a sweep (what :func:`sensitivity_run` gave) as a table in the units of the project: the
    percent of the range, and the value and the factor of safety of each variable; ``values`` the numbers (None where a
    point has none, ∞ where it is stable) and ``texts`` with the decimals of the display options."""

    translate = translate or _same
    document = workspace.get(project_id)
    units = document.project.units
    decimals = decimals_of(document.project)
    curves = list(chart["curves"])
    intervals = int(chart["intervals"])
    header = [translate(TEXTS["percent"])]
    for curve in curves:
        unit = unit_symbol(units, curve["quantity"], curve.get("power", 1.0))
        header += [f"{curve['label']} ({unit})" if unit else curve["label"],
                   translate(TEXTS["fs"]).format(variable=curve["label"])]
    places_fs = decimals.of(Quantity.SAFETY_FACTOR)
    values, texts = [], []
    for i in range(intervals + 1):
        percent = 100.0 * i / intervals
        row_values, row_texts = [percent], [str(write(percent, 2, ""))]
        for curve in curves:
            power = curve.get("power", 1.0)
            x = shown(curve["values"][i], curve["quantity"], units, power)
            fs, state = curve["fs"][i], curve["states"][i]
            row_values += [x, math.inf if state == STABLE else fs]
            row_texts += [str(write(x, decimals.of(_quantity(curve["quantity"])), "")),
                          translate(TEXTS["stable"]) if state == STABLE else
                          ("" if fs is None else str(write(fs, places_fs, "")))]
        values.append(row_values)
        texts.append(row_texts)
    return {"header": header, "values": values, "texts": texts, "units": units}


def sensitivity_export(workspace: Workspace, project_id: str, chart: Mapping, path: str, kind: str | None = None,
                       translate: Translate | None = None) -> dict:
    """RF-14: the table of a sweep to CSV or to Excel (by ``kind`` or by the suffix of ``path``), the whole values in
    the units of the project and the units in the header; a stable point is written «∞ (stable)».
    In Excel, with the chart itself beside the table (review R02-25, RF-4)."""

    table = sensitivity_table(workspace, project_id, chart, translate)
    cells = [[t if isinstance(v, float) and math.isinf(v) else v for v, t in zip(vs, ts)]
             for vs, ts in zip(table["values"], table["texts"])]
    # imported when used: not at start (spec 001, «Rendimiento»)
    from ogr_suprablock.api.chart_xml import native_chart
    from ogr_suprablock.api.export import write_table

    written = write_table(path, table["header"], cells, kind, "Sensitivity",
                          native_chart(chart, table["header"], cells, translate or _same))
    return {"path": str(written), "rows": len(cells), "columns": len(table["header"])}
