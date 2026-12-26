# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""The wedge analysis: every wedge of the slope with its measures and its factor of safety, the critical
one, and what forms none and why (spec 004, RF-4, RF-5, RF-9 to RF-15; plan, «Medidas y equilibrio en
lote», «Presión necesaria del talud», «Resultado JSON»).

The wedges are measured in batches with ``block`` of OGR-CoreBlock 004 (one call per kind of wedge) and
their equilibrium with ``block_equilibrium`` of OGR-CoreBlock 006 (Goodman and Shi 1985; Hoek and Bray
1981; Wyllie and Mah 2004), on the joints that are faces of the wedge, with the design values of the
joints and of the weight of OGR-CoreBlock 009 (EN 1997-1:2004; the standard «none» leaves them as they
are). Its result is JSON: internal units, English keys, the reasons as messages (``Said.as_dict``).

The required support pressure is the one of the program of reference for slopes (decision 2 of the
spec): p = max(0, (FS_d · D − R) / A_face), D and R the driving and resisting forces of the wedge and
A_face the area of its slope face; 0 for a wedge stable without limit.

Units: lengths in m, areas in m², volumes in m³, forces in kN, stresses and pressures in kPa, angles in
degrees, the unit weight in kN/m³.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, replace
from typing import Callable, Mapping

import numpy as np
from ogr_coreblock.design import NONE, DesignStandard, design_water, design_weight
from ogr_coreblock.geometry import block, face_angle
from ogr_coreblock.mechanics import FailureMode, block_equilibrium, sliding_direction
from ogr_coreblock.orientation import intersection_line
from ogr_coreblock.strength import HOEK_MAX_ANGLE, MODELS, PARAMETER_SLOTS, shear_strength

from ogr_suprablock.core.bench.model import blocked
from ogr_suprablock.core.bench.persistence import JointLimit, limit_of
from ogr_suprablock.core.joints.combinations import combinations, restricted
from ogr_suprablock.core.joints.model import MODEL_KEYS, Joints
from ogr_suprablock.core.joints.strength import design_strength
from ogr_suprablock.core.loads.blocks import BlockLoads, favours, loads_on_blocks
from ogr_suprablock.core.loads.model import Loads
from ogr_suprablock.core.loads.section import LOADS
from ogr_suprablock.core.messages import ProjectError, Said, say
from ogr_suprablock.core.modes import filtering
from ogr_suprablock.core.modes.model import ModeFilter
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Slope
from ogr_suprablock.core.support.blocks import (
    Bolted,
    Shotcreted,
    bolts_on_blocks,
    held_by_bolts,
    held_equilibrium,
    shotcrete_on_blocks,
    support_data,
)
from ogr_suprablock.core.support.model import Support
from ogr_suprablock.core.support.warnings import spot_bolt_warnings
from ogr_suprablock.core.support.section import SUPPORT
from ogr_suprablock.core.water.blocks import WEDGE_LAW, BlockWater, block_water
from ogr_suprablock.core.water.model import Water, water_problems
from ogr_suprablock.core.water.section import WATER
from ogr_suprablock.core.wedge.basal import basal_wedge, basal_wedges, form_of, once_for_all
from ogr_suprablock.core.wedge.basal import limits_problem as basal_limits
from ogr_suprablock.core.wedge.geometry import (
    BASAL,
    CRACK,
    FACE,
    JOINT_1,
    JOINT_2,
    KINDS,
    UPPER,
    WedgeShape,
    scaled_wedges,
    tetrahedra,
    upward,
)

JOINT_ROLES = (JOINT_1, JOINT_2, BASAL)
#: the mode of a wedge, by its failure mode of OGR-CoreBlock 006
MODES = {FailureMode.STABLE: "stable", FailureMode.FALLS: "falls", FailureMode.LIFTS: "lifts",
         FailureMode.SLIDING_ONE: "sliding_one", FailureMode.SLIDING_TWO: "sliding_two"}
#: the mode of a block held by its active bolts (review R01-05, RF-1): stable, but by its support. Shared with the
#: planar failure
HELD = "held"


def moving(equilibrium) -> np.ndarray:
    """Whether each block of ``equilibrium`` (OGR-CoreBlock 006) moves: a valid one that is not stable."""

    mode = np.asarray(equilibrium.mode)
    return (mode != int(FailureMode.STABLE)) & (mode != int(FailureMode.NONE))


#: the parameters of a joint that only add to the strength, whatever the normal stress (B11)
FAVOURABLE = ("cohesion", "tensile_strength")
#: a face with less area than this, relative to the largest face, is no face of the wedge
_NO_FACE = 1e-9
#: two factors of safety this close (relative) are equal: the first wedge is the critical one (RF-11)
_TIE = 1e-9


