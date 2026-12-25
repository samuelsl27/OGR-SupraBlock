# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The planar analysis: every planar block of the slope with its measures and its factor of safety, the
critical one, and what forms none and why (spec 005, RF-1, RF-7 to RF-16; plan, «Medidas y equilibrio en
lote», «Resultado JSON»).

The blocks are measured in batches with ``block`` of OGR-CoreBlock 004 (one call per kind of block: with
or without the tension crack) and their equilibrium with ``block_equilibrium`` of OGR-CoreBlock 006 on the
joint, their only face with strength (Hoek and Bray 1981, ch. 7; Wyllie and Mah 2004; all forces through
the centre of gravity, no overturning moment), with the design values of the joint and of the weight of
OGR-CoreBlock 009 (EN 1997-1:2004; the standard «none» leaves them as they are). The waviness of the
joint adds σn tan i to its strength whatever its model (OGR-CoreBlock 005; Miller 1988).

The required support pressure is the slope criterion of spec 004 (its decision 2), shared with the wedge:
max(0, (FS_d · D − R) / A_face). Its result is JSON: internal units, English keys, the reasons as messages
(``Said.as_dict``).

Units: lengths in m, areas in m², volumes in m³, forces in kN, stresses and pressures in kPa, angles in
degrees, the unit weight in kN/m³; with an automatic slope length, volumes, weights, areas and forces are
per metre of slope (decision 3 of the spec).
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, replace
from typing import Callable, Mapping

import numpy as np
from ogr_coreblock.design import NONE, DesignStandard, design_weight
from ogr_coreblock.geometry import block
from ogr_coreblock.mechanics import FailureMode, block_equilibrium
from ogr_coreblock.strength import PARAMETER_SLOTS

from ogr_suprablock.core.bench.model import blocked
from ogr_suprablock.core.bench.persistence import JointLimit, limit_of
from ogr_suprablock.core.joints.combinations import combinations, restricted
from ogr_suprablock.core.joints.model import Joints
from ogr_suprablock.core.joints.strength import design_strength
from ogr_suprablock.core.loads.blocks import loads_on_blocks
from ogr_suprablock.core.loads.model import Loads
from ogr_suprablock.core.messages import ProjectError, Said
from ogr_suprablock.core.modes import filtering
from ogr_suprablock.core.modes.model import ModeFilter
from ogr_suprablock.core.planar.geometry import (
    CRACK,
    FACE,
    JOINT,
    KINDS,
    TRUE_DIP,
    UPPER,
    PlanarShape,
    planar_blocks,
    prepared,
)
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Slope, analysis_length
from ogr_suprablock.core.support.blocks import (
    bolts_on_blocks,
    held_by_bolts,
    held_equilibrium,
    shotcrete_on_blocks,
    support_data,
)
from ogr_suprablock.core.support.model import Support
from ogr_suprablock.core.support.warnings import spot_bolt_warnings
from ogr_suprablock.core.water.blocks import PLANAR_LAW
from ogr_suprablock.core.water.model import Water
from ogr_suprablock.core.wedge.analysis import (
    HELD,
    MODES,
    loads_data,
    loads_favoured,
    loads_summary,
    max_angle,
    kept_bolts,
    movement_without_bolts,
    moving,
    ponded_favours,
    property_arrays,
    required_pressure,
    shear_strengths,
    strength_multipliers,
    support_favoured,
    support_summary,
    water_of,
    water_summary,
)

#: two factors of safety this close (relative) are equal: the block of the lower joint is the critical one
_TIE = 1e-9


