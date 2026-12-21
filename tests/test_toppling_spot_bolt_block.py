# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-01: in the toppling, a spot bolt acts on the first block it enters from its head; since R02-03, so does a row of
a pattern (before, the block under its head, R01-02).

The numbers are external (rule 1): the batch results of the program of reference (15 digits), whose name is not
written (rule 9), for the spot bolt of its tutorial 4 of slopes (its step 6: 7097.7 kN, 225/15, 20 m; 0.740 published)
moved down the face from the crest in 16 places. What is left between the two programs is one translation of the line of
action, 2.4 mm along the face, the same in the 16 cases (with it they agree to 1e-7): it comes from where the models of
the review put the head of the bolt, 1 cm along the bolt from the face, not from the block. The geometry is checked
with the blocks of the result (rectangles in the frame of their base, Goodman and Bray 1976).
"""

from __future__ import annotations

import math

import numpy as np

from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.support.model import TREND_PLUNGE, BoltPattern, SpotBolt, Support
from ogr_suprablock.core.support.toppling import _entry
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.messages import say
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results
from ogr_suprablock.core.toppling.geometry import toppling_section
from ogr_suprablock.core.toppling.warnings import toppling_warnings
from ogr_suprablock.core.views.section2d import toppling_section as section_2d
from ogr_suprablock.i18n.es_messages import ES

from test_support_forces import simple
from test_toppling_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

#: the spot bolt of step 6 of tutorial 4: a simple force of 7097.7 kN, 20 m long, 225/15, its position along the crest
FORCE, LENGTH, ALONG = 7097.7, 20.0, 2.9624401600569854
#: the batch results of the program of reference with it d m down the face from the crest (the toppling of joint 2)
DOWN_THE_FACE = ((0.5, 0.746366547517496), (1.5, 0.742111053466307), (2.0, 0.740189010809191),
                 (3.0, 0.749040802592949), (4.5, 0.741437631220719), (5.0, 0.739265266034986),
                 (6.0, 0.749626199140589), (7.5, 0.740611220342186), (9.0, 0.75076273053874),
                 (10.0, 0.742887675092405), (10.5, 0.739530066266624), (13.0, 0.742386487639674),
                 (13.5, 0.737950542427141), (16.0, 0.741938408716172), (18.5, 0.770185781471469),
                 (19.0, 0.743257011839176))
#: the factor of the tutorial without support (spec 006; 0.722227901726882 by the batch of the reference)
DRY = 0.722227901726882


def _spot(down: float, length: float = LENGTH) -> SpotBolt:
    return SpotBolt("b1", length, TREND_PLUNGE, 225.0, 15.0, horizontal=ALONG, vertical=down)


def _support(*bolts: SpotBolt, patterns=()) -> Support:
    return Support((simple(FORCE),), patterns=tuple(patterns), spot_bolts=bolts)


def _toppling(support: Support) -> tuple[dict, dict]:
    data = toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS, TopplingOptions(support=support))
    [orientation] = data["orientations"]
    return data, orientation


def _forces(orientation: dict) -> list[tuple[int, dict]]:
    """(index from 0, force) of every force of a bolt."""

    return [(b["index"] - 1, f) for b in orientation["blocks"] for f in b["bolt_forces"]]


def _uv(orientation: dict, point) -> tuple[float, float]:
    """(u, v) of a point of the section in the frame of the base of the blocks."""

    a = math.radians(orientation["angles"]["base"])
    x, z = point
    return x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)


def _inside(orientation: dict, index: int, point, edge: float = 1e-9) -> bool:
    """The point is in the rectangle of block ``index`` (its edges included)."""

    dx, step = orientation["spacing"], orientation["step"]
    u, v = _uv(orientation, point)
    height = orientation["blocks"][index]["height"]
    return (index * dx - edge <= u <= (index + 1) * dx + edge
            and index * step - edge <= v <= index * step + height + edge)


# ------------------------------------------------------------ T1: the block of a spot bolt


def test_a_spot_bolt_whose_head_is_outside_the_blocks_acts_on_the_first_block_it_enters():
    """RF-1: 16 m down the face the head is in front of the riser of block 3, over the column of block 2; the force
    acts on block 3, where the bolt enters it, on the line of the bolt from its head."""

    _, orientation = _toppling(_support(_spot(16.0)))
    [(index, force)] = _forces(orientation)
    head, point = force["head"], force["point"]
    u_head, _ = _uv(orientation, head)
    under = int(u_head // orientation["spacing"])
    assert (under, index) == (1, 2)
    assert not any(_inside(orientation, k, head, -1e-9) for k in range(len(orientation["blocks"])))
    assert _inside(orientation, index, point)
    u, _ = _uv(orientation, point)
    assert abs(u - index * orientation["spacing"]) < 1e-9  # on its riser, its front joint
    # on the line of the bolt from the head, into the slope
    along = (point[0] - head[0], point[1] - head[1])
    direction = (force["force"][0], force["force"][1])
    assert abs(along[0] * direction[1] - along[1] * direction[0]) < 1e-9 * math.hypot(*direction)
    assert along[0] * direction[0] + along[1] * direction[1] > 0.0


def test_a_spot_bolt_whose_head_is_inside_a_block_acts_on_it_at_its_head():
    """RF-1: half a metre down the face the head is inside block 8: that block, at the head (as R01-02)."""

    _, orientation = _toppling(_support(_spot(0.5)))
    [(index, force)] = _forces(orientation)
    assert index == 7 and force["point"] == force["head"]
    assert _inside(orientation, index, force["head"])


def test_a_head_on_the_joint_between_two_blocks_goes_to_the_one_the_bolt_penetrates():
    """Edge case of RF-1: a head on the riser of a block, the bolt into the slope (along the base, up it, or down it):
    that block, entered at the head; out of the slope, the block in front."""

    section = toppling_section(TUTORIAL_1, slope_geometry(TUTORIAL_1), 2, 65.0, 2.0, "equal_area")
    a = math.radians(section.base_angle)
    k = 4
    u, v = k * section.spacing, section.base_level(k) + 0.25 * section.heights[k - 1]
    head = section.to_section(u, v)
    for angle in (0.0, 20.0, -20.0):  # in the frame of the base
        b = math.radians(angle)
        direction = (math.cos(a + b), math.sin(a + b))
        assert _entry(section, head, direction, 5.0, len(section.heights)) == (k, 0.0)
    back = (-math.cos(a), -math.sin(a))
    assert _entry(section, head, back, 5.0, len(section.heights)) == (k - 1, 0.0)


def test_the_spot_bolt_of_tutorial_4_moved_down_the_face_as_the_program_of_reference():
    """RF-1: the 16 positions to 2e-4 (the translation of 2.4 mm along the face of the models, the module's note); the
    block under the head gave up to 19.6 % more (0.8876 for 0.7419 at 16 m), on the unsafe side."""

    for down, expected in DOWN_THE_FACE:
        data, _ = _toppling(_support(_spot(down)))
        assert abs(data["min_fs"] - expected) <= 2e-4 * expected, (down, data["min_fs"], expected)


def test_step_6_of_tutorial_4():
    """RF-1: «0.740» published for the toppling with its spot bolt 1.953 m down the face (±0.0005); the block under the
    head gave 0.7556."""

    data, _ = _toppling(_support(_spot(1.953)))
    assert abs(data["min_fs"] - 0.740) < 5e-4


# ------------------------------------------------------------ T1: a row of a pattern, as a spot bolt (R02-03)


def test_a_row_of_a_pattern_acts_on_the_first_block_it_enters_as_a_spot_bolt():
    """RF-2, changed by R02-03 (RF-3): a row of a pattern 16 m down the face acts on block 3, the first it enters,
    where the spot bolt at the same place acts, at the same point (before, on block 2, under its head); the patterns
    of the program of reference are in ``test_toppling_pattern_r02_03``."""

    row = BoltPattern("b1", LENGTH, TREND_PLUNGE, 225.0, 15.0, horizontal_spacing=5.0, vertical_spacing=100.0,
                      vertical_offset=16.0)
    _, orientation = _toppling(_support(patterns=(row,)))
    [(index, force)] = _forces(orientation)
    assert index == 2 and force["point"] != force["head"] and _inside(orientation, 2, force["point"])
    _, spot = _toppling(_support(_spot(16.0)))
    [(other, found)] = _forces(spot)
    assert other == 2 and max(abs(a - b) for a, b in zip(found["point"], force["point"])) < 1e-9


# ------------------------------------------------------------ T2: the section 2D and the 3D view


def _project(support: Support):
    project = default_project("metric_kpa").with_section("slope", TUTORIAL_1).with_section("joints", TUTORIAL_1_JOINTS)
    return project.with_section("support", support)


def test_the_section_draws_the_force_on_its_block_and_the_bolt_from_its_head():
    """RF-3: the arrow of the spot bolt 16 m down the face at its point on block 3; the bolt from its head on the face
    (its level H − d·sin θ), as long as the bolt."""

    project = _project(_support(_spot(16.0)))
    results = {key: r.data for key, r in compute(project).items()}
    [orientation] = results["toppling"]["orientations"]
    [(index, force)] = _forces(orientation)
    drawn = section_2d(project, orientation)
    toe = drawn.toe
    [arrow] = [f for f in drawn.forces if f.kind == "support"]
    point = (arrow.point[0] - toe[0], arrow.point[1] - toe[1])
    assert np.allclose(point, force["point"], atol=1e-9) and _inside(orientation, index, point)
    [bolt] = drawn.bolts
    head = (bolt.head[0] - toe[0], bolt.head[1] - toe[1])
    assert np.allclose(head, force["head"], atol=1e-9)
    assert abs(head[1] - (20.0 - 16.0 * math.sin(math.radians(70.0)))) < 1e-9
    planar = math.hypot(bolt.end[0] - bolt.head[0], bolt.end[1] - bolt.head[1])
    assert abs(planar - LENGTH * math.hypot(math.cos(math.radians(15.0)), math.sin(math.radians(15.0)))) < 1e-9


def test_the_3d_view_puts_the_bolt_and_its_plate_on_the_block_that_takes_it():
    """RF-3: in 3D the bolt of block 3 starts where it enters that block (its plate there, out of it) and ends where
    the section ends it."""

    from test_scene_r01_17 import _inside as inside_3d, _triangles, _views

    project = _project(_support(_spot(16.0)))
    row, data = _views(project)["toppling"]
    key = f"toppling:{row['id']}:3"
    bolts = [s for s in data.segments if s.key.endswith(":bolts")]
    assert [s.block for s in bolts] == [key]
    block = next(b for b in data.blocks if b.key == key)
    triangles = _triangles(block.vertices, block.faces)
    start = bolts[0].starts[0]
    assert not inside_3d(start, triangles)
    # just behind its start the bolt is inside block 3
    along = bolts[0].ends[0] - start
    assert inside_3d(start + 1e-3 * along / np.linalg.norm(along), triangles)


def test_a_result_without_the_head_draws_the_bolt_from_its_point():
    """A result computed before R02-01 has no head: the bolt is drawn from the point of its force, as then."""

    project = _project(_support(_spot(0.5)))
    results = {key: r.data for key, r in compute(project).items()}
    [orientation] = results["toppling"]["orientations"]
    for block in orientation["blocks"]:
        for force in block["bolt_forces"]:
            del force["head"]
    drawn = section_2d(project, orientation)
    [bolt] = drawn.bolts
    [arrow] = [f for f in drawn.forces if f.kind == "support"]
    assert np.allclose(bolt.head, arrow.point, atol=1e-9)


# ------------------------------------------------------------ T3: a spot bolt that enters no block


def test_a_spot_bolt_that_enters_no_block_is_left_out_and_said():
    """RF-4: 20 cm long in front of the riser of block 3 it reaches no block; 25 m down a face of 21.3 m it is below
    the toe. Neither moves the factor and the result names both."""

    data, orientation = _toppling(_support(_spot(16.0, 0.2), _spot(25.0)))
    assert abs(data["min_fs"] - DRY) < 1e-9 and not _forces(orientation)
    assert orientation["ignored_spot_bolts"] == [1, 2]
    [warning] = [w for w in orientation["warnings"] if w["code"] == "support.spot_bolt_off_blocks"]
    assert warning["fields"] == {"joint": "2", "bolts": "1, 2"}
    _, acting = _toppling(_support(_spot(16.0)))
    assert acting["ignored_spot_bolts"] == [] and not acting["warnings"]


def test_the_spot_bolts_left_out_are_said_once_for_several_joints_in_both_languages():
    """RF-4 with review R01-36: the same bolts of several joints, one warning naming them; in Spanish too."""

    rows = [{"joint": j, "warnings": [say("support.spot_bolt_off_blocks", joint=j, bolts="1").as_dict()]}
            for j in (1, 2, 3)]
    [said] = toppling_warnings({"orientations": rows})
    english = said.english
    assert english == "Joints 1–3: the spot bolts 1 enter no toppling block along their length and are left out of " \
                      "their toppling"
    spanish = said.render(lambda text: ES[text])
    assert spanish.startswith("Juntas 1–3: los bulones sueltos 1 no entran") and spanish != english
