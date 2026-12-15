# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 018, RF-5 to RF-11, RF-14, with the rules of R01-01: the block flexure toppling on its straight base, its
alternate types from the toe, the needs of its blocks and columns, the factor of safety and what the result gives.

The factor of safety is checked against a closed form (a toe that slides under a column that holds, with the cohesion
of their joint), and every block of the limit state against the equations of R01-01 written here apart from the code.
The external validation, against the program of reference and the finite elements, is ``test_flexure_reference``.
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


def test_the_toe_is_of_type_1_and_the_types_alternate_up_the_group():
    """R01-01, RF-1."""

    data = toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS, FLEXURE)
    for orientation in data["orientations"]:
        columns = [b["column"] for b in orientation["blocks"]]
        assert columns[0] == "block", orientation["joint"]
        assert all(a != b for a, b in zip(columns, columns[1:]))
        assert orientation["model"] == "block_flexure" and orientation["step"] == 0.0
        # a straight base: every block touches the next, one group
        assert {b["type"] for b in orientation["blocks"][1:]} <= {"group"} and orientation["blocks"][0]["type"] == "toe"
    assert data["model"] == "block_flexure"


# ------------------------------------------------------------ the factor of safety (RF-8 to RF-10; R01-01)


def _sliding_toe(joint_cohesion=50.0, loads=None):
    """Joint 60/000 every 2.5 m under a face 85/180 of 6 m and an upper face 45/000: a toe of type 1, 1.785 m high, on
    a base at 30° of c 10 kPa and φ 20°, under a column of strong rock that holds."""

    slope = Slope(face=SlopeFace(85.0, 180.0, 6.0, False, True, 1.0), upper_face=UpperFace(45.0, 0.0, True, 7.5),
                  base=Base(30.0), material=Material(25.0, 60.0, 2000.0, 1000.0))
    joints = toppling_joints(((60.0, 0.0),), 2.5, prop("j", joint_cohesion, 30.0), prop("b", 10.0, 20.0))
    options = FLEXURE if loads is None else replace(FLEXURE, loads=loads)
    return toppling_results(slope, joints, options)["orientations"][0]


def test_a_toe_that_slides_under_a_column_that_holds_takes_the_cohesion_of_their_joint():
    """R01-01, RF-4: the joint between the toe and the column above takes its cohesion c_j·M/F though the column does
    not push, so the toe slides when W sin α = (c_b·Δx + (W cos α + c_j·M/F) tan φ_b)/F: a quadratic in 1/F."""

    data = _sliding_toe()
    toe, top = data["blocks"]
    assert (toe["column"], top["column"]) == ("block", "flexural") and data["block_count"] == 2
    assert (toe["mode"], top["mode"]) == ("sliding", "stable") and top["normal_force"] == 0.0
    a, dx, y = math.radians(30.0), 2.5, toe["height"]
    w, contact, tan = 25.0 * dx * y, min(y, top["height"]), math.tan(math.radians(20.0))
    quadratic = 50.0 * contact * tan
    linear = 10.0 * dx + w * math.cos(a) * tan
    u = (-linear + math.sqrt(linear * linear + 4.0 * quadratic * w * math.sin(a))) / (2.0 * quadratic)
    _close(data["fs"], 1.0 / u)
    # the shear of that joint, as the result gives it
    _close(top["joint_shear"], 50.0 * contact / data["fs"])
    # without the cohesion the toe slides alone: tan φ_b·cot α + c_b·Δx/(W sin α)
    _close(_sliding_toe(0.0)["fs"], linear / (w * math.sin(a)))


#: two slopes of the verification manual of the program of reference, per metre: problem 1a (57/180, 93 m, joints
#: 60/000 every 10 m with c 100 kPa, φ 38° and σt 100 kPa, also the base; the rock with c 1000 kPa, φ 50° and σt 50 kPa)
#: and problem 2e (78/180, 85 m, joints 39/000 every 7.6 m with c 100 kPa, φ 50° and σt 100 kPa on a base of c 60 kPa,
#: φ 30° and σt 40 kPa; the rock with c 800 kPa, φ 43° and σt 52 kPa; γ 23 kN/m³; ratios 0.59, 0.59 and 0.9)
LIMIT_STATE_CASES = {
    "1a": dict(face=(57.0, 93.0), base=30.0, dip=60.0, spacing=10.0, unit_weight=27.0, joint=(100.0, 38.0, 100.0),
               bed=(100.0, 38.0, 100.0), rock=(1000.0, 50.0, 50.0), ratios=(0.75, 0.75, 0.9)),
    "2e": dict(face=(78.0, 85.0), base=51.0, dip=39.0, spacing=7.6, unit_weight=23.0, joint=(100.0, 50.0, 100.0),
               bed=(60.0, 30.0, 40.0), rock=(800.0, 43.0, 52.0), ratios=(0.59, 0.59, 0.9)),
}