@dataclass(frozen=True)
class WedgeOptions:
    """What the project settings give the analysis (RF-1, RF-16, RF-17)."""

    design_fs: float = 1.0
    standard: DesignStandard = NONE
    block_shape: str = "wedge"
    socket_wedges: bool = False
    #: the other active forces on each wedge, kN (N, 3), from its shapes and their blocks of OGR-CoreBlock
    #: 004: where specs 008 (loads, seismic) and 009 add theirs (RF-9); none by default
    active: Callable | None = None
    #: the water of the slope (spec 007): its force on the faces of each wedge joins the active forces
    water: Water | None = None
    #: the loads of the slope (spec 008): pressures, point loads and the seismic load, active or passive
    loads: Loads | None = None
    #: the support of the slope (spec 009): bolts, active or passive, and shotcrete on the slope face
    support: Support | None = None
    #: give each bolt in the result (spec 009, RF-19); the optimization needs only the factors of safety
    bolt_details: bool = True
    #: give of each wedge only what its factor of safety and the filters need (:func:`_brief_data`): the optimization
    #: tries many spacings and reads no more (R02-14, RF-1)
    brief: bool = False
    #: the pairs of joints to compute, None for all: a sensitivity analysis follows one wedge (spec 011)
    only: tuple[tuple[int, int], ...] | None = None
    #: the persistence of the joints (spec 013, RF-4, RF-5): None without it
    persistence: JointLimit | None = None
    #: the failure mode filter (spec 015, RF-2): None when it excludes nothing
    mode_filter: ModeFilter | None = None
    #: the minimum size of the blocks (review R01-12, RF-1), measure («volume», «weight») → value: None without one
    minimum: Mapping[str, float] | None = None
    #: the limits the wedges are scaled to (spec 015, RF-10), key of the parameter → value: None without them
    scale: Mapping[str, float] | None = None
    #: the angle of Barton-Bandis limited to 70° (R01-04, RF-1); without it, as OGR-CoreBlock 005 leaves it (RF-4)
    barton_bandis_limit: bool = True


def max_angle(limit: bool) -> float | None:
    """The largest angle of Barton-Bandis OGR-CoreBlock 005 is given (its ``max_angle``, RF-9): the 70° of Hoek (2007,
    ch. 4) with the limit of the project (R01-04, RF-1), None without it (RF-4: not limited up to 90°, 70° from 90° on).
    Shared with the planar failure and the toppling."""

    return HOEK_MAX_ANGLE if limit else None


@dataclass(frozen=True)
class _Candidate:
    """A wedge to measure: its joints (numbers), its basal orientation (row from 1, or None), its shape and, with a basal
    joint, the (row, code) of the basal joints that give it (R03-03)."""

    joints: tuple[int, int]
    basal: int | None
    shape: WedgeShape
    codes: tuple[tuple[int, int], ...] = ()


def _finite(value) -> float | None:
    value = float(value)
    return value if math.isfinite(value) else None


def _skipped(joints, basal, said: Said) -> dict:
    return {"joints": list(joints), "basal": basal, "reason": said.as_dict()}


def strength_multipliers(joints: Joints, keys: list[str]) -> np.ndarray:
    """The factor of the shear strength of each property key in the model of a sample (review R02-19); 1 in a project."""

    return np.array([joints.property(key).strength_multiplier for key in keys], dtype=float)


def property_arrays(joints: Joints, keys: list[str]):
    """The model, the parameters (4 slots) and the waviness of OGR-CoreBlock 005 of each property key,
    and whether it has a favourable part (cohesion or tension, B11). Shared with the planar failure (spec
    005)."""

    model, params, waviness, favourable = [], [], [], []
    for key in keys:
        prop = joints.property(key)
        values = list(prop.values()) + [0.0] * (PARAMETER_SLOTS - len(prop.values()))
        model.append(int(MODEL_KEYS[prop.model]))
        params.append(values)
        waviness.append(prop.waviness)
        names = [p.key for p in MODELS[MODEL_KEYS[prop.model]].parameters]
        favourable.append(any(value > 0.0 for name, value in zip(names, values) if name in FAVOURABLE))
    return np.array(model), np.array(params, dtype=float), np.array(waviness, dtype=float), favourable


def required_pressure(design_fs: float, fs: float, driving: float, resisting: float, face_area: float,
                      stable: bool) -> float:
    """The support pressure that brings a block of the slope to the design factor of safety, kPa: the
    criterion of the program of reference for slopes (decision 2 of spec 004), max(0, (FS_d · D − R) /
    A_face) with D and R in kN and A_face the area of the slope face of the block in m²; 0 for a block that
    already reaches FS_d or is stable without limit; NaN without a slope face. Shared with the planar
    failure (spec 005, RF-12)."""

    if stable or fs >= design_fs:
        return 0.0
    return max(0.0, (design_fs * driving - resisting) / face_area) if face_area > 0.0 else math.nan


def shear_strengths(model, designed, normal_force, normal_stress, limit: float | None = None):
    """The shear strength τ(σn) of each face in contact, kPa, with the design values of its joint property
    (OGR-CoreBlock 005 and 009: its parameters and waviness, divided by its strength factor); 0 on a face the
    block leaves (spec 004, RF-10, decision 12). ``model`` and the rows of ``designed`` go face by face, as
    ``normal_force`` (kN) and ``normal_stress`` (kPa) flattened; ``limit`` is the largest angle of Barton-Bandis
    (:func:`max_angle`). Also, face by face, whether the angle of Barton-Bandis of a face in contact passes 70°
    (OGR-CoreBlock 005, ``beyond_angle_limit``; R01-04, RF-2). Shared with the planar failure (spec 005)."""

    force = np.asarray(normal_force, dtype=float).reshape(-1)
    stress = np.asarray(normal_stress, dtype=float).reshape(-1)
    contact = force > 0.0
    result = shear_strength(model, designed.params.reshape(-1, PARAMETER_SLOTS), designed.waviness.reshape(-1),
                            np.where(contact, stress, 1.0), max_angle=limit)
    tau = result.tau / np.asarray(designed.strength_factor, dtype=float).reshape(-1)
    return np.where(contact, tau, 0.0), contact & np.asarray(result.beyond_angle_limit, dtype=bool)


