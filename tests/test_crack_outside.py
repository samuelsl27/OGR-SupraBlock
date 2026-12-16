# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-34: a tension crack that does not truncate a block at its rear.

A crack that does not go through the block (behind it, beside it, or through the air in front of it) leaves the block
whole, as if there were no crack (RF-1), and the result says so (RF-2); one through the block that leaves its whole
slope face behind it leaves no block (RF-3), nor one that crosses the slope face (RF-4). The numbers are external
(rule 1): the independent construction of the wedge of Hoek and Bray (1981, appendix 2) that ``test_wedge_geometry``
solves by hand, the closed section of the planar block (Hoek and Bray 1981, ch. 7; Sau Mau Ping, Hoek 2007, ch. 7),
and the tutorial 2 of planar sliding of the program of reference, done by hand in it (its published factors of
safety; the wedge of joints 1 and 2 it keeps, with the same volume and factor of safety, with the crack 10 m or more
behind the crest).
"""

from __future__ import annotations

import numpy as np

from dataclasses import replace

from ogr_coreblock.geometry import block

from ogr_suprablock.core.joints.model import Orientation, default_joints, with_family
from ogr_suprablock.core.messages import Said
from ogr_suprablock.core.planar.analysis import planar_results
from ogr_suprablock.core.planar.geometry import planar_blocks
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.sensitivity.sweep import Row, sweep
from ogr_suprablock.core.sensitivity.variables import Block
from ogr_suprablock.core.slope.crack import CUTS_FACE, NO_FRONT, NOT_REAR, OUTSIDE, crack_verdict
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Slope, SlopeFace, TensionCrack, UpperFace
from ogr_suprablock.core.wedge.analysis import wedge_results
from ogr_suprablock.core.wedge.geometry import tetrahedral, upward

#: a block seen with the crest along x and the slope facing −y: three vertices on the slope face, one behind the crest
_BLOCK = np.array([[0.0, 0.0, 0.0], [5.0, 0.0, 0.0], [0.0, -3.0, -5.0], [2.0, 6.0, 0.0]])
_ON_FACE = np.array([True, True, True, False])
_BACK = np.array([0.0, 1.0, 0.0])


def _verdict(normal, point, block=_BLOCK):
    return crack_verdict(block - np.asarray(point, dtype=float), np.asarray(normal, dtype=float), _BACK, _ON_FACE,
                         1e-9)


def test_a_crack_that_does_not_go_through_the_block_leaves_it_whole():
    """RF-1: behind the block, whichever way its normal is given; square to the crest beside it; touching its rear
    vertex; through the air in front of it, or through the crest flatter than the slope face (45°, the face 59°)."""

    assert _verdict((0.0, 1.0, 0.0), (0.0, 10.0, 0.0)) == OUTSIDE
    assert _verdict((0.0, -1.0, 0.0), (0.0, 10.0, 0.0)) == OUTSIDE
    assert _verdict((0.3, 1.0, 0.2), (0.0, 10.0, 0.0)) == OUTSIDE
    assert _verdict((1.0, 0.0, 0.0), (20.0, 0.0, 0.0)) == OUTSIDE
    assert _verdict((0.0, 1.0, 0.0), (0.0, 6.0, 0.0)) == OUTSIDE
    assert _verdict((0.0, 1.0, 0.0), (0.0, -10.0, 0.0)) == OUTSIDE
    assert _verdict((0.0, 1.0, -1.0), (0.0, 0.0, 0.0)) == OUTSIDE


def test_a_crack_through_the_slope_face_of_the_block_crosses_it():
    """RF-4: vertices of the slope face on both sides of the crack."""

    assert _verdict((1.0, 0.5, 0.0), (2.5, 0.0, 0.0)) == CUTS_FACE
    assert _verdict((-1.0, -0.5, 0.0), (2.5, 0.0, 0.0)) == CUTS_FACE


def test_a_crack_through_the_block_with_its_slope_face_behind_leaves_no_rock_in_front():
    """RF-3: the reverse of a truncation, the slope face behind the crack and the rest in front."""

    reverse = np.array([[0.0, 5.0, 0.0], [1.0, 5.0, 0.0], [0.0, 5.0, -1.0], [0.0, 0.0, 0.0]])
    assert _verdict((0.0, 1.0, 0.0), (0.0, 2.0, 0.0), reverse) == NO_FRONT
    assert _verdict((0.0, -1.0, 0.0), (0.0, 2.0, 0.0), reverse) == NO_FRONT


def test_a_truncation_at_the_rear_is_none_of_them():
    """The rear vertex alone behind the crack is what each failure admits; at the limit of its tolerance it is said as
    not truncating the rear."""

    assert _verdict((0.0, 1.0, 0.0), (0.0, 3.0, 0.0)) == NOT_REAR


# ------------------------------------------------------------ the wedge (spec 004, RF-8)

#: joints 1 and 2 of the default project
_J1, _J2 = (45.0, 125.0), (70.0, 225.0)


def _with_crack(slope, dip, direction, distance, minimum=None):
    return replace(slope, tension_crack=TensionCrack(True, dip, direction, distance, minimum is not None,
                                                     minimum or 0.01))


def _wedge(slope, j1=_J1, j2=_J2):
    return tetrahedral(slope, slope_geometry(slope), 1, 2, upward(*j1), upward(*j2))


def _volume(shape) -> float:
    result = block(shape.normals[None], shape.ds[None], shape.layout)
    assert result.valid[0]
    return float(result.volume[0])


def _hand_wedge(slope, j1=_J1, j2=_J2):
    """P = 0, C₁, C₂ and R of the maximum wedge by hand (Hoek and Bray 1981, appendix 2), as ``test_wedge_geometry``
    builds it: C₁ and C₂ on the traces of the joints on the slope face, H above P; R on both joints and the upper face
    through C₁."""

    geometry = slope_geometry(slope)
    face, upper = np.array(geometry.face_normal), np.array(geometry.upper_normal)
    n1, n2 = upward(*j1), upward(*j2)

    def top(n):
        trace = np.cross(face, n)
        trace = trace if trace[2] > 0 else -trace
        return trace * slope.face.height / trace[2]

    c1, c2 = top(n1), top(n2)
    rear = np.linalg.solve(np.array([n1, n2, upper]), np.array([0.0, 0.0, upper @ c1]))
    return np.zeros(3), c1, c2, rear


def test_a_crack_behind_the_wedge_leaves_the_wedge_without_crack():
    """RF-1: the default wedge (scaled by its bench width of 7.5 m to 245.604 m³, the volume of the program of
    reference) with the crack 20 m back, with the box of the minimum area or without it: the wedge without crack, to
    the last digit, and it says so."""

    plain = _wedge(Slope())
    for minimum in (None, 0.01, 1000.0):
        shape = _wedge(_with_crack(Slope(), 70.0, 165.0, 20.0, minimum))
        assert isinstance(shape, type(plain)) and shape.crack_outside and not shape.crack
        assert shape.roles == plain.roles and np.array_equal(shape.ds, plain.ds)
        assert abs(_volume(shape) - 245.604) < 0.001
    assert not plain.crack_outside and not _wedge(_with_crack(Slope(), 70.0, 165.0, 3.0)).crack_outside


def test_the_crack_of_the_maximum_wedge_beyond_its_rear_vertex_leaves_it_whole():
    """RF-1 against the construction by hand: without the bench width, a crack along the trace of joint 1 beyond R
    (|C₁R| + 0.5 m) leaves the tetrahedron of P, C₁, C₂ and R, |det(C₁, C₂, R)| / 6; one 0.5 m short of R cuts it."""

    slope = replace(Slope(), upper_face=replace(Slope().upper_face, use_default_bench_width=True))
    p, c1, c2, rear = _hand_wedge(slope)
    reach = float(np.linalg.norm(rear - c1))
    shape = _wedge(_with_crack(slope, 90.0, 185.0, reach + 0.5))
    assert shape.crack_outside and abs(_volume(shape) - abs(np.linalg.det(np.array([c1, c2, rear]))) / 6.0) \
        <= 1e-9 * _volume(shape)
    cut = _wedge(_with_crack(slope, 90.0, 185.0, reach - 0.5))
    assert cut.crack and not cut.crack_outside


def test_a_crack_through_the_slope_face_of_the_wedge_leaves_no_wedge():
    """RF-4: a vertical crack 3 m back along joint 1 that strikes 40° from the crest (90/45) cuts the edge of joint 1
    behind R and crosses the slope face, leaving C₁ and C₂ (built by hand) on each side of it: no block, and why. With
    the box of the minimum area ticked it is ignored, as before (an area of 0)."""

    slope = Slope()
    p, c1, c2, rear = _hand_wedge(slope)
    scale = _wedge(slope).scale
    c2, rear = c1 + scale * (c2 - c1), c1 + scale * (rear - c1)  # the wedge the bench width leaves, about C₁
    trace = (rear - c1) / np.linalg.norm(rear - c1)
    normal = upward(90.0, 45.0)
    sides = [float(normal @ (v - (c1 + 3.0 * trace))) for v in (c1, c2)]
    assert sides[0] * sides[1] < 0.0  # the crack goes between C₁ and C₂: it crosses the slope face
    said = _wedge(_with_crack(slope, 90.0, 45.0, 3.0))
    assert isinstance(said, Said) and said.code == "wedge.crack_cuts_face"
    assert said.english == ("Joints 1 and 2: no block is formed: the tension crack crosses the slope face of the "
                            "wedge; it must cut only its rear vertex")
    ignored = _wedge(_with_crack(slope, 90.0, 45.0, 3.0, minimum=0.01))
    assert not ignored.crack and not ignored.crack_outside and abs(_volume(ignored) - 245.604) < 0.001


def test_a_crack_through_the_crest_flatter_than_the_face_leaves_the_wedge_whole():
    """RF-1: a crack at the crest dipping 40° the way the face dips 65° goes through the air: the wedge without
    crack."""

    shape = _wedge(_with_crack(Slope(), 40.0, 185.0, 0.0))
    assert shape.crack_outside and abs(_volume(shape) - 245.604) < 0.001


# ------------------------------------------------------------ the planar block (spec 005, RF-4)

#: Sau Mau Ping (Hoek 2007, ch. 7): slope 50° of 60 m, horizontal upper face, plane 35°; per metre (1 m given: the
#: automatic length is 25 m since review R01-25)
_SAU_MAU_PING = Slope(face=SlopeFace(50.0, 180.0, 60.0, False, False, 1.0), upper_face=UpperFace(0.0, 180.0, True, 7.5))


def _planar(slope, dip=30.0, direction=185.0):
    [shape] = planar_blocks(slope, slope_geometry(slope), [(1, dip, direction)])
    return shape


def test_a_crack_behind_the_outcrop_of_the_plane_leaves_the_planar_block_without_crack():
    """RF-1: the plane of Sau Mau Ping meets the upper face H (cot ψp − cot ψf) = 35.35 m behind the crest; with the
    vertical crack 40 m back the block is the one without crack, W 28.6278 MN at 0.027 MN/m³ (Hoek 2007, ch. 7, as the
    verification manual of planar sliding computes it), and it says so; at 35 m it cuts the block."""

    outcrop = 60.0 * (1.0 / np.tan(np.radians(35.0)) - 1.0 / np.tan(np.radians(50.0)))
    assert abs(outcrop - 35.35) < 0.01
    shape = _planar(_with_crack(_SAU_MAU_PING, 90.0, 180.0, 40.0), 35.0, 180.0)
    assert shape.crack_outside and not shape.crack
    assert abs(0.027 * _volume(shape) - 28.6278) < 5e-5
    cut = _planar(_with_crack(_SAU_MAU_PING, 90.0, 180.0, 35.0), 35.0, 180.0)
    assert cut.crack and not cut.crack_outside and 0.027 * _volume(cut) < 28.6278


def test_a_crack_through_the_slope_face_of_the_planar_block_leaves_no_block():
    """RF-4: on the default slope (25 m long) a vertical crack 3 m back at the origin that strikes 20° from the crest
    (90/165) reaches the crest 3 / tan 20° = 8.2 m along it, inside the half length of 12.5 m: it crosses the slope
    face. No block, and why; with the box of the minimum area, ignored as before."""

    said = _planar(_with_crack(Slope(), 90.0, 165.0, 3.0))
    assert isinstance(said, Said) and said.code == "planar.crack_cuts_face"
    assert said.english == ("Joint 1: no block is formed: the tension crack crosses the slope face of the block; it "
                            "must cut only its rear")
    ignored = _planar(_with_crack(Slope(), 90.0, 165.0, 3.0, minimum=0.01))
    assert not ignored.crack and not ignored.crack_outside
    assert _planar(_with_crack(Slope(), 90.0, 185.0, 3.0)).crack  # parallel to the crest it truncates the rear


# ------------------------------------------------------------ the tutorial 2 of planar sliding (validation)

#: the slope of the tutorial: 50/180 of 60 m, upper face 10/180, 25 m long, bench width automatic
_TUTORIAL_2 = Slope(face=SlopeFace(50.0, 180.0, 60.0, False, False, 25.0),
                    upper_face=UpperFace(10.0, 180.0, True, 7.5))


def _tutorial_2_joints(cohesion):
    """The joints of the default project with joint 3 at 35/180 (the plane of the tutorial), c and φ = 35°."""

    joints = default_joints()
    family = joints.families[0]
    orientations = list(family.orientations)
    orientations[2] = Orientation(35.0, 180.0, orientations[2].property)
    joints = with_family(joints, 0, orientations=tuple(orientations))
    prop = joints.properties[0]
    parameters = dict(prop.parameters)
    parameters["mohr_coulomb"] = (cohesion,) + tuple(parameters["mohr_coulomb"][1:])
    return replace(joints, properties=(replace(prop, parameters=parameters),))


def _crack_at(distance):
    return _TUTORIAL_2 if distance is None else _with_crack(_TUTORIAL_2, 90.0, 180.0, distance)


def _wedge_1_2(distance):
    found = wedge_results(_crack_at(distance), _tutorial_2_joints(0.0))
    return next(w for w in found["wedges"] if w["joints"] == [1, 2])


def _plane_3(distance):
    found = planar_results(_crack_at(distance), _tutorial_2_joints(100.0))
    return next(b for b in found["blocks"] if b["joint"] == 3)


def test_the_wedge_of_the_tutorial_2_stays_with_the_crack_behind_it():
    """The wedge of joints 1 and 2 (597.93 m³, scaled by the length to 0.66, FS 0.989 with c = 0) reaches 8.75 m
    behind the crest: the program of reference keeps it, with the same volume and factor of safety, with the vertical
    crack 10 m back or more (done by hand); at 5 m the crack cuts it (583.06 m³)."""

    plain = _wedge_1_2(None)
    assert abs(plain["volume"] - 597.93) < 0.005 and abs(plain["fs"] - 0.989) < 5e-4 and not plain["crack_outside"]
    cut = _wedge_1_2(5.0)
    assert cut["tension_crack"] and not cut["crack_outside"] and abs(cut["volume"] - 583.06) < 0.005
    for distance in (10.0, 19.7, 40.0):
        wedge = _wedge_1_2(distance)
        assert wedge["crack_outside"] and not wedge["tension_crack"], distance
        assert wedge["volume"] == plain["volume"] and wedge["fs"] == plain["fs"], distance


def test_the_planar_block_of_the_tutorial_2_has_no_jump_where_the_crack_leaves_it():
    """The plane of joint 3 meets the upper face 47.2 m behind the crest. With c = 100 kPa the tutorial publishes
    FS 1.662 (30 187.01 m³) without crack and 1.56838 with the crack at 19.7 m; at 47 m the crack still cuts it
    (30 186.6 m³, FS 1.660); at 48 and 60 m the block is the one without crack."""

    plain = _plane_3(None)
    assert abs(plain["volume"] - 30187.01) < 0.005 and abs(plain["fs"] - 1.662) < 5e-4
    assert abs(_plane_3(19.7)["fs"] - 1.56838) < 5e-6
    near = _plane_3(47.0)
    assert near["tension_crack"] and abs(near["volume"] - 30186.6) < 0.05 and abs(near["fs"] - 1.660) < 5e-4
    for distance in (48.0, 60.0):
        block_ = _plane_3(distance)
        assert block_["crack_outside"] and not block_["tension_crack"], distance
        assert block_["volume"] == plain["volume"] and block_["fs"] == plain["fs"], distance


def test_the_sensitivity_to_the_distance_of_the_crack_has_no_gap():
    """The wedge of joints 1 and 2 of the tutorial 2, the crack from 0 to 60 m in 12 steps: a factor of safety at each
    one (until R01-34 the curve stopped where the crack passed the wedge)."""

    project = default_project("metric_kpa").with_section("slope", _crack_at(5.0)).with_section(
        "joints", _tutorial_2_joints(0.0))
    [curve] = sweep(project, Block("wedge", (1, 2)), [Row("slope.tension_crack.distance", 0.0, 60.0)], 12)["curves"]
    assert curve["states"] == ["ok"] * 13 and None not in curve["fs"], curve["states"]


# ------------------------------------------------------------ said with the result (RF-2)


def _crack_workspace(distance=20.0):
    """The default project with the crack of 70/165 at ``distance`` from the crest, computed: at 20 m it reaches none
    of its wedges and planar blocks."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace

    workspace = Workspace(auto_compute=True)
    pid = call(workspace, "project_new")["project_id"]
    call(workspace, "slope_geometry_set", project_id=pid, compute=True,
         tension_crack={"exists": True, "dip": 70.0, "dip_direction": 165.0, "distance": distance})
    return workspace, pid


