# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 012, RF-2 to RF-4, RF-6, RF-7, RF-9: the random variables of a project, their samples and the model of one
sample."""

from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from ogr_suprablock.core.joints.model import FISHER, FISHER_K, with_family
from ogr_suprablock.core.loads.model import PointLoad
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.probabilistic.variables import draw, random_variables, sample_problem, sample_project
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.project.model import default_project
from ogr_suprablock.core.water.model import ELEVATION, WATER_SURFACE

NORMAL = Distribution("normal", 3.0, 9.0, 9.0)


def _project(**settings):
    project = default_project("metric_kpa")
    return project.with_section("settings", replace(project.section("settings"), probabilistic=True, **settings))


def _with(project, key, **values):
    return project.with_section(key, replace(project.section(key), **values))


def _keys(project):
    return [v.key for v in random_variables(project)[0]]


def test_each_datum_of_the_slope_the_water_and_the_loads_is_a_variable_only_when_it_is_used():
    project = _project()
    slope = project.section("slope")
    every = {key: NORMAL for key in ("face.dip", "face.length", "upper_face.bench_width", "tension_crack.dip",
                                     "material.unit_weight")}
    project = _with(project, "slope", distributions=every)
    assert _keys(project) == ["slope.face.dip", "slope.face.length", "slope.upper_face.bench_width",
                              "slope.material.unit_weight"]  # the default project gives length and bench, no crack
    project = _with(project, "slope", face=replace(slope.face, use_default_length=True),
                    tension_crack=replace(slope.tension_crack, exists=True))
    assert _keys(project) == ["slope.face.dip", "slope.upper_face.bench_width", "slope.tension_crack.dip",
                              "slope.material.unit_weight"]
    water = project.section("water")
    project = _with(_project(), "water", distributions={"groundwater.elevation": Distribution("uniform", 0, 1, 1),
                                                        "groundwater.hu": Distribution("uniform", 0, 0.1, 0.0),
                                                        "ponded.elevation": Distribution("uniform", 0, 1, 1)})
    assert _keys(project) == []  # dry and without ponded water
    project = _with(project, "water", groundwater=replace(water.groundwater, method=WATER_SURFACE))
    assert _keys(project) == ["water.groundwater.hu"]
    project = _with(project, "water", groundwater=replace(water.groundwater, method=ELEVATION),
                    ponded=replace(water.ponded, apply=True))
    assert _keys(project) == ["water.ponded.elevation", "water.groundwater.elevation", "water.groundwater.hu"]
    # R01-41, RF-5: the ratio of a sliding block is the block flexure toppling's only (spec 018 samples it)
    project = _with(_project(), "loads", point_loads=(PointLoad(magnitude=10.0, distribution=NORMAL), PointLoad()),
                    distributions={"application.sliding": Distribution("uniform", 0, 0.05, 0.05)})
    assert _keys(project) == ["loads.point_loads.0.magnitude"]


def test_a_distribution_without_spread_is_no_variable_and_a_bad_one_is_said():
    project = _with(_project(), "slope", distributions={"face.dip": Distribution("normal", 3.0, 0.0, 0.0)})
    assert _keys(project) == []  # RF-6: both relative limits 0, its mean
    joints = project.section("joints")
    prop = replace(joints.properties[0], distributions={"cohesion": Distribution("lognormal", 1.0, 1.0, 1.0)})
    project = _with(project, "joints", properties=(prop,))  # the cohesion of the default property is 0
    try:
        random_variables(project)
    except ProjectError as error:
        assert error.said.code == "probabilistic.bad_variable" and "cohesion" in error.said.english
    else:
        raise AssertionError("a lognormal of a mean 0 was sampled")


def test_the_parameters_of_the_model_of_a_used_property_and_their_correlation():
    project = _project()
    joints = project.section("joints")
    prop = replace(joints.properties[0], parameters={**joints.properties[0].parameters, "mohr_coulomb": (5.0, 35.0, 0)},
                   distributions={"cohesion": Distribution("normal", 1.0, 2.0, 2.0),
                                  "friction_angle": Distribution("normal", 2.0, 5.0, 5.0),
                                  "jrc": Distribution("normal", 1.0, 2.0, 2.0),  # not of its model
                                  "waviness": Distribution("uniform", 0.0, 0.0, 5.0)})
    project = _with(project, "joints", properties=(prop,))
    variables, correlations = random_variables(project)
    assert [v.key for v in variables] == ["property.p1.cohesion", "property.p1.friction_angle", "property.p1.waviness"]
    assert correlations == ()
    project = _with(project, "joints", properties=(replace(prop, correlate=True, correlation=-0.8),))
    [correlation] = random_variables(project)[1]
    assert (correlation.first, correlation.second, correlation.coefficient) == \
        ("property.p1.cohesion", "property.p1.friction_angle", -0.8)
    assert variables[0].columns[0].name.english == "Joint property «Joint property 1» · cohesion"


def test_the_orientations_vary_by_fisher_or_by_dip_and_dip_direction():
    project = _project()
    joints = project.section("joints")
    family = joints.families[0]
    rows = list(family.orientations)
    rows[0] = replace(rows[0], fisher=7.0)
    rows[1] = replace(rows[1], fisher=0.0)  # fixed
    rows[2] = replace(rows[2], dip_stats=NORMAL)  # ignored with Fisher
    fisher = _with(project, "joints", families=(replace(family, orientations=tuple(rows), statistics=FISHER),))
    [variable] = random_variables(fisher)[0]
    assert variable.key == "orientation.f1.0" and [c.key for c in variable.columns] == [
        "orientation.f1.0.dip", "orientation.f1.0.dip_direction"]
    assert abs(variable.core.k - (81.0 / 7.0) ** 2) < 1e-9  # Butler (1992)
    with_k = _with(fisher, "joints", families=(replace(fisher.section("joints").families[0], fisher_option=FISHER_K),))
    assert random_variables(with_k)[0][0].core.k == 7.0
    planes = _with(project, "joints", families=(replace(family, orientations=tuple(rows)),))
    [variable] = random_variables(planes)[0]
    assert variable.key == "orientation.f1.2" and variable.columns[0].name.english == "Joint 3 · dip"
    excluded = _with(planes, "joints", families=(replace(planes.section("joints").families[0], included=False),
                                                 replace(family, key="f2", included=True)))
    assert _keys(excluded) == []


def test_the_same_seed_gives_the_same_numbers_and_one_more_variable_changes_no_other():
    project = _with(_project(samples=200), "slope", distributions={"face.dip": NORMAL})
    first, again = draw(project), draw(project)
    assert first.names == ("slope.face.dip",) and first.values.shape == (200, 1) and first.seed == 10116
    assert np.array_equal(first.values, again.values)
    assert not np.array_equal(first.values, draw(project, seed=1).values)
    values = first.values[:, 0]
    assert values.min() >= 56.0 and values.max() <= 74.0  # 65 ± 9
    more = _with(project, "slope", distributions={"face.dip": NORMAL, "material.unit_weight": NORMAL})
    both = draw(more)
    assert np.array_equal(both.values[:, both.names.index("slope.face.dip")], values)
    monte_carlo = draw(_with(project, "settings", sampling="monte_carlo"))
    assert not np.array_equal(monte_carlo.values, first.values)


def test_each_value_reaches_its_datum_in_the_model_of_a_sample():
    project = _project()
    joints = project.section("joints")
    prop = joints.properties[0]
    names = ("slope.face.dip", "water.groundwater.hu", "loads.point_loads.0.magnitude", "loads.application.sliding",
             "property.p1.friction_angle", "property.p1.waviness", "orientation.f1.1.dip",
             "orientation.f1.1.dip_direction")
    project = _with(project, "loads", point_loads=(PointLoad(magnitude=10.0),))
    sample = sample_project(project, names, (71.5, 0.4, 12.0, 0.8, 38.0, 3.0, 66.0, 230.0))
    assert sample.section("slope").face.dip == 71.5 and sample.section("water").groundwater.hu == 0.4
    loads = sample.section("loads")
    assert loads.point_loads[0].magnitude == 12.0 and loads.application.sliding == 0.8
    changed = sample.section("joints")
    assert changed.properties[0].values() == (0.0, 38.0, 0.0) and changed.properties[0].waviness == 3.0
    assert (changed.families[0].orientations[1].dip, changed.families[0].orientations[1].dip_direction) == (66.0, 230.0)
    assert changed.families[0].orientations[0] == joints.families[0].orientations[0] and prop.values()[1] == 35.0
    assert project.section("slope").face.dip == 65.0  # the project given never changes
    assert sample_problem(sample) is None
    assert sample_problem(sample_project(project, ("slope.face.height",), (-1.0,))).code == "field.positive"


def test_the_fingerprint_takes_the_distributions_only_when_probabilistic():
    project = _project()
    with_distribution = _with(project, "slope", distributions={"face.dip": NORMAL})
    assert model_fingerprint(with_distribution) != model_fingerprint(project)
    deterministic = _with(with_distribution, "settings", probabilistic=False)
    assert model_fingerprint(deterministic) == model_fingerprint(_with(project, "settings", probabilistic=False))
    assert model_fingerprint(_with(project, "settings", seed=5)) != model_fingerprint(project)
    variable = _with(project, "settings", constant_seed=False)
    assert model_fingerprint(_with(variable, "settings", seed=5)) == model_fingerprint(variable)
    assert not np.isnan(draw(with_distribution).values).any()


def test_the_correlation_of_cohesion_and_friction_moves_the_samples():
    """RF-4 (rule 7): with the box ticked the ranks of the friction follow those of the cohesion with the coefficient
    (Iman and Conover 1982, OGR-CoreBlock 010); the values of each stay the same."""

    from scipy import stats

    project = _project(samples=400)
    joints = project.section("joints")
    prop = replace(joints.properties[0], parameters={**joints.properties[0].parameters, "mohr_coulomb": (5.0, 35, 0)},
                   distributions={"cohesion": Distribution("normal", 1.0, 3.0, 3.0),
                                  "friction_angle": Distribution("normal", 2.0, 6.0, 6.0)})
    free = draw(_with(project, "joints", properties=(prop,)))
    tied = draw(_with(project, "joints", properties=(replace(prop, correlate=True, correlation=-0.8),)))
    rho_free = stats.spearmanr(free.values[:, 0], free.values[:, 1]).statistic
    rho_tied = stats.spearmanr(tied.values[:, 0], tied.values[:, 1]).statistic
    assert abs(rho_free) < 0.15 and abs(rho_tied - (-0.8)) < 0.05
    assert np.array_equal(np.sort(free.values[:, 1]), np.sort(tied.values[:, 1]))
