# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The loads of the slope, their defaults and their ranges (spec 008, RF-1, RF-2, RF-4, RF-7 to RF-9, RF-11,
RF-15, RF-16).

One model for the three failures: a pressure on the slope face and another on the upper face (each with its box,
the direction of its force, its value, its model active or passive and its class for a design standard), the
pseudo-static seismic load (Hoek and Bray 1981; Wyllie and Mah 2004: a force equal to the coefficient times the
weight, through the centre of gravity) in one of three ways of giving its direction, the point loads, and the ratio
of the point of application of the force of a sliding block in the toppling (spec 006, RF-12).

The direction of a force is its trend and plunge (degrees, the plunge positive downwards); in vector form, east,
north and up, as the geometry of OGR-CoreBlock 002. A pressure or a point load may instead be «normal to the face» it
acts on, towards the rock, as a bolt (review R01-25, RF-1): the orientation of a new one in the program (a new project,
a new row of the dialog, a point load of the API without direction); the classes and the defaults of the section keep
«trend and plunge», the one every file written before format 20 and every load built in code with a trend and a plunge
mean, so that the conversion of an old file gives what it gave. With «slope direction» the horizontal coefficient acts
horizontally towards where the slope faces, out of the rock, and the vertical one downwards; a negative coefficient
acts the other way (decision 3 of the spec: the convention of the help of the reference program for toppling).

:data:`FIELDS` says, once, the range of every number: the file, the API and the dialogs take it from here (RF-2),
as ``core.slope.model.FIELDS``.

Units: angles in degrees, pressures in kPa, forces in kN, lengths in m; coefficients and ratios without unit.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.probabilistic.distribution import Distribution, Pairs, pairs
from ogr_suprablock.core.slope.model import AZIMUTH, NOT_NEGATIVE, Field, Rule

#: the ways of giving the direction of the seismic load (RF-7)
SLOPE, TREND_PLUNGE, VECTOR = "slope", "trend_plunge", "vector"
DIRECTIONS: tuple[str, ...] = (SLOPE, TREND_PLUNGE, VECTOR)
#: the models of a pressure in the wedge and the planar failure (RF-4)
ACTIVE, PASSIVE = "active", "passive"
MODELS: tuple[str, ...] = (ACTIVE, PASSIVE)
#: the class of a load for a design standard (RF-15; OGR-CoreBlock 009, ``LoadAction`` and ``LoadEffect``)
PERMANENT, VARIABLE = "permanent", "variable"
ACTIONS: tuple[str, ...] = (PERMANENT, VARIABLE)
UNFAVOURABLE, FAVOURABLE, NEUTRAL = "unfavourable", "favourable", "neutral"
EFFECTS: tuple[str, ...] = (UNFAVOURABLE, FAVOURABLE, NEUTRAL)
#: how the direction of a pressure or a point load is given (review R01-25, RF-1): normal to its face, towards the rock,
#: or by its trend and plunge
NORMAL = "normal"
ORIENTATIONS: tuple[str, ...] = (NORMAL, TREND_PLUNGE)
#: the faces a load is applied to (RF-4, RF-11)
SLOPE_FACE, UPPER_FACE = "slope_face", "upper_face"
FACES: tuple[str, ...] = (SLOPE_FACE, UPPER_FACE)

#: the plunge of a force: down positive
PLUNGE = Rule(-90.0, 90.0)
#: the ratio of the point of application (RF-16)
RATIO = Rule(0.5, 1.0)
#: any finite number: a coefficient may be negative (RF-8)
ANY = Rule()
#: the ratio of the point of application of a new project (RF-1)
SLIDING_POINT = 0.75
#: the ratios of a shearing and of a flexural block above, with the block flexure toppling (spec 018, RF-4; the help
#: «Point of Force Application» of the reference program)
SHEARING_POINT, FLEXURAL_POINT = 0.75, 0.9
#: the data of the section, besides the magnitude of each point load, that take a distribution (spec 012, RF-2; spec
#: 018, RF-15; R02-13, RF-2: the pressure of each face and the seismic coefficients)
DISTRIBUTED: tuple[str, ...] = ("slope_face.pressure", "upper_face.pressure", "seismic.horizontal", "seismic.vertical",
                                "seismic.coefficient", "application.sliding", "application.shearing",
                                "application.flexural")


