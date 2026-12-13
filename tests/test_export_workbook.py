# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 017, RF-13 (decision 27): a workbook of several sheets and a CSV of several tables, without dependencies.

The workbook is read back with the standard library (its parts and their XML, ECMA-376), as spec 010 reads its own.
"""

from __future__ import annotations

import io
import math
import zipfile
from xml.etree import ElementTree

from ogr_suprablock.api.export import csv_sections_bytes, workbook_bytes, xlsx_bytes

MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RELS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def _read(data: bytes) -> dict[str, list[list[str]]]:
    """The sheets of a workbook by name, each a list of rows of cell texts."""

    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.testzip() is None
        types = archive.read("[Content_Types].xml").decode("utf-8")
        workbook = ElementTree.fromstring(archive.read("xl/workbook.xml"))
        relations = ElementTree.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        targets = {r.get("Id"): r.get("Target") for r in relations}
        out = {}
        for sheet in workbook.iter(f"{MAIN}sheet"):
            target = targets[sheet.get(f"{RELS}id")]
            assert f"/xl/{target}" in types
            root = ElementTree.fromstring(archive.read(f"xl/{target}"))
            rows = []
            for row in root.iter(f"{MAIN}row"):
                cells = []
                for c in row.iter(f"{MAIN}c"):
                    v = c.find(f"{MAIN}v")
                    t = c.find(f"{MAIN}is/{MAIN}t")
                    cells.append(v.text if v is not None else t.text)
                rows.append(cells)
            out[sheet.get("name")] = rows
    return out


def test_rf13_a_workbook_has_one_sheet_per_table_in_order_with_its_numbers_whole():
    data = workbook_bytes([("Wedge", ["ID", "Factor of Safety"], [[1, 0.70020753820971], [2, "∞ (stable)"]]),
                           ("Planar", ["ID", "Factor of Safety"], [[1, 0.5], [2, None]]),
                           ("Toppling", ["ID"], [["N/A"]]),
                           ("Wedge", ["ID"], [])])
    sheets = _read(data)
    assert list(sheets) == ["Wedge", "Planar", "Toppling", "Wedge (2)"]  # a name taken twice is made unique
    assert sheets["Wedge"] == [["ID", "Factor of Safety"], ["1", "0.70020753820971"], ["2", "∞ (stable)"]]
    assert float(sheets["Wedge"][1][1]) == 0.70020753820971  # every digit
    assert sheets["Planar"][2] == ["2"]  # an empty cell is left out
    assert sheets["Toppling"] == [["ID"], ["N/A"]]
    one = _read(xlsx_bytes(["a"], [[1.5]], "Results: [x]"))
    assert list(one) == ["Results x"]


def test_rf13_a_csv_holds_the_tables_one_after_another_with_their_titles():
    data = csv_sections_bytes([("Wedge Analysis", ["ID", "Factor of Safety"], [[1, 1 / 3], [2, math.inf]]),
                               ("Planar Analysis", ["ID"], [["N/A"]])])
    assert data.startswith("﻿".encode("utf-8"))
    lines = data.decode("utf-8-sig").split("\r\n")
    assert lines == ["Wedge Analysis", "ID,Factor of Safety", f"1,{1 / 3!r}", "2,inf", "", "Planar Analysis", "ID",
                     "N/A", ""]
