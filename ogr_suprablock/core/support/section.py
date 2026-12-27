# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The ``support`` section of the project (spec 009, RF-1 to RF-3; plan, «Una sección `support` nueva»).

Written in the order of the dialogs, in internal units::

    {"bolt_properties": [{"key", "name", "colour", "kind", "parameters": {kind: [6 numbers]}, "table": [[d, c], …],
                          "active", "use_efficiency", "efficiency", "use_shear",
                          "bonded_percent", "statistics": {"distributions": {parameter: distribution}}}, …],
     "patterns": [{"property", "length", "orientation", "trend", "plunge", "face", "horizontal_spacing",
                   "vertical_spacing", "horizontal_offset", "vertical_offset", "optimize", "layout", "interval",
                   "ratio"}, …],
     "spot_bolts": [{"property", "length", "orientation", "trend", "plunge", "face", "horizontal", "vertical"}, …],
     "shotcrete": {"apply", "thickness", "strength", "unit_weight"}}

The bonded length of a bolt bonded along its whole length is infinite: the file writes it ``null`` (strict JSON).
``bonded_percent`` is the bonded length as a percentage of that of each bolt, or ``null`` when it is the one in m of the
parameters (R02-17; format version 28); the fingerprint takes it only when given, so older results stay up to date.
The fingerprint of the model leaves out what no result uses: names and colours, the shotcrete not applied, the
spacing of the only pattern when it is optimized (the optimization finds it; with several there is no search and the
one typed counts, R03-35) and the optimization of one that is not, and the distributions of the bolt properties (review
R01-31: the fingerprint of the probabilistic analysis takes them, and the spacing typed of the only pattern when it is
optimized, which that analysis uses: R03-35). The section appeared in format version 9: a file of an earlier version
takes the defaults, without support (``fileformat``); the statistics of the properties, in version 21.
"""

from __future__ import annotations

import math
from typing import Any, Mapping

from ogr_coreblock.support.properties import BONDED_LENGTH

from ogr_suprablock.core.messages import TYPE_NAMES, FieldError, Term
from ogr_suprablock.core.probabilistic.distribution import read_distributions, write_distributions
from ogr_suprablock.core.project.sections import (
    expect_bool,
    expect_choice,
    expect_number,
    expect_object,
    expect_text,
    register,
)
from ogr_suprablock.core.support.model import (
    BOLT_DISTRIBUTED,
    CHOICES,
    FIELDS,
    GROUTED,
    KINDS,
    BoltPattern,
    BoltProperty,
    Shotcrete,
    SpotBolt,
    Support,
    check_support,
)

_KEYS = ("bolt_properties", "patterns", "spot_bolts", "shotcrete")
_PROPERTY = ("key", "name", "colour", "kind", "parameters", "table", "active", "use_efficiency", "efficiency",
             "use_shear", "bonded_percent", "statistics")


def _list(data: Any, path: str) -> list:
    if not isinstance(data, list):
        found = Term(TYPE_NAMES.get(type(data), type(data).__name__)) if data is not None else "null"
        raise FieldError("field.type", path, expected=Term(TYPE_NAMES[list]), found=found)
    return data


def _group(data: Any, group: str, path: str, first: tuple[str, ...] = ()) -> dict:
    """The fields of ``group`` read from ``data``, checked by their paths; ``first``: texts before them."""

    given = expect_object(data, path, first + tuple(f.name for f in FIELDS[group]))
    read: dict[str, Any] = {name: expect_text(given[name], f"{path}.{name}") for name in first}
    for f in FIELDS[group]:
        where = f"{path}.{f.name}"
        if f.kind == "bool":
            read[f.name] = expect_bool(given[f.name], where)
        elif f.kind == "choice":
            read[f.name] = expect_choice(given[f.name], where, CHOICES[f.name])
        else:
            read[f.name] = expect_number(given[f.name], where)
    return read


def _write_group(value, group: str, first: tuple[str, ...] = ()) -> dict:
    out: dict[str, Any] = {name: str(getattr(value, name)) for name in first}
    for f in FIELDS[group]:
        item = getattr(value, f.name)
        out[f.name] = bool(item) if f.kind == "bool" else (str(item) if f.kind == "choice" else float(item))
    return out


def _read_property(data: Any, path: str) -> BoltProperty:
    given = expect_object(data, path, _PROPERTY)
    texts = {name: expect_text(given[name], f"{path}.{name}") for name in ("key", "name", "colour")}
    kind = expect_choice(given["kind"], f"{path}.kind", CHOICES["kind"])
    efficiency = expect_choice(given["efficiency"], f"{path}.efficiency", CHOICES["efficiency"])
    parameters = expect_object(given["parameters"], f"{path}.parameters", KINDS)
    values = {}
    for key in KINDS:
        where = f"{path}.parameters.{key}"
        items = _list(parameters[key], where)
        if len(items) != 6:
            raise FieldError("field.count", where, count=6, found=len(items))
        values[key] = tuple(math.inf if slot == BONDED_LENGTH and v is None else expect_number(v, f"{where}[{slot}]")
                            for slot, v in enumerate(items))
    table = []
    for i, row in enumerate(_list(given["table"], f"{path}.table")):
        where = f"{path}.table[{i}]"
        items = _list(row, where)
        if len(items) != 2:
            raise FieldError("field.count", where, count=2, found=len(items))
        table.append((expect_number(items[0], f"{where}[0]"), expect_number(items[1], f"{where}[1]")))
    percent = given["bonded_percent"]
    if percent is not None:  # R02-17
        percent = expect_number(percent, f"{path}.bonded_percent")
    statistics = expect_object(given["statistics"], f"{path}.statistics", ("distributions",))  # review R01-31
    return BoltProperty(texts["key"], texts["name"], texts["colour"], kind, values, tuple(table),
                        expect_bool(given["active"], f"{path}.active"),
                        expect_bool(given["use_efficiency"], f"{path}.use_efficiency"), efficiency,
                        expect_bool(given["use_shear"], f"{path}.use_shear"),
                        read_distributions(statistics["distributions"], f"{path}.statistics.distributions",
                                           BOLT_DISTRIBUTED), percent)


def _write_property(prop: BoltProperty) -> dict:
    return {"key": prop.key, "name": prop.name, "colour": prop.colour, "kind": prop.kind,
            "parameters": {key: [None if slot == BONDED_LENGTH and math.isinf(v) else float(v)
                                 for slot, v in enumerate(prop.parameters[key])] for key in KINDS},
            "table": [[float(d), float(c)] for d, c in prop.table], "active": bool(prop.active),
            "use_efficiency": bool(prop.use_efficiency), "efficiency": prop.efficiency, "use_shear": bool(prop.use_shear),
            "bonded_percent": None if prop.bonded_percent is None else float(prop.bonded_percent),
            "statistics": {"distributions": write_distributions(prop.distributions)}}


class SupportSection:
    key = "support"
    since = 9

    def default(self) -> Support:
        return Support()

    # -------------------------------------------------------- reading (RF-2, RF-3)

    def read(self, data: Any, path: str) -> Support:
        data = expect_object(data, path, _KEYS)
        properties = tuple(_read_property(item, f"{path}.bolt_properties[{i}]")
                           for i, item in enumerate(_list(data["bolt_properties"], f"{path}.bolt_properties")))
        patterns = tuple(BoltPattern(**_group(item, "pattern", f"{path}.patterns[{i}]", ("property",)))
                         for i, item in enumerate(_list(data["patterns"], f"{path}.patterns")))
        spots = tuple(SpotBolt(**_group(item, "spot_bolt", f"{path}.spot_bolts[{i}]", ("property",)))
                      for i, item in enumerate(_list(data["spot_bolts"], f"{path}.spot_bolts")))
        shotcrete = Shotcrete(**_group(data["shotcrete"], "shotcrete", f"{path}.shotcrete"))
        support = Support(properties, patterns, spots, shotcrete)
        check_support(support, path)
        return support

    # -------------------------------------------------------- writing

    def write(self, value: Support) -> dict:
        return {"bolt_properties": [_write_property(p) for p in value.bolt_properties],
                "patterns": [_write_group(p, "pattern", ("property",)) for p in value.patterns],
                "spot_bolts": [_write_group(b, "spot_bolt", ("property",)) for b in value.spot_bolts],
                "shotcrete": _write_group(value.shotcrete, "shotcrete")}

    def fingerprint_data(self, value: Support) -> dict:
        data = self.write(value)
        for prop in data["bolt_properties"]:
            del prop["name"], prop["colour"], prop["statistics"]
            if prop["bonded_percent"] is None:  # R02-17, RF-1d: a model without it keeps the fingerprint it had
                del prop["bonded_percent"]
        for pattern in data["patterns"]:
            if pattern["optimize"]:
                if value.optimized() is not None:  # R03-35: with several there is no search, and the one typed is used
                    del pattern["horizontal_spacing"], pattern["vertical_spacing"]
            else:
                for name in ("layout", "interval", "ratio"):
                    del pattern[name]
        if not data["shotcrete"]["apply"]:
            data["shotcrete"] = {"apply": False}
        return data

    # -------------------------------------------------------- a change (RF-22, RF-24)

    def merged(self, value: Support, changes: Mapping[str, Any], path: str = "support") -> Support:
        """``value`` with ``changes``: the lists (``bolt_properties``, ``patterns``, ``spot_bolts``) whole, the
        ``shotcrete`` in part. The whole is read again, so a change is checked as a file is, by its path."""

        data = self.write(value)
        for key, change in changes.items():
            if key == "shotcrete" and isinstance(change, Mapping):
                data[key] = {**data[key], **change}
            elif key == "bolt_properties" and isinstance(change, (list, tuple)):
                data[key] = [kept_bolt_data(value, item) for item in change]
            elif key in ("bolt_properties", "patterns", "spot_bolts") and isinstance(change, (list, tuple)):
                data[key] = [dict(item) if isinstance(item, Mapping) else item for item in change]
            else:
                data[key] = change  # an unknown key or a group of the wrong type: read() names it
        return self.read(data, path)


def kept_bolt_data(support: Support, item: Any) -> Any:
    """``item`` (a bolt property as the file writes it) with the statistics of the property of its key in ``support``
    (or none) when it does not give them (review R01-31: the common editor of bolt properties of OGR-CoreBlock 016b
    knows nothing of them, and applying it does not wipe them); and, as well, with its bonded percentage, unless
    ``item`` gives another bonded length in m, which is then the one meant (R02-17)."""

    if not isinstance(item, Mapping):
        return item
    item = dict(item)
    if "statistics" not in item:
        found = support.property(item.get("key"))
        item["statistics"] = {"distributions": write_distributions(found.distributions) if found is not None else {}}
    if "bonded_percent" not in item:
        found = support.property(item.get("key"))
        same = found is not None and _bonded_written(item) == _bonded_written(_write_property(found))
        item["bonded_percent"] = found.bonded_percent if same else None
    return item


def _bonded_written(item: Mapping) -> Any:
    """The bonded length (m) of the grouted dowel of a property as the file writes it; None when whole or not there."""

    parameters = item.get("parameters")
    values = parameters.get(GROUTED) if isinstance(parameters, Mapping) else None
    return values[BONDED_LENGTH] if isinstance(values, (list, tuple)) and len(values) > BONDED_LENGTH else None


SUPPORT = SupportSection()
register(SUPPORT)
