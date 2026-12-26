# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The variables of a sensitivity analysis: which data of the model a block can be swept against, their value, range
and quantity, how a value is put in the model, and the range proposed (spec 011, RF-2, RF-4 to RF-7; plan,
«Variables declaradas con clave estable», «Una variable de junta cambia solo esa junta»).

A **block** is its combination of joints (the two joints and the basal orientation of a wedge, the joint of a planar
block or of a toppling joint): its identifier changes when other blocks stop forming, its joints do not.

A **variable** has a stable key, written in the project file (RF-15):

- ``slope.<group>.<field>``: the slope of spec 002 (``slope.face.dip``, ``slope.material.unit_weight``…);
- ``joint.<n>.<what>``: joint ``n`` of the block: ``dip``, ``dip_direction``, ``waviness``, a parameter of the strength
  model of its property (``cohesion``, ``friction_angle``… the keys of OGR-CoreBlock 005), ``water_pressure`` (the
  «custom pressure» of spec 007) and, for toppling, ``spacing`` (that of its set);
- ``basal.<row>.<what>``: the orientation ``row`` of the basal joint set of a wedge with a basal joint (spec 004);
- ``base.<n>.<what>``: the property of the base of toppling of the set of joint ``n`` (spec 006);
- ``water.<group>.<field>`` and ``loads.<group>.<field>``: the water of spec 007 and the seismic load and the point
  of application of spec 008;
- ``loads.<face>.pressure`` and ``loads.point_loads.<i>.magnitude`` (i from 0, the key of the probabilistic analysis):
  the pressure of a face it is applied to and the magnitude of a point load (R02-13, RF-1);
- ``support.shotcrete.<field>`` and ``support.patterns.<i>.<field>``: the thickness and the strength of the shotcrete
  applied, which does not act on the toppling, and the length and the spacings of a bolt pattern (R02-13, RF-1b, RF-1c);
- ``bolt.<key>.<parameter>``: a parameter of the bolt property ``key`` that some pattern or spot bolt uses (review
  R01-31, RF-2: those ``bolt_variables`` of ``core.support.model`` gives). Unlike a joint property, the value reaches
  **every bolt of that property**: a bolt is not of a block, and the program of reference sums all the bolts of it.

