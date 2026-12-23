# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The optimization of the spacing of a bolt pattern (spec 009, RF-15 to RF-18; plan, «La optimización»).

The help of the reference program («Intelligent Support Optimization»): it finds the bolt pattern spacing «that
satisfies the Design Factor of Safety for all analyzed blocks»; «The value of the interval represents the change in
horizontal spacing in each iteration»; if none does, it «will notify the user and apply the minimum defined vertical
and horizontal pattern». So (decision 7 of the spec): with the only pattern of the project marked, Sh = k · Δ and
Sv = Sh / r for k = 1, 2, … while the least factor of safety of every active failure (every wedge, every planar block,
every toppling joint) reaches the design one, and the last that does is applied; if even k = 1 does not, k = 1 and
the user is told; if the design factor is reached without the pattern, the largest spacing searched (the largest
dimension of the face: its length, or its extent from the crest along it) and the user is told.

A block held by its active bolts (review R01-05) has an infinite factor of safety: it reaches the design one (RF-3
of the review). When no spacing is found, the result says the block with the least factor at the least spacing: its
failure, its number and its volume (RF-4 of the review).

Every try computes the three failures with the pattern fixed (the shapes of the wedges are kept between tries,
``core.wedge.analysis``). The result is kept by the fingerprint of the model: the first failure the host of the
calculation computes finds it, with its progress and Cancel, and the others take it.

Units: spacings in m.
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Callable

from ogr_suprablock.core.messages import Term, say
from ogr_suprablock.core.project.compute import CalculationCancelled
from ogr_suprablock.core.project.fingerprint import model_fingerprint
from ogr_suprablock.core.support.model import SLOPE_FACE, Support

#: the results of the last models, by their fingerprint
_FOUND: dict[str, tuple[Support, dict | None]] = {}
#: two factors of safety this close (relative) are equal: the design one is reached
_REACHED = 1e-9
#: the most tries of a search (a spacing of a 1000th of the face at least)
_MOST = 1000


#: the names of the failures, terms of the interface (as the views name them)
_NAMES = {"wedge": "Wedge", "planar": "Planar", "toppling": "Toppling"}
#: the rows of each failure in its result
_ROWS = {"wedge": "wedges", "planar": "blocks", "toppling": "orientations"}


def _least_fs(project, support: Support) -> dict[str, float | None]:
    """The least factor of safety of each active failure of ``project`` with ``support`` (None: no block)."""

    return {key: data["min_fs"] for key, data in _results(project, support).items()}


def _governing(results: dict[str, dict]) -> dict | None:
    """The block with the least factor of safety of all the failures (review R01-05, RF-4): its failure, its number,
    its volume (None for a toppling joint, which is no one block) and its factor; None without any block."""

    found = [(data["min_fs"], key, data) for key, data in results.items() if data.get("min_fs") is not None]
    if not found:
        return None
    fs, key, data = min(found, key=lambda item: item[0])
    row = next((r for r in data.get(_ROWS[key]) or () if r.get("id") == data.get("critical")), {})
    volume = row.get("volume") if key != "toppling" else None
    return {"analysis": key, "block": data.get("critical"), "volume": volume, "fs": fs}


def _results(project, support: Support) -> dict[str, dict]:
    """The result of each active failure of ``project`` with ``support``, without the details of the bolts and, of the
    wedges, only what the search reads (R02-14, RF-1)."""

    from ogr_suprablock.core.planar import analysis as planar
    from ogr_suprablock.core.toppling import analysis as toppling
    from ogr_suprablock.core.wedge import analysis as wedge

    settings = project.section("settings")
    slope, joints = project.section("slope"), project.section("joints")
    common = dict(water=project.section("water"), loads=project.section("loads"), support=support)
    out: dict[str, dict] = {}
    active = settings.active()
    from ogr_suprablock.core.scale.model import extra_options  # spec 015: the mode filter and the scaling (decision 11)

    if "wedge" in active:
        out["wedge"] = wedge.wedge_results(slope, joints, replace(wedge.options_of(settings), bolt_details=False,
                                                                  brief=True, **common, **extra_options(project, "wedge")))
    if "planar" in active:
        out["planar"] = planar.planar_results(slope, joints, replace(planar.options_of(settings), bolt_details=False,
                                                                     **common, **extra_options(project, "planar")))
    if "toppling" in active:
        out["toppling"] = toppling.toppling_results(slope, joints, replace(toppling.options_of(settings), **common))
    return out


def _reached(found: dict[str, float | None], design: float) -> bool:
    return all(fs is None or fs >= design * (1.0 - _REACHED) for fs in found.values())


