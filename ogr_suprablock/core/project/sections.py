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

from ogr_coreblock.design import FACTOR_SLOTS, FACTORS, NONE, STANDARDS, DesignStandard

from ogr_suprablock.core.messages import TYPE_NAMES, FieldError, Term
from ogr_suprablock.core.planar.geometry import ORIENTATIONS, TRUE_DIP
from ogr_suprablock.core.toppling.geometry import BLOCK, EQUAL_AREA, GENERATIONS, TOPPLING_MODELS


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


def expect_whole(data: Any, path: str) -> int:
    """A whole number (a JSON integer, or a number with no fraction)."""

    if isinstance(data, bool) or isinstance(data, NonFinite) or not isinstance(data, (int, float)):
        raise FieldError("field.type", path, expected=Term(TYPE_NAMES[int]), found=_type_name(data))
    if isinstance(data, float) and not (math.isfinite(data) and data == int(data)):
        raise FieldError("field.type", path, expected=Term(TYPE_NAMES[int]), found=f"{data:g}")
    return int(data)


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

    # A section may also say ``results_independent = True``: it changes no result at all and stays out of the
    # fingerprint of the model, not even as an empty entry (spec 016, decision 5: the project summary and the options
    # of the report, added in format 15, leave the results of a file of version 14 current).


#: key → section, in the order the file writes them (the order of the work flow)
SECTIONS: dict[str, Section] = {}


def register(section: Section) -> None:
    """Register ``section``, kept in the order of the format versions in which the sections appeared (the order
    of the work flow), whatever module is imported first (the sections import this registry and it imports them
    back: the first one imported finishes registering last; spec 007)."""

    SECTIONS[section.key] = section
    items = sorted(SECTIONS.items(), key=lambda item: item[1].since)
    SECTIONS.clear()
    SECTIONS.update(items)


def unregister(key: str) -> None:
    SECTIONS.pop(key, None)


# ------------------------------------------------------------ settings (RF-23, RF-24, RF-27; specs 004 to 006)

#: the English names of the predefined design standards of OGR-CoreBlock 009 (texts of the interface, by their keys):
#: the report says them (spec 016) and so does a message about a standard (review R01-25, RF-3)
STANDARD_NAMES: dict[str, str] = {
    "none": "No standard", "eurocode_7_da1_c1": "Eurocode 7, Design Approach 1, Combination 1",
    "eurocode_7_da1_c2": "Eurocode 7, Design Approach 1, Combination 2",
    "eurocode_7_da2": "Eurocode 7, Design Approach 2", "eurocode_7_da3": "Eurocode 7, Design Approach 3",
    # the short name of OGR-CoreBlock's editor (its v0.1.17; review R01-20, RF-1)
    "bs_8006_1_2010_section_7": "BS 8006-1:2010, reinforced slopes",
}


def standard_name(standard):
    """The name a message gives ``standard``: a :class:`Term` (translated) for a predefined one, its own name for
    one of the user."""

    from ogr_suprablock.core.messages import Term

    if standard.predefined and standard.name in STANDARD_NAMES:
        return Term(STANDARD_NAMES[standard.name])
    return standard.name


#: the shapes of the block of the wedge analysis (spec 004, RF-1)
BLOCK_SHAPES = ("wedge", "basal_joint")
#: the sampling methods of a probabilistic analysis (spec 012, RF-1; OGR-CoreBlock 010, ``SamplingMethod``)
LATIN_HYPERCUBE, MONTE_CARLO = "latin_hypercube", "monte_carlo"
SAMPLINGS = (LATIN_HYPERCUBE, MONTE_CARLO)
#: the samples of a probabilistic analysis: by default and at most (spec 012, RF-1)
DEFAULT_SAMPLES, MOST_SAMPLES = 1000, 1_000_000
#: the constant seed by default: that of the reference programs (OGR-CoreBlock 010, ``DEFAULT_SEED``)
DEFAULT_SEED = 10116


