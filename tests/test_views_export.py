# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 010, RF-16, RF-25 (decision 2): tables to CSV and to an Excel workbook written without a dependency."""

from __future__ import annotations

import csv
import io
import math
import shutil
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from ogr_suprablock.api.export import csv_bytes, write_table, xlsx_bytes

HEADER = ["ID", "Factor of Safety", "Wedge Volume (m³)", "Joint 1"]
ROWS = [[1, 0.400800187757788, 191.878288357813, "Joint 1"],
        [2, math.inf, 438.396449929903, "Junta <3> & «4»"],
        [3, None, 1e-12, ""]]
_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def read_xlsx(data: bytes) -> list[list]:
    """The cells of the first sheet: numbers as float, inline strings as text."""

    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = set(archive.namelist())
        assert {"[Content_Types].xml", "_rels/.rels", "xl/workbook.xml", "xl/_rels/workbook.xml.rels",
                "xl/worksheets/sheet1.xml"} <= names
        root = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    out = []
    for row in root.find("m:sheetData", _NS):
        cells = []
        for cell in row:
            if cell.get("t") == "inlineStr":
                cells.append(cell.find("m:is/m:t", _NS).text or "")
            else:
                cells.append(float(cell.find("m:v", _NS).text))
        out.append(cells)
    return out


def test_the_csv_reads_back_with_the_whole_numbers():
    text = csv_bytes(HEADER, ROWS).decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text)))
    assert rows[0] == HEADER
    assert float(rows[1][1]) == 0.400800187757788 and rows[2][1] == "inf" and rows[3][1] == ""
    assert rows[2][3] == "Junta <3> & «4»" and float(rows[3][2]) == 1e-12


def test_the_workbook_opens_and_has_the_same_cells():
    cells = read_xlsx(xlsx_bytes(HEADER, ROWS, "Wedge Results"))
    assert cells[0] == HEADER
    assert cells[1] == [1.0, 0.400800187757788, 191.878288357813, "Joint 1"]
    assert cells[2] == [2.0, "inf", 438.396449929903, "Junta <3> & «4»"]
    assert cells[3] == [3.0, 1e-12, ""]  # the empty cell is left out


def test_write_by_suffix():
    folder = Path(tempfile.mkdtemp(prefix="ogr-export-"))
    try:
        write_table(folder / "t.csv", HEADER, ROWS)
        write_table(folder / "t.xlsx", HEADER, ROWS)
        assert (folder / "t.csv").read_bytes().startswith(b"\xef\xbb\xbfID,")
        assert zipfile.is_zipfile(folder / "t.xlsx")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
