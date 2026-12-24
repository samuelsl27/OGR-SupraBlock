# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The support of the slope, its defaults and its ranges (spec 009, RF-1, RF-2, RF-5, RF-9, RF-10, RF-15).

One model for the three failures: the bolt properties (the seven types of OGR-CoreBlock 008, each with its six
parameters, and its options), the bolt patterns on the slope face or the upper face, the spot bolts and the shotcrete
on the slope face. A bolt property here is the one of this program's core (the one of the common editor of
OGR-CoreBlock 016b lives with Qt; the window converts them, plan «La propiedad de bulón es del núcleo»).

Where the heads go (spec 009, RF-6): O + (i·Sh + dh)·ĉ + (j·Sv + dv)·ê, with O the origin of the slope, ĉ the crest to
the right of whoever looks at the face and ê the direction of the face perpendicular to the crest, away from it; a
spot bolt is a pattern of one head, its offsets its position (decision 4).

:data:`FIELDS` says, once, the range of every number: the file, the API and the dialogs take it from here (RF-2),
as ``core.slope.model.FIELDS``.

Units: lengths in m, angles in degrees, forces in kN, bond strength in kN/m, stresses in kPa, unit weights in kN/m³.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field, replace
from typing import Mapping

import numpy as np
from ogr_coreblock.support import BOLT_PARAMETER_SLOTS, BOLT_PARAMETERS, BOLT_TYPES, BoltType, EfficiencyMethod
from ogr_coreblock.support.properties import BONDED_LENGTH, SHEAR, bad_parameters, bad_table

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.probabilistic.distribution import Pairs, pairs
from ogr_suprablock.core.slope.model import AZIMUTH, NOT_NEGATIVE, POSITIVE, Field, Rule

#: the types of bolt by their keys (OGR-CoreBlock 008), in the order of ``BoltType``
KIND_OF: dict[str, BoltType] = {info.key: kind for kind, info in BOLT_TYPES.items()}
KINDS: tuple[str, ...] = tuple(KIND_OF)
SIMPLE, MECHANICAL, GROUTED, USER_DEFINED = (BOLT_TYPES[k].key for k in (BoltType.SIMPLE, BoltType.MECHANICAL,
                                                                          BoltType.GROUTED, BoltType.USER_DEFINED))
#: the efficiency methods a property may use (OGR-CoreBlock 008, RF-12)
EFFICIENCY_OF: dict[str, EfficiencyMethod] = {"cosine": EfficiencyMethod.COSINE, "linear": EfficiencyMethod.LINEAR,
                                              "binary": EfficiencyMethod.BINARY}
EFFICIENCIES: tuple[str, ...] = tuple(EFFICIENCY_OF)
#: how the direction of a bolt is given (RF-5)
NORMAL, TREND_PLUNGE = "normal", "trend_plunge"
ORIENTATIONS: tuple[str, ...] = (NORMAL, TREND_PLUNGE)
#: the faces a bolt is installed on (RF-5): the names of spec 008
SLOPE_FACE, UPPER_FACE = "slope_face", "upper_face"
FACES: tuple[str, ...] = (SLOPE_FACE, UPPER_FACE)
#: the shapes the optimization of a pattern keeps (RF-15)
SQUARE, RECTANGLE = "square", "rectangle"
LAYOUTS: tuple[str, ...] = (SQUARE, RECTANGLE)

#: the plunge of a bolt: down positive
PLUNGE = Rule(-90.0, 90.0)
#: the bonded length as a percentage of the length of the bolt (R02-17, RF-1): over 0, up to the whole bolt
PERCENT = Rule(0.0, 100.0, include_low=False)
#: any finite number (an offset, a position along the crest)
ANY = Rule()
#: the key and the colour of the bolt property of a new project (RF-1): the blue of the palette of Okabe and Ito
FIRST_KEY = "b1"
FIRST_COLOUR = "#0072b2"
_COLOUR = re.compile(r"^#[0-9a-fA-F]{6}$")


