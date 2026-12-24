# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The data of the slope, their defaults and their ranges (spec 002, RF-1, RF-2, RF-4, RF-9 to RF-11,
RF-16).

Six groups, each an immutable value: the origin, the slope face, the upper face, the overall base of
toppling, the tension crack and the material. A box that makes a datum automatic or absent keeps the
datum beside it (``use_default_length`` and ``length``…): ticking it back brings the datum back
(plan, «Las casillas guardan su dato al lado»). The defaults are those of the default project of
spec 001; the minimum area of the crack, 0.01 m², is the value the example files of the reference
program keep (spec 002, decision 5).

:data:`FIELDS` says, once, the range of every number: the reading of the file, the API and the
dialogs take it from here, so the three say the same (RF-16).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.probabilistic.distribution import Pairs, pairs

# ------------------------------------------------------------ the groups (RF-1, RF-2, RF-4, RF-9 to RF-11)


#: the slope length of the planar failure and the toppling with an automatic length, in units of length of the project
#: (review R01-25, RF-2; review R02-04, RF-1): the 25 the program of reference takes then (its results give «Slope
#: Length» 25 whatever the length written, 25 ft in its imperial models). This layer does not convert units: the slope
#: keeps it in metres (:attr:`Slope.automatic_length`), which the API sets from the unit system of the project. The
#: wedge takes none: it is not limited.
AUTOMATIC_LENGTH = 25.0


@dataclass(frozen=True)
class SlopeFace:
    """Dip and dip direction of its plane (degrees), height (m), whether it overhangs (RF-7) and its
    length along the crest (m), given or automatic."""

    dip: float = 65.0
    dip_direction: float = 185.0
    height: float = 15.0
    overhanging: bool = False
    use_default_length: bool = False
    length: float = 25.0


def analysis_length(slope: "Slope") -> float:
    """The slope length (m) the planar failure and the toppling are computed with: the one given, or
    :attr:`Slope.automatic_length` with an automatic length (review R01-25, RF-2; review R02-04, RF-1: 25 units of
    length of the project)."""

    return slope.automatic_length if slope.face.use_default_length else slope.face.length


@dataclass(frozen=True)
class UpperFace:
    """Dip and dip direction (degrees) and bench width (m), given or automatic."""

    dip: float = 0.0
    dip_direction: float = 185.0
    use_default_bench_width: bool = False
    bench_width: float = 7.5


@dataclass(frozen=True)
class Base:
    """The overall base inclination of toppling (degrees, RF-9; spec 006 uses it)."""

    inclination: float = 36.0


@dataclass(frozen=True)
class TensionCrack:
    """Whether there is one, its dip and dip direction (degrees), its distance from the crest (m;
    each failure measures it its own way, specs 004 and 005) and the minimum area under which a block
    ignores it (m²)."""

    exists: bool = False
    dip: float = 70.0
    dip_direction: float = 165.0
    distance: float = 0.0
    use_minimum_area: bool = False
    minimum_area: float = 0.01


@dataclass(frozen=True)
class Material:
    """The unit weight of the rock (kN/m³, RF-11) and, for the block flexure toppling (spec 018, RF-3), the strength of
    the intact rock with Mohr-Coulomb: friction angle (degrees), cohesion and tensile strength (kPa). The defaults are
    those of the dialog «Material Strength» of the reference program and of its example files."""

    unit_weight: float = 26.0
    rock_friction_angle: float = 38.0
    rock_cohesion: float = 0.0
    rock_tensile_strength: float = 0.0


#: how an orientation varies in a probabilistic analysis: that of the joints of a set (spec 012, RF-3) and that of the
#: tension crack (review R02-25, RF-1)
DIP_DIP_DIRECTION, FISHER = "dip_dip_direction", "fisher"
FISHER_STD, FISHER_K = "std", "k"


@dataclass(frozen=True)
class CrackStatistics:
    """R02-25, RF-1: the dip and the dip direction of the crack each with its distribution, or its plane drawn from a
    Fisher distribution (Fisher 1953) of a standard deviation (degrees) or a K, ``fisher``; None or 0, a fixed plane."""

    method: str = DIP_DIP_DIRECTION
    fisher_option: str = FISHER_STD
    fisher: float | None = None