def _largest(project, face: str) -> float:
    """The largest dimension of the face the pattern is on: its length along the crest, or its extent from the crest
    along it (the slope face to the toe; the upper face to the bench, or as far as the slope is high)."""

    slope = project.section("slope")
    length = 0.0 if slope.face.use_default_length else slope.face.length
    if face == SLOPE_FACE:
        across = slope.face.height / max(math.sin(math.radians(slope.face.dip)), 1e-9)
    else:
        across = slope.face.height if slope.upper_face.use_default_bench_width else slope.upper_face.bench_width
    return max(length, across)


def least_spacing(project, face: str) -> float:
    """The least spacing of a pattern on ``face`` the search tries or a sensitivity analysis computes (m): a 1000th of
    the largest dimension of the face, so that a pattern has a million heads at most (R02-13, RF-1e)."""

    return _largest(project, face) / _MOST


def resolved_support(project, cancelled: Callable[[], bool] = lambda: False,
                     progress: Callable[[int, int], None] | None = None) -> tuple[Support, dict | None]:
    """The support the failures of ``project`` are computed with: its own, or with the spacing of its optimized pattern
    found (RF-15 to RF-17), and what the optimization says (None without one; RF-18 when it cannot be done)."""

    support = project.section("support")
    if not any(p.optimize for p in support.patterns):
        return support, None
    if len(support.patterns) > 1:
        return support, {"found": False, "without_bolts": False, "horizontal_spacing": None, "vertical_spacing": None,
                         "least_fs": {}, "design_fs": project.section("settings").design_fs,
                         "reason": say("support.optimize_many").as_dict()}
    key = model_fingerprint(project)
    if key in _FOUND:
        return _FOUND[key]
    pattern = support.patterns[0]
    design = project.section("settings").design_fs
    interval, ratio = pattern.interval, pattern.used_ratio()
    most = max(1, min(_MOST, int(math.floor(_largest(project, pattern.face) / interval + 1e-9))))

    def spacing(k: int) -> tuple[float, float]:
        return k * interval, k * interval / ratio

    def computed(k: int) -> dict:
        if cancelled():
            raise CalculationCancelled()
        if progress is not None:
            progress(min(k, most), most + 1)
        return _results(project, support.with_spacing(*spacing(k)))

    def tried(k: int) -> dict:
        return {key: data["min_fs"] for key, data in computed(k).items()}

    without = _least_fs(project, replace(support, patterns=()))
    governing = None
    if _reached(without, design):
        k, found, least = most, True, tried(most)
        reason = say("support.without_bolts", design=f"{design:g}", horizontal=f"{spacing(k)[0]:g}",
                     vertical=f"{spacing(k)[1]:.4g}")
    else:
        first = computed(1)
        least = {key: data["min_fs"] for key, data in first.items()}
        if not _reached(least, design):
            k, found = 1, False
            worst = min((fs for fs in least.values() if fs is not None), default=math.nan)
            governing = _governing(first)
            reason = say("support.not_found", design=f"{design:g}", horizontal=f"{spacing(1)[0]:g}",
                         vertical=f"{spacing(1)[1]:.4g}", fs=f"{worst:.3f}", block=_blocking(governing))
        else:
            k, found, reason = 1, True, None
            while k < most:
                following = tried(k + 1)
                if not _reached(following, design):
                    break
                k, least = k + 1, following
    horizontal, vertical = spacing(k)
    answer = (support.with_spacing(horizontal, vertical),
              {"found": found, "without_bolts": reason is not None and found, "horizontal_spacing": horizontal,
               "vertical_spacing": vertical, "least_fs": least, "design_fs": design,
               # review R01-05, RF-4: the block that prevents the design factor at the least spacing
               "governing": governing, "reason": reason.as_dict() if reason is not None else None})
    if len(_FOUND) >= 4:
        _FOUND.pop(next(iter(_FOUND)))
    _FOUND[key] = answer
    return answer


def _blocking(governing: dict | None):
    """What the sentence of «no spacing found» says of the block that prevents it (review R01-05, RF-4)."""

    if governing is None:
        return ""
    if governing["volume"] is None:
        return say("support.blocking_joint", joint=str(governing["block"]))
    return say("support.blocking_block", analysis=Term(_NAMES[governing["analysis"]]), block=str(governing["block"]),
               volume=f"{governing['volume']:.4g}")


def optimizing(project) -> bool:
    """Whether the support of ``project`` has a pattern to optimize (its calculation may be long: RF-16)."""

    return project.section("support").optimized() is not None
