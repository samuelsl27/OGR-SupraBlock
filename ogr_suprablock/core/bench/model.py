# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The data of the persistence analysis and of the bench design (spec 013, RF-2, RF-3, RF-6, RF-9, RF-10; plan, «Una
sección `bench`»).

**Persistence** (RF-2 to RF-5): the length of joint 1 and of joint 2 of each block, as persistence (the largest
distance between two vertices of its face) or as trace length (the longest of its traces on the slope face and on the
upper face), with large spacing (one trace of each joint on the face: the point where they meet is anywhere between
the toe and the crest, and a block longer than the joint is not formed: the lower bound of the probability of failure)
or small spacing (ubiquitous joints: the block is reduced until it fits: the upper bound). A joint not ticked is
infinite. ``position`` is the fraction of the slope height from the crest down to the point where the joints meet on
the face (0 at the crest, 1 at the toe): sampled uniform from 0 to 1 with large spacing, 0.5 in the mean model.

**Bench design** (RF-9, RF-10): a fixed bench width B or a fixed inter-ramp angle (then B = H (cot IRA − cot α) for
each bench face angle α), the backbreak cells the bench is divided into, the bench face angles from the minimum to the
maximum by the interval (the maximum always in), the design threshold of the minimum bench width and the two data of
the spill width of Gibson, de Bruyn and Walker (2006): the swelling factor and the angle of repose of the failed rock.

Units: internal (m, degrees, %).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from ogr_suprablock.core.messages import FieldError, Said, say
from ogr_suprablock.core.probabilistic.distribution import Distribution

#: the definitions of the length of a joint (RF-2)
PERSISTENCE, TRACE_LENGTH = "persistence", "trace_length"
LENGTHS = (PERSISTENCE, TRACE_LENGTH)
#: the joint spacing (RF-4, RF-5)
LARGE, SMALL = "large", "small"
SPACINGS = (LARGE, SMALL)
#: the options of the bench (RF-9)
BENCH_WIDTH, INTER_RAMP = "bench_width", "inter_ramp"
OPTIONS = (BENCH_WIDTH, INTER_RAMP)
#: the most backbreak cells
MOST_CELLS = 200
#: the fewest valid blocks a cell needs for its probability of sliding to be reliable (RF-16, decision 14)
RELIABLE_CELL = 30
#: the steepest bench face angle, the one the normalized frequency is relative to (RF-11)
VERTICAL = 90.0
#: two angles this close (degrees) are the same angle of the series
_SAME = 1e-9


@dataclass(frozen=True)
class JointLength:
    """The length of a joint (RF-3): whether it is finite (ticked), its mean (m) and its distribution (None, or one of
    spec 012 whose mean is ``mean``)."""

    active: bool = False
    mean: float = 25.0
    distribution: Distribution | None = None


@dataclass(frozen=True)
class Persistence:
    """The persistence analysis (RF-1 to RF-5)."""

    active: bool = False
    length: str = PERSISTENCE
    spacing: str = LARGE
    joint_1: JointLength = field(default_factory=JointLength)
    joint_2: JointLength = field(default_factory=JointLength)
    position: float = 0.5

    def joint(self, which: int) -> JointLength:
        return self.joint_1 if which == 1 else self.joint_2


@dataclass(frozen=True)
class Design:
    """The bench design (RF-9)."""

    active: bool = False
    option: str = BENCH_WIDTH
    bench_width: float = 7.0
    inter_ramp: float = 65.0
    cells: int = 20
    minimum: float = 45.0
    maximum: float = 90.0
    interval: float = 5.0
    threshold: float = 80.0
    swelling: float = 1.5
    repose: float = 38.0


@dataclass(frozen=True)
class Bench:
    """The ``bench`` section: the persistence and the bench design."""

    persistence: Persistence = field(default_factory=Persistence)
    design: Design = field(default_factory=Design)


def _positive(value: float, path: str) -> None:
    if not (math.isfinite(value) and value > 0.0):
        raise FieldError("bench.positive", path, found=f"{value:g}")


def _angle(value: float, path: str, top: float = 90.0) -> None:
    if not (math.isfinite(value) and 0.0 < value <= top):
        raise FieldError("bench.angle", path, found=f"{value:g}", top=f"{top:g}")