@dataclass(frozen=True)
class Settings:
    """The project settings: which registered analyses are active (spec 001); the design factor of
    safety, the design standard of OGR-CoreBlock 009 (with the standards of the user, kept so that the
    editor does not lose them) and the shape of the wedge (spec 004, RF-1, RF-16, RF-17); the orientation
    definition of the planar failure, ``"true_dip"`` or ``"apparent_dip"`` (spec 005, RF-17); the generation of
    the toppling blocks, ``"equal_area"`` or ``"goodman_bray"`` (spec 006, RF-1); the toppling model, ``"block"`` or
    ``"block_flexure"`` (spec 018, RF-1); whether the bolts anchored inside
    the toppling blocks act as a force couple (spec 009, RF-14); the statistics of spec 012 (RF-1, RF-9): whether the
    analysis is probabilistic, the sampling method, the number of samples, and the seed, constant (``seed``) or taken
    from the clock at each calculation; whether the angle of Barton-Bandis is limited to 70° (R01-04, RF-1: Barton and
    Choubey 1977; Hoek 2007, ch. 4), ticked by default; and whether the bolts give the toppling their tensile capacity
    alone, to compare with the program of reference (R02-15, RF-4), not ticked by default."""

    analyses: Mapping[str, bool]
    design_fs: float = 1.0
    design_standard: DesignStandard = NONE
    user_standards: tuple[DesignStandard, ...] = ()
    block_shape: str = "wedge"
    socket_wedges: bool = False
    orientation_definition: str = TRUE_DIP
    block_generation: str = EQUAL_AREA
    bolt_force_couple: bool = False
    probabilistic: bool = False
    sampling: str = LATIN_HYPERCUBE
    samples: int = DEFAULT_SAMPLES
    constant_seed: bool = True
    seed: int = DEFAULT_SEED
    toppling_model: str = BLOCK
    barton_bandis_limit: bool = True
    bolt_tension_only: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "analyses", MappingProxyType(dict(self.analyses)))
        object.__setattr__(self, "user_standards", tuple(self.user_standards))

    def active(self) -> tuple[str, ...]:
        return tuple(key for key, on in self.analyses.items() if on)


def _standard(data: Any, path: str, predefined_allowed: bool = True) -> DesignStandard:
    """A design standard as the file writes it: a predefined one must be the one of OGR-CoreBlock 009 of
    its name, factor by factor; one of the user, fifteen factors its constructor accepts."""

    fields = ("name", "predefined", "factors") if predefined_allowed else ("name", "factors")
    data = expect_object(data, path, fields)
    name = expect_text(data["name"], f"{path}.name")
    predefined = expect_bool(data["predefined"], f"{path}.predefined") if predefined_allowed else False
    factors = data["factors"]
    if not isinstance(factors, list) or len(factors) != FACTOR_SLOTS:
        raise FieldError("field.count", f"{path}.factors", count=FACTOR_SLOTS,
                         found=len(factors) if isinstance(factors, list) else _type_name(factors))
    values = tuple(expect_number(v, f"{path}.factors[{i}]") for i, v in enumerate(factors))
    if predefined:
        if name not in STANDARDS:
            raise FieldError("field.choice", f"{path}.name", found=name, allowed=", ".join(STANDARDS))
        if values != STANDARDS[name].factors:
            raise FieldError("settings.standard_changed", f"{path}.factors", name=name)
        return STANDARDS[name]
    bad = DesignStandard.invalid_factor(values)
    if bad is not None:
        slot = next(i for i, info in enumerate(FACTORS) if info.key == bad)
        raise FieldError("settings.factor_invalid", f"{path}.factors[{slot}]", found=f"{values[slot]:g}")
    if not name.strip():
        raise FieldError("settings.standard_name", f"{path}.name")
    return DesignStandard(name, values)


