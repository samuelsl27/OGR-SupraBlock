# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-06: the modes and the volumes of the toppling blocks at the limit state do not depend on the unit weight
(RF-1), and the details say what the mode of a block is when the slope stands (RF-3).

The numbers are external (rule 1): the batch results of the program of reference (15 digits), whose name is not
written (rule 9), for problem 5 of its verification manual of toppling (face 35°/180 of 92.5 m, upper face horizontal,
overall base 26°, a joint 70/0 every 20 m, φ 30°, γ 25 kN/m³), and its table of the blocks of that problem typed by
hand with γ 26: every block needs Pₙ₋₁ = 0 and only the toe slides. There every block rests on a base at 20°, and
tan 20° = tan 30°/FS: at the factor of safety they are all at their limit of sliding at once.
"""

from __future__ import annotations

from dataclasses import replace

from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling import analysis
from ogr_suprablock.core.toppling.analysis import BLOCK_FLEXURE, TopplingOptions, toppling_results

from test_toppling_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS, prop, toppling_joints

PROBLEM_5 = Slope(face=SlopeFace(35.0, 180.0, 92.5, False, True, 25.0), upper_face=UpperFace(0.0, 180.0, True, 7.5),
                  base=Base(26.0), material=Material(25.0))
PROBLEM_5_JOINTS = toppling_joints(((70.0, 0.0),), 20.0, prop("p1", 0.0, 30.0))
#: its batch results with γ 25: factor of safety, volumes (m³) sliding, toppling, stable, failing and of every block
REFERENCE = {"fs": 1.58625682609967, "sliding": 1339.74596215561, "toppling": 0.0, "stable": 70519.8153848466,
             "failing": 1339.74596215562, "total": 71859.5613470023}


def _close(value, expected, relative=1e-9):
    assert abs(value - expected) <= relative * max(abs(expected), 1.0), (value, expected)


def _with_unit_weight(slope: Slope, unit_weight: float) -> Slope:
    return replace(slope, material=replace(slope.material, unit_weight=unit_weight))


def _orientations(slope, joints, options=TopplingOptions()):
    return {o["joint"]: o for o in toppling_results(slope, joints, options)["orientations"]}


def test_vt_05_gives_the_modes_and_volumes_of_the_reference_with_every_unit_weight():
    """RF-1: with γ 24 to 30 the factor of safety, the modes and the volumes are those of the batch results (γ 25): the
    toe slides at its limit, every other block stands and passes nothing down (Pₙ₋₁ = 0, the table of the reference)."""

    for unit_weight in (24.0, 25.0, 25.5, 26.0, 27.0, 30.0):
        [toppling] = _orientations(_with_unit_weight(PROBLEM_5, unit_weight), PROBLEM_5_JOINTS).values()
        _close(toppling["fs"], REFERENCE["fs"], 1e-8)  # the search places a jump to 1e-9 (R02-03)
        assert toppling["limited"] is None and toppling["block_count"] == 11
        assert [b["mode"] for b in toppling["blocks"]] == ["sliding"] + ["stable"] * 10, unit_weight
        assert all(b["normal_force"] == 0.0 for b in toppling["blocks"]), unit_weight
        assert toppling["thrust_line"] == []
        volumes = toppling["volumes"]
        for key in ("sliding", "toppling", "stable", "failing", "total"):
            _close(volumes[key], REFERENCE[key])
        _close(toppling["weights"]["failing"], unit_weight * REFERENCE["failing"])


def _scaled_joints(joints, factor):
    """The joints with the cohesion and the tension of every Mohr-Coulomb property multiplied by ``factor``."""

    properties = []
    for p in joints.properties:
        c, phi, sigma = p.parameters["mohr_coulomb"]
        properties.append(replace(p, parameters={**p.parameters, "mohr_coulomb": (c * factor, phi, sigma * factor)}))
    return replace(joints, properties=tuple(properties))


def _scaled_slope(slope, factor):
    m = slope.material
    return replace(slope, material=replace(m, unit_weight=m.unit_weight * factor, rock_cohesion=m.rock_cohesion * factor,
                                           rock_tensile_strength=m.rock_tensile_strength * factor))


#: the cases of the property: problem 5; tutorial 1 (its base with c 5 kPa); a slope of Goodman and Bray (example 2);
#: problem 1a of block flexure toppling (the rock with c 1000 kPa and σt 50 kPa, the joints with c and σt 100 kPa)
FLEXURE_1A = Slope(face=SlopeFace(57.0, 180.0, 93.0, False, False, 100.0), upper_face=UpperFace(0.0, 180.0, True, 7.5),
                   base=Base(30.0), material=Material(27.0, 50.0, 1000.0, 50.0))
CASES = (
    ("problem 5", PROBLEM_5, PROBLEM_5_JOINTS, TopplingOptions()),
    ("tutorial 1", TUTORIAL_1, TUTORIAL_1_JOINTS, TopplingOptions()),
    ("Goodman and Bray 2", Slope(face=SlopeFace(60.0, 180.0, 105.6, False, True, 25.0),
                                 upper_face=UpperFace(0.0, 180.0, True, 7.5), base=Base(45.0), material=Material(25.0)),
     toppling_joints(((70.0, 0.0),), 10.0, prop("p1", 0.0, 21.455)), TopplingOptions()),
    ("flexure 1a", FLEXURE_1A, toppling_joints(((60.0, 0.0),), 10.0, prop("p1", 100.0, 38.0, 100.0)),
     TopplingOptions(model=BLOCK_FLEXURE)),
)


def test_scaling_the_unit_weight_changes_no_mode():
    """RF-1, the property: multiplying γ by k (and every cohesion and tension with it, so that every force is
    multiplied by k) changes no factor of safety, no mode and no volume, k from 0.5 to 2."""

    for name, slope, joints, options in CASES:
        base = _orientations(slope, joints, options)
        assert base, name
        for factor in (0.5, 0.8, 1.3, 2.0):
            scaled = _orientations(_scaled_slope(slope, factor), _scaled_joints(joints, factor), options)
            assert scaled.keys() == base.keys(), name
            for joint, found in scaled.items():
                expected = base[joint]
                _close(found["fs"], expected["fs"], 1e-7)
                assert [b["mode"] for b in found["blocks"]] == [b["mode"] for b in expected["blocks"]], (name, factor)
                for key, volume in expected["volumes"].items():
                    _close(found["volumes"][key], volume)


def test_the_search_of_the_factor_of_safety_does_not_change():
    """RF-1 (plan, decision 1): the tolerance acts only at the limit state: without it (as before R02-06) every factor of
    safety is the same, and only the modes of the blocks at their own limit change."""

    found = {name: _orientations(slope, joints, options) for name, slope, joints, options in CASES}
    settle = analysis._SETTLE
    analysis._SETTLE = 0.0
    try:
        before = {name: _orientations(slope, joints, options) for name, slope, joints, options in CASES}
    finally:
        analysis._SETTLE = settle
    for name, orientations in found.items():
        for joint, toppling in orientations.items():
            assert toppling["fs"] == before[name][joint]["fs"], name
    # problem 5 without the tolerance: the remainder of the search makes blocks slide that stand
    [toppling] = before["problem 5"].values()
    assert toppling["volumes"]["sliding"] > REFERENCE["sliding"] * 1.01


# ------------------------------------------------------------ RF-3: the details say what the mode is


STANDS = ("The slope stands: the mode of each block, and the volume and the weight that fail, are those of the limit "
          "state, with the strengths divided by the factor of safety")
STANDS_ES = ("El talud se sostiene: el modo de cada bloque, y el volumen y el peso que fallan, son los del estado "
             "límite, con las resistencias divididas por el factor de seguridad")
UPPER = ("The factor of safety reaches its upper limit, 25: no block is at limiting equilibrium; the mode of each block "
         "is the one it has with the strengths divided by 25")


def _project(friction):
    """Problem 5 with the joints of friction ``friction``: FS tan φ / tan 20° (1.586 with 30°, 25 with 85°, 0.74 with
    15°)."""

    from ogr_suprablock.core.project.model import default_project

    return (default_project("metric_kpa").with_section("slope", PROBLEM_5)
            .with_section("joints", toppling_joints(((70.0, 0.0),), 20.0, prop("p1", 0.0, friction))))


def _computed(friction):
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project.document import Document

    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(_project(friction)))
    call(workspace, "settings_set", project_id=pid, analyses={"wedge": False, "planar": False, "toppling": True})
    call(workspace, "compute", project_id=pid)
    return workspace, pid


def test_the_details_say_what_the_mode_of_a_block_is_when_the_slope_stands():
    """RF-3: with FS > 1 the details say the modes are those of the limit state; at the upper limit, that no block is at
    limiting equilibrium; with FS ≤ 1, nothing; in English and in Spanish; never for a wedge or a planar block."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.ops.results import modes_note_of
    from ogr_suprablock.gui.report.translate import report_translator

    workspace, pid = _computed(30.0)
    assert call(workspace, "result_details", project_id=pid, analysis="toppling")["modes_note"] == STANDS
    spanish = call(workspace, "result_details", project_id=pid, analysis="toppling", translate=report_translator("es"))
    assert spanish["modes_note"] == STANDS_ES, spanish["modes_note"]
    workspace, pid = _computed(85.0)
    details = call(workspace, "result_details", project_id=pid, analysis="toppling")
    assert details["modes_note"] == UPPER, details["modes_note"]
    workspace, pid = _computed(15.0)
    assert call(workspace, "result_details", project_id=pid, analysis="toppling")["modes_note"] == ""
    assert modes_note_of("toppling", {"fs": 1.0, "limited": None}) == ""
    assert modes_note_of("toppling", {"fs": 0.1, "limited": "lower"}) == ""
    assert modes_note_of("wedge", {"fs": 2.0, "limited": None}) == ""
    assert modes_note_of("planar", {"fs": 2.0}) == ""


def test_the_report_says_it_under_the_minimum_and_in_the_data_of_the_joint():
    from ogr_suprablock.api.ops import call

    workspace, pid = _computed(30.0)
    text = call(workspace, "report_html", project_id=pid)["html"]
    assert text.count(STANDS) == 2, text.count(STANDS)  # under the minimum FS and in the data of the joint seen
    workspace, pid = _computed(15.0)
    assert "The slope stands" not in call(workspace, "report_html", project_id=pid)["html"]


def test_the_details_panel_shows_it():
    from _gui import program

    with program() as app:
        window = app.new_project()
        window.document.edit("Joints", _project(30.0))
        window.apply_settings({"analyses": {"wedge": False, "planar": False, "toppling": True}})
        window.changed()
        window.views.activate("toppling")
        details = window.views.tab("toppling").details
        assert not details.modes_note.isHidden() and details.modes_note.text() == STANDS
        window = app.new_project()
        window.document.edit("Joints", _project(15.0))
        window.apply_settings({"analyses": {"wedge": False, "planar": False, "toppling": True}})
        window.changed()
        window.views.activate("toppling")
        assert window.views.tab("toppling").details.modes_note.isHidden()
