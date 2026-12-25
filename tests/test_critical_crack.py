# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-35: the distance of the tension crack that gives the lowest factor of safety of a planar block, and the
minimum of each curve of a sensitivity analysis.

Validated against external references (rule 1): tutorial 2 of the planar program of reference (19.74 m and FS
1.56838, done by hand in both programs), the closed form of Hoek and Bray (1981, ch. 7; Wyllie and Mah 2004, §6.3) for
the critical vertical crack of a dry slope with a horizontal upper face, and FS = tan φ / tan ψp without cohesion. Not
to be changed to make a change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import math
from dataclasses import replace

from test_crack_outside import _TUTORIAL_2, _tutorial_2_joints, _with_crack

from ogr_suprablock.api.catalog import KINDS
from ogr_suprablock.api.ops import OPERATIONS, call
from ogr_suprablock.api.ops.slope import GEOMETRY_STEP
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.planar.critical_crack import critical_crack
from ogr_suprablock.core.project.compute import CalculationCancelled
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.modes.model import ModeFilter
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.scale.model import Limit
from ogr_suprablock.core.sensitivity.sweep import OK, Row, block_row, evaluate, lowest, sweep
from ogr_suprablock.core.sensitivity.variables import Block, apply
from ogr_suprablock.core.water.model import CUSTOM_PRESSURE, CrackWater, Groundwater, Water

#: the planar block of the tutorial 2: joint 3 of the default project at 35/180
PLANE = Block("planar", joint=3)


def _project(cohesion=100.0, distance=19.7, slope=None, water=None):
    slope = _with_crack(_TUTORIAL_2, 90.0, 180.0, distance) if slope is None else slope
    project = default_project("metric_kpa").with_section("slope", slope).with_section(
        "joints", _tutorial_2_joints(cohesion))
    return project if water is None else project.with_section("water", water)


# ------------------------------------------------------------ T1: the minimum of each curve (RF-3)


def test_the_curve_of_the_tutorial_2_has_its_minimum_at_20_m():
    """The figure of tutorial 2: the crack from 0 to 47 m, the minimum «around 20 m»; in 47 intervals the lowest point
    is at 20 m (FS 1.56839, 19.74 m being the minimum between points)."""

    [curve] = sweep(_project(), PLANE, [Row("slope.tension_crack.distance", 0.0, 47.0)], 47)["curves"]
    assert curve["minimum"]["value"] == 20.0
    assert abs(curve["minimum"]["fs"] - 1.56838) < 2e-5
    assert curve["minimum"]["fs"] == min(curve["fs"])


def test_a_flat_curve_or_one_of_a_single_point_has_no_minimum():
    """Without cohesion the factor of safety of the dry block is tan φ / tan ψp whatever the crack (Hoek and Bray 1981,
    ch. 7): no point is the lowest."""

    [curve] = sweep(_project(cohesion=0.0), PLANE, [Row("slope.tension_crack.distance", 0.0, 47.0)], 10)["curves"]
    assert all(abs(fs - math.tan(math.radians(35.0)) / math.tan(math.radians(35.0))) < 1e-12 for fs in curve["fs"])
    assert curve["minimum"] is None
    assert lowest([0.0, 1.0], [1.5, None], [OK, "none"]) is None
    assert lowest([0.0, 1.0, 2.0], [1.5, 1.2, 1.2], [OK, OK, OK]) == {"value": 1.0, "fs": 1.2}  # the first
    assert lowest([0.0, 1.0, 2.0], [1.5, 0.9, 1.2], [OK, "stable", OK]) == {"value": 2.0, "fs": 1.2}


def test_a_point_is_evaluated_from_the_row_of_its_block():
    project = _project()
    row = block_row(project, PLANE, None)
    assert row["joint"] == 3 and abs(row["fs"] - 1.56838) < 5e-6
    assert evaluate(project, PLANE, None) == (row["fs"], OK)
    assert block_row(apply(project, "joint.3.dip", 60.0), PLANE, None) is None  # steeper than the face: no block


