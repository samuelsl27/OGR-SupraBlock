# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""R02-25, RF-1: the plane of the tension crack drawn from a Fisher distribution, and format 29 (RF-6).

The dispersion is checked with the closed form (rule 1): Fisher (1953), the probability of an angle to the mean
direction up to θ is (e^K − e^(K·cos θ)) / (e^K − e^(−K)); the K of a sample of N directions of resultant R is estimated
by (N − 1)/(N − R); and from a deviation σ in degrees, K = (81/σ)² (Butler 1992).
"""

from __future__ import annotations

import json
from dataclasses import replace

import numpy as np

from _fakes import UNIT_KEYS, analyses
from _gui import program
from _probabilistic import tutorial_5
from _shared import ROOT

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.variables import draw, fingerprint_data, random_variables
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.slope.model import CrackStatistics, TensionCrack
from ogr_suprablock.core.slope.section import SLOPE

DIP, DIRECTION = "slope.tension_crack.dip", "slope.tension_crack.dip_direction"


def _project(statistics=None, exists=True, dip=70.0, direction=45.0, distance=3.0, distributions=None, **settings):
    project = tutorial_5(**settings)
    slope = project.section("slope")
    given = dict(slope.distributions)
    given.update(distributions or {})
    slope = replace(slope, tension_crack=TensionCrack(exists, dip, direction, distance), distributions=given,
                    crack_statistics=statistics or CrackStatistics())
    return project.with_section("slope", slope)


def _normals(dip, direction):
    dip, direction = np.radians(dip), np.radians(direction)
    return np.stack([np.sin(dip) * np.sin(direction), np.sin(dip) * np.cos(direction), np.cos(dip)], axis=-1)


def _angles(samples, dip, direction):
    """The angle (radians) of each sampled plane to the mean one, with its normal on the side of the mean's."""

    names = list(samples.names)
    normals = _normals(samples.values[:, names.index(DIP)], samples.values[:, names.index(DIRECTION)])
    mean = _normals(dip, direction)
    cosine = normals @ mean
    normals = np.where(cosine[:, None] < 0.0, -normals, normals)
    return np.arccos(np.clip(np.abs(cosine), 0.0, 1.0)), normals


# ------------------------------------------------------------ RF-1: the dispersion


def test_rf1_with_k_50_ten_thousand_cracks_disperse_as_fisher_says():
    for sampling in ("monte_carlo", "latin_hypercube"):
        for dip in (70.0, 88.0):  # with 88° many go past the vertical: the same plane, turned
            project = _project(CrackStatistics("fisher", "k", 50.0), dip=dip, samples=10_000, sampling=sampling)
            theta, normals = _angles(draw(project), dip, 45.0)
            theta = np.sort(theta)
            # the closed form divided by e^K, so that it does not overflow
            expected = (1.0 - np.exp(50.0 * (np.cos(theta) - 1.0))) / (1.0 - np.exp(-100.0))
            found = (np.arange(theta.size) + 0.5) / theta.size
            assert np.max(np.abs(found - expected)) < 1.63 / np.sqrt(theta.size), (sampling, dip)  # Kolmogorov, 1 %
            resultant = np.linalg.norm(normals.sum(axis=0))
            assert abs((theta.size - 1) / (theta.size - resultant) - 50.0) < 2.0, (sampling, dip)


def test_rf1_a_deviation_is_the_k_of_butler():
    std = draw(_project(CrackStatistics("fisher", "std", 9.0), samples=500))
    k = draw(_project(CrackStatistics("fisher", "k", (81.0 / 9.0) ** 2), samples=500))
    assert std.names == k.names and np.allclose(std.values, k.values, rtol=0.0, atol=1e-9)


