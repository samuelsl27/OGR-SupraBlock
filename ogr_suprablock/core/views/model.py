# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the project keeps of its views (spec 010, RF-10, RF-13, RF-23, RF-30; decision 4): the columns shown of each
failure, the named filters, the filter applied and the display options.

None of it changes a result: the section leaves it all out of the fingerprint of the model. The display options are
plain values (numbers, booleans, colours ``#rrggbb``, choices) checked here by their path; the decimals have the keys
and the defaults of ``Decimals`` of OGR-CoreBlock 012 (this layer does not import the units: a test checks they are
the same), the contours what ``ContourSettings.to_dict`` of OGR-GUI writes, and the options of the stereonet what
``StereonetOptions.to_dict`` of OGR-CoreBlock 014 writes; the window reads those two.
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

from ogr_suprablock.core.messages import TYPE_NAMES, FieldError, Term
from ogr_suprablock.core.views.columns import ANALYSES, COLUMNS, default_columns
from ogr_suprablock.core.views.filters import NamedFilter, QuickFilter, check_names

#: the decimals of each quantity (RF-23): the keys and defaults of ``Decimals`` of OGR-CoreBlock 012
DECIMALS: dict[str, int] = {"length": 2, "coordinate": 2, "area": 2, "volume": 2, "force": 2, "weight": 2,
                            "force_per_length": 2, "stress": 2, "unit_weight": 2, "angle": 2, "safety_factor": 3,
                            "scale": 2, "dimensionless": 2, "chart": 4}
#: the colours (RF-6, RF-18, RF-20, RF-23; decision 11), in the order of the dialog
COLOURS: dict[str, str] = {
    "slope": "#ffebcd", "plane": "#ffb266", "block": "#ff8c00", "phreatic_surface": "#3333ff",
    "ponded_water": "#03fce7", "loads": "#ff0000", "water_force": "#00a0b0", "seismic_force": "#a0a000",
    "external_force": "#e0559a", "shotcrete": "#c0c0c0", "selection": "#ffe066",
    "toppling_stable": "#8bb946", "toppling_toppling": "#7d9ec0", "toppling_sliding": "#ffd700",
    # spec 018, RF-12: the modes of the block flexure toppling (the reference: flexural toppling grey, shear dark grey)
    "toppling_flexural": "#a9a9a9", "toppling_shearing": "#606060",
    "stereo_face": "#d81b60", "stereo_upper_face": "#00838f", "stereo_wedge": "#2e7d32", "stereo_planar": "#1565c0",
    "stereo_toppling": "#6a1b9a",
}
#: the rest of the options: group → field → (default, kind, low, high)
OPTIONS: dict[str, dict[str, tuple]] = {
    # R02-28, RF-3: the wireframe and the width of the edges (px), with the names, limits and defaults of
    # ``View3DOptions`` of OGR-CoreBlock (a test checks they are the same)
    "view3d": {"slope_opacity": (0.3, "number", 0.0, 1.0), "edges": (True, "bool"),
               "wireframe": (False, "bool"), "edge_width": (1.5, "number", 1.0, 10.0),
               "ponded_water": (True, "bool"), "phreatic_surface": (True, "bool"),
               "water_contours": (False, "bool"), "toppling_slope": (False, "bool")},
    "view2d": {"water_forces": (True, "bool"), "seismic_force": (True, "bool"), "external_forces": (True, "bool"),
               "driving_normal": (True, "bool"), "force_scale": (1.0, "number", 0.1, 10.0),
               "dimensions": (True, "bool"), "fill_water": (True, "bool"), "thrust_line": (True, "bool"),
               "thrust_width": (3.0, "number", 1.0, 10.0)},
    # spec 012, RF-15: the probability of failure in the titles as a percentage (the reference: «Show probability of
    # failure as percentage»)
    # R02-11, RF-3: the force diagram of each bolt on it, in the 3D view and in the section
    "results": {"probability_percent": (False, "bool"), "force_diagrams": (False, "bool")},
}
DATA_TIPS = ("none", "min", "max")
_COLOUR = re.compile(r"^#[0-9a-fA-F]{6}$")


def freeze(value: Any) -> Any:
    """An immutable copy of a JSON-like value (the project is an immutable value)."""

    if isinstance(value, Mapping):
        return MappingProxyType({k: freeze(v) for k, v in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(freeze(v) for v in value)
    return value


def thaw(value: Any) -> Any:
    """The plain JSON value of :func:`freeze`."""

    if isinstance(value, Mapping):
        return {k: thaw(v) for k, v in value.items()}
    if isinstance(value, tuple):
        return [thaw(v) for v in value]
    return value


def default_display() -> dict:
    out: dict[str, Any] = {"decimals": dict(DECIMALS), "colours": dict(COLOURS)}
    for group, fields_ in OPTIONS.items():
        out[group] = {name: spec[0] for name, spec in fields_.items()}
    out["contours"] = {}
    out["stereonet"] = {"kinematic_limits": False, "options": {}}
    out["data_tips"] = "max"
    return out


def _type(path: str, expected: type, found: Any) -> FieldError:
    return FieldError("field.type", path, expected=Term(TYPE_NAMES[expected]),
                      found=Term(TYPE_NAMES.get(type(found), type(found).__name__)) if found is not None else "null")


def _keys(data: Any, path: str, keys) -> dict:
    if not isinstance(data, Mapping):
        raise _type(path, dict, data)
    for key in data:
        if key not in keys:
            raise FieldError("field.unknown", f"{path}.{key}")
    for key in keys:
        if key not in data:
            raise FieldError("field.missing", f"{path}.{key}")
    return dict(data)


def _plain(data: Any, path: str) -> Any:
    """A JSON value of numbers, texts, booleans, lists and objects (what another piece wrote)."""

    if isinstance(data, Mapping):
        return {str(k): _plain(v, f"{path}.{k}") for k, v in data.items()}
    if isinstance(data, (list, tuple)):
        return [_plain(v, f"{path}[{i}]") for i, v in enumerate(data)]
    if data is None or isinstance(data, (bool, int, float, str)):
        return data
    raise FieldError("field.type", path, expected=Term(TYPE_NAMES[dict]), found=type(data).__name__)


def read_display(data: Any, path: str) -> dict:
    """The display options of ``data``, every field checked by its path (RF-23)."""

    data = _keys(data, path, ("decimals", "colours", *OPTIONS, "contours", "stereonet", "data_tips"))
    out: dict[str, Any] = {}
    decimals = _keys(data["decimals"], f"{path}.decimals", DECIMALS)
    for key, found in decimals.items():
        if isinstance(found, bool) or not isinstance(found, int):
            raise _type(f"{path}.decimals.{key}", int, found)
        if not 0 <= found <= 8:
            raise FieldError("field.between", f"{path}.decimals.{key}", low=0, high=8, found=found)
    out["decimals"] = {key: decimals[key] for key in DECIMALS}
    colours = _keys(data["colours"], f"{path}.colours", COLOURS)
    for key, found in colours.items():
        if not isinstance(found, str) or not _COLOUR.match(found):
            raise FieldError("field.colour", f"{path}.colours.{key}", found=str(found))
    out["colours"] = {key: colours[key].lower() for key in COLOURS}
    for group, fields_ in OPTIONS.items():
        given = _keys(data[group], f"{path}.{group}", fields_)
        out[group] = {}
        for name, spec in fields_.items():
            where, found = f"{path}.{group}.{name}", given[name]
            if spec[1] == "bool":
                if not isinstance(found, bool):
                    raise _type(where, bool, found)
            else:
                if isinstance(found, bool) or not isinstance(found, (int, float)):
                    raise _type(where, float, found)
                if not spec[2] <= found <= spec[3]:
                    raise FieldError("field.between", where, low=spec[2], high=spec[3], found=found)
                found = float(found)
            out[group][name] = found
    if not isinstance(data["contours"], Mapping):
        raise _type(f"{path}.contours", dict, data["contours"])
    out["contours"] = _plain(data["contours"], f"{path}.contours")
    stereonet = _keys(data["stereonet"], f"{path}.stereonet", ("kinematic_limits", "options"))
    if not isinstance(stereonet["kinematic_limits"], bool):
        raise _type(f"{path}.stereonet.kinematic_limits", bool, stereonet["kinematic_limits"])
    if not isinstance(stereonet["options"], Mapping):
        raise _type(f"{path}.stereonet.options", dict, stereonet["options"])
    out["stereonet"] = {"kinematic_limits": stereonet["kinematic_limits"],
                        "options": _plain(stereonet["options"], f"{path}.stereonet.options")}
    if data["data_tips"] not in DATA_TIPS:
        raise FieldError("field.choice", f"{path}.data_tips", found=str(data["data_tips"]),
                         allowed=", ".join(DATA_TIPS))
    out["data_tips"] = data["data_tips"]
    return out


@dataclass(frozen=True)
class Views:
    """``columns``: failure → the keys of its columns shown, in their order; ``filters``: the named filters;
    ``applied``: the name of the filter applied ("" none); ``quick``: the quick filter applied (then ``applied`` is
    ""); ``display``: the display options (frozen)."""

    columns: Mapping[str, tuple[str, ...]] = field(
        default_factory=lambda: MappingProxyType({a: default_columns(a) for a in ANALYSES}))
    filters: tuple[NamedFilter, ...] = ()
    applied: str = ""
    quick: QuickFilter | None = None
    display: Mapping[str, Any] = field(default_factory=lambda: freeze(default_display()))

    def __post_init__(self) -> None:
        object.__setattr__(self, "columns", MappingProxyType({k: tuple(v) for k, v in dict(self.columns).items()}))
        object.__setattr__(self, "filters", tuple(self.filters))
        if not isinstance(self.display, MappingProxyType):
            object.__setattr__(self, "display", freeze(self.display))

    def filter(self, name: str) -> NamedFilter | None:
        return next((f for f in self.filters if f.name == name), None)

    def active_filter(self):
        """The filter applied: the quick one, a named one, or None (RF-13)."""

        if self.quick is not None and not self.quick.is_empty():
            return self.quick
        return self.filter(self.applied) if self.applied else None

    def option(self, group: str, name: str) -> Any:
        return self.display[group][name]

    def colour(self, key: str) -> str:
        return self.display["colours"][key]


def check_views(views: Views, path: str = "model.views") -> None:
    """Every column named exists and each failure shows one at least; the filters have different names; the filter
    applied exists (RF-10, RF-13)."""

    for analysis in ANALYSES:
        keys = views.columns.get(analysis, ())
        if not keys:
            raise FieldError("views.no_columns", f"{path}.columns.{analysis}")
        known = {c.key for c in COLUMNS[analysis]}
        for i, key in enumerate(keys):
            if key not in known:
                raise FieldError("views.unknown_column", f"{path}.columns.{analysis}[{i}]", analysis=analysis,
                                 found=key)
    check_names(views.filters, f"{path}.filters")
    if views.applied and views.filter(views.applied) is None:
        raise FieldError("views.no_filter", f"{path}.applied", name=views.applied)
    read_display(thaw(views.display), f"{path}.display")


def display_copy(views: Views) -> dict:
    """A plain, mutable copy of the display options."""

    return copy.deepcopy(thaw(views.display))
