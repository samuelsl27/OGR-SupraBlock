# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, «Validación» (a) and (a'), rule 1: the report of the default project against the reference program and
against the model.

(a) Capture 131 of the reference program (in `../Referencias/`, not named: rule 9): the results summary of its report
for the default project gives the minimum factor of safety of the wedge 0.989, of the planar failure 1.213 and of the
toppling 0.85; with the three decimals of the options, 0.989, 1.213 and 0.850.

(a') Every datum of the model in the report, with its unit; in an imperial project, converted with the definitions of
the units (1 ft = 0.3048 m, 1 lbf = 4.4482216152605 N, exact), not with the converter of the program.
"""

from __future__ import annotations

import html
import re

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project

FT = 0.3048
LBF = 4.4482216152605


def _report_text(units="metric_kpa") -> str:
    workspace = Workspace(auto_compute=True)
    pid = workspace.add(Document(default_project(units)))
    call(workspace, "compute", project_id=pid)
    found = call(workspace, "report_html", project_id=pid)["html"].split("<body>", 1)[1]
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", found)))


def test_the_results_summary_of_capture_131():
    text = _report_text()
    assert "Wedge Analysis Minimum FS 0.989" in text
    assert "Planar Analysis Minimum FS 1.213" in text
    assert "Toppling Analysis Minimum FS 0.850" in text


def test_the_data_of_the_model_with_their_units():
    text = _report_text()
    for expected in ("Unit system Metric, stress as kPa", "Design factor of safety 1.000", "Design standard No standard",
                     "Slope face Dip 65.00° Dip direction 185.00° Height 15.00 m Overhanging No Slope length 25.00 m",
                     "Upper face Dip 0.00° Dip direction 185.00° Bench width 7.50 m",
                     "Overall base inclination 36.00°", "Tension crack in the model No", "Unit weight 26.00 kN/m³",
                     "1 45.00° 125.00° Joint property 1", "2 70.00° 225.00° Joint property 1",
                     "3 30.00° 185.00° Joint property 1", "4 60.00° 5.00° Joint property 1",
                     "Sliding joint lateral limits 20.00°", "Joint spacing 2.40 m",
                     "Toppling joint lateral limits 30.00°", "Base joint property Joint property 1",
                     "Cohesion (c) 0.00 kPa", "Friction angle (φ) 35.00°", "Tensile strength (σt) 0.00 kPa",
                     "Waviness angle (i) 0.00°"):
        assert expected in text, expected


def test_an_imperial_project_writes_the_data_converted():
    text = _report_text("imperial_psf")
    height = 15.0 / FT
    weight = 26.0 * 1000.0 / LBF * FT ** 3  # kN/m³ → lbf/ft³
    spacing = 2.4 / FT
    assert f"Height {height:.2f} ft" in text and f"Unit weight {weight:.2f} lbs/ft³" in text
    assert f"Joint spacing {spacing:.2f} ft" in text and "Dip 65.00°" in text
    assert "Wedge Analysis Minimum FS 0.989" in text  # a factor has no unit
