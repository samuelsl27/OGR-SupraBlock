# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The toppling analysis: the blocks of every toppling joint with their equilibrium and the factor of
safety, the critical joint, and what makes none and why (spec 006, RF-3, RF-11 to RF-22; spec 018, the block flexure
toppling; plan, «Equilibrio
de un grupo a un F dado», «Búsqueda del FS», «Estado límite», «Fuerzas externas», «Resultado JSON»).

**Equilibrium** (Goodman and Bray 1976; Hoek and Bray 1981, ch. 10; Wyllie and Mah 2004, ch. 9), per metre
of slope, from the top block of a group down to its toe, at a strength reduction factor F (Alejano and
Alonso 2005). Block n, of weight W, height y and width Δx, on a base at α, gets from the block above a normal
force Pₙ at the height Mₙ of its upslope face and the shear Qₙ = S_j(Pₙ)/F of that joint, and needs from the
block below Pₙ₋₁ at the height Lₙ (the top of their contact):

- toppling, moments about its lower corner on the side of the face:
  Pₙ₋₁,t = [½W(y sin α − Δx cos α) + Pₙ Mₙ − Qₙ Δx − T · 2Δx/3 + ΣMₑ] / Lₙ, with T = ½ σt Δx the tension
  of the base in a triangle, not divided by F (R01-33, RF-5);
- sliding, forces along and across the base: first without the joint below,
  Pₙ₋₁,s = W sin α + Pₙ + ΣFₑ,∥ − S_b(W cos α + Qₙ + ΣFₑ,⊥)/F; only if that is positive, the root of
  W sin α + Pₙ + ΣFₑ,∥ − Pₙ₋₁ − S_b(Rₙ)/F = 0 with Rₙ = W cos α + Qₙ + ΣFₑ,⊥ − S_j(Pₙ₋₁)/F, the base resisting
  nothing once Rₙ ≤ 0 (R01-33, RF-4 and RF-6).

S_j and S_b are the shear forces of the toppling joint and of the base for a normal force on their contact
(OGR-CoreBlock 005, ``shear_force`` and ``JointStrength``; with the design values of OGR-CoreBlock 009): the
joints are fully mobilized. The three rules of R01-33 are those of the program of reference (its table of the blocks
and 18 batch cases with cohesion and tension up to 150 kPa, the review R01-33), the ones its block flexure toppling
follows too (R01-01): without them a block that nothing pushes slid on a base that the cohesion of its joint below
unloaded, and dragged the blocks below with it.

The block is stable if neither force is positive (it passes 0 down), topples if the toppling one is the larger and
slides otherwise. A block that topples pushes the one below at the top of their contact; one that slides at the step
and a third of its height above the base of the one below, b + yₙ₊₁/3, within their contact (R01-41, RF-4: the theory
of toppling of the program of reference and its table of the blocks with 100 kPa of R01-33, all 48 blocks to 0.005 kN;
Goodman and Bray (1976) leave the point of a sliding block to «any other reasonable assumption»). The ratio of the
point of application (spec 008, RF-16) is the block flexure toppling's only (R01-41, RF-5). The toe has no block
below: its forces are those of a support on its face without shear (the toppling one over its height, for the report
only).

**Block flexure toppling** (spec 018; Amini, Majdi and Veshadi 2012; R01-01): on a straight base perpendicular to the
joint (``toppling_section(linear=True)``), the toe is of type 1 and the types alternate up the group (R01-01, RF-1). A
block of type 1 needs the larger of the force not to topple and not to slide, as above (RF-7: the combined modes of
Aydan et al. 1989 never need more, decision 2 of the spec); a column of type 2 the larger of the force not to bend, by
moments about the middle of its base with the calibrated moment its section resists, and the force not to shear
through the intact rock (R01-01, RF-2, RF-3; ``flexure``). A block that slides, shears or bends pushes the one below at
the ratio of the point of application of its mode of the height of the block, Mₙ = min(λ·yₙ₊₁, yₙ); the push from below
acts at the top of their contact. As in the program of reference, whose 22 verification cases of block flexure
toppling this reproduces (R01-01): the joint between two blocks takes its cohesion even when the block above does not
push (in the block toppling a joint resists only when pushed: there the blocks turn apart, R01-01, RF-4); a block or a
column needs a force not to slide, or to shear through the rock, with the shear of the joint below only if it needs one
without it; the tension of the base of a block of type 1, σt·Δx²/3, is not divided by F. Every other strength is
divided by F (RF-10).

**Factor of safety** (RF-14; decision 5): the toe of a group fails at F when it needs a positive force. The
factor of safety of the group is the **first** F, from 0.1, at which it fails: with joints without cohesion
or tension that is the root of a continuous function; with them, the cohesion of a contact appears when its
force leaves 0 and the need of the toe jumps, and the search looks just before every jump. A block that stands
alone fails at the smaller of its toppling and sliding factors, in closed form. The factor of the joint is
the least of all, from 0.1 to 25, and says when it stopped at a limit. The block flexure toppling steps F by 0.01 to
the first at which the toe fails instead, as the program of reference (R01-01, RF-5; ``_Blocks._stepped_fs``).

**Limit state** (RF-17; R02-06): every group walked at the factor of safety of the joint gives the mode of each block,
its forces and the volumes by mode, whatever that factor (above 1 too, as the program of reference). A block that needs
less than a millionth of the forces of its equilibrium stands there and pushes nothing down: the search leaves F up to
1e-9 past the root, and a block at its own limit then needs a remainder of that order, with either sign (R02-06, RF-1:
problem 5 of the manual of verification of toppling, all its blocks at their limit of sliding at once).

**Upslope toppling** (spec 008, RF-17; its decision 1): with external forces the blocks may turn the other way. As
the theory of toppling of the program of reference checks it, a warning, not a factor: a group that reaches the last
block is walked from its toe up, each block turning about the upper corner of its base under its weight, its external
forces, the push R of the block below at the top of their contact L and the shear S_j(R) of that joint (the front
face rises against the block below: the shear holds it back), with the design strength not reduced (F = 1):
P = [L·R − S_j(R)·Δx − ½W(y sin α + Δx cos α) − T·2Δx/3 + Mₑ] / M, M the top of its contact with the block above
(its height for the last one), and max(P, 0) passes up; the last block needing P > 0 from behind topples upslope.
Goodman and Bray (1976) mirrored about the joints.

Units: lengths in m, areas in m² (of the section), volumes in m³, forces in kN per metre of slope, the totals
of weight in kN, stresses in kPa, angles in degrees, the unit weight in kN/m³; the totals take the slope length,
25 m with an automatic one (review R01-25, RF-2; before it, per metre).
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, replace
from typing import Callable