@dataclass(frozen=True)
class PlanarOptions:
    """What the project settings give the analysis: the design factor of safety and the design standard of
    spec 004 (its RF-16, RF-17) and the orientation definition (RF-17)."""

    design_fs: float = 1.0
    standard: DesignStandard = NONE
    orientation: str = TRUE_DIP
    #: the other active forces on each block, kN (N, 3), from its shapes, their blocks of OGR-CoreBlock 004 and
    #: the rows of those blocks: where specs 008 (loads, seismic) and 009 add theirs (RF-7); none by default
    active: Callable | None = None
    #: the water of the slope (spec 007): its force on the faces of each block joins the active forces
    water: Water | None = None
    #: the loads of the slope (spec 008): pressures, point loads and the seismic load, active or passive
    loads: Loads | None = None
    #: the support of the slope (spec 009): bolts, active or passive, and shotcrete on the slope face
    support: Support | None = None
    #: give each bolt in the result (spec 009, RF-19); the optimization needs only the factors of safety
    bolt_details: bool = True
    #: the joints to compute, None for all: a sensitivity analysis follows one block (spec 011)
    only: tuple[int, ...] | None = None
    #: the persistence of the sliding joint (spec 013, RF-4, RF-5): None without it
    persistence: JointLimit | None = None
    #: the failure mode filter (spec 015, RF-2): None when it excludes nothing
    mode_filter: ModeFilter | None = None
    #: the minimum size of the blocks (review R01-12, RF-1), measure («volume», «weight») → value: None without one
    minimum: Mapping[str, float] | None = None
    #: the limits the blocks are scaled to (spec 015, RF-10), key of the parameter → value: None without them
    scale: Mapping[str, float] | None = None
    #: the angle of Barton-Bandis limited to 70° (R01-04, RF-1); without it, as OGR-CoreBlock 005 leaves it (RF-4)
    barton_bandis_limit: bool = True


def _finite(value) -> float | None:
    value = float(value)
    return value if math.isfinite(value) else None


def _skipped(joint: int, said: Said) -> dict:
    return {"joint": joint, "reason": said.as_dict()}