def water_of(water: Water | None, slope: Slope, geometry, roles, result, keys_by_slot, joints: Joints,
             standard: DesignStandard, planes=None, law: str = WEDGE_LAW) -> tuple[BlockWater | None, np.ndarray]:
    """The water on a batch of blocks (spec 007, RF-6 to RF-14) and its design force, kN (N, 3): the sum of the
    water on the faces times the factor of the water pressure of the standard (OGR-CoreBlock 009, ``design_water``;
    decision 10). ``keys_by_slot`` (N, m): the key of the joint property of each half-space that is a joint ("" for
    the others). None and 0 without water. Shared with the planar failure (spec 005). ``planes`` (the normals and the
    d of the half-spaces of the blocks) and ``law`` («wedge» or «planar»): for «percent filled» (review R01-30)."""

    n = len(keys_by_slot)
    if water is None or not water.has_water():
        return None, np.zeros((n, 3))
    m = len(roles)
    apply = np.zeros((n, m), dtype=bool)
    pressure = np.zeros((n, m))
    for row, keys in enumerate(keys_by_slot):
        for slot, key in enumerate(keys):
            prop = joints.property(key) if key else None
            if prop is not None:
                apply[row, slot] = prop.apply_water
                pressure[row, slot] = prop.water_pressure
    found = block_water(water, slope, geometry, roles, result, apply, pressure, planes, law)
    return found, np.asarray(design_water(found.total, standard).value, dtype=float)


def water_summary(water: Water | None, crack: bool = True, toppling: bool = False) -> dict:
    """The water a failure was computed with (spec 007, RF-8, RF-25): as the file writes it, and what it says
    (RF-13; review R01-30, RF-3: ``crack``, whether the slope has a tension crack, and ``toppling``, whether this is the
    toppling). Shared with the planar failure and the toppling."""

    water = water if water is not None else Water()
    return {**WATER.write(water), "problems": [p.as_dict() for p in water_problems(water, crack, toppling)]}


def loads_summary(loads: Loads | None) -> dict:
    """The loads a failure was computed with (spec 008, RF-19), as the file writes them. Shared with the planar
    failure and the toppling."""

    return LOADS.write(loads if loads is not None else Loads())


def loads_data(found: BlockLoads, n: int) -> dict:
    """The design forces of the loads on block ``n`` of a batch (spec 008, RF-19), kN."""

    return {key: [float(v) for v in getattr(found, key)[n]] for key in ("pressure", "passive", "point_loads", "seismic")}


def loads_favoured(found: BlockLoads, n: int, trend: float, plunge: float) -> list[str]:
    """The loads that push block ``n`` against its movement (B11; spec 008, RF-20)."""

    out = []
    for key, force in (("pressure", found.pressure[n] + found.passive[n]), ("point_loads", found.point_loads[n]),
                       ("seismic", found.seismic[n])):
        if favours(force, trend, plunge):
            out.append(key)
    return out


#: above this many bolts in all the blocks of a failure, each bolt is given only for its critical block (the others
#: keep their sums): the results are saved with the project (spec 009, plan «Resultados»)
MOST_BOLTS = 5000


def kept_bolts(blocks: list[dict], critical) -> None:
    """Keep each bolt only in the critical block when the blocks carry more than :data:`MOST_BOLTS`."""

    if sum(len(b["support"]["bolts"]) for b in blocks) <= MOST_BOLTS:
        return
    for b in blocks:
        if b["id"] != critical:
            b["support"]["bolt_count"] = len(b["support"]["bolts"])
            b["support"]["bolts"] = []
            b["support"]["bolts_omitted"] = True


def support_summary(support: Support | None) -> dict:
    """The support a failure was computed with (spec 009, RF-19), as the file writes it. Shared with the planar
    failure and the toppling."""

    return SUPPORT.write(support if support is not None else Support())


def support_favoured(bolted: Bolted | None, shotcreted: Shotcreted | None, n: int, trend: float,
                     plunge: float) -> list[str]:
    """The support that holds block ``n`` (B11; spec 009, RF-20): the passive bolts and the shotcrete always add to
    the resisting force; the active bolts when they push against the movement."""

    out = []
    if bolted is not None and np.any(bolted.passive[n]):
        out.append("passive_support")
    if bolted is not None and favours(bolted.active[n], trend, plunge):
        out.append("active_bolts")
    if shotcreted is not None and np.any(shotcreted.force[n]):
        out.append("shotcrete")
    return out


def movement_without_bolts(normals, weight, active) -> np.ndarray:
    """The direction of movement of blocks (N, 3), NaN when stable, with the active forces without the active bolts:
    what the forces of the bolts need (OGR-CoreBlock 008, ``bolt_forces``; spec 009, decision 8). Shared with the
    planar failure."""

    return np.asarray(sliding_direction(normals, weight, active).direction, dtype=float)