import numpy as np
from ogr_coreblock.design import NONE, DesignStandard, design_water, design_weight
from ogr_coreblock.strength import PARAMETER_SLOTS, JointStrength, StrengthModel, instantaneous, shear_force

from ogr_suprablock.core.joints.combinations import combinations, restricted
from ogr_suprablock.core.joints.model import MODEL_KEYS, Joints
from ogr_suprablock.core.joints.strength import design_strength
from ogr_suprablock.core.loads.model import Loads
from ogr_suprablock.core.loads.toppling import toppling_loads, toppling_moment
from ogr_suprablock.core.messages import Said, say
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Slope, analysis_length
from ogr_suprablock.core.support.model import Support
from ogr_suprablock.core.support.toppling import toppling_bolts
from ogr_suprablock.core.toppling.flexure import CALIBRATED, bender, shearer, slider, toppling_need
from ogr_suprablock.core.toppling.geometry import (
    BLOCK,
    BLOCK_FLEXURE,
    EQUAL_AREA,
    TOE,
    TopplingSection,
    toppling_section,
)
from ogr_suprablock.core.water.model import Water
from ogr_suprablock.core.water.toppling import toppling_water
from ogr_suprablock.core.wedge.analysis import loads_summary, max_angle, property_arrays, support_summary, water_summary


def brentq(*args, **kwargs):
    """``scipy.optimize.brentq``, imported the first time it is used, which then takes the place of this function in
    the module (no cost after): SciPy's optimizers cost most of a second to import, and the MCP server must start in
    less than 2 s (spec 017, «Rendimiento»)."""

    from scipy.optimize import brentq as found

    globals()["brentq"] = found
    return found(*args, **kwargs)


#: the limits of the factor of safety (the theory of toppling of the program of reference; decision 5)
LOWEST, HIGHEST = 0.1, 25.0
#: the ratio of the height at which a sliding block pushes the one below in the block flexure toppling (RF-12; spec 018;
#: R01-41, RF-5: the block toppling pushes at the step and a third of the height of the sliding block)
SLIDING_POINT = 0.75
#: the ratios of the heights at which a shearing and a flexural block push the one below (spec 018, RF-9)
SHEARING_POINT, FLEXURAL_POINT = 0.75, 0.9
#: the modes of a block; a column of the block flexure toppling bends or shears through the rock (spec 018, RF-8)
STABLE, TOPPLING, SLIDING = "stable", "toppling", "sliding"
FLEXURAL, SHEARING = "flexural", "shearing"
#: the kinds of block of the block flexure toppling (spec 018, RF-6): those that topple or slide (type 1) and the
#: columns that bend or shear (type 2)
BLOCK_COLUMN, FLEXURAL_COLUMN = "block", "flexural"
#: two factors of safety this close (relative) are equal: the joint of lower number is the critical one
_TIE = 1e-9
#: the grid of the search of the factor of safety: 41 points from 0.1 to 25 (steps of 15 %)
_GRID = np.geomspace(LOWEST, HIGHEST, 41)
#: the step of the search of the factor of safety of the block flexure toppling (R01-01): a failure between two steps
#: is not seen
FLEXURE_STEP = 0.01
#: the relative width at which the search of the first failure stops, and at which a jump is located
_RESOLUTION = 1e-13
_EVENT = 1e-9
#: a change of the modes of the blocks is not followed closer than this (relative) where the toe holds on both sides:
#: a window of failure narrower than it is not looked for (R02-03, RF-4)
_WINDOW = 1e-6
#: at the limit state, a block that needs less than this fraction of the forces acting on it stands (R02-06, RF-1): the
#: search places F up to ``_EVENT`` (relative) past the root, where every block at its own limit needs a remainder of
#: about that fraction of its forces, positive or not by chance; an absolute tolerance would change with the unit weight
_SETTLE = 1e-6

#: an external force on a block: (fx, fz) kN/m at the point (x, z) of the section (x into the slope from the
#: toe, z up)
Force = tuple[float, float, float, float]


@dataclass(frozen=True)
class TopplingOptions:
    """What the project settings give the analysis: the design standard of spec 004 (its RF-17) and the
    generation of the blocks (RF-1); the ratio of the point of application of a sliding block (RF-12; spec 008
    makes it editable), which only the block flexure toppling uses (R01-41, RF-5); and the external forces of each
    block, kN per metre, from the joint and its section: where specs 007 (water), 008 (loads, seismic) and 009 (bolts)
    add theirs (RF-15); none by default."""

    standard: DesignStandard = NONE
    generation: str = EQUAL_AREA
    sliding_point: float = SLIDING_POINT
    active: Callable[[int, TopplingSection], list[list[Force]]] | None = None
    #: the water of the slope (spec 007, RF-15, RF-16): its forces join the external forces of each block
    water: Water | None = None
    #: the loads of the slope (spec 008): their forces join the external forces of each block, and their ratio of the
    #: point of application, when given, is the one used (RF-16)
    loads: Loads | None = None
    #: the support of the slope (spec 009, RF-13): its bolts join the external forces of each block, and those
    #: anchored inside the blocks act as a couple when ``bolt_force_couple`` (RF-14); the shotcrete is not applied
    support: Support | None = None
    bolt_force_couple: bool = False
    #: whether each bolt gives its tensile capacity alone, as the program of reference, to compare (R02-15, RF-4)
    bolt_tension_only: bool = False
    #: the joints to compute, None for all: a sensitivity analysis follows one joint (spec 011)
    only: tuple[int, ...] | None = None
    #: the toppling model (spec 018, RF-1) and, for the block flexure without loads, the ratios of the points of
    #: application of shearing and flexural blocks (with loads, those of the loads, RF-4)
    model: str = BLOCK
    shearing_point: float = SHEARING_POINT
    flexural_point: float = FLEXURAL_POINT
    #: the angle of Barton-Bandis of the joints and the base limited to 70° (R01-04, RF-1); without it, as
    #: OGR-CoreBlock 005 leaves it (RF-4)
    barton_bandis_limit: bool = True


