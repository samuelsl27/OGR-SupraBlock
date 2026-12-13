# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 018, RF-5 to RF-11, RF-14: the block flexure toppling on its straight base, its alternate types, the needs of
its columns, the factor of safety and what the result gives.

The factor of safety is checked against closed forms (decision 1 of the spec): a flexural toe under a stable block
fails when the tension of its base, σ = 6M/Δx² − N/Δx (beam theory), reaches σt/F, and a shearing one when the
strength of the rock on its base, (c·Δx + N tan φ)/F, equals the force along it.
"""

from __future__ import annotations

import math
from dataclasses import replace

from test_toppling_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS, prop, toppling_joints

from ogr_suprablock.core.loads.model import Application, Loads, Seismic
from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results

FLEXURE = TopplingOptions(model="block_flexure")


def _close(value, expected, relative=1e-9):
    assert abs(value - expected) <= relative * max(abs(expected), 1.0), (value, expected)


def _two_blocks(rock=(60.0, 200.0, 40.0), unit_weight=25.0):
    """Joint 70/000 every 4 m under a face 85/180 of 8 m and an upper face 45/000 (into the slope): two blocks on a
    straight base at 20°, a flexural toe 4.289 m high under a block of type 1 that does not topple (1.689·tan 20° <
    4) nor slide (its base, c 300 kPa and φ 60°). ``rock``: tensile strength, cohesion (kPa), friction (°)."""

    tension, cohesion, friction = rock
    slope = Slope(face=SlopeFace(85.0, 180.0, 8.0, False, True, 1.0), upper_face=UpperFace(45.0, 0.0, True, 7.5),
                  base=Base(20.0), material=Material(unit_weight, friction, cohesion, tension))
    return slope, toppling_joints(((70.0, 0.0),), 4.0, prop("j", 0.0, 30.0), prop("b", 300.0, 60.0))


# ------------------------------------------------------------ the base and the types (RF-5, RF-6)


def test_the_flexure_works_on_a_straight_base_and_warns_when_it_differs():
    slope, joints = _two_blocks()
    on_it = toppling_results(slope, joints, FLEXURE)["orientations"][0]
    assert on_it["step"] == 0.0 and on_it["angles"]["overall_base"] == 20.0 and on_it["warnings"] == []
    other = replace(slope, base=Base(36.0))
    found = toppling_results(other, joints, FLEXURE)["orientations"][0]
    assert found["step"] == 0.0 and found["angles"]["overall_base"] == 20.0 and found["fs"] == on_it["fs"]
    assert found["warnings"] == [{"code": "toppling.flexure_base", "fields": {"joint": "1", "base": "20", "given": "36"},
                                  "message": "Joint 1: the block flexure toppling takes a straight base perpendicular "
                                             "to the joint (20°), not the overall base inclination of the slope "
                                             "(36°)"}]
    # the block toppling on the same slope steps its base with the overall inclination, and does not warn
    block = toppling_results(other, joints)["orientations"][0]
    assert block["step"] > 0.0 and block["angles"]["overall_base"] == 36.0 and block["warnings"] == []
    # the conditions of spec 006 with that base: a face not steeper than 90° − dip makes no blocks
    steep = toppling_joints(((4.0, 0.0),), 4.0, prop("j"))
    skipped = toppling_results(slope, steep, FLEXURE)["skipped"][0]["reason"]
    assert skipped["code"] == "toppling.face_not_above_base" and skipped["fields"]["base"] == "86"


def test_the_top_block_is_of_type_1_and_the_types_alternate_to_the_toe():
    data = toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS, FLEXURE)
    for orientation in data["orientations"]:
        columns = [b["column"] for b in orientation["blocks"]]
        assert columns[-1] == "block", orientation["joint"]
        assert all(a != b for a, b in zip(columns, columns[1:]))
        assert orientation["model"] == "block_flexure" and orientation["step"] == 0.0
        # a straight base: every block touches the next, one group
        assert {b["type"] for b in orientation["blocks"][1:]} <= {"group"} and orientation["blocks"][0]["type"] == "toe"
    assert data["model"] == "block_flexure"


# ------------------------------------------------------------ the factor of safety (RF-8, RF-10)


def test_a_flexural_toe_under_a_stable_block_fails_as_a_cantilever():
    slope, joints = _two_blocks()
    data = toppling_results(slope, joints, FLEXURE)["orientations"][0]
    toe, top = data["blocks"]
    assert (toe["column"], top["column"]) == ("flexural", "block") and data["block_count"] == 2
    a, dx, y = math.radians(20.0), 4.0, toe["height"]
    w = 25.0 * dx * y
    expected = 60.0 * dx * dx / 6.0 / (0.5 * w * y * math.sin(a) - w * dx * math.cos(a) / 6.0)
    _close(data["fs"], expected)
    assert (toe["mode"], top["mode"]) == ("flexural", "stable")
    assert data["volumes"]["flexural"] == toe["area"] and data["volumes"]["failing"] == toe["area"]
    # at its limit the toe needs no force, neither to bend nor (much less) to shear
    assert abs(toe["flexural_force"]) <= 1e-6 * w and toe["shearing_force"] < 0.0
    assert toe["toppling_force"] is None and top["flexural_force"] is None and top["toppling_force"] < 0.0
    # RF-10: with a design standard the rock takes the factors of Mohr-Coulomb: EC7 DA1 C2 divides σt by γc′ = 1.25
    from ogr_coreblock.design import STANDARDS

    designed = toppling_results(slope, joints, replace(FLEXURE, standard=STANDARDS["eurocode_7_da1_c2"]))
    _close(designed["min_fs"], expected / 1.25)


def test_a_shearing_toe_under_a_stable_block_fails_by_the_shear_of_the_rock():
    slope, joints = _two_blocks(rock=(400.0, 10.0, 20.0))
    data = toppling_results(slope, joints, FLEXURE)["orientations"][0]
    toe = data["blocks"][0]
    a, dx, y = math.radians(20.0), 4.0, toe["height"]
    w = 25.0 * dx * y
    expected = (10.0 * dx + w * math.cos(a) * math.tan(math.radians(20.0))) / (w * math.sin(a))
    _close(data["fs"], expected)
    assert toe["mode"] == "shearing" and data["volumes"]["shearing"] == toe["area"]
    _close(toe["base_shear"], (10.0 * dx + w * math.cos(a) * math.tan(math.radians(20.0))) / expected)


def test_the_block_toppling_gives_no_columns_and_nil_volumes_of_flexure_and_shear():
    data = toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS)
    for orientation in data["orientations"]:
        assert orientation["model"] == "block"
        assert orientation["volumes"]["flexural"] == 0.0 and orientation["volumes"]["shearing"] == 0.0
        assert all(b["column"] is None and b["flexural_force"] is None and b["shearing_force"] is None
                   for b in orientation["blocks"])
    assert data["model"] == "block"


def test_a_column_that_passes_a_force_pushes_at_its_ratio_and_the_failing_volume_counts_it():
    """RF-9, RF-11: at the limit state of tutorial 1, the columns that bend pass their force at 0.9 of the contact and
    the volume that fails is the sum of the four modes."""

    data = toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS, FLEXURE)
    orientation = next(o for o in data["orientations"] if o["joint"] == 2)
    volumes = orientation["volumes"]
    _close(volumes["failing"], volumes["toppling"] + volumes["sliding"] + volumes["flexural"] + volumes["shearing"])
    _close(volumes["failing"] + volumes["stable"], volumes["total"])
    blocks = orientation["blocks"]
    pushed = [(below, above) for below, above in zip(blocks, blocks[1:]) if above["mode"] == "flexural"
              and above["normal_force"] > 0.0]
    assert pushed
    for below, above in pushed:
        contact = min(below["height"], above["height"])
        _close(below["thrust_height"], 0.9 * contact)


def test_the_result_of_the_api_is_that_of_the_core_with_the_flexure():
    """RF-14."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.toppling.analysis import options_of

    workspace = Workspace()
    pid = call(workspace, "project_new")["project_id"]
    call(workspace, "settings_set", project_id=pid, toppling_model="block_flexure", compute=False)
    project = workspace.get(pid).project
    data = call(workspace, "compute", project_id=pid)["results"]["toppling"]["data"]
    assert data == toppling_results(project.section("slope"), project.section("joints"),
                                    replace(options_of(project.section("settings")), loads=project.section("loads"),
                                            water=project.section("water"), support=project.section("support"))) \
        | {"optimization": data["optimization"]}
    assert data["model"] == "block_flexure"


