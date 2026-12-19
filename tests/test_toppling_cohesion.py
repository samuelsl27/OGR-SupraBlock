# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R01-33: the block toppling with cohesion and tension in the joints and the base.

Three rules of the program of reference (its name is not written, rule 9), the ones its block flexure toppling already
follows (R01-01): a block is first looked at without the shear of the joint with the block below, and takes it only if
it needs a force without it (RF-4); the tension of the base of a toppling block is not divided by F (RF-5); and a block
that slides with the shear of the joint below gets no strength from its base when that shear lifts it, its normal force
not positive (RF-6).

The numbers are external (rule 1): the batch results of the program of reference (15 digits) for a slope of 60 m at 50°
with toppling joints 60/005 every 2.4 m (its planar tutorial 1 with a toppling joint), varying the cohesion of the joint
and of the base, the friction and the bench width, and for three slopes with tension in the joints and the base; and its
table of the blocks of the case of 100 kPa at its factor of safety (its forces in kN for 25 m of slope).

The same table fixes where a sliding block pushes the one below (R01-41, RF-4): at the step and a third of its height.
"""

from __future__ import annotations

import math

from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.analysis import STABLE, TOPPLING, SLIDING, toppling_results

from test_toppling_analysis import prop, toppling_joints


def _slope(bench=None):
    """The slope of 60 m at 50°, 25 m long, upper face at 10°, overall base 36°, γ 26 kN/m³; the bench width given."""

    upper = UpperFace(10.0, 180.0, True, 7.5) if bench is None else UpperFace(10.0, 180.0, False, bench)
    return Slope(face=SlopeFace(50.0, 180.0, 60.0, False, False, 25.0), upper_face=upper, base=Base(36.0),
                 material=Material(26.0))


def _joints(cohesion, friction=35.0, base_cohesion=None):
    """The toppling joints 60/005 every 2.4 m; the base of the same property, or of another with ``base_cohesion``."""

    joint = prop("p1", cohesion, friction)
    base = None if base_cohesion is None else prop("p2", base_cohesion, friction)
    return toppling_joints(((60.0, 5.0),), 2.4, joint, base)


def _close(value, expected, relative=1e-7):
    assert abs(value - expected) <= relative * abs(expected), (value, expected, value / expected - 1.0)


#: the batch results of the program of reference: the cohesion of the joint and the base (kPa) and its factor of safety
SAME_PROPERTY = {0.0: 0.890387532606814, 10.0: 1.0018089045092, 20.0: 1.1075066775034, 30.0: 1.21459563990317,
                 50.0: 1.43808712638593, 70.0: 1.74475548908466, 100.0: 1.99337924996841, 150.0: 2.2797092003994}


def test_the_cohesion_of_the_joints_and_the_base_from_0_to_150_kpa_as_the_program_of_reference():
    """RF-4, RF-6: from 0 to 150 kPa in the joints and the base; before, 1.9451 with 100 kPa (−2.4 %) and 2.3113 with
    150 (+1.4 %)."""

    slope = _slope()
    for cohesion, expected in SAME_PROPERTY.items():
        _close(toppling_results(slope, _joints(cohesion))["min_fs"], expected)


def test_the_cohesion_only_in_the_joints_or_only_in_the_base_as_the_program_of_reference():
    """RF-4: 100 kPa in the joints and none, or 50, in the base; none in the joints and 100 in the base."""

    slope = _slope()
    for joint, base, expected in ((100.0, 0.0, 1.21279503191603), (0.0, 100.0, 1.31474091317716),
                                  (100.0, 50.0, 1.59053363303101)):
        _close(toppling_results(slope, _joints(joint, base_cohesion=base))["min_fs"], expected)


def test_another_friction_and_a_bench_with_100_kpa_as_the_program_of_reference():
    """RF-4, RF-6: φ 25° and 45°, and a bench of 15 and of 25 m behind the crest that leaves out the upper blocks."""

    for slope, friction, expected in ((_slope(), 25.0, 1.51894922431059), (_slope(), 45.0, 2.49201378895505),
                                      (_slope(15.0), 35.0, 1.92061299819848), (_slope(25.0), 35.0, 1.99670170921573)):
        _close(toppling_results(slope, _joints(100.0, friction))["min_fs"], expected)


#: three slopes with tension: 70° and 30 m (1 m long), upper face at 5°, overall base 40°, γ 26 kN/m³, joints 60/000 every
#: 2.5 m, the same property in the joints and the base, φ 30°: (c kPa, σt kPa) and the factor of the program of reference
TENSION = {(20.0, 5.0): 0.727078255481349, (50.0, 20.0): 1.12474428170478, (50.0, 60.0): 1.17434106232745}


def test_the_tension_of_the_base_is_not_divided_by_the_factor_as_the_program_of_reference():
    """RF-5: before, +0.22 %, −1.18 % and −0.39 %."""

    slope = Slope(face=SlopeFace(70.0, 180.0, 30.0, False, False, 1.0), upper_face=UpperFace(5.0, 180.0, True, 7.5),
                  base=Base(40.0), material=Material(26.0))
    for (cohesion, tension), expected in TENSION.items():
        joint = prop("p1", cohesion, 30.0, tension)
        _close(toppling_results(slope, toppling_joints(((60.0, 0.0),), 2.5, joint))["min_fs"], expected)


#: the table of the blocks of the program of reference with 100 kPa, at its factor of safety, from block 32 to the top (48):
#: its force not to topple and not to slide (kN for 25 m of slope), its mode, and the shear from the block above
TABLE_100 = {
    32: (8778.31, 10232.25, SLIDING, 23834.35), 33: (6744.33, -439.41, TOPPLING, 21811.28),
    34: (5004.42, -1543.79, TOPPLING, 19895.9), 35: (3571.09, -2364.22, TOPPLING, 18094.3),
    36: (2461.67, -2879.06, TOPPLING, 16415.16), 37: (1700.87, -3056.54, TOPPLING, 14871.2),
    38: (1324.9, -2848.36, TOPPLING, 13481.78), 39: (1388.88, -2177.71, TOPPLING, 12277.67),
    40: (1980.43, -189.25, TOPPLING, 0.0), 41: (-181.75, -2643.28, STABLE, 9145.42),
    42: (1102.32, -876.97, TOPPLING, 0.0), 43: (-1609.71, -3108.84, STABLE, 6013.18),
    44: (224.21, -1564.68, TOPPLING, 0.0), 45: (-214.84, -1908.54, STABLE, 0.0), 46: (-653.9, -2252.39, STABLE, 0.0),
    47: (-1092.95, -2596.25, STABLE, 0.0), 48: (-1532.0, -2940.11, STABLE, 0.0)}


def test_the_upper_blocks_with_100_kpa_as_the_table_of_the_program_of_reference():
    """RF-4: at the limit, the upper blocks topple or stand, as in the table of the program of reference: a block that
    nothing pushes does not slide, because without the shear of the joint below it needs no force (block 44, W sin α −
    (c·Δx + W cos α tan φ)/F = −62.59 kN/m; before, +22.7 kN/m with that shear, and it slid)."""

    data = toppling_results(_slope(), _joints(100.0))
    orientation = data["orientations"][0]
    _close(data["min_fs"], SAME_PROPERTY[100.0])
    blocks = {b["index"]: b for b in orientation["blocks"]}
    length = orientation["slope_length"]
    for index, (topple, slide, mode, shear) in TABLE_100.items():
        block = blocks[index]
        assert abs(block["toppling_force"] * length - topple) < 0.02, (index, block["toppling_force"] * length, topple)
        assert abs(block["sliding_force"] * length - slide) < 0.02, (index, block["sliding_force"] * length, slide)
        assert block["mode"] == mode, (index, block["mode"], mode)
        # the shear from the block above is the shear of the joint below that block
        above = blocks[index + 1]["joint_shear"] * length if index + 1 in blocks else 0.0
        assert abs(above - shear) < 0.02, (index, above, shear)


#: the same table from the toe (block 1) to block 31: the blocks that slide at the limit, each pushing the one below
TABLE_100_BELOW = {
    1: (-5861.08, 0.0, SLIDING, 1416.64), 2: (-21209.86, 3374.18, SLIDING, 3382.12),
    3: (-5178.51, 6751.38, SLIDING, 5271.56), 4: (-2035.53, 9912.11, SLIDING, 7084.95),
    5: (-119.18, 12856.37, SLIDING, 8822.31), 6: (1376.55, 15584.15, SLIDING, 10483.63),
    7: (2649.02, 18095.46, SLIDING, 12068.9), 8: (3770.21, 20390.3, SLIDING, 13578.14),
    9: (4772.65, 22468.67, SLIDING, 15011.34), 10: (5673.19, 24330.56, SLIDING, 16368.5),
    11: (6481.42, 25975.98, SLIDING, 17649.62), 12: (7203.22, 27404.93, SLIDING, 18854.7),
    13: (7842.38, 28617.4, SLIDING, 19983.74), 14: (8401.46, 29613.4, SLIDING, 21036.74),
    15: (8882.24, 30392.93, SLIDING, 22013.7), 16: (9286.0, 30955.99, SLIDING, 22914.62),
    17: (9613.72, 31302.57, SLIDING, 23739.5), 18: (9866.09, 31432.68, SLIDING, 24488.34),
    19: (10043.68, 31346.32, SLIDING, 25161.14), 20: (10146.9, 31043.48, SLIDING, 25757.9),
    21: (10176.12, 30524.18, SLIDING, 26278.62), 22: (10131.59, 29788.39, SLIDING, 26723.31),
    23: (10013.55, 28836.14, SLIDING, 27091.95), 24: (9822.18, 27667.41, SLIDING, 27384.55),
    25: (9557.62, 26282.21, SLIDING, 27601.12), 26: (9220.0, 24680.54, SLIDING, 27741.64),
    27: (8809.44, 22862.4, SLIDING, 27806.12), 28: (8326.02, 20827.78, SLIDING, 27794.57),
    29: (7769.81, 18576.69, SLIDING, 27706.97), 30: (7140.89, 16109.12, SLIDING, 27543.34),
    31: (6166.85, 13425.09, SLIDING, 26471.44)}


def test_a_sliding_block_pushes_at_the_step_and_a_third_of_its_height_as_the_table_of_the_program_of_reference():
    """R01-41, RF-4: below the upper blocks, every block slides at the limit, and each pushes the one below at
    b + yₙ₊₁/3 above its base: the force the block below needs not to topple is then the one of the table, block by
    block (before, at 0.75 of the height of their contact, it was off by up to 12 800 kN in 25 m on 31 blocks). The toe
    is at the limit: its need not to slide is 0, sliding or stable."""

    orientation = toppling_results(_slope(), _joints(100.0))["orientations"][0]
    blocks = {b["index"]: b for b in orientation["blocks"]}
    length = orientation["slope_length"]
    for index, (topple, slide, mode, shear) in TABLE_100_BELOW.items():
        block = blocks[index]
        assert abs(block["toppling_force"] * length - topple) < 0.02, (index, block["toppling_force"] * length, topple)
        assert abs(block["sliding_force"] * length - slide) < 0.02, (index, block["sliding_force"] * length, slide)
        assert block["mode"] == mode or (index == 1 and block["mode"] == STABLE), (index, block["mode"], mode)
        above = blocks[index + 1]["joint_shear"] * length
        assert abs(above - shear) < 0.02, (index, above, shear)
    # the height of the push of a sliding block on the one below: the step b = Δx tan(β − α) and a third of its height
    step = 2.4 * math.tan(math.radians(36.0 - 30.0))
    for index in range(1, 32):
        assert blocks[index + 1]["mode"] == SLIDING
        expected = min(step + blocks[index + 1]["height"] / 3.0, blocks[index]["height"])
        assert abs(blocks[index]["thrust_height"] - expected) < 1e-9, (index, blocks[index]["thrust_height"], expected)


def test_a_block_lifted_off_its_base_by_the_joint_below_has_no_base_strength():
    """RF-6: with 150 kPa, block 37 slides with nothing above it, and the cohesion of its joint below (150 kPa on
    12.6 m) lifts its base: the detail says a normal force not positive and no shear on the base."""

    orientation = toppling_results(_slope(), _joints(150.0))["orientations"][0]
    block = orientation["blocks"][36]
    assert block["mode"] == SLIDING
    assert block["normal_force"] > 0.0 and block["base_normal"] <= 0.0, block
    assert block["base_shear"] == 0.0, block