@dataclass(frozen=True)
class Slope:
    """The whole slope. ``origin``: the mid-point of the crest (m, RF-1). ``distributions``: the distribution of each
    datum of :data:`DISTRIBUTED` that has one, by its key (spec 012, RF-2), sorted pairs. ``automatic_length``: the
    slope length with an automatic length (m): :data:`AUTOMATIC_LENGTH` units of length of the project, which the API
    sets from its unit system (review R02-04, RF-1; 25 m in a metric project); it is not given.
    ``crack_statistics``: how the orientation of the crack varies (review R02-25, RF-1)."""

    origin: tuple[float, float, float] = (0.0, 0.0, 0.0)
    face: SlopeFace = field(default_factory=SlopeFace)
    upper_face: UpperFace = field(default_factory=UpperFace)
    base: Base = field(default_factory=Base)
    tension_crack: TensionCrack = field(default_factory=TensionCrack)
    material: Material = field(default_factory=Material)
    distributions: Pairs = ()
    automatic_length: float = AUTOMATIC_LENGTH
    crack_statistics: CrackStatistics = field(default_factory=CrackStatistics)

    def __post_init__(self) -> None:
        object.__setattr__(self, "distributions", pairs(self.distributions))  # sorted, without «none»


#: the groups in the order of the file and of the dialog
GROUPS: tuple[str, ...] = ("face", "upper_face", "base", "tension_crack", "material")
#: the data that take a distribution in a probabilistic analysis, as ``group.name`` (spec 012, RF-2, decision 7: the
#: help of the reference program and its tutorial 5 give one to the dip of the face too)
DISTRIBUTED: tuple[str, ...] = ("face.dip", "face.dip_direction", "face.height", "face.length", "upper_face.dip",
                                "upper_face.dip_direction", "upper_face.bench_width", "base.inclination",
                                "tension_crack.dip", "tension_crack.dip_direction", "tension_crack.distance",
                                "material.unit_weight", "material.rock_friction_angle", "material.rock_cohesion",
                                "material.rock_tensile_strength")
#: group → the class of its value
GROUP_TYPES = {"face": SlopeFace, "upper_face": UpperFace, "base": Base, "tension_crack": TensionCrack,
               "material": Material}

# ------------------------------------------------------------ the ranges (RF-16)


@dataclass(frozen=True)
class Rule:
    """A range: ``low`` and ``high`` with whether each end is included (an open end is never
    reached: the inclination of the base is neither 0° nor 90°)."""

    low: float = -math.inf
    high: float = math.inf
    include_low: bool = True
    include_high: bool = True

    def problem(self, value: float, path: str) -> FieldError | None:
        found = f"{value:g}"
        low_bad = value < self.low or (value == self.low and not self.include_low)
        high_bad = value > self.high or (value == self.high and not self.include_high)
        if not (low_bad or high_bad):
            return None
        if math.isinf(self.high):
            code = "field.not_negative" if self.include_low else "field.positive"
            return FieldError(code, path, found=found)
        if self.include_low and self.include_high:
            code = "field.between"
        elif self.include_low:
            code = "field.from_below"  # an angle in [0°, 90°) of a joint property (spec 003)
        else:
            code = "field.between_open"
        return FieldError(code, path, low=f"{self.low:g}", high=f"{self.high:g}", found=found)


ANGLE = Rule(0.0, 90.0)
#: a friction angle: from 0° up to 90° (spec 018: that of a joint property of OGR-CoreBlock 005)
FRICTION = Rule(0.0, 90.0, include_high=False)
AZIMUTH = Rule(0.0, 360.0)
OPEN_ANGLE = Rule(0.0, 90.0, include_low=False, include_high=False)
POSITIVE = Rule(0.0, include_low=False)
NOT_NEGATIVE = Rule(0.0)


@dataclass(frozen=True)
class Field:
    """A field of a group: its name, ``"number"`` or ``"bool"``, its range and its quantity (the name
    of a quantity of OGR-CoreBlock 012, which the API and the window convert; this layer does not
    import the units)."""

    name: str
    kind: str = "number"
    rule: Rule | None = None
    quantity: str = ""


def _number(name: str, rule: Rule, quantity: str) -> Field:
    return Field(name, "number", rule, quantity)


def _box(name: str) -> Field:
    return Field(name, "bool")


