# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 011, RF-15: the ``sensitivity`` section of the project and format version 11."""

from __future__ import annotations

from pathlib import Path

from _fakes import UNIT_KEYS, analyses

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.fingerprint import document_fingerprint, model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.project.sections import SECTIONS
from ogr_suprablock.core.sensitivity.rows import Row
from ogr_suprablock.core.sensitivity.section import SENSITIVITY, Run, Sensitivity

DATA = Path(__file__).resolve().parent / "data"
WEDGE_RUN = Run(100, (Row("joint.4.cohesion", 0.0, 10.0),))
TOPPLING_RUN = Run(50, (Row("slope.face.dip", 80.0, 55.0), Row("slope.base.inclination", 30.0, 50.0)))


def test_the_section_is_registered_last_with_nothing_by_default():
    assert list(SECTIONS)[-6:-4] == ["sensitivity", "bench"] and SENSITIVITY.since == 11  # 013, 015, 016 add theirs
    assert SENSITIVITY.default() == Sensitivity()
    assert SENSITIVITY.write(Sensitivity()) == {"wedge": None, "planar": None, "toppling": None}


def test_a_run_goes_and_comes_back():
    value = Sensitivity(wedge=WEDGE_RUN, toppling=TOPPLING_RUN)
    written = SENSITIVITY.write(value)
    assert written["wedge"] == {"intervals": 100, "rows": [{"variable": "joint.4.cohesion", "from": 0.0, "to": 10.0}]}
    assert written["toppling"]["rows"][0] == {"variable": "slope.face.dip", "from": 80.0, "to": 55.0}
    assert SENSITIVITY.read(written, "model.sensitivity") == value
    assert value.run("planar") is None and value.with_run("planar", WEDGE_RUN).planar == WEDGE_RUN


def test_a_bad_run_is_refused_by_its_path():
    good = {"intervals": 10, "rows": [{"variable": "slope.face.dip", "from": 60.0, "to": 70.0}]}
    cases = (({"wedge": good, "planar": None}, "model.sensitivity.toppling"),
             ({"wedge": {**good, "intervals": 0}, "planar": None, "toppling": None}, "model.sensitivity.wedge.intervals"),
             ({"wedge": {**good, "intervals": 10.5}, "planar": None, "toppling": None},
              "model.sensitivity.wedge.intervals"),
             ({"wedge": {**good, "rows": []}, "planar": None, "toppling": None}, "model.sensitivity.wedge.rows"),
             ({"wedge": {**good, "rows": [{"variable": "slope.face.dip", "from": 60.0, "to": 60.0}]}, "planar": None,
               "toppling": None}, "model.sensitivity.wedge.rows[0]"),
             ({"wedge": {**good, "rows": [{"variable": "", "from": 60.0, "to": 70.0}]}, "planar": None,
               "toppling": None}, "model.sensitivity.wedge.rows[0].variable"),
             ({"wedge": {**good, "rows": [{"variable": "x", "from": "a", "to": 70.0}]}, "planar": None,
               "toppling": None}, "model.sensitivity.wedge.rows[0].from"),
             ({"wedge": {**good, "extra": 1}, "planar": None, "toppling": None}, "model.sensitivity.wedge.extra"))
    for data, path in cases:
        try:
            SENSITIVITY.read(data, "model.sensitivity")
        except FieldError as error:
            assert error.path == path, (error.path, path)
        else:
            raise AssertionError(path)


def test_a_sensitivity_analysis_leaves_the_results_current_and_is_saved():
    project = default_project("metric_kpa")
    results = compute(project)
    changed = project.with_section("sensitivity", Sensitivity(wedge=WEDGE_RUN))
    assert model_fingerprint(changed) == model_fingerprint(project)
    assert document_fingerprint(changed) != document_fingerprint(project)
    assert all(r.is_current(changed) for r in results.values())
    data = fileformat.to_bytes(changed, results, "0.1.0", "0.1.0")
    assert fileformat.from_bytes(data, UNIT_KEYS).project == changed


def test_the_files_of_earlier_versions_open_without_sensitivity_analyses():
    assert fileformat.CURRENT_VERSION == 28
    with analyses():  # the samples were written with no analysis registered
        for version in range(1, 11):
            loaded = fileformat.from_bytes((DATA / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
            assert loaded.converted_from == version and loaded.project.section("sensitivity") == Sensitivity(), version
        current = (DATA / "format_v28.ogrsb").read_bytes()
        assert fileformat.from_bytes(current, UNIT_KEYS).converted_from is None
        ten = fileformat.from_bytes((DATA / "format_v10.ogrsb").read_bytes(), UNIT_KEYS)
        assert fileformat.to_bytes(ten.project, ten.results, "0.0.0", "0.0.0") == current
