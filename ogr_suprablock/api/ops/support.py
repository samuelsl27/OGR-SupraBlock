# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""Read and change the support of the slope (spec 009, RF-2, RF-22, RF-24; plan, «API»).

One operation per dialog, each one named step of the history (none when nothing changes). Values in internal units
(degrees, kN, kN/m, kPa, kN/m³, m). A change is read again whole, so it is checked as a file is, by its path
(``support.patterns[0].horizontal_spacing``), and a refused one leaves the model as it was. A bolt property that a
pattern or a spot bolt uses cannot be taken away (RF-4). The box of the force couple of the toppling is a project
setting (``settings_set(bolt_force_couple=…)``, RF-14). Spec 017 exposes these by MCP.
"""

from __future__ import annotations

from typing import Any, Callable, Mapping, Sequence

from ogr_coreblock.units import Quantity
from ogr_coreblock.units.convert import from_internal

from ogr_suprablock.api import units as unit_systems
from ogr_suprablock.api.ops.project import project_summary, recompute
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.messages import ProjectError, say
from ogr_suprablock.core.project.compute import ANALYSES
from ogr_suprablock.core.project.document import State
from ogr_suprablock.core.support.model import BoltPattern, SpotBolt, Support
from ogr_suprablock.core.support.section import SUPPORT

#: the names of the steps (texts of the interface, RF-22)
PROPERTIES_STEP = "Bolt properties"
PATTERNS_STEP = "Bolt patterns"
SPOT_BOLTS_STEP = "Spot bolts"
SHOTCRETE_STEP = "Shotcrete"

#: R03-04: what the search of the spacing of a pattern gave, by :func:`search_of` (texts of the interface)
SEARCH_TEXTS: dict[str, str] = {
    "found": "A spacing with which every block reaches the design factor of safety was found, and it is applied",
    "without_bolts": "The design factor of safety {design} is reached without bolts: the largest spacing searched, "
                     "{spacing}, is applied",
    "not_found": "No spacing of the bolt pattern reaches the design factor of safety {design}: the least, {spacing}, is "
                 "applied, with a factor of safety of {fs}",
    "not_searched": "This calculation searched no spacing: it uses the one given",
    "not_computed": "The optimization finds the spacing of this pattern, and there is no result that belongs to the "
                    "model: compute first",
    # the block that prevents it, after «not_found»
    "blocking_block": "; it is prevented by block {block} of the analysis {analysis}, of {volume}",
    "blocking_joint": "; it is prevented by the toppling: {joint}",
}
#: the most decimals of a spacing the calculation applied (a tenth of a millimetre)
_MOST_DECIMALS = 4


def _current_data(document) -> Mapping | None:
    """The data of a result of the model in use, the first of the failures that has one: all those of a model are
    computed with the same support (the search is kept by the fingerprint of the model)."""

    for key in ANALYSES:
        result = document.results.get(key)
        if document.state_of(key) is State.CURRENT and result is not None and result.data is not None:
            return result.data
    return None


def applied_spacings(document) -> list[dict] | None:
    """R03-04, RF-1, RF-4, RF-5: the horizontal and vertical spacing (m) of each pattern the results of the model were
    computed with, read from the results: with the optimization on, the model keeps the spacing typed, which the
    calculation does not use. None when no result belongs to the model."""

    data = _current_data(document)
    if data is None:
        return None
    return [{name: pattern[name] for name in ("horizontal_spacing", "vertical_spacing")}
            for pattern in (data.get("support") or {}).get("patterns") or ()]


def search_of(document) -> dict | None:
    """R03-04, RF-2 to RF-5: what the search of the spacing gave, None when no pattern has its optimization on.
    ``state``: ``found``, ``without_bolts``, ``not_found``, ``not_searched`` (the calculation used the spacing given) or
    ``not_computed`` (no result belongs to the model); ``found``: whether the spacing applied meets the design factor of
    safety (None without a search); that factor, the least one of each failure and, when it is not met, the block that
    prevents it (``governing``; of a toppling, ``block`` is the ID of its row and ``joint`` its joint)."""

    project = document.project
    if not any(p.optimize for p in project.section("support").patterns):
        return None
    out = {"state": "not_computed", "found": None, "design_fs": project.section("settings").design_fs, "least_fs": {},
           "governing": None}
    data = _current_data(document)
    if data is None:
        return out
    given = data.get("optimization")
    if given is None or given.get("horizontal_spacing") is None:  # probabilistic, or several patterns
        return {**out, "state": "not_searched"}
    state = "not_found" if not given["found"] else "without_bolts" if given.get("without_bolts") else "found"
    governing = given.get("governing")
    if governing is not None:
        governing = dict(governing)
        if governing["analysis"] == "toppling":
            row = _toppling_row(document, governing["block"])
            governing["joint"] = None if row is None else row["joint"]
    return {**out, "state": state, "found": bool(given["found"]), "design_fs": given["design_fs"],
            "least_fs": dict(given["least_fs"]), "governing": governing}


def _toppling_row(document, block) -> Mapping | None:
    result = document.results.get("toppling")
    if document.state_of("toppling") is not State.CURRENT or result is None or result.data is None:
        return None
    return next((r for r in result.data.get("orientations") or () if r.get("id") == block), None)


def written_spacing(project, value: float) -> str:
    """A spacing the calculation applied, in the unit of the project («0.3333 m»): with the decimals of the display and,
    when they round it, as many more as it needs, up to four (spec 016, decision 16)."""

    from ogr_suprablock.api.ops.results import decimals_of

    number = float(from_internal(float(value), Quantity.LENGTH, unit_systems.system(project.units)))
    places = decimals_of(project).of(Quantity.LENGTH)
    while places < _MOST_DECIMALS and abs(round(number, places) - number) > 1e-9 * abs(number):
        places += 1
    return unit_systems.write(value, Quantity.LENGTH, project.units, places)


def written_spacings(project, spacing: Mapping) -> str:
    """«0.50 m × 0.3333 m»: the horizontal and the vertical spacing of a pattern."""

    return " × ".join(written_spacing(project, spacing[name]) for name in ("horizontal_spacing", "vertical_spacing"))


def search_text(document, translate: Callable[[str], str] = lambda text: text) -> str:
    """The sentence of :func:`search_of` in the units and the decimals of the project, "" without a search to tell; when
    no spacing meets the design factor of safety, with the block that prevents it (R03-04, RF-3)."""

    from ogr_suprablock.api.ops.results import NAMES, decimals_of
    from ogr_suprablock.core.views.columns import context, toppling_row_name

    found = search_of(document)
    if found is None:
        return ""
    project, state = document.project, found["state"]
    if state not in ("not_found", "without_bolts"):
        return translate(SEARCH_TEXTS[state])

    def number(value, quantity: Quantity) -> str:
        return unit_systems.write(value, quantity, project.units, decimals_of(project).of(quantity))

    [spacing] = applied_spacings(document)
    governing = found["governing"]
    text = translate(SEARCH_TEXTS[state]).format(
        design=f"{found['design_fs']:g}", spacing=written_spacings(project, spacing),
        fs="" if governing is None else number(governing["fs"], Quantity.SAFETY_FACTOR))
    if governing is None:
        return text
    if governing["analysis"] == "toppling":
        row = _toppling_row(document, governing["block"])
        name = toppling_row_name(row, context(project)).shown(translate) if row is not None else str(governing["block"])
        return text + translate(SEARCH_TEXTS["blocking_joint"]).format(joint=name)
    return text + translate(SEARCH_TEXTS["blocking_block"]).format(
        block=governing["block"], analysis=translate(NAMES[governing["analysis"]]),
        volume=number(governing["volume"], Quantity.VOLUME))


def support_get(workspace: Workspace, project_id: str) -> dict:
    """The support as the file writes it, the unit system of the project (for display only), the design standard,
    who uses each bolt property (the patterns and the spot bolts, numbers from 1) and the trend and plunge of the normal
    of each face towards the rock (review R01-25, RF-4: what a bolt «normal to the face» uses; None if the slope is not
    one). ``applied_spacings``: the spacing of each pattern the current results were computed with; None when no result
    belongs to the model. With ``optimize`` on, that is the spacing to report: the one written in ``support`` is not used.
    ``optimization``: what the search gave (``found``, ``design_fs``, ``least_fs``, the block that prevents it and a
    ``message``); None when no pattern is optimized."""

    from ogr_suprablock.core.slope.geometry import normal_directions

    document = workspace.get(project_id)
    project = document.project
    support = project.section("support")
    search = search_of(document)
    standard = project.section("settings").design_standard
    users = {p.key: {"patterns": list(support.users(p.key)[0]), "spot_bolts": list(support.users(p.key)[1])}
             for p in support.bolt_properties}
    return {"units": project.units, "support": SUPPORT.write(support), "standard": standard.name,
            "design": standard.name != "none", "users": users,
            "bolt_force_couple": bool(project.section("settings").bolt_force_couple),
            "bolt_tension_only": bool(project.section("settings").bolt_tension_only),  # R02-15
            "normal_directions": normal_directions(project.section("slope")),
            # R03-04, RF-5
            "applied_spacings": applied_spacings(document),
            "optimization": None if search is None else {**search, "message": search_text(document)}}


def _change(workspace: Workspace, project_id: str, step: str, changes: Mapping[str, Any],
            compute: bool | None) -> dict:
    document = workspace.get(project_id)
    project = document.project
    support = SUPPORT.merged(project.section("support"), changes, "support")
    document.edit(step, project.with_section("support", support))
    recompute(workspace, project_id, compute)
    return {**project_summary(workspace, project_id), "support": support_get(workspace, project_id)}


def bolt_properties_set(workspace: Workspace, project_id: str, properties: Sequence[Mapping[str, Any]],
                        compute: bool | None = None) -> dict:
    """«Support > Bolt Properties…» (RF-4): the whole list, each as the file writes it (``key``, ``name``, ``colour``,
    ``kind``, ``parameters``, ``table``, ``active``, ``use_efficiency``, ``efficiency``, ``use_shear``,
    ``bonded_percent``: the bonded length of a ``grouted_dowel`` as a percentage of the length of each of its bolts, over
    0 and up to 100, or None to take the one of its ``parameters``, in m; left out, it stays as it was unless that one
    changes; and, in a probabilistic analysis, ``statistics``: the distributions of its parameters, review R01-31; a
    property given without them keeps those of its key); one step «Bolt properties». A property in use cannot be left out."""

    current = workspace.get(project_id).project.section("support")
    kept = {p.get("key") for p in properties if isinstance(p, Mapping)}
    for prop in current.bolt_properties:
        patterns, spots = current.users(prop.key)
        if prop.key not in kept and (patterns or spots):
            raise ProjectError(say("support.property_in_use", name=prop.name,
                                   patterns=", ".join(map(str, patterns)) or "—",
                                   spots=", ".join(map(str, spots)) or "—"))
    return _change(workspace, project_id, PROPERTIES_STEP, {"bolt_properties": list(properties)}, compute)


def _rows(given: Sequence[Mapping[str, Any]], default) -> list:
    """The rows given, each a field left out taking its default (the first property's key for the property)."""

    return [{**default, **row} if isinstance(row, Mapping) else row for row in given]


def bolt_patterns_set(workspace: Workspace, project_id: str, patterns: Sequence[Mapping[str, Any]],
                      compute: bool | None = None) -> dict:
    """«Support > Bolt Patterns…» (RF-5 to RF-7, RF-15): the whole list, each with ``property``, ``length``,
    ``orientation`` (``normal`` or ``trend_plunge``), ``trend``, ``plunge``, ``face`` (``slope_face`` or
    ``upper_face``), the spacings and offsets and the optimization (``optimize``, ``layout`` ``square`` or
    ``rectangle``, ``interval``, ``ratio``); a field left out takes its default. One step «Bolt patterns»."""

    first = workspace.get(project_id).project.section("support").bolt_properties[0].key
    default = SUPPORT.write(Support(patterns=(BoltPattern(first),)))["patterns"][0]
    return _change(workspace, project_id, PATTERNS_STEP, {"patterns": _rows(patterns, default)}, compute)


def spot_bolts_set(workspace: Workspace, project_id: str, bolts: Sequence[Mapping[str, Any]],
                   compute: bool | None = None) -> dict:
    """«Support > Spot Bolts…» (RF-9): the whole table, each with ``property``, ``length``, ``orientation``, ``trend``,
    ``plunge``, ``face`` and its position, ``horizontal`` (along the crest from the origin) and ``vertical`` (from the
    crest along the face); a field left out takes its default. One step «Spot bolts»."""

    first = workspace.get(project_id).project.section("support").bolt_properties[0].key
    default = SUPPORT.write(Support(spot_bolts=(SpotBolt(first),)))["spot_bolts"][0]
    return _change(workspace, project_id, SPOT_BOLTS_STEP, {"spot_bolts": _rows(bolts, default)}, compute)


def shotcrete_set(workspace: Workspace, project_id: str, apply: bool | None = None, thickness: float | None = None,
                  strength: float | None = None, unit_weight: float | None = None,
                  compute: bool | None = None) -> dict:
    """«Support > Shotcrete…» (RF-10): whether it is applied to the slope face, its thickness (m), shear strength (kPa)
    and unit weight (kN/m³), in part; one step «Shotcrete»."""

    given = {"apply": apply, "thickness": thickness, "strength": strength, "unit_weight": unit_weight}
    return _change(workspace, project_id, SHOTCRETE_STEP,
                   {"shotcrete": {k: v for k, v in given.items() if v is not None}}, compute)
