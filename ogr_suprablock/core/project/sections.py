# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The sections of the project model and the ``settings`` section (spec 001, RF-5, RF-6, RF-9,
RF-23, RF-24; plan, «El modelo es un valor inmutable … de secciones registradas»).

Each spec brings its own section: its key under ``model`` in the file, its default values, the
reading that checks every field and names it by its path, the writing, what stays out of the
fingerprint of the model, and the format version in which it appeared. Spec 001 brings
``settings``; spec 002 will bring the slope, 003 the joints, and so on. A section's value is
immutable.

The unit system is not a section: it is a field of the project, outside the fingerprint of the model
(decision 5 of the re-evaluation), and only the API knows its keys (OGR-CoreBlock 012 is imported at
the frontier, never here: RF-4).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping, Protocol

from ogr_suprablock.core.messages import TYPE_NAMES, FieldError, Term


class NonFinite:
    """A ``NaN`` or ``Infinity`` literal read from a non-strict JSON file, kept until a field
    rejects it by its path (RF-9)."""

    def __init__(self, literal: str) -> None:
        self.literal = literal

    def __repr__(self) -> str:
        return self.literal


# ------------------------------------------------------------ checking a field (RF-9)


def _type_name(value: Any) -> str:
    """What a value is, in words the window translates (a :class:`Term`)."""

    if isinstance(value, NonFinite):
        return value.literal
    if value is None:
        return "null"
    return Term(TYPE_NAMES.get(type(value), type(value).__name__))


def expect_object(data: Any, path: str, required: tuple[str, ...], optional: tuple[str, ...] = ()) -> dict:
    """``data`` as an object with exactly these keys: an unknown key or a missing one is an error
    that names it (decision 26: nothing is dropped in silence)."""

    if not isinstance(data, dict):
        raise FieldError("field.type", path, expected=Term(TYPE_NAMES[dict]), found=_type_name(data))
    for key in data:
        if key not in required and key not in optional:
            raise FieldError("field.unknown", f"{path}.{key}")
    for key in required:
        if key not in data:
            raise FieldError("field.missing", f"{path}.{key}")
    return data


def expect_bool(data: Any, path: str) -> bool:
    if not isinstance(data, bool):
        raise FieldError("field.type", path, expected=Term(TYPE_NAMES[bool]), found=_type_name(data))
    return data


def expect_text(data: Any, path: str) -> str:
    if not isinstance(data, str):
        raise FieldError("field.type", path, expected=Term(TYPE_NAMES[str]), found=_type_name(data))
    return data


def expect_number(data: Any, path: str) -> float:
    """A finite number (RF-7: the data of the model are never infinite or NaN)."""

    if isinstance(data, NonFinite) or (isinstance(data, float) and not math.isfinite(data)):
        raise FieldError("field.not_finite", path, found=_type_name(data))
    if isinstance(data, bool) or not isinstance(data, (int, float)):
        raise FieldError("field.type", path, expected=Term(TYPE_NAMES[float]), found=_type_name(data))
    return float(data)


def expect_choice(data: Any, path: str, allowed: tuple[str, ...]) -> str:
    text = expect_text(data, path)
    if text not in allowed:
        raise FieldError("field.choice", path, found=text, allowed=", ".join(allowed))
    return text


# ------------------------------------------------------------ the registry


class Section(Protocol):
    """What a spec gives for its part of the model."""

    key: str
    since: int  # the format version in which the section appeared

    def default(self) -> Any: ...

    def read(self, data: Any, path: str) -> Any: ...

    def write(self, value: Any) -> Any: ...

    def fingerprint_data(self, value: Any) -> Any:
        """The written value without what does not change a result (names, colours, display)."""
        ...


#: key → section, in the order the file writes them (the order of the work flow)
SECTIONS: dict[str, Section] = {}


def register(section: Section) -> None:
    SECTIONS[section.key] = section


def unregister(key: str) -> None:
    SECTIONS.pop(key, None)


# ------------------------------------------------------------ settings (RF-23, RF-24, RF-27)


@dataclass(frozen=True)
class Settings:
    """The project settings of spec 001: which registered analyses are active.

    The other pages of «Project Settings» bring their fields with their specs (004: design factor of
    safety and standard; 004 and 006: wedge and toppling; 005: orientation definition; 012:
    statistics)."""

    analyses: Mapping[str, bool]

    def __post_init__(self) -> None:
        object.__setattr__(self, "analyses", MappingProxyType(dict(self.analyses)))

    def active(self) -> tuple[str, ...]:
        return tuple(key for key, on in self.analyses.items() if on)


class SettingsSection:
    key = "settings"
    since = 1

    @staticmethod
    def _registered() -> tuple[str, ...]:
        from ogr_suprablock.core.project.compute import ANALYSES

        return tuple(ANALYSES)

    def default(self) -> Settings:
        return Settings({key: True for key in self._registered()})

    def read(self, data: Any, path: str) -> Settings:
        data = expect_object(data, path, ("analyses",))
        registered = self._registered()
        analyses = expect_object(data["analyses"], f"{path}.analyses", registered)
        values = {key: expect_bool(analyses[key], f"{path}.analyses.{key}") for key in registered}
        settings = Settings(values)
        check_settings(settings, path)
        return settings

    def write(self, value: Settings) -> dict:
        return {"analyses": dict(value.analyses)}

    def fingerprint_data(self, value: Settings) -> dict:
        return self.write(value)


def check_settings(settings: Settings, path: str = "model.settings") -> None:
    """RF-24: with any analysis registered, at least one must be active."""

    if settings.analyses and not settings.active():
        raise FieldError("settings.no_analysis", f"{path}.analyses")


SETTINGS = SettingsSection()
register(SETTINGS)

# The sections of the other specs register themselves when imported, after ``settings``, in the order
# of the work flow (spec 002: the slope; spec 003: the joints). Imported here so that whoever reads a project knows them all.
from ogr_suprablock.core.slope import section as _slope_section  # noqa: E402,F401  (registers «slope»)
from ogr_suprablock.core.joints import section as _joints_section  # noqa: E402,F401  (registers «joints»)
