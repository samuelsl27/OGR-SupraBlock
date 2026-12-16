# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-05: the tensioned bolts that would push a block upslope hold it instead.

An active bolt is the support that «decreases the driving force» (the help of the program of reference, «Active and
Passive Bolt Models»; the tensioned anchor of Hoek and Bray 1981 and Wyllie and Mah 2004): it acts before the block
moves and cannot set it moving, since towards its anchor it slackens. When with the active bolts the movement is one
that no other active force pushes, the block is held by its support: infinite factor of safety, as a stable block, and
said apart from it.

The cases are the batch of experiments of the review (the wedge of the tutorial on wedges and a planar block with one
spot bolt, active, of growing force; the same force as a point load; two passive bolts), written here in numbers, and
the factors of safety of the batch output of the program of reference, with 15 digits, at 1e-9 relative. Where the
bolt reverses the movement the program of reference writes 100 and every force 0: held. Not to be changed to make a
change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import math

import numpy as np

from ogr_suprablock.core.loads.model import UPPER_FACE, Loads, PointLoad
from ogr_suprablock.core.modes.model import OPTIONS, ModeFilter
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.slope.model import Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.support.blocks import held_by_bolts
from ogr_suprablock.core.support.model import TREND_PLUNGE, SpotBolt, Support
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

import test_planar_validation as planar_cases
import test_wedge_validation as wedge_cases
from test_support_forces import simple

INF = math.inf

# ------------------------------------------------------------ the wedge

#: slope face 65/185, 20 m high, upper face 12/185, γ 26 kN/m³; joints 45/125 and 70/225, c 0, φ 35°
WEDGE_SLOPE = wedge_cases._slope((65.0, 185.0), (12.0, 185.0), 20.0)
WEDGE_JOINTS = wedge_cases._joints((45.0, 125.0), (70.0, 225.0))
#: the spot bolt: 34 m, 5/25, on the slope face 7.356 m down from the crest, at the origin
WEDGE_BOLT = SpotBolt("b1", 34.0, TREND_PLUNGE, 5.0, 25.0, horizontal=0.0, vertical=7.355852793083279)
#: force (kN) → the factor of safety of the program of reference with the bolt active and with the same force as a
#: point load on the upper face at the crest; None: the bolt holds the wedge (100 and every force 0)
WEDGE = {
    5000.0: (1.56280765060688, 1.56280765060688),
    10000.0: (2.33555997602111, 2.33555997602111),
    15000.0: (3.43132539839548, 3.43132539839548),
    20000.0: (5.10614853532498, 5.10614853532498),
    25000.0: (7.98386831567085, 7.98386831567085),
    30000.0: (14.0865561271114, 14.0865561271114),
    50000.0: (None, 16.5972656956148),
    100000.0: (None, 5.39007830737881),
}
#: the same bolt passive
WEDGE_PASSIVE = {20000.0: 2.99627925370522, 50000.0: 6.00781666579345}

# ------------------------------------------------------------ the planar block

#: slope face 50/180, 20 m high, 1 m long, upper face horizontal, γ 26 kN/m³; the plane 35/180, c 0, φ 25°
PLANAR_SLOPE = Slope(face=SlopeFace(50.0, 180.0, 20.0, False, False, 1.0), upper_face=UpperFace(0.0, 180.0, True, 7.5),
                     material=Material(26.0))
PLANAR_JOINTS = planar_cases._joints(35.0, parameters=(0.0, 25.0, 0.0))
#: the spot bolt: 40 m, 0/10, on the slope face 13.054 m down from the crest
PLANAR_BOLT = SpotBolt("b1", 40.0, TREND_PLUNGE, 0.0, 10.0, horizontal=0.0, vertical=13.054072893322786)
PLANAR = {
    500.0: (0.951215484889798, 0.951215484889798),
    1000.0: (1.42861701143342, 1.42861701143342),
    1500.0: (2.39087541935456, 2.39087541935456),
    2000.0: (5.33871276729155, 5.33871276729155),
    4000.0: (None, 2.32277702986907),
    8000.0: (None, 0.976381617447552),
}


def _wedge(force: float | None = None, active: bool = True, load: float | None = None, **options) -> dict:
    support = None if force is None else Support((simple(force, active),), spot_bolts=(WEDGE_BOLT,))
    loads = None if load is None else Loads(point_loads=(PointLoad(5.0, 25.0, load, UPPER_FACE),))
    data = wedge_results(WEDGE_SLOPE, WEDGE_JOINTS, WedgeOptions(support=support, loads=loads, **options))
    assert len(data["wedges"]) == 1, data
    return data["wedges"][0]