A variable of a joint changes **only that joint** (decision 1 of the spec, the owner's): its property may be shared,
so the model of the point gives the joint a copy of the property with the value changed. The ranges are those of the
models (``FIELDS`` of each section, ``ParameterInfo`` of OGR-CoreBlock 005), never copied here. Names are messages of
the core (``sensitivity.*``): the API writes them in English, the window translates them.

Units: internal (degrees, m, kPa, kN/m³); coefficients, ratios and Hu without unit.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Any, Mapping

from ogr_coreblock.strength import MODELS, WAVINESS

from ogr_suprablock.core.joints.model import MODEL_KEYS, Joints, free_key
from ogr_suprablock.core.loads import model as loads_model
from ogr_suprablock.core.messages import Said, Term, say
from ogr_suprablock.core.slope import model as slope_model
from ogr_suprablock.core.slope.model import Rule
from ogr_suprablock.core.water import model as water_model
from ogr_suprablock.core.water.model import CUSTOM_PRESSURE, ELEVATION, PERCENT_FILLED, WATER_SURFACE

ANALYSES = ("wedge", "planar", "toppling")

#: the names of the parameters of the strength models (texts of the interface: the window translates a Term; a symbol
#: is the same in every language and stays a plain text)
PARAMETER_NAMES: dict[str, str] = {
    "cohesion": Term("cohesion"),
    "friction_angle": Term("friction angle"),
    "tensile_strength": Term("tensile strength"),
    "jrc": "JRC",
    "jcs": "JCS",
    "residual_friction_angle": Term("residual friction angle"),
    "a": "a",
    "b": "b",
    "d": "d",
}
#: every text of the interface the names of the variables carry as a field (rule 2: each has its Spanish)
#: the names of the parameters of a bolt (review R01-31, RF-2), by the keys of ``BOLT_PARAMETERS`` of OGR-CoreBlock 008;
#: the tensile capacity of a simple bolt is its force
BOLT_PARAMETER_NAMES: dict[str, str] = {
    "tensile_capacity": Term("tensile capacity"),
    "plate_capacity": Term("plate capacity"),
    "anchor_capacity": Term("anchor capacity"),
    "bond_strength": Term("bond strength"),
    "bonded_length": Term("bonded length"),
    "shear_capacity": Term("shear capacity"),
}
SIMPLE_FORCE = Term("force")
#: the factor of a random shear strength (review R02-19): only in a probabilistic analysis
STRENGTH_FACTOR = Term("shear strength factor")
#: the data of a bolt pattern that are variables (R02-13, RF-1c)
PATTERN_NAMES: dict[str, Term] = {"length": Term("length"), "horizontal_spacing": Term("horizontal spacing"),
                                  "vertical_spacing": Term("vertical spacing")}
TERMS: tuple[str, ...] = tuple(v for v in PARAMETER_NAMES.values() if isinstance(v, Term)) + (
    Term("dip"), Term("dip direction"), Term("waviness"), Term("water pressure"), Term("spacing")) + tuple(
    BOLT_PARAMETER_NAMES.values()) + (SIMPLE_FORCE, STRENGTH_FACTOR) + tuple(PATTERN_NAMES.values())


def bolt_parameter_name(prop, key: str) -> Term:
    """The name of the parameter ``key`` of the bolt property ``prop``: the force of a simple bolt."""

    from ogr_suprablock.core.support.model import SIMPLE

    return SIMPLE_FORCE if prop.kind == SIMPLE and key == "tensile_capacity" else BOLT_PARAMETER_NAMES[key]


@dataclass(frozen=True)
class Block:
    """A block by its joints (RF-2): ``joints`` the pair of a wedge and ``basal`` its basal orientation (row from 1, None
    for a tetrahedral wedge and for one the basal joint does not touch); ``codes`` the (basal orientation, block code) that
    give a wedge of the analysis with a basal joint, one of the several of its pair (R03-03); ``joint`` the joint of a planar
    block or of a toppling joint."""

    analysis: str
    joints: tuple[int, ...] = ()
    basal: int | None = None
    joint: int | None = None
    codes: tuple[tuple[int, int], ...] = ()

    def numbers(self) -> tuple[int, ...]:
        """The numbered joints of the block (spec 003, RF-7)."""

        return tuple(self.joints) if self.analysis == "wedge" else (self.joint,)

    def as_dict(self) -> dict:
        out = {"joints": list(self.joints), "basal": self.basal, "joint": self.joint}
        if self.codes:
            out["block_codes"] = [list(c) for c in self.codes]
        return out


def block_of(analysis: str, row: Mapping) -> Block:
    """The block of a row of a result (specs 004–006)."""

    if analysis == "wedge":
        return Block("wedge", tuple(int(j) for j in row["joints"]), row.get("basal"),
                     codes=tuple((int(basal), int(code)) for basal, code in row.get("block_codes") or ()))
    return Block(analysis, joint=int(row["joint"]))


def rows_of(analysis: str, data: Mapping) -> list:
    """The rows of a result of ``analysis``."""

    return list(data.get({"wedge": "wedges", "planar": "blocks", "toppling": "orientations"}[analysis]) or [])


def find(data: Mapping, block: Block) -> Mapping | None:
    """The row of ``block`` in a result, None when it is not formed. A wedge with a basal joint is followed by its codes
    (R03-03): when they no longer give one wedge but several, it is that of the least factor of safety."""

    if block.codes:
        rows = [row for row in rows_of(block.analysis, data) if tuple(row["joints"]) == block.joints
                and any(tuple(c) in block.codes for c in row.get("block_codes") or ())]
        return min(rows, key=lambda row: row["fs"], default=None)
    return next((row for row in rows_of(block.analysis, data) if block_of(block.analysis, row) == block), None)


@dataclass(frozen=True)
class Variable:
    """A datum a block can be swept against: its key, its name (a message), its quantity (a name of OGR-CoreBlock
    012, empty without unit), its value in the model, its range and the power of a compound unit (the a of the power
    curve converts as a stress to the power 1 − b)."""

    key: str
    name: Said
    quantity: str
    current: float
    rule: Rule
    power: float = 1.0

    def valid(self, value: float) -> bool:
        return math.isfinite(value) and self.rule.problem(value, self.key) is None

    def as_dict(self) -> dict:
        return {"variable": self.key, "name": self.name.as_dict(), "quantity": self.quantity, "power": self.power,
                "current": self.current, "low": self.rule.low if math.isfinite(self.rule.low) else None,
                "high": self.rule.high if math.isfinite(self.rule.high) else None,
                "include_low": self.rule.include_low, "include_high": self.rule.include_high,
                "proposed": list(propose(self))}


# ------------------------------------------------------------ the catalogue (RF-4, RF-5)


def _angle(value: float) -> str:
    return f"{round(value, 3):g}"


def orientation_text(dip: float, dip_direction: float) -> str:
    """«45/052»: the dip and the dip direction of a plane, as the names of the variables write them."""

    direction = round(dip_direction, 3)
    return f"{_angle(dip)}/{direction:03.0f}" if direction == int(direction) else f"{_angle(dip)}/{direction:g}"


def _quantity(unit: str) -> tuple[str, bool]:
    """The quantity of a parameter from the unit of the table of OGR-CoreBlock 005, and whether it is the compound
    kPa^(1−b) of the a of the power curve."""

    if "^" in unit:
        return "stress", True
    return {"kPa": "stress", "°": "angle"}.get(unit, ""), False


def _rule_of(info) -> Rule:
    return Rule(info.minimum, info.maximum, info.include_minimum, info.include_maximum)


def _slope_variable(slope, group: str, name: str, code: str) -> Variable:
    found = slope_model.field_of(group, name)
    return Variable(f"slope.{group}.{name}", say(code), found.quantity, float(getattr(getattr(slope, group), name)),
                    found.rule)


def _numbered(joints: Joints) -> dict[int, tuple[int, int]]:
    return {number: (index, row) for number, index, row in joints.numbered()}


def _property_variables(prefix: str, code: str, fields: dict, prop, water: bool) -> list[Variable]:
    """The waviness, the parameters of the model of ``prop`` and its custom water pressure."""

    out = [Variable(f"{prefix}.waviness", say(code, what=Term("waviness"), **fields), "angle", float(prop.waviness),
                    _rule_of(WAVINESS))]
    info = MODELS[MODEL_KEYS[prop.model]]
    values = prop.values()
    for slot, parameter in enumerate(info.parameters):
        quantity, compound = _quantity(parameter.unit)
        power = 1.0 - float(values[1]) if compound else 1.0  # the a of the power curve: kPa^(1−b)
        out.append(Variable(f"{prefix}.{parameter.key}", say(code, what=PARAMETER_NAMES[parameter.key], **fields),
                            quantity, float(values[slot]), _rule_of(parameter), power))
    if water and prop.apply_water:
        out.append(Variable(f"{prefix}.water_pressure", say(code, what=Term("water pressure"), **fields), "stress",
                            float(prop.water_pressure), slope_model.NOT_NEGATIVE))
    return out


def _joint_variables(joints: Joints, number: int, custom: bool, toppling: bool) -> list[Variable]:
    index, row = _numbered(joints)[number]
    family = joints.families[index]
    orientation = family.orientations[row]
    fields = {"number": number, "orientation": orientation_text(orientation.dip, orientation.dip_direction)}
    code = "sensitivity.joint"
    out = [Variable(f"joint.{number}.dip", say(code, what=Term("dip"), **fields), "angle", float(orientation.dip),
                    slope_model.ANGLE),
           Variable(f"joint.{number}.dip_direction", say(code, what=Term("dip direction"), **fields), "angle",
                    float(orientation.dip_direction), slope_model.AZIMUTH)]
    prop = joints.property(orientation.property)
    if prop is not None:
        out += _property_variables(f"joint.{number}", code, fields, prop, custom)
    if toppling:
        out.append(Variable(f"joint.{number}.spacing", say(code, what=Term("spacing"), **fields), "length",
                            float(family.toppling_spacing), slope_model.POSITIVE))
        base = joints.property(family.base_property)
        if base is not None:
            out += _property_variables(f"base.{number}", "sensitivity.base", {"number": number}, base, False)
    return out


def _basal_variables(joints: Joints, row: int, custom: bool) -> list[Variable]:
    orientation = joints.basal_set().orientations[row - 1]
    fields = {"row": row, "orientation": orientation_text(orientation.dip, orientation.dip_direction)}
    code = "sensitivity.basal"
    out = [Variable(f"basal.{row}.dip", say(code, what=Term("dip"), **fields), "angle", float(orientation.dip),
                    slope_model.ANGLE),
           Variable(f"basal.{row}.dip_direction", say(code, what=Term("dip direction"), **fields), "angle",
                    float(orientation.dip_direction), slope_model.AZIMUTH)]
    prop = joints.property(orientation.property)
    if prop is not None:
        out += _property_variables(f"basal.{row}", code, fields, prop, custom)
    return out


def variables(project, block: Block) -> tuple[Variable, ...]:
    """Every variable of ``block`` in ``project``, in the order of RF-4 and RF-5: the slope face, the upper face, the
    base of toppling, the joints of the block, the tension crack, the water, the seismic load, the pressures and the
    point loads, the point of application, the unit weight and the support."""

    slope = project.section("slope")
    joints = project.section("joints")
    water = project.section("water")
    loads = project.section("loads")
    toppling = block.analysis == "toppling"
    custom = water.method == CUSTOM_PRESSURE
    out = [_slope_variable(slope, "face", "dip", "sensitivity.slope_face_dip"),
           _slope_variable(slope, "face", "dip_direction", "sensitivity.slope_face_dip_direction"),
           _slope_variable(slope, "face", "height", "sensitivity.slope_height")]
    if not slope.face.use_default_length:
        out.append(_slope_variable(slope, "face", "length", "sensitivity.slope_length"))
    out += [_slope_variable(slope, "upper_face", "dip", "sensitivity.upper_face_dip"),
            _slope_variable(slope, "upper_face", "dip_direction", "sensitivity.upper_face_dip_direction")]
    if not slope.upper_face.use_default_bench_width:
        out.append(_slope_variable(slope, "upper_face", "bench_width", "sensitivity.bench_width"))
    if toppling:
        out.append(_slope_variable(slope, "base", "inclination", "sensitivity.base_inclination"))
    numbered = _numbered(joints)
    for number in block.numbers():
        if number in numbered:
            out += _joint_variables(joints, number, custom, toppling)
    if block.basal is not None and 1 <= block.basal <= len(joints.basal_set().orientations):
        out += _basal_variables(joints, block.basal, custom)
    if not toppling and slope.tension_crack.exists:  # the toppling has no tension crack (spec 006)
        out += [_slope_variable(slope, "tension_crack", "distance", "sensitivity.crack_distance"),
                _slope_variable(slope, "tension_crack", "dip", "sensitivity.crack_dip"),
                _slope_variable(slope, "tension_crack", "dip_direction", "sensitivity.crack_dip_direction")]
    out += _water_variables(water, slope, toppling)
    flexure = toppling and project.section("settings").toppling_model == "block_flexure"
    out += _load_variables(loads, toppling, flexure)
    out.append(_slope_variable(slope, "material", "unit_weight", "sensitivity.unit_weight"))
    if flexure:  # spec 018, RF-15: the intact rock, which only the block flexure toppling uses (rule 7)
        out += [_slope_variable(slope, "material", name, f"sensitivity.{name}")
                for name in ("rock_friction_angle", "rock_cohesion", "rock_tensile_strength")]
    out += bolt_sensitivity_variables(project.section("support"))  # review R01-31, RF-2: the support goes last
    out += _support_variables(project, toppling)
    return tuple(out)


def _support_variables(project, toppling: bool) -> list[Variable]:
    """The thickness and the strength of the shotcrete applied (not in the toppling: spec 009, RF-12) and the length and
    the spacings of each bolt pattern (R02-13, RF-1b, RF-1c). A spacing the optimization finds is a result, not a datum:
    it is no variable (RF-1d); the least one is that of the optimization (RF-1e)."""

    from ogr_suprablock.core.support import model as support_model
    from ogr_suprablock.core.support.optimize import least_spacing

    support = project.section("support")
    out = []
    if support.shotcrete.apply and not toppling:
        for name in ("thickness", "strength"):
            found = support_model.field_of("shotcrete", name)
            out.append(Variable(f"support.shotcrete.{name}", say(f"sensitivity.shotcrete_{name}"), found.quantity,
                                float(getattr(support.shotcrete, name)), found.rule))
    for index, pattern in enumerate(support.patterns):
        for name, what in PATTERN_NAMES.items():
            found = support_model.field_of("pattern", name)
            rule = found.rule
            if name != "length":
                if support.optimized() is not None:
                    continue
                rule = Rule(least_spacing(project, pattern.face), rule.high, True, rule.include_high)
            out.append(Variable(f"support.patterns.{index}.{name}", say("sensitivity.pattern", number=index + 1, what=what),
                                found.quantity, float(getattr(pattern, name)), rule))
    return out


def bolt_sensitivity_variables(support) -> list[Variable]:
    """The parameters of the bolt properties some pattern or spot bolt uses (review R01-31, RF-2), ≥ 0 (the bonded
    length > 0), as ``check_support`` takes them."""

    from ogr_suprablock.core.support.model import bolt_variables

    out = []
    for prop in support.used_properties():
        for found in bolt_variables(prop):
            rule = slope_model.POSITIVE if found.key == "bonded_length" else slope_model.NOT_NEGATIVE
            out.append(Variable(f"bolt.{prop.key}.{found.key}",
                                say("sensitivity.bolt", name=prop.name, what=bolt_parameter_name(prop, found.key)),
                                found.quantity, found.value, rule))
    return out


def _water(water, group: str, name: str, code: str) -> Variable:
    found = water_model.field_of(group, name)
    return Variable(f"water.{group}.{name}", say(code), found.quantity, float(getattr(getattr(water, group), name)),
                    found.rule)


def _water_variables(water, slope, toppling: bool) -> list[Variable]:
    out = []
    if water.ponded.apply:
        out.append(_water(water, "ponded", "elevation", "sensitivity.ponded_elevation"))
    method = water.method
    if method == ELEVATION:
        out.append(_water(water, "groundwater", "elevation", "sensitivity.groundwater_elevation"))
    # review R01-30, RF-5: «percent filled» acts on the wedge and the planar failure only (the toppling is dry)
    filled = method == PERCENT_FILLED and not toppling
    if filled:
        out.append(_water(water, "groundwater", "percent", "sensitivity.percent_filled"))
    if method == ELEVATION or (method == WATER_SURFACE and water.has_joint_water()) or filled:
        out.append(_water(water, "groundwater", "hu", "sensitivity.hu"))
    if method == CUSTOM_PRESSURE and not toppling and slope.tension_crack.exists and water.tension_crack.apply:
        out.append(_water(water, "tension_crack", "pressure", "sensitivity.crack_water_pressure"))
    return out


def _load(loads, group: str, name: str, code: str) -> Variable:
    found = loads_model.field_of(group, name)
    return Variable(f"loads.{group}.{name}", say(code), found.quantity, float(getattr(getattr(loads, group), name)),
                    found.rule)


def _load_variables(loads, toppling: bool, flexure: bool = False) -> list[Variable]:
    out = []
    seismic = loads.seismic
    if not seismic.is_null():
        if seismic.direction == loads_model.SLOPE:
            out += [_load(loads, "seismic", "horizontal", "sensitivity.seismic_horizontal"),
                    _load(loads, "seismic", "vertical", "sensitivity.seismic_vertical")]
        else:
            out.append(_load(loads, "seismic", "coefficient", "sensitivity.seismic_coefficient"))
    for face, pressure in loads.pressures():  # R02-13, RF-1: ticked, also with 0 kPa
        found = loads_model.field_of("pressure", "pressure")
        code = "sensitivity.slope_pressure" if face == loads_model.SLOPE_FACE else "sensitivity.upper_pressure"
        out.append(Variable(f"loads.{face}.pressure", say(code), found.quantity, float(pressure.pressure), found.rule))
    for index, load in enumerate(loads.point_loads):
        found = loads_model.field_of("point_load", "magnitude")
        out.append(Variable(f"loads.point_loads.{index}.magnitude", say("probabilistic.point_load", number=index + 1),
                            found.quantity, float(load.magnitude), found.rule))
    if flexure:  # spec 018, RF-15; R01-41, RF-5: the sliding ratio too, which the block toppling does not use
        out += [_load(loads, "application", "sliding", "sensitivity.application"),
                _load(loads, "application", "shearing", "sensitivity.application_shearing"),
                _load(loads, "application", "flexural", "sensitivity.application_flexural")]
    return out


def variable(project, block: Block, key: str) -> Variable | None:
    """The variable ``key`` of ``block``, None when the block has no such variable now."""

    return next((v for v in variables(project, block) if v.key == key), None)


# ------------------------------------------------------------ putting a value in the model (RF-7)


def _with_parameter(prop, what: str, value: float, taken) -> Any:
    """A copy of ``prop`` under a free key with ``what`` (waviness, a parameter of its model, the water pressure) at
    ``value``."""

    key = free_key("sensitivity", taken)
    if what == "waviness":
        return replace(prop, key=key, waviness=value)
    if what == "water_pressure":
        return replace(prop, key=key, water_pressure=value)
    info = MODELS[MODEL_KEYS[prop.model]]
    slot = next(i for i, p in enumerate(info.parameters) if p.key == what)
    values = list(prop.parameters[prop.model])
    values[slot] = value
    return replace(prop, key=key, parameters={**prop.parameters, prop.model: tuple(values)})


def _with_orientation(joints: Joints, number: int, **values) -> Joints:
    index, row = _numbered(joints)[number]
    family = joints.families[index]
    orientations = list(family.orientations)
    orientations[row] = replace(orientations[row], **values)
    families = list(joints.families)
    families[index] = replace(family, orientations=tuple(orientations))
    return replace(joints, families=tuple(families))


def _with_basal(joints: Joints, row: int, **values) -> Joints:
    basal = joints.basal_set()
    orientations = list(basal.orientations)
    orientations[row - 1] = replace(orientations[row - 1], **values)
    return replace(joints, basal=replace(basal, orientations=tuple(orientations)))


def _with_family(joints: Joints, number: int, **values) -> Joints:
    index, _row = _numbered(joints)[number]
    families = list(joints.families)
    families[index] = replace(families[index], **values)
    return replace(joints, families=tuple(families))


def _joints_with(joints: Joints, kind: str, where: int, what: str, value: float) -> Joints:
    taken = [p.key for p in joints.properties]
    if kind == "joint":
        if what in ("dip", "dip_direction"):
            return _with_orientation(joints, where, **{what: value})
        if what == "spacing":
            return _with_family(joints, where, toppling_spacing=value)
        index, row = _numbered(joints)[where]
        prop = joints.property(joints.families[index].orientations[row].property)
        copy = _with_parameter(prop, what, value, taken)
        return _with_orientation(replace(joints, properties=joints.properties + (copy,)), where, property=copy.key)
    if kind == "basal":
        if what in ("dip", "dip_direction"):
            return _with_basal(joints, where, **{what: value})
        prop = joints.property(joints.basal_set().orientations[where - 1].property)
        copy = _with_parameter(prop, what, value, taken)
        return _with_basal(replace(joints, properties=joints.properties + (copy,)), where, property=copy.key)
    # the base of toppling of the set of joint ``where``
    index, _row = _numbered(joints)[where]
    prop = joints.property(joints.families[index].base_property)
    copy = _with_parameter(prop, what, value, taken)
    return _with_family(replace(joints, properties=joints.properties + (copy,)), where, base_property=copy.key)


def apply(project, key: str, value: float):
    """``project`` with the datum ``key`` at ``value`` (internal units; no check: the sweep checks the range)."""

    parts = key.split(".")
    head = parts[0]
    if parts[:2] == ["loads", "point_loads"]:  # R02-13, RF-1
        loads = project.section("loads")
        points = list(loads.point_loads)
        points[int(parts[2])] = replace(points[int(parts[2])], magnitude=float(value))
        return project.with_section("loads", replace(loads, point_loads=tuple(points)))
    if head in ("slope", "water", "loads"):
        _, group, name = parts
        section = project.section(head)
        return project.with_section(head, replace(section, **{group: replace(getattr(section, group),
                                                                             **{name: float(value)})}))
    if head in ("joint", "basal", "base"):
        _, where, what = parts
        joints = _joints_with(project.section("joints"), head, int(where), what, float(value))
        return project.with_section("joints", joints)
    if head in ("bolt", "support"):  # review R01-31, RF-2: every bolt of the property; R02-13
        from ogr_suprablock.core.support.model import with_support_value

        return project.with_section("support", with_support_value(project.section("support"), key, value))
    raise KeyError(key)


# ------------------------------------------------------------ the range proposed (RF-6)

#: the half width of the range proposed around a value of 0, by quantity (RF-6)
_AROUND_ZERO = {"stress": (0.0, 10.0), "coordinate": (-5.0, 5.0), "length": (0.0, 5.0), "": (0.0, 0.1),
                "force": (0.0, 100.0)}  # R02-13: a new point load has 0 kN


def clip(value: float, rule: Rule) -> float:
    """``value`` within the ends of ``rule`` (an open end is reached: that point has no value, RF-10)."""

    return min(max(value, rule.low), rule.high)


def propose(variable: Variable) -> tuple[float, float]:
    """«From» and «to» around the value of the model (RF-6): ±10° for an angle, ±50 % for another quantity, and from a
    value of 0 the range of its quantity; within its range."""

    value = variable.current
    if variable.quantity == "angle":
        low, high = value - 10.0, value + 10.0
    elif value != 0.0:
        low, high = sorted((0.5 * value, 1.5 * value))
    else:
        low, high = _AROUND_ZERO.get(variable.quantity, (0.0, 1.0))
    return clip(low, variable.rule), clip(high, variable.rule)