def ponded_favours(ponded, trend, plunge) -> bool:
    """Whether the ponded water pushes against the movement of a block (B11; spec 007, RF-26): its force against the
    sliding direction (trend, plunge in degrees)."""

    if not (math.isfinite(trend) and math.isfinite(plunge)) or not np.any(ponded):
        return False
    t, p = math.radians(trend), math.radians(plunge)
    direction = np.array([math.sin(t) * math.cos(p), math.cos(t) * math.cos(p), -math.sin(p)])
    return float(np.asarray(ponded) @ direction) < -1e-9 * float(np.linalg.norm(ponded))


def _angles(unit: np.ndarray, roles: tuple[str, ...]) -> dict[str, np.ndarray]:
    """The six angles between traces (RF-10) of a batch of wedges with outward unit normals (N, m, 3)."""

    def normal(role):
        return unit[:, roles.index(role)]

    out = {}
    for name, (f, g, h) in {"face_j1_j2": (FACE, JOINT_1, JOINT_2), "face_j1_crest": (FACE, JOINT_1, UPPER),
                            "face_j2_crest": (FACE, JOINT_2, UPPER), "upper_j1_j2": (UPPER, JOINT_1, JOINT_2),
                            "upper_j1_crest": (UPPER, JOINT_1, FACE),
                            "upper_j2_crest": (UPPER, JOINT_2, FACE)}.items():
        out[name] = face_angle(normal(f), normal(g), normal(h)).angle
    return out


def _measure(group: list[_Candidate], slope: Slope, geometry, joints: Joints, numbers: dict,
             options: WedgeOptions) -> list[dict]:
    """The results of wedges of the same kind (the same roles of their half-spaces)."""

    roles = group[0].shape.roles
    normals = np.array([c.shape.normals for c in group])
    ds = np.array([c.shape.ds for c in group])
    result = block(normals, ds, group[0].shape.layout)
    unit = normals / np.linalg.norm(normals, axis=2)[..., None]
    angles = _angles(unit, roles)
    j1, j2 = roles.index(JOINT_1), roles.index(JOINT_2)
    line = intersection_line(unit[:, j1], unit[:, j2])
    origin = np.array(slope.origin, dtype=float)
    back = np.array(geometry.back_vector, dtype=float)
    crest = np.asarray(geometry.crest, dtype=float)
    unit_weight = slope.material.unit_weight

    out: list[dict | None] = [None] * len(group)
    joint_slots = [i for i, role in enumerate(roles) if role in JOINT_ROLES]
    # the water on every wedge of the group (spec 007): its force joins the active ones
    keys_by_slot = [[_property_key(c, role, joints, numbers) if role in JOINT_ROLES else "" for role in roles]
                    for c in group]
    water, water_force_design = water_of(options.water, slope, geometry, roles, result, keys_by_slot, joints,
                                         options.standard, (normals, ds), WEDGE_LAW)
    # the shotcrete on the slope face of every wedge (spec 009, RF-11): its weight joins that of the wedge
    kinds = [int(KINDS[r]) for r in roles]
    shotcreted = shotcrete_on_blocks(options.support, roles, kinds, result, options.standard)
    block_weight = unit_weight * result.volume + shotcreted.weight
    # the loads on every wedge of the group (spec 008, RF-5, RF-10, RF-12): active and passive forces
    loads = loads_on_blocks(options.loads, geometry.facing_vector, roles, result.face_area,
                            design_weight(block_weight, options.standard).value, options.standard, geometry)
    # the joints each wedge rests on: those that are faces of it (a basal plane may not be)
    present = [tuple(s for s in joint_slots if result.face_area[n, s] > _NO_FACE * result.face_area[n].max())
               for n in range(len(group))]
    # first the forces without the bolts and the movement they give (spec 009, decision 8), then the bolts
    bolting = options.support is not None and options.support.has_bolts()
    prepared, movement = {}, np.full((len(group), 3), np.nan)
    for faces in sorted(set(present)):
        rows = [n for n in range(len(group)) if present[n] == faces]
        design_w = design_weight(block_weight[rows], options.standard).value
        active = 0.0 if options.active is None else np.asarray(options.active([group[n].shape for n in rows], result, rows),
                                                                 dtype=float)
        active = active + water_force_design[rows] + loads.active[rows]
        prepared[faces] = (rows, design_w, active)
        if bolting:
            movement[rows] = movement_without_bolts(unit[rows][:, list(faces)], design_w, active)
    bolted = None
    if bolting:
        bolted = bolts_on_blocks(options.support, geometry, origin, roles, kinds, group[0].shape.layout, normals, ds,
                                 result, movement, options.standard, options.bolt_details)
    for faces, (rows, design_w, active) in prepared.items():
        keys = []
        for n in rows:
            keys += [_property_key(group[n], roles[s], joints, numbers) for s in faces]
        model, params, waviness, favourable = property_arrays(joints, keys)
        designed = design_strength(model, params, waviness, strength_multipliers(joints, keys), options.standard)
        k = len(faces)
        weight = unit_weight * result.volume[rows]
        passive = loads.passive[rows] + shotcreted.force[rows]
        others = active  # the active forces without the active bolts (review R01-05)
        if bolted is not None:
            active = active + bolted.active[rows]
            passive = passive + bolted.passive[rows]
        limit = max_angle(options.barton_bandis_limit)  # R01-04, RF-1
        equilibrium = block_equilibrium(
            unit[rows][:, list(faces)], result.face_area[rows][:, list(faces)], model.reshape(-1, k),
            designed.params.reshape(-1, k, PARAMETER_SLOTS), designed.waviness.reshape(-1, k), design_w, active,
            passive, max_angle=limit,
            strength_factor=designed.strength_factor.reshape(-1, k))
        held = np.zeros(len(rows), dtype=bool)
        if bolted is not None:  # review R01-05, RF-1: the active bolts do not push the wedge, they hold it
            held = held_by_bolts(design_w, others, bolted.active[rows], moving(equilibrium), equilibrium.direction,
                                 np.isfinite(movement[rows]).all(axis=1))
            equilibrium = held_equilibrium(equilibrium, held)
        if options.brief:  # R02-14, RF-1
            for i, n in enumerate(rows):
                out[n] = _brief_data(group[n], roles, equilibrium, i, faces, float(result.volume[n]), float(weight[i]),
                                     bool(held[i]))
            continue
        strengths, above = shear_strengths(model, designed, equilibrium.normal_force, equilibrium.normal_stress, limit)
        strengths, above = strengths.reshape(-1, k), above.reshape(-1, k)
        for i, n in enumerate(rows):
            out[n] = _wedge_data(group[n], roles, result, n, equilibrium, strengths[i], i, faces, weight[i],
                                 favourable[i * k:(i + 1) * k], angles, line, origin, back, crest, slope,
                                 options, numbers, water, water_force_design[n], loads, bolted, shotcreted, bool(held[i]))
            # R01-04, RF-2: the joints whose angle of Barton-Bandis passes 70°
            out[n]["angle_above_70"] = [roles[faces[j]] for j in range(k) if above[i, j]]
            # review R01-27, RF-4: the waviness of each face, that of its property in this calculation (a sample's
            # in a probabilistic one), as the row of a planar block keeps its own; its strength includes it
            wavy = {roles[faces[j]]: float(waviness[i * k + j]) for j in range(k)}
            for face in out[n]["faces"]:
                face["waviness"] = wavy.get(face["role"], 0.0)
    return out


