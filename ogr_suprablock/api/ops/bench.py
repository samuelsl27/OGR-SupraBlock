# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The persistence analysis and the bench design without a window (spec 013, RF-6, RF-15, RF-16, RF-19, RF-20; plan,
«API»).

- :func:`bench_get`: the ``bench`` section as the file writes it, whether the analysis is probabilistic and what keeps
  the persistence off (RF-6);
- :func:`bench_set`: change the persistence, the bench design or both, as the file writes them; one step of the history
  «Bench design»; turning either on with a tension crack or a basal joint is refused, saying which;
- :func:`bench_table`: the bench design of a failure as tables, in the units of the project: one row per bench face
  angle (RF-11 to RF-13) and one per backbreak cell of the angle asked (RF-14 to RF-16).

Values internal unless said; texts English unless the caller gives ``translate`` (the window gives ``tr``). Spec 017
exposes these by MCP.
"""

from __future__ import annotations

from typing import Callable, Mapping

from ogr_coreblock.units import Quantity
from ogr_coreblock.units.display import write

from ogr_suprablock.api.ops.project import recompute
from ogr_suprablock.api.ops.results import NAMES, current_data, decimals_of
from ogr_suprablock.api.ops.sensitivity import shown, unit_symbol
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import Said, Term, say

Translate = Callable[[str], str]
#: the name of the step (a text of the interface, RF-20)
STEP = "Bench design"
FAILURES = ("wedge", "planar", "toppling")
#: the texts of the tables (texts of the interface)
TEXTS = {
    "angle": "Bench face angle (°)",
    "bench_width": "Bench width ({unit})",
    "generated": "Blocks generated",
    "valid": "Valid blocks",
    "failed": "Failed blocks (FS < {fs})",
    "probability_of_failure": "Total probability of failure",
    "probability_of_sliding": "Total probability of sliding",
    "normalized": "Normalized frequency of failed blocks (to 90°)",
    "mean_volume": "Mean volume of failed blocks ({unit})",
    "backbreak": "Backbreak at {threshold} % ({unit})",
    "spill": "Spill width at {threshold} % ({unit})",
    "minimum_width": "Minimum bench width ({unit})",
    "cell": "Backbreak cell ({unit})",
    "occurrence": "Probability of occurrence",
    "cumulative": "Cumulative probability of occurrence",
    "second_valid": "Valid blocks (second analysis)",
    "sliding": "Probability of sliding",
    "failure": "Probability of failure",
    "unreliable": "unreliable: fewer than {count} valid blocks",
    "not_applicable": "not applicable",
    "no_failures": "no block fails",
    "second": "The probability of sliding of each cell comes from a second analysis, separate from the first: large "
              "joint spacing and infinite joints, so that every block the geometry admits is formed.",
    # R01-37, RF-3: how the first analysis was computed
    "first_off": "First analysis without the persistence analysis: infinite joints, as the probabilistic analysis of "
                 "each angle.",
    "first_on": "First analysis with the persistence analysis: {spacing} joint spacing, joint length as {length}; "
                "{joints}.",
    "large": "large", "small": "small (ubiquitous joints)",
    "persistence": "persistence", "trace_length": "trace length",
    "joint_1": "joint 1", "joint_2": "joint 2", "sliding_plane": "joint 1 (the sliding plane)",
    "infinite": "{joint} infinite", "finite": "{joint} of {mean} {unit}",
    "sampled": "{joint} of mean {mean} {unit}, sampled",
}


def _same(text: str) -> str:
    return text


def bench_get(workspace: Workspace, project_id: str, translate: Translate | None = None) -> dict:
    """RF-20: the persistence and the bench design (internal units), whether the analysis is probabilistic (they act
    only then: RF-1, RF-8) and what keeps them off (RF-6), or None."""

    from ogr_suprablock.core.bench.model import blocked
    from ogr_suprablock.core.bench.section import BENCH

    translate = translate or _same
    project = workspace.get(project_id).project
    reason = blocked(project)
    return {"units": project.units, **BENCH.write(project.section("bench")),
            "probabilistic": bool(project.section("settings").probabilistic),
            "blocked": reason.render(translate) if reason is not None else None}


def bench_set(workspace: Workspace, project_id: str, persistence: Mapping | None = None,
              design: Mapping | None = None, compute: bool | None = None) -> dict:
    """RF-20: one step «Bench design» with the fields of ``persistence`` and ``design`` given (as :func:`bench_get`
    writes them; the others stay), read again whole and checked by their path (``bench.design.cells``). Turning the
    persistence or the bench design on with a tension crack or a basal joint is refused (RF-6)."""

    from ogr_suprablock.core.bench.model import blocked
    from ogr_suprablock.core.bench.section import BENCH

    document = workspace.get(project_id)
    project = document.project
    written = BENCH.write(project.section("bench"))
    for group, given in (("persistence", persistence), ("design", design)):
        if given is not None:
            merged = dict(written[group])
            for key, value in given.items():
                merged[key] = {**merged[key], **value} if isinstance(merged.get(key), dict) and isinstance(value, dict) \
                    else value
            written[group] = merged
    bench = BENCH.read(written, "bench")
    before = project.section("bench")
    turned_on = (bench.persistence.active and not before.persistence.active) or (bench.design.active
                                                                                and not before.design.active)
    reason = blocked(project)
    if turned_on and reason is not None:
        raise ApiError(reason)
    document.edit(STEP, project.with_section("bench", bench))
    recompute(workspace, project_id, compute)
    return bench_get(workspace, project_id)


def _bench_data(workspace: Workspace, project_id: str, analysis: str) -> Mapping:
    if analysis not in FAILURES:
        raise ApiError(say("field.choice", path="analysis", found=str(analysis), allowed=", ".join(FAILURES)))
    data = current_data(workspace.get(project_id), analysis)
    if "bench" not in data:
        raise ApiError(say("bench.no_result", analysis=Term(NAMES[analysis])))
    return data["bench"]


def first_note(bench: Mapping, analysis: str, units: str, places: int, translate: Translate) -> str | None:
    """R01-37, RF-3: how the first analysis of the bench design ``bench`` (as the result keeps it) was computed: without
    the persistence (infinite joints), or its spacing, the definition of the length and the length of each joint (in
    the planar failure only joint 1, the sliding plane: spec 013, RF-3). None for the toppling, which takes no
    persistence (spec 013, RF-7). A result written before R01-37 has no ``persistence_applied``: its first analysis
    applied the persistence written, ticked or not."""

    from ogr_suprablock.core.probabilistic.distribution import read_optional

    if analysis == "toppling":
        return None
    if not bench.get("persistence_applied", True):
        return translate(TEXTS["first_off"])
    persistence = bench["persistence"]
    joints = []
    for key in ("joint_1",) if analysis == "planar" else ("joint_1", "joint_2"):
        joint = persistence[key]
        name = translate(TEXTS["sliding_plane" if analysis == "planar" else key])
        if not joint["active"]:
            joints.append(translate(TEXTS["infinite"]).format(joint=name))
            continue
        distribution = read_optional(joint["distribution"], key)
        kind = "sampled" if distribution is not None and distribution.varies() else "finite"
        mean = _text(shown(joint["mean"], "length", units), places, "")
        joints.append(translate(TEXTS[kind]).format(joint=name, mean=mean, unit=unit_symbol(units, "length")))
    return translate(TEXTS["first_on"]).format(spacing=translate(TEXTS[persistence["spacing"]]),
                                               length=translate(TEXTS[persistence["length"]]), joints="; ".join(joints))


def _text(value, places: int, missing: str) -> str:
    return missing if value is None else str(write(value, places, ""))


def bench_table(workspace: Workspace, project_id: str, analysis: str, angle: float | None = None,
                translate: Translate | None = None) -> dict:
    """RF-11 to RF-16, RF-19: the bench design of the current result of ``analysis`` as two tables in the units of the
    project: ``angles`` (one row per bench face angle of the series: the angle at 90° added for the normalized frequency
    is left out) and ``cells`` of the angle ``angle`` (by default the first one computed; none for the toppling), each
    with ``header``, ``values`` (numbers; None where there is none) and ``texts`` (with the decimals of the display
    options and «not applicable», «no block fails», «unreliable…» where they apply); and the recommended angles."""

    from ogr_suprablock.core.bench.model import RELIABLE_CELL

    translate = translate or _same
    document = workspace.get(project_id)
    project = document.project
    units = project.units
    decimals = decimals_of(project)
    data = current_data(document, analysis) if analysis in FAILURES else None
    bench = _bench_data(workspace, project_id, analysis)
    design_fs = float(data.get("design_fs", 1.0))
    length, volume = unit_symbol(units, "length"), unit_symbol(units, "volume")
    places = {"length": decimals.of(Quantity.LENGTH), "volume": decimals.of(Quantity.VOLUME),
              "angle": decimals.of(Quantity.ANGLE), "ratio": 4}
    threshold = f"{bench['threshold']:g}"
    keys = ("angle", "bench_width", "generated", "valid", "failed", "probability_of_failure", "probability_of_sliding",
            "normalized", "mean_volume", "backbreak", "spill", "minimum_width")
    header = [translate(TEXTS[k]).format(unit=volume if k == "mean_volume" else length, fs=f"{design_fs:g}",
                                         threshold=threshold) for k in keys]
    kinds = {"angle": ("angle", None), "bench_width": ("length", "length"), "generated": (None, None),
             "valid": (None, None), "failed": (None, None), "probability_of_failure": ("ratio", None),
             "probability_of_sliding": ("ratio", None), "normalized": ("ratio", None),
             "mean_volume": ("volume", "volume"), "backbreak": ("length", "length"), "spill": ("length", "length"),
             "minimum_width": ("length", "length")}
    blocks = analysis != "toppling"
    rows, texts, skipped = [], [], []
    for item in bench["angles"]:
        if not item.get("in_series", True):
            continue
        if item.get("skipped") is not None:
            said = Said(item["skipped"]["code"], item["skipped"]["fields"])
            skipped.append(said.render(translate))
            continue
        values, written = [], []
        for key in keys:
            value = item.get(key)
            kind, quantity = kinds[key]
            if quantity is not None:
                value = shown(value, quantity, units)
            values.append(value)
            if value is None:
                missing = translate(TEXTS["not_applicable"])
                if key == "minimum_width" and blocks:
                    missing = translate(TEXTS["no_failures"])
                written.append(missing)
            elif kind is None:
                written.append(str(int(value)))
            else:
                written.append(_text(value, places[kind], ""))
        if blocks and item.get("no_failures"):
            written[keys.index("minimum_width")] = translate(TEXTS["no_failures"])
        rows.append(values)
        texts.append(written)
    computed = [a for a in bench["angles"] if a.get("in_series", True) and a.get("skipped") is None]
    out = {"analysis": analysis, "units": units, "header": header, "values": rows, "texts": texts,
           "skipped": skipped, "angles": [a["angle"] for a in computed], "steepest": bench["steepest"],
           "normalized_angle": bench["normalized_angle"], "threshold": bench["threshold"],
           "persistence": bench["persistence"], "cells": None, "angle": None,
           "second_note": translate(TEXTS["second"]) if bench.get("second") else None,
           # R01-37, RF-3: the persistence of the first analysis (the docstring is text of the MCP contract)
           "persistence_applied": bool(bench.get("persistence_applied", True)) and analysis != "toppling",
           "first_note": first_note(bench, analysis, units, places["length"], translate)}
    if not blocks or not computed:
        return out
    chosen = computed[0] if angle is None else next((a for a in computed if abs(a["angle"] - float(angle)) < 1e-9),
                                                    None)
    if chosen is None:
        raise ApiError(say("bench.no_angle", angle=f"{angle:g}"))
    cells = chosen["cells"]
    count = len(cells["valid"])
    width = float(chosen["bench_width"])
    generated = chosen["generated"]
    cell_header = [translate(TEXTS[k]).format(unit=length) for k in ("cell", "valid", "occurrence", "cumulative",
                                                                    "second_valid", "sliding", "failure")]
    cell_values, cell_texts, cumulative = [], [], 0.0
    for k in range(count):
        top = shown(width * (k + 1) / count, "length", units)
        occurrence = cells["valid"][k] / generated if generated else 0.0
        cumulative += occurrence
        second_valid = cells["second_valid"][k] if cells["second_valid"] is not None else None
        sliding = None
        if second_valid:
            sliding = cells["second_failed"][k] / second_valid
        failure = occurrence * sliding if sliding is not None else None
        cell_values.append([top, cells["valid"][k], occurrence, cumulative, second_valid, sliding, failure])
        sliding_text = _text(sliding, 4, translate(TEXTS["not_applicable"]))
        if second_valid is not None and second_valid < RELIABLE_CELL:
            sliding_text += " (" + translate(TEXTS["unreliable"]).format(count=RELIABLE_CELL) + ")"
        cell_texts.append([_text(top, places["length"], ""), str(cells["valid"][k]), _text(occurrence, 4, ""),
                           _text(cumulative, 4, ""), "" if second_valid is None else str(second_valid), sliding_text,
                           _text(failure, 4, translate(TEXTS["not_applicable"]))])
    out.update(angle=chosen["angle"], cells={"header": cell_header, "values": cell_values, "texts": cell_texts,
                                             "reliable": RELIABLE_CELL})
    return out