def _planar(force: float | None = None, load: float | None = None, **options) -> dict:
    support = None if force is None else Support((simple(force),), spot_bolts=(PLANAR_BOLT,))
    loads = None if load is None else Loads(point_loads=(PointLoad(0.0, 10.0, load, UPPER_FACE),))
    data = planar_results(PLANAR_SLOPE, PLANAR_JOINTS, PlanarOptions(support=support, loads=loads, **options))
    assert len(data["blocks"]) == 1, data
    return data["blocks"][0]


def _close(value, expected, relative=1e-9):
    assert abs(value - expected) <= relative * abs(expected), (value, expected)


def _is_held(row: dict) -> None:
    """The state of a held block: as a stable one (∞, no movement, no forces), its own mode, the bolts favourable."""

    assert row["held_by_support"] and row["mode"] == "held", row["mode"]
    assert row["fs"] == INF and row["driving_force"] == 0.0 and row["resisting_force"] == 0.0
    assert row["required_pressure"] == 0.0
    assert row["sliding"] == {"trend": None, "plunge": None}
    assert "active_bolts" in row["favourable"]
    assert row["support"]["bolts"], "its bolts are still given"


def test_the_wedge_is_held_where_the_active_bolt_reverses_its_movement():
    """RF-1: the factors of the program of reference up to 30 000 kN; with 50 000 and 100 000 kN the bolt would push the
    wedge up its line of intersection (plunge −41.3°): held."""

    for force, (expected, _) in WEDGE.items():
        row = _wedge(force)
        if expected is None:
            _is_held(row)
        else:
            assert not row["held_by_support"] and row["mode"] == "sliding_two", (force, row["mode"])
            _close(row["fs"], expected)


def test_the_planar_block_is_held_where_the_active_bolt_reverses_its_movement():
    """RF-1: the factors of the program of reference up to 2000 kN; with 4000 and 8000 kN (0.976 before: under 1)
    held."""

    for force, (expected, _) in PLANAR.items():
        row = _planar(force)
        if expected is None:
            _is_held(row)
            assert row["normal_force"] == 0.0 and row["shear_strength"] == 0.0
        else:
            assert not row["held_by_support"] and row["mode"] == "sliding_one", (force, row["mode"])
            _close(row["fs"], expected)


def test_a_load_that_pushes_the_block_upslope_is_still_computed():
    """RF-2: the same forces as a point load are a load, which may push the block upslope: the factors of the program of
    reference, upslope ones too (negative plunge)."""

    for force, (_, expected) in WEDGE.items():
        row = _wedge(load=force)
        assert not row["held_by_support"] and row["mode"] == "sliding_two"
        _close(row["fs"], expected)
    assert _wedge(load=50000.0)["sliding"]["plunge"] < 0.0
    for force, (_, expected) in PLANAR.items():
        row = _planar(load=force)
        assert not row["held_by_support"] and row["mode"] == "sliding_one"
        _close(row["fs"], expected)
    assert _planar(load=8000.0)["sliding"]["plunge"] < 0.0


def test_passive_bolts_hold_nothing():
    """A passive bolt adds to the resisting force and does not change the movement: the factors of the program of
    reference."""

    for force, expected in WEDGE_PASSIVE.items():
        row = _wedge(force, active=False)
        assert not row["held_by_support"]
        _close(row["fs"], expected)


def test_the_threshold_is_where_the_bolt_cancels_the_driving_force():
    """Hoek and Bray (1981), the tensioned anchor on a plane: the driving force is W sin ψ − T cos(θ) with θ the angle
    of the bolt with the plane up its dip; it reverses at T = W sin ψ / cos θ. The bolt plunges 10° into the slope and
    the plane dips 35° out of it, θ = 45°. Just under that force the block is computed (with a factor that grows
    without limit); just over it, it is held."""

    weight = _planar()["weight"]
    threshold = weight * math.sin(math.radians(35.0)) / math.cos(math.radians(45.0))
    under, over = _planar(threshold * (1.0 - 1e-6)), _planar(threshold * (1.0 + 1e-6))
    assert not under["held_by_support"] and math.isfinite(under["fs"]) and under["fs"] > 1e4
    _is_held(over)


def test_the_criterion_of_a_batch():
    """RF-1, the criterion on its own: held when the bolts act and, with them, either the block moves where nothing but
    them pushes it (also a block that did not move without them) or it stops moving; not held without bolts, nor when
    the other forces push the movement, nor when it did not move either way."""

    weight = np.full(6, 10.0)
    others = np.zeros((6, 3))
    others[4] = (0.0, 0.0, 30.0)  # a load that lifts the block: it pushes it up
    bolts = np.zeros((6, 3))
    bolts[[0, 1, 2, 3, 4]] = (0.0, 0.0, 50.0)
    up, down = np.array([0.0, 0.0, 1.0]), np.array([0.0, 0.0, -1.0])
    direction = np.array([up, down, [np.nan] * 3, up, up, up])
    moves = np.array([True, True, False, True, True, True])
    moved_without = np.array([True, True, True, False, True, True])
    held = held_by_bolts(weight, others, bolts, moves, direction, moved_without)
    assert held.tolist() == [True, False, True, True, False, False]