class _Strength:
    """The design strength of a joint property (OGR-CoreBlock 005 and 009): the shear force S(N, A) kN on a
    contact of length A m (per metre) under a normal force N kN, and the tensile strength kPa. With
    Mohr-Coulomb its line, c + σn (tan φ + tan i), is read once from the core and evaluated here; Barton-Bandis
    and the power curve are evaluated value by value by ``JointStrength`` of the core (005, RF-20; review R01-22),
    built once with the design parameters and the largest angle of Barton-Bandis ``limit`` (R01-04, RF-1;
    :func:`~ogr_suprablock.core.wedge.analysis.max_angle`)."""

    def __init__(self, prop, standard: DesignStandard, limit: float | None = None) -> None:
        values = list(prop.values()) + [0.0] * (PARAMETER_SLOTS - len(prop.values()))
        model = MODEL_KEYS[prop.model]
        designed = design_strength(np.array([int(model)]), np.array([values], dtype=float),
                                   np.array([prop.waviness], dtype=float), [prop.strength_multiplier],  # R02-19
                                   standard)
        self.model = np.array([int(model)])
        self.params = designed.params.reshape(1, PARAMETER_SLOTS)
        self.waviness = designed.waviness.reshape(1)
        self.factor = float(designed.strength_factor[0])
        self.limit = limit
        unit = shear_force(self.model, self.params, self.waviness, np.array([0.0]), np.array([1.0]),
                           np.array([True]))
        self.tension = float(unit.tensile[0]) / self.factor
        self.linear = model is StrengthModel.MOHR_COULOMB
        if self.linear:
            line = instantaneous(self.model, self.params, self.waviness, np.array([1.0]))
            self.cohesion = float(line.cohesion[0]) / self.factor
            self.friction = float(line.slope[0]) / self.factor
        else:
            #: the property evaluated value by value (OGR-CoreBlock 005, RF-20): the same values as ``shear_force``
            #: at about a microsecond each, against ~0.1 ms of a batch of one (review R01-22)
            self.joint = JointStrength(model, self.params[0], float(self.waviness[0]), max_angle=limit)
            self.cohesion = self.joint.shear(0.0, 1.0) / self.factor
            self.friction = math.nan

    def shear(self, normal: float, length: float) -> float:
        """S(N, A), kN; 0 without contact. Mohr-Coulomb keeps its line under tension down to 0, c·A + N tan φ
        ≥ 0: the «shear function» of the theory of toppling of the program of reference with its constraint
        S ≥ 0 (its problem 9 needs it, decision 5); the other models give no strength under tension
        (OGR-CoreBlock 005, which ``JointStrength.shear`` applies)."""

        if length <= 0.0:
            return 0.0
        if self.linear:
            return max(0.0, self.cohesion * length + normal * self.friction)
        return self.joint.shear(normal, length) / self.factor

    def above_70(self, normal: float, length: float) -> bool:
        """Whether the angle of Barton-Bandis passes 70° under N kN on A m (OGR-CoreBlock 005, ``beyond_angle_limit``;
        R01-04, RF-2); never with the other models, without contact or under tension."""

        if self.linear or length <= 0.0 or normal <= 0.0:
            return False
        return self.joint.beyond_angle_limit(normal / length)


def mohr_coulomb(cohesion: float, friction: float, tension: float = 0.0, standard: DesignStandard = NONE) -> _Strength:
    """The design strength of Mohr-Coulomb with ``cohesion`` and ``tension`` (kPa) and ``friction`` (degrees), without
    waviness: the intact rock of the block flexure toppling (spec 018, RF-10), with the partial factors of Mohr-Coulomb
    of OGR-CoreBlock 009."""

    from ogr_suprablock.core.joints.model import JointProperty

    return _Strength(JointProperty("rock", "rock", "#000000", "mohr_coulomb",
                                   {"mohr_coulomb": (float(cohesion), float(friction), float(tension))}), standard)


@dataclass
class _Row:
    """One block at one F: its two needs, the force it passes down and how, and what acted on it."""

    toppling: float
    sliding: float
    mode: str
    passed: float
    thrust_height: float
    from_above: float
    shear_above: float
    along: float
    across: float


def _settled(need: float, drive: float, above: float, height: float, shear: float, width: float, resisting: float,
             lever: float, along: float, across: float) -> bool:
    """Whether a block that needs ``need`` > 0 kN at the limit state stands all the same (R02-06, RF-1): the need is less
    than ``_SETTLE`` times the forces of its equilibrium, those along and across its base and the moments about its
    pivot over the lever of the push from below (the terms of :func:`~ogr_suprablock.core.toppling.flexure.toppling_need`
    and of the sliding need, in magnitude). Relative to them, the test is the same with every unit weight: without
    cohesion, water or loads every force is proportional to it."""

    moments = abs(drive) + abs(above * height) + abs(shear * width) + abs(resisting)
    scale = abs(along) + abs(across) + (moments / lever if lever > 0.0 else 0.0)
    return need <= _SETTLE * scale


@dataclass(frozen=True)
class _State:
    fails: bool
    need: float
    pattern: tuple | None


