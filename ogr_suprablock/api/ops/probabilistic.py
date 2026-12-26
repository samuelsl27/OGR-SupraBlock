# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The probabilistic analysis without a window (spec 012, RF-19, RF-21; plan, «API»).

The settings of the statistics go with the other settings (``settings_set``) and the distributions with the operations
of their section (``slope_geometry_set``, ``slope_properties_set``, ``point_loads_set``, ``pressure_loads_set``,
``seismic_load_set``, ``force_application_set``, and
the joint properties and sets as the file writes them). Here: the random variables of the project, the summary of each
failure (with the cap of RF-14 when asked) and the model of one sample. Values in internal units; names in English
unless the caller gives ``translate``. Spec 017 exposes these by MCP.
"""

from __future__ import annotations

from typing import Callable, Mapping

from ogr_suprablock.api.ops.results import NAMES, current_data
from ogr_suprablock.api.workspace import ApiError, Workspace
from ogr_suprablock.core.messages import ProjectError, Term, say
from ogr_suprablock.core.project.sections import SECTIONS

Translate = Callable[[str], str]
#: the failures a probabilistic analysis samples (``core.probabilistic.run.FAILURES``; the calculation is imported when
#: an operation is called, not when the program starts: spec 001, «Rendimiento»)
FAILURES = ("wedge", "planar", "toppling")


def _same(text: str) -> str:
    return text


def random_variables_get(workspace: Workspace, project_id: str, translate: Translate | None = None) -> dict:
    """RF-2 to RF-4, RF-6: the variables the analysis samples now, each with its columns (key, name and quantity), its
    distribution (as the file writes it; None for an orientation) and its mean, and the correlations; or why a
    distribution is not valid. Whether the analysis is probabilistic is said apart: the variables are those it would
    sample."""

    from ogr_suprablock.core.probabilistic.variables import random_variables

    translate = translate or _same
    project = workspace.get(project_id).project
    settings = project.section("settings")
    try:
        variables, correlations = random_variables(project)
    except ProjectError as error:
        return {"probabilistic": settings.probabilistic, "variables": [], "correlations": [],
                "problem": error.said.render(translate)}
    from ogr_suprablock.core.probabilistic.distribution import write_distribution

    out = []
    for variable in variables:
        out.append({"key": variable.key,
                    "columns": [{**c.as_dict(), "label": c.name.render(translate)} for c in variable.columns],
                    "distribution": write_distribution(variable.distribution) if variable.distribution else None,
                    "mean": variable.mean})
    return {"probabilistic": settings.probabilistic, "variables": out, "problem": None,
            "correlations": [{"first": c.first, "second": c.second, "coefficient": c.coefficient}
                             for c in correlations]}


def _probabilistic_data(workspace: Workspace, project_id: str, analysis: str) -> Mapping:
    if analysis not in FAILURES:
        raise ApiError(say("field.choice", path="analysis", found=str(analysis), allowed=", ".join(FAILURES)))
    data = current_data(workspace.get(project_id), analysis)
    if "probabilistic" not in data:
        raise ApiError(say("probabilistic.no_result", analysis=Term(NAMES[analysis])))
    return data


def probabilistic_summary(workspace: Workspace, project_id: str, analysis: str | None = None,
                          cap: float | None = None, uncapped: bool = False) -> dict:
    """RF-11, RF-13, RF-14, RF-17, RF-19: the summary of each failure with a current probabilistic result (or of
    ``analysis``): the counts, the probabilities, the statistics of the factors capped (``cap``, and ``capped``: how many
    take it), the reliability indices, the method, the samples and the seed used. Without ``cap``, that of 100 in the
    wedge and the planar failure and none in the toppling, whose search has its own limit; a ``cap`` is of the toppling
    only when it is the ``analysis`` asked for. With ``uncapped``, the statistics of the finite factors. With a
    basal joint a pair of joints may form several wedges: it counts once per sample, with the least of their factors, and
    fails once however many of them do (``by_combination``)."""

    from ogr_suprablock.core.probabilistic.summary import DEFAULT_CAP, default_cap, summary

    document = workspace.get(project_id)
    keys = (analysis,) if analysis is not None else tuple(
        a for a in FAILURES if a in document.results and document.results[a].data is not None
        and "probabilistic" in document.results[a].data and document.results[a].is_current(document.project))
    if analysis is None and not keys:
        raise ApiError(say("probabilistic.not_probabilistic"))
    if cap is not None and not (float(cap) > 0.0):
        raise ApiError(say("field.positive", path="cap", found=f"{cap}"))
    if cap is not None and uncapped:
        raise ApiError(say("probabilistic.cap_and_uncapped"))
    out = {}
    for key in keys:
        data = _probabilistic_data(workspace, project_id, key)
        found = data["probabilistic"]
        used = None if uncapped else default_cap(key)  # review R02-09, RF-1
        if cap is not None and (used is not None or analysis == key):
            used = float(cap)
        out[key] = {"capped": 0, **summary(data, key, used), "method": found["method"],
                    "samples": found["samples"], "seed": found["seed"], "no_variables": found["no_variables"],
                    "min_fs": data.get("min_fs"), "critical": data.get("critical")}
    return {"units": document.project.units, "default_cap": DEFAULT_CAP, "summaries": out}


def probabilistic_sample(workspace: Workspace, project_id: str, sample: int, analysis: str | None = None) -> dict:
    """RF-16, RF-21: the model of the sample ``sample`` (from 1) of the current probabilistic result of ``analysis`` (the
    first failure with one by default), as the file writes it, and its values by variable. The factor of a random shear
    strength (``property.<key>.strength``, review R02-19) is only in the values: the file has no field for it."""

    from ogr_suprablock.core.probabilistic.run import sample_model

    document = workspace.get(project_id)
    if analysis is None:
        analysis = next((a for a in FAILURES if a in document.results and document.results[a].data is not None
                         and "probabilistic" in document.results[a].data), "wedge")
    data = _probabilistic_data(workspace, project_id, analysis)
    found = data["probabilistic"]
    if isinstance(sample, bool) or not isinstance(sample, int) or not 1 <= sample <= found["samples"]:
        raise ApiError(say("probabilistic.no_sample", sample=sample, samples=found["samples"]))
    model = sample_model(document.project, data, sample)
    names = [v["key"] for v in found["variables"]]
    return {"sample": sample, "units": model.units, "seed": found["seed"],
            "values": dict(zip(names, found["values"][sample - 1])),
            "model": {key: SECTIONS[key].write(value) for key, value in model.sections.items()}}