def _property_key(candidate: _Candidate, role: str, joints: Joints, numbers: dict) -> str:
    if role == BASAL:
        return joints.basal.orientations[candidate.basal - 1].property
    number = candidate.joints[0] if role == JOINT_1 else candidate.joints[1]
    return numbers[number].property


def _mode_of(equilibrium, i: int, roles, faces, held: bool) -> tuple[str, list[str]]:
    """The mode of a wedge and the joints it slides on; one held by its bolts is stable, but by its support (review
    R01-05, RF-1)."""

    mode = MODES.get(FailureMode(int(equilibrium.mode[i])), "none")
    on = [roles[faces[int(f)]] for f in equilibrium.faces[i] if f >= 0]
    if mode == "sliding_one" and not held:
        on = on[:1]
    return (HELD if held else mode), on


def _brief_data(candidate, roles, equilibrium, i: int, faces, volume: float, weight: float, held: bool) -> dict:
    """What the optimization of a pattern reads of a wedge (R02-14, RF-1): its factor of safety, its volume, and what
    the mode filter and the minimum size need to leave it out (specs 015 and R01-12)."""

    mode, on = _mode_of(equilibrium, i, roles, faces, held)
    return {"joints": list(candidate.joints), "basal": candidate.basal, "block_codes": [list(c) for c in candidate.codes],
            "fs": float(equilibrium.fs[i]), "mode": mode,
            "sliding_on": on, "held_by_support": held, "volume": volume, "weight": weight,
            "sliding": {"trend": _finite(equilibrium.trend[i]), "plunge": _finite(equilibrium.plunge[i])}}


