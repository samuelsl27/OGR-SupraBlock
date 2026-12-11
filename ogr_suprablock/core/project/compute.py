# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The host of the calculation (spec 001, RF-12, RF-19, RF-21, RF-22, RF-27).

Each analysis (wedge, planar, toppling: specs 004–006) registers itself here with its key, its name, whether it may
take long and its ``compute``; in a probabilistic analysis (spec 012) the host samples them instead
(``core.probabilistic.run``). The engine computes the active
ones, keeps the error of each apart, and stamps every result with the fingerprint of the model and
the versions of the program and of OGR-CoreBlock that made it. A result whose stamp differs from the
model in use, or from the versions in use, is out of date (decision of the owner of 2026-12-06).

Spec 001 registers no analysis (its tests register their own); spec 004 registers the wedge, spec 005 the
planar failure, spec 006 the toppling.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable, Mapping

import ogr_coreblock

import ogr_suprablock
from ogr_suprablock.core.messages import Said, Term, say
from ogr_suprablock.core.project.fingerprint import model_fingerprint

if TYPE_CHECKING:  # the analyses register themselves while the model is being imported (spec 004)
    from ogr_suprablock.core.project.model import Project

Cancelled = Callable[[], bool]
Progress = Callable[[int, int], None]


class CalculationCancelled(Exception):
    """Raised by an analysis that sees ``cancelled()`` become true (RF-22)."""


@dataclass(frozen=True)
class Analysis:
    """``name`` is English and a text of the interface (it is translated as a :class:`Term`).
    ``compute(project, cancelled, progress)`` returns a JSON-able dict, in internal units."""

    key: str
    name: str
    compute: Callable[[Project, Cancelled, Progress | None], dict]
    may_be_long: bool = False


#: key → analysis, in the order of the work flow
ANALYSES: dict[str, Analysis] = {}
#: the order of the work flow of the analyses of the specs, whatever module is imported first (the analyses
#: import this host and it imports them back: the first one imported finishes registering last)
WORK_FLOW = ("wedge", "planar", "toppling")


def register(analysis: Analysis) -> None:
    """Register ``analysis``; those of :data:`WORK_FLOW` keep its order among the places they hold."""

    ANALYSES[analysis.key] = analysis
    keys = list(ANALYSES)
    places = [i for i, key in enumerate(keys) if key in WORK_FLOW]
    ordered = sorted((keys[i] for i in places), key=WORK_FLOW.index)
    for place, key in zip(places, ordered):
        keys[place] = key
    items = [(key, ANALYSES[key]) for key in keys]
    ANALYSES.clear()
    ANALYSES.update(items)


def unregister(key: str) -> None:
    ANALYSES.pop(key, None)


def versions() -> tuple[str, str]:
    """(program, OGR-CoreBlock) in use."""

    return ogr_suprablock.__version__, ogr_coreblock.__version__


@dataclass(frozen=True)
class Result:
    """What an analysis gave for one model: ``data`` or ``error``, and its stamp."""

    model_fingerprint: str
    program: str
    ogr_coreblock: str
    data: Mapping[str, Any] | None = None
    error: Said | None = None

    def is_current(self, project: Project) -> bool:
        return (self.model_fingerprint == model_fingerprint(project)
                and (self.program, self.ogr_coreblock) == versions())


def active_analyses(project: Project) -> tuple[str, ...]:
    """The registered analyses the settings leave active (RF-27)."""

    settings = project.section("settings")
    return tuple(key for key in ANALYSES if settings.analyses.get(key, False))


def compute(project: Project, keys: tuple[str, ...] | None = None, cancelled: Cancelled = lambda: False,
            progress: Progress | None = None) -> dict[str, Result]:
    """The results of the active analyses (or of ``keys``, active ones only).

    An analysis that raises is reported in its own result (RF-21) and the others go on. A
    cancelled one stops the whole run with :class:`CalculationCancelled`: the caller keeps its
    previous results, now out of date (RF-22)."""

    fingerprint = model_fingerprint(project)
    program, core = versions()
    chosen = [k for k in active_analyses(project) if keys is None or k in keys]
    results = {}
    # spec 012, RF-7, RF-9: a probabilistic analysis samples the failures of specs 004–006, all with the same seed (a
    # variable one is chosen once, here)
    probabilistic = getattr(project.section("settings"), "probabilistic", False) if "settings" in project.sections \
        else False
    if probabilistic:
        from ogr_suprablock.core.probabilistic import run as probabilistic_run

        seeded = probabilistic_run.chosen_seed(project)
    for key in chosen:
        analysis = ANALYSES[key]
        if cancelled():
            raise CalculationCancelled()
        try:
            if probabilistic and key in probabilistic_run.FAILURES:
                data = probabilistic_run.run(seeded, key, cancelled, progress)
            else:
                data = analysis.compute(project, cancelled, progress)
        except CalculationCancelled:
            raise
        except Exception as exc:  # noqa: BLE001  (RF-21: one failing analysis does not stop the others)
            results[key] = Result(fingerprint, program, core,
                                  error=say("compute.failed", analysis=Term(analysis.name), reason=str(exc) or
                                            type(exc).__name__))
        else:
            results[key] = Result(fingerprint, program, core, data=data)
    return results


# The analyses of the specs register themselves here, in the order of the work flow (spec 004: the
# wedge; spec 005: the planar failure; spec 006: the toppling); imported at the end so that each of them finds
# this module whole.
from ogr_suprablock.core.wedge import analysis as _wedge_analysis  # noqa: E402,F401  (registers «wedge»)
from ogr_suprablock.core.planar import analysis as _planar_analysis  # noqa: E402,F401  (registers «planar»)
from ogr_suprablock.core.toppling import analysis as _toppling_analysis  # noqa: E402,F401  (registers «toppling»)
