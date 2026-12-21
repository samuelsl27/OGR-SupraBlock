# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-03: a pattern in the toppling: how many bolts a row has (RF-1), the force of the bolts of each block and the
rows it comes from (RF-2), the block of each row (RF-3) and the first failure of the toe between two points of the
search (RF-4).

The numbers are external (rule 1): the batch results of the program of reference (15 digits), whose name is not
written (rule 9), for 23 patterns of 75 kN bolts normal to the face, 16 m long, on the toppling of a joint 57/338 of its
tutorial on support optimisation (face 65/185, 15 m high, 25 m long; upper face 0/185 with a bench of 7.5 m; base
36°; spacing 2.4 m; φ 35°; γ 26 kN/m³), and the tables of blocks of that joint exported by hand from its steps 3 and 5.
"""

from __future__ import annotations

from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.support.layout import sources
from ogr_suprablock.core.support.model import NORMAL, BoltPattern, Support
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results
from ogr_suprablock.core.views.columns import Text, column, value
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.i18n.es_views import ES as ES_VIEWS

from test_support_forces import simple
from test_toppling_analysis import prop, toppling_joints

SLOPE = Slope(face=SlopeFace(65.0, 185.0, 15.0, False, False, 25.0), upper_face=UpperFace(0.0, 185.0, False, 7.5),
              base=Base(36.0), material=Material(26.0))
JOINTS = toppling_joints(((57.0, 338.0),), 2.4, prop("p1", 0.0, 35.0))
#: the batch results of the program of reference: (horizontal spacing, vertical spacing along the face) → its factor
#: of safety; one row at the crest with a vertical spacing of 30 m
REFERENCE = {(2.0, 30.0): 0.825752321245597, (2.2, 30.0): 0.823677023014166, (2.4, 30.0): 0.823677023014166,
             (2.6, 30.0): 0.821680112725407, (2.75, 30.0): 0.821680112725407, (3.0, 30.0): 0.821680112725407,
             (3.5, 30.0): 0.819756845729903, (4.0, 30.0): 0.819756845729903, (5.0, 30.0): 0.817902871264932,
             (3.0, 2.0): 1.30178685988878, (3.0, 2.5): 1.06933372952604, (3.0, 4.0): 1.00101481116305,
             (3.0, 5.0): 0.938087239928484, (3.0, 6.0): 0.919970900108842, (3.0, 8.0): 0.906950153633937,
             (3.0, 10.0): 0.8437862024582, (3.0, 17.0): 0.821680112725407, (2.0, 2.5): 1.33257987898201,
             (2.0, 4.0): 1.09857726471139}
#: the patterns with a column on each end of the slope (12.5 m a whole number of horizontal spacings): the factor of the
#: program of reference, which counts that column twice, and a pattern with the same number of bolts a row here
AT_THE_ENDS = {(2.5, 30.0): (0.825752321245597, 13, (2.0, 30.0)), (6.25, 30.0): (0.819756845729903, 7, (3.5, 30.0)),
               (12.5, 30.0): (0.817902871264932, 5, (5.0, 30.0)), (2.5, 2.5): (1.33257987898201, 13, (2.0, 2.5))}


def _support(sx: float, sy: float) -> Support:
    return Support((simple(75.0),), patterns=(BoltPattern("b1", 16.0, NORMAL, horizontal_spacing=sx,
                                                           vertical_spacing=sy),))


def _toppling(sx: float, sy: float) -> dict:
    data = toppling_results(SLOPE, JOINTS, TopplingOptions(support=_support(sx, sy)))
    [orientation] = data["orientations"]
    return orientation


def _close(found, expected, relative):
    assert abs(found - expected) <= relative * abs(expected), (found, expected)


def _rows_of_blocks(orientation: dict) -> list[list[int]]:
    return [sorted(f["row"] for f in b["bolt_forces"]) for b in orientation["blocks"]]


# ------------------------------------------------------------ RF-3 and RF-4: as the program of reference


def test_the_patterns_of_the_batch_of_the_program_of_reference():
    """RF-3, RF-4: the 19 patterns without a column on the ends of the slope, to 1e-7 (before, 3 × 2.5 m gave 1.2483
    and 2 × 4 m 1.2541)."""

    for (sx, sy), expected in REFERENCE.items():
        _close(_toppling(sx, sy)["fs"], expected, 1e-7)


def test_a_row_acts_on_the_first_block_it_enters_as_the_tables_of_the_program_of_reference():
    """RF-3: the force of the bolts of each block, as the tables of blocks of the program of reference give it by
    equilibrium (all blocks slide: 39.00 kN/m a row of 13 bolts). Step 5, 2 × 1.333 m: 78.00 kN/m on blocks 1 to 5
    and 117.00 on block 6 (with the block under the head, three rows on block 4). Step 3, 2.5 × 2.5 m: one row on
    blocks 1 to 5 and two on block 6 (two on block 5 with the block under the head); there the program of reference
    has 13 bolts a row and this program 11 (RF-1): 33 kN/m a row."""

    step_5 = _toppling(2.0, 2.0 / 1.5)
    forces = [value(column("toppling_blocks", "bolt_force"), b) for b in step_5["blocks"]]
    for found, expected in zip(forces, (78.0, 78.0, 78.0, 78.0, 78.0, 117.0, 0.0, 0.0, 0.0)):
        assert abs(found - expected) < 1e-9, forces
    step_3 = _toppling(2.5, 2.5)
    assert [len(rows) for rows in _rows_of_blocks(step_3)] == [1, 1, 1, 1, 1, 2, 0, 0, 0]
    assert _rows_of_blocks(step_3)[5] == [1, 2]
    assert abs(value(column("toppling_blocks", "bolt_force"), step_3["blocks"][5]) - 66.0) < 1e-9


def test_the_toe_that_fails_between_two_points_of_the_search_is_found():
    """RF-4: 2 × 4 m: the toe fails from F = 1.0986 to 1.1572, between two points of the grid of the search (1.045
    and 1.200), and again from 1.2541. Its first failure is the factor of safety: 1.0986, as the program of reference;
    a block that turns from toppling to sliding there makes the need of the toe jump (the height of its push, R01-41)."""

    orientation = _toppling(2.0, 4.0)
    _close(orientation["fs"], REFERENCE[(2.0, 4.0)], 1e-7)
    assert {b["mode"] for b in orientation["blocks"]} >= {"toppling", "sliding"}


# ------------------------------------------------------------ RF-1: the bolts of a row on the ends of the slope


def test_a_column_on_an_end_of_the_slope_counts_once():
    """RF-1: with 12.5 m a whole number of horizontal spacings the program of reference counts twice the columns on
    the two ends; this program once: 11, 5 and 3 bolts a row where it counts 13, 7 and 5. With a pattern of the same
    number of bolts a row as it, this program gives its factor of safety: the difference is the count alone."""

    geometry = slope_geometry(SLOPE)
    for (sx, sy), (expected, theirs, same) in AT_THE_ENDS.items():
        [source] = sources(_support(sx, sy), geometry)
        [(_, per_metre), *_] = source.rows(20.0, 25.0)
        assert round(per_metre * 25.0) == theirs - 2
        found = _toppling(sx, sy)["fs"]
        assert found < expected * (1.0 - 1e-3), (sx, sy, found)  # fewer bolts: the safe side
        _close(_toppling(*same)["fs"], expected, 1e-7)


# ------------------------------------------------------------ RF-2: the bolts of each block in its details


def test_the_details_of_the_blocks_give_the_force_of_the_bolts_and_their_rows():
    """RF-2: 3 × 2.5 m: 27 kN/m a row (9 bolts of 75 kN in 25 m); rows 1 and 2 on block 6, row 7 on the toe, nothing
    on the blocks behind the crest. Through the API, in English and in Spanish, with the unit of the column."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.gui.report.translate import report_translator

    project = default_project("metric_kpa").with_section("slope", SLOPE).with_section("joints", JOINTS)
    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(project.with_section("support", _support(3.0, 2.5))))
    call(workspace, "settings_set", project_id=pid, analyses={"wedge": False, "planar": False, "toppling": True})
    call(workspace, "compute", project_id=pid)
    table = call(workspace, "toppling_blocks", project_id=pid)
    keys = [c["key"] for c in table["columns"]]
    assert {c["key"]: c["header"] for c in table["columns"]}["bolt_force"] == "Bolt Force (kN/m)"
    texts = [dict(zip(keys, r["texts"])) for r in table["rows"]]
    assert [t["bolt_force"] for t in texts] == ["27.00"] * 5 + ["54.00", "0.00", "0.00", "0.00"]
    assert [t["bolts"] for t in texts] == ["Pattern 1: row 7", "Pattern 1: row 6", "Pattern 1: row 5",
                                           "Pattern 1: row 4", "Pattern 1: row 3", "Pattern 1: rows 1, 2", "—", "—",
                                           "—"]
    spanish = call(workspace, "toppling_blocks", project_id=pid, translate=report_translator("es"))
    headers = {c["key"]: c["header"] for c in spanish["columns"]}
    assert headers["bolt_force"] == "Fuerza de los bulones (kN/m)" and headers["bolts"] == "Bulones"
    assert dict(zip(keys, spanish["rows"][5]["texts"]))["bolts"] == "Malla 1: filas 1, 2"