def _wedge_data(candidate, roles, result, n, equilibrium, strengths, i, faces, weight, favourable, angles, line, origin, back,
                crest, slope, options, numbers, water: BlockWater | None, water_total, loads: BlockLoads,
                bolted: Bolted | None = None, shotcreted: Shotcreted | None = None, held: bool = False) -> dict:
    shape = candidate.shape
    area = result.face_area[n]
    face_area = float(area[roles.index(FACE)])
    fs = float(equilibrium.fs[i])
    mode, on = _mode_of(equilibrium, i, roles, faces, held)
    stable = int(equilibrium.mode[i]) == int(FailureMode.STABLE)
    driving = float(equilibrium.driving_force[i])
    resisting = float(equilibrium.resisting_force[i])
    pressure = required_pressure(options.design_fs, fs, driving, resisting, face_area, stable)
    points = result.vertices[n].reshape(-1, 3)
    points = points[np.isfinite(points).all(axis=1)]
    backbreak = float(np.max((points - origin) @ back))
    # its length along the crest: the L of the spill width of the bench design (spec 013, RF-12)
    crest_length = float(np.ptp(points @ crest))
    edges = result.edge_length[n]
    face, upper = roles.index(FACE), roles.index(UPPER)
    faces_data = []
    for slot, role in enumerate(roles):
        if role not in JOINT_ROLES:
            continue
        number = (candidate.joints[0] if role == JOINT_1 else candidate.joints[1]) if role != BASAL else None
        k = faces.index(slot) if slot in faces else -1
        faces_data.append({
            "role": role, "joint": number, "basal": candidate.basal if role == BASAL else None,
            "area": float(area[slot]),
            "normal_force": float(equilibrium.normal_force[i, k]) if k >= 0 else 0.0,
            "normal_stress": float(equilibrium.normal_stress[i, k]) if k >= 0 else 0.0,
            "shear_strength": float(strengths[k]) if k >= 0 else 0.0,
            "trace_length": float(max(edges[slot, face], edges[slot, upper])),
            # R02-12, RF-2: its trace on the slope face, the one the shotcrete takes (the trace above may be the one on
            # the upper face, the longer)
            "face_trace": float(edges[slot, face]),
            "persistence": float(result.persistence[n, slot]),
            # the groundwater on the face (spec 007, RF-25): its force and its mean pressure
            "water_force": float(water.joint_force[n, slot]) if water is not None else 0.0,
            "water_pressure": float(water.joint_pressure[n, slot]) if water is not None else 0.0,
        })
    areas = {role: float(area[slot]) for slot, role in enumerate(roles)}
    for role in (FACE, UPPER, CRACK):
        areas.setdefault(role, 0.0)
    crack = roles.index(CRACK) if CRACK in roles else -1
    ponded = water.ponded[n] if water is not None else np.zeros(3)
    favoured = ["cohesion"] if any(f for f, slot in zip(favourable, faces)) else []
    if ponded_favours(ponded, float(equilibrium.trend[i]), float(equilibrium.plunge[i])):
        favoured.append("ponded_water")  # spec 007, RF-26
    favoured += loads_favoured(loads, n, float(equilibrium.trend[i]), float(equilibrium.plunge[i]))  # spec 008
    favoured += support_favoured(bolted, shotcreted, n, float(equilibrium.trend[i]), float(equilibrium.plunge[i]))
    if held and "active_bolts" not in favoured:
        favoured.append("active_bolts")
    return {
        "joints": list(candidate.joints), "basal": candidate.basal, "code": shape.code,
        # R03-03, RF-2: the codes that give it, each with its basal orientation (none without the basal joint set), and
        # its shape
        "block_codes": [list(c) for c in candidate.codes], "form": form_of(roles, area, edges, shape.socket),
        "fs": fs, "mode": mode, "sliding_on": on,
        # review R01-05, RF-1: its active bolts would push it where no other force does: they hold it
        "held_by_support": held,
        "volume": float(result.volume[n]), "weight": float(weight), "height": float(shape.height),
        "areas": areas, "faces": faces_data,
        "driving_force": driving, "resisting_force": resisting, "required_pressure": pressure,
        "sliding": {"trend": _finite(equilibrium.trend[i]), "plunge": _finite(equilibrium.plunge[i])},
        "intersection": {"trend": _finite(line.trend[n]), "plunge": _finite(line.plunge[n]),
                         "length": float(edges[roles.index(JOINT_1), roles.index(JOINT_2)])},
        "angles": {name: _finite(values[n]) for name, values in angles.items()},
        "bench_width": slope.upper_face.bench_width if not slope.upper_face.use_default_bench_width else backbreak,
        "backbreak": backbreak, "crest_length": crest_length, "scale": float(shape.scale), "scaled_by": shape.governs,
        # the scaling of the user (spec 015, RF-15): its factor and the parameter that governs it ("" without it)
        "scaling": float(shape.scaling), "scaling_by": shape.scaling_by,
        # the trace and the persistence of the tension crack, the current values of its limits (spec 015, RF-8)
        "crack_trace": float(max(edges[crack, face], edges[crack, upper])) if crack >= 0 else 0.0,
        "crack_persistence": float(result.persistence[n, crack]) if crack >= 0 else 0.0,
        "socket": bool(shape.socket), "tension_crack": bool(shape.crack),
        # review R01-34, RF-2: the tension crack does not go through the wedge, which is computed without it
        "crack_outside": bool(shape.crack_outside),
        "favourable": favoured,
        # the water on the wedge (spec 007, RF-25): the design force of all of it, the groundwater on the crack,
        # the ponded water
        "water": {"total": [float(v) for v in water_total],
                  "tension_crack": float(water.joint_force[n, crack]) if water is not None and crack >= 0 else 0.0,
                  "tension_crack_pressure": float(water.joint_pressure[n, crack])
                  if water is not None and crack >= 0 else 0.0,
                  "ponded": [float(v) for v in ponded]},
        # the design forces of the loads on the wedge (spec 008, RF-19)
        "loads": loads_data(loads, n),
        # its bolts and its shotcrete (spec 009, RF-19)
        "support": support_data(bolted, shotcreted, n),
    }


def _shapes(slope, geometry, joints, combos, normals, options) -> tuple[list[_Candidate], list[dict]]:
    candidates, skipped = _unscaled(slope, geometry, joints, combos, normals, options)
    return _scaled(candidates, slope, geometry, options), skipped


