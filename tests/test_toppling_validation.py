# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 006, non-functional requirements: the table of validation of the block toppling.

Each case is a published slope (rule 1): the examples of Goodman and Bray (1976), the slope of Alejano and
Alonso (2005) and the problems of the manual of verification of toppling of the program of reference, with
the geometry of its installed models written here in numbers (the name of the program and of its files are
not written: rule 9). The tolerance is the figures each source prints.
"""

from __future__ import annotations

import math

from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results
from ogr_suprablock.core.toppling.geometry import EQUAL_AREA, GOODMAN_BRAY

from test_toppling_analysis import prop, toppling_joints


def _slope(height, face, upper, base, length=None):
    """A slope facing south of unit weight 25 kN/m³; ``upper`` in section (negative: into the slope)."""

    return Slope(face=SlopeFace(face, 180.0, height, False, length is None, length or 25.0),
                 upper_face=UpperFace(abs(upper), 180.0 if upper >= 0.0 else 0.0, True, 7.5), base=Base(base),
                 material=Material(25.0))


def _toe_force(force, elevation):
    """The force on the toe of Goodman and Bray, kN/m, horizontal into the slope at ``elevation`` m on the face
    (the manual of verification gives it as a point load along 100 m: 50 kN and 201 300 kN)."""

    def active(number, section):
        x = elevation / math.tan(math.radians(section.face_angle))
        a = math.radians(section.base_angle)
        block = int((x * math.cos(a) + elevation * math.sin(a)) // section.spacing)
        out = [[] for _ in section.heights]
        out[block].append((force, 0.0, x, elevation))
        return out

    return active


def _fs(slope, dip, spacing, joint, generation=EQUAL_AREA, active=None):
    data = toppling_results(slope, toppling_joints(((dip, 0.0),), spacing, joint),
                            TopplingOptions(generation=generation, active=active))
    [toppling] = data["orientations"]
    return toppling["fs"], toppling


def test_the_four_cases_of_example_1_of_goodman_and_bray():
    """16 blocks of 10 m on joints at 60°: FS 1.00, 1.00, 1.02 and 1.23 with φ 38.15°, 33.02°, 38.66°, 38.66° and
    a force on the toe of 0.5, 2013, 0.5 and 2013 kN/m, 4 m above it."""

    slope = _slope(92.5, 56.6, 4.0, 35.8, 100.0)
    for friction, force, expected in ((38.15, 0.5, 1.00), (33.02, 2013.0, 1.00), (38.66, 0.5, 1.02),
                                      (38.66, 2013.0, 1.23)):
        fs, toppling = _fs(slope, 60.0, 10.0, prop("p1", 0.0, friction), GOODMAN_BRAY, _toe_force(force, 4.0))
        assert toppling["block_count"] == 16
        assert abs(fs - expected) < 0.005, (friction, force, fs)


def test_example_2_of_goodman_and_bray_with_14_and_13_blocks():
    slope = _slope(105.6, 60.0, 0.0, 45.0)
    joint = prop("p1", 0.0, 21.455)
    fs, toppling = _fs(slope, 70.0, 10.0, joint, GOODMAN_BRAY)
    assert toppling["block_count"] == 14 and abs(fs - 0.79) < 0.005
    fs, toppling = _fs(slope, 70.0, 10.4, joint, GOODMAN_BRAY)
    assert toppling["block_count"] == 13 and abs(fs - 0.99) < 0.005


def test_the_slope_of_alejano_and_alonso():
    """11 blocks of 1.75 m (problem 3): FS 0.91."""

    fs, toppling = _fs(_slope(9.85, 58.65, 0.0, 30.0, 10.0), 64.0, 1.75, prop("p1", 0.0, 31.0))
    assert toppling["block_count"] == 11 and abs(fs - 0.91) < 0.005


def test_a_steep_slope_and_a_slope_of_sliding_blocks():
    """Problems 4 (face 80°, joints 80° every 6 m, φ 38.15°: FS 0.59) and 5 (face 35°, joints 70° every 20 m,
    φ 30°: FS 1.59, the blocks sliding)."""

    fs, _ = _fs(_slope(92.5, 80.0, 0.0, 45.0), 80.0, 6.0, prop("p1", 0.0, 38.15))
    assert abs(fs - 0.59) < 0.005
    fs, toppling = _fs(_slope(92.5, 35.0, 0.0, 26.0), 70.0, 20.0, prop("p1", 0.0, 30.0))
    assert abs(fs - 1.59) < 0.005
    assert any(b["mode"] == "sliding" for b in toppling["blocks"])


def test_barton_bandis_joints():
    """Problem 6: JRC/JCS/φr 10/10 000/30°, 8/7000/20°, 5/5000/15°: FS 1.34, 0.79 and 0.51."""

    slope = _slope(92.5, 56.6, 4.0, 35.8)
    for parameters, expected in (((10.0, 10000.0, 30.0), 1.34), ((8.0, 7000.0, 20.0), 0.79),
                                 ((5.0, 5000.0, 15.0), 0.51)):
        joint = prop("p1", model="barton_bandis", barton_bandis=parameters)
        fs, _ = _fs(slope, 60.0, 10.0, joint)
        assert abs(fs - expected) < 0.005, (parameters, fs)


def test_mohr_coulomb_joints_with_cohesion():
    """Problem 9 (face 70°, upper face −20°, joints 70° every 15 m): FS 1.259, 1.118, 1.123, 0.618 and 0.167 to
    their three decimals."""

    slope = Slope(face=SlopeFace(70.0, 0.0, 92.5, False, False, 100.0),
                  upper_face=UpperFace(20.0, 180.0, True, 10.0), base=Base(36.0), material=Material(25.0))
    for cohesion, friction, expected in ((0.0, 38.15, 1.259), (10.0, 30.0, 1.118), (25.0, 25.0, 1.123),
                                         (40.0, 10.0, 0.618), (50.0, 0.0, 0.167)):
        data = toppling_results(slope, toppling_joints(((70.0, 180.0),), 15.0, prop("p1", cohesion, friction)))
        assert abs(data["min_fs"] - expected) < 0.0005, (cohesion, friction, data["min_fs"])
