# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Review R01-21: the tension crack of the wedge with a basal joint.

The crack is placed as the theory manual of the basal joint wedge types of the program of reference says (§2): from
the point where the basal joint and joint 1 meet on the slope face, up the face along its line of greatest slope to
the crest, and from there its distance perpendicular to the crest, back over the upper face (RF-1). The wedge is the
largest that fits in the slope and whose slope face the crack does not cross (RF-2). The numbers are external (rule
1): two models of the program of reference (a slope 65/185 of 20 m and 40 m long, upper face 12/185 with a bench of
15 m, joints 45/125 and 70/225 with c = 5 kPa and φ = 32°, crack 70/165 at 3 m, basal joint 10/185 or 25/185), the
same wedge rebuilt here by hand with the rule of the theory manual, and the volume by an integration of its own
(every triple of planes, the convex hull of SciPy).
"""

from __future__ import annotations

import itertools
from dataclasses import replace

import numpy as np
from ogr_coreblock.geometry import BlockLayout, FaceKind, block
from scipy.spatial import ConvexHull

from ogr_suprablock.core.joints.model import JointProperty, Orientation, default_joints, with_family
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Slope, TensionCrack
from ogr_suprablock.core.slope.section import with_group
from ogr_suprablock.core.water.model import CUSTOM_PRESSURE, CrackWater, Groundwater, Water
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results
from ogr_suprablock.core.wedge.basal import basal_wedge
from ogr_suprablock.core.wedge.geometry import CRACK, FACE, upward

BASAL = WedgeOptions(block_shape="basal_joint")
CRACK_AT_3 = TensionCrack(True, 70.0, 165.0, 3.0)
#: what the program of reference gives for each basal joint (its batch results, double precision): FS, volume (m³),
#: wedge height (m), areas of joint 1, joint 2, slope face and upper face (m²), backbreak (m)
REFERENCE = {10.0: (3.68589992036207, 1733.09730830686, 8.354, 26.3814860478734, 145.699489362976, 334.20733276095,
                    227.664428572655, 11.1341170247596),
             25.0: (1.42892621688329, 1438.45361483644, 8.354, 22.2276817774083, 109.698176809502, 334.20733276095,
                    227.664428572655, 11.1341170247596)}


def _slope(crack=CRACK_AT_3):
    slope = with_group(with_group(Slope(), "face", dip=65.0, dip_direction=185.0, height=20.0,
                                  use_default_length=False, length=40.0),
                       "upper_face", dip=12.0, dip_direction=185.0, use_default_bench_width=False, bench_width=15.0)
    return replace(slope, tension_crack=crack)


def _joints(basal_dip, first=(45.0, 125.0)):
    joints = with_family(default_joints(), 0, orientations=(Orientation(*first, "p1"), Orientation(70.0, 225.0, "p1")))
    prop = joints.properties[0]
    prop = replace(prop, parameters={**prop.parameters, "mohr_coulomb": (5.0, 32.0, 0.0)})
    return replace(joints, properties=(prop,),
                   basal=replace(joints.basal_set(), orientations=(Orientation(basal_dip, 185.0, "p1"),)))


def _wedge(basal_dip, slope=None, options=BASAL):
    """The largest wedge of joints 1 and 2, which is that of the program of reference in these models: since review R03-03
    the pair gives one of each block code."""

    data = wedge_results(slope or _slope(), _joints(basal_dip), options)
    return max((w for w in data["wedges"] if w["joints"] == [1, 2]), key=lambda w: w["volume"])


def _shape(basal_dip, slope=None):
    slope = slope or _slope()
    return basal_wedge(slope, slope_geometry(slope), 1, 2, 1, upward(45.0, 125.0), upward(70.0, 225.0),
                       upward(basal_dip, 185.0), False)


def _vertices(normals, ds):
    """The vertices of the convex block nᵢ · x ≤ dᵢ, from every triple of its planes (independent of OGR-CoreBlock)."""

    points = []
    for i, j, k in itertools.combinations(range(len(ds)), 3):
        matrix = normals[[i, j, k]]
        if abs(np.linalg.det(matrix)) < 1e-12:
            continue
        point = np.linalg.solve(matrix, ds[[i, j, k]])
        if (normals @ point <= ds + 1e-7).all():
            points.append(point)
    return np.array(points)


def _measures(points):
    """Depth under the crest, distance behind it and extent along it (the crest horizontal, along 95/275)."""

    crest = np.array([np.sin(np.radians(95.0)), np.cos(np.radians(95.0)), 0.0])
    back = np.array([np.sin(np.radians(5.0)), np.cos(np.radians(5.0)), 0.0])
    return float(-points[:, 2].min()), float((points @ back).max()), float(np.ptp(points @ crest))


def _by_hand(basal_dip, depth, distance=3.0):
    """The wedge of the program of reference built by hand: the traces of joints 1 and 2 on the crest 40 m apart (the
    length), the basal joint through the slope face ``depth`` under the crest, the crack placed by the rule of the
    theory manual, its ``distance`` over the upper face. Normals and terms with the roles joint 1, joint 2, basal,
    face, upper face, crack."""

    face, upper = upward(65.0, 185.0), upward(12.0, 185.0)
    n1, n2, nb, nc = upward(45.0, 125.0), upward(70.0, 225.0), upward(basal_dip, 185.0), upward(70.0, 165.0)
    crest = np.cross(face, upper)
    crest /= np.linalg.norm(crest)
    up = np.array([0.0, 0.0, 1.0]) - face[2] * face
    up /= np.linalg.norm(up)
    over = np.cross(crest, upper)
    over /= np.linalg.norm(over)
    over = over if over[1] > 0.0 else -over  # back over the upper face (the slope faces 185°)

    def trace(n):
        t = np.cross(face, n)
        return t / t[2]  # up the face, one metre in height

    t1, t2 = trace(n1), trace(n2)
    lowest = 40.0 / abs((t1 - t2) @ crest)  # how deep joints 1 and 2 meet on the face for traces 40 m apart
    meet = -lowest / up[2] * up
    on_basal = -depth / up[2] * up
    inside = -0.5 * depth / up[2] * up + 0.5 * ((t1 + t2) * lowest) @ crest * crest
    signs = [1.0 if n @ (inside - meet) < 0.0 else -1.0 for n in (n1, n2)]
    pb = np.linalg.solve(np.array([n1, nb, face]), [n1 @ meet, nb @ on_basal, 0.0])
    c = pb + (-(upper @ pb) / (upper @ up)) * up
    q = c + distance * over
    nc = nc if nc @ (pb - q) < 0.0 else -nc
    normals = np.array([signs[0] * n1, signs[1] * n2, -nb, face, upper, nc])
    ds = np.array([signs[0] * n1 @ meet, signs[1] * n2 @ meet, -nb @ on_basal, 0.0, 0.0, nc @ q])
    return normals, ds


_LAYOUT = BlockLayout((FaceKind.JOINT,) * 3 + (FaceKind.FREE, FaceKind.FREE, FaceKind.CLIP))


# ------------------------------------------------------------ T1: the rule of the theory manual


def test_the_wedge_of_the_reference_rebuilt_with_the_rule_of_the_theory_manual():
    """RF-1: the wedge of the program of reference (basal joint 10°, wedge height 8.354 m) built by hand with the crack
    3 m over the upper face from the crest above the point of joint 1 and the basal joint: its volume, areas and
    backbreak to 1e-6. Measured horizontally instead, the volume is off by 0.7 %: that is not the rule."""

    _, volume, _, a1, a2, af, au, rear = REFERENCE[10.0]
    normals, ds = _by_hand(10.0, 8.354)
    result = block(normals[None], ds[None], _LAYOUT)
    assert abs(result.volume[0] - volume) <= 1e-6 * volume, result.volume[0]
    for got, expected in zip(result.face_area[0, [0, 1, 3, 4]], (a1, a2, af, au)):
        assert abs(got - expected) <= 1e-6 * expected, (got, expected)
    assert abs(_measures(_vertices(normals, ds))[1] - rear) <= 1e-6 * rear
    assert abs(ConvexHull(_vertices(normals, ds)).volume - volume) <= 1e-6 * volume
    horizontal = _by_hand(10.0, 8.354, distance=3.0 / np.cos(np.radians(12.0)))
    assert block(horizontal[0][None], horizontal[1][None], _LAYOUT).volume[0] > 1.005 * volume


# ------------------------------------------------------------ T2: the largest wedge whose slope face the crack does not cross


def test_the_basal_wedge_with_a_crack_is_that_of_the_reference():
    """RF-1, RF-2: both models of the program of reference. It stops a little earlier (the crack crosses the slope
    face from 8.3554 m down; it gives 8.354): the volumes to 0.02 %, the factors of safety to 1e-3. The block slides on
    the basal joint, never on the crack (the theory manual, §3)."""

    for dip, (fs, volume, height, a1, a2, af, au, rear) in REFERENCE.items():
        wedge = _wedge(dip)
        assert wedge["tension_crack"] and not wedge["crack_outside"] and wedge["areas"]["tension_crack"] > 100.0
        assert abs(wedge["volume"] - volume) <= 2e-4 * volume, (dip, wedge["volume"])
        assert abs(wedge["fs"] - fs) <= 1e-3, (dip, wedge["fs"])
        assert abs(wedge["height"] - height) <= 2e-3 and abs(wedge["backbreak"] - rear) <= 1e-3
        for role, expected in (("joint_1", a1), ("joint_2", a2), ("face", af), ("upper_face", au)):
            assert abs(wedge["areas"][role] - expected) <= 2e-4 * expected, (dip, role)
        assert wedge["sliding_on"] == ["basal"] and wedge["scaled_by"] == "length"


def test_the_crack_goes_through_its_point_does_not_cross_the_slope_face_and_the_wedge_is_the_largest():
    """RF-1, RF-2: the crack of the wedge found goes through the point the theory manual gives for it, rebuilt here
    from the joints of the wedge; it does not cross the slope face; the wedge fits; it holds at least the wedge of the
    program of reference (which is admissible) and little more; and a little deeper by hand the crack crosses the face."""

    shape = _shape(10.0)
    roles = shape.roles
    normals, ds = shape.normals, shape.ds
    n1, nb, face, upper = (normals[roles.index(r)] for r in ("joint_1", "basal", FACE, "upper_face"))
    pb = np.linalg.solve(np.array([n1, nb, face]), ds[[roles.index("joint_1"), roles.index("basal"), roles.index(FACE)]])
    up = np.array([0.0, 0.0, 1.0]) - face[2] * face / (face @ face)
    c = pb + ((ds[roles.index("upper_face")] - upper @ pb) / (upper @ up)) * up
    over = np.array([np.sin(np.radians(5.0)), np.cos(np.radians(5.0)), np.tan(np.radians(12.0))])
    q = c + 3.0 * over / np.linalg.norm(over)
    crack = roles.index(CRACK)
    assert abs(normals[crack] @ q - ds[crack]) <= 1e-9
    result = block(shape.normals[None], shape.ds[None], shape.layout)
    assert result.edge_length[0, crack, roles.index(FACE)] <= 1e-6
    depth, rear, extent = _measures(_vertices(normals, ds))
    assert depth <= 20.0 + 1e-9 and rear <= 15.0 + 1e-9 and abs(extent - 40.0) <= 1e-6
    reference = REFERENCE[10.0][1]
    assert reference <= result.volume[0] <= 1.0002 * reference
    deeper = _by_hand(10.0, 8.36)
    assert block(deeper[0][None], deeper[1][None], _LAYOUT).edge_length[0, 5, 3] > 1e-3


def test_its_volume_is_that_of_an_independent_integration():
    """RF-2: the vertices of every triple of its planes and their convex hull (SciPy), to 1e-8 (where the crack meets
    the crest two vertices are almost one)."""

    for dip in REFERENCE:
        shape = _shape(dip)
        volume = block(shape.normals[None], shape.ds[None], shape.layout).volume[0]
        assert abs(ConvexHull(_vertices(shape.normals, shape.ds)).volume - volume) <= 1e-8 * volume


def test_joint_1_parallel_to_the_basal_joint_leaves_no_point_for_the_crack():
    """RF-4: joint 1 10/185 as the basal joint, or 50/185, which meets it in a line along the slope face: there is no
    point where they meet on the face, and the crack cannot be placed."""

    for first in ((10.0, 185.0), (50.0, 185.0)):
        data = wedge_results(_slope(), _joints(10.0, first=first), BASAL)
        assert not any(w["joints"] == [1, 2] for w in data["wedges"]), first
        reason = next(s["reason"] for s in data["skipped"] if s["joints"] == [1, 2])
        assert reason["code"] == "wedge.basal_crack_no_point", (first, reason)



def test_every_basal_wedge_with_a_crack_fits_and_its_crack_does_not_cross_its_slope_face():
    """RF-2 over the default project (basal joint 40/180, crack 70/165 at 3 m): each wedge fits in H, B and L, by its
    own vertices, and its crack, when it has one, does not cross its slope face."""

    slope = replace(Slope(), tension_crack=CRACK_AT_3)
    geometry = slope_geometry(slope)
    normals = [upward(o.dip, o.dip_direction) for o in default_joints().families[0].orientations]
    data = wedge_results(slope, default_joints(), BASAL)
    assert data["wedges"]
    for wedge in data["wedges"]:
        first, second = wedge["joints"]
        shape = basal_wedge(slope, geometry, first, second, 1, normals[first - 1], normals[second - 1],
                            upward(40.0, 180.0), False, wedge["block_codes"][0][1])
        points = _vertices(shape.normals, shape.ds)
        volume = ConvexHull(points).volume
        assert abs(volume - wedge["volume"]) <= 1e-6 * volume, (wedge["joints"], wedge["block_codes"])
        crest, back = np.array(geometry.crest), np.array(geometry.back_vector)
        along = points @ crest
        assert (along * crest[2] - points[:, 2]).max() <= 15.0 + 1e-6 and (points @ back).max() <= 7.5 + 1e-6
        assert np.ptp(along) <= 25.0 + 1e-6, wedge["joints"]
        if CRACK in shape.roles:
            result = block(shape.normals[None], shape.ds[None], shape.layout)
            assert result.edge_length[0, shape.index(CRACK), shape.index(FACE)] <= 1e-6, wedge["joints"]


# ------------------------------------------------------------ T3: the crack that does not reach, the minimum area, the water


def test_a_crack_far_behind_leaves_the_basal_wedge_without_it_and_says_so():
    """RF-3 (review R01-34, RF-1, RF-2): the crack 100 m behind the crest does not reach the wedge, which is the one
    without crack to the last digit, with its warning."""

    without = _wedge(10.0, _slope(TensionCrack()))
    far = _wedge(10.0, _slope(replace(CRACK_AT_3, distance=100.0)))
    assert far["crack_outside"] and not far["tension_crack"] and far["areas"]["tension_crack"] == 0.0
    assert abs(far["volume"] - without["volume"]) <= 1e-9 * without["volume"] and far["fs"] == without["fs"]
    assert not without["crack_outside"]


def test_the_minimum_area_of_the_crack_moves_the_number():
    """RF-3 and rule 7: a minimum under the area of the crack (223.6 m²) keeps it; one over it computes the wedge as if
    there were no crack, as the help of the program of reference says."""

    cracked = _wedge(10.0)
    area = cracked["areas"]["tension_crack"]
    kept = _wedge(10.0, _slope(replace(CRACK_AT_3, use_minimum_area=True, minimum_area=0.5 * area)))
    ignored = _wedge(10.0, _slope(replace(CRACK_AT_3, use_minimum_area=True, minimum_area=2.0 * area)))
    without = _wedge(10.0, _slope(TensionCrack()))
    assert kept["tension_crack"] and kept["volume"] == cracked["volume"] and kept["fs"] == cracked["fs"]
    assert not ignored["tension_crack"] and not ignored["crack_outside"]
    assert ignored["volume"] == without["volume"] and ignored["fs"] == without["fs"] != cracked["fs"]


def test_the_water_of_the_crack_pushes_the_basal_wedge():
    """RF-1: a custom pressure of 20 kPa in the crack alone gives a force p · A on it and lowers the factor of safety;
    the joints keep none (their pressure is 0)."""

    dry = _wedge(10.0)
    water = Water(groundwater=Groundwater(CUSTOM_PRESSURE), tension_crack=CrackWater(True, 20.0))
    wet = _wedge(10.0, options=WedgeOptions(block_shape="basal_joint", water=water))
    area = wet["areas"]["tension_crack"]
    assert abs(area - dry["areas"]["tension_crack"]) <= 1e-9 * area
    assert abs(wet["water"]["tension_crack"] - 20.0 * area) <= 1e-9 * 20.0 * area
    assert abs(wet["water"]["tension_crack_pressure"] - 20.0) <= 1e-9
    assert all(face["water_force"] == 0.0 for face in wet["faces"])
    assert wet["fs"] < dry["fs"] and wet["sliding_on"] == ["basal"]


# ------------------------------------------------------------ T4: the basal joint at 30° (the open question of the review)


def test_the_basal_wedge_at_30_degrees_fits_and_is_larger_than_the_one_of_the_reference():
    """Without crack, basal joint 30/185: the program of reference keeps the wedge where joints 1 and 2 meet (1108.39
    m³, FS 1.192); the wedge found here is another shape (the basal joint from the slope face to the upper face, joints
    1 and 2 not meeting) that fits, by its own vertices, and is larger: the largest is this one (spec 004, decision 5)."""

    slope = _slope(TensionCrack())
    shape = _shape(30.0, slope)
    points = _vertices(shape.normals, shape.ds)
    depth, rear, extent = _measures(points)
    assert depth <= 20.0 + 1e-9 and rear <= 15.0 + 1e-6 and extent <= 40.0 + 1e-6
    volume = ConvexHull(points).volume
    assert volume > 1.4 * 1108.38978936757
    wedge = _wedge(30.0, slope)
    assert abs(wedge["volume"] - volume) <= 1e-9 * volume and wedge["intersection"]["length"] == 0.0
