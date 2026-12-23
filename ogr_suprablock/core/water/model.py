# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The water of the slope, its defaults and its ranges (spec 007, RF-1 to RF-3, RF-13, RF-17; review R01-30).

One model for the three failures: the ponded water in front of the slope and over its upper face, the method
of the groundwater in the joints and in the tension crack («dry», «elevation», «water surface», «custom
pressure», «percent filled») with its elevation, unit weight and Hu, the percent filled and the place of the
peak pressure (R01-30), the water of the crack, and the phreatic surface. The
elevations are measured from that of the origin of the slope (decision 4); the phreatic surface is a polyline
of points (x, z) of the vertical section in the direction the slope faces: x the horizontal distance behind
the origin, perpendicular to the crest, and z the elevation from the origin's (RF-17).

The unit weights of a new project are those of its unit system (RF-2): the API gives them, since this layer
does not import the units; here they are those of the metric systems, 9.81 kN/m³ (``WATER_UNIT_WEIGHT`` of
OGR-CoreBlock 007). :data:`FIELDS` says, once, the range of every number: the file, the API and the dialog
take it from here (RF-3), as ``core.slope.model.FIELDS``.

Units: elevations and coordinates in m, unit weights in kN/m³, pressures in kPa, Hu without unit, the percent
filled in % (0 to 100).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from ogr_coreblock.water import WATER_UNIT_WEIGHT

from ogr_suprablock.core.messages import FieldError, Said, say
from ogr_suprablock.core.probabilistic.distribution import Pairs, pairs
from ogr_suprablock.core.slope.model import NOT_NEGATIVE, POSITIVE, Field, Rule

#: the methods of the groundwater (RF-1), in the order of the dialog
DRY, ELEVATION, WATER_SURFACE, CUSTOM_PRESSURE = "dry", "elevation", "water_surface", "custom_pressure"
#: the joints filled to a percent of each block, with the peak pressure at a place (review R01-30)
PERCENT_FILLED = "percent_filled"
METHODS: tuple[str, ...] = (DRY, ELEVATION, WATER_SURFACE, CUSTOM_PRESSURE, PERCENT_FILLED)

#: where the pressure of «percent filled» is largest (R01-30, RF-2), in the order of the dialog: at mid-height of the
#: water (the default of the manuals), at the toe, at the base of the tension crack
MID_HEIGHT, TOE, CRACK_BASE = "mid_height", "toe", "crack_base"
PEAKS: tuple[str, ...] = (MID_HEIGHT, TOE, CRACK_BASE)
#: the choices of each field that is a choice, by its name
CHOICES: dict[str, tuple[str, ...]] = {"method": METHODS, "peak": PEAKS}

#: Hu, from dry (0) to hydrostatic (1)
HU = Rule(0.0, 1.0)
#: the percent filled (R01-30), from dry (0) to full (100)
PERCENT = Rule(0.0, 100.0)
#: an elevation: any finite number
ELEVATION_RULE = Rule()


@dataclass(frozen=True)
class Ponded:
    """The ponded water (RF-6): whether it is applied, its elevation (m, from the origin's) and its unit
    weight (kN/m³), which may be that of a fill or of tailings (RF-8). ``enters_joints`` (review R02-10): whether it
    enters the joints of the wedge and the planar failure too (pervious faces), or only loads the free faces."""

    apply: bool = False
    elevation: float = 0.0
    unit_weight: float = WATER_UNIT_WEIGHT
    enters_joints: bool = False


@dataclass(frozen=True)
class Groundwater:
    """The water of the joints (RF-9 to RF-11): its method, the elevation of «elevation» (m, from the
    origin's), the unit weight (kN/m³) and Hu of «elevation», «water surface» and «percent filled», and the
    percent filled (%) and the place of the peak pressure of «percent filled» (review R01-30)."""

    method: str = DRY
    elevation: float = 0.0
    unit_weight: float = WATER_UNIT_WEIGHT
    hu: float = 1.0
    percent: float = 100.0
    peak: str = MID_HEIGHT


@dataclass(frozen=True)
class CrackWater:
    """The water of the tension crack: whether the groundwater reaches it, and its pressure with «custom
    pressure» (kPa)."""

    apply: bool = True
    pressure: float = 0.0


@dataclass(frozen=True)
class Water:
    """The whole water of the slope. ``phreatic_surface``: its points (x, z) in m, empty without one."""

    ponded: Ponded = field(default_factory=Ponded)
    groundwater: Groundwater = field(default_factory=Groundwater)
    tension_crack: CrackWater = field(default_factory=CrackWater)
    phreatic_surface: tuple[tuple[float, float], ...] = ()
    #: the distribution of each datum of :data:`DISTRIBUTED` that has one (spec 012, RF-2), sorted pairs
    distributions: Pairs = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "distributions", pairs(self.distributions))  # sorted, without «none»

    @property
    def method(self) -> str:
        return self.groundwater.method

    def has_joint_water(self) -> bool:
        """Whether the joints carry water: not dry, and with its surface when the method needs one (RF-13)."""

        method = self.groundwater.method
        if method == DRY:
            return False
        return method != WATER_SURFACE or len(self.phreatic_surface) >= 2

    def pond_enters_joints(self) -> bool:
        """Whether the ponded water is applied and enters the joints (review R02-10, RF-1)."""

        return self.ponded.apply and self.ponded.enters_joints

    def has_water(self) -> bool:
        return self.ponded.apply or self.has_joint_water()


