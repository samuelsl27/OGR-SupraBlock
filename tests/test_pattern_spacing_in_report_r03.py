# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""R03-04: the spacing of an optimized bolt pattern in the report, the API, the batch and the guide of the MCP server is
the one the factors of safety were computed with, never the one typed.

The validation of the review: the factors of safety of the report are those of a fixed pattern with the spacing it
prints (1e-9 relative, the three failures), and the four published spacings of tutorial 9 of the program of reference
(rule 9: not named) with the joints that govern it."""

from __future__ import annotations

import html
import re
import tempfile
from dataclasses import replace
from pathlib import Path

from _batch import read_sections, read_workbook, save

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.ops.support import SEARCH_TEXTS
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.joints.model import Family, Joints, Orientation
from ogr_suprablock.core.project.document import Document, State
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.slope.model import Base, Slope, SlopeFace, UpperFace
from ogr_suprablock.core.support.model import RECTANGLE, BoltPattern, Support

from test_support_forces import simple
from test_support_optimize import PATTERN, _project
from test_toppling_analysis import prop

FAILURES = ("wedge", "planar", "toppling")
#: a typed spacing no search of these tests gives
TYPED = dict(horizontal_spacing=7.7, vertical_spacing=6.6)


def _open(project, compute=True):
    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(project))
    if compute:
        call(workspace, "compute", project_id=pid)
    return workspace, pid


def _min_fs(workspace, pid) -> dict:
    return {key: workspace.get(pid).results[key].data["min_fs"] for key in FAILURES}


def _optimization(workspace, pid) -> dict:
    return workspace.get(pid).results["wedge"].data["optimization"]


def _sections(workspace, pid, language="en") -> dict[str, str]:
    """The HTML of each section of the report by its key."""

    arguments = {}
    if language != "en":
        from ogr_suprablock.gui.report.translate import report_translator

        arguments = dict(translate=report_translator(language), language=language)
    body = call(workspace, "report_html", project_id=pid, **arguments)["html"].split("<body>", 1)[1]
    parts = re.split(r'<a name="sec-([a-z_]+)"></a>', body)
    return dict(zip(parts[1::2], parts[2::2]))


def _text(markup: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", markup))).strip()


def _pairs(markup: str) -> dict[str, str]:
    """The rows (name, value) of the tables of two columns."""

    rows = [re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S) for row in re.findall(r"<tr.*?</tr>", markup, re.S)]
    return {_text(row[0]): _text(row[1]) for row in rows if len(row) == 2}


def _number(text: str) -> float:
    return float(text.split()[0].replace(",", ""))


def _fixed(project, horizontal: float, vertical: float):
    """``project`` with its pattern fixed at that spacing."""

    support = project.section("support")
    [pattern] = support.patterns
    return project.with_section("support", replace(support, patterns=(
        replace(pattern, optimize=False, horizontal_spacing=horizontal, vertical_spacing=vertical),)))


def _close(found, expected, relative=1e-9):
    assert abs(found - expected) <= relative * abs(expected), (found, expected)


def _review_case(typed=(2.0, 2.0), **pattern):
    """The case the review found the defect with: grouted dowels, passive; typed 2 × 2 m, found 0.5 × 0.333 m."""

    slope = Slope(face=SlopeFace(65.0, 185.0, 20.0, False, False, 25.0), upper_face=UpperFace(12.0, 185.0, True, 7.5),
                  base=Base(36.0))
    joints = Joints((prop("p1", 5.0, 32.0), prop("p2", 10.0, 28.0)), (Family(
        "f1", "Set 1", "#0072b2", planar_lateral_limits=20.0, toppling_spacing=2.4, toppling_lateral_limits=30.0,
        base_property="p1", orientations=(Orientation(45.0, 125.0, "p1"), Orientation(70.0, 225.0, "p2"),
                                          Orientation(40.0, 185.0, "p1"), Orientation(57.0, 5.0, "p2"))),))
    base = simple(100.0)
    bolt = replace(base, kind="grouted_dowel", active=False, use_efficiency=True, efficiency="cosine",
                   parameters={**base.parameters, "grouted_dowel": (250.0, 80.0, 100.0, 60.0, 4.0, 0.0)})
    arguments = {**dict(optimize=True, layout=RECTANGLE, interval=0.25, ratio=1.5), **pattern}
    project = default_project("metric_kpa").with_section("slope", slope).with_section("joints", joints)
    project = project.with_section("support", Support((bolt,), (BoltPattern(
        "b1", 6.0, horizontal_spacing=typed[0], vertical_spacing=typed[1], **arguments),)))
    return project.with_section("settings", replace(project.section("settings"), design_fs=1.5))


# ------------------------------------------------------------ RF-1 and the validation


def test_rf1_the_factors_of_the_report_are_those_of_a_fixed_pattern_with_the_spacing_it_prints():
    """The case of the review and tutorial 4 with two layouts: the three failures at 1e-9, computed apart with the
    printed spacing (the vertical one of a ratio of 1.5 has no end of decimals: the horizontal over the ratio, both
    printed), and the same factors written. The typed spacing gives others and is nowhere in the section."""

    cases = [_review_case(),
             _project(1.0, replace(PATTERN, **TYPED)),
             _project(1.0, replace(PATTERN, layout=RECTANGLE, ratio=2.0, **TYPED)),
             _project(2.0, replace(PATTERN, interval=0.3, **TYPED))]
    for project in cases:
        workspace, pid = _open(project)
        found = _sections(workspace, pid)
        rows = _pairs(found["bolt_patterns"])
        horizontal, vertical = _number(rows["Horizontal spacing"]), _number(rows["Vertical spacing"])
        said = _optimization(workspace, pid)
        assert said["found"] and not said["without_bolts"]
        exact = horizontal / _number(rows["Horizontal/vertical ratio"])
        assert abs(vertical - exact) <= 5.0001e-5, rows
        other, other_pid = _open(_fixed(project, horizontal, exact))
        fixed = _sections(other, other_pid)
        for key in FAILURES:
            _close(_min_fs(workspace, pid)[key], _min_fs(other, other_pid)[key])
        written = list(_pairs(found["results_summary"]).values())
        assert all(f"{fs:.3f}" in written for fs in _min_fs(workspace, pid).values()), written
        assert _pairs(found["results_summary"]) == _pairs(fixed["results_summary"])
        # the typed spacing is another pattern, with other factors of safety
        [typed] = project.section("support").patterns
        third, third_pid = _open(_fixed(project, typed.horizontal_spacing, typed.vertical_spacing))
        assert max(abs(a - b) for a, b in zip(_min_fs(third, third_pid).values(),
                                              _min_fs(workspace, pid).values())) > 0.05
        assert f"{typed.horizontal_spacing:.2f} m" not in _text(found["bolt_patterns"]), rows


def test_rf1_the_case_of_the_review():
    """Typed 2 × 2 m, found 0.5 × 0.333 m: the planar factor written is 1.816, with 2 × 2 m it is 0.854."""

    workspace, pid = _open(_review_case())
    rows = _pairs(_sections(workspace, pid)["bolt_patterns"])
    assert rows["Horizontal spacing"] == "0.50 m" and rows["Vertical spacing"] == "0.3333 m", rows
    assert round(_min_fs(workspace, pid)["planar"], 3) == 1.816
    other, other_pid = _open(_fixed(_review_case(), 2.0, 2.0))
    assert round(_min_fs(other, other_pid)["planar"], 3) == 0.854
    # a fixed pattern keeps its rows: the spacing given, and nothing of a search
    fixed = _sections(other, other_pid)["bolt_patterns"]
    assert _pairs(fixed)["Horizontal spacing"] == "2.00 m" and "Search of the spacing" not in _text(fixed)
    assert call(other, "support_get", project_id=other_pid)["optimization"] is None


def test_rf1_the_spacing_is_in_the_units_of_the_project():
    """In feet too, with the decimals it needs: the interval of the search is of 0.5 m, 1.6404 ft."""

    project = _project(1.0, replace(PATTERN, **TYPED))
    from ogr_suprablock.api import units

    feet = next(k for k in units.UNIT_KEYS if units.write(1.0, "length", k, 2).endswith("ft"))
    workspace, pid = _open(replace(project, units=feet))
    rows = _pairs(_sections(workspace, pid)["bolt_patterns"])
    assert rows["Horizontal spacing"] == rows["Vertical spacing"] == "6.5617 ft", rows
    assert rows["Horizontal spacing interval"] == "1.6404 ft", rows


# ------------------------------------------------------------ the validation: tutorial 9

#: the joints that govern tutorial 9 (dip, dip direction) by their set: those of the least factor of each failure at the
#: published spacings and at the next one of the search
TUTORIAL_9_JOINTS = (((70.0, 134.0), (49.0, 140.0)), ((62.0, 240.0),), ((57.0, 176.0),), ((57.0, 338.0),),
                     ((64.0, 219.0), (38.0, 179.0), (54.0, 153.0), (61.0, 221.0)))
#: its four steps: force (kN), ratio, design factor; the published spacing and factors of wedge, planar and toppling
TUTORIAL_9 = ((100.0, 1.0, 1.0, (3.0, 3.0), (1.047, 1.063, 1.275)), (75.0, 1.0, 1.0, (2.5, 2.5), (1.129, 1.134, 1.333)),
              (75.0, 1.5, 1.0, (3.0, 2.0), (1.111, 1.134, 1.302)),
              (75.0, 1.5, 1.5, (2.0, 1.333), (1.809, 1.928, 1.603)))


def _tutorial_9(force, ratio, design):
    families = tuple(Family(f"f{n}", f"Set {n}", "#0072b2", planar_lateral_limits=20.0, toppling_spacing=2.4,
                            toppling_lateral_limits=30.0, base_property="p1",
                            orientations=tuple(Orientation(d, a, "p1") for d, a in joints))
                     for n, joints in enumerate(TUTORIAL_9_JOINTS, start=1))
    slope = Slope(face=SlopeFace(65.0, 185.0, 15.0, False, False, 25.0), upper_face=UpperFace(0.0, 185.0, False, 7.5),
                  base=Base(36.0))
    pattern = BoltPattern("b1", 16.0, optimize=True, layout=RECTANGLE if ratio != 1.0 else "square", interval=0.5,
                          ratio=ratio, **TYPED)
    # the bolts of the tutorial use the orientation efficiency by default
    bolt = replace(simple(force), use_efficiency=True, efficiency="cosine")
    project = default_project("metric_kpa").with_section("slope", slope)
    project = project.with_section("joints", Joints((prop("p1", 0.0, 35.0),), families))
    project = project.with_section("support", Support((bolt,), (pattern,)))
    return project.with_section("settings", replace(project.section("settings"), design_fs=design))


def test_the_report_gives_the_published_spacings_and_factors_of_tutorial_9():
    """The four spacings and, to the three decimals published, the factors of safety beside them. The toppling of the
    second step is the known difference of the end columns, which the reference counts twice (R02-03; README): 1.290
    here, 1.333 there."""

    for step, (force, ratio, design, spacing, factors) in enumerate(TUTORIAL_9, start=2):
        workspace, pid = _open(_tutorial_9(force, ratio, design))
        rows = _pairs(_sections(workspace, pid)["bolt_patterns"])
        printed = _number(rows["Horizontal spacing"]), _number(rows["Vertical spacing"])
        assert printed[0] == spacing[0] and round(printed[1], 3) == spacing[1], (step, rows)
        for key, expected in zip(FAILURES, factors):
            found = _min_fs(workspace, pid)[key]
            if (step, key) == (3, "toppling"):
                assert abs(found - 1.289685) <= 1e-6, found
                continue
            assert abs(found - expected) <= 5.1e-4, (step, key, found, expected)


# ------------------------------------------------------------ RF-2 and RF-3: the search, and when it finds none


def test_rf2_the_search_is_told_apart_and_whether_it_found_a_spacing():
    workspace, pid = _open(_review_case())
    section = _sections(workspace, pid)["bolt_patterns"]
    before, search = section.split("Search of the spacing", 1)
    assert "Horizontal spacing" in _pairs(before) and "Horizontal spacing" not in _pairs(search)
    rows = _pairs(search)
    assert rows["Horizontal spacing interval"] == "0.25 m" and rows["Horizontal/vertical ratio"] == "1.5", rows
    assert rows["Design factor of safety"] == "1.500", rows
    assert SEARCH_TEXTS["found"] in _text(search)
    # a square pattern: the ratio is 1, whatever is written in the model
    workspace, pid = _open(_project(1.0, replace(PATTERN, ratio=3.0, **TYPED)))
    assert _pairs(_sections(workspace, pid)["bolt_patterns"])["Horizontal/vertical ratio"] == "1"


def test_rf2_reached_without_bolts_is_said():
    workspace, pid = _open(_project(0.1, replace(PATTERN, **TYPED)))
    assert _optimization(workspace, pid)["without_bolts"]
    section = _sections(workspace, pid)["bolt_patterns"]
    assert _pairs(section)["Horizontal spacing"] == "50.00 m"
    assert ("The design factor of safety 0.1 is reached without bolts: the largest spacing searched, "
            "50.00 m × 50.00 m, is applied") in _text(section)


def test_rf3_without_a_spacing_that_complies_it_is_said_beside_the_factor_with_the_block():
    """The case of the review with a design factor out of reach: in the section of the pattern and beside the factor of
    each failure, with the block that prevents it (its number, its failure and its volume)."""

    base = _review_case()
    project = base.with_section("settings", replace(base.section("settings"), design_fs=40.0))
    workspace, pid = _open(project)
    said = _optimization(workspace, pid)
    assert not said["found"] and said["governing"]["analysis"] in ("wedge", "planar")
    name = {"wedge": "Wedge", "planar": "Planar"}[said["governing"]["analysis"]]
    found = _sections(workspace, pid)
    sentence = "No spacing of the bolt pattern reaches the design factor of safety 40: the least, 0.25 m × 0.1667 m, " \
               "is applied, with a factor of safety of "
    blocking = f"; it is prevented by block {said['governing']['block']} of the analysis {name}, of "
    assert _text(found["bolt_patterns"]).count(sentence) == 1 and blocking in _text(found["bolt_patterns"])
    assert _text(found["results_summary"]).count(sentence) == 3
    # right after the table with the factor of safety of the failure, as a warning
    assert len(re.findall(r'</table>\s*<p class="warning">No spacing of the bolt pattern', found["results_summary"])) == 3
    assert _pairs(found["bolt_patterns"])["Horizontal spacing"] == "0.25 m"
    # the block is the least of the three at the spacing applied
    assert min(_min_fs(workspace, pid).values()) == said["governing"]["fs"]


def test_rf3_the_toppling_that_prevents_it_is_named_by_its_joint():
    """The row of the toppling in the results is that of joint 2 (its ID is 1): the sentence says the joint."""

    project = _project(50.0, replace(PATTERN, **TYPED))
    project = project.with_section("settings", replace(project.section("settings"),
                                                       analyses={"wedge": False, "planar": False, "toppling": True}))
    workspace, pid = _open(project)
    data = workspace.get(pid).results["toppling"].data
    assert not data["optimization"]["found"] and data["optimization"]["governing"]["analysis"] == "toppling"
    row = next(r for r in data["orientations"] if r["id"] == data["optimization"]["governing"]["block"])
    assert (row["id"], row["joint"]) == (1, 2)
    found = call(workspace, "support_get", project_id=pid)["optimization"]
    assert found["state"] == "not_found" and found["governing"]["joint"] == 2
    tail = found["message"].split("it is prevented by the toppling: ")[1]
    assert tail == "Joint 2 (ID 1)", found["message"]
    assert found["message"] in _text(_sections(workspace, pid)["results_summary"])


# ------------------------------------------------------------ RF-4: without results of the model


def test_rf4_without_results_of_the_model_no_spacing_is_given():
    """Never computed, and computed and changed later: a dash and the reason in the report, None in the API; the one
    found before and the typed one are not there."""

    base = _review_case()
    never = _open(base, compute=False)
    stale = _open(base)
    call(stale[0], "settings_set", project_id=stale[1], design_fs=1.2, compute=False)
    assert stale[0].get(stale[1]).state_of("wedge") is not State.CURRENT
    for workspace, pid in (never, stale):
        found = _sections(workspace, pid)
        rows = _pairs(found["bolt_patterns"])
        assert rows["Horizontal spacing"] == rows["Vertical spacing"] == "—", rows
        text = _text(found["bolt_patterns"])
        assert SEARCH_TEXTS["not_computed"] in text and SEARCH_TEXTS["found"] not in text
        assert "0.50 m" not in text and "0.3333" not in text and "2.00 m" not in text
        given = call(workspace, "support_get", project_id=pid)
        assert given["applied_spacings"] is None and given["optimization"]["state"] == "not_computed"
        assert given["optimization"]["found"] is None and not given["optimization"]["least_fs"]
    # computed again, it is back
    call(stale[0], "compute", project_id=stale[1])
    assert _pairs(_sections(*stale)["bolt_patterns"])["Horizontal spacing"] != "—"


# ------------------------------------------------------------ calculations that search nothing


def test_when_nothing_was_searched_the_spacing_given_is_the_applied_one_and_it_is_said():
    """Two patterns, or a probabilistic analysis: the calculation uses the spacing typed, so the report writes it."""

    project = _project(1.0, replace(PATTERN, horizontal_spacing=2.0, vertical_spacing=1.5))
    support = project.section("support")
    two = project.with_section("support", replace(support, patterns=(
        *support.patterns, replace(PATTERN, optimize=False, horizontal_spacing=3.0, vertical_spacing=4.0))))
    random = project.with_section("settings", replace(project.section("settings"), probabilistic=True, samples=5))
    for case, expected in ((two, [(2.0, 1.5), (3.0, 4.0)]), (random, [(2.0, 1.5)])):
        workspace, pid = _open(case)
        given = call(workspace, "support_get", project_id=pid)
        assert [tuple(s.values()) for s in given["applied_spacings"]] == expected
        assert given["optimization"]["state"] == "not_searched" and given["optimization"]["found"] is None
        section = _sections(workspace, pid)["bolt_patterns"]
        assert SEARCH_TEXTS["not_searched"] in _text(section) and SEARCH_TEXTS["found"] not in _text(section)
        assert _pairs(section.split("Search of the spacing")[0])["Horizontal spacing"] == "2.00 m"


# ------------------------------------------------------------ English and Spanish


def test_the_report_says_it_in_spanish():
    workspace, pid = _open(_review_case())
    section = _sections(workspace, pid, "es")["bolt_patterns"]
    text = _text(section)
    for spanish in ("Espaciado horizontal", "Búsqueda del espaciado", "0.3333 m",
                    "Se encontró un espaciado con el que todos los bloques alcanzan el FS de diseño, y es el aplicado"):
        assert spanish in text, (spanish, text)
    base = _review_case()
    hard = base.with_section("settings", replace(base.section("settings"), design_fs=40.0))
    workspace, pid = _open(hard)
    text = _text(_sections(workspace, pid, "es")["results_summary"])
    assert text.count("Ningún espaciado de la malla alcanza el FS de diseño 40: se aplica el menor, ") == 3
    assert text.count("; lo impide el bloque ") == 3 and "No spacing" not in text
    workspace, pid = _open(base, compute=False)
    assert "no hay resultados del modelo actual: calcule antes" in _text(_sections(workspace, pid, "es")["bolt_patterns"])


# ------------------------------------------------------------ RF-5: the API, the batch and the guide


def test_rf5_support_get_gives_the_spacing_applied_and_what_the_search_gave():
    workspace, pid = _open(_review_case())
    given = call(workspace, "support_get", project_id=pid)
    said = _optimization(workspace, pid)
    [applied] = given["applied_spacings"]
    assert applied == {"horizontal_spacing": 0.5, "vertical_spacing": 0.5 / 1.5}
    assert given["support"]["patterns"][0]["horizontal_spacing"] == 2.0  # the model keeps what was typed
    search = given["optimization"]
    assert search["state"] == "found" and search["found"] is True and search["design_fs"] == 1.5
    assert search["least_fs"] == dict(said["least_fs"]) == _min_fs(workspace, pid)
    assert search["message"] == SEARCH_TEXTS["found"] and search["governing"] is None
    # a fixed pattern gives its own
    other, other_pid = _open(_fixed(_review_case(), 2.0, 2.0))
    assert call(other, "support_get", project_id=other_pid)["applied_spacings"] == [
        {"horizontal_spacing": 2.0, "vertical_spacing": 2.0}]


def test_rf5_the_summary_of_the_batch_gives_the_spacing_applied():
    """In the workbook and in the CSV, in Spanish too: found, fixed, not found (with its warning) and no pattern."""

    from ogr_suprablock.gui.report.translate import report_translator

    base = _review_case()
    hard = base.with_section("settings", replace(base.section("settings"), design_fs=40.0))
    bare = base.with_section("support", replace(base.section("support"), patterns=()))
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        paths = [str(save(project, folder / f"{name}.ogrsb")) for name, project in
                 (("a found", base), ("b fixed", _fixed(base, 2.0, 2.0)), ("c none", hard), ("d bare", bare))]
        result = call(Workspace(), "batch_run", paths=paths, output_folder=str(folder / "out"))
        head, *rows = read_workbook(Path(result["summary"]).read_bytes())["Batch Compute"]
        rows = [dict(zip(head, row)) for row in rows]
        assert [row["Bolt Pattern Spacing"] for row in rows] == ["0.50 m × 0.3333 m", "2.00 m × 2.00 m",
                                                                 "0.25 m × 0.1667 m", "N/A"]
        assert "No spacing of the bolt pattern reaches the design factor of safety 40" in rows[2]["Warnings"]
        assert all("spacing" not in (rows[i]["Warnings"] or "") for i in (0, 1, 3))
        assert result["projects"][0]["applied_spacings"] == [{"horizontal_spacing": 0.5,
                                                              "vertical_spacing": 0.5 / 1.5}]
        spanish = call(Workspace(), "batch_run", paths=paths[:3], output_folder=str(folder / "es"), kind="csv",
                       translate=report_translator("es"))
        [(head, rows)] = read_sections(Path(spanish["summary"])).values()
        rows = [dict(zip(head, row)) for row in rows]
        assert rows[0]["Espaciado de la malla"] == "0.50 m × 0.3333 m"
        assert "Ningún espaciado de la malla alcanza el FS de diseño 40" in rows[2]["Avisos"]


def test_rf5_the_guide_of_the_server_says_where_the_spacing_applied_is():
    from ogr_suprablock.mcp_server.guide import GUIDE, INSTRUCTIONS

    for text in (GUIDE, INSTRUCTIONS):
        assert "applied_spacings" in text and "optimiz" in text
    assert "batch_run" in GUIDE.split("applied_spacings", 1)[1]