def _measure(group: list[tuple[int, PlanarShape]], slope: Slope, geometry, joints: Joints,
             numbers: dict, options: PlanarOptions) -> list[dict]:
    """The results of blocks of the same kind (the same roles of their half-spaces)."""

    shapes = [shape for _, shape in group]
    roles = shapes[0].roles
    normals = np.array([s.normals for s in shapes])
    ds = np.array([s.ds for s in shapes])
    result = block(normals, ds, shapes[0].layout)
    unit = normals / np.linalg.norm(normals, axis=2)[..., None]
    joint, face, upper = roles.index(JOINT), roles.index(FACE), roles.index(UPPER)
    crack = roles.index(CRACK) if CRACK in roles else -1

    keys = [numbers[number].property for number, _ in group]
    model, params, waviness, favourable = property_arrays(joints, keys)
    designed = design_strength(model, params, waviness, strength_multipliers(joints, keys), options.standard)
    weight = slope.material.unit_weight * result.volume
    # the shotcrete on the slope face (spec 009, RF-11): its weight joins that of the block
    kinds = [int(KINDS[r]) for r in roles]
    shotcreted = shotcrete_on_blocks(options.support, roles, kinds, result, options.standard)
    design_w = design_weight(weight + shotcreted.weight, options.standard).value
    rows = list(range(len(group)))
    active = 0.0 if options.active is None else np.asarray(options.active(shapes, result, rows), dtype=float)
    # the water on every block of the group (spec 007): its force joins the active ones
    water, water_design = water_of(options.water, slope, geometry, roles, result,
                                   [[key if role == JOINT else "" for role in roles] for key in keys], joints,
                                   options.standard, (normals, ds), PLANAR_LAW)
    # the loads on every block of the group (spec 008, RF-5, RF-10, RF-12): active and passive forces
    loads = loads_on_blocks(options.loads, geometry.facing_vector, roles, result.face_area, design_w, options.standard,
                            geometry)
    active = active + water_design + loads.active
    passive = loads.passive + shotcreted.force
    # the bolts, for the movement without them (spec 009, RF-8, decision 8)
    bolted = None
    others = active  # the active forces without the active bolts (review R01-05)
    if options.support is not None and options.support.has_bolts():
        movement = movement_without_bolts(unit[:, [joint]], design_w, active)
        bolted = bolts_on_blocks(options.support, geometry, np.array(slope.origin, dtype=float), roles, kinds,
                                 shapes[0].layout, normals, ds, result, movement, options.standard,
                                 options.bolt_details)
        active, passive = active + bolted.active, passive + bolted.passive
    limit = max_angle(options.barton_bandis_limit)  # R01-04, RF-1
    equilibrium = block_equilibrium(
        unit[:, [joint]], result.face_area[:, [joint]], model.reshape(-1, 1),
        designed.params.reshape(-1, 1, PARAMETER_SLOTS), designed.waviness.reshape(-1, 1), design_w, active,
        passive, max_angle=limit,
        strength_factor=designed.strength_factor.reshape(-1, 1))
    held = np.zeros(len(group), dtype=bool)
    if bolted is not None:  # review R01-05, RF-1: the active bolts do not push the block, they hold it
        held = held_by_bolts(design_w, np.broadcast_to(others, (len(group), 3)), bolted.active, moving(equilibrium),
                             equilibrium.direction, np.isfinite(movement).all(axis=1))
        equilibrium = held_equilibrium(equilibrium, held)

    strengths, above = shear_strengths(model, designed, equilibrium.normal_force, equilibrium.normal_stress, limit)
    origin = np.array(slope.origin, dtype=float)
    back = np.array(geometry.back_vector, dtype=float)
    out = []
    for i, (number, shape) in enumerate(group):
        area = result.face_area[i]
        joint_area = float(area[joint])
        face_area = float(area[face])
        fs = float(equilibrium.fs[i])
        mode = MODES.get(FailureMode(int(equilibrium.mode[i])), "none")
        if held[i]:  # review R01-05, RF-1: stable as a stable block, but by its support
            mode = HELD
        driving = float(equilibrium.driving_force[i])
        resisting = float(equilibrium.resisting_force[i])
        normal = float(equilibrium.normal_force[i, 0])
        points = result.vertices[i].reshape(-1, 3)
        points = points[np.isfinite(points).all(axis=1)]
        backbreak = float(np.max((points - origin) @ back))
        ponded = water.ponded[i] if water is not None else np.zeros(3)
        favoured = ["cohesion"] if favourable[i] else []
        if ponded_favours(ponded, float(equilibrium.trend[i]), float(equilibrium.plunge[i])):
            favoured.append("ponded_water")  # spec 007, RF-26
        favoured += loads_favoured(loads, i, float(equilibrium.trend[i]), float(equilibrium.plunge[i]))  # spec 008
        favoured += support_favoured(bolted, shotcreted, i, float(equilibrium.trend[i]), float(equilibrium.plunge[i]))
        if held[i] and "active_bolts" not in favoured:
            favoured.append("active_bolts")
        out.append({
            "joint": number, "fs": fs, "mode": mode,
            # review R01-05, RF-1: its active bolts would push it where no other force does: they hold it
            "held_by_support": bool(held[i]),
            "volume": float(result.volume[i]), "weight": float(weight[i]),
            "unit_weight": slope.material.unit_weight, "height": float(shape.height),
            "slope_height": slope.face.height, "slope_length": float(shape.length),
            "bench_width": slope.upper_face.bench_width if not slope.upper_face.use_default_bench_width else backbreak,
            "backbreak": backbreak,
            "areas": {"joint": joint_area, "face": face_area, "upper_face": float(area[upper]),
                      "tension_crack": float(area[crack]) if crack >= 0 else 0.0},
            "angles": {"face": float(geometry.face_angle), "plane": float(shape.plane_angle),
                       "upper_face": float(geometry.upper_angle), "tension_crack": float(shape.crack_angle)},
            "sliding": {"trend": _finite(equilibrium.trend[i]), "plunge": _finite(equilibrium.plunge[i])},
            "waviness": float(waviness[i]),
            "plane_length": float(result.persistence[i, joint]),
            "crack_length": float(result.persistence[i, crack]) if crack >= 0 else 0.0,
            "normal_force": normal, "normal_stress": normal / joint_area if joint_area > 0.0 else 0.0,
            "shear_strength": float(strengths[i]),
            "driving_force": driving, "resisting_force": resisting,
            "required_pressure": required_pressure(options.design_fs, fs, driving, resisting, face_area,
                                                   mode == "stable"),
            "scale": float(shape.scale), "scaled_by": shape.scaled_by, "tension_crack": bool(shape.crack),
            # review R01-34, RF-2: the tension crack does not go through the block, which is computed without it
            "crack_outside": bool(shape.crack_outside),
            # review R02-29, RF-2: the factor the bench width gave to the distance of its crack
            "crack_scale": float(shape.crack_scale),
            # the scaling of the user (spec 015, RF-15): its factor and the parameter that governs it ("" without it)
            "scaling": float(shape.scaling), "scaling_by": shape.scaling_by,
            "favourable": favoured,
            # the water on the block (spec 007, RF-25): the design force of all of it, the groundwater on the plane
            # and on the crack (force and mean pressure), the ponded water
            "water": {"total": [float(v) for v in water_design[i]],
                      "joint": float(water.joint_force[i, joint]) if water is not None else 0.0,
                      "joint_pressure": float(water.joint_pressure[i, joint]) if water is not None else 0.0,
                      "tension_crack": float(water.joint_force[i, crack]) if water is not None and crack >= 0 else 0.0,
                      "tension_crack_pressure": float(water.joint_pressure[i, crack])
                      if water is not None and crack >= 0 else 0.0,
                      "ponded": [float(v) for v in ponded]},
            # the design forces of the loads on the block (spec 008, RF-19)
            "loads": loads_data(loads, i),
            # its bolts and its shotcrete (spec 009, RF-19)
            "support": support_data(bolted, shotcreted, i),
            # R01-04, RF-2: the sliding joint, when its angle of Barton-Bandis passes 70°
            "angle_above_70": ["joint"] if above[i] else [],
        })
    return out