# ------------------------------------------------------------ T2: the search (RF-1, RF-4)


def test_the_critical_crack_of_the_tutorial_2():
    """Tutorial 2 of the planar program of reference (its record RP-T02-4): the minimum at 19.74 m with FS 1.56838."""

    found = critical_crack(_project(distance=5.0), PLANE)
    assert found["flat"] is False and found["reason"] is None
    assert abs(found["distance"] - 19.74) < 0.01, found["distance"]
    assert abs(found["fs"] - 1.56838) < 1e-5, found["fs"]
    assert found["range"][0] == 0.0 and abs(found["range"][1] - 47.2386) < 1e-4  # the plane meets the upper face there
    # the factor of safety given is the one of the model with the crack there, and no point nearby is lower
    assert evaluate(apply(_project(), "slope.tension_crack.distance", found["distance"]), PLANE, None)[0] == found["fs"]
    for step in (-0.01, 0.01):
        nearby = evaluate(apply(_project(), "slope.tension_crack.distance", found["distance"] + step), PLANE, None)[0]
        assert nearby >= found["fs"]


def test_the_critical_crack_of_hoek_and_bray():
    """Hoek and Bray (1981, ch. 7; Wyllie and Mah 2004, eq. 6.11): a vertical crack in a dry slope with a horizontal
    upper face gives the lowest factor of safety at b/H = √(cot ψf · cot ψp) − cot ψf behind the crest, whatever c > 0
    (it maximises W/A). Three slopes of 60 m."""

    for face, plane in ((50.0, 35.0), (60.0, 30.0), (70.0, 45.0)):
        slope = _with_crack(replace(_TUTORIAL_2, face=replace(_TUTORIAL_2.face, dip=face),
                                    upper_face=replace(_TUTORIAL_2.upper_face, dip=0.0)), 90.0, 180.0, 1.0)
        project = apply(_project(slope=slope), "joint.3.dip", plane)
        cot_face, cot_plane = (1.0 / math.tan(math.radians(a)) for a in (face, plane))
        expected = 60.0 * (math.sqrt(cot_face * cot_plane) - cot_face)
        found = critical_crack(project, PLANE)
        assert abs(found["distance"] - expected) < 1e-4, (face, plane, found["distance"], expected)


def test_without_cohesion_the_distance_does_not_matter():
    """FS = tan φ / tan ψp for the dry block without cohesion (Hoek and Bray 1981, ch. 7): said, with no distance."""

    found = critical_crack(_project(cohesion=0.0), PLANE)
    assert found["flat"] is True and found["distance"] is None
    assert abs(found["fs"] - 1.0) < 1e-12
    assert found["reason"]["code"] == "crack.critical_flat"


def test_the_water_of_the_crack_moves_the_critical_crack():
    """With 20 kPa of water on the crack (custom pressure, spec 007) no point of a sweep of 200 intervals is lower than
    the one found, and the distance is not that of the dry slope (rule 7)."""

    water = Water(groundwater=Groundwater(CUSTOM_PRESSURE), tension_crack=CrackWater(True, 20.0))
    project = _project(water=water)
    found = critical_crack(project, PLANE)
    dry = critical_crack(_project(), PLANE)
    assert abs(found["distance"] - dry["distance"]) > 0.5 and found["fs"] < dry["fs"]
    [curve] = sweep(project, PLANE, [Row("slope.tension_crack.distance", 0.0, found["range"][1])], 200)["curves"]
    assert all(fs >= found["fs"] - 1e-12 for fs, state in zip(curve["fs"], curve["states"]) if state == OK)