def _unscaled(slope, geometry, joints, combos, normals, options) -> tuple[list[_Candidate], list[dict]]:
    candidates, skipped = [], []
    if options.block_shape == "basal_joint":  # RF-6: each pair with each orientation of the basal joint set
        problem = basal_limits(slope)
        basal = joints.basal_set().orientations
        for pair in combos.wedge:
            found = []
            for row, orientation in enumerate(basal, start=1):
                if problem is not None:
                    skipped.append(_skipped(pair, row, say(problem)))
                    continue
                shapes = basal_wedges(slope, geometry, pair[0], pair[1], row, normals[pair[0]], normals[pair[1]],
                                      upward(orientation.dip, orientation.dip_direction), options.socket_wedges)
                if isinstance(shapes, Said):
                    skipped.append(_skipped(pair, row, shapes))
                else:
                    found += [(row, shape) for shape in shapes]
            candidates += [_Candidate(pair, codes[0][0] if BASAL in shape.roles else None, shape, codes)
                           for codes, shape in once_for_all(found)]  # R03-03, RF-1, RF-4
        return candidates, skipped
    shapes = tetrahedra(slope, geometry, [(a, b, normals[a], normals[b]) for a, b in combos.wedge], options.persistence)
    for pair, shape in zip(combos.wedge, shapes):
        if isinstance(shape, Said):
            skipped.append(_skipped(pair, None, shape))
        else:
            candidates.append(_Candidate(pair, None, shape))
    return candidates, skipped


def _scaled(candidates: list[_Candidate], slope, geometry, options) -> list[_Candidate]:
    """The wedges scaled to the limits of the user (spec 015, RF-10 to RF-12)."""

    if not options.scale:
        return candidates
    shapes = scaled_wedges([c.shape for c in candidates], options.scale, slope.material.unit_weight, slope, geometry)
    return [replace(c, shape=s) for c, s in zip(candidates, shapes)]


#: the shapes of the last slopes and joints (spec 009: the optimization computes the same wedges again and again with
#: other bolts; the shapes are 3/4 of the time of a large project)
_SHAPES: dict[str, tuple] = {}


def _shape_key(slope, joints, options) -> str:
    """What the shapes of the wedges depend on: the slope without its material and the planes of the joints, not their
    properties (a sensitivity analysis sweeps a strength or the unit weight over the same shapes, spec 011)."""

    planes = tuple((f.included, tuple((o.dip, o.dip_direction) for o in f.orientations)) for f in joints.families)
    basal = tuple((o.dip, o.dip_direction) for o in joints.basal_set().orientations)
    # spec 015: the limits of the user, and the unit weight when the weight is one of them
    weight = slope.material.unit_weight if options.scale and "weight" in options.scale else None
    return repr((replace(slope, material=None), planes, basal, options.block_shape, options.socket_wedges, options.only,
                 options.persistence, sorted((options.scale or {}).items()), weight))


def _cached_shapes(slope, geometry, joints, combos, normals, options):
    key = _shape_key(slope, joints, options)
    if key not in _SHAPES:
        if len(_SHAPES) >= 2:
            _SHAPES.pop(next(iter(_SHAPES)))
        _SHAPES[key] = _shapes(slope, geometry, joints, combos, normals, options)
    candidates, skipped = _SHAPES[key]
    return list(candidates), list(skipped)


def wedge_results(slope: Slope, joints: Joints, options: WedgeOptions = WedgeOptions()) -> dict:
    """Every wedge of ``slope`` and ``joints`` (values in range) with ``options`` (RF-2 to RF-15)."""

    geometry = slope_geometry(slope)
    summary = {"block_shape": options.block_shape, "design_fs": options.design_fs,
               "over_design": bool(options.standard.over_design), "wedges": [], "skipped": [], "critical": None,
               "min_fs": None, "reason": None, "problems": [p.as_dict() for p in geometry.problems],
               "water": water_summary(options.water, slope.tension_crack.exists), "loads": loads_summary(options.loads),
               "support": support_summary(options.support), "optimization": None, "excluded": [], "warnings": [],
               "mode_filter": filtering.summary(options.mode_filter), "minimum_size": filtering.minimum_summary(options.minimum), "scale": {"limits": dict(options.scale or {})},
               "barton_bandis_limit": bool(options.barton_bandis_limit)}  # R01-04, RF-2
    if geometry.problems:
        summary["reason"] = geometry.problems[0].as_dict()
        return summary
    combos = restricted(combinations(slope, joints), pairs=options.only)
    numbers = {n.number: n for n in combos.numbers}
    normals = {n.number: upward(n.dip, n.dip_direction) for n in combos.numbers}
    candidates, skipped = _cached_shapes(slope, geometry, joints, combos, normals, options)
    skipped = [_skipped(s.joints, None, s.reason) for s in combos.wedge_skipped] + skipped
    if options.block_shape == "basal_joint":  # R03-03, RF-6: what is tried, which may form several wedges
        summary["combinations"] = len(combos.wedge_skipped) + len(combos.wedge) * len(joints.basal_set().orientations)
    groups: dict[tuple[str, ...], list[int]] = {}
    for index, candidate in enumerate(candidates):
        groups.setdefault(candidate.shape.roles, []).append(index)
    wedges: list[dict | None] = [None] * len(candidates)
    for indices in groups.values():
        for index, data in zip(indices, _measure([candidates[i] for i in indices], slope, geometry, joints,
                                                 numbers, options)):
            wedges[index] = data
    order = sorted(range(len(candidates)), key=lambda i: (candidates[i].joints, candidates[i].codes[:1]))
    wedges = [wedges[i] for i in order]
    for number, wedge in enumerate(wedges, start=1):
        wedge["id"] = number  # numbered before the filter: the number of a wedge does not change with it (decision 9)
    wedges, excluded = filtering.split("wedge", wedges, options.mode_filter,
                                         options.minimum)  # spec 015, RF-2; R01-12, RF-1
    summary["wedges"], summary["excluded"] = wedges, excluded
    if not options.brief:
        summary["warnings"] = [said.as_dict() for said in spot_bolt_warnings("wedge", summary)]  # R02-08, RF-1
    summary["skipped"] = sorted(skipped, key=lambda s: (s["joints"], s["basal"] or 0))
    if wedges:
        lowest = min(w["fs"] for w in wedges)
        critical = next(w for w in wedges if w["fs"] <= lowest + _TIE * abs(lowest))
        summary["critical"], summary["min_fs"] = critical["id"], critical["fs"]
        if not options.brief:
            kept_bolts(wedges, critical["id"])
            kept_bolts(excluded, None)
    elif excluded:  # spec 015, RF-5: not «no block is formed»
        summary["reason"] = filtering.all_excluded(excluded).as_dict()  # R01-12, RF-2
        if not options.brief:
            kept_bolts(excluded, None)
    elif summary["skipped"]:
        codes = Counter(s["reason"]["code"] for s in summary["skipped"])
        common = codes.most_common(1)[0][0]
        summary["reason"] = next(s["reason"] for s in summary["skipped"] if s["reason"]["code"] == common)
    return summary


