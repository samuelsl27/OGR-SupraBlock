# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The random variables of a project, their samples and the model of one sample (spec 012, RF-2 to RF-4, RF-6, RF-7,
RF-9; plan, «El catálogo de variables», «El plan de muestreo del núcleo»).

A **variable** is a datum of the model whose distribution varies and that the calculation uses: the slope, the water
and the loads by the key of the datum (``slope.face.dip``, ``water.groundwater.hu``, ``loads.application.sliding``,
``loads.point_loads.0.magnitude``, and since R02-13 ``loads.slope_face.pressure`` and ``loads.seismic.horizontal``); the
parameters and the waviness of a joint property used by an included set
(``property.p1.friction_angle``, ``property.p1.waviness``: a property's distribution reaches every joint that uses it,
as the reference program's «Joint Property Statistics»); and the orientation of a joint of an included set, or of the
basal set when the wedge has a basal joint (``orientation.f1.1``, ``orientation.basal.0``: the set's key and the row
from 0), with two columns, ``.dip`` and ``.dip_direction``. A datum that is not used (the length with the default
length, a crack that does not exist, the groundwater elevation with another method, a set excluded) keeps its
distribution and is not sampled (RF-2, casos límite).

With review R01-31 (RF-1, RF-3): the spacing of the toppling of an included set (``spacing.f1``), one value per sample
for all its joints, only with the toppling active; and the parameters of a bolt property some pattern or spot bolt uses
(``bolt.b1.tensile_capacity``: those ``bolt_variables`` gives), one value per sample for all its bolts.

With review R02-19: a joint property whose shear strength is random draws one factor per sample
(``property.p1.strength``: τ over the τ of the mean parameters, of mean 1 and deviation its coefficient of variation)
instead of its parameters and their correlation; its waviness keeps its own distribution.

With the persistence of spec 013 (its RF-3, RF-4, decision 7): the length of joint 1 and of joint 2
(``persistence.joint_1``, ``persistence.joint_2``) when ticked with a distribution that varies, and with large spacing
the position of the point where the joints meet on the face (``persistence.position``), uniform from 0 (crest) to 1
(toe): one value of each per sample, for all its pairs. With the bench design on, the dip of the slope face is not
sampled (its RF-17): the bench design sweeps it; nor is the bench width, which the bench design gives.

With review R02-25 (RF-1): the tension crack can vary as a plane, drawn from a Fisher distribution: one variable,
``slope.tension_crack.orientation``, with the columns of its dip and its dip direction, whose own distributions are then
kept and not sampled.

The sampling is OGR-CoreBlock 010's (``Sampling``): Monte Carlo or Latin Hypercube (McKay, Beckman and Conover 1979),
one sequence of random numbers per variable from the seed and its key (so adding or removing one changes no other), the
Fisher distribution (Fisher 1953) with K = (81°/θ)² from a deviation θ (Butler 1992), the dip and dip direction apart
normalised to the planes of spec 002, and the rank correlation of the cohesion and the friction of Mohr-Coulomb (Iman
and Conover 1982). The mean of each variable is the value of its datum.

Units: internal (degrees, m, kPa, kN/m³, kN; ratios and Hu without unit).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Sequence

import numpy as np
from ogr_coreblock.strength import MODELS

from ogr_suprablock.core.joints.model import BASAL_KEY, FISHER, FISHER_K, MODEL_KEYS, STRENGTH, WAVINESS_KEY, Joints
from ogr_suprablock.core.messages import ProjectError, Said, Term, say
from ogr_suprablock.core.probabilistic.distribution import Distribution, of, problem, write_distribution

#: the name (a message of the core, those of spec 011) and the quantity of each datum of the slope, the water and the
#: loads that takes a distribution
NAMES: dict[str, tuple[str, str]] = {
    "slope.face.dip": ("sensitivity.slope_face_dip", "angle"),
    "slope.face.dip_direction": ("sensitivity.slope_face_dip_direction", "angle"),
    "slope.face.height": ("sensitivity.slope_height", "length"),
    "slope.face.length": ("sensitivity.slope_length", "length"),
    "slope.upper_face.dip": ("sensitivity.upper_face_dip", "angle"),
    "slope.upper_face.dip_direction": ("sensitivity.upper_face_dip_direction", "angle"),
    "slope.upper_face.bench_width": ("sensitivity.bench_width", "length"),
    "slope.base.inclination": ("sensitivity.base_inclination", "angle"),
    "slope.tension_crack.dip": ("sensitivity.crack_dip", "angle"),
    "slope.tension_crack.dip_direction": ("sensitivity.crack_dip_direction", "angle"),
    "slope.tension_crack.distance": ("sensitivity.crack_distance", "length"),
    "slope.material.unit_weight": ("sensitivity.unit_weight", "unit_weight"),
    "water.ponded.elevation": ("sensitivity.ponded_elevation", "coordinate"),
    "water.groundwater.elevation": ("sensitivity.groundwater_elevation", "coordinate"),
    "water.groundwater.hu": ("sensitivity.hu", ""),
    "water.groundwater.percent": ("sensitivity.percent_filled", ""),  # review R01-30, RF-6
    # R02-13, RF-2: the pressures and the seismic coefficients
    "loads.slope_face.pressure": ("sensitivity.slope_pressure", "stress"),
    "loads.upper_face.pressure": ("sensitivity.upper_pressure", "stress"),
    "loads.seismic.horizontal": ("sensitivity.seismic_horizontal", ""),
    "loads.seismic.vertical": ("sensitivity.seismic_vertical", ""),
    "loads.seismic.coefficient": ("sensitivity.seismic_coefficient", ""),
    "loads.application.sliding": ("sensitivity.application", ""),
    # spec 018, RF-15: only with the block flexure toppling
    "loads.application.shearing": ("sensitivity.application_shearing", ""),
    "loads.application.flexural": ("sensitivity.application_flexural", ""),
    "slope.material.rock_friction_angle": ("sensitivity.rock_friction_angle", "angle"),
    "slope.material.rock_cohesion": ("sensitivity.rock_cohesion", "stress"),
    "slope.material.rock_tensile_strength": ("sensitivity.rock_tensile_strength", "stress"),
}
#: the data only the block flexure toppling uses (spec 018; R01-41, RF-5, the ratio of a sliding block): they are sampled
#: only with it (rule 7)
FLEXURE_ONLY = ("material.rock_friction_angle", "material.rock_cohesion", "material.rock_tensile_strength",
                "application.sliding", "application.shearing", "application.flexural")


@dataclass(frozen=True)
class Column:
    """A column of the samples: its name (``slope.face.dip``, ``orientation.f1.1.dip``), what it is called (a message)
    and its quantity (a name of OGR-CoreBlock 012; empty without unit; ``stress`` with ``power`` for the a of the power
    curve, kPa^(1−b))."""

    key: str
    name: Said
    quantity: str
    power: float = 1.0

    def as_dict(self) -> dict:
        terms = sorted(k for k, v in self.name.fields.items() if isinstance(v, Term))
        return {"key": self.key, "name": {**self.name.as_dict(), "terms": terms}, "quantity": self.quantity,
                "power": self.power}


@dataclass(frozen=True)
class Variable:
    """A random variable: its key, its columns, the variable of OGR-CoreBlock 010 that draws it and what its datum is
    (its distribution and its mean, for the messages and the API)."""

    key: str
    columns: tuple[Column, ...]
    core: Any
    distribution: Distribution | None = None
    mean: float | None = None


# ------------------------------------------------------------ the catalogue (RF-2 to RF-4, RF-6)


def _scalar(key: str, name: Said, quantity: str, distribution: Distribution, mean: float, power: float = 1.0):
    from ogr_coreblock.statistics import RandomVariable

    reason = problem(distribution, mean)
    if reason is not None:
        raise ProjectError(say("probabilistic.bad_variable", variable=name.english, reason=reason.english))
    return Variable(key, (Column(key, name, quantity, power),),
                    RandomVariable(key, distribution.core_kind, distribution.params(mean)), distribution, float(mean))


def _used_slope(slope, key: str) -> bool:
    if key == "face.length":
        return not slope.face.use_default_length
    if key == "upper_face.bench_width":
        return not slope.upper_face.use_default_bench_width
    if key.startswith("tension_crack."):
        return slope.tension_crack.exists
    return True


def _used_water(water, key: str) -> bool:
    from ogr_suprablock.core.water.model import ELEVATION, PERCENT_FILLED, WATER_SURFACE

    method = water.groundwater.method
    if key == "ponded.elevation":
        return water.ponded.apply
    if key == "groundwater.elevation":
        return method == ELEVATION
    if key == "groundwater.percent":  # review R01-30, RF-6
        return method == PERCENT_FILLED
    return method in (ELEVATION, WATER_SURFACE, PERCENT_FILLED)  # groundwater.hu


def _used_loads(loads, key: str) -> bool:
    """R02-13, RF-2b: the pressure of a face ticked and the coefficients of the way of the direction chosen (a mean of 0
    is one: the coefficient of a sample is not); the coefficient along a null vector gives no force."""

    from ogr_suprablock.core.loads.model import SLOPE, VECTOR

    group, name = key.split(".")
    if name == "pressure":
        return getattr(loads, group).apply
    if group == "seismic":
        if name != "coefficient":
            return loads.seismic.direction == SLOPE
        return loads.seismic.direction != SLOPE and (loads.seismic.direction != VECTOR or any(loads.seismic.vector))
    return True


#: the data of the slope the bench design gives itself (spec 013, RF-17): the dip of the face and the bench width
SWEPT = ("face.dip", "upper_face.bench_width")


#: the data of the crack a Fisher distribution of its plane replaces (review R02-25, RF-1b)
CRACK_PLANE = ("tension_crack.dip", "tension_crack.dip_direction")


def _crack_variable(slope) -> list[Variable]:
    """The plane of the tension crack drawn from its Fisher distribution (review R02-25, RF-1), as a joint's; none
    with a dispersion of 0 or none given."""

    from ogr_coreblock.statistics import FisherVariable

    found = slope.crack_statistics
    k = _fisher_k(found, found.fisher)
    if k is None:
        return []
    keys = [f"slope.{key}" for key in CRACK_PLANE]
    crack = slope.tension_crack
    return [Variable("slope.tension_crack.orientation", tuple(Column(k_, say(NAMES[k_][0]), "angle") for k_ in keys),
                     FisherVariable("slope.tension_crack.orientation", crack.dip, crack.dip_direction, k))]


def _section_variables(project) -> list[Variable]:
    from ogr_suprablock.core.loads.model import DISTRIBUTED as LOADS
    from ogr_suprablock.core.slope.model import DISTRIBUTED as SLOPE
    from ogr_suprablock.core.water.model import DISTRIBUTED as WATER

    out = []
    slope, water, loads = project.section("slope"), project.section("water"), project.section("loads")
    from ogr_suprablock.core.bench.model import design_on

    swept = design_on(project)  # spec 013, RF-17: the bench design sweeps the dip of the face
    flexure = project.section("settings").toppling_model == "block_flexure"
    fisher = slope.tension_crack.exists and slope.crack_statistics.method == FISHER  # review R02-25, RF-1b
    for head, section, used, order in (("slope", slope, _used_slope, SLOPE), ("water", water, _used_water, WATER),
                                       ("loads", loads, _used_loads, LOADS)):
        for key, distribution in sorted(section.distributions, key=lambda pair: order.index(pair[0])):
            if not distribution.varies() or not used(section, key) or (swept and head == "slope" and key in SWEPT):
                continue
            if key in FLEXURE_ONLY and not flexure:
                continue
            if fisher and head == "slope" and key in CRACK_PLANE:
                continue
            group, name = key.split(".")
            full = f"{head}.{key}"
            code, quantity = NAMES[full]
            out.append(_scalar(full, say(code), quantity, distribution, getattr(getattr(section, group), name)))
        if fisher and head == "slope":
            out += _crack_variable(slope)
    for index, load in enumerate(loads.point_loads):
        if load.distribution is not None and load.distribution.varies():
            key = f"loads.point_loads.{index}.magnitude"
            out.append(_scalar(key, say("probabilistic.point_load", number=index + 1), "force", load.distribution,
                               load.magnitude))
    return out


#: the limit of the factor of a random shear strength over its mean: none in practice (review R02-19, plan, decision 4;
#: the distributions of OGR-CoreBlock 010 take a finite one, and with a coefficient of variation up to 1 no float below 1
#: is the probability of a value this large)
UNLIMITED = 1e6


def strength_distribution(prop) -> Distribution:
    """The distribution of the factor of the shear strength of ``prop`` (review R02-19, RF-3), of mean 1: down to 0 and
    without an upper limit."""

    return Distribution(prop.strength_distribution, float(prop.strength_cv), 1.0, UNLIMITED)


def _property_variables(project) -> tuple[list[Variable], list]:
    from ogr_coreblock.statistics import Correlation

    from ogr_suprablock.core.sensitivity.variables import PARAMETER_NAMES, STRENGTH_FACTOR

    joints: Joints = project.section("joints")
    used = joints.used_properties()
    out, correlations = [], []
    for prop in joints.properties:
        if prop.key not in used:
            continue
        info = MODELS[MODEL_KEYS[prop.model]]
        values = prop.values()
        varying = {}
        if prop.random == STRENGTH:  # review R02-19, RF-2: instead of the parameters of its model
            name = say("probabilistic.property", name=prop.name, what=STRENGTH_FACTOR)
            out.append(_scalar(f"property.{prop.key}.{STRENGTH}", name, "", strength_distribution(prop), 1.0))
        for slot, parameter in enumerate(info.parameters if prop.random != STRENGTH else ()):
            distribution = of(prop.distributions, parameter.key)
            if distribution is None or not distribution.varies():
                continue
            compound = "^" in parameter.unit
            quantity = "stress" if compound else {"kPa": "stress", "°": "angle"}.get(parameter.unit, "")
            power = 1.0 - float(values[1]) if compound else 1.0  # the a of the power curve: kPa^(1−b)
            key = f"property.{prop.key}.{parameter.key}"
            name = say("probabilistic.property", name=prop.name, what=PARAMETER_NAMES[parameter.key])
            out.append(_scalar(key, name, quantity, distribution, float(values[slot]), power))
            varying[parameter.key] = key
        waviness = of(prop.distributions, WAVINESS_KEY)
        if waviness is not None and waviness.varies():
            key = f"property.{prop.key}.{WAVINESS_KEY}"
            out.append(_scalar(key, say("probabilistic.property", name=prop.name, what=Term("waviness")), "angle",
                               waviness, prop.waviness))
        # RF-4: the cohesion and the friction of Mohr-Coulomb, both random and correlated
        if prop.model == "mohr_coulomb" and prop.correlate and {"cohesion", "friction_angle"} <= set(varying):
            correlations.append(Correlation(varying["cohesion"], varying["friction_angle"], float(prop.correlation)))
    return out, correlations


def _fisher_k(family, value: float | None) -> float | None:
    """The K of the Fisher dispersion of an orientation (RF-3): its K, or (81°/θ)² from its deviation θ (Butler 1992,
    OGR-CoreBlock 010's ``fisher_k``); None (fixed) without one or with 0."""

    from ogr_coreblock.statistics import fisher_k

    if value is None or not value > 0.0:
        return None
    if family.fisher_option == FISHER_K:
        return float(value)
    return float(fisher_k(value).value[0])


def _orientation_variables(project) -> list[Variable]:
    from ogr_coreblock.statistics import FisherVariable, PlaneVariable

    joints: Joints = project.section("joints")
    numbered = {(index, row): number for number, index, row in joints.numbered()}
    sets = [(index, family) for index, family in enumerate(joints.families) if family.included]
    if project.section("settings").block_shape == "basal_joint":
        sets.append((None, joints.basal_set()))
    out = []
    for index, family in sets:
        for row, orientation in enumerate(family.orientations):
            key = f"orientation.{family.key if index is not None else BASAL_KEY}.{row}"
            if index is None:
                def name(what, row=row):
                    return say("probabilistic.basal", row=row + 1, what=Term(what))
            else:
                def name(what, number=numbered[(index, row)]):
                    return say("probabilistic.joint", number=number, what=Term(what))
            columns = (Column(f"{key}.dip", name("dip"), "angle"),
                       Column(f"{key}.dip_direction", name("dip direction"), "angle"))
            if family.statistics == FISHER:
                k = _fisher_k(family, orientation.fisher)
                if k is not None:
                    out.append(Variable(key, columns, FisherVariable(key, orientation.dip, orientation.dip_direction,
                                                                     k)))
                continue
            dip = orientation.dip_stats or Distribution()
            direction = orientation.dip_direction_stats or Distribution()
            if not (dip.varies() or direction.varies()):
                continue
            for distribution, mean, column in ((dip, orientation.dip, columns[0]),
                                               (direction, orientation.dip_direction, columns[1])):
                reason = problem(distribution, mean)
                if reason is not None:
                    raise ProjectError(say("probabilistic.bad_variable", variable=column.name.english,
                                           reason=reason.english))
            out.append(Variable(key, columns, PlaneVariable(key, dip.core_kind, dip.params(orientation.dip),
                                                            direction.core_kind,
                                                            direction.params(orientation.dip_direction))))
    return out


def _spacing_variables(project) -> list[Variable]:
    """The spacing of the toppling of each included set with a distribution that varies (review R01-31, RF-1): only
    with the toppling active, which alone uses it."""

    if not project.section("settings").analyses.get("toppling", False):
        return []
    out = []
    for family in project.section("joints").families:
        if family.included and family.spacing_stats is not None and family.spacing_stats.varies():
            out.append(_scalar(f"spacing.{family.key}", say("probabilistic.spacing", name=family.name), "length",
                               family.spacing_stats, family.toppling_spacing))
    return out


def _bolt_variables(project) -> list[Variable]:
    """The parameters of each bolt property in use with a distribution that varies (review R01-31, RF-3)."""

    from ogr_suprablock.core.sensitivity.variables import bolt_parameter_name
    from ogr_suprablock.core.support.model import bolt_variables

    out = []
    for prop in project.section("support").used_properties():
        for found in bolt_variables(prop):
            distribution = of(prop.distributions, found.key)
            if distribution is None or not distribution.varies():
                continue
            name = say("probabilistic.bolt", name=prop.name, what=bolt_parameter_name(prop, found.key))
            out.append(_scalar(f"bolt.{prop.key}.{found.key}", name, found.quantity, distribution, found.value))
    return out


def _bench_variables(project) -> list[Variable]:
    """The lengths of the joints and the position of their intersection (spec 013, RF-3, RF-4)."""

    from ogr_suprablock.core.bench.model import LARGE, PERSISTENCE, persistence_on

    if not persistence_on(project):
        return []
    found = project.section("bench").persistence
    out = []
    for which in (1, 2):
        joint = found.joint(which)
        if joint.active and joint.distribution is not None and joint.distribution.varies():
            code = f"bench.joint_{which}" if found.length == PERSISTENCE else f"bench.trace_{which}"
            out.append(_scalar(f"persistence.joint_{which}", say(code), "length", joint.distribution, joint.mean))
    if found.spacing == LARGE:
        out.append(_scalar("persistence.position", say("bench.position_name"), "", Distribution("uniform", 0.0, 0.5, 0.5),
                           0.5))
    return out


def random_variables(project) -> tuple[tuple[Variable, ...], tuple]:
    """The random variables of ``project`` (RF-2, RF-3, RF-6) in the order of the work flow (slope, water, loads,
    properties, orientations, the spacing of the sets, the bolts) and the correlations of RF-4. Raises
    :class:`ProjectError` for a distribution that its mean does not define, naming the variable."""

    properties, correlations = _property_variables(project)
    return (tuple(_section_variables(project) + properties + _orientation_variables(project)
                  + _spacing_variables(project) + _bolt_variables(project) + _bench_variables(project)),
            tuple(correlations))


def columns(variables: Sequence[Variable]) -> tuple[Column, ...]:
    return tuple(c for v in variables for c in v.columns)


# ------------------------------------------------------------ the samples (RF-7, RF-9)


@dataclass(frozen=True)
class Samples:
    """``values`` (N, C) of the ``columns``, drawn with ``seed`` and ``method`` (a key of the settings)."""

    columns: tuple[Column, ...]
    values: np.ndarray
    seed: int
    method: str

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(c.key for c in self.columns)


def draw(project, seed: int | None = None, samples: int | None = None) -> Samples:
    """The samples of ``project`` (RF-7): its settings give the method and the number; ``seed`` the seed (by default
    that of the settings, which must be constant then)."""

    from ogr_coreblock.statistics import Sampling, SamplingMethod

    settings = project.section("settings")
    variables, correlations = random_variables(project)
    method = SamplingMethod.MONTE_CARLO if settings.sampling == "monte_carlo" else SamplingMethod.LATIN_HYPERCUBE
    seed = int(settings.seed if seed is None else seed)
    found = Sampling(tuple(v.core for v in variables), method, seed, correlations).draw(
        int(settings.samples if samples is None else samples))
    return Samples(columns(variables), np.asarray(found.values, dtype=float), int(found.seed), settings.sampling)


def _set(value, path: Sequence[str], number: float):
    """``value`` (a section or one of its groups) with the field at ``path`` set to ``number``."""

    if len(path) == 1:
        return replace(value, **{path[0]: float(number)})
    return replace(value, **{path[0]: _set(getattr(value, path[0]), path[1:], number)})


def sample_project(project, names: Sequence[str], values: Sequence[float]):
    """``project`` with the values of one sample (RF-7): each column at its datum, and the support with the spacing
    given (decision 10: no optimization in a probabilistic analysis). No check: a value out of the range of its datum
    is said by :func:`sample_problem`."""

    sections: dict[str, Any] = {}

    def section(key):
        if key not in sections:
            sections[key] = project.section(key)
        return sections[key]

    joints_changes: dict[tuple[str, str], dict[str, float]] = {}
    for name, value in zip(names, values):
        parts = name.split(".")
        head = parts[0]
        if head in ("slope", "water"):
            sections[head] = _set(section(head), parts[1:], value)
        elif head == "loads":
            loads = section("loads")
            if parts[1] == "point_loads":
                points = list(loads.point_loads)
                points[int(parts[2])] = replace(points[int(parts[2])], magnitude=float(value))
                sections["loads"] = replace(loads, point_loads=tuple(points))
            else:
                sections["loads"] = _set(loads, parts[1:], value)
        elif head == "property":
            joints_changes.setdefault(("property", parts[1]), {})[parts[2]] = float(value)
        elif head == "orientation":
            joints_changes.setdefault(("orientation", f"{parts[1]}.{parts[2]}"), {})[parts[3]] = float(value)
        elif head == "spacing":  # review R01-31, RF-1: the spacing of the set, for all its joints
            joints_changes.setdefault(("spacing", parts[1]), {})["toppling_spacing"] = float(value)
        elif head == "bolt":  # review R01-31, RF-3: the parameter of the property, for all its bolts
            from ogr_suprablock.core.support.model import with_bolt_value

            sections["support"] = with_bolt_value(section("support"), parts[1], parts[2], value)
        elif head == "persistence":  # spec 013
            bench = section("bench")
            found = bench.persistence
            if parts[1] == "position":
                found = replace(found, position=float(value))
            else:
                found = replace(found, **{parts[1]: replace(found.joint(int(parts[1][-1])), mean=float(value))})
            sections["bench"] = replace(bench, persistence=found)
        else:
            raise KeyError(name)
    if joints_changes:
        sections["joints"] = _joints_with(section("joints"), joints_changes)
    support = section("support")
    if any(p.optimize for p in support.patterns):
        sections["support"] = replace(support, patterns=tuple(replace(p, optimize=False) for p in support.patterns))
    for key, value in sections.items():
        project = project.with_section(key, value)
    return project


def _joints_with(joints: Joints, changes: dict) -> Joints:
    properties = list(joints.properties)
    for i, prop in enumerate(properties):
        found = changes.get(("property", prop.key))
        if not found:
            continue
        parameters = dict(prop.parameters)
        keys = [p.key for p in MODELS[MODEL_KEYS[prop.model]].parameters]
        values = list(parameters[prop.model])
        for what, value in found.items():
            if what == WAVINESS_KEY:
                prop = replace(prop, waviness=value)
            elif what == STRENGTH:
                prop = replace(prop, strength_multiplier=value)
            else:
                values[keys.index(what)] = value
        parameters[prop.model] = tuple(values)
        properties[i] = replace(prop, parameters=parameters)

    def moved(family):
        spacing = changes.get(("spacing", family.key))
        if spacing:
            family = replace(family, **spacing)
        orientations = list(family.orientations)
        changed = bool(spacing)
        for row, orientation in enumerate(orientations):
            found = changes.get(("orientation", f"{family.key}.{row}"))
            if found:
                orientations[row] = replace(orientation, **found)
                changed = True
        return replace(family, orientations=tuple(orientations)) if changed else family

    basal = joints.basal
    if any(key == ("orientation", f"{BASAL_KEY}.{row}") for key in changes
           for row in range(len(joints.basal_set().orientations))):
        basal = moved(joints.basal_set())
    return replace(joints, properties=tuple(properties), families=tuple(moved(f) for f in joints.families),
                   basal=basal)


def sample_problem(project) -> Said | None:
    """Why the model of a sample is not one the calculation can take (a sampled height of 0, a friction angle of 90°…),
    or None: the checks of each section, as a file is read (specs 002, 003, 007, 008)."""

    from ogr_suprablock.core.joints.model import check_joints
    from ogr_suprablock.core.loads.model import check_loads
    from ogr_suprablock.core.messages import FieldError
    from ogr_suprablock.core.slope.model import check_slope
    from ogr_suprablock.core.support.model import check_support
    from ogr_suprablock.core.water.model import check_water

    try:
        check_slope(project.section("slope"))
        check_water(project.section("water"))
        check_loads(project.section("loads"))
        check_joints(project.section("joints"))
        check_support(project.section("support"))  # review R01-31: a sampled capacity
    except FieldError as error:
        return error.said
    return None


# ------------------------------------------------------------ the fingerprint (plan, «La huella del modelo…»)


def fingerprint_data(project) -> dict | None:
    """What a probabilistic result depends on besides the deterministic model: the statistics of the settings (the
    seed only when it is constant) and every distribution and statistic of the model; None when the analysis is
    deterministic, so that its fingerprint does not change (format 12)."""

    settings = project.section("settings")
    if not settings.probabilistic:
        return None
    joints = project.section("joints")

    def written(found):
        return {k: write_distribution(d) for k, d in found}

    def family(f):
        found = {"method": f.statistics, "option": f.fisher_option,
                 "rows": [[write_distribution(o.dip_stats) if o.dip_stats else None,
                           write_distribution(o.dip_direction_stats) if o.dip_direction_stats else None, o.fisher]
                          for o in f.orientations]}
        if f.spacing_stats is not None:  # review R01-31: without it, the fingerprint of format 20
            found["spacing"] = write_distribution(f.spacing_stats)
        return found

    found = {"sampling": settings.sampling, "samples": int(settings.samples),
             "seed": int(settings.seed) if settings.constant_seed else None,
             "slope": written(project.section("slope").distributions),
             "water": written(project.section("water").distributions),
             "loads": written(project.section("loads").distributions),
             "point_loads": [write_distribution(p.distribution) if p.distribution else None
                             for p in project.section("loads").point_loads],
             "properties": {p.key: [written(p.distributions), bool(p.correlate), float(p.correlation)]
                            for p in joints.properties},
             "families": {f.key: family(f) for f in joints.families}, "basal": family(joints.basal_set())}
    strengths = {p.key: [p.strength_distribution, float(p.strength_cv)] for p in joints.properties
                 if p.random == STRENGTH}
    if strengths:  # review R02-19: without any, the fingerprint of format 26
        found["strengths"] = strengths
    crack = project.section("slope").crack_statistics
    if project.section("slope").tension_crack.exists and crack.method == FISHER:
        # review R02-25: with the dip and the dip direction apart, the fingerprint of format 28
        found["crack"] = [crack.fisher_option, None if crack.fisher is None else float(crack.fisher)]
    bench = _bench_fingerprint(project)
    if bench is not None:  # without it, the fingerprint of format 12 (spec 013)
        found["bench"] = bench
    bolts = {p.key: written(p.distributions) for p in project.section("support").bolt_properties if p.distributions}
    if bolts:  # review R01-31: without any, the fingerprint of format 20
        found["bolts"] = bolts
    pattern = project.section("support").optimized()
    if pattern is not None:  # R03-35: the samples do no search and use the spacing typed (``sample_project``)
        found["typed_spacing"] = [float(pattern.horizontal_spacing), float(pattern.vertical_spacing)]
    return found


def _bench_fingerprint(project) -> dict | None:
    """The persistence and the bench design when they act (spec 013, RF-21, decision 19): the persistence only when it
    is ticked (R01-37), so that a bench design computed with the persistence it applied unticked is no longer
    current, and the fingerprint of a ticked one is that of before."""

    from ogr_suprablock.core.bench.model import bench_on, persistence_on
    from ogr_suprablock.core.bench.section import write_design, write_persistence

    if "bench" not in project.sections or not bench_on(project):
        return None
    bench = project.section("bench")
    return {"persistence": write_persistence(bench.persistence) if persistence_on(project) else None,
            "design": write_design(bench.design) if bench.design.active else None}
