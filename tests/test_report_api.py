# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 016, RF-1, RF-2, RF-4 to RF-10, RF-15, RF-17, RF-18 by the API: the project summary and the options of the report
in one step that undoes, the report as HTML (its sections, what hides them, every option moving it, its language),
and saving it."""

from __future__ import annotations

import html
import re
import tempfile
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import ogr_coreblock
from ogr_ui.i18n import current_language

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project


def _workspace(project=None, auto=False):
    workspace = Workspace(auto_compute=auto)
    return workspace, workspace.add(Document(project or default_project("metric_kpa")))


def _error(workspace, project_id, name, **arguments):
    try:
        call(workspace, name, project_id=project_id, **arguments)
    except ProjectError as error:
        return error.said
    raise AssertionError(f"{name} should have been refused")


# ------------------------------------------------------------ the project summary (RF-1)


def test_the_summary_changes_in_one_step_that_undoes():
    workspace, pid = _workspace()
    found = call(workspace, "summary_get", project_id=pid)
    assert found == {"title": "", "analysis": "", "author": "", "company": "", "created": "",
                     "comments": ["", "", "", "", ""]}
    got = call(workspace, "summary_set", project_id=pid, title="Cut 3", author="S. Sáez",
               comments=["North wall", "", "", "", ""], created="1999-01-01T00:00:00")
    assert got["title"] == "Cut 3" and got["author"] == "S. Sáez" and got["comments"][0] == "North wall"
    assert got["created"] == ""  # the date is not changed by hand
    assert workspace.get(pid).history.steps() == ["Project summary"]
    assert _error(workspace, pid, "summary_set", comments=["a"] * 6).code == "field.count"
    assert _error(workspace, pid, "summary_set", colour="red").code == "field.unknown"
    call(workspace, "undo", project_id=pid)
    assert call(workspace, "summary_get", project_id=pid)["title"] == ""


def test_a_new_project_has_its_date_and_the_author_and_company_of_the_user():
    workspace = Workspace(auto_compute=False)
    before = datetime.now().replace(microsecond=0)
    new = call(workspace, "project_new", defaults={"summary": {"author": "Ana", "company": "UPCT"}})
    found = call(workspace, "summary_get", project_id=new["project_id"])
    assert before <= datetime.fromisoformat(found["created"]) <= datetime.now()
    assert (found["author"], found["company"], found["title"]) == ("Ana", "UPCT", "")
    assert not workspace.get(new["project_id"]).modified


# ------------------------------------------------------------ the options of the report (RF-18) and its language (RF-10)


def test_the_options_change_in_one_step_that_undoes():
    workspace, pid = _workspace()
    found = call(workspace, "report_options_get", project_id=pid)
    assert found["sections"]["slope"] and found["style"] == "sans" and found["comments"] == []
    got = call(workspace, "report_options_set", project_id=pid, sections={"slope": False}, watermark="DRAFT")
    assert not got["sections"]["slope"] and got["sections"]["water"] and got["watermark"] == "DRAFT"
    assert workspace.get(pid).history.steps() == ["Report options"]
    assert _error(workspace, pid, "report_options_set", sections={"index": True}).code == "field.unknown"
    assert _error(workspace, pid, "report_options_set", table_rows=0).code == "field.between"
    call(workspace, "undo", project_id=pid)
    assert call(workspace, "report_options_get", project_id=pid)["sections"]["slope"]


def test_the_translator_gives_the_spanish_without_changing_the_language():
    from ogr_suprablock.gui.report.translate import report_language, report_translator

    before = current_language()
    spanish = report_translator("es")
    assert spanish("Results Summary") == "Resumen de resultados" and current_language() == before
    assert report_translator("en")("Results Summary") == "Results Summary"
    assert report_language("") == before and report_language("es") == "es"


# ------------------------------------------------------------ the report (RF-2, RF-4, RF-8, RF-10)


def _report(workspace, pid, **arguments) -> dict:
    return call(workspace, "report_html", project_id=pid, **arguments)


def _text(found: dict) -> str:
    """The text of the report without its tags and its style sheet."""

    body = found["html"].split("<body>", 1)[1]
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)))


def test_each_box_hides_its_section_and_the_table_of_contents_follows():
    workspace, pid = _workspace(auto=True)
    call(workspace, "compute", project_id=pid)
    found = _report(workspace, pid)
    keys = [s["key"] for s in found["sections"]]
    assert keys == ["project_summary", "project_settings", "slope", "joint_orientations", "joint_properties",
                    "results_summary", "block_data", "block_table"]
    # decision 6: no water, loads, support nor figures in the default project: they hide themselves
    assert found["hidden"] == ["water", "loads", "bolt_properties", "bolt_patterns", "spot_bolts", "shotcrete",
                               "figures"]
    assert 'href="#sec-slope"' in found["html"] and 'name="sec-slope"' in found["html"]
    for key in keys + ["cover", "toc", "title"]:
        call(workspace, "report_options_set", project_id=pid, sections={key: False})
        less = _report(workspace, pid)
        assert key not in [s["key"] for s in less["sections"]], key
        assert f'name="sec-{key}"' not in less["html"] and f'href="#sec-{key}"' not in less["html"], key
        call(workspace, "undo", project_id=pid)


def test_the_cover_without_a_title_takes_the_name_and_the_summary_goes_on_it():
    workspace, pid = _workspace()
    found = _report(workspace, pid)
    assert found["title"] == "Project 1" and "Project 1" in found["footer"]
    workspace.get(pid).path = Path("C:/projects/Corta norte.ogrsb")
    assert _report(workspace, pid)["title"] == "Corta norte"
    call(workspace, "summary_set", project_id=pid, title="Cut 3", author="S. Sáez", company="UPCT",
         analysis="Wedges of the north wall")
    found = _report(workspace, pid)
    text = _text(found)
    assert found["title"] == "Cut 3" and found["footer"].startswith("Cut 3 · S. Sáez · UPCT")
    assert "OGR SupraBlock Analysis Report" in text and "Wedges of the north wall" in text and "UPCT" in text


def test_every_option_moves_the_report():
    """Rule 7: the style, the picture of the cover, the page breaks, the comments, the rows of the table and the
    header each change what is made."""

    workspace, pid = _workspace(auto=True)
    call(workspace, "compute", project_id=pid)
    png = b"\x89PNG\r\n\x1a\nfake"
    base = _report(workspace, pid, cover_png=png)
    assert "data:image/png;base64" in base["html"]

    def changed(**fields):
        call(workspace, "report_options_set", project_id=pid, **fields)
        found = _report(workspace, pid, cover_png=png)
        call(workspace, "undo", project_id=pid)
        return found

    assert "Cambria" in changed(style="serif")["html"] and "Cambria" not in base["html"]
    assert "data:image/png;base64" not in changed(cover_image=False)["html"]
    assert changed(page_breaks=True)["html"].count("page-break-before") > base["html"].count("page-break-before")
    commented = changed(comments=[{"after": "slope", "text": "Checked on site"}])["html"]
    assert commented.index("Checked on site") > commented.index('name="sec-slope"')
    assert commented.index("Checked on site") < commented.index('name="sec-joint_orientations"')
    assert changed(header="Draft for review")["header"] == "Draft for review" and base["header"] == "Project 1"


def test_figures_go_in_their_section_with_their_caption():
    workspace, pid = _workspace()
    found = _report(workspace, pid, figures=[("Wedge Analysis", b"\x89PNGone"), ("Stereonet", b"\x89PNGtwo")])
    assert [s["key"] for s in found["sections"]][-1] == "figures"
    assert "Figure 1. Wedge Analysis" in _text(found) and "Figure 2. Stereonet" in _text(found)


def test_the_report_in_spanish_while_the_window_is_in_english():
    from ogr_suprablock.gui.report.translate import report_translator

    workspace, pid = _workspace(auto=True)
    call(workspace, "compute", project_id=pid)
    found = _report(workspace, pid, translate=report_translator("es"), language="es")
    text = _text(found)
    assert 'lang="es"' in found["html"] and current_language() == "en"
    for spanish in ("Resumen de resultados", "Ajustes del proyecto", "Buzamiento", "Cara del talud", "Cuña"):
        assert spanish in text, spanish
    assert "Results Summary" not in text and "Slope face" not in text


# ------------------------------------------------------------ water, loads and support (RF-4, decision 6)


def test_the_water_the_loads_and_the_support_appear_with_their_values():
    workspace, pid = _workspace(auto=True)
    call(workspace, "slope_properties_set", project_id=pid, compute=False,
         water={"groundwater": {"method": "elevation", "elevation": -5.0, "hu": 0.5}})
    call(workspace, "seismic_load_set", project_id=pid, compute=False, horizontal=0.12)
    call(workspace, "point_loads_set", project_id=pid, compute=False,
         loads=[{"trend": 0.0, "plunge": 90.0, "magnitude": 150.0, "face": "upper_face", "height_below_crest": 0.0,
                 "distance_from_crest": 3.0}])
    call(workspace, "bolt_patterns_set", project_id=pid, compute=False, patterns=[{"property": "b1", "length": 12.0}])
    call(workspace, "spot_bolts_set", project_id=pid, compute=False, bolts=[{"property": "b1", "vertical": 4.0}])
    call(workspace, "shotcrete_set", project_id=pid, compute=False, apply=True, thickness=0.15)
    found = _report(workspace, pid)
    assert found["hidden"] == ["block_data", "block_table", "figures"]  # nothing computed yet
    text = _text(found)
    for expected in ("Elevation", "-5.00 m", "Hu 0.50", "Seismic load", "0.12", "Point loads", "150.00 kN",
                     "3.00 m", "Bolt property 1", "Mechanically anchored", "100.00 kN", "Pattern 1", "12.00 m",
                     "Spot bolt 1", "4.00 m", "Thickness 0.15 m"):
        assert expected in text, expected
    assert "The results do not belong to the model: compute first" in text


# ------------------------------------------------------------ the results (RF-5, RF-7)


def test_the_favourable_forces_are_named_in_the_results():
    """RF-7, B11: the cohesion and the passive support of the critical blocks, by name, in the summary and the data."""

    workspace, pid = _workspace(auto=True)
    joints = call(workspace, "joints_get", project_id=pid)["joints"]
    prop = joints["properties"][0]
    prop["parameters"]["mohr_coulomb"][0] = 10.0
    call(workspace, "joint_properties_set", project_id=pid, properties=joints["properties"], compute=True)
    text = _text(_report(workspace, pid))
    assert "Forces that can only raise the factor of safety: cohesion" in text  # R01-10, RF-3: no internal code
    call(workspace, "shotcrete_set", project_id=pid, apply=True)
    assert "cohesion, shotcrete" in _text(_report(workspace, pid))


def test_a_long_table_gives_the_blocks_of_least_factor_and_says_so():
    workspace, pid = _workspace(auto=True)
    call(workspace, "compute", project_id=pid)
    # the planar failure and the wedge have one block each by default: the toppling joint table has one row too, so
    # one row allowed is the limit and nothing is said
    call(workspace, "report_options_set", project_id=pid, table_rows=1)
    assert "blocks of least factor of safety" not in _text(_report(workspace, pid))
    joints = call(workspace, "joints_get", project_id=pid)["joints"]
    joints["families"][0]["orientations"].append({"dip": 50.0, "dip_direction": 160.0, "property": "p1",
                                                  "statistics": None})
    call(workspace, "joint_orientations_set", project_id=pid, families=joints["families"], basal=joints["basal"],
         compute=True)
    table = call(workspace, "results_table", project_id=pid, analysis="wedge")
    assert table["total"] > 1
    text = _text(_report(workspace, pid))
    # one row shown: in the singular (review R01-23, RF-3; it said «The 1 blocks of least…»)
    assert f"The block of least factor of safety of {table['total']}" in text
    least = min(r["cells"][1] for r in table["rows"])
    assert f"{least:.3f}" in text


def test_a_probabilistic_report_says_the_sampling_and_keeps_the_stable_ones_apart():
    """RF-5, RF-7: the method, the samples and the seed of the result; the blocks stable without limit apart (B11)."""

    from ogr_suprablock.core.probabilistic.distribution import Distribution

    project = default_project("metric_kpa")
    joints = project.section("joints")
    prop = replace(joints.properties[0], distributions={"friction_angle": Distribution("normal", 5.0, 15.0, 15.0)})
    project = project.with_section("joints", replace(joints, properties=(prop,) + tuple(joints.properties[1:])))
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=True, samples=20))
    workspace, pid = _workspace(project)
    call(workspace, "compute", project_id=pid, analyses=["wedge"])
    text = _text(_report(workspace, pid))
    summary = call(workspace, "probabilistic_summary", project_id=pid)["summaries"]["wedge"]
    # R01-08, RF-4: each probability with its division, the two of the summary
    failure, sliding = summary["probability_of_failure"], summary["probability_of_sliding"]
    assert f"Wedge: probability of failure (FS < 1.000, failed / generated) {failure:.4f}" in text
    assert f"Wedge: probability of sliding (failed / valid) {sliding:.4f}" in text
    assert abs(failure - summary["failed"] / summary["generated"]) < 1e-12
    assert abs(sliding - summary["failed"] / summary["valid"]) < 1e-12
    assert "Sampling: Latin Hypercube, 20 samples, seed 10116" in text
    assert f"Blocks generated {summary['generated']}" in text and f"Valid blocks {summary['valid']}" in text
    if summary["infinite"]:
        assert f"{summary['infinite']} blocks are stable whatever the forces" in text


def test_the_filter_the_mode_filter_and_the_scaling_used_are_written():
    """RF-5: what changed the results is said."""

    workspace, pid = _workspace(auto=True)
    call(workspace, "mode_filter_set", project_id=pid, applied=True, stable=False, compute=False)
    call(workspace, "scale_set", project_id=pid, analysis="wedge", limits={"volume": {"active": True, "value": 50.0}},
         compute=True)
    call(workspace, "quick_filter_apply", project_id=pid, fs=[0.0, 5.0])
    text = _text(_report(workspace, pid))
    assert "Failure mode filter Infinitely stable" in text
    assert "Failure mode filter applied: it excludes Infinitely stable" in text
    assert "Blocks scaled to: volume: 50.00 m³" in text
    assert "Result filter applied: Quick filter" in text
    assert f"OGR-CoreBlock {ogr_coreblock.__version__}" in text


# ------------------------------------------------------------ saving (RF-9, RF-15)


def test_the_html_is_saved_and_a_path_that_cannot_be_written_says_why():
    workspace, pid = _workspace()
    folder = Path(tempfile.mkdtemp(prefix="ogr-suprablock-report-"))
    target = folder / "Informe ñandú.html"
    done = call(workspace, "report_save", project_id=pid, path=str(target))
    assert done["path"] == str(target) and "slope" in done["sections"]
    assert target.read_text(encoding="utf-8").startswith("<!DOCTYPE html>")
    said = _error(workspace, pid, "report_save", path=str(folder))  # a folder is no file
    assert said.code == "report.not_written" and folder.name in said.english


def test_a_count_has_no_decimals_and_a_rest_of_rounding_is_zero():
    """Decision 14 (review of the PDFs): «Number of Blocks 9», not 9.00; a force that is the rest of a sum that is zero
    (4e-14 kN/m) is 0.00, not 0.00000000."""

    workspace, pid = _workspace(auto=True)
    call(workspace, "compute", project_id=pid)
    details = call(workspace, "result_details", project_id=pid, analysis="toppling")
    assert next(i for i in details["items"] if i["key"] == "block_count")["text"] == "9"
    blocks = call(workspace, "toppling_blocks", project_id=pid)
    texts = [t for row in blocks["rows"] for t in row["texts"]]
    assert not any(t.startswith(("0.000", "-0.000")) for t in texts), texts
    assert "Number of Blocks 9 " in _text(_report(workspace, pid))
