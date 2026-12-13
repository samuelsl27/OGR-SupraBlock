# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Values between the internal units and those of a unit system, when asked (spec 017, RF-4; decision 7).

Every operation takes and gives internal units (kN, kPa, m, kN/m³, degrees); the conversion to the units of a project
is a call of its own, with the factors of OGR-CoreBlock 012 (the same the window shows with).
"""

from __future__ import annotations

from typing import Sequence

from ogr_coreblock.units import Quantity
from ogr_coreblock.units.convert import from_internal, to_internal

from ogr_suprablock.api import units as unit_systems
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import say

#: the directions of a conversion
DIRECTIONS = ("units", "internal")


def units_convert(workspace: Workspace, values: Sequence[float] | float, quantity: str, units: str | None = None,
                  to: str = "units", project_id: str | None = None) -> dict:
    """Convert ``values`` (a number or a list) of the ``quantity`` (length, area, volume, force, weight,
    force_per_length, stress, unit_weight, angle…) from internal units to those of the unit system ``units``
    (``to="units"``) or back (``to="internal"``). ``units``: metric_mpa, metric_kpa, metric_tonnes, imperial_tons,
    imperial_ksf or imperial_psf; left out, those of the project ``project_id``. Gives the values converted and the
    symbol of the unit of the system."""

    names = [q.name.lower() for q in Quantity]
    if not isinstance(quantity, str) or quantity.lower() not in names:
        raise ApiError(say("units.unknown_quantity", path="quantity", found=str(quantity), allowed=", ".join(names)))
    if to not in DIRECTIONS:
        raise ApiError(say("units.direction", path="to", found=str(to)))
    if units is None:
        if project_id is None:
            raise ApiError(say("api.argument_missing", operation="units_convert", argument="units"))
        units = workspace.get(project_id).project.units
    if units not in unit_systems.UNIT_KEYS:
        raise ApiError(say("field.choice", path="units", found=str(units), allowed=", ".join(unit_systems.UNIT_KEYS)))
    q = Quantity[quantity.upper()]
    system = unit_systems.system(units)
    single = isinstance(values, (int, float)) and not isinstance(values, bool)
    numbers = [float(values)] if single else [float(v) for v in values]
    convert = from_internal if to == "units" else to_internal
    out = [float(v) for v in convert(numbers, q, system)]
    return {"values": out[0] if single else out, "quantity": q.name.lower(), "units": units,
            "unit": system.symbol(q), "to": to}