def default_parameters() -> dict[str, tuple[float, ...]]:
    """The six parameters of each of the seven types with the defaults of OGR-CoreBlock 008 (RF-9 of that spec)."""

    return {info.key: tuple(float(v) for v in info.defaults) for info in BOLT_TYPES.values()}


@dataclass(frozen=True)
class BoltProperty:
    """A bolt property (RF-4): ``key``, ``name``, ``colour``, its type ``kind`` (a key of :data:`KIND_OF`), the
    ``parameters`` of each type in the order of ``BOLT_PARAMETERS`` (kept for the seven, so changing the type and
    going back keeps them), the ``table`` distance (m) – capacity (kN) of a user-defined bolt, whether it is
    ``active`` (else passive), whether it uses its orientation efficiency and by which method, and whether it uses
    its shear capacity. The defaults are those of the common editor of OGR-CoreBlock 016b: mechanically anchored,
    active, with the cosine efficiency, without shear. In a probabilistic analysis, the ``distributions`` of its
    parameters by their key (``tensile_capacity``…, those of ``BOLT_PARAMETERS``; review R01-31, RF-3): kept for all,
    sampled for those :func:`bolt_variables` gives. ``bonded_percent`` (R02-17, RF-1): the bonded length of a grouted
    dowel as a percentage of the length of each bolt, in place of the one in ``parameters`` (m); None: that one."""

    key: str
    name: str
    colour: str
    kind: str = MECHANICAL
    parameters: Mapping[str, tuple[float, ...]] = field(default_factory=default_parameters)
    table: tuple[tuple[float, float], ...] = ()
    active: bool = True
    use_efficiency: bool = True
    efficiency: str = "cosine"
    use_shear: bool = False
    distributions: Pairs = ()
    bonded_percent: float | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "distributions", pairs(self.distributions))  # sorted, without «none»

    @property
    def bolt_type(self) -> BoltType:
        return KIND_OF[self.kind]

    def values(self) -> np.ndarray:
        """The six parameters of its type as OGR-CoreBlock takes them."""

        return np.array(self.parameters[self.kind], dtype=float)

    def used_bonded_percent(self) -> float | None:
        """The bonded percentage its type uses: only a grouted dowel has a bonded length (R02-17, RF-1)."""

        return self.bonded_percent if self.bolt_type == BoltType.GROUTED else None

    @property
    def efficiency_method(self) -> EfficiencyMethod:
        """The efficiency method OGR-CoreBlock takes: ``NONE`` when it is not used."""

        return EFFICIENCY_OF[self.efficiency] if self.use_efficiency else EfficiencyMethod.NONE

    def table_array(self, rows: int | None = None) -> np.ndarray:
        """Its table as OGR-CoreBlock takes it, ``(rows, 2)``, padded with rows of NaN at the end."""

        rows = max(len(self.table), 2) if rows is None else rows
        out = np.full((rows, 2), np.nan)
        if self.table:
            out[:len(self.table)] = self.table
        return out


#: the keys of the parameters of a bolt that take a distribution (review R01-31): those of OGR-CoreBlock 008
BOLT_DISTRIBUTED: tuple[str, ...] = tuple(p.key for p in BOLT_PARAMETERS)
#: the quantity of each unit of ``BOLT_PARAMETERS`` (a name of OGR-CoreBlock 012)
_QUANTITY_OF_UNIT = {"kN": "force", "kN/m": "force_per_length", "m": "length"}


@dataclass(frozen=True)
class BoltVariable:
    """A parameter of a bolt property that is a variable (review R01-31, RF-2, RF-3): its slot in the six, its key, its
    quantity and its value."""

    slot: int
    key: str
    quantity: str
    value: float