def direction(trend: float, plunge: float) -> np.ndarray:
    """The unit vector (east, north, up) of a force of ``trend`` and ``plunge`` (degrees, plunge down positive)."""

    t, p = math.radians(trend), math.radians(plunge)
    return np.array([math.sin(t) * math.cos(p), math.cos(t) * math.cos(p), -math.sin(p)])


@dataclass(frozen=True)
class FacePressure:
    """A pressure on a face (RF-4): whether it is applied, the trend and plunge of its force (degrees), its value
    (kPa), its model (``"active"`` or ``"passive"``), its class (RF-15) and the orientation of its force (review
    R01-25, RF-1: ``"normal"`` to the face, then the trend and plunge are not used)."""

    apply: bool = False
    trend: float = 0.0
    plunge: float = 0.0
    pressure: float = 0.0
    model: str = ACTIVE
    action: str = VARIABLE
    effect: str = NEUTRAL
    orientation: str = TREND_PLUNGE

    def unit(self) -> np.ndarray:
        return direction(self.trend, self.plunge)


@dataclass(frozen=True)
class Seismic:
    """The seismic load (RF-7 to RF-10): the way its direction is given, the horizontal and vertical coefficients of
    «slope direction», the coefficient and the trend and plunge or the vector (east, north, up) of the other two."""

    direction: str = SLOPE
    horizontal: float = 0.0
    vertical: float = 0.0
    coefficient: float = 0.0
    trend: float = 0.0
    plunge: float = 0.0
    vector: tuple[float, float, float] = (0.0, 0.0, 0.0)

    def acceleration(self, facing) -> np.ndarray:
        """The seismic force per unit weight, a vector (east, north, up) without unit: F = W · this. ``facing``: the
        horizontal unit vector towards where the slope faces (spec 002). A null vector is no seismic load (RF-9)."""

        if self.direction == SLOPE:
            return self.horizontal * np.asarray(facing, dtype=float) + self.vertical * np.array([0.0, 0.0, -1.0])
        if self.direction == TREND_PLUNGE:
            return self.coefficient * direction(self.trend, self.plunge)
        vector = np.asarray(self.vector, dtype=float)
        size = float(np.linalg.norm(vector))
        return self.coefficient * vector / size if size > 0.0 else np.zeros(3)

    def is_null(self) -> bool:
        if self.direction == SLOPE:
            return self.horizontal == 0.0 and self.vertical == 0.0
        return self.coefficient == 0.0 or (self.direction == VECTOR and not any(self.vector))


@dataclass(frozen=True)
class PointLoad:
    """A point load (RF-11): the trend and plunge of its force (degrees), its magnitude (kN), the face it is applied
    to, its height below the crest on the slope face and its horizontal distance from the crest on the upper face
    (m, the toppling only: RF-12, RF-13), its class (RF-15), the distribution of its magnitude (spec 012, RF-2) and
    the orientation of its force (review R01-25, RF-1: ``"normal"`` to its face, then the trend and plunge are not
    used)."""

    trend: float = 0.0
    plunge: float = 0.0
    magnitude: float = 0.0
    face: str = SLOPE_FACE
    height_below_crest: float = 0.0
    distance_from_crest: float = 0.0
    action: str = VARIABLE
    effect: str = NEUTRAL
    distribution: Distribution | None = None
    orientation: str = TREND_PLUNGE

    def unit(self) -> np.ndarray:
        return direction(self.trend, self.plunge)


@dataclass(frozen=True)
class Application:
    """The point of application of the force of a sliding block on the one below, as a ratio of the height of their
    joint (RF-16; spec 006, RF-12); with the block flexure toppling, those of a shearing and of a flexural block
    (spec 018, RF-4)."""

    sliding: float = SLIDING_POINT
    shearing: float = SHEARING_POINT
    flexural: float = FLEXURAL_POINT


