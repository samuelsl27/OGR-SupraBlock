# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The ``slope`` section of the project (spec 002, RF-8, RF-21; plan, «Una sección `slope`»).

Written in the order of the dialog, in internal units::

    {"origin": [x, y, z],
     "face": {"dip", "dip_direction", "height", "overhanging", "use_default_length", "length"},
     "upper_face": {"dip", "dip_direction", "use_default_bench_width", "bench_width"},
     "base": {"inclination"},
     "tension_crack": {"exists", "dip", "dip_direction", "distance", "use_minimum_area", "minimum_area"},
     "material": {"unit_weight", "rock_friction_angle", "rock_cohesion", "rock_tensile_strength"},
     "distributions": {...},
     "automatic_length": 25.0,
     "crack_statistics": {"method", "fisher_option", "fisher"}}

``automatic_length`` is the slope length with an automatic length, 25 units of length of the project in metres (review
R02-04, RF-1; format 22): the API sets it from the unit system, and a change does not give it. ``crack_statistics``: how
the orientation of the crack varies in a probabilistic analysis (review R02-25, RF-1; format 29).

The fingerprint of the model leaves out what no result uses: the length or the bench width when
they are automatic, the crack when there is none and its minimum area when it is not used (plan, «La
huella del modelo deja fuera lo inactivo»). The section appeared in format version 2: a file of
version 1 takes the defaults (``fileformat``).
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any, Mapping

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.probabilistic.distribution import read_distributions, write_distributions
from ogr_suprablock.core.project.sections import expect_bool, expect_number, expect_object, expect_text, register
from ogr_suprablock.core.slope.model import DISTRIBUTED, FIELDS, GROUP_TYPES, GROUPS, CrackStatistics, Slope, check_slope


class SlopeSection:
    key = "slope"
    since = 2

    def default(self) -> Slope:
        return Slope()

    # -------------------------------------------------------- reading (RF-16, RF-21)

    def read(self, data: Any, path: str) -> Slope:
        data = expect_object(data, path, ("origin",) + GROUPS + ("distributions", "automatic_length",
                                                               "crack_statistics"))
        origin = data["origin"]
        if not isinstance(origin, list) or len(origin) != 3:
            raise FieldError("field.count", f"{path}.origin", count=3,
                             found=len(origin) if isinstance(origin, list) else type(origin).__name__)
        values: dict[str, Any] = {
            "origin": tuple(expect_number(v, f"{path}.origin[{i}]") for i, v in enumerate(origin))}
        for group in GROUPS:
            names = tuple(f.name for f in FIELDS[group])
            given = expect_object(data[group], f"{path}.{group}", names)
            read = {}
            for f in FIELDS[group]:
                where = f"{path}.{group}.{f.name}"
                read[f.name] = expect_bool(given[f.name], where) if f.kind == "bool" else \
                    expect_number(given[f.name], where)
            values[group] = GROUP_TYPES[group](**read)
        # spec 012, RF-2: the distributions of the data that take one
        values["distributions"] = read_distributions(data["distributions"], f"{path}.distributions", DISTRIBUTED)
        values["automatic_length"] = expect_number(data["automatic_length"], f"{path}.automatic_length")  # R02-04
        where = f"{path}.crack_statistics"  # review R02-25, RF-1
        given = expect_object(data["crack_statistics"], where, ("method", "fisher_option", "fisher"))
        values["crack_statistics"] = CrackStatistics(
            expect_text(given["method"], f"{where}.method"), expect_text(given["fisher_option"], f"{where}.fisher_option"),
            None if given["fisher"] is None else expect_number(given["fisher"], f"{where}.fisher"))
        slope = Slope(**values)
        check_slope(slope, path)
        return slope

    # -------------------------------------------------------- writing

    def write(self, value: Slope) -> dict:
        written: dict[str, Any] = {"origin": [float(v) for v in value.origin]}
        for group in GROUPS:
            values = getattr(value, group)
            written[group] = {f.name: (bool if f.kind == "bool" else float)(getattr(values, f.name))
                              for f in FIELDS[group]}
        written["distributions"] = write_distributions(value.distributions)
        written["automatic_length"] = float(value.automatic_length)  # review R02-04, RF-1
        found = value.crack_statistics
        written["crack_statistics"] = {"method": found.method, "fisher_option": found.fisher_option,
                                       "fisher": None if found.fisher is None else float(found.fisher)}
        return written

    def fingerprint_data(self, value: Slope) -> dict:
        data = self.write(value)
        del data["distributions"]  # spec 012: the fingerprint of the model takes them when probabilistic
        del data["crack_statistics"]  # review R02-25: the probabilistic one takes it
        del data["automatic_length"]  # review R02-04: only with the box, in the length below
        # spec 018: the intact rock only with the block flexure (``flexure_fingerprint_data``)
        data["material"] = {"unit_weight": data["material"]["unit_weight"]}
        if value.face.use_default_length:
            # review R01-25, RF-2: the automatic length is 25 m since then, no longer per metre; the fingerprint says
            # it, so that a result of an earlier version is out of date. Review R02-04, RF-1: 25 units of the project
            # (still 25 m, the same fingerprint, in a metric one)
            data["face"]["length"] = {"automatic": float(value.automatic_length)}
        if value.upper_face.use_default_bench_width:
            del data["upper_face"]["bench_width"]
        if not value.tension_crack.exists:
            data["tension_crack"] = {"exists": False}
        elif not value.tension_crack.use_minimum_area:
            del data["tension_crack"]["minimum_area"]
        return data

    # -------------------------------------------------------- a change (RF-22)

    def merged(self, value: Slope, changes: Mapping[str, Any], path: str = "slope") -> Slope:
        """``value`` with ``changes``: ``origin`` (three numbers), any group given in part
        (``{"face": {"dip": 70}}``), ``crack_statistics`` too, and ``distributions`` whole (spec 012). The whole is read again, so a change is
        checked as a file is, by its path."""

        if "automatic_length" in changes:
            # review R02-04, RF-1: it follows the unit system of the project
            raise FieldError("slope.automatic_length_given", f"{path}.automatic_length")
        data = self.write(value)
        for key, change in changes.items():
            if key == "origin":
                data["origin"] = list(change) if isinstance(change, (list, tuple)) else change
            elif key in (*GROUPS, "crack_statistics") and isinstance(change, Mapping):
                data[key] = {**data[key], **change}
            else:
                data[key] = change  # an unknown key or a group that is not an object: read() names it
        return self.read(data, path)


def with_group(slope: Slope, group: str, **values) -> Slope:
    """``slope`` with some values of one group changed (no check: :func:`check_slope` does it)."""

    return replace(slope, **{group: replace(getattr(slope, group), **values)})


SLOPE = SlopeSection()
register(SLOPE)
