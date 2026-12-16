# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The limits the user scales the blocks to (spec 015, RF-7 to RF-12, RF-14; plan, «Dos secciones nuevas»; decisions
1, 2 and 6).

One set of limits per failure, the same for every block of every combination and of every sample (decision 1, as the
file of the program of reference keeps them): in the wedge, the trace length and the maximum persistence of joint 1,
joint 2, the tension crack and the basal joint, the volume and the weight; in the planar failure, the maximum
persistence of the failure plane and of the tension crack, the volume and the weight. Each limit is ticked or not and
keeps its value either way (the dialog writes the current value of the block in view in those not ticked). Joint 1 and
joint 2 are those of each pair. The weight is the volume times the unit weight of the rock (decision 2).

Units: internal (m, m³, kN).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

from ogr_suprablock.core.messages import FieldError, Said, say

#: the parameters of each failure, in the order of the dialog: key → (measure, role of the half-space or None,
#: quantity). The measures are those of OGR-CoreBlock 013 (``block_measures``).
WEDGE_PARAMETERS: dict[str, tuple[str, str | None, str]] = {
    "trace_length.joint_1": ("trace_length", "joint_1", "length"),
    "trace_length.joint_2": ("trace_length", "joint_2", "length"),
    "trace_length.tension_crack": ("trace_length", "tension_crack", "length"),
    "trace_length.basal": ("trace_length", "basal", "length"),
    "persistence.joint_1": ("persistence", "joint_1", "length"),
    "persistence.joint_2": ("persistence", "joint_2", "length"),
    "persistence.tension_crack": ("persistence", "tension_crack", "length"),
    "persistence.basal": ("persistence", "basal", "length"),
    "volume": ("volume", None, "volume"),
    "weight": ("weight", None, "weight"),
}
PLANAR_PARAMETERS: dict[str, tuple[str, str | None, str]] = {
    "persistence.joint": ("persistence", "joint", "length"),
    "persistence.tension_crack": ("persistence", "tension_crack", "length"),
    "volume": ("volume", None, "volume"),
    "weight": ("weight", None, "weight"),
}
PARAMETERS = {"wedge": WEDGE_PARAMETERS, "planar": PLANAR_PARAMETERS}
FAILURES = tuple(PARAMETERS)
#: the value a limit has before the user gives one (any positive number: it acts only when ticked)
_DEFAULTS = {"length": 10.0, "volume": 100.0, "weight": 2600.0}


@dataclass(frozen=True)
class Limit:
    """A limit: whether it is ticked and its value (internal units, > 0)."""

    active: bool = False
    value: float = 10.0


def _defaults(parameters) -> tuple[tuple[str, Limit], ...]:
    return tuple((key, Limit(False, _DEFAULTS[quantity])) for key, (_, _, quantity) in parameters.items())


@dataclass(frozen=True)
class FailureScale:
    """The limits of one failure: ``limits`` as (key, :class:`Limit`) in the order of its parameters."""

    limits: tuple[tuple[str, Limit], ...]

    def limit(self, key: str) -> Limit:
        return dict(self.limits)[key]

    def active(self) -> dict[str, float]:
        """The ticked limits, key → value (RF-10)."""

        return {key: float(limit.value) for key, limit in self.limits if limit.active}

    def with_limits(self, changes: dict[str, Limit]) -> "FailureScale":
        return FailureScale(tuple((key, changes.get(key, limit)) for key, limit in self.limits))

    def cleared(self) -> "FailureScale":
        """Every limit off, their values kept (RF-13, «Maximize»; decision 13)."""

        return FailureScale(tuple((key, replace(limit, active=False)) for key, limit in self.limits))


@dataclass(frozen=True)
class Scale:
    """The ``scale`` section: the limits of the wedge and of the planar failure."""

    wedge: FailureScale = field(default_factory=lambda: FailureScale(_defaults(WEDGE_PARAMETERS)))
    planar: FailureScale = field(default_factory=lambda: FailureScale(_defaults(PLANAR_PARAMETERS)))

    def of(self, analysis: str) -> FailureScale:
        return getattr(self, analysis)


def check_scale(scale: Scale, path: str = "model.scale") -> None:
    """Every value finite and greater than 0, or a :class:`FieldError` that names it («Casos límite»: a scaling value
    of 0 is refused)."""

    for analysis in FAILURES:
        for key, limit in scale.of(analysis).limits:
            if not (math.isfinite(limit.value) and limit.value > 0.0):
                raise FieldError("field.positive", f"{path}.{analysis}.{key}.value", found=f"{limit.value:g}")


def scaling_on(project) -> bool:
    """Whether some block is scaled: a limit ticked in the wedge or the planar failure."""

    if "scale" not in project.sections:
        return False
    scale = project.section("scale")
    return any(scale.of(analysis).active() for analysis in FAILURES)


def scale_blocked(project) -> Said | None:
    """What keeps the scaling off (RF-14): the persistence analysis or the bench design acting (spec 013), or None."""

    from ogr_suprablock.core.bench.model import bench_on

    if bench_on(project):  # the persistence or the bench design (R01-37: no longer one function)
        return say("scale.blocked_persistence")
    return None


def extra_options(project, analysis: str) -> dict:
    """The options of the wedge or the planar analysis that come from these sections (plan, «Las opciones vienen del
    proyecto»): the mode filter, the minimum size of the blocks (review R01-12) and the limits of that failure (None when
    they do nothing)."""

    from ogr_suprablock.core.modes.model import effective

    found = project.sections.get("mode_filter")
    scale = project.sections.get("scale")
    limits = scale.of(analysis).active() if scale is not None else {}
    minimum = found.minimum.active() if found is not None else {}
    return {"mode_filter": found if effective(found) else None, "minimum": minimum or None, "scale": limits or None}