def test_the_details_of_a_block_say_the_crack_does_not_reach_it():
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.ops.results import crack_note_of
    from ogr_suprablock.i18n.es_views import ES

    workspace, pid = _crack_workspace()
    for analysis in ("wedge", "planar"):
        details = call(workspace, "result_details", project_id=pid, analysis=analysis)
        assert details["crack_outside"] is True
        assert details["crack_note"] == "The tension crack does not reach this block: it is computed without it"
    assert crack_note_of({"crack_outside": True}, ES.get) == \
        "La grieta de tracción no alcanza este bloque: se calcula sin ella"
    # the crack at 3 m cuts the wedge of joints 1 and 2; a result saved before R01-34 says nothing
    workspace, pid = _crack_workspace(3.0)
    rows = workspace.get(pid).results["wedge"].data["wedges"]
    cut = next(r for r in rows if r["joints"] == [1, 2])
    details = call(workspace, "result_details", project_id=pid, analysis="wedge", block_id=cut["id"])
    assert details["crack_outside"] is False and details["crack_note"] == ""
    assert crack_note_of({}) == ""


def test_the_report_says_it_for_the_critical_block_and_the_block_data():
    import html
    import re

    from ogr_suprablock.api.ops import call

    workspace, pid = _crack_workspace()
    found = call(workspace, "report_html", project_id=pid)["html"].split("<body>", 1)[1]
    text = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", found)))
    # the summary and the block data of the wedge and of the planar failure
    assert text.count("The tension crack does not reach this block: it is computed without it") == 4


