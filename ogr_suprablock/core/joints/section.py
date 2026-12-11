# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The ``joints`` section of the project (spec 003, RF-21; plan, «Una sección `joints`», «Huella sin
lo inactivo», «Formato 3»).

Written in internal units::

    {"properties": [{"key", "name", "colour", "model", "parameters": {model: [..]}, "waviness",
                     "water": {"apply", "pressure"}}],
     "families": [{"key", "name", "colour", "included",
                   "planar": {"lateral_limits"},
                   "toppling": {"spacing", "lateral_limits", "base_property"},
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
    Family,
    JointProperty,
    Joints,
    Orientation,
    check_joints,
    default_joints,
)
from ogr_suprablock.core.messages import TYPE_NAMES, FieldError, Term
from ogr_suprablock.core.project.sections import (
    expect_bool,
    expect_number,
    expect_object,
    expect_text,
    register,
)

_PROPERTY = ("key", "name", "colour", "model", "parameters", "waviness", "water")
_FAMILY = ("key", "name", "colour", "included", "planar", "toppling", "orientations")
_ORIENTATION = ("dip", "dip_direction", "property")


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
        return JointProperty(expect_text(data["key"], f"{path}.key"), expect_text(data["name"], f"{path}.name"),
                             expect_text(data["colour"], f"{path}.colour"), model, parameters,
                             expect_number(data["waviness"], f"{path}.waviness"),
                             expect_bool(water["apply"], f"{path}.water.apply"),
                             expect_number(water["pressure"], f"{path}.water.pressure"))

    def _family(self, data: Any, path: str) -> Family:
        data = expect_object(data, path, _FAMILY)
        planar = expect_object(data["planar"], f"{path}.planar", ("lateral_limits",))
        toppling = expect_object(data["toppling"], f"{path}.toppling", ("spacing", "lateral_limits", "base_property"))
        orientations = []
        for row, item in enumerate(_list(data["orientations"], f"{path}.orientations")):
            at = f"{path}.orientations[{row}]"
            item = expect_object(item, at, _ORIENTATION)
            orientations.append(Orientation(expect_number(item["dip"], f"{at}.dip"),
                                            expect_number(item["dip_direction"], f"{at}.dip_direction"),
                                            expect_text(item["property"], f"{at}.property")))
        return Family(
            expect_text(data["key"], f"{path}.key"), expect_text(data["name"], f"{path}.name"),
            expect_text(data["colour"], f"{path}.colour"), expect_bool(data["included"], f"{path}.included"),
            expect_number(planar["lateral_limits"], f"{path}.planar.lateral_limits"),
            expect_number(toppling["spacing"], f"{path}.toppling.spacing"),
            expect_number(toppling["lateral_limits"], f"{path}.toppling.lateral_limits"),
            expect_text(toppling["base_property"], f"{path}.toppling.base_property"), tuple(orientations))

    def _orientations(self, data: Any, path: str) -> tuple[Orientation, ...]:
        orientations = []
        for row, item in enumerate(_list(data, path)):
            at = f"{path}[{row}]"
            item = expect_object(item, at, _ORIENTATION)
            orientations.append(Orientation(expect_number(item["dip"], f"{at}.dip"),
                                            expect_number(item["dip_direction"], f"{at}.dip_direction"),
                                            expect_text(item["property"], f"{at}.property")))
        return tuple(orientations)

    def _basal(self, data: Any, path: str, properties) -> Family:
        """The basal joint set (spec 004, RF-18): its colour and its orientations."""

        data = expect_object(data, path, ("colour", "orientations"))
        orientations = self._orientations(data["orientations"], f"{path}.orientations")
        first = properties[0].key if properties else ""
        return Family(BASAL_KEY, "Basal joint set", expect_text(data["colour"], f"{path}.colour"),
                      base_property=first, orientations=orientations)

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
                "water": {"apply": bool(prop.apply_water), "pressure": float(prop.water_pressure)}}

    @staticmethod
    def write_family(family: Family) -> dict:
        return {"key": family.key, "name": family.name, "colour": family.colour, "included": bool(family.included),
                "planar": {"lateral_limits": float(family.planar_lateral_limits)},
                "toppling": {"spacing": float(family.toppling_spacing),
                             "lateral_limits": float(family.toppling_lateral_limits),
                             "base_property": family.base_property},
                "orientations": [{"dip": float(o.dip), "dip_direction": float(o.dip_direction),
                                  "property": o.property} for o in family.orientations]}

    @staticmethod
    def write_basal(family: Family) -> dict:
        return {"colour": family.colour,
                "orientations": [{"dip": float(o.dip), "dip_direction": float(o.dip_direction),
                                  "property": o.property} for o in family.orientations]}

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
        return {"properties": properties, "families": families, "basal": basal}

    # -------------------------------------------------------- a change (RF-22)

    def read_families(self, joints: Joints, families: Any, path: str = "joints", basal: Any = None) -> Joints:
        """``joints`` with the sets ``families`` (written as the file writes them) and, if given, the basal
        joint set ``basal`` (spec 004), read and checked whole."""

        return self.read({"properties": [self.write_property(p) for p in joints.properties],
                          "families": families,
                          "basal": self.write_basal(joints.basal_set()) if basal is None else basal}, path)

    def read_properties(self, joints: Joints, properties: Any, path: str = "joints") -> Joints:
        """``joints`` with the properties ``properties`` (written as the file writes them), read and
        checked whole."""

        return self.read({"properties": properties, "families": [self.write_family(f) for f in joints.families],
                          "basal": self.write_basal(joints.basal_set())}, path)


#: the number of parameters of each model, for whoever writes them (the API, the window)
PARAMETER_COUNTS = {info.key: len(info.parameters) for info in MODELS.values()}

JOINTS = JointsSection()
register(JOINTS)