def planar_results(slope: Slope, joints: Joints, options: PlanarOptions = PlanarOptions()) -> dict:
    """Every planar block of ``slope`` and ``joints`` (values in range) with ``options`` (RF-1 to RF-16)."""

    geometry = slope_geometry(slope)
    summary = {"orientation_definition": options.orientation,
               "slope_length": analysis_length(slope),  # R01-25, R02-04: the length used
               "design_fs": options.design_fs, "over_design": bool(options.standard.over_design), "blocks": [],
               "skipped": [], "critical": None, "min_fs": None, "reason": None,
               "problems": [p.as_dict() for p in geometry.problems],
               "water": water_summary(options.water, slope.tension_crack.exists),
               "loads": loads_summary(options.loads), "support": support_summary(options.support),
               "optimization": None, "excluded": [], "warnings": [], "mode_filter": filtering.summary(options.mode_filter), "minimum_size": filtering.minimum_summary(options.minimum),
               "scale": {"limits": dict(options.scale or {})},
               "barton_bandis_limit": bool(options.barton_bandis_limit)}  # R01-04, RF-2
    if geometry.problems:
        summary["reason"] = geometry.problems[0].as_dict()
        return summary
    combos = restricted(combinations(slope, joints), joints=options.only)
    numbers = {n.number: n for n in combos.numbers}
    shapes = planar_blocks(slope, geometry, [(n, numbers[n].dip, numbers[n].dip_direction) for n in combos.planar],
                           options.orientation, options.persistence, options.scale)
    used_geometry = slope_geometry(prepared(slope, options.orientation))  # its angles in section (RF-9)
    skipped = [_skipped(s.joints[0], s.reason) for s in combos.planar_skipped]
    groups: dict[tuple[str, ...], list[tuple[int, PlanarShape]]] = {}
    for number, shape in zip(combos.planar, shapes):
        if isinstance(shape, Said):
            skipped.append(_skipped(number, shape))
        else:
            groups.setdefault(shape.roles, []).append((number, shape))
    blocks = []
    for group in groups.values():
        blocks += _measure(group, slope, used_geometry, joints, numbers, options)
    blocks.sort(key=lambda b: b["joint"])
    for number, data in enumerate(blocks, start=1):
        data["id"] = number  # numbered before the filter: the number of a block does not change with it (spec 015)
    blocks, excluded = filtering.split("planar", blocks, options.mode_filter,
                                         options.minimum)  # spec 015, RF-2; R01-12, RF-1
    summary["blocks"], summary["excluded"] = blocks, excluded
    summary["warnings"] = [said.as_dict() for said in spot_bolt_warnings("planar", summary)]  # R02-08, RF-1
    summary["skipped"] = sorted(skipped, key=lambda s: s["joint"])
    if blocks:
        lowest = min(b["fs"] for b in blocks)
        critical = next(b for b in blocks if b["fs"] <= lowest + _TIE * abs(lowest))
        summary["critical"], summary["min_fs"] = critical["id"], critical["fs"]
        kept_bolts(blocks, critical["id"])
        kept_bolts(excluded, None)
    elif excluded:  # spec 015, RF-5: not «no block is formed»
        summary["reason"] = filtering.all_excluded(excluded).as_dict()  # R01-12, RF-2
        kept_bolts(excluded, None)
    elif summary["skipped"]:
        codes = Counter(s["reason"]["code"] for s in summary["skipped"])
        common = codes.most_common(1)[0][0]
        summary["reason"] = next(s["reason"] for s in summary["skipped"] if s["reason"]["code"] == common)
    return summary