def test_with_a_bench_width_the_search_goes_on_to_where_the_plane_meets_the_upper_face():
    """Review R02-29, RF-6: a crack farther than the bench width cuts the block too. With 30 m the critical crack is
    that of the tutorial 2, which fits; with 15 m, less than its 19.74 m, no point of a sweep of the range is lower."""

    for width, expected in ((30.0, 19.74), (15.0, 15.0)):
        slope = _with_crack(replace(_TUTORIAL_2, upper_face=replace(_TUTORIAL_2.upper_face, use_default_bench_width=False,
                                                                    bench_width=width)), 90.0, 180.0, 5.0)
        project = _project(slope=slope)
        found = critical_crack(project, PLANE)
        assert abs(found["range"][1] - 47.2386) < 1e-4 and abs(found["distance"] - expected) < 0.01
        [curve] = sweep(project, PLANE, [Row("slope.tension_crack.distance", 0.0, found["range"][1])], 100)["curves"]
        assert all(fs >= found["fs"] - 1e-6 for fs, state in zip(curve["fs"], curve["states"]) if state == OK)


def _scaled(project, **limits):
    scale = project.section("scale")
    return project.with_section("scale", replace(scale, planar=scale.planar.with_limits(
        {key: Limit(True, value) for key, value in limits.items()})))


def test_with_the_volume_limited_the_critical_crack_is_that_of_the_closed_form():
    """Review R02-29, RF-6: the scaling of the user comes after the crack and does not shorten the range. A dry block
    scaled to the volume V about the crest has A ∝ s² and W ∝ s³, so FS = tan φ / tan ψp + cA / (W sin ψp) (Hoek and
    Bray 1981, ch. 7) is lowest where A / W^(2/3) of the block not scaled is: with a vertical crack and a horizontal
    upper face, b = H (√(1 + 3 tan ψp cot ψf) − 1) / tan ψp − H cot ψf, whatever V."""

    face, plane, height = 50.0, 35.0, 60.0
    slope = _with_crack(replace(_TUTORIAL_2, face=replace(_TUTORIAL_2.face, dip=face),
                                upper_face=replace(_TUTORIAL_2.upper_face, dip=0.0)), 90.0, 180.0, 1.0)
    cot_face, tan_plane = 1.0 / math.tan(math.radians(face)), math.tan(math.radians(plane))
    expected = height * ((math.sqrt(1.0 + 3.0 * tan_plane * cot_face) - 1.0) / tan_plane - cot_face)
    whole = critical_crack(_project(slope=slope), PLANE)["range"]
    for volume in (1000.0, 30.0, 5.0):
        found = critical_crack(_scaled(_project(slope=slope), volume=volume), PLANE)
        assert found["range"] == whole
        assert abs(found["distance"] - expected) < 1e-3, (volume, found["distance"], expected)


def test_the_mode_filter_says_what_values_count_and_not_the_range():
    """RF-6: with the mode of the block excluded, the range is that of the block and no value counts."""

    filtered = _project().with_section("mode_filter", ModeFilter(applied=True, joint_1=False))
    found = critical_crack(filtered, PLANE)
    assert found["range"] == critical_crack(_project(), PLANE)["range"]
    assert found["distance"] is None and found["reason"]["code"] == "crack.critical_none"


def test_no_position_of_the_crack_forms_the_block():
    """A crack dipping 20° towards the face, flatter than the plane, cuts the slope face of every block (review R01-34):
    there is no position to search."""

    found = critical_crack(_project(slope=_with_crack(_TUTORIAL_2, 20.0, 180.0, 10.0)), PLANE)
    assert found["distance"] is None and found["fs"] is None
    assert found["reason"]["code"] == "crack.critical_none"


def test_a_slope_without_crack_has_no_critical_crack():
    try:
        critical_crack(_project(slope=_TUTORIAL_2), PLANE)
    except ProjectError as error:
        assert error.said.code == "crack.critical_no_crack"
    else:
        raise AssertionError("a slope without crack was searched")