def bolt_variables(prop: BoltProperty) -> tuple[BoltVariable, ...]:
    """The parameters of ``prop`` that are variables of the sensitivity and of the probabilistic analysis (review
    R01-31, RF-2, RF-3): the capacities of its type (``BOLT_TYPES[…].slots`` of OGR-CoreBlock 008), its shear capacity
    when it uses it, the bonded length only when finite (a bolt bonded along its whole length has no mean to vary) and
    given in metres (as a percentage it is another one in each bolt: R02-17, RF-1c);
    none of a user-defined bolt, given by its table. As the help of the program of reference says of the bolts in a
    probabilistic analysis; never the orientation nor the efficiency method."""

    kind = prop.bolt_type
    slots = list(BOLT_TYPES[kind].slots)
    if prop.use_shear and kind not in (BoltType.SIMPLE, BoltType.USER_DEFINED) and SHEAR not in slots:
        slots.append(SHEAR)
    values = prop.values()
    out = []
    for slot in slots:
        value = float(values[slot])
        if slot == BONDED_LENGTH and (not math.isfinite(value) or prop.used_bonded_percent() is not None):
            continue
        info = BOLT_PARAMETERS[slot]
        out.append(BoltVariable(slot, info.key, _QUANTITY_OF_UNIT[info.unit], value))
    return tuple(out)


def with_bolt_value(support: "Support", key: str, what: str, value: float) -> "Support":
    """``support`` with the parameter ``what`` (a key of ``BOLT_PARAMETERS``) of the bolt property ``key`` at ``value``,
    for its type: every bolt of that property takes it (review R01-31, plan, decisions 6 to 8)."""

    slot = BOLT_DISTRIBUTED.index(what)
    properties = list(support.bolt_properties)
    for i, prop in enumerate(properties):
        if prop.key == key:
            values = list(prop.parameters[prop.kind])
            values[slot] = float(value)
            properties[i] = replace(prop, parameters={**prop.parameters, prop.kind: tuple(values)})
    return replace(support, bolt_properties=tuple(properties))


def with_support_value(support: "Support", key: str, value: float) -> "Support":
    """``support`` with the datum of the sensitivity variable ``key`` at ``value`` (R02-13, RF-1b, RF-1c):
    ``bolt.<property>.<parameter>``, ``support.shotcrete.<field>`` or ``support.patterns.<i>.<field>`` (from 0)."""

    parts = key.split(".")
    if parts[0] == "bolt":
        return with_bolt_value(support, parts[1], parts[2], value)
    if parts[1] == "shotcrete":
        return replace(support, shotcrete=replace(support.shotcrete, **{parts[2]: float(value)}))
    if parts[1] == "patterns":
        patterns = list(support.patterns)
        patterns[int(parts[2])] = replace(patterns[int(parts[2])], **{parts[3]: float(value)})
        return replace(support, patterns=tuple(patterns))
    raise KeyError(key)


def default_property() -> BoltProperty:
    return BoltProperty(FIRST_KEY, "Bolt property 1", FIRST_COLOUR)


@dataclass(frozen=True)
class BoltPattern:
    """A pattern of bolts (RF-5, RF-15): its property, length (m), orientation (``"normal"`` to its face, into the
    rock, or by ``trend`` and ``plunge`` in degrees), installation ``face``, horizontal and vertical spacing and
    offset (m; vertical along the face, decision 2) and its optimization: whether it is on, its ``layout`` (square or
    rectangle), the ``interval`` of the horizontal spacing (m) and the ``ratio`` horizontal / vertical."""

    property: str = FIRST_KEY
    length: float = 15.0
    orientation: str = NORMAL
    trend: float = 5.0
    plunge: float = 25.0
    face: str = SLOPE_FACE
    horizontal_spacing: float = 0.5
    vertical_spacing: float = 0.5
    horizontal_offset: float = 0.0
    vertical_offset: float = 0.0
    optimize: bool = False
    layout: str = SQUARE
    interval: float = 0.5
    ratio: float = 1.0

    def used_ratio(self) -> float:
        """The ratio horizontal / vertical the optimization keeps: 1 for a square pattern."""

        return 1.0 if self.layout == SQUARE else self.ratio


@dataclass(frozen=True)
class SpotBolt:
    """A spot bolt (RF-9): its property, length (m), orientation, installation face and position on it: the
    ``horizontal`` distance along the crest from the origin and the ``vertical`` one from the crest along the face
    (m), as the offsets of a pattern (decision 4)."""

    property: str = FIRST_KEY
    length: float = 15.0
    orientation: str = NORMAL
    trend: float = 5.0
    plunge: float = 25.0
    face: str = SLOPE_FACE
    horizontal: float = 0.0
    vertical: float = 0.0