def _rows(*rows, samples=None, key="wedges"):
    data = {key: list(rows)}
    if samples is not None:
        data["probabilistic"] = {"samples": samples}
    return data


def test_the_warnings_name_the_blocks_once():
    from ogr_suprablock.core.slope.crack import crack_warnings

    assert crack_warnings("wedge", _rows({"joints": [1, 2], "crack_outside": False})) == []
    assert crack_warnings("wedge", None) == [] and crack_warnings("toppling", {"orientations": []}) == []
    wedges = _rows({"joints": [1, 4], "crack_outside": True}, {"joints": [1, 2], "crack_outside": True},
                   {"joints": [2, 3], "crack_outside": False})
    [said] = crack_warnings("wedge", wedges)
    assert said.english == ("The tension crack does not reach the wedges of the pairs of joints 1–2, 1–4: they are "
                            "computed without it")
    planar = _rows(*({"joint": j, "crack_outside": True} for j in (3, 1, 2)), key="blocks")
    [said] = crack_warnings("planar", planar)
    assert said.english == ("The tension crack does not reach the planar blocks of the joints 1–3: they are computed "
                            "without it")
    # a probabilistic result: one row per sample, said once with how many samples
    samples = _rows(*({"joints": [1, 2], "crack_outside": True, "sample": s} for s in (0, 3, 7)),
                    {"joints": [1, 2], "crack_outside": False, "sample": 8}, samples=10)
    [said] = crack_warnings("wedge", samples)
    assert said.english == ("The tension crack does not reach the wedges of the pairs of joints 1–2: they are "
                            "computed without it (in 3 of 10 samples)")


