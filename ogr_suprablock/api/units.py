# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The frontier of the units (spec 001, RF-25; OGR-CoreBlock 012).

The project keeps internal values (m, kN, kPa, kN/m³, degrees) and the key of a unit system. Here,
and only here and in the window, a value is written in that system with the symbol of its unit; the
calculation layer never converts (decision 41). Decimals are the defaults of OGR-CoreBlock 012 until
spec 010 brings the user's (display options).
"""

from __future__ import annotations

from ogr_coreblock.units import DEFAULT_SYSTEM, Quantity, UnitSystem

#: the keys a project file may name, in the order of the dialog of the reference programs
UNIT_KEYS: tuple[str, ...] = tuple(system.key for system in UnitSystem)
DEFAULT_UNITS: str = DEFAULT_SYSTEM.key
#: the quantities the Units page lists, with their English names (texts of the interface); the
#: others have the unit of one of these or none
LISTED: dict[Quantity, str] = {
    Quantity.LENGTH: "Length",
    Quantity.FORCE: "Force",
    Quantity.FORCE_PER_LENGTH: "Force per length",
    Quantity.STRESS: "Stress",
    Quantity.UNIT_WEIGHT: "Unit weight",
    Quantity.AREA: "Area",
    Quantity.VOLUME: "Volume",
}


def system(key: str) -> UnitSystem:
    for candidate in UnitSystem:
        if candidate.key == key:
            return candidate
    raise KeyError(f"no unit system «{key}»")


def quantity(name: str | Quantity) -> Quantity:
    return name if isinstance(name, Quantity) else Quantity[name.upper()]


def write(value: float, quantity_name: str | Quantity, units: str, decimals=None) -> str:
    """An internal ``value`` written in the system ``units`` with its unit («49.21 ft»)."""

    return system(units).format(value, quantity(quantity_name), decimals)


def label(units: str) -> str:
    """The English name of a system («Metric, stress as kPa»), which the window translates."""

    return system(units).label


def unit_list(units: str) -> list[tuple[str, str]]:
    """(English name of the quantity, symbol) of each listed quantity: what the Units page shows
    under the choice of system."""

    chosen = system(units)
    return [(name, chosen.symbol(q)) for q, name in LISTED.items()]