def test_rf1b_its_own_distributions_are_kept_and_not_sampled_and_the_distance_is():
    apart = {"tension_crack.dip": Distribution("normal", 3.0, 9.0, 9.0),
             "tension_crack.distance": Distribution("uniform", 0.0, 1.0, 1.0)}
    keys = [v.key for v in random_variables(_project(distributions=apart))[0]]
    assert DIP in keys and "slope.tension_crack.distance" in keys and "slope.tension_crack.orientation" not in keys
    project = _project(CrackStatistics("fisher", "std", 5.0), distributions=apart)
    keys = [v.key for v in random_variables(project)[0]]
    assert "slope.tension_crack.orientation" in keys and "slope.tension_crack.distance" in keys and DIP not in keys
    assert dict(project.section("slope").distributions)["tension_crack.dip"].std == 3.0
    names = draw(project).names
    assert len(names) == len(set(names)) and {DIP, DIRECTION} <= set(names)


def test_rf1c_without_dispersion_or_without_crack_nothing_is_sampled():
    for project in (_project(CrackStatistics("fisher", "std", 0.0)), _project(CrackStatistics("fisher", "k", None)),
                    _project(CrackStatistics("fisher", "std", 5.0), exists=False)):
        assert not any("tension_crack" in v.key for v in random_variables(project)[0])
    for bad, field in ((CrackStatistics("fisher", "std", -1.0), "fisher"), (CrackStatistics("other"), "method"),
                       (CrackStatistics("fisher", "cv", 1.0), "fisher_option"),
                       (CrackStatistics("fisher", "k", float("nan")), "fisher")):
        try:
            from ogr_suprablock.core.slope.model import check_slope

            check_slope(_project(bad).section("slope"))
        except FieldError as error:
            assert error.said.fields["path"].endswith(f"crack_statistics.{field}"), error.said
        else:
            raise AssertionError(bad)


def test_rf1_it_moves_the_result():
    """Rule 7: the blocks with the crack that varies are not those with it fixed."""

    def rows(statistics):
        data = compute(_project(statistics, samples=200))["planar"].data
        return [(r.get("fs"), r.get("volume")) for r in data["blocks"]]

    fixed, still = rows(None), rows(CrackStatistics("fisher", "k", 0.0))
    assert fixed and fixed == still
    assert rows(CrackStatistics("fisher", "k", 50.0)) != fixed


# ------------------------------------------------------------ RF-6: the file and the fingerprint


def test_rf6_a_file_of_version_28_opens_as_it_was_with_its_results():
    data = ROOT / "tests" / "data"
    assert fileformat.CURRENT_VERSION == 29
    with analyses():
        old = fileformat.from_bytes((data / "format_v28.ogrsb").read_bytes(), UNIT_KEYS)
        current = (data / "format_v29.ogrsb").read_bytes()
        assert old.converted_from == 28
        assert fileformat.to_bytes(old.project, old.results, "0.0.0", "0.0.0") == current
        assert old.project.section("slope").crack_statistics == CrackStatistics()
        document = json.loads(current)
        document["model"]["slope"]["crack_statistics"] = {"method": "fisher", "fisher_option": "k", "fisher": 50.0}
        given = fileformat.from_bytes(json.dumps(document).encode(), UNIT_KEYS).project
    assert given.section("slope").crack_statistics == CrackStatistics("fisher", "k", 50.0)


def test_rf6_only_fisher_in_use_changes_the_fingerprint():
    plain = _project()
    assert "crack" not in fingerprint_data(plain)
    kept = _project(CrackStatistics("dip_dip_direction", "k", 50.0))
    assert model_fingerprint(kept) == model_fingerprint(plain)
    none = _project(CrackStatistics("fisher", "k", 50.0), exists=False)
    assert model_fingerprint(none) == model_fingerprint(_project(exists=False))
    assert model_fingerprint(_project(CrackStatistics("fisher", "k", 50.0))) != model_fingerprint(plain)
    assert "crack_statistics" not in SLOPE.fingerprint_data(plain.section("slope"))


# ------------------------------------------------------------ RF-1d: the API and the report