# ------------------------------------------------------------ rule 7 and the external forces (RF-8, RF-9)


def test_every_new_datum_moves_the_factor_of_safety():
    """Rule 7: the model, the three data of the rock and the ratios of shearing and flexural blocks each change the
    factor of safety of a case."""

    def fs(slope, joints, **options):
        return toppling_results(slope, joints, replace(FLEXURE, **options))["min_fs"]

    flexural = _two_blocks()
    sheared = _two_blocks(rock=(400.0, 10.0, 20.0))
    assert abs(toppling_results(*flexural)["min_fs"] - fs(*flexural)) > 1e-3
    for case, field, value in ((flexural, "rock_tensile_strength", 50.0), (sheared, "rock_cohesion", 20.0),
                               (sheared, "rock_friction_angle", 25.0)):
        slope, joints = case
        changed = replace(slope, material=replace(slope.material, **{field: value}))
        assert abs(fs(slope, joints) - fs(changed, joints)) > 1e-3, field
    # tutorial 1, joint 2: its columns bend and pass their force at the flexural ratio
    base = fs(TUTORIAL_1, TUTORIAL_1_JOINTS)
    assert abs(fs(TUTORIAL_1, TUTORIAL_1_JOINTS, flexural_point=0.6) - base) > 1e-3
    # with weak rock the columns shear and pass their force at the shearing ratio
    weak = replace(TUTORIAL_1, material=Material(26.0, 20.0, 5.0, 5000.0))
    assert any(b["mode"] == "shearing" and b["normal_force"] > 0.0 and b["index"] > 1
               for o in toppling_results(weak, TUTORIAL_1_JOINTS, FLEXURE)["orientations"] for b in o["blocks"])
    assert abs(fs(weak, TUTORIAL_1_JOINTS, shearing_point=0.5) - fs(weak, TUTORIAL_1_JOINTS)) > 1e-3
    # with loads the ratios are those of the loads
    loads = Loads(application=Application(0.75, 0.75, 0.6))
    _close(fs(TUTORIAL_1, TUTORIAL_1_JOINTS, loads=loads), fs(TUTORIAL_1, TUTORIAL_1_JOINTS, flexural_point=0.6))


def test_external_forces_act_on_the_flexural_columns():
    """A horizontal seismic coefficient k on the flexural toe adds kW at its centre of gravity: along its base kW cos α,
    against it −kW sin α and, about the middle of its base, the moment kW cos α · y/2."""

    slope, joints = _two_blocks()
    k = 0.05
    loads = Loads(seismic=Seismic(horizontal=k))
    data = toppling_results(slope, joints, replace(FLEXURE, loads=loads))["orientations"][0]
    toe = data["blocks"][0]
    a, dx, y = math.radians(20.0), 4.0, toe["height"]
    w = 25.0 * dx * y
    s, c = math.sin(a), math.cos(a)
    expected = 60.0 * dx * dx / 6.0 / (0.5 * w * y * s + 0.5 * k * w * y * c - dx * (w * c - k * w * s) / 6.0)
    _close(data["fs"], expected)
