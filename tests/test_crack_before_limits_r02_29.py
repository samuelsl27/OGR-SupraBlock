# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The tension crack cuts the block before the bench width limits it, and after the length (review R02-29).

The numbers of the wedge and of the planar block with a bench of 25 m are those of the program of reference on the same
model: slope 65/180 of 30 m, upper face 5/180, 26 kN/m³, φ 25°; wedge 45/135 and 48/225 (c 23.6 kPa) with a crack 70/165
at 6 m; plane 38/180 (c 64.6 kPa), 60 m long, with a crack 75/180 at 6 m.
"""

import math
from dataclasses import replace

import numpy as np
from ogr_coreblock.geometry import block
from test_drawn_block import PROJECT, _dimension, _rows

from ogr_suprablock.core.planar.geometry import PlanarShape, planar_blocks
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Slope, SlopeFace, TensionCrack, UpperFace
from ogr_suprablock.core.wedge.geometry import WedgeShape, tetrahedral, upward


def _slope(bench=None, length=None, crack=(70.0, 165.0, 6.0), minimum=None):
    """``bench`` and ``length`` None: automatic."""

    tension = TensionCrack() if crack is None else TensionCrack(True, *crack)
    if minimum is not None:
        tension = replace(tension, use_minimum_area=True, minimum_area=minimum)
    return Slope(face=SlopeFace(65.0, 180.0, 30.0, False, length is None, length or 25.0),
                 upper_face=UpperFace(5.0, 180.0, bench is None, bench or 7.5), tension_crack=tension)


def _wedge(slope):
    shape = tetrahedral(slope, slope_geometry(slope), 1, 2, upward(45.0, 135.0), upward(48.0, 225.0))
    assert isinstance(shape, WedgeShape), shape
    return shape


def _planar(slope, dip=38.0, direction=180.0):
    [shape] = planar_blocks(slope, slope_geometry(slope), [(1, dip, direction)])
    assert isinstance(shape, PlanarShape), shape
    return shape


def _measured(slope, shape):
    """The volume, the backbreak and the extent along the crest of a shape."""

    result = block(shape.normals[None], shape.ds[None], shape.layout)
    points = result.vertices[0].reshape(-1, 3)
    points = points[np.isfinite(points).all(axis=1)] - np.asarray(slope.origin, dtype=float)
    geometry = slope_geometry(slope)
    back, crest = np.asarray(geometry.back_vector), np.asarray(geometry.crest)
    return float(result.volume[0]), float((points @ back).max()), float(np.ptp(points @ crest))


def _cut_wedge(bench=None, length=None, crack=(70.0, 165.0, 6.0)):
    slope = _slope(bench, length, crack)
    shape = _wedge(slope)
    return shape, *_measured(slope, shape)


def test_rf1_a_wedge_the_crack_leaves_inside_the_bench_width_is_not_scaled():
    """5629.17 m³ with a bench of 200 m and of 25 m, though the wedge without crack reaches beyond 25 m."""

    for bench in (200.0, 25.0):
        shape, volume, rear, _ = _cut_wedge(bench)
        assert shape.crack and shape.scale == 1.0 and shape.governs == "" and rear < bench
        assert abs(volume - 5629.17) < 0.005
    assert _wedge(_slope(25.0, crack=None)).governs == "bench_width"


def test_rf2_the_wedge_that_does_not_fit_is_reduced_with_its_crack():
    """The volumes of the program of reference with benches of 14, 10 and 7 m."""

    for bench, expected in ((14.0, 5128.09), (10.0, 1868.84), (7.0, 641.01)):
        shape, volume, rear, _ = _cut_wedge(bench)
        assert shape.crack and shape.governs == "bench_width" and abs(rear - bench) < 1e-9
        assert abs(volume - expected) < 0.005, (bench, volume)
        assert abs(shape.height - 30.0 * shape.scale) < 1e-9


def test_rf1_the_length_goes_before_the_crack():
    """The wedge 45/125 and 70/225 of a slope 50/180 of 60 m, 25 m long, with a vertical crack at 5 m: 583.06 m³ in the
    program of reference. With the length and the bench width, the bench width measures what the crack has left."""

    def volume_of(bench, direction=180.0):
        slope = Slope(face=SlopeFace(50.0, 180.0, 60.0, False, False, 25.0),
                      upper_face=UpperFace(10.0, 180.0, bench is None, bench or 7.5),
                      tension_crack=TensionCrack(True, 90.0, direction, 5.0))
        shape = tetrahedral(slope, slope_geometry(slope), 1, 2, upward(45.0, 125.0), upward(70.0, 225.0))
        assert isinstance(shape, WedgeShape) and shape.crack
        return shape, *_measured(slope, shape)

    shape, volume, rear, _ = volume_of(None)
    assert shape.governs == "length" and abs(volume - 583.06) < 0.005
    fits, same, _, _ = volume_of(rear + 0.01)
    assert fits.governs == "length" and same == volume
    shape, volume, rear, _ = volume_of(None, 170.0)  # a crack that goes farther back at joint 2
    small, reduced, reach, _ = volume_of(0.95 * rear, 170.0)
    assert small.governs == "bench_width" and abs(reach - 0.95 * rear) < 1e-9
    assert abs(reduced - 0.95 ** 3 * volume) <= 1e-9 * volume and abs(small.scale - 0.95 * shape.scale) < 1e-12


def test_rf2_a_crack_farther_than_the_bench_width_reduces_the_block_with_it():
    """Decided on 2026-12-25: the block the crack cuts, reduced until it fits. By similarity, the wedge has the cube of
    the ratio of its volume and the planar block, whose length stays, the square."""

    for shape_of, power in ((_wedge, 3), (_planar, 2)):
        free = _slope(None, 60.0, (90.0, 180.0, 16.0))
        volume, rear, _ = _measured(free, shape_of(free))
        slope = _slope(10.0, 60.0, (90.0, 180.0, 16.0))
        shape = shape_of(slope)
        reduced, reach, _ = _measured(slope, shape)
        assert shape.crack and not shape.crack_outside and abs(reach - 10.0) < 1e-7
        assert abs(reduced - volume * (10.0 / rear) ** power) <= 1e-7 * volume


def test_rf2_the_block_does_not_jump_where_the_bench_width_passes_the_crack_nor_where_the_crack_leaves_it():
    """The planar block with the crack at 6 m went from 11 860 to 621 m³ between benches of 6.01 and 5.99 m."""

    for shape_of in (_wedge, _planar):
        above, below = (_slope(b, 60.0, (75.0, 180.0, 6.0)) for b in (6.001, 5.999))
        first, second = (_measured(s, shape_of(s))[0] for s in (above, below))
        assert 0.0 <= first - second < 2e-3 * first
        free = _slope(None, 60.0, None)
        reach = _measured(free, shape_of(free))[1]
        if shape_of is _wedge:  # its distance goes along the trace of joint 1 on the upper face
            geometry = slope_geometry(free)
            trace = np.cross(geometry.upper_normal, upward(45.0, 135.0))
            reach /= abs(float(trace @ np.asarray(geometry.back_vector))) / float(np.linalg.norm(trace))
        inside, plain = _slope(10.0, 60.0, (90.0, 180.0, reach - 1e-3)), _slope(10.0, 60.0, None)
        shape = shape_of(inside)
        assert shape.crack and abs(_measured(inside, shape)[0] / _measured(plain, shape_of(plain))[0] - 1.0) < 1e-3


def test_rf3_a_crack_that_does_not_reach_the_block_before_the_bench_width_leaves_it_whole():
    """The block without crack, to the last digit, and it says so (review R01-34)."""

    for shape_of in (_wedge, _planar):
        plain = shape_of(_slope(10.0, 60.0, None))
        shape = shape_of(_slope(10.0, 60.0, (90.0, 180.0, 60.0)))
        assert shape.crack_outside and not shape.crack and np.array_equal(shape.ds, plain.ds)


def test_rf1_a_planar_block_the_crack_leaves_inside_the_bench_width_is_not_moved():
    """11 860.0 m³ and its whole height with a bench of 25 m, as with one of 200 m."""

    for bench in (200.0, 25.0):
        slope = _slope(bench, 60.0, (75.0, 180.0, 6.0))
        shape = _planar(slope)
        volume, rear, _ = _measured(slope, shape)
        assert shape.crack and shape.scaled_by == "" and shape.scale == 1.0 and abs(rear - 6.0) < 1e-9
        assert abs(volume - 11860.005) < 0.0005


def test_rf2_with_an_oblique_crack_or_plane_the_planar_block_fits_the_bench_width():
    for bench, crack, plane in ((15.0, (75.0, 170.0, 12.0), (38.0, 180.0)), (13.0, (75.0, 184.0, 12.0), (38.0, 188.0)),
                                (15.0, (75.0, 190.0, 12.0), (38.0, 172.0))):
        slope = _slope(bench, 60.0, crack)
        shape = _planar(slope, *plane)
        _, rear, extent = _measured(slope, shape)
        free = _slope(None, 60.0, crack)
        assert _measured(free, _planar(free, *plane))[1] > slope.upper_face.bench_width  # it would not fit
        assert shape.crack and shape.scaled_by == "bench_width" and abs(extent - 60.0) < 1e-9
        assert abs(rear - slope.upper_face.bench_width) < 1e-7


def test_rf3_the_minimum_area_is_that_of_the_crack_that_cuts_the_block():
    """The vertical crack at 7.9 m, with a bench width of 8 m, of a plane of 38° that reaches b behind the crest under a
    face of 5°."""

    free = _slope(None, 60.0, None)
    rear = _measured(free, _planar(free))[1]
    area = (rear - 7.9) * (math.tan(math.radians(38.0)) - math.tan(math.radians(5.0))) * 60.0
    plain = _planar(_slope(8.0, 60.0, None))
    ignored = _planar(_slope(8.0, 60.0, (90.0, 180.0, 7.9), minimum=area * 1.001))
    assert not ignored.crack and np.array_equal(ignored.ds, plain.ds)
    assert _planar(_slope(8.0, 60.0, (90.0, 180.0, 7.9), minimum=area * 0.999)).crack


def test_rf4_the_dimension_of_the_crack_is_where_the_reduced_crack_is():
    """A crack that strikes 5° from the crest, 25 m long: 6.7 m at the origin, 7.8 m at its end, with a bench of 7.5 m."""

    from ogr_suprablock.core.views.section2d import block_section

    slope = replace(PROJECT.section("slope"), tension_crack=TensionCrack(True, 90.0, 180.0, 6.7),
                    upper_face=replace(PROJECT.section("slope").upper_face, use_default_bench_width=False,
                                       bench_width=7.5))
    project = PROJECT.with_section("slope", slope)
    _, rows = _rows(project, "planar")
    rows = [r for r in rows if r["tension_crack"]]
    assert rows
    for row in rows:
        value = _dimension(block_section(project, "planar", row), "Distance to Crest").value
        assert row["scaled_by"] == "bench_width" and abs(row["backbreak"] - 7.5) < 1e-8
        # the end of the crack stays 12.5 tan 5° behind its middle: only the distance is reduced
        assert abs(value - (7.5 - 12.5 * math.tan(math.radians(5.0)))) < 1e-7
        assert abs(value - 6.7 * row["crack_scale"]) < 1e-12
