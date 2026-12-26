# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Reviews R03-02 and R03-03: every wedge of a pair of joints with a basal joint, each the largest of its code.

External (rule 1): a search of its own at every 0.05° of the angle of the vertex of the joints (every triple of planes, the
volume of Lawrence 1991, the removability by linear programming: nothing of OGR-CoreBlock nor of the program); the prism of
vertical joints; the factors of safety and volumes of the program of reference (its batch results, double precision); an
independent calculation where that program gives one wedge of three; and the fifteen shapes of the theory manual of basal
joint wedge types of the program of reference."""

from __future__ import annotations

import itertools
import math
from dataclasses import replace

import numpy as np
from ogr_coreblock.geometry import block
from scipy.optimize import linprog

from ogr_suprablock.core.joints.model import Orientation, default_joints, with_family
from ogr_suprablock.core.messages import Said
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Slope, TensionCrack
from ogr_suprablock.core.slope.section import with_group
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results
from ogr_suprablock.core.wedge.basal import basal_wedges
from ogr_suprablock.core.wedge.geometry import upward

BASAL = WedgeOptions(block_shape="basal_joint")
#: slope and upper face (dip), joint 1, joint 2 and basal joint (dip, dip direction) of the random geometries of the review
#: whose largest wedge the search at every 5° missed; the slope faces 185°, H = 30 m, L = 60 m, bench 30 m
MISSED = (
    (57, 10, 53, 133, 81, 221, 43, 185), (79, 4, 61, 153, 71, 243, 66, 185), (56, 9, 52, 151, 70, 251, 48, 185),
    (67, 9, 47, 140, 79, 257, 30, 185), (58, 3, 53, 161, 80, 220, 51, 196), (74, 1, 45, 143, 43, 230, 41, 192),
    (60, 8, 60, 115, 71, 248, 39, 179), (72, 4, 81, 131, 46, 263, 62, 185), (58, 8, 46, 142, 70, 252, 37, 185),
    (57, 1, 69, 144, 46, 210, 50, 189), (71, 3, 74, 148, 68, 210, 57, 195), (62, 8, 51, 156, 73, 230, 44, 192),
    (72, 14, 75, 130, 44, 250, 57, 181), (76, 12, 57, 160, 52, 232, 46, 185), (66, 14, 53, 162, 70, 217, 61, 185),
    (78, 1, 44, 150, 43, 242, 17, 180), (70, 8, 45, 123, 68, 216, 39, 187), (67, 1, 66, 165, 41, 259, 55, 192),
    (65, 3, 48, 138, 63, 254, 40, 185), (55, 14, 78, 123, 44, 249, 28, 204), (68, 6, 52, 130, 76, 264, 58, 185),
    (79, 9, 50, 136, 47, 219, 47, 186), (67, 12, 40, 162, 49, 236, 34, 175), (78, 3, 43, 156, 46, 212, 41, 198),
    (74, 2, 41, 121, 48, 250, 33, 185), (55, 14, 42, 115, 77, 249, 19, 185), (70, 8, 69, 109, 82, 212, 56, 182),
    (56, 13, 81, 106, 42, 213, 38, 185), (59, 8, 60, 126, 77, 257, 47, 193), (68, 0, 70, 117, 56, 231, 43, 182))


def _slope(face, upper, height=30.0, length=60.0, bench=30.0, crack=None):
    slope = with_group(with_group(Slope(), "face", dip=float(face), dip_direction=185.0, height=height, length=length,
                                  use_default_length=False),
                       "upper_face", dip=float(upper), dip_direction=185.0, bench_width=bench,
                       use_default_bench_width=False)
    return slope if crack is None else replace(slope, tension_crack=TensionCrack(True, *map(float, crack)))


def _joints(first, second, *basal, cohesion=0.0):
    joints = with_family(default_joints(), 0, orientations=(Orientation(*map(float, first), "p1"),
                                                            Orientation(*map(float, second), "p1")))
    prop = joints.properties[0]
    prop = replace(prop, parameters={**prop.parameters, "mohr_coulomb": (cohesion, 35.0, 0.0)})
    return replace(joints, properties=(prop,), basal=replace(
        joints.basal_set(), orientations=tuple(Orientation(*map(float, b), "p1") for b in basal)))


def _shapes(slope, first, second, basal, sockets=False):
    found = basal_wedges(slope, slope_geometry(slope), 1, 2, 1, *(upward(*map(float, j)) for j in (first, second, basal)),
                         sockets)
    return [] if isinstance(found, Said) else found


def _volume(shape):
    return float(block(shape.normals[None], shape.ds[None], shape.layout).volume[0])


# ------------------------------------------------------------ the independent search


def _up(dip, direction):
    d, a = math.radians(dip), math.radians(direction)
    return np.array([math.sin(d) * math.sin(a), math.sin(d) * math.cos(a), math.cos(d)])


def _open(normals) -> bool:
    """Whether the cone N · x ≤ 0 has an interior."""

    found = linprog([0, 0, 0, -1], A_ub=np.c_[normals, np.ones(len(normals))], b_ub=np.zeros(len(normals)),
                    bounds=[(-1, 1)] * 3 + [(0, 1)])
    return -found.fun > 1e-9


def _removable(joints, free) -> dict:
    """The codes (joint 1 first; 0 above the joint) finite and removable (Goodman and Shi 1985) → outward normals."""

    out = {}
    for code, signs in enumerate(itertools.product((-1.0, 1.0), repeat=3)):
        outward = np.array(signs)[:, None] * joints
        if _open(outward) and not _open(np.vstack([outward, free])):
            out[code] = outward
    return out


def _polytopes(normals, terms):
    """The meeting points of every triple of planes of the blocks ``normals`` (m, 3) · x ≤ ``terms`` (k, m), which are
    vertices, and the volumes by the sum of Lawrence (1991) over the vertices."""

    triples = [t for t in itertools.combinations(range(len(normals)), 3) if abs(np.linalg.det(normals[list(t)])) > 1e-10]
    inverses = np.array([np.linalg.inv(normals[list(t)]) for t in triples])
    points = np.einsum("tij,ktj->kti", inverses, terms[:, np.array(triples)])
    size = np.abs(terms).max(axis=1)[:, None, None]
    vertex = (terms[:, None] - np.einsum("kti,mi->ktm", points, normals) >= -1e-9 * size).all(axis=2)
    c = np.array([0.3711, -0.7123, 0.5937])  # any direction parallel to no edge
    gamma = np.einsum("i,tij->tj", c, inverses)
    det = np.array([abs(np.linalg.det(normals[list(t)])) for t in triples])
    middle = np.where(vertex[..., None], points, 0.0).sum(1) / np.maximum(vertex.sum(1), 1)[:, None]
    parts = ((points - middle[:, None]) @ c) ** 3 / (6.0 * det * np.prod(gamma, axis=1))
    on = np.array([[i in t for t in triples] for i in range(len(normals))])
    faces = ((vertex[:, None] & on[None]).sum(2) >= 3).sum(1)
    simple = (vertex.sum(1) >= 4) & (2 * (faces - 2) == vertex.sum(1))  # a vertex twice, within the tolerance: left out
    return points, vertex, np.where(simple, np.abs(np.where(vertex, parts, 0.0).sum(axis=1)), 0.0), triples


def _search(case, step=0.05, height=30.0, length=60.0, bench=30.0) -> dict:
    """code → the volume of the largest wedge that fits and reaches the crest, at every ``step`` degrees."""

    face, upper = _up(case[0], 185.0), _up(case[1], 185.0)
    joints = np.array([_up(*case[2:4]), _up(*case[4:6]), _up(*case[6:8])])
    crest = np.cross(face, upper) / np.linalg.norm(np.cross(face, upper))
    back = -np.array([math.sin(math.radians(185.0)), math.cos(math.radians(185.0)), 0.0])
    theta = np.radians(np.arange(0.0, 360.0, step))
    apex = np.cos(theta)[:, None] * back + np.sin(theta)[:, None] * np.cross(crest, back)
    out = {}
    for code, outward in _removable(joints, np.array([face, upper])).items():
        points, vertex, volume, triples = _polytopes(np.vstack([outward, face, upper]),
                                                     np.c_[apex @ outward.T, np.zeros((len(theta), 2))])

        def most(values):
            return np.where(vertex, values, -np.inf).max(axis=1)

        along = points @ crest
        with np.errstate(all="ignore"):
            factor = np.min([height / np.maximum(most(along * crest[2] - points[..., 2]), 1e-12),
                             bench / np.maximum(most(points @ back), 1e-12),
                             length / np.maximum(most(along) + most(-along), 1e-12)], axis=0)
        on_crest = (vertex & np.array([3 in t and 4 in t for t in triples])).sum(axis=1) == 2
        volume = np.where(on_crest & (vertex.sum(1) >= 4), volume * factor ** 3, 0.0)
        if volume.max() > 0.0:
            out[code] = float(volume.max())
    return out


# ------------------------------------------------------------ R03-02: the largest wedge of each code


def test_no_wedge_is_smaller_than_that_of_an_independent_search_at_every_0_05_degrees():
    """R03-02, RF-1, on the geometries where the search at every 5° missed the largest: for each removable code, a volume
    not under that of the independent search by more than 0.1 %. It is over it where the largest is at a peak between two
    steps: that it fits is the next test."""

    for case in MISSED:
        shapes = _shapes(_slope(*case[:2]), case[2:4], case[4:6], case[6:8])
        given = {code: _volume(shape) for shape in shapes for code in shape.codes}
        wanted = _search(case)
        assert set(wanted) <= set(given), (case, given, wanted)
        for code, volume in wanted.items():
            assert given[code] >= volume * (1.0 - 1e-3), (case, code, given[code], volume)


def test_every_wedge_fits_and_its_volume_is_that_of_its_own_planes():
    for case in MISSED:
        for shape in _shapes(_slope(*case[:2]), case[2:4], case[4:6], case[6:8]):
            points, vertex, volume, _ = _polytopes(shape.normals, shape.ds[None])
            points = points[0][vertex[0]]
            crest = np.array([math.sin(math.radians(95.0)), math.cos(math.radians(95.0)), 0.0])
            back = np.array([math.sin(math.radians(5.0)), math.cos(math.radians(5.0)), 0.0])
            sizes = (-points[:, 2].min() / 30.0, (points @ back).max() / 30.0, np.ptp(points @ crest) / 60.0)
            assert max(sizes) <= 1.0 + 1e-6 and max(sizes) >= 1.0 - 1e-6, (case, shape.codes, sizes)
            if volume[0] > 0.0:
                assert abs(volume[0] - _volume(shape)) <= 1e-6 * volume[0], (case, shape.codes)


def test_the_wedges_of_the_reference_with_the_basal_joint_turned():
    """R03-02: the example of the program of reference with a basal joint (65/185 of 33 m, 66 m long, joints 45/125 and
    70/225, basal joint 44/183, 184.5 and 185): its factor of safety and its volume, those of the largest wedge. The search
    at every 5° gave another wedge, stable without limit, for the last two. The program of reference gives one wedge of a
    pair; the first two form also one of 113 and 7 m³ that slides on the basal joint, with tan 35° / tan 44°."""

    for direction, fs, volume in ((183.0, 0.866574493362185, 14721.0668486274),
                                  (184.5, 0.875695626225115, 15729.270366855),
                                  (185.0, 0.878815166685612, 16067.3036991499)):
        data = wedge_results(_slope(65, 12, 33.0, 66.0, 60.0), _joints((45, 125), (70, 225), (44, direction)), BASAL)
        largest = max(data["wedges"], key=lambda w: w["volume"])
        assert abs(largest["volume"] - volume) <= 1e-6 * volume, (direction, largest["volume"])
        assert abs(largest["fs"] - fs) <= 1e-9 * fs, (direction, largest["fs"])
        least = min(fs, math.tan(math.radians(35.0)) / math.tan(math.radians(44.0))) if direction < 185.0 else fs
        assert abs(data["min_fs"] - least) <= 1e-9 * least, (direction, data["min_fs"])


def test_with_a_tension_crack_no_wedge_is_smaller_than_one_that_fits():
    """R03-02, RF-2: against every wedge of a dense grid of the vertex of the joints (its angle at every 2° and its
    distance) that the crack, placed by hand with the rule of the theory manual, cuts without crossing its slope face; the
    volumes of the independent sum. In the last three, the wedge without crack of some code is not reached by its crack and
    a larger one, once cut, fits too."""

    compared = 0
    for case, crack in ((MISSED[0], (80, 185, 8)), (MISSED[5], (75, 170, 5)), (MISSED[12], (88, 200, 6)),
                        ((65, 12, 45, 125, 70, 225, 25, 185), (70, 165, 6)),
                        ((63, 3, 76, 130, 66, 231, 33, 174), (77.3, 214.5, 3.7)),
                        ((67, 5, 51, 160, 67, 244, 40, 203), (55.2, 211.5, 3.2)),
                        ((59, 8, 63, 126, 60, 224, 35, 192), (83.3, 189.6, 8.5))):
        shapes = _shapes(_slope(*case[:2], crack=crack), case[2:4], case[4:6], case[6:8])
        given = {code: (shape, _volume(shape)) for shape in shapes for code in shape.codes}
        for code, volume in _cracked_search(case, crack).items():
            found = given[code][1]
            compared += 1
            assert found >= volume * (1.0 - 1e-3), (case, code, found, volume)
    assert compared >= 15


def _cracked_search(case, crack) -> dict:
    face, upper = _up(case[0], 185.0), _up(case[1], 185.0)
    joints = np.array([_up(*case[2:4]), _up(*case[4:6]), _up(*case[6:8])])
    crest = np.cross(face, upper) / np.linalg.norm(np.cross(face, upper))
    back = -np.array([math.sin(math.radians(185.0)), math.cos(math.radians(185.0)), 0.0])
    normal = _up(*crack[:2])
    theta, size = np.meshgrid(np.radians(np.arange(0.0, 360.0, 2.0)), np.geomspace(0.5, 200.0, 160), indexing="ij")
    apex = (size.ravel()[:, None] * np.cos(theta.ravel())[:, None] * back
            + size.ravel()[:, None] * np.sin(theta.ravel())[:, None] * np.cross(crest, back))
    rows = len(apex)
    # the crack: from where joint 1 and the basal joint meet on the face, up it to the crest, and back over the upper face
    terms = np.c_[apex @ joints[0], apex @ joints[2], np.zeros(rows)]
    foot = np.linalg.solve(np.array([joints[0], joints[2], face]), terms.T).T
    rise = np.array([0.0, 0.0, 1.0]) - face[2] * face
    over = np.cross(crest, upper)
    over = over / np.linalg.norm(over) * np.sign(over @ back)
    point = foot + (-(foot @ upper) / (upper @ rise))[:, None] * rise + crack[2] * over
    side = np.where((foot - point) @ normal > 0.0, -1.0, 1.0)
    out = {}
    for code, outward in _removable(joints, np.array([face, upper])).items():
        best = 0.0
        for sign in (-1.0, 1.0):
            pick = side == sign
            normals = np.vstack([outward, face, upper, sign * normal])
            points, vertex, volume, triples = _polytopes(
                normals, np.c_[apex[pick] @ outward.T, np.zeros((pick.sum(), 2)), sign * (point[pick] @ normal)])
            along = points @ crest

            def most(values, vertex=vertex):
                return np.where(vertex, values, -np.inf).max(axis=1)

            fits = ((most(-points[..., 2]) <= 30.0) & (most(points @ back) <= 30.0)
                    & (most(along) + most(-along) <= 60.0))
            both = np.array([[3 in t and 4 in t, 3 in t and 5 in t] for t in triples])
            on_crest = (vertex & both[:, 0]).sum(axis=1) == 2
            crosses = (vertex & both[:, 1]).sum(axis=1) >= 2
            volume = np.where(fits & on_crest & ~crosses, volume, 0.0)
            best = max(best, float(volume.max(initial=0.0)))
        if best > 1.0:
            out[code] = best
    return out


# ------------------------------------------------------------ R03-03: all of them, and the least factor governs


def test_the_least_factor_is_that_of_the_reference():
    """R03-03, RF-1, RF-3: 57/185 with joints 53/133 and 81/221; 78/185; and two more, whose largest wedge is stable
    without limit or has a greater factor. The program of reference gives one wedge of each, with the least factor."""

    for case, fs, volume in (((57, 10, 53, 133, 81, 221, 43, 185), 0.77344144106311, 6837.1686725074),
                             ((78, 13, 50, 118, 51, 208, 61, 205), 0.821914656672062, None),
                             ((74, 1, 45, 143, 43, 230, 41, 192), 0.805496630454448, None),
                             ((66, 9, 74, 114, 49, 240, 53, 185), 0.527644226330434, 6576.94220895222)):
        data = wedge_results(_slope(*case[:2]), _joints(case[2:4], case[4:6], case[6:8]), BASAL)
        assert len(data["wedges"]) >= 2, case
        assert abs(data["min_fs"] - fs) <= 1e-9 * fs, (case, data["min_fs"])
        critical = next(w for w in data["wedges"] if w["id"] == data["critical"])
        assert critical["fs"] == min(w["fs"] for w in data["wedges"])
        largest = max(data["wedges"], key=lambda w: w["volume"])
        if case[0] != 74:  # there the critical one is the largest
            assert largest["fs"] > critical["fs"], case
        if volume is not None:
            assert abs(critical["volume"] - volume) <= 1e-6 * volume, (case, critical["volume"])


def test_the_three_wedges_an_independent_calculation_gives():
    """R03-03: 57/185, 1, joints 69/144 and 46/210, basal joint 50/189, where the program of reference gives only the
    wedge of 1.010: an independent calculation of the review (another optimizer, another equilibrium) gives 0.676 and 0.588
    too, all below 1.02."""

    data = wedge_results(_slope(57, 1), _joints((69, 144), (46, 210), (50, 189)), BASAL)
    factors = {round(w["fs"], 3) for w in data["wedges"]}
    assert {0.676, 0.588, 1.010} <= factors, factors
    assert abs(data["min_fs"] - 0.588) <= 5e-4


def test_the_rows_say_their_codes_and_their_shape_and_no_wedge_is_twice():
    """R03-03, RF-2, RF-4: the same pair and basal joint in several rows, each with its codes; in two of the models, one is
    the wedge of the two joints alone, that the basal joint does not touch: it is given without it, once, and is that of
    the tetrahedral analysis with the same limits."""

    for case in ((66, 9, 74, 114, 49, 240, 53, 185), (57, 1, 69, 144, 46, 210, 50, 189)):
        slope, joints = _slope(*case[:2]), _joints(case[2:4], case[4:6], case[6:8])
        data = wedge_results(slope, joints, BASAL)
        assert all(w["joints"] == [1, 2] for w in data["wedges"])
        codes = [tuple(c) for w in data["wedges"] for c in w["block_codes"]]
        assert len(codes) == len(set(codes)) and all(row == 1 for row, _ in codes)
        alone = [w for w in data["wedges"] if w["basal"] is None]
        assert len(alone) == 1 and alone[0]["form"] == "joints", case
        assert not any(f["role"] == "basal" for f in alone[0]["faces"]) and "basal" not in alone[0]["areas"]
        [tetrahedral] = wedge_results(slope, joints)["wedges"]
        assert abs(alone[0]["volume"] - tetrahedral["volume"]) <= 1e-6 * tetrahedral["volume"]
        assert abs(alone[0]["fs"] - tetrahedral["fs"]) <= 1e-9 * tetrahedral["fs"]
        assert {w["form"] for w in data["wedges"] if w["basal"] == 1} <= {"meet", "apart", "one_joint"}


def test_the_wedge_of_the_two_joints_is_given_once_for_all_the_basal_joints():
    """RF-4: two orientations of the basal joint set that do not touch the wedge of joints 1 and 2: one row, with the codes
    of both; the others keep theirs."""

    joints = _joints((74, 114), (49, 240), (53, 185), (54, 186))
    data = wedge_results(_slope(66, 9), joints, BASAL)
    alone = [w for w in data["wedges"] if w["basal"] is None]
    assert len(alone) == 1 and {row for row, _ in alone[0]["block_codes"]} == {1, 2}
    assert {w["basal"] for w in data["wedges"]} == {None, 1, 2}
    assert [w["id"] for w in data["wedges"]] == list(range(1, len(data["wedges"]) + 1))
    assert data["combinations"] == 2


def test_the_minimum_size_applies_to_every_wedge():
    """R03-03, RF-5: a minimum volume between two wedges of the same pair leaves out the smaller ones only."""

    slope, joints = _slope(74, 1), _joints((45, 143), (43, 230), (41, 192))
    every = wedge_results(slope, joints, BASAL)
    volumes = sorted(w["volume"] for w in every["wedges"])
    limit = 0.5 * (volumes[0] + volumes[1])
    data = wedge_results(slope, joints, replace(BASAL, minimum={"volume": limit}))
    assert len(data["wedges"]) == len(volumes) - 1 and len(data["excluded"]) == 1
    assert data["excluded"][0]["excluded_by"] == "minimum_size" and data["excluded"][0]["volume"] == volumes[0]


# ------------------------------------------------------------ the fifteen shapes

#: shape of the theory manual → slope face and upper face, joint 1, joint 2, basal joint, crack (dip, dip direction, distance)
FIFTEEN = {
    1: ((64, 1), (37, 162), (72, 262), (7, 190), None),
    2: ((84, 4), (41, 170), (82, 267), (39, 188), None),
    3: ((75, 18), (88, 144), (89, 256), (7, 204), None),
    4: ((60, 0), (70, 103), (63, 243), (29, 180), None),
    5: ((66, 7), (75, 106), (86, 245), (8, 214), (90, 174, 18)),
    6: ((80, 11), (79, 150), (72, 271), (48, 186), (61, 175, 19)),
    7: ((73, 3), (88, 95), (46, 251), (44, 157), (83, 176, 15)),
    8: ((58, 10), (40, 96), (61, 234), (8, 184), (84, 205, 15)),
    9: ((55, 2), (62, 233), (78, 120), (6, 214), (52, 215, 18)),
    10: ((82, 0), (65, 135), (43, 242), (5, 171), (76, 195, 17)),
    11: ((61, 7), (38, 173), (54, 261), (30, 205), (78, 162, 6)),
    12: ((59, 0), (41, 163), (38, 232), (30, 218), (87, 187, 18)),
    13: ((63, 11), (35, 98), (46, 271), (12, 209), (83, 205, 15)),
    14: ((62, 6), (45, 195), (42, 153), (60, 151), (76, 170, 10)),
    15: ((59, 27), (52, 191), (72, 270), (50, 139), (43, 225, 20)),
}


def _shape_of_the_manual(shape) -> int | None:
    """Which of the fifteen a wedge is, by which of its faces share an edge (two vertices of the independent sum)."""

    points, vertex, _, triples = _polytopes(shape.normals, shape.ds[None])
    roles = shape.roles
    size = float(np.ptp(points[0][vertex[0]], axis=0).max())
    shared: dict[frozenset, list] = {}
    for point, ok, triple in zip(points[0], vertex[0], triples):
        if ok:
            for pair in itertools.combinations(triple, 2):
                shared.setdefault(frozenset(roles[i] for i in pair), []).append(point)
    edges = {pair for pair, at in shared.items() if np.ptp(np.array(at), axis=0).max() > 1e-3 * size}

    def meet(a, b):
        return frozenset((a, b)) in edges

    present = {role for pair in edges for role in pair}
    if not {"joint_1", "joint_2", "basal", "face"} <= present:
        return None
    upper, socket = "upper_face" in present, not meet("face", "upper_face")
    if "tension_crack" not in present:
        return (2 if upper else 1) if socket else (3 if meet("joint_1", "joint_2") else 4)
    c1, c2, cb, cu = (meet("tension_crack", r) for r in ("joint_1", "joint_2", "basal", "upper_face"))
    if not socket:
        return {(True, True, True, True): 5, (True, False, True, True): 6, (False, True, True, True): 7,
                (True, True, False, True): 8, (True, True, True, False): 9}.get((c1, c2, cb, cu))
    if not upper:
        return 13 if c1 and c2 and cb else None
    u1, u2 = meet("joint_1", "upper_face"), meet("joint_2", "upper_face")
    if c1 and c2 and cb and cu:  # on the upper face it meets those that daylight there
        return {(True, True): 10, (True, False): 14, (False, True): 15}.get((u1, u2))
    return {(True, False, True, True): 11, (False, True, True, True): 12}.get((c1, c2, u1, u2)) if cu else None


def test_each_of_the_fifteen_shapes_comes_out_with_some_code():
    for number, (faces, first, second, basal, crack) in FIFTEEN.items():
        found = [_shape_of_the_manual(shape)
                 for shape in _shapes(_slope(*faces, crack=crack), first, second, basal, sockets=True)]
        assert number in found, (number, found)
