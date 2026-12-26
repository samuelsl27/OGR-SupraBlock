# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Spec 004, RF-6, RF-7: the wedge with a basal joint and the socket wedges.

No published case has a basal joint (decision 5 of the spec): the wedge is checked against cases built by
hand (rule 1). A prism of two vertical joints at ±45° to a vertical slope face, on a horizontal basal
joint, under a horizontal upper face: its plan is a right isosceles triangle with its apex d behind the
face (area d²), its height h, so V = d² h, with d ≤ B, 2d ≤ L and h ≤ H: the largest is
min(B, L/2)² · H. Since review R03-03 a pair gives every wedge it forms with the basal joint, one of each block code: where a
test is about the wedge of a pair, it is the largest of them, as before. Tolerance 1e-6 relative (the search refines the angle of the vertex of the joints to about 5e-8 rad).
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
from ogr_coreblock.geometry import block

from ogr_suprablock.core.joints.model import Orientation, default_joints, with_family
from ogr_suprablock.core.slope.model import Slope, TensionCrack
from ogr_suprablock.core.slope.section import with_group
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results
from ogr_suprablock.core.wedge.basal import basal_wedge
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.wedge.geometry import upward

BASAL = WedgeOptions(block_shape="basal_joint")
SOCKETS = WedgeOptions(block_shape="basal_joint", socket_wedges=True)


def _prism(length, bench, height=15.0):
    slope = with_group(with_group(Slope(), "face", dip=90.0, dip_direction=180.0, height=height, length=length),
                       "upper_face", dip=0.0, dip_direction=180.0, bench_width=bench)
    joints = with_family(default_joints(), 0, orientations=(Orientation(90.0, 135.0, "p1"),
                                                            Orientation(90.0, 225.0, "p1")))
    joints = replace(joints, basal=replace(joints.basal_set(), orientations=(Orientation(0.0, 0.0, "p1"),)))
    return slope, joints


def _largest(data) -> dict:
    """pair of joints → its largest wedge."""

    out = {}
    for wedge in sorted(data["wedges"], key=lambda w: w["volume"]):
        out[tuple(wedge["joints"])] = wedge
    return out


def test_the_prism_on_a_horizontal_basal_joint_is_the_largest_that_fits():
    for length, bench, governs in ((25.0, 7.5, "bench_width"), (10.0, 20.0, "length")):
        slope, joints = _prism(length, bench)
        [wedge] = wedge_results(slope, joints, BASAL)["wedges"]
        expected = min(bench, length / 2.0) ** 2 * 15.0
        assert abs(wedge["volume"] - expected) <= 1e-6 * expected, (length, bench, wedge["volume"])
        assert wedge["basal"] == 1 and wedge["joints"] == [1, 2] and wedge["socket"] is False
        assert abs(wedge["height"] - 15.0) < 1e-5 and wedge["scaled_by"] in (governs, "height")
        # on a horizontal basal joint the wedge cannot move
        assert wedge["mode"] == "stable" and wedge["areas"]["basal"] > 0.0