def _write_standard(standard: DesignStandard, predefined_field: bool = True) -> dict:
    data = {"name": standard.name}
    if predefined_field:
        data["predefined"] = bool(standard.predefined)
    data["factors"] = [float(v) for v in standard.factors]
    return data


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
        data = expect_object(data, path, ("analyses", "design", "wedge", "planar", "toppling", "statistics",
                                          "strength"))
        registered = self._registered()
        analyses = expect_object(data["analyses"], f"{path}.analyses", registered)
        values = {key: expect_bool(analyses[key], f"{path}.analyses.{key}") for key in registered}
        design = expect_object(data["design"], f"{path}.design", ("factor_of_safety", "standard", "user_standards"))
        design_fs = expect_number(design["factor_of_safety"], f"{path}.design.factor_of_safety")
        standard = _standard(design["standard"], f"{path}.design.standard")
        users = design["user_standards"]
        if not isinstance(users, list):
            raise FieldError("field.type", f"{path}.design.user_standards", expected=Term(TYPE_NAMES[list]),
                             found=_type_name(users))
        user_standards = tuple(_standard(item, f"{path}.design.user_standards[{i}]", False)
                               for i, item in enumerate(users))
        wedge = expect_object(data["wedge"], f"{path}.wedge", ("block_shape", "socket_wedges"))
        planar = expect_object(data["planar"], f"{path}.planar", ("orientation_definition",))
        toppling = expect_object(data["toppling"], f"{path}.toppling",
                                 ("block_generation", "toppling_model", "bolt_force_couple",
                                  "bolt_tension_only"))
        strength = expect_object(data["strength"], f"{path}.strength", ("barton_bandis_limit",))  # R01-04
        settings = Settings(values, design_fs, standard, user_standards,
                            expect_choice(wedge["block_shape"], f"{path}.wedge.block_shape", BLOCK_SHAPES),
                            expect_bool(wedge["socket_wedges"], f"{path}.wedge.socket_wedges"),
                            expect_choice(planar["orientation_definition"], f"{path}.planar.orientation_definition",
                                          ORIENTATIONS),
                            expect_choice(toppling["block_generation"], f"{path}.toppling.block_generation",
                                          GENERATIONS),
                            expect_bool(toppling["bolt_force_couple"], f"{path}.toppling.bolt_force_couple"),
                            *_statistics(data["statistics"], f"{path}.statistics"),
                            # spec 018, RF-1
                            expect_choice(toppling["toppling_model"], f"{path}.toppling.toppling_model",
                                          TOPPLING_MODELS),
                            # R01-04, RF-5
                            expect_bool(strength["barton_bandis_limit"], f"{path}.strength.barton_bandis_limit"),
                            # R02-15, RF-4
                            expect_bool(toppling["bolt_tension_only"], f"{path}.toppling.bolt_tension_only"))
        check_settings(settings, path)
        return settings

    def write(self, value: Settings) -> dict:
        return {"analyses": dict(value.analyses),
                "design": {"factor_of_safety": float(value.design_fs),
                           "standard": _write_standard(value.design_standard),
                           "user_standards": [_write_standard(s, False) for s in value.user_standards]},
                "wedge": {"block_shape": value.block_shape, "socket_wedges": bool(value.socket_wedges)},
                "planar": {"orientation_definition": value.orientation_definition},
                "toppling": {"block_generation": value.block_generation, "toppling_model": value.toppling_model,
                             "bolt_force_couple": bool(value.bolt_force_couple),
                             "bolt_tension_only": bool(value.bolt_tension_only)},
                "statistics": {"probabilistic": bool(value.probabilistic), "sampling": value.sampling,
                               "samples": int(value.samples), "constant_seed": bool(value.constant_seed),
                               "seed": int(value.seed)},
                "strength": {"barton_bandis_limit": bool(value.barton_bandis_limit)}}

    def fingerprint_data(self, value: Settings) -> dict:
        """Without the names of the standards and those not chosen: only what moves a result. The statistics are not
        here: the fingerprint of the model takes them, with the distributions, only when the analysis is
        probabilistic (spec 012, plan, «La huella del modelo no cambia en determinista»). Nor is the toppling model:
        the fingerprint of the model takes it, with the data only the block flexure uses, only with that model, so
        that a file of format 15 keeps its fingerprint (spec 018). Nor is the limit of Barton-Bandis: the fingerprint of
        the model takes it only when a joint property uses that model, so that a file of format 16 without it keeps
        its fingerprint (R01-04); nor the tensile capacity alone of the bolts of the toppling, which it takes only when
        it moves something (R02-15)."""

        return {"analyses": dict(value.analyses), "design_fs": float(value.design_fs),
                "factors": [float(v) for v in value.design_standard.factors],
                "over_design": bool(value.design_standard.over_design),
                "wedge": {"block_shape": value.block_shape, "socket_wedges": bool(value.socket_wedges)},
                "planar": {"orientation_definition": value.orientation_definition},
                "toppling": {"block_generation": value.block_generation,
                             "bolt_force_couple": bool(value.bolt_force_couple)}}


