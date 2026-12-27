# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""R03-35: the results go out of date when the spacing typed of a bolt pattern changes, also with the optimization
ticked, whenever the calculation uses that spacing as it is typed: with several patterns or in a probabilistic
analysis, which do no search. Where the search is done (one pattern, deterministic) the spacing typed is still left out.

The validation of the review: after changing the spacing, computing gives the factors of safety of a new project with
that spacing, in the three failures."""

from __future__ import annotations

import tempfile
from dataclasses import replace
from pathlib import Path

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.project.document import Document, State
from ogr_suprablock.core.project.fingerprint import model_fingerprint

from test_support_optimize import PATTERN, _project

FAILURES = ("wedge", "planar", "toppling")


def _spaced(project, horizontal: float, vertical: float | None = None):
    """``project`` with that spacing typed in its optimized patterns."""

    vertical = horizontal if vertical is None else vertical
    support = project.section("support")
    return project.with_section("support", replace(support, patterns=tuple(
        replace(p, horizontal_spacing=horizontal, vertical_spacing=vertical) if p.optimize else p
        for p in support.patterns)))


def _several():
    """Two patterns, the first with its optimization ticked: no search (spec 009, RF-18)."""

    project = _project()
    other = replace(PATTERN, optimize=False, horizontal_spacing=6.0, vertical_spacing=6.0, vertical_offset=0.2)
    return project.with_section("support", replace(project.section("support"), patterns=(PATTERN, other)))


def _probabilistic():
    """One pattern with its optimization ticked in a probabilistic analysis: no search (spec 012)."""

    project = _project()
    return project.with_section("settings", replace(project.section("settings"), probabilistic=True, samples=5))


CASES = {"several patterns": _several, "probabilistic": _probabilistic}


def _states(document) -> set:
    return {document.state_of(key) for key in FAILURES}


def _min_fs(document) -> dict:
    return {key: document.results[key].data["min_fs"] for key in FAILURES}


def _computed(project):
    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(project))
    call(workspace, "compute", project_id=pid)
    return workspace, pid


def _type_spacing(workspace, pid, spacing: float) -> None:
    patterns = call(workspace, "support_get", project_id=pid)["support"]["patterns"]
    for pattern in patterns:
        if pattern["optimize"]:
            pattern["horizontal_spacing"] = pattern["vertical_spacing"] = spacing
    call(workspace, "bolt_patterns_set", project_id=pid, patterns=patterns)


def test_rf1_the_spacing_typed_the_calculation_uses_leaves_the_results_out_of_date():
    """And computing again, which computes only what is out of date, gives the factors of a new project with it (the
    validation of the review)."""

    for name, case in CASES.items():
        workspace, pid = _computed(_spaced(case(), 0.5))
        document = workspace.get(pid)
        before = _min_fs(document)
        assert _states(document) == {State.CURRENT}, name
        _type_spacing(workspace, pid, 5.0)
        assert State.CURRENT not in _states(document), (name, _states(document))
        call(workspace, "compute", project_id=pid)
        assert _states(document) == {State.CURRENT}, name
        after = _min_fs(document)
        fresh, other = _computed(_spaced(case(), 5.0))
        assert after == _min_fs(fresh.get(other)), name
        assert after["planar"] < before["planar"], (name, before, after)  # the unsafe side of the defect


def test_rf1_each_of_the_two_spacings_counts():
    for name, case in CASES.items():
        base = model_fingerprint(_spaced(case(), 2.0, 2.0))
        assert model_fingerprint(_spaced(case(), 3.0, 2.0)) != base, name
        assert model_fingerprint(_spaced(case(), 2.0, 3.0)) != base, name
        assert model_fingerprint(_spaced(case(), 2.0, 2.0)) == base, name


def test_rf2_the_spacing_typed_does_not_count_while_the_search_is_done():
    """One pattern, deterministic: the calculation does not use it, so its results stay up to date."""

    workspace, pid = _computed(_spaced(_project(), 0.5))
    _type_spacing(workspace, pid, 5.0)
    assert _states(workspace.get(pid)) == {State.CURRENT}


def test_rf2_the_fingerprint_of_the_models_without_the_defect_does_not_change():
    """So the results saved by earlier versions stay up to date: the data of the section with one pattern, optimized or
    not, and with several not optimized are those of before; and a probabilistic one without a pattern to optimize."""

    from ogr_suprablock.core.probabilistic.variables import fingerprint_data
    from ogr_suprablock.core.support.section import SUPPORT

    one = _project().section("support")
    [pattern] = SUPPORT.fingerprint_data(one)["patterns"]
    assert not {"horizontal_spacing", "vertical_spacing"} & set(pattern) and {"layout", "interval", "ratio"} <= set(pattern)
    fixed = replace(PATTERN, optimize=False)
    for patterns in ((fixed,), (fixed, fixed)):
        for pattern in SUPPORT.fingerprint_data(replace(one, patterns=patterns))["patterns"]:
            assert {"horizontal_spacing", "vertical_spacing"} <= set(pattern)
            assert not {"layout", "interval", "ratio"} & set(pattern)
    random = _probabilistic()
    plain = random.with_section("support", replace(one, patterns=(fixed,)))
    assert set(fingerprint_data(random)) - set(fingerprint_data(plain)) == {"typed_spacing"}


def test_rf3_a_project_saved_with_the_results_of_another_spacing_does_not_open_as_current():
    """A project saved by an earlier version: its spacing typed was changed after computing, and its results carry the
    fingerprint that did not see it. They open out of date, and also when saved now."""

    import json

    for name, case in CASES.items():
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "saved.ogrsb"
            workspace, pid = _computed(_spaced(case(), 0.5))
            _type_spacing(workspace, pid, 5.0)
            call(workspace, "project_save", project_id=pid, path=str(path))
            opened = Workspace(auto_compute=False)
            found = opened.get(call(opened, "project_open", path=str(path))["project_id"])
            assert State.CURRENT not in _states(found), name
            data = json.loads(path.read_text(encoding="utf-8"))
            old = _fingerprint_of_0_1_1(found.project)
            for result in data["results"].values():
                result["model_fingerprint"] = old
            path.write_text(json.dumps(data), encoding="utf-8")
            opened = Workspace(auto_compute=False)
            found = opened.get(call(opened, "project_open", path=str(path))["project_id"])
            assert State.CURRENT not in _states(found), name


def _fingerprint_of_0_1_1(project) -> str:
    """The one of version 0.1.1, without the spacing typed of a pattern ticked (what the defect was)."""

    from ogr_suprablock.core.probabilistic import variables
    from ogr_suprablock.core.project import fingerprint
    from ogr_suprablock.core.project.sections import SECTIONS

    data = {key: SECTIONS[key].fingerprint_data(value) for key, value in project.sections.items()
            if not getattr(SECTIONS[key], "results_independent", False)}
    for pattern in data["support"]["patterns"]:
        if pattern["optimize"]:
            pattern.pop("horizontal_spacing", None), pattern.pop("vertical_spacing", None)
    found = variables.fingerprint_data(project)
    if found is not None:
        found.pop("typed_spacing", None)
        data["probabilistic"] = found
    return fingerprint._digest(data)