def test_every_basal_wedge_fits_in_the_slope_and_touches_a_limit():
    """The default project with its basal joint 40/180: every wedge within H, B and L, one of them reached."""

    slope, joints = Slope(), default_joints()
    geometry = slope_geometry(slope)
    origin, crest, back = (np.array(v, dtype=float) for v in (slope.origin, geometry.crest, geometry.back_vector))
    data = wedge_results(slope, joints, SOCKETS)
    # R03-03, RF-4: the wedges the basal joint does not touch are given without it
    assert data["wedges"] and all(w["basal"] == (1 if w["areas"].get("basal") else None) for w in data["wedges"])
    assert any(w["basal"] is None for w in data["wedges"]) and any(w["basal"] == 1 for w in data["wedges"])
    for wedge in data["wedges"]:
        first, second = wedge["joints"]
        normals = [upward(o.dip, o.dip_direction) for o in joints.families[0].orientations]
        assert wedge["block_codes"] and all(row == 1 for row, _ in wedge["block_codes"])
        shape = basal_wedge(slope, geometry, first, second, 1, normals[first - 1], normals[second - 1],
                            upward(40.0, 180.0), True, wedge["block_codes"][0][1])
        assert set(shape.codes) == {code for _, code in wedge["block_codes"]}
        result = block(shape.normals, shape.ds, shape.layout)
        points = result.vertices[0].reshape(-1, 3)
        points = points[np.isfinite(points).all(axis=1)]
        along = (points - origin) @ crest
        depth = (along * crest[2] - (points[:, 2] - origin[2])).max()
        rear, extent = ((points - origin) @ back).max(), along.max() - along.min()
        assert depth <= 15.0 + 1e-6 and rear <= 7.5 + 1e-6 and extent <= 25.0 + 1e-6
        assert max(depth / 15.0, rear / 7.5, extent / 25.0) > 1.0 - 1e-6, wedge["joints"]
        assert abs(result.volume[0] - wedge["volume"]) <= 1e-9 * wedge["volume"]


def test_the_socket_wedges_are_taken_only_when_asked():
    """RF-7 and rule 7: in the default project, joints 1 and 3 with the basal joint make a larger socket
    wedge; without the box the largest one that reaches the crest is taken."""

    with_sockets = _largest(wedge_results(Slope(), default_joints(), SOCKETS))
    every = wedge_results(Slope(), default_joints(), BASAL)
    without = _largest(every)
    assert with_sockets[(1, 3)]["socket"] is True and without[(1, 3)]["socket"] is False
    assert with_sockets[(1, 3)]["volume"] > without[(1, 3)]["volume"]
    assert not any(w["socket"] for w in every["wedges"])


def test_the_shape_of_the_block_moves_the_result():
    """Rule 7: with a basal joint the wedge of joints 1 and 2 of the default project rests on joint 1 and
    the basal joint and is larger."""

    wedge = wedge_results(Slope(), default_joints())["wedges"][0]
    basal = _largest(wedge_results(Slope(), default_joints(), BASAL))[(1, 2)]
    assert basal["volume"] > wedge["volume"] and basal["fs"] != wedge["fs"]
    assert "basal" in basal["sliding_on"] and basal["faces"][2]["role"] == "basal"


def test_a_basal_wedge_needs_the_length_and_the_bench_width():
    for slope, code in ((with_group(Slope(), "face", use_default_length=True), "wedge.basal_needs_limits"),
                        (with_group(Slope(), "upper_face", use_default_bench_width=True), "wedge.basal_needs_limits")):
        data = wedge_results(slope, default_joints(), BASAL)
        assert data["wedges"] == [] and data["reason"]["code"] == code
        assert {s["reason"]["code"] for s in data["skipped"]} == {code}
    # review R01-21: a tension crack is no longer refused (``test_wedge_basal_crack``)
    data = wedge_results(replace(Slope(), tension_crack=TensionCrack(True, 70.0, 165.0, 3.0)), default_joints(), BASAL)
    assert data["wedges"] and "wedge.basal_with_crack" not in {s["reason"]["code"] for s in data["skipped"]}


def test_each_orientation_of_the_basal_joint_set_is_tried_with_each_pair():
    joints = default_joints()
    joints = replace(joints, basal=replace(joints.basal_set(), orientations=(
        Orientation(40.0, 180.0, "p1"), Orientation(20.0, 170.0, "p1"))))
    data = wedge_results(Slope(), joints, BASAL)
    tried = {(tuple(w["joints"]), row) for w in data["wedges"] for row, _ in w["block_codes"]} | {
        (tuple(s["joints"]), s["basal"]) for s in data["skipped"]}
    assert tried == {(pair, row) for pair in ((1, 2), (1, 3), (1, 4), (2, 3), (2, 4), (3, 4)) for row in (1, 2)}
