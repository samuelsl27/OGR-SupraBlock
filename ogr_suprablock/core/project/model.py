# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The project model: an immutable value made of the registered sections (spec 001, RF-5, RF-6).

An edit makes a new value (:meth:`Project.with_section`, :meth:`Project.with_units`); the history
keeps the values (plan, «Deshacer por instantáneas del modelo inmutable»).
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping

from ogr_suprablock.core.messages import FieldError
from ogr_suprablock.core.project.sections import SECTIONS


@dataclass(frozen=True)
class Project:
    """``units``: the key of the unit system of OGR-CoreBlock 012 («metric_kpa»), for display
    only: every value of the sections is internal. ``sections``: key → immutable value, in the order
    of :data:`SECTIONS`."""

    units: str
    sections: Mapping[str, Any]

    def __post_init__(self) -> None:
        object.__setattr__(self, "sections", MappingProxyType(dict(self.sections)))

    def section(self, key: str) -> Any:
        return self.sections[key]

    def with_section(self, key: str, value: Any) -> "Project":
        return Project(self.units, {**self.sections, key: value})

    def with_units(self, units: str) -> "Project":
        return Project(units, self.sections)


def _merged(written: Any, stored: Any) -> Any:
    """``stored`` over ``written``: the keys of an object that ``stored`` lacks take those of ``written``, at any
    depth; anything else is ``stored``."""

    if isinstance(written, Mapping) and isinstance(stored, Mapping):
        return {**written, **{k: _merged(written.get(k), v) if k in written else v for k, v in stored.items()}}
    return stored


def default_project(units: str, user_defaults: Mapping[str, Any] | None = None) -> Project:
    """RF-5: every registered section with its default values, and the settings the user made the
    default (RF-26), when there are some and they are still valid.

    ``units`` is the default system the API gives (OGR-CoreBlock 012). ``user_defaults`` is what
    «Make current settings the default» stored: ``{"units": key, "settings": written settings}``.
    A stored value this version does not accept is ignored, not trusted (as ``ogr_ui`` does with
    its preferences)."""

    sections = {key: section.default() for key, section in SECTIONS.items()}
    if user_defaults:
        stored_units = user_defaults.get("units")
        if isinstance(stored_units, str):
            units = stored_units
        for key, data in user_defaults.items():
            if key in SECTIONS and key != "units":
                if isinstance(data, Mapping):  # the groups a stored default lacks keep their defaults, and so
                    # do the fields a group lacks, at any depth: an analysis registered later (spec 006) is active,
                    # and display options stored before two colours were added keep the rest (spec 018)
                    data = _merged(SECTIONS[key].write(sections[key]), data)
                try:
                    sections[key] = SECTIONS[key].read(data, f"defaults.{key}")
                except FieldError:
                    pass
    return Project(units, sections)


def user_defaults_of(project: Project, keys: tuple[str, ...] = ("settings",)) -> dict:
    """What «Make current settings the default» stores: the units and the written settings
    (RF-26). The data of the model (slope, joints…) are not settings and never stored."""

    return {"units": project.units, **{key: SECTIONS[key].write(project.section(key)) for key in keys}}