def test_rf1d_the_api_and_the_report_say_it():
    workspace = Workspace()
    project = call(workspace, "project_new")["project_id"]
    call(workspace, "settings_set", project_id=project, probabilistic=True, samples=20)
    call(workspace, "slope_geometry_set", project_id=project, compute=False,
         tension_crack={"exists": True, "dip": 80.0, "dip_direction": 185.0},
         crack_statistics={"method": "fisher", "fisher_option": "k", "fisher": 81.0})
    call(workspace, "slope_geometry_set", project_id=project, compute=False, crack_statistics={"fisher": 324.0})
    found = call(workspace, "slope_get", project_id=project)["slope"]["crack_statistics"]
    assert found == {"method": "fisher", "fisher_option": "k", "fisher": 324.0}
    keys = [v["key"] for v in call(workspace, "random_variables", project_id=project)["variables"]]
    assert "slope.tension_crack.orientation" in keys
    html = call(workspace, "report_html", project_id=project)["html"]
    # θ = 81°/√324 = 4.5°
    assert "Tension crack · dip and dip direction" in html and "K = 324" in html and "θ = 4.5" in html
    try:
        call(workspace, "slope_geometry_set", project_id=project, crack_statistics={"fisher": -1.0})
    except (ApiError, FieldError) as error:
        assert "crack_statistics.fisher" in error.said.render(str)
    else:
        raise AssertionError("a negative dispersion is refused")


# ------------------------------------------------------------ the dialog


def _editor(project):
    from ogr_suprablock.gui.slope_dialogs import SlopeGeometryEditor

    return SlopeGeometryEditor(SLOPE.write(project.section("slope")), "metric_kpa", probabilistic=True)


def test_rf1_the_dialog_gives_it_and_greys_what_it_replaces():
    apart = {"tension_crack.dip": Distribution("normal", 3.0, 9.0, 9.0)}
    with program():
        editor = _editor(_project(distributions=apart))
        assert editor.values()["crack_statistics"] == {"method": "dip_dip_direction", "fisher_option": "std",
                                                       "fisher": None}  # what the project has, not what is proposed
        assert editor.distributions["tension_crack.dip"].isEnabled()
        assert not editor.crack_option.isEnabled() and editor.crack_option.toolTip()
        editor.crack_method.setCurrentIndex(editor.crack_method.findData("fisher"))
        assert editor.crack_option.isEnabled()
        for key in ("tension_crack.dip", "tension_crack.dip_direction"):
            assert not editor.distributions[key].isEnabled() and "Fisher" in editor.distributions[key].toolTip()
            assert editor.boxes[key].isEnabled()
        assert editor.distributions["tension_crack.distance"].isEnabled()
        assert editor.values()["crack_statistics"] == {"method": "fisher", "fisher_option": "std", "fisher": 10.0}
        editor.crack_option.setCurrentIndex(editor.crack_option.findData("k"))
        found = editor.values()["crack_statistics"]
        assert found["fisher_option"] == "k" and abs(found["fisher"] - 65.61) < 1e-9  # (81/10)²
        editor.crack_option.setCurrentIndex(editor.crack_option.findData("std"))
        assert abs(editor.values()["crack_statistics"]["fisher"] - 10.0) < 1e-9
        assert editor.values()["distributions"]["tension_crack.dip"] is not None  # kept
        editor.checks["tension_crack.exists"].setChecked(False)
        assert not editor.crack_method.isEnabled() and not editor.distributions["tension_crack.dip"].isEnabled()
        editor.checks["tension_crack.exists"].setChecked(True)
        assert editor.crack_method.isEnabled() and not editor.distributions["tension_crack.dip"].isEnabled()
        assert not editor.invalid_reason()


def test_rf1_in_a_deterministic_analysis_the_dialog_has_none_of_it():
    from ogr_suprablock.gui.slope_dialogs import SlopeGeometryEditor

    with program():
        editor = SlopeGeometryEditor(SLOPE.write(_project().section("slope")), "metric_kpa")
        assert editor.crack_method is None and "crack_statistics" not in editor.values()