@dataclass(frozen=True)
class Shotcrete:
    """The shotcrete on the slope face (RF-10): whether it is applied, its thickness (m), shear strength (kPa) and
    unit weight (kN/m³), the defaults of OGR-CoreBlock 008."""

    apply: bool = False
    thickness: float = 0.1
    strength: float = 1000.0
    unit_weight: float = 26.0


@dataclass(frozen=True)
class Support:
    """All the support of the slope (RF-1)."""

    bolt_properties: tuple[BoltProperty, ...] = field(default_factory=lambda: (default_property(),))
    patterns: tuple[BoltPattern, ...] = ()
    spot_bolts: tuple[SpotBolt, ...] = ()
    shotcrete: Shotcrete = field(default_factory=Shotcrete)

    def property(self, key: str) -> BoltProperty | None:
        return next((p for p in self.bolt_properties if p.key == key), None)

    def has_bolts(self) -> bool:
        return bool(self.patterns) or bool(self.spot_bolts)

    def has_strength_bolts(self) -> bool:
        """Whether a bolt is of a type with a tensile capacity and other limits: not a simple force nor a table (R02-15,
        RF-4)."""

        used = {b.property for b in (*self.patterns, *self.spot_bolts)}
        return any(p.key in used and p.kind not in (SIMPLE, USER_DEFINED) for p in self.bolt_properties)

    def has_forces(self) -> bool:
        return self.has_bolts() or self.shotcrete.apply

    def optimized(self) -> BoltPattern | None:
        """The pattern to optimize: the only one, when its optimization is on (RF-15, RF-18)."""

        if len(self.patterns) == 1 and self.patterns[0].optimize:
            return self.patterns[0]
        return None

    def with_spacing(self, horizontal: float, vertical: float) -> "Support":
        """This support with the spacing of its first pattern fixed (what the optimization tries and applies)."""

        first = replace(self.patterns[0], horizontal_spacing=horizontal, vertical_spacing=vertical)
        return replace(self, patterns=(first,) + self.patterns[1:])

    def users(self, key: str) -> tuple[tuple[int, ...], tuple[int, ...]]:
        """The patterns and the spot bolts (numbers from 1) that use the property ``key`` (RF-4)."""

        return (tuple(i for i, p in enumerate(self.patterns, start=1) if p.property == key),
                tuple(i for i, b in enumerate(self.spot_bolts, start=1) if b.property == key))

    def used_properties(self) -> tuple[BoltProperty, ...]:
        """The properties some pattern or spot bolt uses, in their order (review R01-31: only their parameters are
        variables)."""

        used = {p.property for p in self.patterns} | {b.property for b in self.spot_bolts}
        return tuple(p for p in self.bolt_properties if p.key in used)


def _number(name: str, rule: Rule, quantity: str) -> Field:
    return Field(name, "number", rule, quantity)


_PLACE = (_number("length", POSITIVE, "length"), Field("orientation", "choice"), _number("trend", AZIMUTH, "angle"),
          _number("plunge", PLUNGE, "angle"), Field("face", "choice"))
#: group → its fields after the property, in the order of the file and of the dialogs; a choice takes its values from
#: ``CHOICES``
FIELDS: dict[str, tuple[Field, ...]] = {
    "pattern": _PLACE + (_number("horizontal_spacing", POSITIVE, "length"),
                         _number("vertical_spacing", POSITIVE, "length"),
                         _number("horizontal_offset", ANY, "length"), _number("vertical_offset", ANY, "length"),
                         Field("optimize", "bool"), Field("layout", "choice"), _number("interval", POSITIVE, "length"),
                         _number("ratio", POSITIVE, "")),
    "spot_bolt": _PLACE + (_number("horizontal", ANY, "length"), _number("vertical", NOT_NEGATIVE, "length")),
    "shotcrete": (Field("apply", "bool"), _number("thickness", NOT_NEGATIVE, "length"),
                  _number("strength", NOT_NEGATIVE, "stress"), _number("unit_weight", NOT_NEGATIVE, "unit_weight")),
}
#: the values of each choice
CHOICES: dict[str, tuple[str, ...]] = {"orientation": ORIENTATIONS, "face": FACES, "layout": LAYOUTS, "kind": KINDS,
                                       "efficiency": EFFICIENCIES}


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


