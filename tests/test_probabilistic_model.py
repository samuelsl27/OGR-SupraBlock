# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012, RF-1 to RF-4, RF-15, RF-22: the distribution of a datum, where each section keeps it, the statistics of the
settings and format version 12."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from _fakes import UNIT_KEYS, analyses

from ogr_suprablock.core.joints.model import FISHER, FISHER_K, Orientation, default_joints, with_family
from ogr_suprablock.core.joints.section import JOINTS
from ogr_suprablock.core.loads.model import Loads, PointLoad
from ogr_suprablock.core.loads.section import LOADS
from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.probabilistic.distribution import (
    Distribution,
    problem,
    read_distribution,
    write_distribution,
)
from ogr_suprablock.core.project import fileformat
from ogr_suprablock.core.project.compute import compute
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.project.sections import SETTINGS, Settings
from ogr_suprablock.core.slope.model import Slope
from ogr_suprablock.core.slope.section import SLOPE
from ogr_suprablock.core.views.geometry import slope_geometry
from ogr_suprablock.core.water.model import Water
from ogr_suprablock.core.water.section import WATER

DATA = Path(__file__).resolve().parent / "data"
NORMAL = Distribution("normal", 3.0, 9.0, 9.0)
LOGNORMAL = Distribution("lognormal", 2.0, 2.0, 4.0)


def _refused(read, data, path: str) -> FieldError:
    try:
        read(data)
    except FieldError as error:
        assert error.path == path, (error.path, path)
        return error
    raise AssertionError(f"accepted: {data}")


# ------------------------------------------------------------ T1: the distribution


def test_a_distribution_goes_and_comes_back():
    written = write_distribution(NORMAL)
    assert written == {"kind": "normal", "std": 3.0, "relative_minimum": 9.0, "relative_maximum": 9.0}
    assert read_distribution(json.loads(json.dumps(written)), "d") == NORMAL
    assert NORMAL.params(70.0) == (70.0, 3.0, 9.0, 9.0) and NORMAL.varies()
    assert not Distribution("normal", 3.0, 0.0, 0.0).varies() and not Distribution().varies()


def test_a_bad_distribution_is_refused_by_its_path():
    good = write_distribution(NORMAL)
    _refused(lambda d: read_distribution(d, "d"), {**good, "kind": "cauchy"}, "d.kind")
    _refused(lambda d: read_distribution(d, "d"), {**good, "std": -1.0}, "d.std")
    _refused(lambda d: read_distribution(d, "d"), {**good, "relative_maximum": float("inf")}, "d.relative_maximum")
    _refused(lambda d: read_distribution(d, "d"), {**good, "shape": 1.0}, "d.shape")
    _refused(lambda d: read_distribution(d, "d"), {"kind": "normal"}, "d.std")


def test_whether_a_distribution_is_defined_is_asked_to_the_core():
    """OGR-CoreBlock 010, RF-6: a lognormal needs a positive mean; a normal with a deviation is defined."""

    assert problem(LOGNORMAL, 0.0).code == "probabilistic.mean_not_positive"
    assert problem(LOGNORMAL, 40.0) is None and problem(NORMAL, 70.0) is None
    assert problem(Distribution("normal", 0.0, 1.0, 1.0), 5.0).code == "probabilistic.std_invalid"
    assert problem(Distribution("lognormal", 2.0, 0.0, 0.0), 0.0) is None  # fixed: its mean


# ------------------------------------------------------------ T2: the statistics of the settings


def test_the_statistics_by_default_and_back():
    settings = SETTINGS.default()
    assert (settings.probabilistic, settings.sampling, settings.samples, settings.constant_seed, settings.seed) == \
        (False, "latin_hypercube", 1000, True, 10116)
    changed = replace(settings, probabilistic=True, sampling="monte_carlo", samples=500, constant_seed=False, seed=7)
    written = SETTINGS.write(changed)
    assert written["statistics"] == {"probabilistic": True, "sampling": "monte_carlo", "samples": 500,
                                     "constant_seed": False, "seed": 7}
    assert SETTINGS.read(json.loads(json.dumps(written)), "settings") == changed