@dataclass(frozen=True)
class Loads:
    """Every load of the slope (RF-1); ``distributions``: those of the data of :data:`DISTRIBUTED` (spec 012)."""

    slope_face: FacePressure = field(default_factory=FacePressure)
    upper_face: FacePressure = field(default_factory=FacePressure)
    seismic: Seismic = field(default_factory=Seismic)
    point_loads: tuple[PointLoad, ...] = ()
    application: Application = field(default_factory=Application)
    distributions: Pairs = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "distributions", pairs(self.distributions))  # sorted, without «none»

    def pressures(self) -> tuple[tuple[str, FacePressure], ...]:
        """The pressures applied, with their face."""

        return tuple((face, p) for face, p in ((SLOPE_FACE, self.slope_face), (UPPER_FACE, self.upper_face))
                     if p.apply)

    def has_forces(self) -> bool:
        """Whether any load acts (the ratio of the point of application is no load)."""

        return bool(self.pressures()) or bool(self.point_loads) or not self.seismic.is_null()


def _number(name: str, rule: Rule, quantity: str) -> Field:
    return Field(name, "number", rule, quantity)


#: the class of a load (RF-15)
_CLASS = (Field("action", "choice"), Field("effect", "choice"))
#: group → its fields, in the order of the file and of the dialogs; a choice takes its values from ``CHOICES``
FIELDS: dict[str, tuple[Field, ...]] = {
    "pressure": (Field("apply", "bool"), Field("orientation", "choice"), _number("trend", AZIMUTH, "angle"),
                 _number("plunge", PLUNGE, "angle"), _number("pressure", NOT_NEGATIVE, "stress"),
                 Field("model", "choice")) + _CLASS,
    "seismic": (Field("direction", "choice"), _number("horizontal", ANY, ""), _number("vertical", ANY, ""),
                _number("coefficient", ANY, ""), _number("trend", AZIMUTH, "angle"),
                _number("plunge", PLUNGE, "angle"), Field("vector", "vector")),
    "point_load": (_number("trend", AZIMUTH, "angle"), _number("plunge", PLUNGE, "angle"),
                   _number("magnitude", NOT_NEGATIVE, "force"), Field("face", "choice"),
                   _number("height_below_crest", NOT_NEGATIVE, "length"),
                   _number("distance_from_crest", NOT_NEGATIVE, "length")) + _CLASS
    + (Field("orientation", "choice"),),  # review R01-25: last, as the column of the dialog
    "application": (_number("sliding", RATIO, ""), _number("shearing", RATIO, ""), _number("flexural", RATIO, "")),
}
#: the values of each choice
CHOICES: dict[str, tuple[str, ...]] = {"model": MODELS, "action": ACTIONS, "effect": EFFECTS, "direction": DIRECTIONS,
                                       "face": FACES, "orientation": ORIENTATIONS}


def field_of(group: str, name: str) -> Field:
    return next(f for f in FIELDS[group] if f.name == name)


def check_number(value: float, rule: Rule, path: str) -> None:
    if not math.isfinite(value):
        raise FieldError("field.not_finite", path, found=f"{value}")
    problem = rule.problem(value, path)
    if problem is not None:
        raise problem


def _check_group(values, group: str, path: str) -> None:
    for f in FIELDS[group]:
        where = f"{path}.{f.name}"
        value = getattr(values, f.name)
        if f.kind == "choice":
            if value not in CHOICES[f.name]:
                raise FieldError("field.choice", where, found=value, allowed=", ".join(CHOICES[f.name]))
        elif f.kind == "number":
            check_number(value, f.rule, where)
        elif f.kind == "vector":
            for i, component in enumerate(value):
                check_number(component, ANY, f"{where}[{i}]")


def check_loads(loads: Loads, path: str = "model.loads") -> None:
    """RF-2: every number finite and in its range (the hidden ones too: a datum kept while its box is unticked or
    another way is chosen comes back with it), every choice one of its list. The first problem is raised, named by
    its path."""

    _check_group(loads.slope_face, "pressure", f"{path}.pressure.slope_face")
    _check_group(loads.upper_face, "pressure", f"{path}.pressure.upper_face")
    _check_group(loads.seismic, "seismic", f"{path}.seismic")
    for i, load in enumerate(loads.point_loads):
        _check_group(load, "point_load", f"{path}.point_loads[{i}]")
    _check_group(loads.application, "application", f"{path}.application")
