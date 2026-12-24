# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Tables to CSV and to Excel (spec 010, RF-16, RF-25; decision 2).

CSV: UTF-8 with a byte order mark (so that a spreadsheet reads the accents), a comma between fields, a decimal point
and the whole value of each number (``repr``: 17 significant figures), ``inf`` as the text the table shows.

Excel: an Office Open XML workbook (ECMA-376, SpreadsheetML) of one sheet written with the standard library, without a
dependency (the owner's choice): the four parts a reader needs (``[Content_Types].xml``, the relationships, the
workbook and the sheet), numbers as numbers and texts as inline strings, the header row in bold. The table of a chart takes with it a chart the
spreadsheet draws (review R02-25, RF-4; ``api.chart_xml``).
"""

from __future__ import annotations

import csv
import io
import math
import zipfile
from pathlib import Path
from typing import Sequence
from xml.sax.saxutils import escape

Cell = float | int | str | None


def _cell_text(value: Cell) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        number = float(value)
        if math.isinf(number):
            return "inf" if number > 0 else "-inf"
        if math.isnan(number):
            return ""
        return repr(value) if isinstance(value, float) else str(value)
    return str(value)


def csv_bytes(header: Sequence[str], rows: Sequence[Sequence[Cell]]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(header)
    for row in rows:
        writer.writerow([_cell_text(v) for v in row])
    return ("﻿" + buffer.getvalue()).encode("utf-8")


def _column_name(index: int) -> str:
    """A, B, …, Z, AA, … of a column counted from 0."""

    name = ""
    index += 1
    while index:
        index, rest = divmod(index - 1, 26)
        name = chr(65 + rest) + name
    return name


def _xml_text(text: str) -> str:
    # characters XML 1.0 does not allow are dropped
    clean = "".join(ch for ch in text if ch in "\t\n\r" or ord(ch) >= 0x20)
    return escape(clean)


def _sheet(header: Sequence[str], rows: Sequence[Sequence[Cell]], drawing: bool = False) -> str:
    lines = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
             '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
             'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheetData>']
    for r, row in enumerate([list(header)] + [list(x) for x in rows], start=1):
        cells = []
        for c, value in enumerate(row):
            ref = f"{_column_name(c)}{r}"
            style = ' s="1"' if r == 1 else ""
            if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value)):
                cells.append(f'<c r="{ref}"{style}><v>{repr(float(value)) if isinstance(value, float) else value}</v></c>')
            elif value is None or (isinstance(value, float) and math.isnan(value)):
                continue
            else:
                cells.append(f'<c r="{ref}" t="inlineStr"{style}><is><t xml:space="preserve">'
                             f'{_xml_text(_cell_text(value))}</t></is></c>')
        lines.append(f'<row r="{r}">{"".join(cells)}</row>')
    lines.append("</sheetData>" + ('<drawing r:id="rId1"/>' if drawing else "") + "</worksheet>")
    return "".join(lines)


_CONTENT_TYPES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                  '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                  '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                  '<Default Extension="xml" ContentType="application/xml"/>'
                  '<Override PartName="/xl/workbook.xml" '
                  'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                  '{sheets}'
                  '<Override PartName="/xl/styles.xml" '
                  'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                  '</Types>')
_SHEET_TYPE = ('<Override PartName="/xl/worksheets/sheet{n}.xml" '
               'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
_ROOT_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
              '<Relationship Id="rId1" '
              'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
              'Target="xl/workbook.xml"/></Relationships>')
_SHEET_REL = ('<Relationship Id="rId{n}" '
              'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
              'Target="worksheets/sheet{n}.xml"/>')
_STYLES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
           '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
           '<font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
           '<fills count="2"><fill><patternFill patternType="none"/></fill>'
           '<fill><patternFill patternType="gray125"/></fill></fills>'
           '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
           '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
           '<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
           '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs>'
           '</styleSheet>')

#: the parts of a chart, of the first sheet: their types and the relationship of each with the one before
_CHART_TYPES = ('<Override PartName="/xl/drawings/drawing1.xml" '
                'ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>'
                '<Override PartName="/xl/charts/chart1.xml" '
                'ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/>')
_ONE_REL = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/{kind}" '
            'Target="{target}"/></Relationships>')

Sheet = tuple[str, Sequence[str], Sequence[Sequence[Cell]]]


def _sheet_name(sheet: str, taken: set[str]) -> str:
    """A name a workbook takes: at most 31 characters, without : \\ / ? * [ ], and not one already taken."""

    base = "".join(ch for ch in sheet if ch not in ':\\/?*[]')[:31] or "Results"
    name, n = base, 2
    while name.lower() in taken:
        suffix = f" ({n})"
        name, n = base[:31 - len(suffix)] + suffix, n + 1
    taken.add(name.lower())
    return name


def workbook_bytes(sheets: Sequence[Sheet], chart=None) -> bytes:
    """A workbook of one sheet per ``(name, header, rows)`` (spec 017, decision 27), in their order. ``chart``: a
    ``chart_xml.NativeChart`` over the first sheet, drawn beside its table (review R02-25, RF-4)."""

    taken: set[str] = set()
    names = [_sheet_name(name, taken) for name, _header, _rows in sheets]
    entries = "".join(f'<sheet name="{_xml_text(name)}" sheetId="{i}" r:id="rId{i}"/>'
                      for i, name in enumerate(names, start=1))
    workbook = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                f'<sheets>{entries}</sheets></workbook>')
    count = len(sheets)
    relations = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 + "".join(_SHEET_REL.format(n=i) for i in range(1, count + 1))
                 + f'<Relationship Id="rId{count + 1}" '
                   'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
                   'Target="styles.xml"/></Relationships>')
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        types = "".join(_SHEET_TYPE.format(n=i) for i in range(1, count + 1)) + (_CHART_TYPES if chart else "")
        archive.writestr("[Content_Types].xml", _CONTENT_TYPES.format(sheets=types))
        archive.writestr("_rels/.rels", _ROOT_RELS)
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", relations)
        archive.writestr("xl/styles.xml", _STYLES)
        for i, (_name, header, rows) in enumerate(sheets, start=1):
            archive.writestr(f"xl/worksheets/sheet{i}.xml", _sheet(header, rows, chart is not None and i == 1))
        if chart is not None:
            from ogr_suprablock.api.chart_xml import chart_part, drawing_part

            archive.writestr("xl/worksheets/_rels/sheet1.xml.rels",
                             _ONE_REL.format(kind="drawing", target="../drawings/drawing1.xml"))
            archive.writestr("xl/drawings/drawing1.xml", drawing_part(chart))
            archive.writestr("xl/drawings/_rels/drawing1.xml.rels",
                             _ONE_REL.format(kind="chart", target="../charts/chart1.xml"))
            archive.writestr("xl/charts/chart1.xml", chart_part(chart, names[0]))
    return buffer.getvalue()


def xlsx_bytes(header: Sequence[str], rows: Sequence[Sequence[Cell]], sheet: str = "Results",
               chart=None) -> bytes:
    """A workbook of one sheet named ``sheet`` (at most 31 characters, without : \\ / ? * [ ])."""

    return workbook_bytes([(sheet, header, rows)], chart)


def csv_sections_bytes(sheets: Sequence[Sheet]) -> bytes:
    """The tables one after another in one CSV (spec 017, decision 19): for each, its title in a line, its header and
    its rows, and a blank line; UTF-8 with a byte order mark, as :func:`csv_bytes`."""

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    for index, (title, header, rows) in enumerate(sheets):
        if index:
            writer.writerow([])
        writer.writerow([title])
        writer.writerow(header)
        for row in rows:
            writer.writerow([_cell_text(v) for v in row])
    return ("\ufeff" + buffer.getvalue()).encode("utf-8")


FORMATS = ("csv", "xlsx")


def write_table(path: Path | str, header: Sequence[str], rows: Sequence[Sequence[Cell]], kind: str | None = None,
                sheet: str = "Results", chart=None) -> Path:
    """Write the table to ``path`` as ``kind`` («csv» or «xlsx»; by default, by its suffix), in Excel with ``chart``
    (:func:`workbook_bytes`)."""

    path = Path(path)
    kind = kind or ("xlsx" if path.suffix.lower() == ".xlsx" else "csv")
    data = xlsx_bytes(header, rows, sheet, chart) if kind == "xlsx" else csv_bytes(header, rows)
    path.write_bytes(data)
    return path