def test_bad_statistics_are_refused_by_their_path():
    written = SETTINGS.write(SETTINGS.default())

    def with_statistics(**values):
        return {**written, "statistics": {**written["statistics"], **values}}

    read = lambda d: SETTINGS.read(d, "settings")  # noqa: E731
    _refused(read, with_statistics(samples=0), "settings.statistics.samples")
    _refused(read, with_statistics(samples=1_000_001), "settings.statistics.samples")
    _refused(read, with_statistics(samples=10.5), "settings.statistics.samples")
    _refused(read, with_statistics(seed=-1), "settings.statistics.seed")
    _refused(read, with_statistics(sampling="sobol"), "settings.statistics.sampling")


def test_the_statistics_do_not_change_a_deterministic_model():
    project = default_project("metric_kpa")
    changed = project.with_section("settings", replace(project.section("settings"), sampling="monte_carlo",
                                                       samples=50, seed=3))
    assert model_fingerprint(changed) == model_fingerprint(project)


# ------------------------------------------------------------ T3: the slope, the water and the loads


def test_the_slope_keeps_its_distributions_and_stays_hashable():
    slope = replace(Slope(), distributions=(("face.dip", NORMAL), ("upper_face.dip", Distribution("triangular", 0.0,
                                                                                                  2.0, 2.0))))
    written = SLOPE.write(slope)
    assert written["distributions"]["face.dip"] == write_distribution(NORMAL)
    assert SLOPE.read(json.loads(json.dumps(written)), "slope") == slope
    assert hash(slope) == hash(replace(slope)) and slope_geometry(slope) is slope_geometry(slope)
    bad = {**written, "distributions": {"face.overhanging": write_distribution(NORMAL)}}
    error = _refused(lambda d: SLOPE.read(d, "slope"), bad, "slope.distributions.face.overhanging")
    assert error.said.code == "probabilistic.unknown_key"
    assert SLOPE.fingerprint_data(slope) == SLOPE.fingerprint_data(Slope())
    assert SLOPE.merged(Slope(), {"distributions": written["distributions"]}) == slope


def test_the_water_and_the_loads_keep_their_distributions():
    water = replace(Water(), distributions=(("groundwater.hu", Distribution("uniform", 0.0, 0.2, 0.0)),))
    assert WATER.read(json.loads(json.dumps(WATER.write(water))), "water") == water
    assert WATER.fingerprint_data(water) == WATER.fingerprint_data(Water())
    loads = Loads(point_loads=(PointLoad(magnitude=100.0, distribution=Distribution("normal", 10.0, 30.0, 30.0)),
                               PointLoad(magnitude=50.0)),
                  distributions=(("application.sliding", Distribution("uniform", 0.0, 0.1, 0.1)),))
    written = LOADS.write(loads)
    assert written["point_loads"][1]["distribution"] is None
    assert LOADS.read(json.loads(json.dumps(written)), "loads") == loads
    assert LOADS.fingerprint_data(loads) == LOADS.fingerprint_data(replace(loads, distributions=(), point_loads=(
        PointLoad(magnitude=100.0), PointLoad(magnitude=50.0))))
    row = {k: v for k, v in written["point_loads"][1].items() if k != "distribution"}
    assert LOADS.merged(Loads(), {"point_loads": [row]}).point_loads[0].distribution is None  # the API may leave it


# ------------------------------------------------------------ T4: the joints


def _probabilistic_joints():
    joints = default_joints()
    prop = replace(joints.properties[0], distributions=(("friction_angle", LOGNORMAL),
                                                        ("cohesion", Distribution("normal", 1.0, 2.0, 2.0))),
                   correlate=True, correlation=-0.7)
    family = joints.families[0]
    orientations = list(family.orientations)
    orientations[1] = replace(orientations[1], fisher=7.0)
    orientations[2] = replace(orientations[2], dip_stats=NORMAL)
    joints = replace(joints, properties=(prop,))
    return with_family(joints, 0, orientations=tuple(orientations), statistics=FISHER, fisher_option=FISHER_K)