class _Blocks:
    """The equilibrium of the blocks of one joint (RF-11 to RF-15)."""

    def __init__(self, section: TopplingSection, weights: list[float], joint: _Strength, base: _Strength,
                 ratio: float, forces: list[list[Force]] | None, rock: _Strength | None = None,
                 ratios: tuple[float, float] = (SHEARING_POINT, FLEXURAL_POINT)) -> None:
        self.section, self.weights, self.joint, self.base, self.ratio = section, weights, joint, base, ratio
        # spec 018, RF-6: with the intact rock, the block flexure toppling: the top block is of type 1 and the types
        # alternate down to the toe
        self.rock = rock
        self.points = {STABLE: 1.0, TOPPLING: 1.0, SLIDING: ratio, SHEARING: ratios[0], FLEXURAL: ratios[1]}
        a = math.radians(section.base_angle)
        self.sin, self.cos = math.sin(a), math.cos(a)
        count = len(section.heights)
        self.forces = [list(forces[i]) if forces else [] for i in range(count)]
        self.external = [self._external(i, self.forces[i]) for i in range(count)]
        # what does not change with F, block by block: the moment of its weight and of the external forces
        # about its pivot, the forces along and across its base, and its contacts
        dx = section.spacing
        self.drive = [0.5 * w * (y * self.sin - dx * self.cos) + e[2]
                      for y, w, e in zip(section.heights, weights, self.external)]
        self.along = [w * self.sin + e[0] for w, e in zip(weights, self.external)]
        self.across = [w * self.cos + e[1] for w, e in zip(weights, self.external)]
        self.top = [section.upper_contact(i) for i in range(count)]
        self.lower = [section.lower_contact(i) for i in range(count)]
        # R01-01, RF-1: the toe of each group is of type 1 and the types alternate up to its top block
        self.columns = [BLOCK_COLUMN] * count
        if rock is not None:
            for lo, hi in section.groups()[0]:
                for i in range(lo + 1, hi + 1, 2):
                    self.columns[i] = FLEXURAL_COLUMN
        self.bending = [column == FLEXURAL_COLUMN for column in self.columns]
        # the moment of the weight and of the external forces about the middle of the base of a column (spec 018,
        # RF-8): that about the lower corner plus half the width times the force across the base
        self.centre = [0.5 * w * y * self.sin + e[2] + 0.5 * dx * e[1]
                       for y, w, e in zip(section.heights, weights, self.external)]
        # the jumps of the need of the toe come from the cohesion and the tension of the joints (decision 5)
        self.cohesive = joint.cohesion > 0.0 or joint.tension > 0.0

    def _external(self, i: int, forces: list[Force]) -> tuple[float, float, float]:
        """Σ of the external forces of block i: along the base downslope, across it into the base, and their
        moment about the lower corner on the side of the face (toppling positive)."""

        s, dx = self.section, self.section.spacing
        along = across = moment = 0.0
        for fx, fz, x, z in forces:
            u, v = x * self.cos + z * self.sin, -x * self.sin + z * self.cos
            fu, fv = fx * self.cos + fz * self.sin, -fx * self.sin + fz * self.cos
            along -= fu
            across -= fv
            moment += (u - i * dx) * fv - (v - s.base_level(i)) * fu
        return along, across, moment

    def walk(self, lo: int, hi: int, factor: float, rows: dict | None = None) -> tuple[float, tuple | None]:
        """The group (lo, hi) at F = ``factor``, from the top down: the need of its toe and which contacts carry a
        force; with ``rows``, each block's row there."""

        if self.rock is not None:
            return self._flexure_walk(lo, hi, factor, rows)
        joint, base, dx = self.joint, self.base, self.section.spacing
        step = self.section.step
        linear, cohesion, friction = joint.linear, joint.cohesion, joint.friction
        heights, tops, lowers = self.section.heights, self.top, self.lower
        drives, alongs, acrosses = self.drive, self.along, self.across
        above, above_mode = 0.0, STABLE
        # R01-33, RF-5: the tension of the base in a triangle, ½·σt·Δx at 2Δx/3, not divided by F
        resisting = base.tension * dx * 0.5 * 2.0 * dx / 3.0
        # the mode of each block above the toe: where it changes, the need of the toe may jump (R02-03, RF-4)
        pattern = []
        # the needs with the strengths and F bound once for the walk (``flexure``); the base opens when the shear of
        # the joint below takes its whole normal force (R01-33, RF-6)
        slide_on_base = slider(joint, base, dx, factor, open_base=True)
        need = 0.0
        for i in range(hi, lo - 1, -1):
            top = tops[i] if i < hi else 0.0
            # the push of the block above: at the top of the contact if it topples; if it slides, at the step and a third
            # of its height, within the contact (R01-41, RF-4)
            if above_mode == SLIDING:
                height = step + heights[i + 1] / 3.0
                height = height if height < top else top
            else:
                height = top
            if above > 0.0:
                length = top - step
                if linear:  # the line of Mohr-Coulomb down to 0 (``_Strength.shear``), written out: the hot loop
                    shear = cohesion * length + above * friction
                    shear = shear / factor if shear > 0.0 else 0.0
                else:
                    shear = joint.shear(above, length) / factor
            else:
                shear = 0.0
            along = alongs[i] + above
            across = acrosses[i] + shear
            if i > lo:
                topple = toppling_need(drives[i], above, height, shear, dx, resisting, lowers[i])
                # R01-33, RF-4: first without the shear of the joint below; only a block that needs a force takes it
                loose = along - base.shear(across, dx) / factor
                slide = slide_on_base(along, across, lowers[i]) if loose > 0.0 else loose
            else:  # the toe: a support on its face, without shear
                topple = toppling_need(drives[i], above, height, shear, dx, resisting, heights[i])
                slide = along - base.shear(across, dx) / factor
            if topple >= slide:
                need, mode = topple, TOPPLING
            else:
                need, mode = slide, SLIDING
            if need <= 0.0 or (rows is not None and _settled(need, drives[i], above, height, shear, dx, resisting,
                                                             lowers[i] if i > lo else heights[i], along, across)):
                mode, passed = STABLE, 0.0
            else:
                passed = need
            if rows is not None:
                rows[i] = _Row(topple, slide, mode, passed, height, above, shear, along, across)
            if i > lo:
                pattern.append(mode)
            above, above_mode = passed, mode
        return need, tuple(pattern)

    def _flexure_walk(self, lo: int, hi: int, factor: float, rows: dict | None) -> tuple[float, None]:
        """:meth:`walk` of the block flexure toppling (spec 018; R01-01, RF-1 to RF-4 and RF-6): the blocks of type 1
        topple or slide, the columns of type 2 bend or shear through the rock. Without a pattern: its search steps F
        (:meth:`_stepped_fs`)."""

        joint, base, rock, dx = self.joint, self.base, self.rock, self.section.spacing
        heights, tops, lowers, bending = self.section.heights, self.top, self.lower, self.bending
        drives, centres, alongs, acrosses, points = self.drive, self.centre, self.along, self.across, self.points
        # R01-01: the tension of the base of a block of type 1 in a triangle, σt·Δx/2 at 2Δx/3, not divided by F
        resisting = base.tension * dx * dx / 3.0
        slide_on_base = slider(joint, base, dx, factor)
        bend = bender(joint, dx, rock.tension, factor, CALIBRATED, transmitted=True)
        shear_rock = shearer(joint, rock, dx, factor)
        above, above_mode, need = 0.0, STABLE, 0.0
        for i in range(hi, lo - 1, -1):
            y = heights[i]
            if i < hi:
                # the block above pushes at the ratio of its mode of its own height, within this one (R01-01, RF-2),
                # and their joint takes its cohesion even without a push (R01-01, RF-4)
                height = points[above_mode] * heights[i + 1]
                height = height if height < y else y
                shear = joint.shear(above, tops[i]) / factor
            else:
                height = shear = 0.0
            along = alongs[i] + above
            across = acrosses[i] + shear
            contact = lowers[i] if i > lo else 0.0
            lever = contact if contact > 0.0 else y  # the push from below, at the top of the contact
            if bending[i]:  # a column bends or shears through the rock (RF-8; R01-01, RF-2, RF-3)
                topple = bend(centres[i], above, height, shear, acrosses[i], lever, contact)
                slide = shear_rock(along, across, contact)
                failing, other = FLEXURAL, SHEARING
            else:
                topple = toppling_need(drives[i], above, height, shear, dx, resisting, lever)
                # without the shear of the joint below first: only a block that needs a force takes it
                loose = along - base.shear(across, dx) / factor
                slide = slide_on_base(along, across, contact) if loose > 0.0 and contact > 0.0 else loose
                failing, other = TOPPLING, SLIDING
            if topple >= slide:
                need, mode = topple, failing
            else:
                need, mode = slide, other
            if need <= 0.0 or (rows is not None and _settled(need, centres[i] if bending[i] else drives[i], above,
                                                             height, shear, dx, resisting, lever, along, across)):
                mode, passed = STABLE, 0.0
            else:
                passed = need
            if rows is not None:
                rows[i] = _Row(topple, slide, mode, passed, height, above, shear, along, across)
            above, above_mode = passed, mode
        return need, None

    def rows(self, lo: int, hi: int, factor: float) -> dict[int, _Row]:
        rows: dict[int, _Row] = {}
        self.walk(lo, hi, factor, rows)
        return rows

    def state(self, lo: int, hi: int, factor: float) -> _State:
        need, pattern = self.walk(lo, hi, factor)
        return _State(need > 0.0, need, pattern)

    def group_fs(self, lo: int, hi: int) -> float:
        """The first F at which the toe of the group fails; ``HIGHEST`` if none up to it (RF-14)."""

        if self.rock is not None:
            return self._stepped_fs(lo, hi)
        first = self.state(lo, hi, LOWEST)
        if first.fails:
            return LOWEST
        previous, before = LOWEST, first
        for factor in _GRID[1:]:
            now = self.state(lo, hi, float(factor))
            found = self._first(lo, hi, previous, before, float(factor), now)
            if found is not None:
                return found
            previous, before = float(factor), now
        return HIGHEST

    def _stepped_fs(self, lo: int, hi: int) -> float:
        """The factor of safety of the block flexure toppling (R01-01): F from 0.1 in steps of ``FLEXURE_STEP`` up to
        the first at which the toe fails, and the change between it and the step before by halves. As the program of
        reference, whose 22 verification cases this reproduces: when a block above changes between toppling and
        sliding, the height at which it pushes jumps, and the toe may fail on an interval narrower than a step that
        this does not see (its case 1a fails on 0.08 % of F at 1.963, and it gives 2.012); one wider is seen (case 4a
        with Barton-Bandis, on 1.1 % at 1.595)."""

        if self.walk(lo, hi, LOWEST)[0] > 0.0:
            return LOWEST
        steps = int(round((HIGHEST - LOWEST) / FLEXURE_STEP))
        a = LOWEST
        for k in range(1, steps + 1):
            b = LOWEST + k * FLEXURE_STEP
            if self.walk(lo, hi, b)[0] > 0.0:
                while b - a > _RESOLUTION * b:
                    m = 0.5 * (a + b)
                    if self.walk(lo, hi, m)[0] > 0.0:
                        b = m
                    else:
                        a = m
                return b
            a = b
        return HIGHEST

    def _first(self, lo, hi, a: float, at_a: _State, b: float, at_b: _State) -> float | None:
        """The first failure in (a, b], the toe holding at a; between jumps the need of the toe grows with F. A jump is
        where the mode of a block above the toe changes (stable, toppling, sliding): the height at which it pushes the
        block below changes with it (R01-41), with or without cohesion. Without cohesion, too, the toe may fail only on
        a window between two points of the grid, and the first F is in it (R02-03, RF-4: case 2 × 4 m of its batch of
        patterns, 1.0986 as the program of reference, where looking only at the points of the grid gave 1.254)."""

        if at_a.pattern == at_b.pattern:
            if not at_b.fails:
                return None
            if not self.cohesive:  # continuous: the root of the need
                return float(brentq(lambda f: self.walk(lo, hi, f)[0], a, b, xtol=_RESOLUTION * b, rtol=1e-15,
                                    maxiter=1000))
            while b - a > _RESOLUTION * b:
                m = 0.5 * (a + b)
                if self.state(lo, hi, m).fails:
                    b = m
                else:
                    a = m
            return b
        if b - a <= _EVENT * b:  # a jump located: the toe fails at it or holds
            return b if at_b.fails else None
        if not at_b.fails and b - a <= _WINDOW * b:
            return None
        m = 0.5 * (a + b)
        at_m = self.state(lo, hi, m)
        found = self._first(lo, hi, a, at_a, m, at_m)
        if found is not None or at_m.fails:
            return found
        return self._first(lo, hi, m, at_m, b, at_b)

    def upslope(self, lo: int, hi: int) -> float:
        """The force the top block of the group (lo, hi) needs from behind not to turn upslope, kN/m, walking the
        group from its toe up at F = 1 (spec 008, RF-17); positive: it topples upslope."""

        s, dx, sin, cos = self.section, self.section.spacing, self.sin, self.cos
        tension = self.base.tension * dx * 0.5 * 2.0 * dx / 3.0
        push = need = 0.0
        for i in range(lo, hi + 1):
            y, w = s.heights[i], self.weights[i]
            rear, level = (i + 1) * dx, s.base_level(i)
            moment = -0.5 * w * (y * sin + dx * cos) - tension
            for fx, fz, x, z in self.forces[i]:
                u, v = x * cos + z * sin, -x * sin + z * cos
                fu, fv = fx * cos + fz * sin, -fx * sin + fz * cos
                moment += (v - level) * fu - (u - rear) * fv
            if i > lo and push > 0.0:
                contact = self.lower[i]
                moment += contact * push - self.joint.shear(push, contact) * dx
            lever = self.top[i] if i < hi else y
            need = moment / lever if lever > 0.0 else math.inf
            push = need if need > 0.0 else 0.0
        return need

    def single_fs(self, i: int) -> tuple[float, float]:
        """The toppling and the sliding factors of a block that stands alone (RF-14), in closed form."""

        s, dx = self.section, self.section.spacing
        y, w = s.heights[i], self.weights[i]
        ext_along, ext_across, ext_moment = self.external[i]
        moment = 0.5 * w * (y * self.sin - dx * self.cos) + ext_moment
        capacity = self.base.tension * dx * 0.5 * 2.0 * dx / 3.0  # the moment of the tension at F = 1
        topple = (capacity / moment if moment > 0.0 else math.inf)
        driving = w * self.sin + ext_along
        slide = self.base.shear(w * self.cos + ext_across, dx) / driving if driving > 0.0 else math.inf
        return topple, slide


