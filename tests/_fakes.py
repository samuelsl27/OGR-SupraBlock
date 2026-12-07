# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Analyses that exist only in the tests of spec 001 (plan, «Estrategia de tests»): spec 001
registers none, and its host of the calculation is proved with these. Each test registers them in a
``with`` and leaves the registry as it found it (rule 5)."""

from __future__ import annotations

from contextlib import contextmanager

from ogr_suprablock.core.project import compute
from ogr_suprablock.core.project.compute import Analysis, CalculationCancelled

#: units every core test accepts (the API gives the real ones, from OGR-CoreBlock 012)
UNIT_KEYS = ("metric_mpa", "metric_kpa", "metric_tonnes", "imperial_tons", "imperial_ksf", "imperial_psf")

CALLS: list[str] = []
#: called at every step of the long analysis (a test that cancels it puts its Cancel here)
ON_STEP: list = []


def _counting(key: str):
    def run(project, cancelled, progress):
        CALLS.append(key)
        return {"fs": 1.25, "stable": float("inf"), "key": key}
    return run


def _failing(project, cancelled, progress):
    CALLS.append("broken")
    raise ValueError("the block is empty")


def _long(project, cancelled, progress):
    CALLS.append("long")
    for step in range(1000):
        if cancelled():
            raise CalculationCancelled()
        for hook in ON_STEP:
            hook()
        if progress:
            progress(step, 1000)
    return {"fs": 2.0}


WEDGE = Analysis("wedge", "Wedge", _counting("wedge"))
PLANAR = Analysis("planar", "Planar", _counting("planar"))
BROKEN = Analysis("broken", "Broken", _failing)
LONG = Analysis("long", "Long", _long, may_be_long=True)


@contextmanager
def analyses(*registered: Analysis):
    before = dict(compute.ANALYSES)
    compute.ANALYSES.clear()
    for analysis in registered:
        compute.register(analysis)
    CALLS.clear()
    try:
        yield
    finally:
        compute.ANALYSES.clear()
        compute.ANALYSES.update(before)
        CALLS.clear()
        ON_STEP.clear()