def _check_property(prop: BoltProperty, path: str) -> None:
    """A bolt property: its key, colour, type, method, the used parameters of each of the seven types (finite and
    ≥ 0, the bonded length may be infinite; the shear capacity of its type when it is used) and its table (RF-2;
    the checks of OGR-CoreBlock 008, ``bad_parameters`` and ``bad_table``)."""

    if not prop.key:
        raise FieldError("joints.empty_key", f"{path}.key")
    if not _COLOUR.match(prop.colour):
        raise FieldError("field.colour", f"{path}.colour", found=prop.colour)
    for name in ("kind", "efficiency"):
        value = getattr(prop, name)
        if value not in CHOICES[name]:
            raise FieldError("field.choice", f"{path}.{name}", found=value, allowed=", ".join(CHOICES[name]))
    for key in KINDS:
        values = prop.parameters.get(key)
        where = f"{path}.parameters.{key}"
        if values is None or len(values) != BOLT_PARAMETER_SLOTS:
            raise FieldError("field.count", where, count=BOLT_PARAMETER_SLOTS,
                             found=len(values) if values is not None else 0)
        shear = prop.use_shear and key == prop.kind and KIND_OF[key] != BoltType.SIMPLE
        used = BOLT_TYPES[KIND_OF[key]].slots + ((SHEAR,) if shear else ())
        for slot in used:
            value = float(values[slot])
            if math.isnan(value) or (slot != BONDED_LENGTH and math.isinf(value)):
                raise FieldError("field.not_finite", f"{where}[{slot}]", found=f"{value}")
            if value < 0.0:
                raise FieldError("field.not_negative", f"{where}[{slot}]", found=f"{value:g}")
        # what OGR-CoreBlock checks besides, should it ever ask more of a type
        if bad_parameters(np.array([int(KIND_OF[key])]), np.array(values, dtype=float)[None], np.array([shear]))[0]:
            raise FieldError("field.not_negative", where, found=", ".join(f"{v:g}" for v in values))
    if prop.bonded_percent is not None:  # R02-17, RF-1; over 0 said apart: 100 is allowed
        for rule in (POSITIVE, Rule(PERCENT.low, PERCENT.high)):
            check_number(prop.bonded_percent, rule, f"{path}.bonded_percent")
    if prop.kind == USER_DEFINED or prop.table:
        if bad_table(np.array([int(BoltType.USER_DEFINED)]), prop.table_array()[None])[0]:
            raise FieldError("support.bad_table", f"{path}.table")


def check_support(support: Support, path: str = "model.support") -> None:
    """RF-2: every number finite and in its range (the hidden ones too: a datum kept while a box is unticked comes
    back with it), every choice one of its list, every property known and good. The first problem is raised, named
    by its path."""

    if not support.bolt_properties:
        raise FieldError("support.no_property", f"{path}.bolt_properties")
    seen: set[str] = set()
    for i, prop in enumerate(support.bolt_properties):
        where = f"{path}.bolt_properties[{i}]"
        _check_property(prop, where)
        if prop.key in seen:
            raise FieldError("joints.repeated_key", f"{where}.key", key=prop.key)
        seen.add(prop.key)
    for group, items in (("pattern", support.patterns), ("spot_bolt", support.spot_bolts)):
        name = "patterns" if group == "pattern" else "spot_bolts"
        for i, item in enumerate(items):
            where = f"{path}.{name}[{i}]"
            if item.property not in seen:
                raise FieldError("support.unknown_property", f"{where}.property", key=item.property)
            _check_group(item, group, where)
    _check_group(support.shotcrete, "shotcrete", f"{path}.shotcrete")
