# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The distribution of a datum of the model (spec 012, RF-2 to RF-4, RF-22; plan, «Un valor `Distribution`»).

A distribution is its kind and three numbers: the standard deviation and the relative minimum and maximum, the distances
from the mean to the limits (OGR-CoreBlock 010, RF-1, RF-2). The mean is always the value of the datum that carries it
(the help of the reference program: «Any input parameter which is not assigned a Statistical Distribution is assumed
to be exactly known (by the Mean value)»), so it is not kept here. The kinds are the keys of ``DISTRIBUTIONS`` of
OGR-CoreBlock 010: whether one is defined with a mean (a lognormal needs a positive mean, a truncation must keep some
probability) is asked to ``check_distribution`` of the core, never decided here.

Units: the deviation and the relative limits in the internal unit of the datum (degrees, m, kPa, kN/m³, kN, or
without unit).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Iterable, Mapping

from ogr_suprablock.core.messages import TYPE_NAMES, FieldError, Said, Term, say

_FIELDS = ("kind", "std", "relative_minimum", "relative_maximum")


@lru_cache(maxsize=None)
def kinds() -> dict:
    """The kinds of distribution, by their key, in the order of OGR-CoreBlock 010 (RF-2). Asked when first needed:
    the statistics of the core bring SciPy, ≈ 1 s that the start of the program does not pay (spec 001,
    «Rendimiento»)."""

    from ogr_coreblock.statistics import DISTRIBUTIONS

    return {info.key: kind for kind, info in DISTRIBUTIONS.items()}


def __getattr__(name: str):
    if name == "KINDS":  # ``KINDS``, the same mapping, read when asked (PEP 562)
        return kinds()
    raise AttributeError(name)


@dataclass(frozen=True)
class Distribution:
    """``kind`` (a key of :data:`KINDS`), the standard deviation (used by the kinds that take it) and the relative
    minimum and maximum (≥ 0). Hashable: a slope with its distributions is the key of a cache (spec 010)."""

    kind: str = "none"
    std: float = 0.0
    relative_minimum: float = 0.0
    relative_maximum: float = 0.0

    @property
    def core_kind(self) -> int:
        return int(kinds()[self.kind])

    def params(self, mean: float) -> tuple[float, float, float, float]:
        """The four parameters of OGR-CoreBlock 010 with ``mean``: mean, deviation, relative minimum and maximum."""

        return float(mean), float(self.std), float(self.relative_minimum), float(self.relative_maximum)

    def varies(self) -> bool:
        """Whether it draws more than its mean: a kind other than «none» with a relative limit (OGR-CoreBlock 010,
        RF-2: both relative limits 0 is the mean)."""

        return self.kind != "none" and (self.relative_minimum > 0.0 or self.relative_maximum > 0.0)


#: the reason of each code of OGR-CoreBlock 010 a distribution may have with its mean
_REASONS = {"MEAN_NOT_POSITIVE": "probabilistic.mean_not_positive",
            "STANDARD_DEVIATION_INVALID": "probabilistic.std_invalid",
            "TRIANGULAR_MODE_OUTSIDE": "probabilistic.triangular_mode",
            "BETA_MOMENTS_INVALID": "probabilistic.beta_moments",
            "TRUNCATION_EMPTY": "probabilistic.truncation_empty",
            "RELATIVE_LIMIT_NEGATIVE": "probabilistic.relative_negative",
            "DISTRIBUTION_PARAMETER_NOT_FINITE": "probabilistic.not_finite"}


def problem(distribution: Distribution, mean: float) -> Said | None:
    """Why ``distribution`` with ``mean`` defines no distribution (OGR-CoreBlock 010, RF-6), or None."""

    from ogr_coreblock.orientation import Code
    from ogr_coreblock.statistics import check_distribution

    if not distribution.varies():
        return None
    found = check_distribution(distribution.core_kind, distribution.params(mean))
    if bool(found.valid[0]):
        return None
    code = Code(int(found.code[0])).name
    return say(_REASONS.get(code, "probabilistic.undefined"), name=code)


# ------------------------------------------------------------ the file


def _type_name(value: Any) -> str:
    return Term(TYPE_NAMES.get(type(value), type(value).__name__)) if value is not None else "null"


def _number(data: Any, path: str) -> float:
    if isinstance(data, bool) or not isinstance(data, (int, float)):
        raise FieldError("field.type", path, expected=Term(TYPE_NAMES[float]), found=_type_name(data))
    value = float(data)
    if not math.isfinite(value):
        raise FieldError("field.not_finite", path, found=f"{value}")
    if value < 0.0:
        raise FieldError("field.not_negative", path, found=f"{value:g}")
    return value


def read_distribution(data: Any, path: str) -> Distribution:
    """A distribution as the file writes it, checked by its path: a known kind and numbers finite and ≥ 0."""

    if not isinstance(data, dict):
        raise FieldError("field.type", path, expected=Term(TYPE_NAMES[dict]), found=_type_name(data))
    for key in data:
        if key not in _FIELDS:
            raise FieldError("field.unknown", f"{path}.{key}")
    for key in _FIELDS:
        if key not in data:
            raise FieldError("field.missing", f"{path}.{key}")
    kind = data["kind"]
    if not isinstance(kind, str):
        raise FieldError("field.type", f"{path}.kind", expected=Term(TYPE_NAMES[str]), found=_type_name(kind))
    if kind not in kinds():
        raise FieldError("field.choice", f"{path}.kind", found=kind, allowed=", ".join(kinds()))
    return Distribution(kind, *(_number(data[key], f"{path}.{key}") for key in _FIELDS[1:]))


def read_optional(data: Any, path: str) -> Distribution | None:
    """A distribution or ``null``."""

    return None if data is None else read_distribution(data, path)


def write_distribution(distribution: Distribution) -> dict:
    return {"kind": distribution.kind, "std": float(distribution.std),
            "relative_minimum": float(distribution.relative_minimum),
            "relative_maximum": float(distribution.relative_maximum)}


def write_optional(distribution: Distribution | None) -> dict | None:
    return None if distribution is None else write_distribution(distribution)


Pairs = tuple[tuple[str, Distribution], ...]


def pairs(items: Mapping[str, Distribution] | Iterable[tuple[str, Distribution]]) -> Pairs:
    """The distributions as the sections keep them: (key, distribution) sorted by key, without «none» (a datum
    without distribution is exact: RF-6)."""

    found = dict(items.items() if isinstance(items, Mapping) else items)
    return tuple(sorted((k, d) for k, d in found.items() if d is not None and d.kind != "none"))


def read_distributions(data: Any, path: str, allowed: Iterable[str]) -> Pairs:
    """The distributions of a section by the key of their datum; a key that takes none is refused by its path."""

    if not isinstance(data, dict):
        raise FieldError("field.type", path, expected=Term(TYPE_NAMES[dict]), found=_type_name(data))
    allowed = tuple(allowed)
    out = {}
    for key, item in data.items():
        if key not in allowed:
            raise FieldError("probabilistic.unknown_key", f"{path}.{key}", found=key)
        out[key] = read_distribution(item, f"{path}.{key}")
    return pairs(out)


def write_distributions(found: Pairs) -> dict:
    return {key: write_distribution(d) for key, d in found}


def of(found: Pairs, key: str) -> Distribution | None:
    """The distribution of ``key`` in a section's pairs, None without one."""

    return next((d for k, d in found if k == key), None)
