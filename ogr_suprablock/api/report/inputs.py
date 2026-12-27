# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The sections of the report with the data of the model (spec 016, RF-4 to RF-6; plan, «Capas y archivos»).

Each function takes the :class:`~ogr_suprablock.api.report.context.Context` and gives the body of its section, or None
when the section has no data (decision 6: it hides itself). The values are read as the file writes them (the
``write`` of each section, internal units) and written with the unit of the project (RF-6).
"""

from __future__ import annotations

from ogr_coreblock.design import FACTORS
from ogr_coreblock.strength import MODELS, WAVINESS
from ogr_coreblock.support import BOLT_PARAMETERS, BOLT_TYPES

from ogr_suprablock.api import units as unit_systems
from ogr_suprablock.api.ops.support import applied_spacings, search_of, search_text, written_spacing
from ogr_suprablock.api.report import html
from ogr_suprablock.api.report.context import Context
from ogr_suprablock.api.report.texts import (
    BOLT_PARAMETER_NAMES,
    DISTRIBUTION_NAMES,
    FACTOR_NAMES,
    GROUP_NAMES,
    JOINT_LABELS,
    LOAD_LABELS,
    PARAMETER_NAMES,
    SCALE_NAMES,
    SETTINGS_LABELS,
    SLOPE_GROUPS,
    SLOPE_LABELS,
    STANDARD_NAMES,
    SUPPORT_LABELS,
    VARIABLE_TEXTS,
    WATER_LABELS,
)
from ogr_suprablock.core.project.sections import SECTIONS
from ogr_suprablock.core.support.model import SQUARE

#: the quantity of the unit of a parameter of a strength model (OGR-CoreBlock 005 gives its unit in kPa or degrees)
_UNIT_QUANTITY = {"kPa": "stress", "°": "angle", "": "dimensionless"}
#: the quantity of the unit of a parameter of a bolt (OGR-CoreBlock 008)
_BOLT_QUANTITY = {"kN": "force", "kN/m": "force_per_length", "m": "length"}


def _written(ctx: Context, key: str) -> dict:
    return SECTIONS[key].write(ctx.project.section(key))


def _label(ctx: Context, table: dict, key: str) -> str:
    return ctx.t(table[key])


# ------------------------------------------------------------ the project settings (RF-5)


def mode_filter_text(ctx: Context, excludes) -> str:
    from ogr_suprablock.core.modes.model import OPTION_NAMES

    return ", ".join(ctx.t(OPTION_NAMES[k]) for k in excludes)


def minimum_text(ctx: Context, minimum: dict) -> str:
    """The minimum size of the blocks (review R01-12, RF-2): «volume: 0.10 m³; weight: 1.00 kN», "" without one."""

    quantities = {"volume": "volume", "weight": "weight"}
    return "; ".join(f"{ctx.t(SCALE_NAMES[m])}: {ctx.number(v, quantities[m])}" for m, v in minimum.items())


def scale_text(ctx: Context, limits: dict) -> str:
    """The limits of the scaling («trace length joint 1: 10.00 m, volume: 100.00 m³»)."""

    from ogr_suprablock.core.scale.model import WEDGE_PARAMETERS, PLANAR_PARAMETERS

    parameters = {**WEDGE_PARAMETERS, **PLANAR_PARAMETERS}
    parts = []
    for key, value in limits.items():
        measure, role, quantity = parameters[key]
        name = ctx.t(SCALE_NAMES[measure]) + (f" {ctx.t(SCALE_NAMES[role])}" if role else "")
        parts.append(f"{name}: {ctx.number(value, quantity)}")
    return ", ".join(parts)


def _planar_persistence(project) -> str:
    """The key of what the persistence measures in the planar failure of ``project`` (review R01-11, RF-2), as the
    geometry applies it (:func:`~ogr_suprablock.core.planar.geometry.by_largest_dimension`)."""

    from ogr_suprablock.core.bench.persistence import SMALL, limit_of
    from ogr_suprablock.core.planar.geometry import by_largest_dimension

    limit = limit_of(project)
    if not by_largest_dimension(limit):
        return "planar_persistence_section"
    return "planar_persistence_small" if limit.spacing == SMALL else "planar_persistence_large"


def project_settings(ctx: Context) -> str:
    from ogr_suprablock.core.bench.model import design_on, persistence_on
    from ogr_suprablock.core.modes.model import excludes
    from ogr_suprablock.core.project.compute import ANALYSES, versions

    project = ctx.project
    settings = project.section("settings")
    program, core = versions()
    t = ctx.t
    rows = [(t(SETTINGS_LABELS["program"]), f"OGR SupraBlock {program}"),
            (t(SETTINGS_LABELS["core"]), f"OGR-CoreBlock {core}"),
            (t(SETTINGS_LABELS["units"]), t(unit_systems.label(project.units))),
            (t(SETTINGS_LABELS["analyses"]), ", ".join(ctx.choice(k) for k in ANALYSES if settings.analyses.get(k))
             or t(SETTINGS_LABELS["none"])),
            (t(SETTINGS_LABELS["design_fs"]), ctx.number(settings.design_fs, "safety_factor")),
            (t(SETTINGS_LABELS["standard"]), t(STANDARD_NAMES.get(settings.design_standard.name,
                                                                  settings.design_standard.name))
             if settings.design_standard.predefined else settings.design_standard.name),
            (t(SETTINGS_LABELS["wedge_shape"]), ctx.choice(settings.block_shape)),
            (t(SETTINGS_LABELS["socket_wedges"]), ctx.yes(settings.socket_wedges)),
            (t(SETTINGS_LABELS["orientation_definition"]), ctx.choice(settings.orientation_definition)),
            (t(SETTINGS_LABELS["block_generation"]), ctx.choice(settings.block_generation)),
            (t(SETTINGS_LABELS["toppling_model"]), ctx.choice(settings.toppling_model)),  # spec 018, RF-16
            (t(SETTINGS_LABELS["bolt_force_couple"]), ctx.yes(settings.bolt_force_couple)),
            (t(SETTINGS_LABELS["bolt_tension_only"]), ctx.yes(settings.bolt_tension_only)),  # R02-15, RF-4
            (t(SETTINGS_LABELS["barton_bandis_limit"]), ctx.yes(settings.barton_bandis_limit)),  # R01-04, RF-5
            (t(SETTINGS_LABELS["analysis_type"]),
             t(SETTINGS_LABELS["probabilistic" if settings.probabilistic else "deterministic"]))]
    if settings.toppling_model == "block_flexure":  # spec 018, RF-16: the ratios only it uses
        application = project.section("loads").application
        rows.append((t(SETTINGS_LABELS["application_ratios"]),
                     " · ".join(ctx.number(v) for v in (application.sliding, application.shearing,
                                                         application.flexural))))
        # R01-01, RF-3 and RF-4: the calibrated moment and the cohesion without a push
        rows += [(t(SETTINGS_LABELS["flexure_moment"]), t(SETTINGS_LABELS["flexure_moment_value"])),
                 (t(SETTINGS_LABELS["flexure_cohesion"]), t(SETTINGS_LABELS["flexure_cohesion_value"]))]
    if settings.probabilistic:
        rows += [(t(SETTINGS_LABELS["sampling"]), ctx.choice(settings.sampling)),
                 (t(SETTINGS_LABELS["samples"]), str(settings.samples)),
                 (t(SETTINGS_LABELS["seed"]), str(settings.seed) if settings.constant_seed
                  else t(SETTINGS_LABELS["seed_clock"]))]
    persistence = persistence_on(project)
    rows.append((t(SETTINGS_LABELS["persistence"]), ctx.choice("applied" if persistence else "not_applied")))
    if persistence and settings.analyses.get("planar"):
        rows.append((t(SETTINGS_LABELS["planar_persistence"]), t(SETTINGS_LABELS[_planar_persistence(project)])))
    rows.append((t(SETTINGS_LABELS["bench_design"]), ctx.choice("applied" if design_on(project) else "not_applied")))
    found = excludes(project.section("mode_filter"))
    rows.append((t(SETTINGS_LABELS["mode_filter"]), mode_filter_text(ctx, found) if found
                 else ctx.choice("not_applied")))
    rows.append((t(SETTINGS_LABELS["minimum_size"]), minimum_text(ctx, project.section("mode_filter").minimum.active())
                 or t(SETTINGS_LABELS["none"])))  # review R01-12, RF-2
    scale = project.section("scale")
    limits = {f"{a}": scale.of(a).active() for a in ("wedge", "planar")}
    scaled = "; ".join(f"{ctx.choice(a)}: {scale_text(ctx, found)}" for a, found in limits.items() if found)
    rows.append((t(SETTINGS_LABELS["scaling"]), scaled or ctx.choice("not_applied")))
    applied = project.section("views").active_filter()
    rows.append((t(SETTINGS_LABELS["result_filter"]), t(applied.name) if applied is not None
                 else t(SETTINGS_LABELS["none"])))
    body = html.pairs(rows)
    standard = settings.design_standard
    if standard.name != "none" or not standard.predefined:
        body += html.heading(3, t(SETTINGS_LABELS["factors"]))
        body += ctx.grid([t(SETTINGS_LABELS[k]) for k in ("group", "factor", "symbol", "value")],
                          [[t(GROUP_NAMES.get(info.group, info.group)), t(FACTOR_NAMES.get(info.key, info.key)),
                            info.symbol, ctx.number(value, "dimensionless")]
                           for info, value in zip(FACTORS, standard.factors)], numbers=(3,))
    if settings.probabilistic:  # R01-10, RF-1
        body += random_variables(ctx)
    return body


# ------------------------------------------------------------ the random variables (R01-10, RF-1)


def _compound_unit(key: str) -> str:
    """The unit of a parameter of a strength model whose unit is compound (the a of the power curve, kPa^(1−b))."""

    parameter = key.split(".")[-1]
    return next((p.unit for info in MODELS.values() for p in info.parameters if p.key == parameter and "^" in p.unit),
                "")


def _writer(ctx: Context, key: str, quantity: str, power: float):
    """How a value of the variable ``key`` and how a distance between two of its values are written: with the unit
    of its quantity; a distance of a coordinate (an elevation) as a length; the a of the power curve in its compound
    unit, unconverted, as «Joint Properties» writes it."""

    if power != 1.0:
        unit = _compound_unit(key)
        same = lambda value: f"{ctx.number(value)} {unit}".strip()  # noqa: E731
        return same, same
    found = quantity or "dimensionless"
    distance = "length" if found == "coordinate" else found
    return (lambda value: ctx.number(value, found)), (lambda value: ctx.number(value, distance))


def _distribution_row(ctx: Context, name: str, distribution, mean: float, key: str, quantity: str,
                      power: float = 1.0) -> list[str]:
    """A row of the table: the name, the kind, the mean (the value of the datum), the standard deviation (only the
    kinds that take one: OGR-CoreBlock 010, ``DISTRIBUTIONS[kind].uses_std``), the relative minimum and maximum as the
    editor of the distribution takes them (OGR-CoreBlock 016) and the limits they give, mean − minimum and mean +
    maximum (OGR-CoreBlock 010, RF-1)."""

    from ogr_coreblock.statistics import DISTRIBUTIONS

    from ogr_suprablock.core.probabilistic.distribution import kinds

    value, distance = _writer(ctx, key, quantity, power)
    uses_std = DISTRIBUTIONS[kinds()[distribution.kind]].uses_std
    low, high = float(distribution.relative_minimum), float(distribution.relative_maximum)
    return [name, ctx.t(DISTRIBUTION_NAMES.get(distribution.kind, distribution.kind)), value(mean),
            distance(distribution.std) if uses_std else "—", distance(low), distance(high), value(mean - low),
            value(mean + high)]


def _strength_row(ctx: Context, name: str, distribution) -> list[str]:
    """The row of a random shear strength (review R02-19): the factor over the strength of the mean parameters, of mean
    1; it is not truncated, so it has no limits to write."""

    return [name, ctx.t(DISTRIBUTION_NAMES[distribution.kind]), ctx.number(1.0, "dimensionless"),
            ctx.number(distribution.std, "dimensionless"), "—", "—", "—", "—"]


def _fisher_row(ctx: Context, name: str, option: str, given: float, dip: float, dip_direction: float) -> list[str]:
    """The row of an orientation drawn from a Fisher distribution (Fisher 1953): what the user gave, θ or K, and the
    other from it, K = (81°/θ)² and θ = 81°/√K (Butler 1992, OGR-CoreBlock 010's ``fisher_k``); the mean, the dip
    and the dip direction of the plane."""

    import math

    from ogr_coreblock.statistics import fisher_k

    from ogr_suprablock.core.joints.model import FISHER_K

    if option == FISHER_K:
        k, theta = given, 81.0 / math.sqrt(given)
        text = f"K = {ctx.number(k)} (θ = {ctx.number(theta, 'angle')})"
    else:
        theta, k = given, float(fisher_k(given).value[0])
        text = f"θ = {ctx.number(theta, 'angle')} (K = {ctx.number(k)})"
    mean = f"{ctx.number(dip, 'angle')} / {ctx.number(dip_direction, 'angle')}"
    return [name, f"Fisher, {text}", mean, "—", "—", "—", "—", "—"]  # a proper name, the same in every language


def _orientation_rows(ctx: Context, variable) -> list[list[str]]:
    from ogr_suprablock.core.joints.model import BASAL_KEY, FISHER

    _head, set_key, row = variable.key.split(".")
    joints = ctx.project.section("joints")
    family = joints.basal_set() if set_key == BASAL_KEY else next(f for f in joints.families if f.key == set_key)
    orientation = family.orientations[int(row)]
    if family.statistics == FISHER:
        fields = variable.columns[0].name.fields
        name = ctx.t(VARIABLE_TEXTS["fisher_basal"]).format(row=fields["row"]) if "row" in fields \
            else ctx.t(VARIABLE_TEXTS["fisher_joint"]).format(number=fields["number"])
        return [_fisher_row(ctx, name, family.fisher_option, float(orientation.fisher), orientation.dip,
                            orientation.dip_direction)]
    out = []
    for column, distribution, mean in ((variable.columns[0], orientation.dip_stats, orientation.dip),
                                       (variable.columns[1], orientation.dip_direction_stats,
                                        orientation.dip_direction)):
        if distribution is not None and distribution.varies():  # the other one is its mean
            out.append(_distribution_row(ctx, column.name.render(ctx.t), distribution, mean, column.key, "angle"))
    return out


def random_variables(ctx: Context) -> str:
    """R01-10, RF-1: the random variables the probabilistic analysis samples (spec 012, ``random_variables``: those of
    the data used, in the order of the work flow) with what mounts each again, and the correlations it applies; the
    reason when a distribution is not one."""

    from ogr_suprablock.core.messages import ProjectError
    from ogr_suprablock.core.probabilistic.variables import random_variables as sampled

    t = ctx.t
    body = html.heading(3, t(VARIABLE_TEXTS["title"]))
    try:
        variables, correlations = sampled(ctx.project)
    except ProjectError as error:
        return body + html.paragraph(error.said.render(t), "warning")
    if not variables:
        return body + html.paragraph(t(VARIABLE_TEXTS["none"]), "note")
    rows = []
    for variable in variables:
        if variable.key.startswith("orientation."):
            rows += _orientation_rows(ctx, variable)
        elif variable.key == "slope.tension_crack.orientation":  # review R02-25, RF-1d
            slope = ctx.project.section("slope")
            found, crack = slope.crack_statistics, slope.tension_crack
            rows.append(_fisher_row(ctx, t(VARIABLE_TEXTS["fisher_crack"]), found.fisher_option, float(found.fisher),
                                    crack.dip, crack.dip_direction))
        else:
            column = variable.columns[0]
            if variable.key.startswith("property.") and variable.key.endswith(".strength"):
                rows.append(_strength_row(ctx, column.name.render(t), variable.distribution))
                continue
            rows.append(_distribution_row(ctx, column.name.render(t), variable.distribution, variable.mean,
                                          variable.key, column.quantity, column.power))
    header = [t(VARIABLE_TEXTS[k]) for k in ("variable", "distribution", "mean", "std", "relative_minimum",
                                             "relative_maximum", "minimum", "maximum")]
    body += ctx.grid(header, rows, numbers=(2, 3, 4, 5, 6, 7))
    if correlations:
        names = {c.key: c.name.render(t) for v in variables for c in v.columns}
        body += html.heading(3, t(VARIABLE_TEXTS["correlations"]))
        body += ctx.grid([t(VARIABLE_TEXTS[k]) for k in ("first", "second", "coefficient")],
                         [[names[c.first], names[c.second], ctx.number(c.coefficient)] for c in correlations],
                         numbers=(2,))
    return body


# ------------------------------------------------------------ the slope (spec 002)


def slope(ctx: Context) -> str:
    data = _written(ctx, "slope")
    t = ctx.t
    face, upper, base, crack = data["face"], data["upper_face"], data["base"], data["tension_crack"]
    rows: list[tuple[str, str]] = []
    shaded: list[int] = []

    def group(key):
        shaded.append(len(rows))
        rows.append((t(SLOPE_GROUPS[key]), ""))

    def row(key, value):
        rows.append((_label(ctx, SLOPE_LABELS, key), value))

    group("face")
    row("dip", ctx.number(face["dip"], "angle"))
    row("dip_direction", ctx.number(face["dip_direction"], "angle"))
    row("height", ctx.number(face["height"], "length"))
    row("overhanging", ctx.yes(face["overhanging"]))
    # review R01-25, RF-2: the automatic length says the length it gives the planar failure and the toppling (review
    # R02-04, RF-2: 25 of the unit of length of the project)
    automatic = unit_systems.short(data["automatic_length"], "length", ctx.units)
    row("length", t(SLOPE_LABELS["length_automatic"]).format(length=automatic) if face["use_default_length"]
        else ctx.number(face["length"], "length"))
    group("upper_face")
    row("dip", ctx.number(upper["dip"], "angle"))
    row("dip_direction", ctx.number(upper["dip_direction"], "angle"))
    row("bench_width", t(SLOPE_LABELS["length_auto"]) if upper["use_default_bench_width"]
        else ctx.number(upper["bench_width"], "length"))
    group("base")
    row("inclination", ctx.number(base["inclination"], "angle"))
    group("tension_crack")
    row("exists", ctx.yes(crack["exists"]))
    if crack["exists"]:
        row("dip", ctx.number(crack["dip"], "angle"))
        row("dip_direction", ctx.number(crack["dip_direction"], "angle"))
        row("distance", ctx.number(crack["distance"], "length"))
        if crack["use_minimum_area"]:
            row("minimum_area", ctx.number(crack["minimum_area"], "area"))
    group("material")
    row("unit_weight", ctx.number(data["material"]["unit_weight"], "unit_weight"))
    if ctx.project.section("settings").toppling_model == "block_flexure":  # spec 018, RF-16
        row("rock_friction_angle", ctx.number(data["material"]["rock_friction_angle"], "angle"))
        row("rock_cohesion", ctx.number(data["material"]["rock_cohesion"], "stress"))
        row("rock_tensile_strength", ctx.number(data["material"]["rock_tensile_strength"], "stress"))
    return html.pairs(rows, shaded)


# ------------------------------------------------------------ the joints (spec 003)


def _property_names(joints: dict) -> dict:
    return {p["key"]: p["name"] for p in joints["properties"]}


def joint_orientations(ctx: Context) -> str:
    joints = _written(ctx, "joints")
    names = _property_names(joints)
    t = ctx.t
    header = [t(JOINT_LABELS["joint"]), t(SLOPE_LABELS["dip"]), t(SLOPE_LABELS["dip_direction"]),
              t(JOINT_LABELS["property"])]
    # review R02-21, RF-2b: with several sets, the number in the set too, by which the results name a joint
    several = len(joints["families"]) > 1
    set_header = [header[0], t(JOINT_LABELS["in_set"]), *header[1:]] if several else header
    body = []
    number = 0
    for family in joints["families"]:
        body.append(html.heading(2, family["name"]))
        if not family["included"]:
            body.append(html.paragraph(t(JOINT_LABELS["set_excluded"]), "note"))
        rows = []
        for place, orientation in enumerate(family["orientations"], start=1):
            number += 1  # numbered in the order of the sets, counting the excluded ones (spec 003, RF-7)
            rows.append([str(number), *([str(place)] if several else []), ctx.number(orientation["dip"], "angle"),
                         ctx.number(orientation["dip_direction"], "angle"), names.get(orientation["property"], "")])
        body.append(ctx.grid(set_header, rows, numbers=(0, 1, 2, 3) if several else (0, 1, 2)))
        toppling = family["toppling"]
        body.append(html.pairs([
            (t(JOINT_LABELS["planar_settings"]), ""),
            (t(JOINT_LABELS["lateral_limits"]), ctx.number(family["planar"]["lateral_limits"], "angle")),
            (t(JOINT_LABELS["toppling_settings"]), ""),
            (t(JOINT_LABELS["spacing"]), ctx.number(toppling["spacing"], "length")),
            (t(JOINT_LABELS["toppling_limits"]), ctx.number(toppling["lateral_limits"], "angle")),
            (t(JOINT_LABELS["base_property"]), names.get(toppling["base_property"], ""))], shaded_rows=(0, 2)))
    basal = joints["basal"]["orientations"]
    if ctx.project.section("settings").block_shape == "basal_joint" and basal:
        body.append(html.heading(2, t(JOINT_LABELS["basal_set"])))
        body.append(ctx.grid(header, [[t(JOINT_LABELS["basal_joint"]).format(row=i), ctx.number(o["dip"], "angle"),
                                        ctx.number(o["dip_direction"], "angle"), names.get(o["property"], "")]
                                       for i, o in enumerate(basal, start=1)], numbers=(1, 2)))
    return "".join(body)


def joint_properties(ctx: Context) -> str:
    joints = _written(ctx, "joints")
    t = ctx.t
    models = {info.key: info for info in MODELS.values()}
    body = []
    for prop in joints["properties"]:
        info = models[prop["model"]]
        body.append(html.heading(2, prop["name"]))
        rows = [(t(JOINT_LABELS["model"]), f"{ctx.choice(prop['model'])} ({info.formula})")]
        for parameter, value in zip(info.parameters, prop["parameters"][prop["model"]]):
            quantity = _UNIT_QUANTITY.get(parameter.unit)
            text = ctx.number(value, quantity) if quantity else f"{ctx.number(value)} {parameter.unit}"
            name = f"{t(PARAMETER_NAMES[parameter.key])} ({parameter.symbol})" if parameter.key in PARAMETER_NAMES \
                else parameter.symbol
            rows.append((name, text))
        rows.append((f"{t(JOINT_LABELS['waviness'])} ({WAVINESS.symbol})", ctx.number(prop["waviness"], "angle")))
        water = prop["water"]
        rows.append((t(JOINT_LABELS["water"]), ctx.yes(water["apply"])))
        if ctx.project.section("water").groundwater.method == "custom_pressure":
            rows.append((t(JOINT_LABELS["water_custom"]), ctx.number(water["pressure"], "stress")))
        body.append(html.pairs(rows))
    return "".join(body)


# ------------------------------------------------------------ the water (spec 007)


def water(ctx: Context) -> str | None:
    data = _written(ctx, "water")
    ponded, ground, crack = data["ponded"], data["groundwater"], data["tension_crack"]
    if not ponded["apply"] and ground["method"] == "dry":
        return None
    t = ctx.t
    rows: list[tuple[str, str]] = [(t(WATER_LABELS["ponded"]), "")]
    shaded = [0]
    rows.append((t(WATER_LABELS["ponded"]), ctx.yes(ponded["apply"])))
    if ponded["apply"]:
        rows += [(t(WATER_LABELS["elevation"]), ctx.number(ponded["elevation"], "coordinate")),
                 (t(WATER_LABELS["unit_weight"]), ctx.number(ponded["unit_weight"], "unit_weight")),
                 (t(WATER_LABELS["enters_joints"]), ctx.yes(ponded["enters_joints"]))]  # review R02-10, RF-7
    shaded.append(len(rows))
    rows += [(t(WATER_LABELS["groundwater"]), ""), (t(WATER_LABELS["method"]), ctx.choice(ground["method"]))]
    enters = ponded["apply"] and ponded["enters_joints"]  # review R02-10: what the joints use then
    if ground["method"] == "dry" and enters:
        rows += [(t(WATER_LABELS["unit_weight"]), ctx.number(ground["unit_weight"], "unit_weight")),
                 (t(WATER_LABELS["tension_crack"]), ctx.yes(crack["apply"]))]
    elif ground["method"] != "dry":
        if ground["method"] == "elevation":
            rows.append((t(WATER_LABELS["elevation"]), ctx.number(ground["elevation"], "coordinate")))
        if ground["method"] == "percent_filled":  # review R01-30, RF-7
            rows.append((t(WATER_LABELS["percent"]), ctx.number(ground["percent"])))
            if not enters:
                rows.append((t(WATER_LABELS["peak"]), ctx.choice(ground["peak"])))
        rows += [(t(WATER_LABELS["unit_weight"]), ctx.number(ground["unit_weight"], "unit_weight")),
                 (t(WATER_LABELS["hu"]), ctx.number(ground["hu"])),
                 (t(WATER_LABELS["tension_crack"]), ctx.yes(crack["apply"]))]
        if ground["method"] == "custom_pressure" and crack["apply"]:
            rows.append((t(WATER_LABELS["pressure"]), ctx.number(crack["pressure"], "stress")))
    body = html.pairs(rows, shaded)
    if ground["method"] == "water_surface" and data["phreatic_surface"]:
        body += html.heading(3, t(WATER_LABELS["phreatic_surface"]))
        body += ctx.grid([t(WATER_LABELS["point"]), "x", "z"],
                          [[str(i), ctx.number(p[0], "coordinate"), ctx.number(p[1], "coordinate")]
                           for i, p in enumerate(data["phreatic_surface"], start=1)], numbers=(0, 1, 2))
    return body


# ------------------------------------------------------------ the loads (spec 008)


def loads(ctx: Context) -> str | None:
    data = _written(ctx, "loads")
    t = ctx.t
    pressures = [(k, data["pressure"][k]) for k in ("slope_face", "upper_face") if data["pressure"][k]["apply"]]
    seismic = data["seismic"]
    seismic_on = any(abs(float(seismic[k])) > 0.0 for k in ("horizontal", "vertical", "coefficient")) or \
        any(abs(float(v)) > 0.0 for v in seismic["vector"])
    points = data["point_loads"]
    if not pressures and not seismic_on and not points:
        return None
    standard = ctx.project.section("settings").design_standard.name != "none"
    from ogr_suprablock.core.slope.geometry import normal_directions

    normals = normal_directions(ctx.project.section("slope")) or {}

    def used(item: dict, face: str) -> tuple[str, str]:
        """Review R01-25, RF-1, RF-4: the trend and plunge a load uses, those of the normal of its face if so."""

        trend, plunge = normals.get(face, (None, None)) if item.get("orientation") == "normal" else \
            (item["trend"], item["plunge"])
        return (ctx.number(trend, "angle") if trend is not None else "—",
                ctx.number(plunge, "angle") if plunge is not None else "—")

    body = []
    for key, found in pressures:
        body.append(html.heading(2, t(LOAD_LABELS[key])))
        trend, plunge = used(found, key)
        rows = [(t(LOAD_LABELS["pressure"]), ctx.number(found["pressure"], "stress")),
                (t(LOAD_LABELS["orientation"]), ctx.choice(found.get("orientation", "trend_plunge"))),
                (t(LOAD_LABELS["trend"]), trend), (t(LOAD_LABELS["plunge"]), plunge),
                (t(LOAD_LABELS["model"]), ctx.choice(found["model"]))]
        if standard:
            rows += [(t(LOAD_LABELS["action"]), ctx.choice(found["action"])),
                     (t(LOAD_LABELS["effect"]), ctx.choice(found["effect"]))]
        body.append(html.pairs(rows))
    if seismic_on:
        body.append(html.heading(2, t(LOAD_LABELS["seismic"])))
        rows = [(t(LOAD_LABELS["direction"]), ctx.choice(seismic["direction"]))]
        if seismic["direction"] == "slope":
            rows += [(t(LOAD_LABELS["horizontal"]), ctx.number(seismic["horizontal"])),
                     (t(LOAD_LABELS["vertical"]), ctx.number(seismic["vertical"]))]
        elif seismic["direction"] == "trend_plunge":
            rows += [(t(LOAD_LABELS["coefficient"]), ctx.number(seismic["coefficient"])),
                     (t(LOAD_LABELS["trend"]), ctx.number(seismic["trend"], "angle")),
                     (t(LOAD_LABELS["plunge"]), ctx.number(seismic["plunge"], "angle"))]
        else:
            rows.append((t(LOAD_LABELS["vector"]), ", ".join(ctx.number(v) for v in seismic["vector"])))
        body.append(html.pairs(rows))
    if points:
        body.append(html.heading(2, t(LOAD_LABELS["point_loads"])))
        header = ["#", t(LOAD_LABELS["magnitude"]), t(LOAD_LABELS["orientation"]), t(LOAD_LABELS["trend"]),
                  t(LOAD_LABELS["plunge"]), t(LOAD_LABELS["face"]), t(LOAD_LABELS["height_below_crest"]),
                  t(LOAD_LABELS["distance_from_crest"])]
        body.append(ctx.grid(header, [[str(i), ctx.number(p["magnitude"], "force"),
                                        ctx.choice(p.get("orientation", "trend_plunge")), *used(p, p["face"]),
                                        ctx.choice(p["face"]), ctx.number(p["height_below_crest"], "length"),
                                        ctx.number(p["distance_from_crest"], "length")]
                                       for i, p in enumerate(points, start=1)], numbers=(0, 1, 3, 4, 6, 7)))
    if ctx.project.section("settings").analyses.get("toppling") and points:
        body.append(html.pairs([(t(LOAD_LABELS["application"]), ctx.number(data["application"]["sliding"]))]))
    return "".join(body)


# ------------------------------------------------------------ the support (spec 009)


def _used_properties(support: dict) -> set[str]:
    return {b["property"] for b in support["patterns"]} | {b["property"] for b in support["spot_bolts"]}


def bolt_properties(ctx: Context) -> str | None:
    support = _written(ctx, "support")
    used = _used_properties(support)
    if not used:
        return None
    t = ctx.t
    slots = {info.key: info.slots for info in BOLT_TYPES.values()}
    body = []
    for prop in support["bolt_properties"]:
        if prop["key"] not in used:
            continue
        body.append(html.heading(2, prop["name"]))
        rows = [(t(SUPPORT_LABELS["kind"]), ctx.choice(prop["kind"])),
                (t(SUPPORT_LABELS["active"]), ctx.yes(prop["active"]))]
        values = prop["parameters"][prop["kind"]]
        for slot in slots[prop["kind"]]:
            parameter = BOLT_PARAMETERS[slot]
            if parameter.key == "bonded_length" and prop["bonded_percent"] is not None:  # R02-17, RF-1b
                rows.append((f"{t(BOLT_PARAMETER_NAMES[parameter.key])} ({parameter.symbol})",
                             t(SUPPORT_LABELS["bonded_percent"]).format(percent=f"{prop['bonded_percent']:g}")))
                continue
            rows.append((f"{t(BOLT_PARAMETER_NAMES[parameter.key])} ({parameter.symbol})",
                         ctx.number(values[slot], _BOLT_QUANTITY.get(parameter.unit, "dimensionless"))))
        rows.append((t(SUPPORT_LABELS["efficiency"]), ctx.choice(prop["efficiency"]) if prop["use_efficiency"]
                     else t(SUPPORT_LABELS["efficiency_off"])))
        rows.append((t(SUPPORT_LABELS["use_shear"]), ctx.yes(prop["use_shear"])))
        body.append(html.pairs(rows))
    return "".join(body)


def _bolt_rows(ctx: Context, bolt: dict, names: dict) -> list[tuple[str, str]]:
    t = ctx.t
    rows = [(t(SUPPORT_LABELS["property"]), names.get(bolt["property"], "")),
            (t(SUPPORT_LABELS["length"]), ctx.number(bolt["length"], "length")),
            (t(SUPPORT_LABELS["orientation"]), ctx.choice(bolt["orientation"]))]
    if bolt["orientation"] == "trend_plunge":
        rows += [(t(SUPPORT_LABELS["trend"]), ctx.number(bolt["trend"], "angle")),
                 (t(SUPPORT_LABELS["plunge"]), ctx.number(bolt["plunge"], "angle"))]
    rows.append((t(SUPPORT_LABELS["face"]), ctx.choice(bolt["face"])))
    return rows


def bolt_patterns(ctx: Context) -> str | None:
    support = _written(ctx, "support")
    if not support["patterns"]:
        return None
    t = ctx.t
    names = {p["key"]: p["name"] for p in support["bolt_properties"]}
    applied = applied_spacings(ctx.document)
    body = []
    for number, pattern in enumerate(support["patterns"], start=1):
        body.append(html.heading(2, t(SUPPORT_LABELS["pattern"]).format(number=number)))
        rows = _bolt_rows(ctx, pattern, names)
        spacings = ("horizontal_spacing", "vertical_spacing")
        if not pattern["optimize"]:
            rows += [(t(SUPPORT_LABELS[k]), ctx.number(pattern[k], "length")) for k in spacings]
        else:  # R03-04, RF-1, RF-4: the spacing of the calculation, never the one typed
            rows += [(t(SUPPORT_LABELS[k]), "—" if applied is None else
                      written_spacing(ctx.project, applied[number - 1][k])) for k in spacings]
        rows += [(t(SUPPORT_LABELS[k]), ctx.number(pattern[k], "length"))
                 for k in ("horizontal_offset", "vertical_offset")]
        rows.append((t(SUPPORT_LABELS["optimize"]), ctx.yes(pattern["optimize"])))
        body.append(html.pairs(rows))
        if pattern["optimize"]:
            body.append(_spacing_search(ctx, pattern))
    return "".join(body)


def _spacing_search(ctx: Context, pattern: dict) -> str:
    """R03-04, RF-2 to RF-4: the data of the search of the spacing, apart from the spacing applied, and what it gave."""

    t = ctx.t
    found = search_of(ctx.document)
    ratio = 1.0 if pattern["layout"] == SQUARE else pattern["ratio"]
    rows = [(t(SUPPORT_LABELS["layout"]), ctx.choice(pattern["layout"])),
            (t(SUPPORT_LABELS["interval"]), written_spacing(ctx.project, pattern["interval"])),
            (t(SUPPORT_LABELS["ratio"]), f"{ratio:.10g}"),
            (t(SETTINGS_LABELS["design_fs"]), ctx.number(found["design_fs"], "safety_factor"))]
    return (html.heading(3, t(SUPPORT_LABELS["search"])) + html.pairs(rows)
            + html.paragraph(search_text(ctx.document, t),
                             "warning" if found["state"] in ("not_found", "not_computed") else "note"))


def spot_bolts(ctx: Context) -> str | None:
    support = _written(ctx, "support")
    if not support["spot_bolts"]:
        return None
    t = ctx.t
    names = {p["key"]: p["name"] for p in support["bolt_properties"]}
    body = []
    for number, bolt in enumerate(support["spot_bolts"], start=1):
        body.append(html.heading(2, t(SUPPORT_LABELS["spot"]).format(number=number)))
        rows = _bolt_rows(ctx, bolt, names)
        rows += [(t(SUPPORT_LABELS[k]), ctx.number(bolt[k], "length")) for k in ("horizontal", "vertical")]
        body.append(html.pairs(rows))
    return "".join(body)


def shotcrete(ctx: Context) -> str | None:
    found = _written(ctx, "support")["shotcrete"]
    if not found["apply"]:
        return None
    t = ctx.t
    return html.pairs([(t(SUPPORT_LABELS["thickness"]), ctx.number(found["thickness"], "length")),
                       (t(SUPPORT_LABELS["strength"]), ctx.number(found["strength"], "stress")),
                       (t(SUPPORT_LABELS["unit_weight"]), ctx.number(found["unit_weight"], "unit_weight"))])