def _statistics(data: Any, path: str) -> tuple:
    """The statistics of spec 012 (RF-1) as the file writes them: (probabilistic, sampling, samples, constant seed,
    seed)."""

    data = expect_object(data, path, ("probabilistic", "sampling", "samples", "constant_seed", "seed"))
    return (expect_bool(data["probabilistic"], f"{path}.probabilistic"),
            expect_choice(data["sampling"], f"{path}.sampling", SAMPLINGS),
            expect_whole(data["samples"], f"{path}.samples"),
            expect_bool(data["constant_seed"], f"{path}.constant_seed"),
            expect_whole(data["seed"], f"{path}.seed"))


def check_settings(settings: Settings, path: str = "model.settings") -> None:
    """RF-24: with any analysis registered, at least one must be active; spec 004, RF-16: the design
    factor of safety is a finite number greater than 0; the standards of the user have different
    names; spec 012, RF-1: from 1 to 1 000 000 samples, a seed from 0, a known sampling method."""

    if settings.analyses and not settings.active():
        raise FieldError("settings.no_analysis", f"{path}.analyses")
    if not (math.isfinite(settings.design_fs) and settings.design_fs > 0.0):
        raise FieldError("field.positive", f"{path}.design.factor_of_safety", found=f"{settings.design_fs:g}")
    if not (1 <= settings.samples <= MOST_SAMPLES):  # spec 012, RF-1
        raise FieldError("probabilistic.samples", f"{path}.statistics.samples", most=MOST_SAMPLES,
                         found=settings.samples)
    if settings.seed < 0:
        raise FieldError("probabilistic.seed", f"{path}.statistics.seed", found=settings.seed)
    if settings.sampling not in SAMPLINGS:
        raise FieldError("field.choice", f"{path}.statistics.sampling", found=settings.sampling,
                         allowed=", ".join(SAMPLINGS))
    seen = set(STANDARDS)
    for index, standard in enumerate(settings.user_standards):
        if standard.name in seen:
            raise FieldError("settings.standard_repeated", f"{path}.design.user_standards[{index}].name",
                             name=standard.name)
        seen.add(standard.name)


SETTINGS = SettingsSection()
register(SETTINGS)

# The sections of the other specs register themselves when imported, after ``settings``, in the order
# of the work flow (spec 002: the slope; spec 003: the joints; spec 007: the water; spec 008: the loads; spec 009: the
# support; spec 010: the views; spec 011: the sensitivity analyses; spec 013: the persistence and the bench
# design; spec 015: the mode filter and the scaling; spec 016: the project summary and the options of the report).
# Imported here so that whoever reads a project knows
# them all.
from ogr_suprablock.core.slope import section as _slope_section  # noqa: E402,F401  (registers «slope»)
from ogr_suprablock.core.joints import section as _joints_section  # noqa: E402,F401  (registers «joints»)
from ogr_suprablock.core.water import section as _water_section  # noqa: E402,F401  (registers «water», spec 007)
from ogr_suprablock.core.loads import section as _loads_section  # noqa: E402,F401  (registers «loads», spec 008)
from ogr_suprablock.core.support import section as _support_section  # noqa: E402,F401  (registers «support», 009)
from ogr_suprablock.core.views import section as _views_section  # noqa: E402,F401  (registers «views», spec 010)
from ogr_suprablock.core.sensitivity import section as _sensitivity_section  # noqa: E402,F401  (spec 011)
from ogr_suprablock.core.bench import section as _bench_section  # noqa: E402,F401  (registers «bench», spec 013)
from ogr_suprablock.core.modes import section as _modes_section  # noqa: E402,F401  (registers «mode_filter», 015)
from ogr_suprablock.core.scale import section as _scale_section  # noqa: E402,F401  (registers «scale», spec 015)
from ogr_suprablock.core.summary import section as _summary_section  # noqa: E402,F401  (registers «summary», 016)
from ogr_suprablock.core.report import section as _report_section  # noqa: E402,F401  (registers «report», 016)
