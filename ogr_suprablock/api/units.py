# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The frontier of the units (spec 001, RF-25; OGR-CoreBlock 012).

The project keeps internal values (m, kN, kPa, kN/m³, degrees) and the key of a unit system. Here,
and only here and in the window, a value is written in that system with the symbol of its unit; the
calculation layer never converts (decision 41). Decimals are the defaults of OGR-CoreBlock 012 until
spec 010 brings the user's (display options).
"""

from __future__ import annotations

from dataclasses import replace

from ogr_coreblock.units import DEFAULT_SYSTEM, Quantity, UnitSystem
from ogr_coreblock.units.convert import from_internal, to_internal

from ogr_suprablock.core.slope.model import AUTOMATIC_LENGTH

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


def short(value: float, quantity_name: str | Quantity, units: str) -> str:
    """An internal ``value`` written in the system ``units`` with six significant figures at most and no zeros after
    them, and its unit («25 ft», «82.021 ft»): for a datum the program sets, such as the automatic length (review
    R02-04, RF-2), and not for the numbers of the user, which take the decimals of the display."""

    q = quantity(quantity_name)
    chosen = system(units)
    converted = float(from_internal(float(value), q, chosen))
    return f"{float(f'{converted:.6g}'):g} {chosen.symbol(q)}"


def automatic_length(units: str) -> float:
    """The automatic slope length (m) of a project in the system ``units``: :data:`AUTOMATIC_LENGTH` of its unit of
    length, 25 m or 25 ft = 7.62 m (review R02-04, RF-1), with the factors of OGR-CoreBlock 012."""

    return float(to_internal(AUTOMATIC_LENGTH, Quantity.LENGTH, system(units)))


def fit_automatic_length(project):
    """``project`` with the automatic length of its unit system in its slope (review R02-04, RF-1); the same value when
    it already has it. The calculation layer does not convert units: the API calls this wherever the unit system of a
    project is chosen (a new project, a change of units, a file opened). A project written by the core without the API
    keeps the length it was given until it is opened through it."""

    if "slope" not in project.sections:
        return project
    slope = project.section("slope")
    length = automatic_length(project.units)
    if slope.automatic_length == length:
        return project
    return project.with_section("slope", replace(slope, automatic_length=length))


def length_change(before, after) -> tuple[str, str] | None:
    """(new, old) automatic length written, when the slope of ``after`` has the automatic length, it is not the one of
    ``before`` and the planar failure or the toppling, which take it, are active (review R02-04, RF-3, RF-4); None
    otherwise. The new one is written in the units of ``after``, the old one in those of ``before``, and in metres too
    when the unit of length is another one."""

    if "slope" not in after.sections or "settings" not in after.sections:
        return None
    old, new = before.section("slope").automatic_length, after.section("slope").automatic_length
    if old == new or not after.section("slope").face.use_default_length:
        return None
    if not any(key in after.section("settings").active() for key in ("planar", "toppling")):
        return None
    old_text = short(old, Quantity.LENGTH, before.units)
    if system(before.units).symbol(Quantity.LENGTH) != "m":
        old_text += f" ({short(old, Quantity.LENGTH, DEFAULT_SYSTEM.key)})"
    return short(new, Quantity.LENGTH, after.units), old_text
