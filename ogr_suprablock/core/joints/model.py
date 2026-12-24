# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The joint sets, their orientations and the joint properties, their defaults and their checks (spec
003, RF-1 to RF-3, RF-5, RF-5b, RF-8, RF-9; plan, «Una sección `joints`», «Datos propios»).

Each property and each set has a **key** (``p1``, ``f1``…) that the orientations and the base of
toppling point to; the name is only a text. A property keeps the parameters of the three strength
models of OGR-CoreBlock 005, so that changing the model and going back keeps what was written (RF-9);
their ranges are those of ``MODELS`` and ``WAVINESS`` of OGR-CoreBlock, never copied here.

The values are immutable: a change is a new value. The defaults are those of the default project of
spec 001, with the names of decision 9 of spec 003 («Joint set 1», «Joint property 1» in English; the
window gives them in its language).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field, replace
from typing import Mapping

from ogr_coreblock.colours import BLOCK_PALETTE
from ogr_coreblock.strength import MODELS, WAVINESS, StrengthModel

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.probabilistic.distribution import Distribution, Pairs, pairs
from ogr_suprablock.core.slope.model import (
    ANGLE,
    AZIMUTH,
    DIP_DIP_DIRECTION,
    FISHER,
    FISHER_K,
    FISHER_STD,
    NOT_NEGATIVE,
    POSITIVE,
    Rule,
)

#: The colours a new set or property takes, in order, the first not in use: the palette of Okabe and Ito
#: (2008, «Color Universal Design»), told apart by readers with colour blindness, that of the blocks of
#: OGR-CoreBlock 015, from its module without Qt (``ogr_coreblock.colours``, v0.1.11).
PALETTE: tuple[str, ...] = BLOCK_PALETTE

#: the key of each strength model of OGR-CoreBlock 005, in the order of ``MODELS``
MODEL_KEYS: dict[str, StrengthModel] = {info.key: model for model, info in MODELS.items()}

#: the defaults of a set (spec 003, RF-2) and of a new orientation (RF-3: 40/180, capture 051)
PLANAR_LATERAL_LIMITS = 20.0
TOPPLING_SPACING = 2.4
TOPPLING_LATERAL_LIMITS = 30.0
NEW_ORIENTATION = (40.0, 180.0)
#: the orientations of the default set (spec 001, default project)
DEFAULT_ORIENTATIONS = ((45.0, 125.0), (70.0, 225.0), (30.0, 185.0), (60.0, 5.0))
#: the key and the colour of the basal joint set (spec 004, RF-18): it is never one of the sets of
#: spec 003, and its name is the window's («Basal joint set»)
BASAL_KEY = "basal"
BASAL_COLOUR = "#999999"

#: the lateral limits, in degrees (spec 003, RF-2)
LATERAL_LIMITS = Rule(0.0, 90.0)
#: how the orientations of a set vary in a probabilistic analysis (spec 012, RF-3; decision 5): their dip and dip
#: direction sampled apart, or Fisher (1953) about each one; the Fisher dispersion as a deviation in degrees or a K
#: (the keys are those of the tension crack, review R02-25: ``core.slope.model``)
ORIENTATION_STATISTICS = (DIP_DIP_DIRECTION, FISHER)
FISHER_OPTIONS = (FISHER_STD, FISHER_K)
#: the correlation of cohesion and friction by default (spec 012, RF-4; OGR-CoreBlock 010, ``DEFAULT_CORRELATION``)
DEFAULT_CORRELATION = -0.5
#: the data of a property that take a distribution: the parameters of the three models and the waviness (spec 012,
#: RF-2); a key two models share (the cohesion of Mohr-Coulomb and of the power curve) shares its distribution, as in the
#: common editor of OGR-CoreBlock 016: only the parameters of the model in use are sampled
WAVINESS_KEY = "waviness"
PROPERTY_DISTRIBUTED: tuple[str, ...] = tuple(dict.fromkeys(
    p.key for info in MODELS.values() for p in info.parameters)) + (WAVINESS_KEY,)
