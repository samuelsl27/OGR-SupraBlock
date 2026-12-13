# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the tests of the batch calculation share (spec 017): the projects of the tutorials of the reference program
that its tutorial 7 computes by batch, written to files, and readers of what the batch writes.

The projects come from the data the tests of specs 004–008 and 012 already transcribe (rule 1; the program of
reference is not named, rule 9): tutorial 1 (the slope and the four joints), tutorial 3 (its water), tutorial 4 (its
seismic load) and tutorial 5 (its probabilistic model).
"""

from __future__ import annotations

import csv
import io
from pathlib import Path

from test_export_workbook import _read as read_workbook  # noqa: F401  (re-exported for the tests of the batch)

from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.compute import versions
from ogr_suprablock.core.project.model import default_project


def tutorial_1():
    import test_toppling_analysis as toppling_cases

    project = default_project("metric_kpa")
    return project.with_section("slope", toppling_cases.TUTORIAL_1).with_section("joints",
                                                                                  toppling_cases.TUTORIAL_1_JOINTS)


def tutorial_3():
    """Tutorial 1 (with its toppling data: the overall base of 42° and the spacing of 2 m) and the water of tutorial 3."""

    import test_water_validation as water_cases

    return tutorial_1().with_section("water", water_cases.TUTORIAL_3_WATER)


def tutorial_4():
    import test_loads_validation as load_cases

    return load_cases._project(load_cases.TUTORIAL_4)


def save(project, path: Path) -> Path:
    """``project`` written to ``path`` as a project file, without results."""

    fileformat.write_file(Path(path), fileformat.to_bytes(project, {}, *versions()))
    return Path(path)


def read_sections(path: Path) -> dict[str, tuple[list[str], list[list[str]]]]:
    """The tables of a CSV of the batch by their title: (header, rows of texts)."""

    text = Path(path).read_bytes().decode("utf-8-sig")
    out: dict[str, tuple[list[str], list[list[str]]]] = {}
    title, header = None, None
    for row in csv.reader(io.StringIO(text)):
        if not row:
            title, header = None, None
        elif title is None:
            title = row[0]
        elif header is None:
            header = row
            out[title] = (header, [])
        else:
            out[title][1].append(row)
    return out
