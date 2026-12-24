# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R02-10: the ponded water that enters the joints of the wedge and the planar failure.

The validation is external (rule 1): the tutorials on water pressure of the programs of reference for planar sliding and
for wedges (not named: rule 9), and closed solutions. The exact force is checked against a numerical integration of the
free surface written here, and not that of the program. Not to be changed to make a change pass (AGENTS.md).
"""

from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path

import numpy as np
from _fakes import UNIT_KEYS, analyses

from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.run import run
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.sensitivity.sweep import Row, sweep
from ogr_suprablock.core.sensitivity.variables import Block
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results
from ogr_suprablock.core.views.section2d import block_section
from ogr_suprablock.core.water.model import (
    CRACK_BASE,
    CUSTOM_PRESSURE,
    DRY,
    ELEVATION,
    MID_HEIGHT,
    PERCENT_FILLED,
    TOE,
    WATER_SURFACE,
    CrackWater,
    Groundwater,
    Ponded,
    Water,
    water_problems,
)
from ogr_suprablock.core.water.pressure import pressure_at
from ogr_suprablock.core.water.section import WATER
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

import test_planar_validation as planar_cases
import test_wedge_validation as wedge_cases

DATA = Path(__file__).resolve().parent / "data"
#: the slope of the tutorial of planar sliding, in t and m: 50°, 60 m, upper face 10°, plane 37°, c 0, φ 35°
SLOPE_7 = planar_cases._slope(50.0, 60.0, upper=10.0, unit_weight=2.6)
JOINTS_7 = planar_cases._joints(37.0, parameters=(0.0, 35.0, 0.0))
GAMMA_7 = 0.981


def _water(method=PERCENT_FILLED, depth=40.0, enters=True, percent=75.0, gamma=GAMMA_7, height=60.0, **ground) -> Water:
    """The pond ``depth`` over the toe of a slope of ``height``."""

    return Water(ponded=Ponded(True, depth - height, gamma, enters),
                 groundwater=replace(Groundwater(method, 0.0, gamma, 1.0, percent, MID_HEIGHT), **ground))


def _planar(water, slope=SLOPE_7, joints=JOINTS_7) -> dict:
    [block] = planar_results(slope, joints, PlanarOptions(water=water))["blocks"]
    return block


# ------------------------------------------------------------ T2: the option, its file and what it says


def test_t2_the_option_is_off_and_is_read_and_written():
    assert Water().ponded.enters_joints is False and not Water().pond_enters_joints()
    assert not replace(Water(), ponded=Ponded(False, enters_joints=True)).pond_enters_joints()  # without a pond, nothing
    water = _water()
    written = WATER.write(water)
    assert written["ponded"]["enters_joints"] is True
    assert WATER.read(json.loads(json.dumps(written)), "model.water") == water


def test_t2_a_file_of_version_25_opens_with_it_off():
    """RF-7: version 26; the sample of the current version is the conversion of that of version 25."""

    assert fileformat.CURRENT_VERSION == 29
    with analyses():
        old = fileformat.from_bytes((DATA / "format_v25.ogrsb").read_bytes(), UNIT_KEYS)
        assert old.converted_from == 25 and old.project.section("water").ponded.enters_joints is False
        current = (DATA / "format_v29.ogrsb").read_bytes()
        assert fileformat.from_bytes(current, UNIT_KEYS).converted_from is None
        assert fileformat.to_bytes(old.project, old.results, "0.0.0", "0.0.0") == current


def test_t2_the_fingerprint_takes_what_the_joints_use():
    """RF-7, RF-8: off, the option is not in it (the stored results stay current); on, it is, with the unit weight of the
    water and the box of the crack, that the joints use with any method, and without the place of the peak."""

    project = default_project("metric_kpa")
    of = lambda water: model_fingerprint(project.with_section("water", water))  # noqa: E731
    pond = Water(ponded=Ponded(True, -10.0))
    assert "enters_joints" not in WATER.fingerprint_data(pond)["ponded"]
    assert of(replace(pond, groundwater=replace(pond.groundwater, unit_weight=10.0))) == of(pond)
    enters = Water(ponded=Ponded(True, -10.0, enters_joints=True))
    assert of(enters) != of(pond)
    assert of(replace(enters, groundwater=replace(enters.groundwater, unit_weight=10.0))) != of(enters)
    assert of(replace(enters, tension_crack=CrackWater(False))) != of(enters)
    filled = _water()
    assert of(replace(filled, groundwater=replace(filled.groundwater, peak=TOE))) == of(filled)
    assert of(replace(filled, groundwater=replace(filled.groundwater, percent=50.0))) != of(filled)


def test_t2_what_the_water_says_with_it():
    """RF-4, RF-5: the toppling does not change; without its surface the joints are not dry; the peak at the base of a
    crack that is not there is not used."""

    codes = lambda water, **k: [s.code for s in water_problems(water, **k)]  # noqa: E731
    assert codes(_water(DRY)) == []
    assert codes(_water(DRY), toppling=True) == ["water.enters_toppling"]
    assert codes(_water(DRY, enters=False), toppling=True) == []
    assert codes(_water(WATER_SURFACE)) == ["water.no_surface_ponded"]
    assert codes(_water(WATER_SURFACE, enters=False)) == ["water.no_surface"]
    assert codes(_water(peak=CRACK_BASE), crack=False) == []
    assert codes(_water(peak=CRACK_BASE, enters=False), crack=False) == ["water.percent_no_crack"]


# ------------------------------------------------------------ T3: the published cases


def test_t3_the_tutorial_of_planar_sliding():
    """The program of reference for planar sliding, its tutorial 7 (t, m), 75 % and the pond 40 m over the toe. Pervious
    face: FS 0.823745 (±5e-7), 1499.58 t of water on the plane, normal 1527.24 and driving 1298.20 t (±0.005, the
    decimals of its figure). Impervious: FS 1.08187 (±5e-6)."""

    block = _planar(_water())
    assert abs(block["fs"] - 0.823745) < 5e-7, block["fs"]
    assert abs(block["water"]["joint"] - 1499.58) < 0.005
    assert abs(block["normal_force"] - 1527.24) < 0.005 and abs(block["driving_force"] - 1298.20) < 0.005
    assert abs(_planar(_water(enters=False))["fs"] - 1.08187) < 5e-6


def test_t3_the_curve_of_the_level_of_the_pond():
    """The same tutorial, its sensitivity to the depth of the pond, read on its chart (±0.005) up to 50 m, where the
    water of the joint ends. Above, that program leaves the plane dry over its percent though the pond covers it, and
    its factor grows without limit: here the pond is in the whole plane (the next test)."""

    for depth, expected in ((0.0, 0.620), (10.0, 0.632), (20.0, 0.664), (30.0, 0.727), (40.0, 0.824), (44.0, 0.877),
                            (50.0, 0.928)):
        got = _planar(_water(depth=depth))["fs"]
        assert abs(got - expected) < 0.005, (depth, got)


def test_t3_a_block_under_the_pond_is_the_dry_one():
    """Archimedes: wholly under the pond, the block only loses the weight of the water it displaces; without cohesion its
    FS is tan φ / tan ψ, whatever the method and however deep."""

    dry = math.tan(math.radians(35.0)) / math.tan(math.radians(37.0))
    for depth in (70.0, 100.0, 500.0):
        for method in (DRY, PERCENT_FILLED):
            block = _planar(_water(method, depth))
            assert abs(block["fs"] - dry) < 1e-9, (depth, method, block["fs"])
            up = block["water"]["total"][2]
            assert abs(up - GAMMA_7 * block["volume"]) < 1e-9 * up * 1e3


def test_t3_the_tutorial_of_wedges():
    """The program of reference for wedges, its tutorial 8 (MN, m): slope 65/185 of 33 m, upper face 12/185, joints
    35/125 and 70/225, c 0, φ 35°, γ 0.026 and γw 0.00981 MN/m³, 75 % and the pond 20 m over the toe, pervious face:
    FS 1.05916 (±5e-6), normal forces 135.069 and 23.977, driving 105.145 and resisting 111.365 MN (±5e-4)."""

    slope = wedge_cases._slope((65.0, 185.0), (12.0, 185.0), 33.0, unit_weight=0.026)
    joints = wedge_cases._joints((35.0, 125.0), (70.0, 225.0))
    [wedge] = wedge_results(slope, joints, WedgeOptions(water=_water(depth=20.0, gamma=0.00981, height=33.0)))["wedges"]
    assert abs(wedge["fs"] - 1.05916) < 5e-6, wedge["fs"]
    forces = {f["role"]: f["normal_force"] for f in wedge["faces"]}
    assert abs(forces["joint_1"] - 135.069) < 5e-4 and abs(forces["joint_2"] - 23.977) < 5e-4
    assert abs(wedge["driving_force"] - 105.145) < 5e-4 and abs(wedge["resisting_force"] - 111.365) < 5e-4


# ------------------------------------------------------------ T3: every method, against an integration of its own


def _integrated(surface, constant=0.0, gamma=GAMMA_7, hu=1.0, pond=40.0, plane=37.0, length=None, steps=400_000) -> float:
    """The force of the water on the plane per metre by the midpoint rule: at x behind the toe, the larger of γ (pond −
    z), γ · hu · (surface(x) − z) and ``constant``; heights from the toe."""

    a = math.radians(plane)
    s = (np.arange(steps) + 0.5) * length / steps
    x, z = s * math.cos(a), s * math.sin(a)
    u = np.maximum(gamma * (pond - z), constant)
    if surface is not None:
        u = np.maximum(u, gamma * hu * (surface(x) - z))
    return float(np.maximum(u, 0.0).sum() * length / steps)


def test_t3_the_force_of_every_method_is_that_of_its_free_surface():
    """RF-2 to RF-4: on the plane of the tutorial, the exact force against the integration of the free surface."""

    t = lambda a: math.tan(math.radians(a))  # noqa: E731
    crest = 60.0 / t(50.0)
    length = _planar(_water())["areas"]["joint"]  # per metre: its length down the dip
    points = ((-30.0, -45.0), (-5.0, -18.0), (12.0, -14.0), (60.0, 2.0))
    phreatic = lambda x: np.interp(x - crest, [p[0] for p in points], [p[1] + 60.0 for p in points])  # noqa: E731
    cases = {
        "dry": (_water(DRY), None, {}),
        "elevation under the pond": (_water(ELEVATION, elevation=-35.0), lambda x: 25.0 + 0 * x, {}),
        "elevation over it": (_water(ELEVATION, elevation=-10.0), lambda x: 50.0 + 0 * x, {}),
        "with hu": (_water(ELEVATION, elevation=-10.0, hu=0.5), lambda x: 50.0 + 0 * x, {"hu": 0.5}),
        "surface": (replace(_water(WATER_SURFACE), phreatic_surface=points), phreatic, {}),
        "surface missing": (_water(WATER_SURFACE), None, {}),
        "filled": (_water(percent=60.0, hu=0.8),
                   lambda x: np.minimum(x * t(50.0), 36.0 + (x - 0.6 * crest) * t(10.0)), {"hu": 0.8}),
    }
    for name, (water, surface, more) in cases.items():
        expected = _integrated(surface, length=length, **more)
        got = _planar(water)["water"]["joint"]
        assert abs(got - expected) < 1e-6 * expected, (name, got, expected)
    prop = replace(JOINTS_7.properties[0], water_pressure=15.0)
    joints = replace(JOINTS_7, properties=(prop,))
    expected = _integrated(None, constant=15.0, length=length)
    got = _planar(_water(CUSTOM_PRESSURE), joints=joints)["water"]["joint"]
    assert abs(got - expected) < 1e-6 * expected


def test_t3_the_water_that_enters_has_the_unit_weight_of_the_joints():
    """RF-2: with tailings in front (18 against 9.81), the joints take water: half the unit weight of the water of the
    joints is half the force on them, and that of the pond only changes the push on the face."""

    water = _water(DRY)
    force = _planar(water)["water"]["joint"]
    heavy = replace(water, ponded=replace(water.ponded, unit_weight=1.8))
    assert abs(_planar(heavy)["water"]["joint"] - force) < 1e-9 * force
    assert _planar(heavy)["water"]["ponded"] != _planar(water)["water"]["ponded"]
    light = replace(water, groundwater=replace(water.groundwater, unit_weight=GAMMA_7 / 2.0))
    assert abs(_planar(light)["water"]["joint"] - force / 2.0) < 1e-9 * force


def test_t3_the_joints_and_the_crack_that_take_no_water_stay_dry():
    """The box of each property and that of the crack say whether water reaches them, dry or not."""

    slope = planar_cases._slope(60.0, 30.0, unit_weight=2.5, crack=(90.0, 180.0, 8.66))
    joints = planar_cases._joints(30.0, parameters=(2.0, 30.0, 0.0))
    water = _water(DRY, 28.0, height=30.0)
    block = _planar(water, slope, joints)
    assert block["water"]["joint"] > 0.0 and block["water"]["tension_crack"] > 0.0
    # the crack, vertical: ½ γ h², h from the pond to its base (closed form)
    base = 30.0 / math.tan(math.radians(60.0)) + 8.66
    depth = 28.0 - base * math.tan(math.radians(30.0))
    assert abs(block["water"]["tension_crack"] - 0.5 * GAMMA_7 * depth ** 2) < 1e-9
    assert _planar(replace(water, tension_crack=CrackWater(False)), slope, joints)["water"]["tension_crack"] == 0.0
    closed = replace(joints, properties=(replace(joints.properties[0], apply_water=False),))
    assert _planar(water, slope, closed)["water"]["joint"] == 0.0


def test_t3_a_crack_and_the_plane_share_one_free_surface():
    """With «percent filled» the water of the crack ends where that of the plane does: at 100 %, at the ground."""

    slope = planar_cases._slope(60.0, 30.0, unit_weight=2.5, crack=(90.0, 180.0, 8.66))
    joints = planar_cases._joints(30.0, parameters=(2.0, 30.0, 0.0))
    block = _planar(_water(percent=100.0, depth=5.0, height=30.0, peak=CRACK_BASE), slope, joints)
    crack = 30.0 - (30.0 / math.tan(math.radians(60.0)) + 8.66) * math.tan(math.radians(30.0))
    assert abs(block["water"]["tension_crack"] - 0.5 * GAMMA_7 * crack ** 2) < 1e-9


def test_t3_an_overhanging_face_does_not_limit_the_water():
    """Limit case of the spec: the block is over an overhanging face; the free surface is the upper face brought to its
    toe, and the results are finite."""

    slope = Slope(face=SlopeFace(80.0, 180.0, 20.0, overhanging=True), upper_face=UpperFace(0.0, 180.0))
    joints = planar_cases._joints(40.0, parameters=(0.0, 35.0, 0.0))
    blocks = planar_results(slope, joints, PlanarOptions(water=_water(depth=10.0, gamma=9.81, height=20.0)))["blocks"]
    for block in blocks:
        assert math.isfinite(block["water"]["joint"]) and block["water"]["joint"] > 0.0


def test_t3_the_box_moves_the_factor_and_off_nothing_changes():
    """Rule 7 and RF-8: with every method the box changes the FS of the block; without a pond it does nothing."""

    for method in (DRY, ELEVATION, WATER_SURFACE, CUSTOM_PRESSURE, PERCENT_FILLED):
        on, off = (_planar(_water(method, enters=enters, elevation=-30.0))["fs"] for enters in (True, False))
        assert abs(on - off) > 0.01, method
    dry_pond = replace(_water(), ponded=Ponded(False, -20.0, GAMMA_7, True))
    assert _planar(dry_pond) == _planar(replace(dry_pond, ponded=Ponded(False)))


def test_t3_the_contours_take_the_pond_in_the_joints():
    """RF-7: by elevation and dry, the pressure at a point of a joint is the larger of the two."""

    geometry = slope_geometry(SLOPE_7)
    points = np.array([[0.0, 0.0, -50.0], [0.0, 0.0, -15.0], [0.0, 0.0, -5.0]])
    found = pressure_at(_water(ELEVATION, elevation=-10.0), SLOPE_7, geometry, points)["groundwater"]
    assert np.allclose(found, [GAMMA_7 * 40.0, GAMMA_7 * 5.0, 0.0])
    found = pressure_at(_water(DRY), SLOPE_7, geometry, points)["groundwater"]
    assert np.allclose(found, [GAMMA_7 * 30.0, 0.0, 0.0])
    assert pressure_at(_water(DRY, enters=False), SLOPE_7, geometry, points)["groundwater"] is None


# ------------------------------------------------------------ T4: the 2D section


def _section(water, analysis="planar", slope=SLOPE_7, joints=JOINTS_7):
    project = default_project("metric_kpa").with_section("slope", slope).with_section("joints", joints)
    project = project.with_section("water", water)
    data = compute(project)[analysis].data
    rows = [r for r in data["wedges" if analysis == "wedge" else "blocks"] if r["fs"] is not None]
    return project, block_section(project, analysis, min(rows, key=lambda r: r["fs"]))


def _inside(outline, point, tolerance=1e-4) -> bool:
    """Whether ``point`` is in the convex ``outline``, whatever its direction."""

    sides = []
    for (x0, z0), (x1, z1) in zip(outline, outline[1:] + outline[:1]):
        length = math.hypot(x1 - x0, z1 - z0)
        if length > 1e-9:
            sides.append(((x1 - x0) * (point[1] - z0) - (z1 - z0) * (point[0] - x0)) / length)
    return min(sides) >= -tolerance or max(sides) <= tolerance


def test_t4_the_diagram_of_the_plane_is_the_published_one():
    """RF-6: the tutorial of planar sliding, its 2D section: 39.24, 14.43 and 16.23 t/m² where the pressure on the plane
    bends (39.240, 14.428 and 16.232 on its figure, ±5e-4), and none from where the water ends; its integral is the force of the calculation."""

    project, section = _section(_water())
    [diagram] = section.joint_pressure
    values = [u for _, u in diagram.points]
    wet = [u for u in values if u > 1e-9]
    assert diagram.role == "joint" and len(wet) == 3 and values[:3] == wet, values
    for got, expected in zip(wet, (39.240, 14.428, 16.232)):
        assert abs(got - expected) < 5e-4, values
    force = sum(math.dist(p, q) * (u + v) / 2.0 for (p, u), (q, v) in zip(diagram.points, diagram.points[1:]))
    assert abs(force - 1499.58) < 0.01, force
    assert abs(math.hypot(*diagram.outward) - 1.0) < 1e-9 and diagram.outward[1] < 0.0  # out of the block: down


def test_t4_the_free_surface_is_inside_the_block():
    """RF-6: in a planar block and in a wedge it stays within the outline and is not empty; wholly under the pond, or
    with the option off, there is none to draw inside."""

    wedge = {"slope": wedge_cases._slope((65.0, 185.0), (12.0, 185.0), 33.0, unit_weight=0.026),
             "joints": wedge_cases._joints((35.0, 125.0), (70.0, 225.0))}
    for analysis, water, more in (("planar", _water(), {}), ("planar", _water(DRY), {}),
                                  ("wedge", _water(depth=20.0, gamma=0.00981, height=33.0), wedge)):
        _, section = _section(water, analysis, **more)
        assert section.joint_water, analysis
        outline = list(dict(section.blocks)["block"])
        for piece in section.joint_water:
            assert len(piece) >= 2 and all(_inside(outline, p) for p in piece), (analysis, piece)
        _, off = _section(replace(water, ponded=replace(water.ponded, enters_joints=False)), analysis, **more)
        assert off.joint_water == () and off.joint_pressure == ()
    assert _section(_water(DRY, depth=200.0))[1].joint_water == ()


def test_t4_the_view_paints_the_pressure_with_its_values():
    from _gui import qapp
    from ogr_suprablock.gui.views.section_view import SectionView

    qapp()
    project, section = _section(_water())
    display = project.section("views").display
    view = SectionView()
    view.resize(730, 800)
    write = lambda v, q: f"{v:.2f}"  # noqa: E731
    view.set_section(section, display, write)
    view.render_image(730, 800)
    assert view.pressure_texts == ["39.24", "14.43", "16.23"]
    assert len(view.drawn_pressure) == 1 and view.drawn_surface
    assert not any(a.intersects(b) for i, a in enumerate(view.labels) for b in view.labels[i + 1:])
    hidden = {**display, "view2d": {**display["view2d"], "water_forces": False}}
    view.set_section(section, hidden, write)
    view.render_image(730, 800)
    assert not view.drawn_pressure and not view.pressure_texts


# ------------------------------------------------------------ T5: the page of the water


def test_t5_the_box_of_the_page():
    """RF-1: off and with its reason without a pond; with it, it lights the data the joints use and turns off the place
    of the peak; OK takes it to the model and the page opens again with it."""

    from _gui import program, qapp

    with program() as app:
        window = app.new_project()
        window.do_slope_properties()
        dialog = window.slope_dialog
        page = dialog.editor.water
        weight = page.boxes["groundwater.unit_weight"]
        assert not page.enters.isEnabled() and "Apply ponded water" in page.enters.toolTip()
        page.ponded.setChecked(True)
        assert page.enters.isEnabled() and not page.enters.isChecked() and "impermeable" in page.enters.toolTip()
        assert not weight.isEnabled()
        page.enters.setChecked(True)
        qapp().processEvents()
        assert weight.isEnabled() and not page.boxes["groundwater.hu"].isEnabled()  # dry: the unit weight only
        page.method.setCurrentIndex(page.method.findData(WATER_SURFACE))
        assert "only the ponded water" in page.surface_note.text()
        page.method.setCurrentIndex(page.method.findData(PERCENT_FILLED))
        assert not page.peak.isEnabled() and "depth under the surface" in page.peak.toolTip()
        page.enters.setChecked(False)
        assert page.peak.isEnabled()
        page.enters.setChecked(True)
        dialog.accept()
        qapp().processEvents()
        assert window.document.project.section("water").pond_enters_joints()
        window.do_slope_properties()
        assert window.slope_dialog.editor.water.enters.isChecked()
        window.slope_dialog.reject()


def test_t5_the_page_in_spanish():
    from _gui import program
    from ogr_ui.i18n import set_language

    with program() as app:
        set_language("es")
        window = app.new_project()
        window.do_slope_properties()
        page = window.slope_dialog.editor.water
        assert page.enters.text() == "El agua encharcada entra por las juntas"
        page.ponded.setChecked(True)
        assert "impermeables" in page.enters.toolTip()
        window.slope_dialog.reject()


# ------------------------------------------------------------ T6: the API, the report and the rest


def _workspace():
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project.document import Document

    project = default_project("metric_kpa").with_section("slope", SLOPE_7).with_section("joints", JOINTS_7)
    workspace = Workspace()
    return workspace, workspace.add(Document(project))


def test_t6_the_api_writes_the_option_and_gives_the_published_factor():
    from ogr_suprablock.api.ops import call

    workspace, pid = _workspace()
    call(workspace, "slope_properties_set", project_id=pid, compute=False,
         water={"ponded": {"apply": True, "elevation": -20.0, "unit_weight": GAMMA_7, "enters_joints": True},
                "groundwater": {"method": PERCENT_FILLED, "percent": 75.0, "unit_weight": GAMMA_7}})
    water = workspace.get(pid).project.section("water")
    assert water.pond_enters_joints()
    assert abs(_planar(water)["fs"] - 0.823745) < 5e-7


def test_t6_the_report_says_it_with_the_data_the_joints_use():
    from ogr_suprablock.api.ops import call
    from test_report_api import _report, _text

    for method, there, away in ((DRY, ("The ponded water enters the joints",), ()),
                                (PERCENT_FILLED, ("The ponded water enters the joints", "75"), ("Mid-height",))):
        workspace, pid = _workspace()
        call(workspace, "slope_properties_set", project_id=pid, compute=False,
             water={"ponded": {"apply": True, "elevation": -20.0, "enters_joints": True},
                    "groundwater": {"method": method, "percent": 75.0, "unit_weight": 9.5}})
        text = _text(_report(workspace, pid))
        for expected in (*there, "9.50 kN/m³"):
            assert expected in text, (method, expected)
        for absent in away:
            assert absent.lower() not in text.lower(), (method, absent)


def test_t6_the_toppling_does_not_change():
    """RF-5: the same results with and without the option, dry and with an elevation of the groundwater."""

    from test_toppling_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

    for method in (DRY, ELEVATION, PERCENT_FILLED):
        on, off = (toppling_results(TUTORIAL_1, TUTORIAL_1_JOINTS, TopplingOptions(water=_water(
            method, 8.0, enters=enters, gamma=9.81, height=20.0, elevation=-14.0))) for enters in (True, False))
        assert on["orientations"] and on["orientations"] == off["orientations"] and on["min_fs"] == off["min_fs"]


def test_t6_the_sensitivity_and_the_samples_take_the_pond_into_the_joints():
    """The level of the pond as a variable: each point of the sweep and each sample is the calculation on its own."""

    project = default_project("metric_kpa").with_section("slope", SLOPE_7).with_section("joints", JOINTS_7)
    water = _water()
    data = sweep(project.with_section("water", water), Block("planar", joint=1),
                 [Row("water.ponded.elevation", -40.0, -10.0), Row("water.groundwater.percent", 25.0, 100.0)], 3)
    level, percent = data["curves"]
    for x, fs in zip(level["values"], level["fs"]):
        assert abs(fs - _planar(_water(depth=60.0 + x))["fs"]) < 1e-12
    for x, fs in zip(percent["values"], percent["fs"]):
        assert abs(fs - _planar(_water(percent=x))["fs"]) < 1e-12
    random = replace(water, distributions={"ponded.elevation": Distribution("uniform", 0.0, 10.0, 10.0)})
    project = project.with_section("water", random)
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=True, samples=20))
    found = run(project, "planar")
    drawn = found["probabilistic"]["values"]
    assert len(found["blocks"]) == 20
    for row in found["blocks"]:
        [elevation] = drawn[row["sample"] - 1]
        assert abs(row["fs"] - _planar(_water(depth=60.0 + elevation))["fs"]) < 1e-12