CORRELATION = Rule(-1.0, 1.0)
#: what of a property is random (review R02-19, RF-1): the parameters of its model, each with its distribution, or its
#: shear strength, one factor per sample with its coefficient of variation
PARAMETERS, STRENGTH = "parameters", "strength"
RANDOM_OPTIONS = (PARAMETERS, STRENGTH)
#: the distributions of the shear strength: those defined only for positive values (keys of OGR-CoreBlock 010)
STRENGTH_DISTRIBUTIONS = ("lognormal", "gamma")
#: its coefficient of variation: the default of the reference program, between the typical 0.15 and 0.35 of Miller,
#: Girard and McHugh (2000)
DEFAULT_STRENGTH_CV = 0.25
STRENGTH_CV = Rule(0.0, 1.0, include_low=False)
_COLOUR = re.compile(r"^#[0-9a-fA-F]{6}$")


def default_parameters() -> dict[str, tuple[float, ...]]:
    """The parameters of the three models with the defaults of OGR-CoreBlock 005 (RF-9)."""

    return {info.key: tuple(p.default for p in info.parameters) for info in MODELS.values()}


@dataclass(frozen=True)
class JointProperty:
    """A joint property: ``key``, ``name``, ``colour`` (``#rrggbb``), its ``model`` (a key of
    :data:`MODEL_KEYS`), the ``parameters`` of each model in the order of ``MODELS[model].parameters``
    and the ``waviness`` angle (degrees); whether the groundwater reaches its joints (``apply_water``) and their
    pressure with the method «custom pressure» (``water_pressure``, kPa; spec 007, RF-4); and in a probabilistic
    analysis (spec 012, RF-2, RF-4) the ``distributions`` of its parameters and waviness by their key, and whether its
    cohesion and friction of Mohr-Coulomb are correlated, with which coefficient; or, with ``random`` «strength»
    (review R02-19), the ``strength_distribution`` and the coefficient of variation ``strength_cv`` of its shear
    strength, instead of those of its parameters. ``strength_multiplier``: the factor of its shear strength in the
    model of a sample (1 in a project; it is never saved)."""

    key: str
    name: str
    colour: str
    model: str = "mohr_coulomb"
    parameters: Mapping[str, tuple[float, ...]] = field(default_factory=default_parameters)
    waviness: float = 0.0
    apply_water: bool = True
    water_pressure: float = 0.0
    distributions: Pairs = ()
    correlate: bool = False
    correlation: float = DEFAULT_CORRELATION
    random: str = PARAMETERS
    strength_distribution: str = STRENGTH_DISTRIBUTIONS[0]
    strength_cv: float = DEFAULT_STRENGTH_CV
    strength_multiplier: float = 1.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "distributions", pairs(self.distributions))  # sorted, without «none»

    def values(self) -> tuple[float, ...]:
        """The parameters of its model."""

        return tuple(self.parameters[self.model])


@dataclass(frozen=True)
class Orientation:
    """One orientation of a set: dip and dip direction of its plane (degrees) and the key of its joint
    property; in a probabilistic analysis (spec 012, RF-3) the distributions of its dip and dip direction, or its
    Fisher dispersion (a deviation in degrees or a K, as its set says; None or 0: fixed)."""

    dip: float = NEW_ORIENTATION[0]
    dip_direction: float = NEW_ORIENTATION[1]
    property: str = ""
    dip_stats: Distribution | None = None
    dip_direction_stats: Distribution | None = None
    fisher: float | None = None

    def has_statistics(self) -> bool:
        return self.dip_stats is not None or self.dip_direction_stats is not None or self.fisher is not None


@dataclass(frozen=True)
class Family:
    """A joint set: ``key``, ``name``, ``colour``, whether it is ``included`` in the analysis, its
    lateral limits of planar sliding (degrees), its spacing (m), lateral limits (degrees) and base
    property for toppling, its ``orientations``, and how they vary in a probabilistic analysis (spec 012, RF-3); and
    the distribution of its spacing (review R01-31, RF-1: one value per sample for all its joints; None: fixed)."""

    key: str
    name: str
    colour: str
    included: bool = True
    planar_lateral_limits: float = PLANAR_LATERAL_LIMITS
    toppling_spacing: float = TOPPLING_SPACING
    toppling_lateral_limits: float = TOPPLING_LATERAL_LIMITS
    base_property: str = ""
    orientations: tuple[Orientation, ...] = ()
    statistics: str = DIP_DIP_DIRECTION
    fisher_option: str = FISHER_STD
    spacing_stats: Distribution | None = None