def _clamped(fs: float) -> tuple[float, str | None]:
    if fs <= LOWEST:
        return LOWEST, "lower"
    if fs >= HIGHEST:
        return HIGHEST, "upper"
    return fs, None


#: why a block fails at the lower limit of the factor of safety (review R01-28, RF-2): the water lifts it off its base,
#: other forces lift it, or it bears on its base and does not stand with its strengths multiplied by 1 / ``LOWEST``
LIFTED_BY_WATER, LIFTED, STRENGTH = "water", "lifted", "strength"


def _lower_limit(group_fs: dict, single: dict, out_blocks: list, water: list, design: list, blocks: "_Blocks") -> dict:
    """Review R01-28, RF-2: the first block from the toe that fails at F = ``LOWEST`` (the toe of a group or a block
    that stands alone), its mode there and why: ``"water"`` when the force across its base is not positive and the
    water alone overcomes its weight there (the push of the water across the base, the sum of its water forces,
    greater than W cos α of its design weight), with that ratio; ``"lifted"`` when that force is not positive for
    another cause (loads, bolts, the push of the block above); ``"strength"`` when it bears on its base. With the base
    open, max(0, c·A + N tan φ) (``_Strength.shear``) can be nil for any F: the factor of safety is the lower limit
    because no F holds it, not because it is near 0.1."""

    failing = [lo for (lo, _hi), value in group_fs.items() if value <= LOWEST]
    failing += [i for i, (topple, slide) in single.items() if min(topple, slide) <= LOWEST]
    i = min(failing)
    block = out_blocks[i]
    mode = block["mode"]
    if mode == STABLE:  # not expected: the toe of a group at the limit needs a force, a block alone fails
        mode = TOPPLING if (block["toppling_force"] or 0.0) >= (block["sliding_force"] or 0.0) else SLIDING
    sin, cos = blocks.sin, blocks.cos
    # the push of the water across the base, away from it (the component of ``_Blocks._external`` with its sign changed)
    uplift = sum(-w.fx * sin + w.fz * cos for w in water[i])
    pressing = design[i] * cos
    cause, ratio = STRENGTH, None
    if block["base_normal"] <= 0.0:
        if uplift > pressing > 0.0:
            cause, ratio = LIFTED_BY_WATER, uplift / pressing
        else:
            cause = LIFTED
    return {"block": i + 1, "mode": mode, "cause": cause, "uplift_ratio": ratio}


