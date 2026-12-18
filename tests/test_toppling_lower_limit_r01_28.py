# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-28: when the factor of safety of a toppling joint is the lower limit, 0.1, the result says which block
fails, how and why (RF-2), and nothing otherwise (RF-3); no factor of safety changes (RF-4).

The water against a closed form (rule 1): with a constant pressure p on the base of a toe of height h, width Δx and
unit weight γ on a base at α, the water pushes the base p·Δx and the weight presses it γ·Δx·h·cos α: their ratio is
p / (γ h cos α), and above 1 the toe is lifted off its base, whose strength max(0, c·Δx + N tan φ) is then nil for any
F. The model is the toppling variant of the review with the joints under 10, 40 and 90 kPa (face 70°, H 30 m, joints
60/000 every 2.5 m, base 40°, γ 26 kN/m³, c 5 kPa, φ 32°), written here in numbers."""

from __future__ import annotations

import math
from dataclasses import replace

from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Base, Material, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.analysis import LOWEST, TopplingOptions, toppling_results
from ogr_suprablock.core.toppling.geometry import EQUAL_AREA, toppling_section
from ogr_suprablock.core.water.model import CUSTOM_PRESSURE, WATER_SURFACE, Groundwater, Water

from test_toppling_analysis import prop, toppling_joints

#: the variant of the review: the joints of the toppling 60/000 every 2.5 m, both properties c 5 kPa, φ 32°
UNIFORM = Slope(face=SlopeFace(70.0, 180.0, 30.0, False, False, 1.0), upper_face=UpperFace(5.0, 180.0, True, 7.5),
                base=Base(40.0), material=Material(26.0))


def _uniform_joints(pressure):
    joint = replace(prop("p2", 5.0, 32.0), water_pressure=pressure)
    base = replace(prop("p1", 5.0, 32.0), water_pressure=pressure)
    return toppling_joints(((60.0, 0.0),), 2.5, joint, base)


def _uniform(pressure, **options):
    water = Water(groundwater=Groundwater(CUSTOM_PRESSURE))
    return toppling_results(UNIFORM, _uniform_joints(pressure), TopplingOptions(water=water, **options))


#: the experiment of the review with a horizontal phreatic surface (face 70°, H 20 m, joints 65/000 every 2 m, base
#: 42°, γ 26 kN/m³, φ 35°): the levels 19 to 2 m below the crest, and the factors of safety of the review
LEVELS = Slope(face=SlopeFace(70.0, 180.0, 20.0, False, False, 1.0), upper_face=UpperFace(5.0, 180.0, True, 7.5),
               base=Base(42.0), material=Material(26.0))
LEVEL_FS = {19: 0.7255456784288254, 17: 0.7133816130193901, 15: 0.7101972924428867, 12: 0.7139993069378866,
            9: 0.710763700319002, 5: 0.707079787350761, 2: 0.7057253763377208}


def _level(depth):
    water = Water(groundwater=Groundwater(WATER_SURFACE, 0.0, 9.81, 1.0),
                  phreatic_surface=((-30.0, -float(depth)), (60.0, -float(depth))))
    joints = toppling_joints(((65.0, 0.0),), 2.0, prop("p1", 0.0, 35.0))
    return toppling_results(LEVELS, joints, TopplingOptions(water=water))


def _toe():
    """The height of the toe of the variant and the angle of its base, from its section."""

    section = toppling_section(UNIFORM, slope_geometry(UNIFORM), 1, 60.0, 2.5, EQUAL_AREA)
    return section.heights[0], section.base_angle


# ------------------------------------------------------------ T1: in the core


def test_t1_the_water_that_lifts_the_toe_is_said_with_the_ratio_of_the_closed_form():
    """RF-2: under 40 kPa the toe (block 1, 1.05 m high, on a base at 30°) is lifted: the water pushes its base
    40 · 2.5 = 100 kN/m and its weight presses it 26 · 2.5 · h · cos 30° = 59.1 kN/m; it topples even at F = 0.1. Under
    90 kPa, the same toe with 2.25 times the water."""

    height, alpha = _toe()
    assert math.isclose(alpha, 30.0, abs_tol=1e-9) and abs(height - 1.05) < 0.01, (height, alpha)
    for pressure in (40.0, 90.0):
        data = _uniform(pressure)
        [row] = data["orientations"]
        assert row["fs"] == LOWEST and row["limited"] == "lower"
        found = row["lower_limit"]
        assert found["block"] == 1 and found["mode"] == "toppling" and found["cause"] == "water", found
        ratio = pressure / (26.0 * height * math.cos(math.radians(alpha)))
        assert math.isclose(found["uplift_ratio"], ratio, rel_tol=1e-9), (found["uplift_ratio"], ratio)
        toe = row["blocks"][0]
        assert toe["base_normal"] < 0.0 and toe["mode"] == "toppling"
        assert math.isclose(toe["base_normal"], 26.0 * 2.5 * height * math.cos(math.radians(alpha)) - pressure * 2.5,
                            rel_tol=1e-9)
    assert abs(_uniform(40.0)["orientations"][0]["lower_limit"]["uplift_ratio"] - 1.69) < 0.005


def test_t1_a_toe_that_bears_on_its_base_says_nothing_and_its_factor_is_that_of_the_review():
    """RF-3, RF-4: under 10 kPa the water pushes the base 25 kN/m, less than the 59.1 of the weight: FS 0.639, the one
    of the review, and no note; the seven levels of the phreatic surface keep the factors of the review, with no jump
    and no note."""

    data = _uniform(10.0)
    [row] = data["orientations"]
    assert abs(row["fs"] - 0.639175365995548) < 1e-6 and row["limited"] is None and row["lower_limit"] is None
    for depth, expected in LEVEL_FS.items():
        [row] = _level(depth)["orientations"]
        assert abs(row["fs"] - expected) < 1e-6, (depth, row["fs"], expected)
        assert row["limited"] is None and row["lower_limit"] is None
    series = [LEVEL_FS[d] for d in sorted(LEVEL_FS, reverse=True)]
    assert max(series) - min(series) < 0.03  # no jump: from 0.726 to 0.706


def test_t1_a_toe_without_strength_enough_is_said_so():
    """RF-2: dry, with φ 1° and no cohesion the toe bears on its base and slides at tan 1° / tan 30° ≈ 0.03 < 0.1: it
    fails even with its strengths multiplied by 10; no ratio."""

    joints = toppling_joints(((60.0, 0.0),), 2.5, prop("p1", 0.0, 1.0))
    [row] = toppling_results(UNIFORM, joints)["orientations"]
    assert row["limited"] == "lower"
    found = row["lower_limit"]
    assert found["cause"] == "strength" and found["uplift_ratio"] is None and found["block"] == 1, found
    assert found["mode"] in ("toppling", "sliding") and row["blocks"][0]["base_normal"] > 0.0


def test_t1_a_toe_lifted_by_another_force_is_said_so():
    """RF-2: a force on the toe, away from its base and twice what its weight presses it, lifts it: «lifted», not the
    water."""

    height, alpha = _toe()
    a = math.radians(alpha)
    pull = 2.0 * 26.0 * 2.5 * height * math.cos(a)
    up = (-math.sin(a), math.cos(a))  # across the base, away from it

    def active(_number, section):
        x, z = section.to_section(1.25, section.base_level(0))
        return [[(pull * up[0], pull * up[1], x, z)]] + [[] for _ in section.heights[1:]]

    [row] = toppling_results(UNIFORM, _uniform_joints(0.0), TopplingOptions(active=active))["orientations"]
    assert row["limited"] == "lower"
    found = row["lower_limit"]
    assert found["cause"] == "lifted" and found["uplift_ratio"] is None and found["block"] == 1, found


def test_t1_the_upper_limit_says_nothing():
    """RF-3: a joint stable up to 25 is limited above, not below: no note."""

    joints = toppling_joints(((60.0, 0.0),), 2.5, prop("p1", 5000.0, 60.0, 5000.0))
    [row] = toppling_results(UNIFORM, joints)["orientations"]
    assert row["limited"] == "upper" and row["lower_limit"] is None


# ------------------------------------------------------------ T2: in the API, the details, the report and the status bar

NOTE_40 = ("Block 1 fails (toppling) even at the lower limit of the factor of safety, 0.1: the water pushes its base "
           "1.69 times as hard as its weight presses it, and lifts it")
NOTE_40_ES = ("El bloque 1 falla (vuelco) incluso con el límite inferior del factor de seguridad, 0.1: el agua empuja su "
              "base 1.69 veces lo que la aprieta su peso, y lo levanta")


def _project(pressure):
    from ogr_suprablock.core.project.model import default_project

    project = default_project("metric_kpa")
    return (project.with_section("slope", UNIFORM).with_section("joints", _uniform_joints(pressure))
            .with_section("water", Water(groundwater=Groundwater(CUSTOM_PRESSURE))))


def _computed(pressure):
    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.workspace import Workspace
    from ogr_suprablock.core.project.document import Document

    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(_project(pressure)))
    call(workspace, "settings_set", project_id=pid, analyses={"wedge": False, "planar": False, "toppling": True})
    call(workspace, "compute", project_id=pid)
    return workspace, pid


def test_t2_the_details_say_which_block_fails_and_why_in_both_languages():
    """RF-2: ``result_details`` of the joint at the lower limit gives the sentence, in English and in Spanish."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.gui.report.translate import report_translator

    workspace, pid = _computed(40.0)
    details = call(workspace, "result_details", project_id=pid, analysis="toppling")
    assert details["lower_limit_note"] == NOTE_40, details["lower_limit_note"]
    spanish = call(workspace, "result_details", project_id=pid, analysis="toppling", translate=report_translator("es"))
    assert spanish["lower_limit_note"] == NOTE_40_ES, spanish["lower_limit_note"]


