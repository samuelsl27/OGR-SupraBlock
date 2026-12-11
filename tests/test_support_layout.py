# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 009, RF-5, RF-6, RF-9, RF-13: where the heads of the patterns and the spot bolts are, where the bolts go, and
the rows of a pattern in the toppling."""

from __future__ import annotations

import math

import numpy as np

from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Slope, SlopeFace, UpperFace
from ogr_suprablock.core.support.layout import bolt_direction, frame, sources
from ogr_suprablock.core.support.model import TREND_PLUNGE, UPPER_FACE, BoltPattern, SpotBolt, Support

#: a slope facing north (dip direction 0) of 70°, 20 m high and 50 m long, the upper face dipping 5° the same way
SLOPE = Slope(face=SlopeFace(70.0, 0.0, 20.0, False, False, 50.0), upper_face=UpperFace(5.0, 0.0, True, 7.5))
GEOMETRY = slope_geometry(SLOPE)


def test_the_frame_of_each_face():
    """RF-6: ĉ along the crest to the right of whoever looks at the face (east, for a face looking north), ê down the
    slope face perpendicular to the crest and back along the upper face."""

    face = frame(GEOMETRY, SLOPE.origin, "slope_face")
    assert np.allclose(face.crest, [-1.0, 0.0, 0.0]) or np.allclose(face.crest, [1.0, 0.0, 0.0])
    a = math.radians(70.0)
    assert np.allclose(face.away, [0.0, math.cos(a), -math.sin(a)])
    upper = frame(GEOMETRY, SLOPE.origin, UPPER_FACE)
    b = math.radians(5.0)
    assert np.allclose(upper.away, [0.0, -math.cos(b), math.sin(b)])
    assert np.allclose(face.crest, upper.crest)
    # to the right of whoever looks at the face from the north, towards the south: west
    assert np.allclose(face.crest, [-1.0, 0.0, 0.0])


def test_the_heads_of_a_pattern_in_a_box():
    """RF-6: O + (i·Sh + dh)·ĉ + (j·Sv + dv)·ê, i any, j ≥ 0, the box widened so a head on its edge is given."""

    [pattern] = sources(Support(patterns=(BoltPattern(horizontal_spacing=2.0, vertical_spacing=1.5,
                                                      horizontal_offset=0.5, vertical_offset=0.25),)), GEOMETRY)
    face = frame(GEOMETRY, SLOPE.origin, "slope_face")
    heads = pattern.heads(face, (-3.5, 2.5), (-1.0, 3.25))
    u, w = face.coordinates(heads)
    assert sorted(set(np.round(u, 9))) == [-3.5, -1.5, 0.5, 2.5]
    assert sorted(set(np.round(w, 9))) == [0.25, 1.75, 3.25]  # j ≥ 0: no row above the crest
    assert len(heads) == 12
    assert len(pattern.heads(face, (0.6, 2.4), (0.0, 5.0))) == 0


def test_a_spot_bolt_is_a_pattern_of_one_head():
    """RF-9, decision 4: its position as the offsets of a pattern; outside a box it gives none."""

    [spot] = sources(Support(spot_bolts=(SpotBolt(horizontal=-3.0, vertical=4.5),)), GEOMETRY)
    face = frame(GEOMETRY, SLOPE.origin, "slope_face")
    [head] = spot.heads(face, (-5.0, 0.0), (0.0, 10.0))
    assert np.allclose(head, face.point(-3.0, 4.5))
    assert len(spot.heads(face, (0.0, 5.0), (0.0, 10.0))) == 0
    assert spot.name == "spot_bolt:1"


def test_the_direction_of_a_bolt():
    """RF-5: normal to its face into the rock, or along its trend and plunge."""

    normal = bolt_direction(BoltPattern(), GEOMETRY)
    assert np.allclose(normal, -np.asarray(GEOMETRY.face_normal))
    upper = bolt_direction(BoltPattern(face=UPPER_FACE), GEOMETRY)
    assert np.allclose(upper, -np.asarray(GEOMETRY.upper_normal))
    given = bolt_direction(BoltPattern(orientation=TREND_PLUNGE, trend=225.0, plunge=15.0), GEOMETRY)
    t, p = math.radians(225.0), math.radians(15.0)
    assert np.allclose(given, [math.sin(t) * math.cos(p), math.cos(t) * math.cos(p), -math.sin(p)])


def test_the_rows_of_a_pattern_along_the_length():
    """RF-13, decision 5: each row is the heads with |i·Sh + dh| ≤ L/2 per metre of the slope: 25 bolts of 2 m and
    33 of 1.5 m in 50 m; per metre without a length, 1 / Sh; a spot bolt, 1 / L or 1."""

    reach = 20.0 / math.sin(math.radians(70.0))
    for spacing, count, rows in ((2.0, 25, 11), (1.5, 33, 15)):
        [pattern] = sources(Support(patterns=(BoltPattern(horizontal_spacing=spacing, vertical_spacing=spacing),)),
                            GEOMETRY)
        found = pattern.rows(reach, 50.0)
        assert len(found) == rows and all(abs(n - count / 50.0) < 1e-12 for _, n in found)
        assert [w for w, _ in found][:3] == [0.0, spacing, 2.0 * spacing]
        assert all(abs(n - 1.0 / spacing) < 1e-12 for _, n in pattern.rows(reach, None))
    [spot] = sources(Support(spot_bolts=(SpotBolt(vertical=3.0),)), GEOMETRY)
    assert spot.rows(reach, 100.0) == [(3.0, 0.01)] and spot.rows(reach, None) == [(3.0, 1.0)]
    assert spot.rows(2.0, None) == []