#: the groups in the order of the file and of the dialog
GROUPS: tuple[str, ...] = ("ponded", "groundwater", "tension_crack")
GROUP_TYPES = {"ponded": Ponded, "groundwater": Groundwater, "tension_crack": CrackWater}


def _number(name: str, rule: Rule, quantity: str) -> Field:
    return Field(name, "number", rule, quantity)


#: group → its fields, in the order of the file and of the dialog (the method is a choice: ``METHODS``)
#: the data that take a distribution in a probabilistic analysis, as ``group.name`` (spec 012, RF-2)
DISTRIBUTED: tuple[str, ...] = ("ponded.elevation", "groundwater.elevation", "groundwater.hu", "groundwater.percent")

FIELDS: dict[str, tuple[Field, ...]] = {
    "ponded": (Field("apply", "bool"), _number("elevation", ELEVATION_RULE, "coordinate"),
               _number("unit_weight", POSITIVE, "unit_weight"), Field("enters_joints", "bool")),
    "groundwater": (Field("method", "choice"), _number("elevation", ELEVATION_RULE, "coordinate"),
                    _number("unit_weight", POSITIVE, "unit_weight"), _number("hu", HU, ""),
                    _number("percent", PERCENT, ""), Field("peak", "choice")),
    "tension_crack": (Field("apply", "bool"), _number("pressure", NOT_NEGATIVE, "stress")),
}


def field_of(group: str, name: str) -> Field:
    return next(f for f in FIELDS[group] if f.name == name)


def _finite(value: float, rule: Rule, path: str) -> None:
    if not math.isfinite(value):
        raise FieldError("field.not_finite", path, found=f"{value}")
    problem = rule.problem(value, path)
    if problem is not None:
        raise problem


def check_surface(points, path: str) -> None:
    """RF-3: no surface, or two points or more, finite, each x greater than the one before."""

    if len(points) == 1:
        raise FieldError("water.surface_points", path, found=len(points))
    for i, (x, z) in enumerate(points):
        _finite(x, ELEVATION_RULE, f"{path}[{i}][0]")
        _finite(z, ELEVATION_RULE, f"{path}[{i}][1]")
        if i and not x > points[i - 1][0]:
            raise FieldError("water.surface_order", f"{path}[{i}][0]", found=f"{x:g}", previous=f"{points[i - 1][0]:g}")


def check_water(water: Water, path: str = "model.water") -> None:
    """RF-3: every number in its range (the hidden ones too: a datum kept while another method is chosen comes
    back with it), the method one of the list, and the phreatic surface well made. The first problem is raised,
    named by its path."""

    for group, fields in FIELDS.items():
        values = getattr(water, group)
        for f in fields:
            where = f"{path}.{group}.{f.name}"
            if f.kind == "choice":
                allowed = CHOICES[f.name]
                if getattr(values, f.name) not in allowed:
                    raise FieldError("field.choice", where, found=getattr(values, f.name), allowed=", ".join(allowed))
            elif f.kind == "number":
                _finite(getattr(values, f.name), f.rule, where)
    check_surface(water.phreatic_surface, f"{path}.phreatic_surface")


def water_problems(water: Water, crack: bool = True, toppling: bool = False) -> tuple[Said, ...]:
    """What the water says while it is computed (RF-13): the method «water surface» without a surface computes
    the joints dry. With «percent filled» (review R01-30, RF-3): the peak at the base of the crack of a slope without
    one (``crack`` False) computes the joints dry, and the toppling (``toppling`` True: it is computed) is dry. A
    phreatic surface another method leaves out of the calculation (review R01-18, RF-4). With the ponded water in the
    joints (review R02-10) they are not dry, the place of the peak is not used, and the toppling does not change."""

    groundwater = water.groundwater
    enters = water.pond_enters_joints()
    out = [say("water.enters_toppling")] if enters and toppling else []
    if groundwater.method == WATER_SURFACE and len(water.phreatic_surface) < 2:
        return (say("water.no_surface_ponded" if enters else "water.no_surface"), *out)
    if groundwater.method != WATER_SURFACE and len(water.phreatic_surface) >= 2:
        out.append(say("water.surface_unused"))
    if groundwater.method == PERCENT_FILLED:
        if groundwater.peak == CRACK_BASE and not crack and not enters:
            out.append(say("water.percent_no_crack"))
        if toppling:
            out.append(say("water.percent_toppling"))
    return tuple(out)


def project_water_problems(project) -> tuple[Said, ...]:
    """What the water of ``project`` says (RF-13; review R01-30, RF-3), with its tension crack and whether it computes
    the toppling: for the API, the dialog and the status bar."""

    return water_problems(project.section("water"), crack=project.section("slope").tension_crack.exists,
                          toppling="toppling" in project.section("settings").active())
