# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The ``water`` section of the project (spec 007, RF-1, RF-3, RF-5, RF-17; plan, «Una sección `water`»).

Written in the order of the dialog, in internal units::

    {"ponded": {"apply", "elevation", "unit_weight", "enters_joints"},
     "groundwater": {"method", "elevation", "unit_weight", "hu", "percent", "peak"},
     "tension_crack": {"apply", "pressure"},
     "phreatic_surface": [[x, z], …]}

The fingerprint of the model leaves out what no result uses: the ponded water unticked, the elevation without
«elevation», the surface without «water surface», the unit weight and Hu when dry or with custom pressure, the
percent filled and the place of its peak without «percent filled» (review R01-30), the pressure of the crack without
custom pressure, and the crack's box when dry. The section appeared in format version 7: a file of an earlier
version takes the defaults, dry (``fileformat``); the percent and the peak appeared in version 18 (100 % and
mid-height), and ``enters_joints`` in version 26 (off).

With the ponded water in the joints (review R02-10) the fingerprint takes what the joints then use: the unit weight of
the water and the crack's box with any method; the place of the peak is not used. Off, it is not there: the results
stored before it are still current.
"""

from __future__ import annotations

from typing import Any, Mapping

from ogr_suprablock.core.messages import TYPE_NAMES, FieldError, Term
from ogr_suprablock.core.probabilistic.distribution import read_distributions, write_distributions
from ogr_suprablock.core.project.sections import (
    expect_bool,
    expect_choice,
    expect_number,
    expect_object,
    register,
)
from ogr_suprablock.core.water.model import (
    CHOICES,
    CUSTOM_PRESSURE,
    DISTRIBUTED,
    DRY,
    ELEVATION,
    FIELDS,
    GROUP_TYPES,
    GROUPS,
    PERCENT_FILLED,
    WATER_SURFACE,
    Water,
    check_water,
)

_KEYS = GROUPS + ("phreatic_surface", "distributions")


def _points(data: Any, path: str) -> tuple[tuple[float, float], ...]:
    if not isinstance(data, list):
        found = Term(TYPE_NAMES.get(type(data), type(data).__name__)) if data is not None else "null"
        raise FieldError("field.type", path, expected=Term(TYPE_NAMES[list]), found=found)
    points = []
    for i, item in enumerate(data):
        where = f"{path}[{i}]"
        if not isinstance(item, list) or len(item) != 2:
            raise FieldError("field.count", where, count=2, found=len(item) if isinstance(item, list) else
                             Term(TYPE_NAMES.get(type(item), type(item).__name__)))
        points.append((expect_number(item[0], f"{where}[0]"), expect_number(item[1], f"{where}[1]")))
    return tuple(points)


class WaterSection:
    key = "water"
    since = 7

    def default(self) -> Water:
        return Water()

    # -------------------------------------------------------- reading (RF-3, RF-5)

    def read(self, data: Any, path: str) -> Water:
        data = expect_object(data, path, _KEYS)
        values: dict[str, Any] = {}
        for group in GROUPS:
            names = tuple(f.name for f in FIELDS[group])
            given = expect_object(data[group], f"{path}.{group}", names)
            read = {}
            for f in FIELDS[group]:
                where = f"{path}.{group}.{f.name}"
                if f.kind == "bool":
                    read[f.name] = expect_bool(given[f.name], where)
                elif f.kind == "choice":
                    read[f.name] = expect_choice(given[f.name], where, CHOICES[f.name])
                else:
                    read[f.name] = expect_number(given[f.name], where)
            values[group] = GROUP_TYPES[group](**read)
        water = Water(**values, phreatic_surface=_points(data["phreatic_surface"], f"{path}.phreatic_surface"),
                      distributions=read_distributions(data["distributions"], f"{path}.distributions", DISTRIBUTED))
        check_water(water, path)
        return water

    # -------------------------------------------------------- writing

    def write(self, value: Water) -> dict:
        written: dict[str, Any] = {}
        for group in GROUPS:
            values = getattr(value, group)
            written[group] = {f.name: (bool if f.kind == "bool" else str if f.kind == "choice" else float)(
                getattr(values, f.name)) for f in FIELDS[group]}
        written["phreatic_surface"] = [[float(x), float(z)] for x, z in value.phreatic_surface]
        written["distributions"] = write_distributions(value.distributions)  # spec 012
        return written

    def fingerprint_data(self, value: Water) -> dict:
        data = self.write(value)
        del data["distributions"]  # spec 012: the fingerprint of the model takes them when probabilistic
        enters = value.pond_enters_joints()  # review R02-10
        if not value.ponded.apply:
            data["ponded"] = {"apply": False}
        elif not enters:
            del data["ponded"]["enters_joints"]
        method = value.groundwater.method
        groundwater = data["groundwater"]
        if method != ELEVATION:
            del groundwater["elevation"]
        if method in (DRY, CUSTOM_PRESSURE):
            del groundwater["hu"]
            if not enters:
                del groundwater["unit_weight"]
        if method != PERCENT_FILLED:  # review R01-30
            del groundwater["percent"]
        if method != PERCENT_FILLED or enters:
            del groundwater["peak"]
        if method != WATER_SURFACE:
            del data["phreatic_surface"]
        if method != CUSTOM_PRESSURE:
            del data["tension_crack"]["pressure"]
        if method == DRY and not enters:
            del data["tension_crack"]
        return data

    # -------------------------------------------------------- a change (RF-22, RF-24)

    def merged(self, value: Water, changes: Mapping[str, Any], path: str = "water") -> Water:
        """``value`` with ``changes``: any group given in part (``{"groundwater": {"hu": 0.5}}``) and the
        ``phreatic_surface`` whole. The whole is read again, so a change is checked as a file is, by its path."""

        data = self.write(value)
        for key, change in changes.items():
            if key in GROUPS and isinstance(change, Mapping):
                data[key] = {**data[key], **change}
            elif key == "phreatic_surface" and isinstance(change, (list, tuple)):
                data[key] = [list(p) if isinstance(p, (list, tuple)) else p for p in change]
            else:
                data[key] = change  # an unknown key or a group that is not an object: read() names it
        return self.read(data, path)


WATER = WaterSection()
register(WATER)