def test_the_bolts_of_a_block_name_the_ends_of_couples_and_the_spot_bolts():
    """RF-2: a block with the end of a row that acts as a couple, a spot bolt and the end of a spot bolt; a result of
    before R02-03 (without rows) names its pattern alone; a block without bolts has none."""

    bolts = column("toppling_blocks", "bolts")
    force = column("toppling_blocks", "bolt_force")
    block = {"bolt_forces": [
        {"source": "pattern:1", "force": [3.0, -4.0], "end": "end", "row": 4},
        {"source": "pattern:1", "force": [3.0, -4.0], "end": "end", "row": 2},
        {"source": "spot_bolt:2", "force": [3.0, 4.0], "end": "head", "row": 0},
        {"source": "spot_bolt:1", "force": [-3.0, -4.0], "end": "end", "row": 0},
        {"source": "pattern:2", "force": [0.0, 0.0], "end": "head", "row": 1}]}
    found = value(bolts, block)
    assert isinstance(found, Text)
    assert found.english() == ("Pattern 1: ends of rows 2, 4; Pattern 2: row 1; Spot bolt 1: end; Spot bolt 2")
    spanish = found.render(lambda key: {**ES_VIEWS, "Spot bolt {number}": "Bulón suelto {number}"}.get(key, key))
    assert spanish == "Malla 1: extremos de las filas 2, 4; Malla 2: fila 1; Bulón suelto 1: extremo; Bulón suelto 2"
    assert abs(value(force, block) - 10.0) < 1e-12  # the resultant (6, −8)
    old = {"bolt_forces": [{"source": "pattern:1", "force": [1.0, 0.0], "point": [0, 0], "end": "head"}]}
    assert value(bolts, old).english() == "Pattern 1"
    assert value(bolts, {"bolt_forces": []}) is None and value(force, {"bolt_forces": []}) == 0.0