def options_of(settings) -> PlanarOptions:
    """The options of the project settings (spec 001's section, with the fields of specs 004 and 005)."""

    return PlanarOptions(getattr(settings, "design_fs", 1.0), getattr(settings, "design_standard", NONE),
                         getattr(settings, "orientation_definition", TRUE_DIP),
                         barton_bandis_limit=getattr(settings, "barton_bandis_limit", True))


def shape_options(project) -> PlanarOptions:
    """The options of ``project`` the shape of a planar block depends on, as the calculation takes them: the settings
    (the orientation definition), the persistence (spec 013, RF-1: only in a probabilistic analysis), the mode filter
    and the limits of the scaling (spec 015). The views build the block with them too (review R01-03)."""

    from ogr_suprablock.core.scale.model import extra_options

    return replace(options_of(project.section("settings")), persistence=limit_of(project),
                   **extra_options(project, "planar"))


def planar_shape(project, joint: int, numbers: Mapping | None = None, geometry=None) -> PlanarShape | Said:
    """The planar block of joint ``joint`` (its number, spec 003) of ``project`` built as :func:`planar_results` builds
    it (review R01-03, RF-1): with its limits, its persistence, its tension crack and the scaling of the user; or why it
    forms none. ``numbers``: the numbered joints of the slope (number → its orientation) and ``geometry`` that of the
    slope (spec 002), when the caller has them."""

    slope = project.section("slope")
    options = shape_options(project)
    if numbers is None:
        numbers = {n.number: n for n in combinations(slope, project.section("joints")).numbers}
    found = numbers[joint]
    geometry = slope_geometry(slope) if geometry is None else geometry
    return planar_blocks(slope, geometry, [(joint, found.dip, found.dip_direction)], options.orientation,
                         options.persistence, options.scale)[0]


def compute(project, cancelled, progress) -> dict:
    """The analysis «planar» of the host of the calculation (spec 001)."""

    from ogr_suprablock.core.support.optimize import resolved_support

    limit = limit_of(project)  # spec 013, RF-1: only in a probabilistic analysis
    if limit is not None and blocked(project) is not None:
        raise ProjectError(blocked(project))  # RF-6
    support, optimization = resolved_support(project, cancelled, progress)  # spec 009, RF-15
    # spec 015: the mode filter and the scaling; review R01-03: the shape from the options the views take too
    options = replace(shape_options(project), water=project.section("water"), loads=project.section("loads"),
                      support=support)
    data = planar_results(project.section("slope"), project.section("joints"), options)
    data["optimization"] = optimization
    return data


# registered in the host of the calculation (spec 001) when the sections are imported
from ogr_suprablock.core.project.compute import Analysis, register  # noqa: E402

PLANAR = Analysis("planar", "Planar", compute)
register(PLANAR)