def _skipped(joint: int, said: Said) -> dict:
    return {"joint": joint, "reason": said.as_dict()}


def _orientation(slope: Slope, joints: Joints, number: int, prop_key: str, base_key: str,
                 section: TopplingSection, options: TopplingOptions, geometry) -> dict:
    """The result of one toppling joint (RF-16 to RF-18)."""

    limit = max_angle(options.barton_bandis_limit)  # R01-04, RF-1
    joint = _Strength(joints.property(prop_key), options.standard, limit)
    base = _Strength(joints.property(base_key), options.standard, limit)
    dx = section.spacing
    unit_weight = slope.material.unit_weight
    areas = [dx * y for y in section.heights]
    weights = [unit_weight * area for area in areas]
    design = [float(v) for v in design_weight(np.array(weights), options.standard).value]
    forces = options.active(number, section) if options.active is not None else None
    # the water of each block (spec 007, RF-15, RF-16), with the factor of the water pressure of the standard
    factor = float(design_water(np.array([[1.0, 0.0, 0.0]]), options.standard).value[0, 0])
    water = toppling_water(options.water, section, joints.property(prop_key), joints.property(base_key), factor)
    if any(water):
        forces = [list(forces[i] if forces else []) + [(w.fx, w.fz, w.x, w.z) for w in water[i]]
                  for i in range(len(areas))]
    # the loads of each block (spec 008, RF-6, RF-10, RF-13), with the partial factors of the standard
    loads = toppling_loads(options.loads, section, design, geometry.back_vector, geometry.facing_vector,
                           analysis_length(slope), options.standard, geometry)  # R01-25, R02-04
    if any(loads.forces):
        forces = [list(forces[i] if forces else []) + [(f.fx, f.fz, f.x, f.z) for f in loads.forces[i]]
                  for i in range(len(areas))]
    # the bolts of each block (spec 009, RF-13, RF-14), per metre of slope
    bolts = toppling_bolts(options.support, section, geometry, slope.origin,
                           analysis_length(slope), options.bolt_force_couple,
                           options.standard, options.bolt_tension_only)
    if any(bolts.forces):
        forces = [list(forces[i] if forces else []) + [(f.fx, f.fz, f.x, f.z) for f in bolts.forces[i]]
                  for i in range(len(areas))]
    ratio = options.loads.application.sliding if options.loads is not None else options.sliding_point
    flexure = options.model == BLOCK_FLEXURE
    rock = None
    if flexure:  # spec 018, RF-8, RF-10: the intact rock, with the factors of Mohr-Coulomb of the standard
        material = slope.material
        rock = mohr_coulomb(material.rock_cohesion, material.rock_friction_angle, material.rock_tensile_strength,
                            options.standard)
    application = options.loads.application if options.loads is not None else None
    ratios = ((application.shearing, application.flexural) if application is not None
              else (options.shearing_point, options.flexural_point))
    blocks = _Blocks(section, design, joint, base, ratio, forces, rock, ratios)

    groups, alone = section.groups()
    group_fs = {group: blocks.group_fs(*group) for group in groups}
    single = {i: blocks.single_fs(i) for i in alone}
    candidates = list(group_fs.values()) + [min(t, s) for t, s in single.values()]
    fs, limited = _clamped(min(candidates))

    # the limit state: every block at the factor of the joint (RF-17)
    types = section.types()
    modes, rows = [STABLE] * len(areas), {}
    for (lo, hi), value in group_fs.items():
        walked = blocks.rows(lo, hi, fs)
        rows.update(walked)
        for i, row in walked.items():
            modes[i] = row.mode
        toe = walked[lo]
        if limited is None and value <= fs * (1.0 + 1e-9):  # this toe is at limiting equilibrium
            pair = (FLEXURAL, SHEARING) if blocks.columns[lo] == FLEXURAL_COLUMN else (TOPPLING, SLIDING)
            modes[lo] = pair[0] if toe.toppling >= toe.sliding else pair[1]
    for i, (topple, slide) in single.items():
        if limited != "upper" and min(topple, slide) <= fs * (1.0 + 1e-9):
            modes[i] = TOPPLING if topple <= slide else SLIDING

    length = analysis_length(slope)
    out_blocks, thrust_line = [], []
    above = set()  # R01-04, RF-2: «joint» and «base» when their angle of Barton-Bandis passes 70° at the limit state
    sin, cos = blocks.sin, blocks.cos
    for i, (area, weight) in enumerate(zip(areas, weights)):
        ext_along, ext_across, _ = blocks.external[i]
        data = {"index": i + 1, "type": types[i], "height": section.heights[i], "area": area, "weight": weight,
                "mode": modes[i], "corners": [list(p) for p in section.corners(i)],
                # its water forces (spec 007, RF-25): the face, the force and its point in the section
                "water_forces": [{"face": w.face, "force": [w.fx, w.fz], "point": [w.x, w.z]} for w in water[i]],
                # the forces of the loads (spec 008, RF-19): the kind, the force and its point in the section
                "load_forces": [{"kind": f.kind, "force": [f.fx, f.fz], "point": [f.x, f.z]} for f in loads.forces[i]],
                # the forces of the bolts (spec 009, RF-19): the pattern or spot bolt, the force, its point and end,
                # the head of the bolt (R02-01, RF-3: a spot bolt's point is where it enters this block) and the row
                # of a pattern, from the crest (R02-03, RF-2)
                "bolt_forces": [{"source": f.source, "force": [f.fx, f.fz], "point": [f.x, f.z], "end": f.end,
                                 "head": list(f.head), "row": f.row} for f in bolts.forces[i]]}
        column = blocks.columns[i] if flexure else None
        data["column"] = column  # spec 018, RF-11: of type 1 (block) or 2 (flexural), with the block flexure
        if i in rows:
            row = rows[i]
            lower = section.lower_contact(i)
            # the shear of the joint below; with the block flexure, also without a push (R01-01, RF-4)
            pushed = row.passed > 0.0 or flexure
            below = joint.shear(row.passed, lower) / fs if pushed and types[i] != TOE else 0.0
            if row.passed > 0.0 and types[i] != TOE and joint.above_70(row.passed, lower):
                above.add("joint")
            if column == FLEXURAL_COLUMN:  # across the base, with the shears of its two joints (R01-01, RF-2)
                normal = row.across - below
                shear = ((rock.cohesion * dx + max(normal, 0.0) * rock.friction) / fs if row.mode == SHEARING
                         else row.along - row.passed)
                forces = {"toppling_force": None, "sliding_force": None, "flexural_force": row.toppling,
                          "shearing_force": row.sliding}
            else:
                normal = row.across - below
                shear = base.shear(normal, dx) / fs if row.mode == SLIDING else row.along - row.passed
                if row.mode == SLIDING and not flexure and types[i] != TOE and normal <= 0.0:
                    shear = 0.0  # R01-33, RF-6: the joint below lifts the base, which resists nothing
                if base.above_70(normal, dx):
                    above.add("base")
                forces = {"toppling_force": row.toppling, "sliding_force": row.sliding, "flexural_force": None,
                          "shearing_force": None}
            group = next(v for (lo, hi), v in group_fs.items() if lo <= i <= hi)
            data.update({"fs": _clamped(group)[0], **forces, "normal_force": row.passed, "thrust_height": row.thrust_height,
                         "thrust_ratio": row.thrust_height / section.heights[i], "joint_shear": below,
                         "base_normal": normal, "base_shear": shear, "base_tension": bool(normal < 0.0)})
            if row.from_above > 0.0:
                thrust_line.append(list(section.point(i, 1.0, row.thrust_height)))
        else:
            topple, slide = single[i]
            normal = design[i] * cos + ext_across
            if base.above_70(normal, dx):
                above.add("base")
            data.update({"fs": _clamped(min(topple, slide))[0], "toppling_force": 0.0, "sliding_force": 0.0,
                         "flexural_force": None, "shearing_force": None, "normal_force": 0.0, "thrust_height": 0.0, "thrust_ratio": 0.0, "joint_shear": 0.0,
                         "base_normal": normal, "base_shear": design[i] * sin + ext_along,
                         "base_tension": bool(normal < 0.0)})
        out_blocks.append(data)

    # review R01-28, RF-2: at the lower limit, which block fails, how and why
    lower_limit = _lower_limit(group_fs, single, out_blocks, water, design, blocks) if limited == "lower" else None

    volume = {mode: length * sum(a for a, m in zip(areas, modes) if m == mode)
              for mode in (STABLE, TOPPLING, SLIDING, FLEXURAL, SHEARING)}
    total = length * sum(areas)
    failing = volume[TOPPLING] + volume[SLIDING] + volume[FLEXURAL] + volume[SHEARING]
    critical_group = min(group_fs, key=group_fs.get) if group_fs else None
    favourable = property_arrays(joints, [prop_key, base_key])[3]
    favoured = ["cohesion"] if any(favourable) else []
    # the ponded water pushes the blocks into the slope (B11; spec 007, RF-26)
    if sum(w.ponded_fx * cos + w.ponded_fz * sin for block in water for w in block) > 1e-9:
        favoured.append("ponded_water")
    # the loads whose moment, over the blocks, resists their toppling (B11; spec 008, RF-20)
    for kind, key in (("pressure", "pressure"), ("point_load", "point_loads"), ("seismic", "seismic")):
        moments = [toppling_moment(section, i, f) for i, block in enumerate(loads.forces) for f in block if f.kind == kind]
        if moments and sum(moments) < -1e-9 * sum(abs(m) for m in moments):
            favoured.append(key)
    # upslope toppling of a group that reaches the last block (spec 008, RF-17), and the point loads left out (RF-14)
    last = len(areas) - 1
    upslope = any(blocks.upslope(lo, hi) > 1e-9 * max(design[hi], 1.0) for lo, hi in groups if hi == last)
    warnings = []
    if loads.ignored:
        warnings.append(say("loads.point_off_blocks", joint=number, rows=", ".join(str(r) for r in loads.ignored)))
    if bolts.above:  # R02-15, RF-5
        warnings.append(say("support.tension_only", joint=number))
    if bolts.coupled:  # R02-16, RF-4
        warnings.append(say("support.bolt_couple", joint=number))
    if bolts.short:  # R02-16, RF-5: the spot bolts that end before the rock and do nothing
        warnings.append(say("support.spot_bolt_short", joint=number, bolts=", ".join(str(b) for b in bolts.short)))
    if bolts.ignored:  # R02-01, RF-4: the spot bolts that enter no block
        warnings.append(say("support.spot_bolt_off_blocks", joint=number,
                            bolts=", ".join(str(b) for b in bolts.ignored)))
    if upslope:
        warnings.append(say("toppling.upslope", joint=number))
    given = float(slope.base.inclination)
    if flexure and abs(given - section.base_angle) > 1e-9:  # spec 018, RF-5: the straight base, not the slope's
        warnings.append(say("toppling.flexure_base", joint=number, base=f"{round(section.base_angle, 3):g}",
                            given=f"{round(given, 3):g}"))
    return {
        "joint": number, "model": options.model, "fs": fs, "limited": limited, "spacing": dx, "joint_dip": section.joint_dip,
        "angles": {"base": section.base_angle, "face": section.face_angle, "upper_face": section.upper_angle,
                   "overall_base": section.overall_base},
        "step": section.step, "slope_height": section.height, "unit_weight": unit_weight,
        "slope_length": length, "block_count": len(areas),
        "toe_block": critical_group[0] + 1 if critical_group else None, "crest_block": section.crest_block + 1,
        "bench_truncated": section.bench_truncated,
        "volumes": {"sliding": volume[SLIDING], "toppling": volume[TOPPLING], "stable": volume[STABLE],
                    # spec 018, RF-11: the columns that bend and that shear through the rock
                    "flexural": volume[FLEXURAL], "shearing": volume[SHEARING],
                    "failing": failing, "total": total},
        "weights": {"failing": unit_weight * failing, "total": unit_weight * total},
        "blocks": out_blocks, "thrust_line": thrust_line,
        "favourable": favoured,
        "upslope_toppling": upslope, "ignored_point_loads": loads.ignored,
        "ignored_spot_bolts": bolts.ignored,  # R02-01, RF-4
        "warnings": [w.as_dict() for w in warnings],
        "angle_above_70": [role for role in ("joint", "base") if role in above],  # R01-04, RF-2
        "lower_limit": lower_limit,  # review R01-28, RF-2, RF-3
    }