def test_t2_the_other_causes_and_no_cause_are_said_or_not():
    """RF-2, RF-3: the sentences of the other causes; nothing out of the limit, for a wedge or a planar row, or for a
    result saved before R01-28 (without ``lower_limit``)."""

    from ogr_suprablock.api.ops import call
    from ogr_suprablock.api.ops.results import lower_limit_note_of

    lifted = {"lower_limit": {"block": 3, "mode": "sliding", "cause": "lifted", "uplift_ratio": None}}
    assert lower_limit_note_of(lifted) == ("Block 3 fails (sliding) even at the lower limit of the factor of safety, "
                                           "0.1: the forces on it lift it off its base")
    weak = {"lower_limit": {"block": 1, "mode": "toppling", "cause": "strength", "uplift_ratio": None}}
    assert lower_limit_note_of(weak) == ("Block 1 fails (toppling) even at the lower limit of the factor of safety, "
                                         "0.1: it does not stand with its strengths multiplied by 10")
    assert lower_limit_note_of({"lower_limit": None}) == "" and lower_limit_note_of({"fs": 0.1}) == ""
    workspace, pid = _computed(10.0)
    assert call(workspace, "result_details", project_id=pid, analysis="toppling")["lower_limit_note"] == ""


def test_t2_the_report_says_it_under_the_minimum_and_in_the_data_of_the_joint():
    from ogr_suprablock.api.ops import call

    workspace, pid = _computed(40.0)
    text = call(workspace, "report_html", project_id=pid)["html"]
    assert text.count(NOTE_40) == 2, text.count(NOTE_40)  # under the minimum FS and in the data of the joint seen
    workspace, pid = _computed(10.0)
    assert "lower limit of the factor of safety" not in call(workspace, "report_html", project_id=pid)["html"]