#: group → its fields, in the order of the file and of the dialog
FIELDS: dict[str, tuple[Field, ...]] = {
    "face": (_number("dip", ANGLE, "angle"), _number("dip_direction", AZIMUTH, "angle"),
             _number("height", POSITIVE, "length"), _box("overhanging"), _box("use_default_length"),
             _number("length", POSITIVE, "length")),
    "upper_face": (_number("dip", ANGLE, "angle"), _number("dip_direction", AZIMUTH, "angle"),
                   _box("use_default_bench_width"), _number("bench_width", POSITIVE, "length")),
    "base": (_number("inclination", OPEN_ANGLE, "angle"),),
    "tension_crack": (_box("exists"), _number("dip", ANGLE, "angle"), _number("dip_direction", AZIMUTH, "angle"),
                      _number("distance", NOT_NEGATIVE, "length"), _box("use_minimum_area"),
                      _number("minimum_area", POSITIVE, "area")),
    "material": (_number("unit_weight", POSITIVE, "unit_weight"),
                 # spec 018, RF-3: the intact rock
                 _number("rock_friction_angle", FRICTION, "angle"), _number("rock_cohesion", NOT_NEGATIVE, "stress"),
                 _number("rock_tensile_strength", NOT_NEGATIVE, "stress")),
}


def field_of(group: str, name: str) -> Field:
    return next(f for f in FIELDS[group] if f.name == name)


def turned_upper_face(dip: float, dip_direction: float) -> tuple[float, float] | None:
    """The upper face written with a negative dip, as this program writes it (review R01-29, RF-1): the same plane with
    the dip positive and the dip direction turned 180° (a plane of dip −δ towards α is that of dip δ towards α + 180°).
    None when there is nothing to turn: a dip from 0°, below −90° (no plane), or a dip direction out of 0–360°."""

    if not -90.0 <= dip < 0.0 or not math.isfinite(dip_direction):
        return None
    if AZIMUTH.problem(dip_direction, "") is not None:
        return None
    return -dip, (dip_direction + 180.0) % 360.0


def check_slope(slope: Slope, path: str = "model.slope") -> None:
    """RF-16: every number in its range, the hidden ones too (a datum kept beside an unticked box
    comes back when it is ticked). The first problem is raised, named by its path. A negative dip of the upper face
    says how it is written (review R01-29, RF-1b)."""

    for i, value in enumerate(slope.origin):
        if not math.isfinite(value):
            raise FieldError("field.not_finite", f"{path}.origin[{i}]", found=f"{value}")
    for group, fields in FIELDS.items():
        values = getattr(slope, group)
        for f in fields:
            if f.rule is None:
                continue
            value: Any = getattr(values, f.name)
            if not math.isfinite(value):
                raise FieldError("field.not_finite", f"{path}.{group}.{f.name}", found=f"{value}")
            if group == "upper_face" and f.name == "dip":
                turned = turned_upper_face(value, values.dip_direction)
                if turned is not None:
                    raise FieldError("field.upper_dip_negative", f"{path}.{group}.{f.name}", found=f"{value:g}",
                                     dip=f"{turned[0]:g}", direction=f"{turned[1]:g}")
            problem = f.rule.problem(value, f"{path}.{group}.{f.name}")
            if problem is not None:
                raise problem
    found = slope.crack_statistics  # review R02-25, RF-1c
    for name, allowed in (("method", (DIP_DIP_DIRECTION, FISHER)), ("fisher_option", (FISHER_STD, FISHER_K))):
        if getattr(found, name) not in allowed:
            raise FieldError("field.choice", f"{path}.crack_statistics.{name}", found=getattr(found, name),
                             allowed=", ".join(allowed))
    if found.fisher is not None:
        if not math.isfinite(found.fisher):
            raise FieldError("field.not_finite", f"{path}.crack_statistics.fisher", found=f"{found.fisher}")
        problem = NOT_NEGATIVE.problem(found.fisher, f"{path}.crack_statistics.fisher")
        if problem is not None:
            raise problem
    # review R02-04, RF-1: the automatic length, which a file of format 22 keeps
    if not math.isfinite(slope.automatic_length):
        raise FieldError("field.not_finite", f"{path}.automatic_length", found=f"{slope.automatic_length}")
    problem = POSITIVE.problem(slope.automatic_length, f"{path}.automatic_length")
    if problem is not None:
        raise problem