def toppling_results(slope: Slope, joints: Joints, options: TopplingOptions = TopplingOptions()) -> dict:
    """Every toppling joint of ``slope`` and ``joints`` (values in range) with ``options`` (RF-3 to RF-22)."""

    geometry = slope_geometry(slope)
    summary = {"generation": options.generation, "model": options.model,
               "slope_length": analysis_length(slope),  # R01-25, R02-04: the length used
               "over_design": bool(options.standard.over_design), "orientations": [], "skipped": [],
               "critical": None, "min_fs": None, "limited": None, "reason": None,
               "problems": [p.as_dict() for p in geometry.problems],
               "water": water_summary(options.water, toppling=True),  # review R01-30, RF-3
               "loads": loads_summary(options.loads), "support": support_summary(options.support),
               "bolt_force_couple": bool(options.bolt_force_couple),
               "bolt_tension_only": bool(options.bolt_tension_only), "optimization": None,
               "barton_bandis_limit": bool(options.barton_bandis_limit),  # R01-04, RF-2
               # the shotcrete is not applied to the toppling (spec 009, RF-12)
               "notes": [say("support.shotcrete_toppling").as_dict()]
               if options.support is not None and options.support.shotcrete.apply else []}
    if geometry.problems:
        summary["reason"] = geometry.problems[0].as_dict()
        return summary
    combos = restricted(combinations(slope, joints), joints=options.only)
    numbers = {n.number: n for n in combos.numbers}
    skipped = [_skipped(s.joints[0], s.reason) for s in combos.toppling_skipped]
    orientations = []
    for tried in combos.toppling:
        joint = numbers[tried.joint]
        section = toppling_section(slope, geometry, tried.joint, joint.dip, tried.spacing, options.generation,
                                   linear=options.model == BLOCK_FLEXURE)
        if isinstance(section, Said):
            skipped.append(_skipped(tried.joint, section))
            continue
        orientations.append(_orientation(slope, joints, tried.joint, joint.property, tried.base_property, section,
                                         options, geometry))
    orientations.sort(key=lambda o: o["joint"])
    for number, data in enumerate(orientations, start=1):
        data["id"] = number
    summary["orientations"] = orientations
    summary["skipped"] = sorted(skipped, key=lambda s: s["joint"])
    if orientations:
        lowest = min(o["fs"] for o in orientations)
        critical = next(o for o in orientations if o["fs"] <= lowest + _TIE * abs(lowest))
        summary["critical"], summary["min_fs"], summary["limited"] = critical["id"], critical["fs"], critical["limited"]
    elif summary["skipped"]:
        codes = Counter(s["reason"]["code"] for s in summary["skipped"])
        common = codes.most_common(1)[0][0]
        summary["reason"] = next(s["reason"] for s in summary["skipped"] if s["reason"]["code"] == common)
    return summary


