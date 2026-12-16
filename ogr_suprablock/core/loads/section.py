# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The ``loads`` section of the project (spec 008, RF-1 to RF-3; plan, «Una sección `loads` nueva»).

Written in the order of the dialogs, in internal units::

    {"pressure": {"slope_face": {"apply", "orientation", "trend", "plunge", "pressure", "model", "action", "effect"},
                  "upper_face": {…}},
     "seismic": {"direction", "horizontal", "vertical", "coefficient", "trend", "plunge", "vector": [e, n, up]},
     "point_loads": [{"trend", "plunge", "magnitude", "face", "height_below_crest", "distance_from_crest",
                      "action", "effect", "orientation"}, …],
     "application": {"sliding", "shearing", "flexural"}}

The fingerprint of the model leaves out what no result uses: a pressure unticked, and the data of the ways of the
seismic load that are not chosen, and the trend and plunge of a load normal to its face; the orientation «trend and
plunge» is left out too, so that a load of a file before format 20 (review R01-25, which adds the orientation) keeps
its fingerprint. The section appeared in format version 8: a file of an earlier version takes the defaults, without
loads (``fileformat``).
"""

from __future__ import annotations

from typing import Any, Mapping

from ogr_suprablock.core.loads.model import (
    CHOICES,
    DISTRIBUTED,
    FIELDS,
    NORMAL,
    SLOPE,
    TREND_PLUNGE,
    Application,
    FacePressure,
    Loads,
    PointLoad,
    Seismic,
    check_loads,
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
    expect_choice,
    expect_number,
    expect_object,
    register,
)

_KEYS = ("pressure", "seismic", "point_loads", "application", "distributions")
_FACES = ("slope_face", "upper_face")


def _list(data: Any, path: str) -> list:
    if not isinstance(data, list):
        found = Term(TYPE_NAMES.get(type(data), type(data).__name__)) if data is not None else "null"
        raise FieldError("field.type", path, expected=Term(TYPE_NAMES[list]), found=found)
    return data


def _group(data: Any, group: str, path: str) -> dict:
    """The fields of ``group`` read from ``data``, checked by their paths."""

    given = expect_object(data, path, tuple(f.name for f in FIELDS[group]))
    read: dict[str, Any] = {}
    for f in FIELDS[group]:
        where = f"{path}.{f.name}"
        if f.kind == "bool":
            read[f.name] = expect_bool(given[f.name], where)
        elif f.kind == "choice":
            read[f.name] = expect_choice(given[f.name], where, CHOICES[f.name])
        elif f.kind == "vector":
            items = _list(given[f.name], where)
            if len(items) != 3:
                raise FieldError("field.count", where, count=3, found=len(items))
            read[f.name] = tuple(expect_number(v, f"{where}[{i}]") for i, v in enumerate(items))
        else:
            read[f.name] = expect_number(given[f.name], where)
    return read


def _write_group(value, group: str) -> dict:
    out: dict[str, Any] = {}
    for f in FIELDS[group]:
        item = getattr(value, f.name)
        if f.kind == "bool":
            out[f.name] = bool(item)
        elif f.kind == "choice":
            out[f.name] = str(item)
        elif f.kind == "vector":
            out[f.name] = [float(v) for v in item]
        else:
            out[f.name] = float(item)
    return out


def _orientation_print(item: dict) -> None:
    """Review R01-25, RF-1: in the fingerprint, a load normal to its face without its trend and plunge (they move
    nothing), and one by trend and plunge without its orientation (as before format 20)."""

    if item.get("orientation") == NORMAL:
        del item["trend"], item["plunge"]
    else:
        item.pop("orientation", None)


class LoadsSection:
    key = "loads"
    since = 8

    def default(self) -> Loads:
        return Loads()

    # -------------------------------------------------------- reading (RF-2, RF-3)

    def read(self, data: Any, path: str) -> Loads:
        data = expect_object(data, path, _KEYS)
        pressure = expect_object(data["pressure"], f"{path}.pressure", _FACES)
        faces = {face: FacePressure(**_group(pressure[face], "pressure", f"{path}.pressure.{face}")) for face in _FACES}
        seismic = Seismic(**_group(data["seismic"], "seismic", f"{path}.seismic"))
        points = tuple(self._point_load(item, f"{path}.point_loads[{i}]")
                       for i, item in enumerate(_list(data["point_loads"], f"{path}.point_loads")))
        application = Application(**_group(data["application"], "application", f"{path}.application"))
        loads = Loads(faces["slope_face"], faces["upper_face"], seismic, points, application,
                      read_distributions(data["distributions"], f"{path}.distributions", DISTRIBUTED))
        check_loads(loads, path)
        return loads

    @staticmethod
    def _point_load(item: Any, path: str) -> PointLoad:
        """A point load and the distribution of its magnitude (spec 012, RF-2)."""

        if isinstance(item, dict) and "distribution" in item:
            item = dict(item)
            distribution = read_optional(item.pop("distribution"), f"{path}.distribution")
        else:
            expect_object(item, path, tuple(f.name for f in FIELDS["point_load"]) + ("distribution",))
            distribution = None
        return PointLoad(**_group(item, "point_load", path), distribution=distribution)

    # -------------------------------------------------------- writing

    def write(self, value: Loads) -> dict:
        return {"pressure": {"slope_face": _write_group(value.slope_face, "pressure"),
                             "upper_face": _write_group(value.upper_face, "pressure")},
                "seismic": _write_group(value.seismic, "seismic"),
                "point_loads": [{**_write_group(p, "point_load"), "distribution": write_optional(p.distribution)}
                                for p in value.point_loads],
                "application": _write_group(value.application, "application"),
                "distributions": write_distributions(value.distributions)}

    def fingerprint_data(self, value: Loads) -> dict:
        data = self.write(value)
        del data["distributions"]  # spec 012: the fingerprint of the model takes them when probabilistic
        # spec 018: the ratios of shearing and flexural blocks only with the block flexure (``flexure_fingerprint_data``)
        data["application"] = {"sliding": data["application"]["sliding"]}
        for item in data["point_loads"]:
            del item["distribution"]
            _orientation_print(item)
        for face in _FACES:
            if not data["pressure"][face]["apply"]:
                data["pressure"][face] = {"apply": False}
            else:
                _orientation_print(data["pressure"][face])
        seismic = data["seismic"]
        if value.seismic.direction == SLOPE:
            keep = ("direction", "horizontal", "vertical")
        elif value.seismic.direction == TREND_PLUNGE:
            keep = ("direction", "coefficient", "trend", "plunge")
        else:
            keep = ("direction", "coefficient", "vector")
        data["seismic"] = {k: seismic[k] for k in keep}
        return data

    # -------------------------------------------------------- a change (RF-21, RF-23)

    def merged(self, value: Loads, changes: Mapping[str, Any], path: str = "loads") -> Loads:
        """``value`` with ``changes``: ``pressure`` by face and ``seismic`` and ``application`` in part
        (``{"seismic": {"horizontal": 0.1}}``), ``point_loads`` whole. The whole is read again, so a change is
        checked as a file is, by its path."""

        data = self.write(value)
        for key, change in changes.items():
            if key == "pressure" and isinstance(change, Mapping):
                for face, part in change.items():
                    if face in _FACES and isinstance(part, Mapping):
                        data["pressure"][face] = {**data["pressure"][face], **part}
                    else:
                        data["pressure"][face] = part  # read() names it
            elif key == "distributions":
                data[key] = change  # spec 012: whole
            elif key in ("seismic", "application") and isinstance(change, Mapping):
                data[key] = {**data[key], **change}
            elif key == "point_loads" and isinstance(change, (list, tuple)):
                # a row given without the distribution of its magnitude has none (spec 012)
                data[key] = [{"distribution": None, **p} if isinstance(p, Mapping) else p for p in change]
            else:
                data[key] = change  # an unknown key or a group that is not an object: read() names it
        return self.read(data, path)


LOADS = LoadsSection()
register(LOADS)