def options_of(settings) -> WedgeOptions:
    """The options of the project settings (spec 001's section, with the fields of this spec)."""

    return WedgeOptions(getattr(settings, "design_fs", 1.0), getattr(settings, "design_standard", NONE),
                        getattr(settings, "block_shape", "wedge"), getattr(settings, "socket_wedges", False),
                        barton_bandis_limit=getattr(settings, "barton_bandis_limit", True))


def shape_options(project) -> WedgeOptions:
    """The options of ``project`` the shape of a wedge depends on, as the calculation takes them: the settings, the
    persistence (spec 013, RF-1: only in a probabilistic analysis), the mode filter and the limits of the scaling (spec
    015). The views build the wedge with them too (review R01-03: one place, so what is drawn is what is computed)."""

    from ogr_suprablock.core.scale.model import extra_options

    return replace(options_of(project.section("settings")), persistence=limit_of(project),
                   **extra_options(project, "wedge"))


def wedge_shape(project, joints: tuple[int, int], basal: int | None = None, numbers: Mapping | None = None,
                geometry=None, codes=()) -> WedgeShape | Said:
    """One wedge of ``project`` built as :func:`wedge_results` builds it (review R01-03, RF-1): of the joints ``joints``
    (their numbers, spec 003) and the orientation ``basal`` of the basal joint set (row from 1) or None, with its
    limits, its persistence, its tension crack and the scaling of the user; or why it forms none. ``codes``: the
    ``block_codes`` of its row, the (basal orientation, code) that say which wedge with a basal joint it is (R03-03);
    without them (a result saved before) it is the largest one. ``numbers``: the
    numbered joints of the slope (number → its orientation) and ``geometry`` that of the slope (spec 002), when the
    caller has them."""

    slope = project.section("slope")
    geometry = slope_geometry(slope) if geometry is None else geometry
    options = shape_options(project)
    if numbers is None:
        numbers = {n.number: n for n in combinations(slope, project.section("joints")).numbers}
    first, second = joints
    n1 = upward(numbers[first].dip, numbers[first].dip_direction)
    n2 = upward(numbers[second].dip, numbers[second].dip_direction)
    row, code = codes[0] if codes else (basal, None)
    if row is not None:
        orientation = project.section("joints").basal_set().orientations[row - 1]
        shape = basal_wedge(slope, geometry, first, second, row, n1, n2,
                            upward(orientation.dip, orientation.dip_direction), options.socket_wedges, code)
    else:
        shape = tetrahedra(slope, geometry, [(first, second, n1, n2)], options.persistence)[0]
    if isinstance(shape, Said):
        return shape
    return _scaled([_Candidate((first, second), basal, shape)], slope, geometry, options)[0].shape


def compute(project, cancelled, progress) -> dict:
    """The analysis «wedge» of the host of the calculation (spec 001)."""

    from ogr_suprablock.core.support.optimize import resolved_support

    limit = limit_of(project)  # spec 013, RF-1: only in a probabilistic analysis
    if limit is not None and blocked(project) is not None:
        raise ProjectError(blocked(project))  # RF-6
    support, optimization = resolved_support(project, cancelled, progress)  # spec 009, RF-15
    # spec 015: the mode filter and the scaling; review R01-03: the shape from the options the views take too
    options = replace(shape_options(project), water=project.section("water"), loads=project.section("loads"),
                      support=support)
    data = wedge_results(project.section("slope"), project.section("joints"), options)
    data["optimization"] = optimization
    return data


# registered in the host of the calculation (spec 001) when the sections are imported
from ogr_suprablock.core.project.compute import Analysis, register  # noqa: E402

WEDGE = Analysis("wedge", "Wedge", compute)
register(WEDGE)
