# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, RF-25: the unit system of the project moves the number written, never the value kept.

External reference: the exact definitions of OGR-CoreBlock 012 (NIST SP 811, appendix B):
1 ft = 0.3048 m, so 15 m = 49.2126 ft; 1 lbf/ft³ = 0.1570874638462 kN/m³, so 26 kN/m³ = 165.514
lbs/ft³. Tolerance: the exact text with the default decimals of the
unit (2; 5 in MPa, so that a step is 0.01 kPa as in kPa: OGR-CoreBlock 012, RF-12).
"""

from __future__ import annotations

from _fakes import CALLS, WEDGE, analyses

from ogr_suprablock.api import units
from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace


def test_a_value_is_written_in_the_system_of_the_project():
    assert units.write(15.0, "length", "metric_kpa") == "15.00 m"
    assert units.write(15.0, "length", "imperial_psf") == "49.21 ft"
    assert units.write(26.0, "unit_weight", "imperial_psf") == "165.51 lbs/ft³"
    assert units.write(100.0, "stress", "metric_mpa") == "0.10000 MPa"  # 5 in MPa since OGR-CoreBlock v0.1.26
    assert units.label("metric_kpa") == "Metric, stress as kPa"
    assert units.UNIT_KEYS[1] == units.DEFAULT_UNITS == "metric_kpa" and len(units.UNIT_KEYS) == 6


def test_changing_the_system_keeps_every_internal_value_is_undone_and_leaves_results_current():
    with analyses(WEDGE):
        workspace = Workspace()
        pid = call(workspace, "project_new")["project_id"]
        before = workspace.get(pid).project
        changed = call(workspace, "settings_set", project_id=pid, units="imperial_psf")
        after = workspace.get(pid).project
        # review R02-04: but for the automatic slope length, 25 ft now, which moves no result without its box
        from dataclasses import replace

        assert after.section("slope") == replace(before.section("slope"), automatic_length=7.62)
        assert not after.section("slope").face.use_default_length
        assert {k: v for k, v in after.sections.items() if k != "slope"} == \
            {k: v for k, v in before.sections.items() if k != "slope"} and after.units == "imperial_psf"
        assert changed["modified"] and changed["out_of_date"] == [] and CALLS == ["wedge"]
        assert call(workspace, "undo", project_id=pid)["units"] == "metric_kpa"