def test_the_mode_filter_does_not_exclude_a_held_block():
    """Spec 015 classes a block by how its joints let it move; a held block does not move, so no option of the filter
    excludes it, «Infinitely stable» included."""

    nothing = ModeFilter(True, **{option: False for option in OPTIONS})
    data = planar_results(PLANAR_SLOPE, PLANAR_JOINTS,
                          PlanarOptions(support=Support((simple(8000.0),), spot_bolts=(PLANAR_BOLT,)),
                                        mode_filter=nothing))
    assert [b["mode"] for b in data["blocks"]] == ["held"] and not data["excluded"]
    assert data["min_fs"] == INF
    # without the bolt the same filter excludes the block
    assert not planar_results(PLANAR_SLOPE, PLANAR_JOINTS, PlanarOptions(mode_filter=nothing))["blocks"]


# ------------------------------------------------------------ T2: the text of a held block


def _held_workspace(force: float = 8000.0):
    """The planar block of the batch, with its bolt, through the API: held with 8000 kN."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project.document import Document
    from ogr_suprablock.core.project.model import default_project

    project = default_project("metric_kpa").with_section("slope", PLANAR_SLOPE).with_section("joints", PLANAR_JOINTS)
    project = project.with_section("support", Support((simple(force),), spot_bolts=(PLANAR_BOLT,)))
    settings = project.section("settings")
    from dataclasses import replace

    project = project.with_section("settings", replace(settings, analyses={"wedge": False, "planar": True,
                                                                           "toppling": False}))
    workspace = Workspace(auto_compute=False)
    project_id = workspace.add(Document(project))
    call(workspace, "compute", project_id=project_id)
    return workspace, project_id


def test_the_table_the_details_and_the_export_say_held_by_support():
    """RF-1: «∞ (stable by support)» where a stable block says «∞ (stable)», in the table, the details and the export;
    its value is ∞ and it sorts last, as a stable one; in Spanish too."""

    import csv
    import tempfile
    from pathlib import Path

    from ogr_coreblock.units.display import Decimals

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.ops.results import cell
    from ogr_suprablock.core.views.columns import HeldInfinity, column, sort_key, value
    from ogr_suprablock.i18n import spanish

    workspace, project_id = _held_workspace()
    table = call(workspace, "results_table", project_id=project_id, analysis="planar")
    at = [c["key"] for c in table["columns"]].index("fs")
    [row] = table["rows"]
    assert row["cells"][at] == INF and row["texts"][at] == "∞ (stable by support)"
    details = call(workspace, "result_details", project_id=project_id, analysis="planar")
    item = next(i for i in details["items"] if i["key"] == "fs")
    assert item["value"] == INF and item["text"] == "∞ (stable by support)"
    assert "active_bolts" in details["favourable"]
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "planar.csv"
        call(workspace, "results_export", project_id=project_id, analysis="planar", path=str(path))
        text = path.read_text(encoding="utf-8-sig")
    assert "∞ (stable by support)" in text and "∞ (stable)" not in text.replace("∞ (stable by support)", "")
    # the value of the column: ∞, said apart; a stable row keeps its text
    fs = column("planar", "fs")
    held = value(fs, {"fs": INF, "held_by_support": True})
    assert isinstance(held, HeldInfinity) and held == INF and math.isinf(held)
    assert cell(fs, held, "metric_kpa", Decimals()) == (INF, "∞ (stable by support)")
    assert cell(fs, value(fs, {"fs": INF}), "metric_kpa", Decimals()) == (INF, "∞ (stable)")
    assert sorted([held, 2.0, INF, 0.5], key=sort_key)[:2] == [0.5, 2.0]
    texts = spanish()
    assert cell(fs, held, "metric_kpa", Decimals(), lambda key: texts.get(key, key))[1] == \
        "∞ (estable por sostenimiento)"


# ------------------------------------------------------------ T3: the optimization


def _optimized_planar(design: float, force: float = 8000.0):
    """The planar block of the batch with a pattern of bolts like the spot one (0/10, 40 m), optimized every 0.5 m."""

    from dataclasses import replace

    from ogr_suprablock.core.project.model import default_project
    from ogr_suprablock.core.support.model import BoltPattern

    project = default_project("metric_kpa").with_section("slope", PLANAR_SLOPE).with_section("joints", PLANAR_JOINTS)
    pattern = BoltPattern("b1", 40.0, TREND_PLUNGE, 0.0, 10.0, optimize=True)
    project = project.with_section("support", Support((simple(force),), (pattern,)))
    settings = project.section("settings")
    return project.with_section("settings", replace(settings, design_fs=design,
                                                    analyses={"wedge": False, "planar": True, "toppling": False}))


def test_the_optimization_takes_a_held_block_as_reaching_the_design_factor():
    """RF-3: a bolt of 8000 kN on the planar block of 1 m reverses it at any spacing up to the length of the face: held,
    the design factor is reached and the search goes on to the largest spacing that still holds it or reaches it.
    Before, every spacing left it under 1 (0.976 with one bolt) and none was found."""

    from ogr_suprablock.core.support.optimize import _least_fs, resolved_support

    project = _optimized_planar(1.5)
    support, said = resolved_support(project)
    assert said["found"], said
    least = _least_fs(project, support)
    assert least["planar"] >= 1.5


def test_when_no_spacing_is_found_the_block_that_prevents_it_is_said():
    """RF-4: the analysis, the number and the volume of the block with the least factor at the least spacing, in the
    sentence and in ``governing``; in Spanish too."""

    from ogr_suprablock.core.messages import said_of
    from ogr_suprablock.core.support.optimize import resolved_support
    from ogr_suprablock.i18n import spanish

    project = _optimized_planar(50.0, force=1.0)
    support, said = resolved_support(project)
    assert not said["found"] and said["reason"]["code"] == "support.not_found"
    governing = said["governing"]
    data = planar_results(PLANAR_SLOPE, PLANAR_JOINTS,
                          PlanarOptions(support=support, design_fs=50.0))
    [row] = data["blocks"]
    assert governing["analysis"] == "planar" and governing["block"] == row["id"]
    _close(governing["volume"], row["volume"])
    _close(governing["fs"], row["fs"])
    message = said["reason"]["message"]
    assert f"block {row['id']}" in message and f"{row['volume']:.4g} m³" in message, message
    texts = spanish()
    spanish_text = said_of(said["reason"]).render(lambda key: texts.get(key, key))
    assert f"bloque {row['id']}" in spanish_text and "Plana" in spanish_text, spanish_text


# ------------------------------------------------------------ T4: the spacing applied in the dialog


def test_the_dialog_of_patterns_says_the_spacing_applied():
    """RF-5: with the optimization ticked, under it the spacing the last calculation applied (the one of the status
    bar) and what the optimization said; before any calculation, that there is none; hidden without the optimization.
    The window gives the dialog the optimization of its current results."""

    from dataclasses import replace

    from _gui import program

    from ogr_suprablock.core.support.model import BoltPattern
    from ogr_suprablock.core.support.optimize import resolved_support
    from ogr_suprablock.core.support.section import SUPPORT
    from ogr_suprablock.gui.slope_dialogs import units_of
    from ogr_suprablock.gui.support_dialogs import BoltPatternsEditor

    with program() as app:
        window = app.new_project()
        got = window.run("support_get")
        first = got["support"]["bolt_properties"][0]["key"]
        pattern = replace(BoltPattern(first), optimize=True, horizontal_spacing=2.0, vertical_spacing=4.0 / 3.0)
        patterns = SUPPORT.write(Support(patterns=(pattern,)))["patterns"]
        got = {**got, "support": {**got["support"], "patterns": patterns}}
        _, said = resolved_support(_optimized_planar(50.0, force=1.0))
        editor = BoltPatternsEditor(got, units_of(got["units"]), optimization=said)
        assert editor.applied_note.isVisibleTo(editor)
        text = editor.applied_note.text()
        assert "Spacing applied in the last calculation: 0.5 × 0.5 m" in text, text
        assert "it is prevented by block 1" in text, text
        assert editor.boxes["horizontal_spacing"].value() == 2.0  # the one given stays, grey
        bare = BoltPatternsEditor(got, units_of(got["units"]))
        assert bare.applied_note.text() == "Spacing applied in the last calculation: not computed yet"
        bare.optimize.setChecked(False)
        assert not bare.applied_note.isVisibleTo(bare)
        # the window hands the dialog the optimization of its results
        window.document.edit("R01-05", _optimized_planar(50.0, force=1.0))
        window.run("compute")
        window.do_bolt_patterns()
        shown = window.support_dialog.findChild(BoltPatternsEditor)
        assert "0.5 × 0.5 m" in shown.applied_note.text(), shown.applied_note.text()
        window.support_dialog.reject()