def flexure_fingerprint_data(project) -> dict:
    """What the block flexure toppling adds to the fingerprint of the model (spec 018): its model and the data only it
    uses; the block toppling leaves them out, so that its fingerprint is the one of format 15."""

    material, application = project.section("slope").material, project.section("loads").application
    return {"model": project.section("settings").toppling_model,
            "rock": [float(material.rock_friction_angle), float(material.rock_cohesion),
                     float(material.rock_tensile_strength)],
            "application": [float(application.shearing), float(application.flexural)]}


def options_of(settings) -> TopplingOptions:
    """The options of the project settings (spec 001's section, with the fields of specs 004 and 006)."""

    return TopplingOptions(getattr(settings, "design_standard", NONE), getattr(settings, "block_generation", EQUAL_AREA),
                           bolt_force_couple=getattr(settings, "bolt_force_couple", False),
                           bolt_tension_only=getattr(settings, "bolt_tension_only", False),
                           model=getattr(settings, "toppling_model", BLOCK),
                           barton_bandis_limit=getattr(settings, "barton_bandis_limit", True))


def compute(project, cancelled, progress) -> dict:
    """The analysis «toppling» of the host of the calculation (spec 001)."""

    from ogr_suprablock.core.support.optimize import resolved_support

    support, optimization = resolved_support(project, cancelled, progress)  # spec 009, RF-15
    options = replace(options_of(project.section("settings")), water=project.section("water"),
                      loads=project.section("loads"), support=support)
    data = toppling_results(project.section("slope"), project.section("joints"), options)
    data["optimization"] = optimization
    return data


# registered in the host of the calculation (spec 001) when the sections are imported
from ogr_suprablock.core.project.compute import Analysis, register  # noqa: E402


ANALYSIS = Analysis("toppling", "Toppling", compute)
register(ANALYSIS)