def test_the_search_can_be_cancelled_and_says_its_progress():
    seen = []
    critical_crack(_project(), PLANE, progress=lambda done, total: seen.append((done, total)))
    assert seen and seen[-1][0] == seen[-1][1] and all(a[0] <= b[0] for a, b in zip(seen, seen[1:]))
    try:
        critical_crack(_project(), PLANE, cancelled=lambda: True)
    except CalculationCancelled:
        pass
    else:
        raise AssertionError("not cancelled")


# ------------------------------------------------------------ T3: the operation of the API (RF-1, RF-2)


def _workspace(project=None):
    workspace = Workspace(auto_compute=False)
    project_id = workspace.add(Document(_project(distance=5.0) if project is None else project))
    call(workspace, "compute", project_id=project_id)
    return workspace, project_id


def _plane_id(workspace, project_id):
    data = workspace.get(project_id).results["planar"].data
    return next(b["id"] for b in data["blocks"] if b["joint"] == 3)


def _said(workspace, project_id, **arguments):
    try:
        call(workspace, "critical_crack", project_id=project_id, **arguments)
    except ProjectError as error:
        return error.said
    raise AssertionError("critical_crack should have been refused")


def test_the_operation_gives_the_critical_crack_and_changes_nothing():
    workspace, project_id = _workspace()
    before = workspace.get(project_id).project
    found = call(workspace, "critical_crack", project_id=project_id, block_id=_plane_id(workspace, project_id))
    assert found["analysis"] == "planar" and found["joint"] == 3 and found["applied"] is False
    assert abs(found["distance"] - 19.74) < 0.01 and abs(found["fs"] - 1.56838) < 1e-5
    assert found["units"] == "metric_kpa" and found["range"][0] == 0.0
    document = workspace.get(project_id)
    assert document.project is before and not document.modified
    assert {"critical_crack"} <= set(OPERATIONS) and KINDS["critical_crack"] == "edit"


def test_the_distance_found_goes_into_the_model_as_one_step_that_undo_takes_away():
    """RF-2: with ``set_distance`` the crack is at the distance found, the factor of safety computed then is the one of
    the search, and «Undo» brings the crack back to 5 m."""

    workspace, project_id = _workspace()
    block_id = _plane_id(workspace, project_id)
    found = call(workspace, "critical_crack", project_id=project_id, block_id=block_id, set_distance=True,
                 compute=True)
    assert found["applied"] is True and found["undo"] == GEOMETRY_STEP
    document = workspace.get(project_id)
    assert document.project.section("slope").tension_crack.distance == found["distance"]
    row = next(b for b in document.results["planar"].data["blocks"] if b["joint"] == 3)
    assert row["fs"] == found["fs"]
    call(workspace, "undo", project_id=project_id)
    assert workspace.get(project_id).project.section("slope").tension_crack.distance == 5.0


def test_a_distance_that_does_not_matter_is_not_put_in_the_model():
    workspace, project_id = _workspace(_project(cohesion=0.0, distance=5.0))
    found = call(workspace, "critical_crack", project_id=project_id, block_id=_plane_id(workspace, project_id),
                 set_distance=True)
    assert found["flat"] is True and found["distance"] is None and found["applied"] is False
    assert workspace.get(project_id).project.section("slope").tension_crack.distance == 5.0


def test_the_operation_says_why_it_cannot_search():
    workspace, project_id = _workspace(_project(slope=_TUTORIAL_2))
    assert _said(workspace, project_id).code == "crack.critical_no_crack"
    workspace, project_id = _workspace()
    assert _said(workspace, project_id, block_id=999).code == "views.no_block"
    call(workspace, "settings_set", project_id=project_id, probabilistic=True, compute=False)
    assert _said(workspace, project_id).code == "probabilistic.only_deterministic"
    workspace, project_id = _workspace()
    call(workspace, "slope_geometry_set", project_id=project_id, tension_crack={"distance": 6.0}, compute=False)
    assert _said(workspace, project_id).code == "views.no_result"  # the planar result is out of date