def _limit_state(case: dict) -> dict:
    (dip, height), (c, phi, sigma) = case["face"], case["rock"]
    slope = Slope(face=SlopeFace(dip, 180.0, height, False, True, 1.0), upper_face=UpperFace(0.0, 180.0, True, 10.0),
                  base=Base(case["base"]), material=Material(case["unit_weight"], phi, c, sigma))
    joints = toppling_joints(((case["dip"], 0.0),), case["spacing"], prop("j", *case["joint"]), prop("b", *case["bed"]))
    sliding, shearing, flexural = case["ratios"]
    options = replace(FLEXURE, sliding_point=sliding, shearing_point=shearing, flexural_point=flexural)
    return toppling_results(slope, joints, options)["orientations"][0]


def test_every_block_of_the_limit_state_follows_the_equations_of_r01_01():
    """R01-01, RF-2 to RF-4 and RF-6, written here apart from the code: the block above pushes at Mₙ = min(λ·yₙ₊₁, yₙ)
    and their joint takes Qₙ = (c·M + Pₙ tan φ)/F though it does not push; the block below pushes at the top of their
    contact L. A block of type 1 needs [½W(y sin α − Δx cos α) + PₙMₙ − QₙΔx − σt·Δx²/3]/L not to topple (σt not
    divided by F) and, not to slide, W sin α + Pₙ − (c·Δx + (W cos α + Qₙ) tan φ)/F if that is not positive, or the
    root with the shear of the joint below. A column needs P with P·L + Q(P)·Δx/2 = ½Wy sin α + PₙMₙ − QₙΔx/2 −
    ⅔Δx²(σt_r/F + N/Δx), N = W cos α + max(0, Qₙ − Q(P)), not to bend, and not to shear through the rock the same as
    sliding with c_r·Δx + max(0, N′)·tan φ_r."""

    checked = set()
    for name, case in LIMIT_STATE_CASES.items():
        data = _limit_state(case)
        f, dx = data["fs"], data["spacing"]
        a = math.radians(data["angles"]["base"])
        s, c = math.sin(a), math.cos(a)
        cj, tj = case["joint"][0], math.tan(math.radians(case["joint"][1]))
        cb, tb, sb = case["bed"][0], math.tan(math.radians(case["bed"][1])), case["bed"][2]
        cr, tr, sr = case["rock"][0], math.tan(math.radians(case["rock"][1])), case["rock"][2]
        sliding, shearing, flexural = case["ratios"]
        ratios = {"toppling": 1.0, "sliding": sliding, "shearing": shearing, "flexural": flexural}
        blocks = data["blocks"]
        for i, b in enumerate(blocks):
            y, w = b["height"], b["weight"]
            up = blocks[i + 1] if i + 1 < len(blocks) else None
            pn = up["normal_force"] if up else 0.0
            qn = (cj * min(y, up["height"]) + pn * tj) / f if up else 0.0
            mn = min(ratios[up["mode"]] * up["height"], y) if pn > 0.0 else 0.0
            if up:
                if pn > 0.0:
                    _close(b["thrust_height"], mn)
                _close(up["joint_shear"], qn)
            low = min(y, blocks[i - 1]["height"]) if i > 0 else 0.0
            lever = low if i > 0 else y

            def below(p):
                return (cj * low + p * tj) / f if i > 0 else 0.0

            if b["column"] == "block":
                _close(b["toppling_force"], (0.5 * w * (y * s - dx * c) + pn * mn - qn * dx - sb * dx * dx / 3.0) / lever)
                alone = w * s + pn - (cb * dx + (w * c + qn) * tb) / f
                slide = b["sliding_force"]
                if alone <= 0.0 or i == 0:
                    _close(slide, alone)
                else:
                    _close(w * s + pn - slide - (cb * dx + (w * c + qn - below(slide)) * tb) / f, 0.0, 1e-9 * w)
                    checked.add("sliding with the joint below")
                checked.add("block")
            else:
                p = b["flexural_force"]
                normal = w * c + max(0.0, qn - below(p))
                moment = 0.5 * w * y * s + pn * mn - qn * dx / 2.0 - 2.0 / 3.0 * dx * dx * (sr / f + normal / dx)
                _close(p * lever + below(p) * dx / 2.0, moment, 1e-9 * w * y)
                cut = b["shearing_force"]
                alone = w * s + pn - (cr * dx + max(0.0, w * c + qn) * tr) / f
                if alone <= 0.0:
                    _close(cut, alone)
                else:
                    rest = w * s + pn - cut - (cr * dx + max(0.0, w * c + qn - below(cut)) * tr) / f
                    _close(rest, 0.0, 1e-9 * w)
                    checked.add("shearing with the joint below")
                checked.add("column")
        # the toe at its limit
        toe = blocks[0]
        assert abs(max(toe["toppling_force"], toe["sliding_force"])) <= 1e-6 * toe["weight"], name
    assert checked == {"block", "column", "sliding with the joint below", "shearing with the joint below"}, checked