def default_basal(properties) -> Family:
    """The basal joint set of a project that has not given one (spec 004, RF-18): one orientation 40/180
    with the first property (the tutorial projects of the program of reference keep it so)."""

    first = properties[0].key if properties else ""
    return Family(BASAL_KEY, "Basal joint set", BASAL_COLOUR, base_property=first,
                  orientations=(Orientation(*NEW_ORIENTATION, first),))


@dataclass(frozen=True)
class Joints:
    """The joint properties and the joint sets of the project, in their order, and the basal joint set
    of the wedge with a basal joint (spec 004, RF-18; None: the default one, :meth:`basal_set`)."""

    properties: tuple[JointProperty, ...]
    families: tuple[Family, ...]
    basal: Family | None = None

    def basal_set(self) -> Family:
        """The basal joint set: never numbered with the others nor in their combinations."""

        return self.basal if self.basal is not None else default_basal(self.properties)

    def property(self, key: str) -> JointProperty | None:
        return next((p for p in self.properties if p.key == key), None)

    def family(self, key: str) -> Family | None:
        if key == BASAL_KEY:
            return self.basal_set()
        return next((f for f in self.families if f.key == key), None)

    def numbered(self) -> list[tuple[int, int, int]]:
        """(number, set index, row) of every orientation: numbered from 1 in the order of the sets and
        their rows, the excluded sets too, so that excluding one does not renumber the others (RF-7)."""

        out, number = [], 0
        for index, family in enumerate(self.families):
            for row in range(len(family.orientations)):
                number += 1
                out.append((number, index, row))
        return out

    def first_number(self, index: int) -> int:
        """The number of the first orientation of the set ``index`` (RF-7)."""

        return 1 + sum(len(f.orientations) for f in self.families[:index])

    def users(self, key: str) -> tuple[tuple[int, ...], tuple[str, ...]]:
        """Who uses the property ``key``: the numbers of the orientations (and «Bn», the orientations of the
        basal joint set of spec 004) and the keys of the sets whose base of toppling it is, included or not
        (RF-11: a property is never taken from under a set)."""

        numbers = tuple(number for number, index, row in self.numbered()
                        if self.families[index].orientations[row].property == key)
        bases = tuple(f.key for f in self.families if f.base_property == key)
        # the orientations of the basal joint set, «B1», «B2»… (spec 004, RF-18): never numbered with the others
        numbers += tuple(f"B{row}" for row, o in enumerate(self.basal_set().orientations, start=1) if o.property == key)
        return numbers, bases

    def used_properties(self) -> set[str]:
        """The keys of the properties a result can use: those of the orientations and of the base of the
        included sets (RF-21, the fingerprint)."""

        used = {o.property for o in self.basal_set().orientations}  # spec 004, RF-18
        for family in self.families:
            if family.included:
                used.add(family.base_property)
                used.update(o.property for o in family.orientations)
        return used


def _free(template: str, taken: set[str], start: int = 1) -> str:
    number = start
    while template.format(n=number) in taken:
        number += 1
    return template.format(n=number)


def free_key(prefix: str, taken) -> str:
    """The first key ``prefix`` + n not in ``taken``."""

    return _free(prefix + "{n}", set(taken))


def free_colour(taken) -> str:
    """The first colour of :data:`PALETTE` not in ``taken``; round again when all are."""

    used = {c.lower() for c in taken}
    return next((c for c in PALETTE if c not in used), PALETTE[len(used) % len(PALETTE)])


