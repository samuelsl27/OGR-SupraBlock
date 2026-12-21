# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R02-02: without the efficiency, a bolt that gets shorter (mode F) does not push the block.

Problem 2 of §2.2 of the verification manual of planar sliding (slope 65° of 33 m, plane 55°, φ 35°, c 0, γ 26,
per metre: W 3311.32 kN, FS 0.4903 without support), with a mechanically anchored spot bolt of 3000 kN (anchorage,
steel and plate; shear capacity 1500 kN), 36 m, trend 0, passive or active. The program of reference measured by
hand (the review of 2026-12-19, batch x4: the efficiency is not kept in its file): its FS to 3 decimals and its
driving and resisting forces to 0.01 kN. At 60° the bolt forms 65° with the sliding direction and gets shorter: the
reference applies nothing, against the table of its own help, which OGR-CoreBlock followed until v0.1.24 (its spec
008, change of 2026-12-20). Not to be changed to make a change pass (AGENTS.md, «No hagas»).
"""

from __future__ import annotations

import math

from ogr_suprablock.core.planar.analysis import PlanarOptions, planar_results
from ogr_suprablock.core.support.model import TREND_PLUNGE, BoltProperty, SpotBolt, Support, default_parameters

import test_planar_validation as planar_cases

#: anchorage, steel and plate 3000 kN, no bonded length, shear 1500 kN
ANCHOR = (3000.0, 3000.0, 3000.0, 0.0, math.inf, 1500.0)
#: (plunge, active, use shear, efficiency or None, FS, driving, resisting) of the reference, by hand
REFERENCE = (
    (25.0, False, False, None, 1.445, 2712.48, 3919.55),
    (25.0, False, False, "cosine", 0.656, 2712.48, 1779.59),
    (25.0, False, False, "linear", 1.445, 2712.48, 3919.55),
    (25.0, True, False, None, 1.551, 2191.53, 3398.61),
    (25.0, True, False, "cosine", 0.644, 2622.01, 1689.13),
    (60.0, False, False, None, 0.490, 2712.48, 1329.90),  # the defect: 0.7247 (2712.48 / 1965.86)
    (60.0, True, False, None, 0.490, 2712.48, 1329.90),  # the defect: 0.8124 (3980.33 / 3233.71)
    (60.0, False, False, "cosine", 0.490, 2712.48, 1329.90),
    (60.0, False, False, "linear", 0.490, 2712.48, 1329.90),
    (60.0, True, False, "cosine", 0.490, 2712.48, 1329.90),
    (60.0, True, False, "linear", 0.490, 2712.48, 1329.90),
    *((plunge, False, True, method, 1.043, 2712.48, 2829.90) for plunge in (25.0, 60.0)
      for method in (None, "cosine", "linear")),
    *((plunge, True, True, method, 1.097, 1212.48, 1329.90) for plunge in (25.0, 60.0)
      for method in (None, "cosine", "linear")),
)


def _block(plunge: float, active: bool, shear: bool, method: str | None) -> dict:
    prop = BoltProperty("b1", "Bolt", "#0072b2", "mechanically_anchored",
                        {**default_parameters(), "mechanically_anchored": ANCHOR}, active=active,
                        use_efficiency=method is not None, efficiency=method or "cosine", use_shear=shear)
    spot = SpotBolt("b1", 36.0, TREND_PLUNGE, 0.0, plunge, horizontal=0.0, vertical=10.0)
    [found] = planar_results(planar_cases._slope(65.0, 33.0), planar_cases._joints(55.0),
                             PlanarOptions(support=Support((prop,), spot_bolts=(spot,))))["blocks"]
    assert len(found["support"]["bolts"]) == 1
    return found


def test_the_factors_and_the_forces_of_the_reference():
    """RF-1, RF-2: the 23 cases measured in the reference, FS to ±0.0005 and forces to ±0.005 kN (the digits it
    prints)."""

    for plunge, active, shear, method, fs, driving, resisting in REFERENCE:
        found = _block(plunge, active, shear, method)
        case = (plunge, active, shear, method, found["fs"], found["driving_force"], found["resisting_force"])
        assert abs(found["fs"] - fs) <= 5e-4, case
        assert abs(found["driving_force"] - driving) <= 0.0051, case
        assert abs(found["resisting_force"] - resisting) <= 0.0051, case


def test_a_bolt_that_gets_shorter_applies_nothing_and_fails_by_compression():
    """RF-1: at 60°, without efficiency nor shear, passive and active: mode F, no force, compression; the block as
    without the bolt (0.4903, the FS of the manual without support)."""

    for active in (False, True):
        found = _block(60.0, active, False, None)
        [bolt] = found["support"]["bolts"]
        assert (bolt["deformation"], bolt["failure"], bolt["magnitude"]) == ("F", "compression", 0.0), bolt
        assert abs(found["fs"] - 0.4903) < 1e-4


def test_a_bolt_across_the_sliding_keeps_its_whole_tension():
    """RF-2: at 35° the bolt is normal to the plane (mode E): without efficiency nor shear it keeps its whole tension,
    as the table of the help says, all of it normal: R = W cos 55° tan 35° + 3000 tan 35° (Hoek and Bray 1981, plane
    failure with an anchor normal to the plane)."""

    weight = 3311.321
    resisting = (weight * math.cos(math.radians(55.0)) + 3000.0) * math.tan(math.radians(35.0))
    driving = weight * math.sin(math.radians(55.0))
    for active in (False, True):
        found = _block(35.0, active, False, None)
        [bolt] = found["support"]["bolts"]
        assert (bolt["deformation"], bolt["failure"], bolt["magnitude"]) == ("E", "tensile", 3000.0), bolt
        assert abs(found["resisting_force"] - resisting) < 0.01 and abs(found["driving_force"] - driving) < 0.01
        assert abs(found["fs"] - resisting / driving) < 1e-5