def check_bench(bench: Bench, path: str = "model.bench") -> None:
    """Every field of ``bench`` in its range, or a :class:`FieldError` that names it."""

    persistence, design = bench.persistence, bench.design
    for which in (1, 2):
        _positive(persistence.joint(which).mean, f"{path}.persistence.joint_{which}.mean")
    if not (math.isfinite(persistence.position) and 0.0 <= persistence.position <= 1.0):
        raise FieldError("bench.position", f"{path}.persistence.position", found=f"{persistence.position:g}")
    _positive(design.bench_width, f"{path}.design.bench_width")
    if not (math.isfinite(design.inter_ramp) and 0.0 < design.inter_ramp < 90.0):
        raise FieldError("bench.angle", f"{path}.design.inter_ramp", found=f"{design.inter_ramp:g}", top="90")
    if not 1 <= design.cells <= MOST_CELLS:
        raise FieldError("bench.cells", f"{path}.design.cells", found=design.cells, most=MOST_CELLS)
    _angle(design.minimum, f"{path}.design.minimum")
    _angle(design.maximum, f"{path}.design.maximum")
    if design.minimum > design.maximum:
        raise FieldError("bench.range", f"{path}.design.maximum", minimum=f"{design.minimum:g}",
                         found=f"{design.maximum:g}")
    _positive(design.interval, f"{path}.design.interval")
    if not (math.isfinite(design.threshold) and 0.0 < design.threshold <= 100.0):
        raise FieldError("bench.threshold", f"{path}.design.threshold", found=f"{design.threshold:g}")
    if not (math.isfinite(design.swelling) and design.swelling >= 1.0):
        raise FieldError("bench.swelling", f"{path}.design.swelling", found=f"{design.swelling:g}")
    if not (math.isfinite(design.repose) and 0.0 < design.repose < 90.0):
        raise FieldError("bench.angle", f"{path}.design.repose", found=f"{design.repose:g}", top="90")


def angles(design: Design) -> tuple[float, ...]:
    """The bench face angles of the series (RF-10): from the minimum by the interval, the maximum always in (an
    interval that does not divide the range: casos límite)."""

    out, k = [], 0
    while True:
        value = design.minimum + k * design.interval
        if value >= design.maximum - _SAME:
            break
        out.append(round(value, 9))
        k += 1
    out.append(float(design.maximum))
    return tuple(out)


def bench_width(design: Design, height: float, angle: float) -> float | None:
    """The bench width at the bench face angle ``angle`` (RF-10): the fixed one, or B = H (cot IRA − cot α) with the
    inter-ramp angle (the bench of one bench height H between the face and the inter-ramp line); None when the face
    is not steeper than the inter-ramp angle (no bench is formed)."""

    if design.option == BENCH_WIDTH:
        return float(design.bench_width)
    if angle <= design.inter_ramp + _SAME:
        return None
    cot = (lambda a: math.cos(math.radians(a)) / math.sin(math.radians(a)))
    return float(height * (cot(design.inter_ramp) - cot(angle)))


def blocked(project) -> Said | None:
    """What keeps the persistence and the bench design off (RF-6), or None: the tension crack, the basal joint or the
    scaling of the blocks (spec 015, RF-14)."""

    from ogr_suprablock.core.scale.model import scaling_on

    if project.section("slope").tension_crack.exists:
        return say("bench.blocked_crack")
    if project.section("settings").block_shape == "basal_joint":
        return say("bench.blocked_basal")
    if scaling_on(project):
        return say("bench.blocked_scale")
    return None


def persistence_on(project) -> bool:
    """Whether the persistence acts on the calculation (RF-1): probabilistic and ticked. The bench design alone does not
    turn it on: its first analysis then takes infinite joints, as the probabilistic analysis of each angle (R01-37,
    RF-1; it corrects decision 16, which applied the spacing of an unticked persistence)."""

    settings = project.section("settings")
    if not settings.probabilistic or "bench" not in project.sections:
        return False
    return bool(project.section("bench").persistence.active)


def bench_on(project) -> bool:
    """Whether the ``bench`` section acts (probabilistic, and the persistence or the bench design ticked): what keeps
    the scaling off (spec 015, RF-14) and what enters the fingerprint (RF-21)."""

    return persistence_on(project) or design_on(project)


def design_on(project) -> bool:
    """Whether the bench design is computed (RF-8): probabilistic and ticked."""

    settings = project.section("settings")
    return bool(settings.probabilistic and "bench" in project.sections and project.section("bench").design.active)
