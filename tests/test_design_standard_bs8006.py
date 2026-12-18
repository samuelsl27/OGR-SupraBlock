# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-20, RF-1: BS 8006-1:2010, section 7 (reinforced slopes), the predefined standard of OGR-CoreBlock 009
(RF-4, change of 2026-12-17), in this program: it gives the factor of safety of a closed form with the factors of
its table 21, moves the number (rule 7), is named in both languages in the report and is kept in the project.

The closed form (rule 1): the planar failure of a dry slope with a horizontal upper face, per metre (Hoek and Bray
1981, ch. 7): W = γ H² (cot ψp − cot ψf) / 2, A = H / sin ψp, FS = (c′/fms A + ffs W cos ψp tan φ′/fms) /
(ffs W sin ψp), with ffs = 1.5 on the weight, fms = 1.6 on c′ and 1.0 on tan φ′ (BS 8006-1:2010, table 21)."""

from __future__ import annotations

import math
from dataclasses import replace

from ogr_coreblock.design import NONE, STANDARDS
from ogr_ui.i18n import set_language

from ogr_suprablock.core.joints.model import Orientation, default_joints, with_family
from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.project.sections import SETTINGS, STANDARD_NAMES
from ogr_suprablock.core.slope.model import Slope, SlopeFace, UpperFace
from ogr_suprablock.core.toppling.analysis import TopplingOptions, toppling_results
from ogr_suprablock.core.wedge.analysis import WedgeOptions, wedge_results

from test_wedge_analysis import TUTORIAL_1, TUTORIAL_1_JOINTS

KEY = "bs_8006_1_2010_section_7"
#: the slope of the review: 20 m at 50°, a joint at 35° with c′ 10 kPa and φ′ 32°, γ 26 kN/m³, one metre
HEIGHT, FACE, PLANE, UNIT_WEIGHT, COHESION, FRICTION = 20.0, 50.0, 35.0, 26.0, 10.0, 32.0


def _slope():
    joints = with_family(default_joints(), 0, orientations=(Orientation(PLANE, 180.0, "p1"),))
    prop = joints.properties[0]
    joints = replace(joints, properties=(replace(prop, parameters={**prop.parameters,
                                                                    "mohr_coulomb": (COHESION, FRICTION, 0.0)}),))
    slope = Slope(face=SlopeFace(dip=FACE, dip_direction=180.0, height=HEIGHT, length=1.0),
                  upper_face=UpperFace(dip=0.0, dip_direction=180.0, use_default_bench_width=True))
    return slope, joints


def _by_hand(weight_factor: float, cohesion_factor: float, friction_factor: float) -> float:
    p, f = math.radians(PLANE), math.radians(FACE)
    weight = 0.5 * UNIT_WEIGHT * HEIGHT ** 2 * (1.0 / math.tan(p) - 1.0 / math.tan(f))
    area = HEIGHT / math.sin(p)
    w = weight_factor * weight
    return (COHESION / cohesion_factor * area + w * math.cos(p) * math.tan(math.radians(FRICTION)) / friction_factor) \
        / (w * math.sin(p))


def test_the_planar_failure_gives_the_closed_form_with_table_21():
    """RF-1, rule 1: 0.975101413222629 with BS 8006 (weight ×1.5, c′ ÷1.6, tan φ′ ÷1.0) and 1.0908751045693506 without
    a standard; the result says the factor of safety is an over-design factor."""

    slope, joints = _slope()
    plain = planar_results(slope, joints)
    designed = planar_results(slope, joints, PlanarOptions(standard=STANDARDS[KEY]))
    [block] = plain["blocks"]
    [design] = designed["blocks"]
    assert abs(block["fs"] - _by_hand(1.0, 1.0, 1.0)) < 1e-12
    # 1.2 / 0.8 is 1.5 less one ulp in binary (notice of OGR-CoreBlock v0.1.17): compare to 1e-12, not bit for bit
    assert abs(design["fs"] - _by_hand(1.5, 1.6, 1.0)) < 1e-12
    assert abs(design["fs"] - 0.975101413222629) < 1e-12
    assert designed["over_design"] and not plain["over_design"]


def test_bs_8006_moves_the_factor_of_safety_of_the_three_failures():
    """Rule 7: the standard changes the factor of safety of the wedge, the planar block and the toppling of tutorial
    1 with a cohesion of 10 kPa on its joints, and lowers it (without cohesion the weight ×1.5 and tan φ′ ÷1.0 leave
    a Mohr-Coulomb factor of safety as it was)."""

    standard = STANDARDS[KEY]
    joints = replace(TUTORIAL_1_JOINTS, properties=tuple(
        replace(p, parameters={**p.parameters, "mohr_coulomb": (10.0, *p.parameters["mohr_coulomb"][1:])})
        for p in TUTORIAL_1_JOINTS.properties))
    for run, options in ((wedge_results, WedgeOptions), (planar_results, PlanarOptions),
                         (toppling_results, TopplingOptions)):
        plain = run(TUTORIAL_1, joints, options())["min_fs"]
        designed = run(TUTORIAL_1, joints, options(standard=standard))["min_fs"]
        assert plain is not None and designed is not None, run.__name__
        assert designed < plain, (run.__name__, plain, designed)


def test_the_standard_is_named_in_both_languages_in_the_report():
    """RF-1: the name the report and the messages give it, translated: that of OGR-CoreBlock's editor."""

    from _gui import program
    from ogr_coreblock.ui.editors.standards import standard_name as editor_name
    from ogr_ui.i18n import tr as t

    assert STANDARD_NAMES[KEY] == "BS 8006-1:2010, reinforced slopes"
    with program():  # every dictionary of the program and of the core installed
        try:
            for language in ("en", "es"):
                set_language(language)
                assert t(STANDARD_NAMES[KEY]) == editor_name(STANDARDS[KEY]), language
            assert "taludes reforzados" in t(STANDARD_NAMES[KEY])
        finally:
            set_language("en")


def test_a_project_with_bs_8006_is_written_and_read_the_same():
    """RF-1: the project keeps it as a predefined standard, by its key and its fifteen factors (spec 004), and reads
    it back as the standard of the core, read-only."""

    settings = replace(SETTINGS.default(), design_standard=STANDARDS[KEY])
    written = SETTINGS.write(settings)
    assert written["design"]["standard"] == {"name": KEY, "predefined": True,
                                             "factors": list(STANDARDS[KEY].factors)}
    read = SETTINGS.read(written, "model.settings")
    assert read.design_standard is STANDARDS[KEY] or read.design_standard == STANDARDS[KEY]
    assert read.design_standard.predefined and read.design_standard != NONE