def default_joints(joint_set: str = "Joint set 1", joint_property: str = "Joint property 1") -> Joints:
    """The joints of the default project (spec 001): one property with the defaults of OGR-CoreBlock
    005 and one set with the orientations 45/125, 70/225, 30/185 and 60/5. ``joint_set`` and
    ``joint_property``: their names, in the language of who makes the project (decision 9). The conversion of a file
    without joints takes them; a new project, :func:`new_project_joints`."""

    prop = JointProperty("p1", joint_property, PALETTE[0])
    family = Family("f1", joint_set, PALETTE[0], base_property="p1",
                    orientations=tuple(Orientation(d, a, "p1") for d, a in DEFAULT_ORIENTATIONS))
    return Joints((prop,), (family,), default_basal((prop,)))


def new_project_joints(joint_set: str = "Joint set 1", joint_property: str = "Joint property 1",
                       joint_property_2: str = "Joint property 2") -> Joints:
    """The joints of a new project (review R01-25, RF-7): those of :func:`default_joints` and a second property with the
    defaults of OGR-CoreBlock 005, as the program of reference brings them (the joint and the base of the toppling);
    the set uses the first, as base of the toppling too, as the reference does, so the second changes no result until
    it is chosen. ``joint_property_2``: its name, in the language of who makes the project."""

    joints = default_joints(joint_set, joint_property)
    return replace(joints, properties=joints.properties + (JointProperty("p2", joint_property_2, PALETTE[1]),))


def new_family(joints: Joints, name_template: str) -> Family:
    """A new set (RF-3): the first free key, the name ``name_template`` (with ``{n}``) from the number
    the set will have, the next one no other set has (as the common editor names a new property), the
    first colour no other set uses, one orientation 40/180 with the first property and the default
    settings."""

    first = joints.properties[0].key if joints.properties else ""
    names = {f.name for f in joints.families}
    return Family(free_key("f", (f.key for f in joints.families)),
                  _free(name_template, names, len(joints.families) + 1),
                  free_colour(f.colour for f in joints.families), base_property=first,
                  orientations=(Orientation(*NEW_ORIENTATION, first),))


# ------------------------------------------------------------ checks (RF-2, RF-5, RF-5b, RF-21)


def _rule(info) -> Rule:
    return Rule(info.minimum, info.maximum, info.include_minimum, info.include_maximum)


def _number(value: float, rule: Rule, path: str) -> None:
    if not math.isfinite(value):
        raise FieldError("field.not_finite", path, found=f"{value}")
    problem = rule.problem(value, path)
    if problem is not None:
        raise problem


def _keys(items, path: str) -> None:
    seen = set()
    for index, item in enumerate(items):
        where = f"{path}[{index}].key"
        if not item.key:
            raise FieldError("joints.empty_key", where)
        if item.key in seen:
            raise FieldError("joints.repeated_key", where, key=item.key)
        seen.add(item.key)


def _colour(colour: str, path: str) -> None:
    if not _COLOUR.match(colour):
        raise FieldError("field.colour", path, found=colour)


def check_property(prop: JointProperty, path: str) -> None:
    """The parameters of the three models and the waviness in the ranges of OGR-CoreBlock 005."""

    _colour(prop.colour, f"{path}.colour")
    if prop.model not in MODEL_KEYS:
        raise FieldError("field.choice", f"{path}.model", found=prop.model, allowed=", ".join(MODEL_KEYS))
    for key, model in MODEL_KEYS.items():
        infos = MODELS[model].parameters
        values = prop.parameters.get(key, ())
        if len(values) != len(infos):
            raise FieldError("field.count", f"{path}.parameters.{key}", count=len(infos), found=len(values))
        for slot, (value, info) in enumerate(zip(values, infos)):
            _number(value, _rule(info), f"{path}.parameters.{key}[{slot}]")
    _number(prop.waviness, _rule(WAVINESS), f"{path}.waviness")
    _number(prop.water_pressure, NOT_NEGATIVE, f"{path}.water.pressure")  # spec 007, RF-4
    _number(prop.correlation, CORRELATION, f"{path}.statistics.correlation")  # spec 012, RF-4
    for value, allowed, where in ((prop.random, RANDOM_OPTIONS, "random"),  # review R02-19, RF-1
                                  (prop.strength_distribution, STRENGTH_DISTRIBUTIONS, "strength.distribution")):
        if value not in allowed:
            raise FieldError("field.choice", f"{path}.statistics.{where}", found=value, allowed=", ".join(allowed))
    _number(prop.strength_cv, STRENGTH_CV, f"{path}.statistics.strength.cv")