def test_the_window_says_it_in_the_details_and_in_the_status_bar():
    from _gui import program, qapp

    from ogr_ui.i18n import set_language

    from ogr_suprablock.gui.views.details import DetailsPanel

    qapp()
    panel = DetailsPanel()
    try:
        details = {"items": [], "favourable": [], "crack_note": "The tension crack does not reach this block"}
        panel.set_details(details)
        assert not panel.crack_note.isHidden() and panel.crack_note.text() == details["crack_note"]
        panel.set_details({**details, "crack_note": ""})
        assert panel.crack_note.isHidden()
        panel.set_details(None)
        assert panel.crack_note.isHidden()
    finally:
        panel.deleteLater()
    with program() as app:
        window = app.new_project()
        window.run("slope_geometry_set", compute=True,
                   tension_crack={"exists": True, "dip": 70.0, "dip_direction": 165.0, "distance": 20.0})
        window.changed()
        text = window.notes_label.text()
        assert "The tension crack does not reach the wedges of the pairs of joints" in text, text
        assert "The tension crack does not reach the planar blocks of the joints" in text, text
        set_language("es")
        window = app.new_project()
        window.run("slope_geometry_set", compute=True,
                   tension_crack={"exists": True, "dip": 70.0, "dip_direction": 165.0, "distance": 20.0})
        window.changed()
        assert "La grieta de tracción no alcanza las cuñas de los pares de juntas" in window.notes_label.text()
        window.run("slope_geometry_set", compute=True, tension_crack={"distance": 3.0})
        window.changed()
        assert "no alcanza" not in window.notes_label.text()  # at 3 m it cuts the only wedge, of joints 1 and 2
