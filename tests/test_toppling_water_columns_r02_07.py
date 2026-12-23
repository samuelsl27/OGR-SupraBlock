# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-07: the water forces of each toppling block in the table of its blocks (RF-2), what the normal force on the base
is (RF-2b), and that they are those of the literature.

External (rule 1): the closed forms of Wyllie and Mah (2004), section 9.4.7, V₁ = ½γw cos α yw², V₃ = ½γw cos α zw² and
V₂ = ½γw cos α Δx (yw + zw), on problem 11 of the verification manual of toppling with its joints full (example 1 of
Goodman and Bray 1976 with water, FS 0.972 published), with the lengths of the joints from the heights of its blocks;
and the equilibrium of every block along and across its base, written here from the columns of the table.
"""

from __future__ import annotations

import math
from dataclasses import replace

from ogr_coreblock.design import NONE, DesignStandard, Factor

from ogr_suprablock.core.joints.model import Joints
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results
from ogr_suprablock.core.views.columns import COLUMNS, column, value
from ogr_suprablock.core.water.model import ELEVATION, Groundwater, Ponded, Water

from test_toppling_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS
from test_water_toppling import PROBLEM_11, PROBLEM_11_JOINTS

FACES = ("water_base", "water_rear", "water_front", "water_top")
#: a level over the whole slope: every joint full to the top of its contact
FULL = Water(groundwater=Groundwater(ELEVATION, 1000.0, 1.0, 1.0))


def _of(block, key):
    return value(column("toppling_blocks", key), block)


def _orientation(water, slope=PROBLEM_11, joints: Joints = PROBLEM_11_JOINTS, **options):
    [found] = toppling_results(slope, joints, TopplingOptions(water=water, **options))["orientations"]
    return found


def _close(found, expected, scale=1.0):
    assert abs(found - expected) <= 1e-9 * max(scale, abs(expected)), (found, expected)


# ------------------------------------------------------------ RF-1, RF-2: the forces of the literature


def test_the_columns_are_the_forces_of_wyllie_and_mah_with_the_joints_full():
    found = _orientation(FULL)
    assert abs(found["fs"] - 0.972) < 5e-4  # published
    blocks, step, dx = found["blocks"], found["step"], found["spacing"]
    heights = [b["height"] for b in blocks]
    half = 0.5 * 1.0 * math.cos(math.radians(30.0))  # ½γw·cos α: joints at 60°, their base at 30°
    assert len(blocks) == 17
    for i, block in enumerate(blocks):
        behind = min(heights[i], step + heights[i + 1]) if i + 1 < len(blocks) else heights[i]
        before = min(heights[i], heights[i - 1] - step) if i else 0.0  # at the toe the water leaves through the face
        _close(_of(block, "water_rear"), half * behind ** 2)
        _close(_of(block, "water_front"), half * before ** 2)
        _close(_of(block, "water_base"), half * dx * (behind + before))
        assert _of(block, "water_top") == 0.0


def test_every_block_is_in_equilibrium_with_the_forces_of_its_columns():
    """Along the base, S = W sin α + Pₙ − Pₙ₋₁ + V₁ − V₃; across it, N = W cos α + Qₙ − Qₙ₋₁ − V₂: V₁ drives and V₃ holds
    back, and N is the effective force."""

    found = _orientation(FULL)
    blocks = found["blocks"]
    s, c = math.sin(math.radians(30.0)), math.cos(math.radians(30.0))
    for i, block in enumerate(blocks):
        above = blocks[i + 1] if i + 1 < len(blocks) else None
        push = _of(above, "normal_force") - _of(block, "normal_force") if above else -_of(block, "normal_force")
        shear = _of(above, "joint_shear") - _of(block, "joint_shear") if above else -_of(block, "joint_shear")
        weight = _of(block, "weight")
        along = weight * s + push + _of(block, "water_rear") - _of(block, "water_front")
        across = weight * c + shear - _of(block, "water_base")
        # the toe slides at its limit: its need is the rest of the search of the factor of safety
        assert abs(_of(block, "base_shear") - along) <= 1e-6 * weight, (i + 1, _of(block, "base_shear"), along)
        assert abs(_of(block, "base_normal") - across) <= 1e-6 * weight, (i + 1, _of(block, "base_normal"), across)


# ------------------------------------------------------------ RF-2: dry, ponded, designed


def test_a_dry_slope_gives_zero_and_the_ponded_water_loads_the_top():
    for block in _orientation(Water())["blocks"]:
        assert [_of(block, key) for key in FACES] == [0.0] * 4
    # a pond 15 m under the crest: over the toe, under the last block
    pond = _orientation(Water(ponded=Ponded(True, -15.0, 9.81)), TUTORIAL_1, TUTORIAL_1_JOINTS)["blocks"]
    toe = pond[0]
    assert _of(toe, "water_top") > 0.0 and _of(toe, "water_front") > 0.0
    top = next(f for f in toe["water_forces"] if f["face"] == "top")
    _close(_of(toe, "water_top"), math.hypot(*top["force"]))
    assert _of(pond[-1], "water_top") == 0.0  # above the pond


def test_the_columns_take_the_factor_of_the_standard():
    """The forces shown are those of the equilibrium: with a factor of 1.5 on the water pressure, 1.5 times larger."""

    plain = _orientation(FULL)["blocks"]
    factors = list(NONE.factors)
    factors[Factor.WATER_PRESSURE] = 1.5
    standard = DesignStandard("water", tuple(factors))
    for one, designed in zip(plain, _orientation(FULL, standard=standard)["blocks"]):
        for key in FACES[:3]:
            _close(_of(designed, key), 1.5 * _of(one, key))


def test_a_row_without_water_forces_reads_as_dry():
    assert [_of({}, key) for key in FACES] == [0.0] * 4


# ------------------------------------------------------------ RF-2, RF-2b: the table, its export, the report, the window


def _wet_workspace():
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project.document import Document
    from ogr_suprablock.core.project.model import default_project

    project = default_project("metric_kpa")
    project = replace(project, sections={**project.sections, "slope": PROBLEM_11, "joints": PROBLEM_11_JOINTS,
                                         "water": FULL})
    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(project))
    call(workspace, "compute", project_id=pid)
    return workspace, pid


def _column(table, key):
    at = [c["key"] for c in table["columns"]].index(key)
    return table["columns"][at], [r["cells"][at] for r in table["rows"]]


def test_the_table_gives_them_in_each_unit_and_language_and_the_file_and_the_report_too():
    from _gui import folder

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.gui.report.translate import report_translator

    keys = [c.key for c in COLUMNS["toppling_blocks"]]
    assert keys[keys.index("base_tension") + 1:keys.index("bolt_force")] == list(FACES)
    workspace, pid = _wet_workspace()
    table = call(workspace, "toppling_blocks", project_id=pid)
    rear, metric = _column(table, "water_rear")
    assert rear["header"] == "Water Force on the Rear Face (kN/m)" and "drives it downslope" in rear["note"]
    assert "effective" in _column(table, "base_normal")[0]["note"]
    with folder() as where:
        call(workspace, "toppling_blocks_export", project_id=pid, path=str(where / "blocks.csv"))
        header = (where / "blocks.csv").read_text(encoding="utf-8-sig").splitlines()[0]
        assert "Water Force on the Base (kN/m)" in header and "Water Force on the Top (kN/m)" in header
    assert "Water Force on the Front Face" in call(workspace, "report_html", project_id=pid)["html"]
    spanish = call(workspace, "toppling_blocks", project_id=pid, translate=report_translator("es"))
    assert _column(spanish, "water_base")[0]["header"] == "Fuerza del agua en la base (kN/m)"
    assert _column(spanish, "base_normal")[0]["note"].startswith("La fuerza normal efectiva")
    call(workspace, "settings_set", project_id=pid, units="imperial_psf")
    pounds = _column(call(workspace, "toppling_blocks", project_id=pid), "water_rear")[1]
    for lb_ft, kn_m in zip(pounds, metric):  # 1 kN/m = 224.8089 lbf over 3.28084 ft
        assert abs(lb_ft - kn_m * 224.8089431 / 3.280839895) <= 1e-6 * max(1.0, abs(lb_ft)), (lb_ft, kn_m)


def test_the_window_shows_them_with_what_they_are_in_the_header():
    from _gui import program
    from PySide6.QtCore import Qt

    with program() as app:
        window = app.new_project()
        window.do_toppling_details()
        dialog = window.views.toppling_dialog
        model = dialog.model
        heads = {model.columns[i]["key"]: i for i in range(model.columnCount())}
        across = Qt.Orientation.Horizontal
        assert model.headerData(heads["water_base"], across).startswith("Water Force on the Base")
        assert "lifts it off its base" in model.headerData(heads["water_base"], across, Qt.ItemDataRole.ToolTipRole)
        assert "effective" in model.headerData(heads["base_normal"], across, Qt.ItemDataRole.ToolTipRole)
        dialog.close()