def check_joints(joints: Joints, path: str = "model.joints") -> None:
    """RF-2, RF-5, RF-5b: every number in its range, the keys unique, every property pointed to there,
    a set in the analysis at least, and none in it without orientations. The first problem is raised,
    named by its path."""

    if not joints.properties:
        raise FieldError("joints.no_property", f"{path}.properties")
    if not joints.families:
        raise FieldError("joints.no_set", f"{path}.families")
    _keys(joints.properties, f"{path}.properties")
    _keys(joints.families, f"{path}.families")
    for index, prop in enumerate(joints.properties):
        check_property(prop, f"{path}.properties[{index}]")
    known = {p.key for p in joints.properties}
    for index, family in enumerate(joints.families):
        where = f"{path}.families[{index}]"
        _check_statistics(family, where)
        _colour(family.colour, f"{where}.colour")
        _number(family.planar_lateral_limits, LATERAL_LIMITS, f"{where}.planar.lateral_limits")
        _number(family.toppling_spacing, POSITIVE, f"{where}.toppling.spacing")
        _number(family.toppling_lateral_limits, LATERAL_LIMITS, f"{where}.toppling.lateral_limits")
        if family.base_property not in known:
            raise FieldError("joints.unknown_property", f"{where}.toppling.base_property", key=family.base_property)
        for row, orientation in enumerate(family.orientations):
            at = f"{where}.orientations[{row}]"
            _number(orientation.dip, ANGLE, f"{at}.dip")
            _number(orientation.dip_direction, AZIMUTH, f"{at}.dip_direction")
            if orientation.property not in known:
                raise FieldError("joints.unknown_property", f"{at}.property", key=orientation.property)
    basal = joints.basal_set()
    _check_statistics(basal, f"{path}.basal")
    _colour(basal.colour, f"{path}.basal.colour")
    if not basal.orientations:
        raise FieldError("joints.empty_basal", f"{path}.basal.orientations")
    for row, orientation in enumerate(basal.orientations):
        at = f"{path}.basal.orientations[{row}]"
        _number(orientation.dip, ANGLE, f"{at}.dip")
        _number(orientation.dip_direction, AZIMUTH, f"{at}.dip_direction")
        if orientation.property not in known:
            raise FieldError("joints.unknown_property", f"{at}.property", key=orientation.property)
    if not any(f.included for f in joints.families):
        raise FieldError("joints.none_included", f"{path}.families")
    for index, family in enumerate(joints.families):
        if family.included and not family.orientations:
            raise FieldError("joints.empty_set", f"{path}.families[{index}].orientations", name=family.name)


def _check_statistics(family: Family, where: str) -> None:
    """Spec 012, RF-3: a known method and Fisher option, and each Fisher dispersion a finite number ≥ 0."""

    if family.statistics not in ORIENTATION_STATISTICS:
        raise FieldError("field.choice", f"{where}.statistics.method", found=family.statistics,
                         allowed=", ".join(ORIENTATION_STATISTICS))
    if family.fisher_option not in FISHER_OPTIONS:
        raise FieldError("field.choice", f"{where}.statistics.fisher_option", found=family.fisher_option,
                         allowed=", ".join(FISHER_OPTIONS))
    for row, orientation in enumerate(family.orientations):
        if orientation.fisher is not None:
            _number(orientation.fisher, NOT_NEGATIVE, f"{where}.orientations[{row}].statistics.fisher")


def with_family(joints: Joints, index: int, **values) -> Joints:
    """``joints`` with some values of the set ``index`` changed (no check)."""

    families = list(joints.families)
    families[index] = replace(families[index], **values)
    return replace(joints, families=tuple(families))