def test_the_joints_keep_their_statistics():
    joints = _probabilistic_joints()
    written = JOINTS.write(joints)
    assert written["properties"][0]["statistics"]["correlation"] == -0.7
    assert written["families"][0]["statistics"] == {"method": "fisher", "fisher_option": "k"}
    assert written["families"][0]["orientations"][0]["statistics"] is None
    assert written["families"][0]["orientations"][1]["statistics"] == {"dip": None, "dip_direction": None,
                                                                       "fisher": 7.0}
    assert JOINTS.read(json.loads(json.dumps(written)), "joints") == joints
    assert JOINTS.fingerprint_data(joints) == JOINTS.fingerprint_data(default_joints())
    assert JOINTS.read_families(joints, written["families"]) == joints
    assert JOINTS.read_properties(joints, written["properties"]) == joints


def test_bad_statistics_of_the_joints_are_refused_by_their_path():
    written = JOINTS.write(_probabilistic_joints())
    read = lambda d: JOINTS.read(d, "joints")  # noqa: E731
    bad = json.loads(json.dumps(written))
    bad["properties"][0]["statistics"]["correlation"] = -1.5
    _refused(read, bad, "joints.properties[0].statistics.correlation")
    bad = json.loads(json.dumps(written))
    bad["families"][0]["statistics"]["method"] = "bingham"
    _refused(read, bad, "joints.families[0].statistics.method")
    bad = json.loads(json.dumps(written))
    bad["families"][0]["orientations"][1]["statistics"]["fisher"] = -3.0
    _refused(read, bad, "joints.families[0].orientations[1].statistics.fisher")
    bad = json.loads(json.dumps(written))
    bad["properties"][0]["statistics"]["distributions"]["spacing"] = write_distribution(NORMAL)
    _refused(read, bad, "joints.properties[0].statistics.distributions.spacing")
    assert Orientation(fisher=0.0).has_statistics() and not Orientation().has_statistics()


# ------------------------------------------------------------ T5: the display option and format 12


def test_the_probability_in_the_titles_is_a_display_option():
    views = default_project("metric_kpa").section("views")
    assert views.display["results"]["probability_percent"] is False


def test_the_files_of_earlier_versions_open_deterministic_and_without_distributions():
    assert fileformat.CURRENT_VERSION == 13
    with analyses():  # the samples were written with no analysis registered
        for version in range(1, 13):
            loaded = fileformat.from_bytes((DATA / f"format_v{version}.ogrsb").read_bytes(), UNIT_KEYS)
            project = loaded.project
            assert loaded.converted_from == version and not project.section("settings").probabilistic, version
            assert project.section("slope").distributions == () and project.section("water").distributions == ()
            joints = project.section("joints")
            assert all(p.distributions == () and not p.correlate for p in joints.properties)
            assert all(not o.has_statistics() for f in joints.families for o in f.orientations)
        current = (DATA / "format_v13.ogrsb").read_bytes()
        assert fileformat.from_bytes(current, UNIT_KEYS).converted_from is None
        eleven = fileformat.from_bytes((DATA / "format_v11.ogrsb").read_bytes(), UNIT_KEYS)
        assert fileformat.to_bytes(eleven.project, eleven.results, "0.0.0", "0.0.0") == current


def test_a_deterministic_result_of_a_file_of_version_11_stays_current():
    """The fingerprint of a deterministic model does not change with format 12 (plan, «La huella del modelo no cambia
    en determinista»): a result saved by version 11 is current when it opens."""

    project = default_project("metric_kpa")
    results = compute(project, keys=("wedge",))
    data = json.loads(fileformat.to_bytes(project, results, "0.0.0", "0.0.0").decode("utf-8"))
    data["format_version"] = 11
    model = data["model"]
    del model["settings"]["statistics"], model["slope"]["distributions"], model["water"]["distributions"]
    del model["loads"]["distributions"], model["views"]["display"]["results"]
    for prop in model["joints"]["properties"]:
        del prop["statistics"]
    for family in model["joints"]["families"] + [model["joints"]["basal"]]:
        del family["statistics"]
        for orientation in family["orientations"]:
            del orientation["statistics"]
    loaded = fileformat.from_bytes(json.dumps(data).encode("utf-8"), UNIT_KEYS)
    assert loaded.converted_from == 11 and loaded.project == project
    assert loaded.results["wedge"].is_current(loaded.project)
    assert isinstance(loaded.project.section("settings"), Settings)
