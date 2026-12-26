# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Reviews R03-02 and R03-03: every wedge with a basal joint, in what reads the results: the table, the drawings, the
sensitivity analysis, the probabilistic one, the report and the notice of the files of before."""

from __future__ import annotations

import json
import math
from dataclasses import replace

from _batch import save
from _gui import folder, program
from test_basal_wedges_r03 import _joints, _slope

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.run import run
from ogr_suprablock.core.probabilistic.summary import summary
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.sensitivity.variables import block_of, find
from ogr_suprablock.core.views.geometry import wedge_polyhedron

#: 74/185, 1, joints 45/143 and 43/230, basal joint 41/192: four wedges, one of them of the two joints alone, one stable
#: without limit and two under 1 (0.805, of the program of reference, and 0.868)
FOUR = (74, 1, 45, 143, 43, 230, 41, 192)


def _project(case=FOUR, basal=(), friction=None, **settings):
    joints = _joints(case[2:4], case[4:6], case[6:8], *basal)
    if friction is not None:
        prop = joints.properties[0]
        joints = replace(joints, properties=(replace(prop, distributions={"friction_angle": friction}),))
    project = default_project("metric_kpa").with_section("slope", _slope(*case[:2])).with_section("joints", joints)
    held = project.section("settings")
    chosen = {"block_shape": "basal_joint", "analyses": {"wedge": True, "planar": False, "toppling": False}, **settings}
    return project.with_section("settings", replace(held, **{k: v for k, v in chosen.items() if hasattr(held, k)}))


def _open(project, where):
    workspace = Workspace(auto_compute=True)
    path = where / "basal.ogrsb"
    save(project, path)
    return workspace, call(workspace, "project_open", path=str(path))["project_id"]


def test_the_table_says_the_code_and_the_shape_of_each_wedge_by_itself():
    """RF-2: without choosing columns; the digits are the sides of the joints (0 above, 1 below)."""

    with folder() as where:
        workspace, pid = _open(_project(), where)
        table = call(workspace, "results_table", project_id=pid, analysis="wedge")
        keys = [c["key"] for c in table["columns"]]
        at = keys.index("joint_2")
        assert keys[at + 1:at + 4] == ["basal_joint", "block_code", "block_shape"]
        shown = [tuple(row["texts"][at + 1:at + 4]) for row in table["rows"]]
        assert len(shown) == 4 and len({codes for _, codes, _ in shown}) == 4
        assert all(set(codes) <= set("01 /") and len(codes.split(" / ")[0]) == 3 for _, codes, _ in shown)
        assert [s for s in shown if s[2] == "Joints 1 and 2 only"] == [s for s in shown if s[0] in ("", "—")]
        assert not any(s[2] == "Socket wedge" for s in shown)  # left out by the settings
        exported = call(workspace, "results_export", project_id=pid, analysis="wedge", path=str(where / "t.csv"))
        assert exported["columns"] == len(keys)
        call(workspace, "settings_set", project_id=pid, socket_wedges=True)
        table = call(workspace, "results_table", project_id=pid, analysis="wedge")
        assert "Socket wedge" in {row["texts"][at + 3] for row in table["rows"]}
        call(workspace, "settings_set", project_id=pid, wedge_shape="wedge")
        table = call(workspace, "results_table", project_id=pid, analysis="wedge")
        assert not {"block_code", "block_shape"} & {c["key"] for c in table["columns"]}


def test_every_row_is_drawn_as_the_wedge_it_is():
    """Decision 12 of spec 010 (R01-03): the block built again for the views is that of its row, by its volume."""

    from ogr_suprablock.core.project.compute import ANALYSES

    project = _project(basal=((35.0, 180.0),))
    data = ANALYSES["wedge"].compute(project, lambda: False, None)
    assert len(data["wedges"]) > 4
    for wedge in data["wedges"]:
        solid = wedge_polyhedron(project, wedge)
        assert abs(solid.volume - wedge["volume"]) <= 1e-9 * wedge["volume"], wedge["block_codes"]
        assert ("basal" in solid.roles) == (wedge["basal"] is not None)
    old = {"joints": [1, 2], "basal": 1}  # a row saved before: the largest of its basal joint
    ones = [w["volume"] for w in data["wedges"] if any(row == 1 for row, _ in w["block_codes"])]
    assert abs(wedge_polyhedron(project, old).volume - max(ones)) <= 1e-9 * max(ones)


def test_the_sensitivity_follows_the_wedge_chosen_and_not_the_largest():
    """R03-02, RF-3: each row is followed by its code: at the value of the model the sweep gives its own factor, not that of
    another wedge of the pair."""

    with folder() as where:
        workspace, pid = _open(_project(), where)
        data = workspace.get(pid).results["wedge"].data
        assert len({w["fs"] for w in data["wedges"]}) == 4
        for wedge in data["wedges"]:
            assert find(data, block_of("wedge", wedge)) is wedge
            sweep = call(workspace, "sensitivity_run", project_id=pid, analysis="wedge", block_id=wedge["id"], save=False,
                         variables=[{"variable": "slope.face.dip", "from": 74.0, "to": 75.0}], intervals=1)
            [curve] = sweep["curves"]
            if wedge["mode"] == "stable":
                assert curve["fs"][0] is None or math.isinf(curve["fs"][0])
            else:
                assert abs(curve["fs"][0] - wedge["fs"]) <= 1e-9 * wedge["fs"], wedge["block_codes"]


def test_a_sample_fails_once_however_many_of_its_wedges_fail():
    """R03-03, RF-6: with every deviation null each sample is the model, whose pair forms two wedges under 1: one block
    generated and failed per sample, with the least of their factors, that of the program of reference."""

    still = Distribution("normal", 0.0, 0.0, 0.0)
    data = run(_project(friction=still, probabilistic=True, samples=5), "wedge", count=1)
    assert len(data["wedges"]) == 20 and sum(1 for w in data["wedges"] if w["fs"] < 1.0) == 10
    found = data["probabilistic"]["summary"]
    assert (found["generated"], found["valid"], found["invalid"], found["failed"]) == (5, 5, 0, 5)
    assert found["probability_of_failure"] == found["probability_of_sliding"] == 1.0 and found["by_combination"]
    assert abs(found["mean"] - 0.805496630454448) <= 1e-9 and found["std"] <= 1e-12


def test_the_probability_of_failure_is_that_of_the_least_factor():
    """R03-03, RF-6: a wedge without cohesion slides with FS = k · tan φ, so the least of the pair is 0.8055 · tan φ / tan 35°
    and P(FS < 1) is that of φ < atan(tan 35° / 0.8055) = 41.0°: with φ normal (41.0, 3) cut nowhere near it, a half."""

    limit = math.degrees(math.atan(math.tan(math.radians(35.0)) / 0.805496630454448))
    project = _project(friction=Distribution("normal", 3.0, 9.0, 9.0), probabilistic=True, samples=40)
    joints = project.section("joints")
    prop = joints.properties[0]
    prop = replace(prop, parameters={**prop.parameters, "mohr_coulomb": (0.0, limit, 0.0)})
    data = run(project.with_section("joints", replace(joints, properties=(prop,))), "wedge", count=1)
    found = summary(data, "wedge")
    assert found["generated"] == 40 and found["failed"] == 20, found  # the Latin hypercube puts half on each side


def test_the_summary_the_report_and_the_chart_say_how_they_count():
    """R03-03, RF-6: in the window, in the report and under the chart of the factor; not in the tetrahedral analysis."""

    said = "it counts once per sample"
    still = Distribution("normal", 3.0, 9.0, 9.0)
    with folder() as where:
        for shape, expected in (("basal_joint", True), ("wedge", False)):
            workspace, pid = _open(_project(friction=still, probabilistic=True, samples=5, block_shape=shape), where)
            assert (said in call(workspace, "report_html", project_id=pid)["html"]) is expected
            found = call(workspace, "probabilistic_summary", project_id=pid)["summaries"]["wedge"]
            assert found["by_combination"] is expected and found["generated"] == 5
            chart = call(workspace, "chart_histogram", project_id=pid, analysis="wedge", variable="fs")
            assert ("the chart takes every wedge" in json.dumps(chart)) is expected
            with program() as app:
                [window] = app.open_paths([str(where / "basal.ogrsb")])
                window.do_probabilistic_summary()
                assert (said in window.summary_window.note.text()) is expected


def test_the_minimum_size_and_the_filters_count_by_combination():
    """RF-5, RF-6, R01-12: a combination whose wedges are all too small is a valid one that does not fail; with one left it
    counts with that one."""

    rows = [{"sample": s, "joints": [1, 2], "fs": fs, "block_codes": codes} for s, fs, codes in (
        (1, 0.9, [[1, 0]]), (1, 0.8, [[1, 6]]), (1, 1.4, [[1, 1], [2, 1]]), (2, 1.2, [[2, 0]]))]
    small = [{"sample": s, "joints": [1, 2], "fs": 0.5, "block_codes": [[1, 2]], "excluded_by": "minimum_size"}
             for s in (1, 2)]
    left_out = [{"sample": 3, "joints": [1, 2], "fs": 0.5, "block_codes": [[1, 2]], "excluded_by": "mode"}]
    data = {"block_shape": "basal_joint", "combinations": 2, "design_fs": 1.0, "wedges": rows,
            "excluded": small + left_out, "probabilistic": {"generated": 6}}
    found = summary(data, "wedge")
    # sample 1: basal 1 fails (0.8), basal 2 holds (1.4); sample 2: basal 1 too small, basal 2 holds; sample 3: none
    assert (found["generated"], found["valid"], found["failed"], found["discarded"]) == (6, 4, 1, 1), found
    assert abs(found["mean"] - (0.8 + 1.4 + 1.2) / 3.0) <= 1e-12


def test_a_file_computed_before_says_that_more_wedges_are_given():
    """R03-02, RF-4 and R03-03, RF-7: in the API and in the window; not when it is saved again, nor without basal joint."""

    with folder() as where:
        workspace, pid = _open(_project(), where)
        path = where / "now.ogrsb"
        call(workspace, "project_save", project_id=pid, path=str(path))
        assert "basal_wedges" not in call(Workspace(auto_compute=False), "project_open", path=str(path))
        document = json.loads(path.read_text(encoding="utf-8"))
        text = json.dumps(document)
        assert '"combinations"' in text

        def strip(value):
            if isinstance(value, dict):
                return {k: strip(v) for k, v in value.items() if k not in ("combinations", "block_codes", "form")}
            return [strip(v) for v in value] if isinstance(value, list) else value

        old = where / "old.ogrsb"
        old.write_text(json.dumps(strip(document)), encoding="utf-8")
        opened = call(Workspace(auto_compute=False), "project_open", path=str(old))
        assert opened["basal_wedges"]["code"] == "file.basal_wedges" and "converted" not in opened
        with program() as app:
            [window] = app.open_paths([str(old)])
            assert "the factor of safety may be lower" in window.statusBar().currentMessage()
        document["model"]["settings"]["wedge"]["block_shape"] = "wedge"
        old.write_text(json.dumps(strip(document)), encoding="utf-8")
        assert "basal_wedges" not in call(Workspace(auto_compute=False), "project_open", path=str(old))