def test_t2_the_details_panel_and_the_status_bar_show_it():
    from _gui import program
    from ogr_ui.i18n import set_language

    with program() as app:
        window = app.new_project()
        window.document.edit("Water", _project(40.0))
        window.apply_settings({"analyses": {"wedge": False, "planar": False, "toppling": True}})
        window.changed()
        window.views.activate("toppling")
        details = window.views.tab("toppling").details
        assert not details.lower_limit_note.isHidden() and details.lower_limit_note.text() == NOTE_40
        slot = window.status_slots["toppling"]
        assert slot.text() == "Toppling FS: ≤ 0.100", slot.text()
        assert slot.toolTip().endswith("The factor of safety of the toppling is kept between 0.1 and 25.\n" + NOTE_40)
        set_language("es")
        window = app.new_project()
        window.document.edit("Water", _project(40.0))
        window.apply_settings({"analyses": {"wedge": False, "planar": False, "toppling": True}})
        window.changed()
        assert window.status_slots["toppling"].toolTip().endswith(NOTE_40_ES)
        window = app.new_project()
        window.document.edit("Water", _project(10.0))
        window.apply_settings({"analyses": {"wedge": False, "planar": False, "toppling": True}})
        window.changed()
        window.views.activate("toppling")
        assert window.views.tab("toppling").details.lower_limit_note.isHidden()
        assert "0.1:" not in window.status_slots["toppling"].toolTip()
