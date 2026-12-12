# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The ``bench`` section of the project (spec 013, RF-21; plan, «Una sección `bench`», «Modelo de datos»)::

    {"persistence": {"active": false, "length": "persistence", "spacing": "large",
                     "joint_1": {"active": false, "mean": 25.0, "distribution": null},
                     "joint_2": {"active": false, "mean": 25.0, "distribution": null}, "position": 0.5},
     "design": {"active": false, "option": "bench_width", "bench_width": 7.0, "inter_ramp": 65.0, "cells": 20,
                "minimum": 45.0, "maximum": 90.0, "interval": 5.0, "threshold": 80.0, "swelling": 1.5,
                "repose": 38.0}}

Values internal (m, degrees, %). Its fingerprint of the section is empty: the persistence and the bench design change
a result only in a probabilistic analysis, and then they enter the entry ``probabilistic`` of the fingerprint of the
model (``probabilistic.variables.fingerprint_data``), so a deterministic result never goes out of date because of
them. The section appeared in format version 13: a file of an earlier version takes the default (``fileformat``).
"""

from __future__ import annotations

from typing import Any

from ogr_suprablock.core.bench.model import LENGTHS, OPTIONS, SPACINGS, Bench, Design, JointLength, Persistence, \
    check_bench
from ogr_suprablock.core.probabilistic.distribution import read_optional, write_optional
from ogr_suprablock.core.project.sections import expect_bool, expect_choice, expect_number, expect_object, \
    expect_whole, register

_JOINT = ("active", "mean", "distribution")
_PERSISTENCE = ("active", "length", "spacing", "joint_1", "joint_2", "position")
_DESIGN = ("active", "option", "bench_width", "inter_ramp", "cells", "minimum", "maximum", "interval", "threshold",
           "swelling", "repose")


def _read_joint(data: Any, path: str) -> JointLength:
    given = expect_object(data, path, _JOINT)
    return JointLength(expect_bool(given["active"], f"{path}.active"), expect_number(given["mean"], f"{path}.mean"),
                       read_optional(given["distribution"], f"{path}.distribution"))


def _write_joint(joint: JointLength) -> dict:
    return {"active": bool(joint.active), "mean": float(joint.mean), "distribution": write_optional(joint.distribution)}


def read_persistence(data: Any, path: str) -> Persistence:
    given = expect_object(data, path, _PERSISTENCE)
    return Persistence(expect_bool(given["active"], f"{path}.active"),
                       expect_choice(given["length"], f"{path}.length", LENGTHS),
                       expect_choice(given["spacing"], f"{path}.spacing", SPACINGS),
                       _read_joint(given["joint_1"], f"{path}.joint_1"),
                       _read_joint(given["joint_2"], f"{path}.joint_2"),
                       expect_number(given["position"], f"{path}.position"))


def write_persistence(value: Persistence) -> dict:
    return {"active": bool(value.active), "length": value.length, "spacing": value.spacing,
            "joint_1": _write_joint(value.joint_1), "joint_2": _write_joint(value.joint_2),
            "position": float(value.position)}


def read_design(data: Any, path: str) -> Design:
    given = expect_object(data, path, _DESIGN)
    numbers = {key: expect_number(given[key], f"{path}.{key}")
               for key in ("bench_width", "inter_ramp", "minimum", "maximum", "interval", "threshold", "swelling",
                           "repose")}
    return Design(expect_bool(given["active"], f"{path}.active"), expect_choice(given["option"], f"{path}.option",
                                                                                OPTIONS),
                  cells=expect_whole(given["cells"], f"{path}.cells"), **numbers)


def write_design(value: Design) -> dict:
    return {"active": bool(value.active), "option": value.option, "bench_width": float(value.bench_width),
            "inter_ramp": float(value.inter_ramp), "cells": int(value.cells), "minimum": float(value.minimum),
            "maximum": float(value.maximum), "interval": float(value.interval), "threshold": float(value.threshold),
            "swelling": float(value.swelling), "repose": float(value.repose)}


class BenchSection:
    key = "bench"
    since = 13

    def default(self) -> Bench:
        return Bench()

    def read(self, data: Any, path: str) -> Bench:
        given = expect_object(data, path, ("persistence", "design"))
        bench = Bench(read_persistence(given["persistence"], f"{path}.persistence"),
                      read_design(given["design"], f"{path}.design"))
        check_bench(bench, path)
        return bench

    def write(self, value: Bench) -> dict:
        return {"persistence": write_persistence(value.persistence), "design": write_design(value.design)}

    def fingerprint_data(self, value: Bench) -> dict:
        return {}


BENCH = BenchSection()
register(BENCH)
