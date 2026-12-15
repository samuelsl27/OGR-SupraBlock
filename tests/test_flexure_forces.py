# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 018, RF-8, RF-10: the forces a column needs from the one below, against the two tables of Amini, Majdi and
Veshadi (2012) at F = 1 (requisitos no funcionales; decisions 1 and 3 of the spec).

Their equations, with the levers of their tables: a block (type 1) pushed by a flexural column at the height of that
column (λ = 1) needs Pₙ₋₁,t = [Pₙ(hₙ₊₁ − tb tan φ₁) + ½wₙ(hₙ sin α − tb cos α)]/hₙ (eq. 2) not to topple, and the force of
the sliding equilibrium with the cohesion of the base (eq. 5) not to slide; a flexural column (type 2) needs eq. 10 not
to bend, with the force from below at its height, and eq. 13 not to shear through the rock. Their joints follow
Q = P tan φ₁ for any P, also a negative one (eqs. 4 and 12): the tests give the functions that law (``Line``), the one
whose table they compare; the program keeps the shear of a joint at 0 under tension (spec 006, decision 5), which only
changes needs below 0, never the factor of safety. The shear through the rock takes the friction their code used,
arctan(tan 45 rad) = 58.31°, from which their table comes (decision 1).

Units of the tables: MN, MPa, m, MN/m³.
"""

from __future__ import annotations

import math

from ogr_suprablock.core.toppling.flexure import bending_capacity, flexural_need, sliding_need, toppling_need

#: the friction of the intact rock their code used: the tangent of 45 radians
ROCK_FRICTION = math.degrees(math.atan(math.tan(45.0)))


class Line:
    """The law of a joint of Amini: S = c·A + N tan φ for any N."""

    linear = False

    def __init__(self, cohesion: float, friction: float) -> None:
        self.cohesion, self.tan = cohesion, math.tan(math.radians(friction))

    def shear(self, normal: float, length: float) -> float:
        return self.cohesion * length + normal * self.tan


# ------------------------------------------------------------ table 1: Chalus

#: N → height (m); the type 1 columns with Pb, Ps (MN); the type 2 with Pf, Psh (MN)
CHALUS_HEIGHTS = {16: 0.82, 15: 1.80, 14: 2.79, 13: 3.77, 12: 4.75, 11: 5.74, 10: 6.72, 9: 7.70, 8: 8.69, 7: 9.67,
                  6: 9.31, 5: 7.62, 4: 5.92, 3: 4.23, 2: 2.53, 1: 0.84}
CHALUS_BLOCKS = {16: (-0.035, -0.373, -0.053, -0.060), 14: (0.007, -0.339, -0.029, 0.011),
                 12: (0.047, -0.305, -0.010, 0.025), 10: (0.089, -0.270, -0.051, 0.063),
                 8: (0.130, -0.236, -0.094, 0.102), 6: (0.143, -0.225, -0.145, 0.155),
                 4: (0.072, -0.284, -0.011, 0.128), 2: (0.001, -0.334, -0.029, 0.062)}
CHALUS_COLUMNS = {15: (-1.964, -40.350), 13: (-1.047, -41.339), 11: (-0.641, -42.233), 9: (-0.388, -43.122),
                  7: (-0.200, -44.016), 5: (-0.299, -43.018), 3: (-0.801, -41.436), 1: (-3.169, -39.893)}
#: the slope: base at 43° (perpendicular to the layers at 47°), thickness 2.31 m, unit weight 26.5 kN/m³, joints at
#: 30°, base at 35° with 0.10 MPa, intact rock with 1.11 MPa and 5.5 MPa of tensile strength
CHALUS = dict(alpha=43.0, width=2.31, unit_weight=0.0265, joint=Line(0.0, 30.0), base=Line(0.10, 35.0),
              rock=Line(1.11, ROCK_FRICTION), tension=5.5)
#: decision 3: the sliding of column 2 is a misprint (−0.344 with the height that gives its toppling); columns 15 and 13
#: receive from the block above a force the table does not print (from its combined modes)
CHALUS_LEFT_OUT = {("sliding", 2), ("column", 15), ("column", 13)}
#: one unit of the last digit printed: the heights are rounded to the centimetre and the forces received to the kN
TOLERANCE = 0.001


def _block_needs(case: dict, height: float, above: float, above_height: float) -> tuple[float, float]:
    """(toppling, sliding) of a block of type 1."""

    a = math.radians(case["alpha"])
    s, c, width = math.sin(a), math.cos(a), case["width"]
    weight = case["unit_weight"] * width * height
    shear = case["joint"].shear(above, 1.0) if above > 0.0 else 0.0
    topple = toppling_need(0.5 * weight * (height * s - width * c), above, above_height, shear, width, 0.0, height)
    slide = sliding_need(weight * s + above, weight * c + shear, 1.0, 1.0, case["joint"], case["base"], width)
    return topple, slide


def _column_needs(case: dict, height: float, above: float, above_height: float) -> tuple[float, float]:
    """(flexure, shear through the rock) of a column of type 2."""

    a = math.radians(case["alpha"])
    s, c, width = math.sin(a), math.cos(a), case["width"]
    weight = case["unit_weight"] * width * height
    shear = case["joint"].shear(above, 1.0) if above > 0.0 else 0.0
    bend = flexural_need(0.5 * weight * height * s, above, above_height, shear, width, weight * c, case["tension"],
                         height, 1.0, case["joint"], 1.0)
    cut = sliding_need(weight * s + above, weight * c + shear, 1.0, 1.0, case["joint"], case["rock"], width)
    return bend, cut


def test_the_blocks_of_chalus_need_the_forces_of_table_1():
    """Every block of type 1 of Chalus receives nothing (the flexural columns above all need less than 0)."""

    for n, (topple, slide, _, _) in CHALUS_BLOCKS.items():
        got = _block_needs(CHALUS, CHALUS_HEIGHTS[n], 0.0, 0.0)
        assert abs(got[0] - topple) <= TOLERANCE, (n, got[0], topple)
        if ("sliding", n) not in CHALUS_LEFT_OUT:
            assert abs(got[1] - slide) <= TOLERANCE, (n, got[1], slide)


def test_the_flexural_columns_of_chalus_need_the_forces_of_table_1():
    """Each column of type 2 receives the largest force the block above prints, at the height of that block (λ = 1:
    their code pushes at the top of the block above in every mode)."""

    checked = 0
    for n, (bend, cut) in CHALUS_COLUMNS.items():
        if ("column", n) in CHALUS_LEFT_OUT:
            continue
        above = max(0.0, *CHALUS_BLOCKS[n + 1])
        got = _column_needs(CHALUS, CHALUS_HEIGHTS[n], above, CHALUS_HEIGHTS[n + 1])
        assert abs(got[0] - bend) <= TOLERANCE, (n, got[0], bend)
        assert abs(got[1] - cut) <= TOLERANCE, (n, got[1], cut)
        checked += 1
    assert checked == 6


# ------------------------------------------------------------ table 2: Galandrood

#: N, height (m), and Pb, Ps, Pbs,t, Pbt,s of a block (odd N) or Pf, Psh of a column (even N), MN
GALANDROOD_TABLE = """95 0.04 -0.001 -0.004 -0.001 -0.002
94 0.16 -0.322 -1.587
93 0.30 0.000 -0.002 -0.001 -0.002
92 0.44 -0.145 -1.590
91 0.59 0.001 -0.001 0.000 -0.001
90 0.73 -0.091 -1.592
89 0.87 0.002 0.000 0.000 0.000
88 1.01 -0.065 -1.593
87 1.15 0.003 0.002 0.001 0.000
86 1.29 -0.049 -1.595
85 1.43 0.004 0.003 0.001 0.000
84 1.57 -0.038 -1.597
83 1.71 0.005 0.005 0.002 0.001
82 1.85 -0.030 -1.599
81 1.99 0.005 0.006 0.002 0.001
80 2.13 -0.025 -1.600
79 2.27 0.006 0.007 0.003 0.002
78 2.41 -0.020 -1.601
77 2.55 0.007 0.009 0.003 0.002
76 2.69 -0.015 -1.602
75 2.83 0.008 0.010 0.004 0.002
74 2.97 -0.011 -1.603
73 3.11 0.009 0.012 0.005 0.003
72 3.25 -0.008 -1.605
71 3.39 0.010 0.013 0.005 0.003
70 3.53 -0.004 -1.606
69 3.67 0.011 0.014 0.006 0.003
68 3.81 -0.001 -1.607
67 3.95 0.012 0.016 0.006 0.004
66 4.09 0.002 -1.608
65 4.23 0.014 0.018 0.008 0.005
64 4.37 0.005 -1.608
63 4.51 0.018 0.022 0.012 0.009
62 4.65 0.009 -1.607
61 4.79 0.022 0.027 0.016 0.012
60 4.93 0.012 -1.605
59 5.07 0.027 0.031 0.020 0.016
58 5.21 0.016 -1.604
57 5.35 0.031 0.035 0.024 0.020
56 5.49 0.020 -1.602
55 5.63 0.036 0.039 0.028 0.023
54 5.77 0.023 -1.601
53 5.91 0.040 0.043 0.032 0.027
52 6.05 0.027 -1.599
51 6.19 0.044 0.047 0.036 0.031
50 6.33 0.030 -1.598
49 6.47 0.048 0.051 0.039 0.034
48 6.47 0.033 -1.595
47 6.33 0.052 0.053 0.045 0.040
46 6.20 0.033 -1.591
45 6.06 0.051 0.052 0.045 0.040
44 5.93 0.031 -1.590
43 5.79 0.049 0.049 0.042 0.038
42 5.65 0.028 -1.590
41 5.52 0.045 0.045 0.038 0.034
40 5.38 0.025 -1.591
39 5.24 0.041 0.041 0.035 0.031
38 5.11 0.021 -1.592
37 4.97 0.036 0.037 0.031 0.027
36 4.83 0.018 -1.594
35 4.70 0.032 0.033 0.026 0.023
34 4.56 0.014 -1.595
33 4.43 0.027 0.029 0.022 0.019
32 4.29 0.010 -1.597
31 4.15 0.022 0.024 0.017 0.014
30 4.02 0.006 -1.599
29 3.88 0.017 0.020 0.013 0.010
28 3.74 0.001 -1.601
27 3.61 0.012 0.015 0.008 0.005
26 3.47 -0.003 -1.603
25 3.33 0.010 0.013 0.006 0.003
24 3.20 -0.007 -1.603
23 3.06 0.009 0.011 0.005 0.003
22 2.93 -0.011 -1.602
21 2.79 0.008 0.010 0.005 0.003
20 2.65 -0.015 -1.601
19 2.52 0.007 0.009 0.004 0.002
18 2.38 -0.019 -1.599
17 2.24 0.006 0.007 0.004 0.002
16 2.11 -0.025 -1.598
15 1.97 0.005 0.006 0.003 0.002
14 1.83 -0.031 -1.597
13 1.70 0.005 0.005 0.003 0.001
12 1.56 -0.037 -1.596
11 1.43 0.004 0.003 0.002 0.001
10 1.29 -0.048 -1.594
9 1.15 0.003 0.002 0.001 0.001
8 1.02 -0.063 -1.593
7 0.88 0.002 0.000 0.001 0.000
6 0.74 -0.088 -1.591
5 0.61 0.001 -0.001 0.000 0.000
4 0.47 -0.136 -1.589
3 0.33 0.000 -0.002 0.000 0.000
2 0.20 -0.274 -1.587
1 0.06 -0.001 -0.004 -0.001 -0.002"""
#: base at 51° (perpendicular to the layers at 39°), thickness 0.30 m, 27 kN/m³, joints and base at 26° with 0.01 MPa
#: on the base, intact rock with 1.11 MPa and 5.0 MPa of tensile strength
GALANDROOD = dict(alpha=51.0, width=0.30, unit_weight=0.027, joint=Line(0.0, 26.0), base=Line(0.01, 26.0),
                  rock=Line(1.11, ROCK_FRICTION), tension=5.0)


def _galandrood() -> dict[int, list[float]]:
    return {int(line.split()[0]): [float(v) for v in line.split()[1:]] for line in GALANDROOD_TABLE.splitlines()}


def test_galandrood_needs_the_forces_of_table_2():
    """Each row from the largest force the row above prints: a block pushed by a column at the height of that column;
    a column pushed by a toppling block at its height and by a sliding one at half of it (their 0.5); the columns
    under a block whose toppling and sliding tie (42, 40, 38) depend on which their code chose, and the sliding of a
    block that receives a force follows the slip of their code (decision 1): those are left out."""

    rows = _galandrood()
    counts = {"toppling": 0, "sliding": 0, "flexure": 0, "shear": 0}
    for n in range(95, 0, -1):
        height, *forces = rows[n]
        above, kind, above_height = 0.0, None, 0.0
        if n + 1 in rows:
            up_height, *up = rows[n + 1]
            names = ("t", "s") if len(up) == 4 else ("f", "sh")
            kind, above = max(zip(names, up[:2]), key=lambda pair: pair[1])
            tie = len(up) == 4 and up[0] == up[1]
            if above <= 0.0:
                above, kind = 0.0, None
            above_height = {"t": 1.0, "s": 0.5, "f": 1.0, "sh": 1.0, None: 0.0}[kind] * up_height
        if len(forces) == 4:
            topple, slide = _block_needs(GALANDROOD, height, above, above_height)
            assert abs(topple - forces[0]) <= TOLERANCE, (n, topple, forces[0])
            counts["toppling"] += 1
            if above == 0.0:
                assert abs(slide - forces[1]) <= TOLERANCE, (n, slide, forces[1])
                counts["sliding"] += 1
        else:
            bend, cut = _column_needs(GALANDROOD, height, above, above_height)
            assert abs(cut - forces[1]) <= TOLERANCE, (n, cut, forces[1])
            counts["shear"] += 1
            if kind is None or not tie:
                assert abs(bend - forces[0]) <= TOLERANCE, (n, bend, forces[0])
                counts["flexure"] += 1
    assert counts == {"toppling": 48, "sliding": 28, "flexure": 42, "shear": 47}


# ------------------------------------------------------------ the section (beam theory)


def test_the_section_resists_the_moment_at_which_its_base_reaches_the_tensile_strength():
    """σ = 6M/Δx² − N/Δx (a rectangular section under a moment and a normal force) equals σt/F at M = M_r."""

    for width, tension, normal, factor in ((2.31, 5500.0, 300.0, 1.0), (10.0, 50.0, 13000.0, 2.0), (0.3, 0.0, 5.0, 1.7)):
        moment = bending_capacity(width, tension, normal, factor)
        assert abs(6.0 * moment / width ** 2 - normal / width - tension / factor) <= 1e-12 * max(1.0, tension)


def test_with_mohr_coulomb_the_flexure_has_a_closed_form_equal_to_the_root():
    """The closed form of a joint of Mohr-Coulomb (the shear starts where c·A + P tan φ crosses 0) gives the root of
    the moment equilibrium, with and without the shear of the joint below."""

    from ogr_suprablock.core.toppling.analysis import mohr_coulomb

    joint = mohr_coulomb(20.0, 30.0)

    class Same:
        linear = False

        def shear(self, normal, length):
            return joint.shear(normal, length)

    for drive in (-500.0, 0.0, 800.0, 5000.0):
        args = (drive, 120.0, 4.0, 60.0, 2.0, 400.0, 50.0, 3.5, 3.0)
        closed = flexural_need(*args, joint, 1.3)
        root = flexural_need(*args, Same(), 1.3)
        assert abs(closed - root) <= 1e-9 * max(1.0, abs(root)), drive


# ------------------------------------------------------------ R01-01: the calibrated column


def test_the_calibrated_section_resists_four_times_the_moment_of_beam_theory():
    """R01-01, RF-3: M_r = ⅔·Δx²·(σt/F + N/Δx), four times beam theory."""

    from ogr_suprablock.core.toppling.flexure import BEAM, CALIBRATED

    assert CALIBRATED == 4.0 * BEAM
    for width, tension, normal, factor in ((2.31, 5500.0, 300.0, 1.0), (10.0, 50.0, 13000.0, 2.0)):
        expected = 2.0 / 3.0 * width * width * (tension / factor + normal / width)
        assert abs(bending_capacity(width, tension, normal, factor, CALIBRATED) - expected) <= 1e-12 * expected


def test_the_column_with_the_transmitted_normal_force_has_a_closed_form_equal_to_the_root():
    """R01-01, RF-2: with N = N₀ + max(0, Qₙ − S_j(P)/F) the closed form of Mohr-Coulomb (the lesser root of the two lines
    the maximum makes) is the root of P·L + S_j(P)/F·Δx/2 = drive + Pₙ·Mₙ − Qₙ·Δx/2 − ⅔Δx²(σt/F + N/Δx), the shear of
    the joint below on its line also under tension (``Line``); and both satisfy that equation."""

    from ogr_suprablock.core.toppling.analysis import mohr_coulomb
    from ogr_suprablock.core.toppling.flexure import CALIBRATED

    joint = mohr_coulomb(20.0, 30.0)
    line = Line(20.0, 30.0)
    width, tension, factor, lever, contact = 4.0, 50.0, 1.3, 9.0, 9.0
    for drive, above, above_shear in ((-500.0, 0.0, 15.0), (800.0, 120.0, 60.0), (5000.0, 400.0, 400.0),
                                      (20000.0, 900.0, 10.0)):
        args = (drive, above, 7.0, above_shear, width, 300.0, tension, lever, contact)
        closed = flexural_need(*args, joint, factor, CALIBRATED, True)
        root = flexural_need(*args, line, factor, CALIBRATED, True)
        assert abs(closed - root) <= 1e-9 * max(1.0, abs(root)), (drive, closed, root)
        below = line.shear(root, contact) / factor
        normal = 300.0 + max(0.0, above_shear - below)
        left = root * lever + below * width / 2.0
        right = drive + above * 7.0 - above_shear * width / 2.0 - bending_capacity(width, tension, normal, factor,
                                                                                    CALIBRATED)
        assert abs(left - right) <= 1e-9 * max(1.0, abs(right)), drive


def test_the_shear_through_the_rock_takes_the_joint_below_only_if_the_column_needs_a_force_without_it():
    """R01-01, RF-2: along − P − (c_r·Δx + max(0, across − S_j(P)/F)·tan φ_r)/F = 0, first with S_j = 0; the closed form
    of Mohr-Coulomb is the root."""

    from ogr_suprablock.core.toppling.analysis import mohr_coulomb
    from ogr_suprablock.core.toppling.flexure import shearer

    rock = mohr_coulomb(1000.0, 50.0)
    width, factor, contact = 10.0, 1.6, 30.0
    closed = shearer(mohr_coulomb(100.0, 38.0), rock, width, factor)
    root = shearer(Line(100.0, 38.0), rock, width, factor)
    tan = math.tan(math.radians(50.0))
    for along, across in ((500.0, 9000.0), (9000.0, 6000.0), (20000.0, 3000.0), (30000.0, -200.0)):
        alone = along - (1000.0 * width + max(0.0, across) * tan) / factor
        got = closed(along, across, contact)
        assert abs(got - root(along, across, contact)) <= 1e-9 * max(1.0, abs(got)), (along, got)
        if alone <= 0.0:  # it needs no force without the joint below: that is its need
            assert abs(got - alone) <= 1e-9 * abs(alone)
        else:
            normal = across - (100.0 * contact + got * math.tan(math.radians(38.0))) / factor
            rest = along - got - (1000.0 * width + max(0.0, normal) * tan) / factor
            assert abs(rest) <= 1e-9 * along, (along, rest)
        # the toe has no joint below
        assert abs(closed(along, across, 0.0) - alone) <= 1e-9 * max(1.0, abs(alone))
