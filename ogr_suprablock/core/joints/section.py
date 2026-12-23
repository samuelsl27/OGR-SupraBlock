# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The ``joints`` section of the project (spec 003, RF-21; plan, «Una sección `joints`», «Huella sin
lo inactivo», «Formato 3»).

Written in internal units::

    {"properties": [{"key", "name", "colour", "model", "parameters": {model: [..]}, "waviness",
                     "water": {"apply", "pressure"}}],
     "families": [{"key", "name", "colour", "included",
                   "planar": {"lateral_limits"},
                   "toppling": {"spacing", "lateral_limits", "base_property", "spacing_distribution"},
                   "orientations": [{"dip", "dip_direction", "property"}]}]}

The fingerprint of the model leaves out what no result uses: names and colours; of an excluded set,
all but how many orientations it has (they number the others, RF-7); the properties no included set
uses, the parameters of the models a property does not use, and the order of the properties. The section appeared in format version 3: a file of an earlier
version takes the default joints (``fileformat``).
"""

from __future__ import annotations

from typing import Any

from ogr_coreblock.strength import MODELS

from ogr_suprablock.core.joints.model import (
    BASAL_KEY,
    MODEL_KEYS,
    PROPERTY_DISTRIBUTED,
    Family,
    JointProperty,
    Joints,
    Orientation,
    check_joints,
    default_joints,
)
from ogr_suprablock.core.messages import TYPE_NAMES, FieldError, Term
from ogr_suprablock.core.probabilistic.distribution import (
    read_distributions,
    read_optional,
    write_distributions,
    write_optional,
)
from ogr_suprablock.core.project.sections import (
    expect_bool,
    expect_number,
    expect_object,
    expect_text,
    register,
)

_PROPERTY = ("key", "name", "colour", "model", "parameters", "waviness", "water", "statistics")
_FAMILY = ("key", "name", "colour", "included", "planar", "toppling", "orientations", "statistics")
_ORIENTATION = ("dip", "dip_direction", "property", "statistics")


def _orientation(item: Any, at: str) -> Orientation:
    """An orientation with its statistics (spec 012, RF-3): ``null``, or the distributions of its dip and dip direction
    and its Fisher dispersion."""

    item = expect_object(item, at, _ORIENTATION)
    statistics = item["statistics"]
    dip_stats = dip_direction_stats = fisher = None
    if statistics is not None:
        statistics = expect_object(statistics, f"{at}.statistics", ("dip", "dip_direction", "fisher"))
        dip_stats = read_optional(statistics["dip"], f"{at}.statistics.dip")
        dip_direction_stats = read_optional(statistics["dip_direction"], f"{at}.statistics.dip_direction")
        if statistics["fisher"] is not None:
            fisher = expect_number(statistics["fisher"], f"{at}.statistics.fisher")
    return Orientation(expect_number(item["dip"], f"{at}.dip"), expect_number(item["dip_direction"], f"{at}.dip_direction"),
                       expect_text(item["property"], f"{at}.property"), dip_stats, dip_direction_stats, fisher)


def _write_orientation(o: Orientation) -> dict:
    statistics = {"dip": write_optional(o.dip_stats), "dip_direction": write_optional(o.dip_direction_stats),
                  "fisher": None if o.fisher is None else float(o.fisher)} if o.has_statistics() else None
    return {"dip": float(o.dip), "dip_direction": float(o.dip_direction), "property": o.property,
            "statistics": statistics}


def _family_statistics(data: Any, path: str) -> tuple[str, str]:
    data = expect_object(data, path, ("method", "fisher_option"))
    return expect_text(data["method"], f"{path}.method"), expect_text(data["fisher_option"], f"{path}.fisher_option")


def _list(data: Any, path: str) -> list:
    if not isinstance(data, list):
        found = Term(TYPE_NAMES.get(type(data), type(data).__name__)) if data is not None else "null"
        raise FieldError("field.type", path, expected=Term(TYPE_NAMES[list]), found=found)
    return data


def _numbers(data: Any, path: str) -> tuple[float, ...]:
    return tuple(expect_number(v, f"{path}[{i}]") for i, v in enumerate(_list(data, path)))


class JointsSection:
    key = "joints"
    since = 3

    def default(self) -> Joints:
        return default_joints()

    # -------------------------------------------------------- reading (RF-21)

    def _property(self, data: Any, path: str) -> JointProperty:
        data = expect_object(data, path, _PROPERTY)
        model = expect_text(data["model"], f"{path}.model")
        given = expect_object(data["parameters"], f"{path}.parameters", tuple(MODEL_KEYS))
        parameters = {key: _numbers(given[key], f"{path}.parameters.{key}") for key in MODEL_KEYS}
        water = expect_object(data["water"], f"{path}.water", ("apply", "pressure"))  # spec 007, RF-4
        statistics = expect_object(data["statistics"], f"{path}.statistics",  # spec 012, RF-2, RF-4
                                   ("distributions", "correlate", "correlation", "random", "strength"))
        strength = expect_object(statistics["strength"], f"{path}.statistics.strength",  # review R02-19, RF-1
                                 ("distribution", "cv"))
        return JointProperty(expect_text(data["key"], f"{path}.key"), expect_text(data["name"], f"{path}.name"),
                             expect_text(data["colour"], f"{path}.colour"), model, parameters,
                             expect_number(data["waviness"], f"{path}.waviness"),
                             expect_bool(water["apply"], f"{path}.water.apply"),
                             expect_number(water["pressure"], f"{path}.water.pressure"),
                             read_distributions(statistics["distributions"], f"{path}.statistics.distributions",
                                                PROPERTY_DISTRIBUTED),
                             expect_bool(statistics["correlate"], f"{path}.statistics.correlate"),
                             expect_number(statistics["correlation"], f"{path}.statistics.correlation"),
                             expect_text(statistics["random"], f"{path}.statistics.random"),
                             expect_text(strength["distribution"], f"{path}.statistics.strength.distribution"),
                             expect_number(strength["cv"], f"{path}.statistics.strength.cv"))

    def _family(self, data: Any, path: str) -> Family:
        data = expect_object(data, path, _FAMILY)
        planar = expect_object(data["planar"], f"{path}.planar", ("lateral_limits",))
        toppling = expect_object(data["toppling"], f"{path}.toppling",
                                 ("spacing", "lateral_limits", "base_property", "spacing_distribution"))
        orientations = [_orientation(item, f"{path}.orientations[{row}]")
                        for row, item in enumerate(_list(data["orientations"], f"{path}.orientations"))]
        method, option = _family_statistics(data["statistics"], f"{path}.statistics")
        return Family(
            expect_text(data["key"], f"{path}.key"), expect_text(data["name"], f"{path}.name"),
            expect_text(data["colour"], f"{path}.colour"), expect_bool(data["included"], f"{path}.included"),
            expect_number(planar["lateral_limits"], f"{path}.planar.lateral_limits"),
            expect_number(toppling["spacing"], f"{path}.toppling.spacing"),
            expect_number(toppling["lateral_limits"], f"{path}.toppling.lateral_limits"),
            expect_text(toppling["base_property"], f"{path}.toppling.base_property"), tuple(orientations), method,
            option,
            # review R01-31, RF-1 (format 21)
            read_optional(toppling["spacing_distribution"], f"{path}.toppling.spacing_distribution"))

    def _orientations(self, data: Any, path: str) -> tuple[Orientation, ...]:
        return tuple(_orientation(item, f"{path}[{row}]") for row, item in enumerate(_list(data, path)))

    def _basal(self, data: Any, path: str, properties) -> Family:
        """The basal joint set (spec 004, RF-18): its colour and its orientations."""

        data = expect_object(data, path, ("colour", "orientations", "statistics"))
        orientations = self._orientations(data["orientations"], f"{path}.orientations")
        method, option = _family_statistics(data["statistics"], f"{path}.statistics")
        first = properties[0].key if properties else ""
        return Family(BASAL_KEY, "Basal joint set", expect_text(data["colour"], f"{path}.colour"),
                      base_property=first, orientations=orientations, statistics=method, fisher_option=option)

    def read(self, data: Any, path: str) -> Joints:
        data = expect_object(data, path, ("properties", "families", "basal"))
        properties = tuple(self._property(item, f"{path}.properties[{i}]")
                           for i, item in enumerate(_list(data["properties"], f"{path}.properties")))
        families = tuple(self._family(item, f"{path}.families[{i}]")
                         for i, item in enumerate(_list(data["families"], f"{path}.families")))
        joints = Joints(properties, families, self._basal(data["basal"], f"{path}.basal", properties))
        check_joints(joints, path)
        return joints

    # -------------------------------------------------------- writing

    @staticmethod
    def write_property(prop: JointProperty) -> dict:
        return {"key": prop.key, "name": prop.name, "colour": prop.colour, "model": prop.model,
                "parameters": {key: [float(v) for v in prop.parameters[key]] for key in MODEL_KEYS},
                "waviness": float(prop.waviness),
                "water": {"apply": bool(prop.apply_water), "pressure": float(prop.water_pressure)},
                "statistics": {"distributions": write_distributions(prop.distributions),
                               "correlate": bool(prop.correlate), "correlation": float(prop.correlation),
                               "random": prop.random,  # review R02-19
                               "strength": {"distribution": prop.strength_distribution,
                                            "cv": float(prop.strength_cv)}}}

    @staticmethod
    def write_family(family: Family) -> dict:
        return {"key": family.key, "name": family.name, "colour": family.colour, "included": bool(family.included),
                "planar": {"lateral_limits": float(family.planar_lateral_limits)},
                "toppling": {"spacing": float(family.toppling_spacing),
                             "lateral_limits": float(family.toppling_lateral_limits),
                             "base_property": family.base_property,
                             "spacing_distribution": write_optional(family.spacing_stats)},
                "orientations": [_write_orientation(o) for o in family.orientations],
                "statistics": {"method": family.statistics, "fisher_option": family.fisher_option}}

    @staticmethod
    def write_basal(family: Family) -> dict:
        return {"colour": family.colour, "orientations": [_write_orientation(o) for o in family.orientations],
                "statistics": {"method": family.statistics, "fisher_option": family.fisher_option}}

    def write(self, value: Joints) -> dict:
        return {"properties": [self.write_property(p) for p in value.properties],
                "families": [self.write_family(f) for f in value.families],
                "basal": self.write_basal(value.basal_set())}

    def fingerprint_data(self, value: Joints) -> dict:
        families = []
        for family in value.families:
            if family.included:
                data = self.write_family(family)
                del data["name"], data["colour"]
                _without_statistics(data)  # spec 012: the fingerprint of the model takes them when probabilistic
            else:
                data = {"key": family.key, "included": False, "count": len(family.orientations)}
            families.append(data)
        used = value.used_properties()
        properties = {}
        for prop in value.properties:
            if prop.key in used:  # the parameters of the model in use only: the others are kept, not used
                properties[prop.key] = {"model": prop.model, "values": [float(v) for v in prop.values()],
                                        "waviness": float(prop.waviness),
                                        "water": [bool(prop.apply_water), float(prop.water_pressure)]}
        basal = self.write_basal(value.basal_set())
        del basal["colour"]
        _without_statistics(basal)
        return {"properties": properties, "families": families, "basal": basal}

    # -------------------------------------------------------- a change (RF-22)

    def read_families(self, joints: Joints, families: Any, path: str = "joints", basal: Any = None) -> Joints:
        """``joints`` with the sets ``families`` (written as the file writes them) and, if given, the basal
        joint set ``basal`` (spec 004), read and checked whole. A set or an orientation given without its statistics
        keeps that of the set of its key and the orientation of its row (spec 012: a caller that knows nothing of
        them does not wipe them)."""

        families = [kept_family_statistics(joints.family(f.get("key")) if isinstance(f, dict) else None, f)
                    for f in families] if isinstance(families, list) else families
        basal = self.write_basal(joints.basal_set()) if basal is None else \
            kept_family_statistics(joints.basal_set(), basal)
        return self.read({"properties": [self.write_property(p) for p in joints.properties],
                          "families": families, "basal": basal}, path)

    def read_properties(self, joints: Joints, properties: Any, path: str = "joints") -> Joints:
        """``joints`` with the properties ``properties`` (written as the file writes them), read and
        checked whole. A property given without its statistics keeps that of the property of its key (spec 012)."""

        properties = [kept_property_statistics(joints, p) for p in properties] if isinstance(properties, list) \
            else properties
        return self.read({"properties": properties, "families": [self.write_family(f) for f in joints.families],
                          "basal": self.write_basal(joints.basal_set())}, path)


def kept_property_statistics(joints: Joints, item: Any) -> Any:
    """``item`` (a property as the file writes it) with the statistics of the property of its key in ``joints`` (or
    none) when it does not give them (spec 012); given without its random strength, with the one it had (review R02-19:
    a caller that knows nothing of it does not wipe it)."""

    if not isinstance(item, dict):
        return item
    given = item.get("statistics", {})
    if not isinstance(given, dict) or {"random", "strength"} <= set(given):
        return item
    found = joints.property(item.get("key"))
    kept = JointsSection.write_property(found if found is not None else JointProperty("", "", ""))["statistics"]
    if "statistics" in item:
        kept = {key: kept[key] for key in ("random", "strength")}
    return {**item, "statistics": {**kept, **given}}


def kept_family_statistics(family: Family | None, item: Any) -> Any:
    """``item`` (a set as the file writes it) with the statistics of ``family`` when it does not give them: its method,
    and for each orientation without them those of the orientation of its row (spec 012)."""

    if not isinstance(item, dict):
        return item
    item = dict(item)
    written = JointsSection.write_basal(family) if family is not None else None
    if "statistics" not in item:
        item["statistics"] = written["statistics"] if written is not None else \
            {"method": Family("", "", "").statistics, "fisher_option": Family("", "", "").fisher_option}
    # review R01-31: the distribution of the spacing, kept as well when the set is given without it
    toppling = item.get("toppling")
    if isinstance(toppling, dict) and "spacing_distribution" not in toppling:
        kept = family.spacing_stats if family is not None and family.key != BASAL_KEY else None
        item["toppling"] = {**toppling, "spacing_distribution": write_optional(kept)}
    if isinstance(item.get("orientations"), list):
        rows = written["orientations"] if written is not None else []
        item["orientations"] = [
            {**o, "statistics": rows[i]["statistics"] if i < len(rows) else None}
            if isinstance(o, dict) and "statistics" not in o else o for i, o in enumerate(item["orientations"])]
    return item


def _without_statistics(family: dict) -> None:
    del family["statistics"]
    if "toppling" in family:  # review R01-31: the distribution of the spacing, as the others
        del family["toppling"]["spacing_distribution"]
    for orientation in family["orientations"]:
        del orientation["statistics"]


#: the number of parameters of each model, for whoever writes them (the API, the window)
PARAMETER_COUNTS = {info.key: len(info.parameters) for info in MODELS.values()}

JOINTS = JointsSection()
register(JOINTS)