def test_the_block_toppling_gives_no_columns_and_nil_volumes_of_flexure_and_shear():
    data = toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS)
    for orientation in data["orientations"]:
        assert orientation["model"] == "block"
        assert orientation["volumes"]["flexural"] == 0.0 and orientation["volumes"]["shearing"] == 0.0
        assert all(b["column"] is None and b["flexural_force"] is None and b["shearing_force"] is None
                   for b in orientation["blocks"])
    assert data["model"] == "block"


def test_a_column_that_passes_a_force_pushes_at_its_ratio_and_the_failing_volume_counts_it():
    """RF-9, RF-11, R01-01 RF-2: at the limit state of tutorial 1, the columns that bend push the block below at 0.9 of
    their own height, up to the top of that block, and the volume that fails is the sum of the four modes."""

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
        _close(below["thrust_height"], min(0.9 * above["height"], below["height"]))
    assert any(0.9 * above["height"] < below["height"] for below, above in pushed)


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
    factor of safety of a case: problem 1a, whose columns bend, and tutorial 1, whose columns bend and, with weak
    rock, shear through it and push blocks that topple."""

    def fs(slope, joints, **options):
        return toppling_results(slope, joints, replace(FLEXURE, **options))["min_fs"]

    bending = LIMIT_STATE_CASES["1a"]
    base = _limit_state(bending)["fs"]
    c, phi, sigma = bending["rock"]
    assert abs(_limit_state(dict(bending, rock=(c, phi, 80.0)))["fs"] - base) > 1e-3  # the tensile strength
    # the model, on tutorial 1
    assert abs(toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS)["min_fs"] - fs(TUTORIAL_1, TUTORIAL_1_JOINTS)) > 1e-3
    # its columns bend and pass their force at the flexural ratio
    base = fs(TUTORIAL_1, TUTORIAL_1_JOINTS)
    assert abs(fs(TUTORIAL_1, TUTORIAL_1_JOINTS, flexural_point=0.6) - base) > 1e-3
    # with weak rock the columns shear and pass their force at the shearing ratio
    weak = replace(TUTORIAL_1, material=Material(26.0, 20.0, 5.0, 5000.0))
    assert any(b["mode"] == "shearing" and b["normal_force"] > 0.0 and b["index"] > 1
               for o in toppling_results(weak, TUTORIAL_1_JOINTS, FLEXURE)["orientations"] for b in o["blocks"])
    base = fs(weak, TUTORIAL_1_JOINTS)
    assert abs(fs(weak, TUTORIAL_1_JOINTS, shearing_point=0.5) - base) > 1e-3
    for field, value in (("rock_cohesion", 8.0), ("rock_friction_angle", 25.0)):
        changed = replace(weak, material=replace(weak.material, **{field: value}))
        assert abs(fs(changed, TUTORIAL_1_JOINTS) - base) > 1e-3, field
    # with loads the ratios are those of the loads
    loads = Loads(application=Application(0.75, 0.75, 0.6))
    _close(fs(TUTORIAL_1, TUTORIAL_1_JOINTS, loads=loads), fs(TUTORIAL_1, TUTORIAL_1_JOINTS, flexural_point=0.6))


def test_external_forces_act_on_the_blocks_of_the_flexure():
    """A horizontal seismic coefficient k on the toe that slides under a column that holds adds kW at its centre of
    gravity: along its base kW cos α and across it −kW sin α, so W(sin α + k cos α) = (c_b·Δx + (W(cos α − k sin α) +
    c_j·M/F) tan φ_b)/F. (The columns of the verification problems with loads, bolts and seismic are
    ``test_flexure_reference``.)"""

    k = 0.05
    data = _sliding_toe(loads=Loads(seismic=Seismic(horizontal=k)))
    toe, top = data["blocks"]
    assert (toe["mode"], top["mode"]) == ("sliding", "stable")
    a, dx, y = math.radians(30.0), 2.5, toe["height"]
    w, contact, tan = 25.0 * dx * y, min(y, top["height"]), math.tan(math.radians(20.0))
    s, c = math.sin(a), math.cos(a)
    quadratic = 50.0 * contact * tan
    linear = 10.0 * dx + w * (c - k * s) * tan
    u = (-linear + math.sqrt(linear * linear + 4.0 * quadratic * w * (s + k * c))) / (2.0 * quadratic)
    _close(data["fs"], 1.0 / u)
