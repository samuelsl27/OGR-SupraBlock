# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The toppling analysis: the blocks of every toppling joint with their equilibrium and the factor of
safety, the critical joint, and what makes none and why (spec 006, RF-3, RF-11 to RF-22; plan, «Equilibrio
de un grupo a un F dado», «Búsqueda del FS», «Estado límite», «Fuerzas externas», «Resultado JSON»).

**Equilibrium** (Goodman and Bray 1976; Hoek and Bray 1981, ch. 10; Wyllie and Mah 2004, ch. 9), per metre
of slope, from the top block of a group down to its toe, at a strength reduction factor F (Alejano and
Alonso 2005). Block n, of weight W, height y and width Δx, on a base at α, gets from the block above a normal
force Pₙ at the height Mₙ of its upslope face and the shear Qₙ = S_j(Pₙ)/F of that joint, and needs from the
block below Pₙ₋₁ at the height Lₙ (the top of their contact):

- toppling, moments about its lower corner on the side of the face:
  Pₙ₋₁,t = [½W(y sin α − Δx cos α) + Pₙ Mₙ − Qₙ Δx − T · 2Δx/3 + ΣMₑ] / Lₙ, with T = ½ σt Δx / F the tension
  of the base in a triangle;
- sliding, forces along and across the base: Pₙ₋₁,s solves
  W sin α + Pₙ + ΣFₑ,∥ − Pₙ₋₁ − S_b(Rₙ)/F = 0 with Rₙ = W cos α + Qₙ + ΣFₑ,⊥ − S_j(Pₙ₋₁)/F.

S_j and S_b are the shear forces of the toppling joint and of the base for a normal force on their contact
(OGR-CoreBlock 005, ``shear_force``; with the design values of OGR-CoreBlock 009): the joints are fully
mobilized. The block is stable if neither force is positive (it passes 0 down), topples if the toppling one
is the larger and slides otherwise. A block that topples pushes the one below at the top of their contact,
one that slides at 0.75 of that height (the ratio of the point of application of the reference program;
spec 008 makes it a datum of the loads, RF-16). The toe has no block below: its forces are those of a support on its face
without shear (the toppling one over its height, for the report only).

**Factor of safety** (RF-14; decision 5): the toe of a group fails at F when it needs a positive force. The
factor of safety of the group is the **first** F, from 0.1, at which it fails: with joints without cohesion
or tension that is the root of a continuous function; with them, the cohesion of a contact appears when its
force leaves 0 and the need of the toe jumps, and the search looks just before every jump. A block that stands
alone fails at the smaller of its toppling and sliding factors, in closed form. The factor of the joint is
the least of all, from 0.1 to 25, and says when it stopped at a limit.

**Upslope toppling** (spec 008, RF-17; its decision 1): with external forces the blocks may turn the other way. As
the theory of toppling of the program of reference checks it, a warning, not a factor: a group that reaches the last
block is walked from its toe up, each block turning about the upper corner of its base under its weight, its external
forces, the push R of the block below at the top of their contact L and the shear S_j(R) of that joint (the front
face rises against the block below: the shear holds it back), with the design strength not reduced (F = 1):
P = [L·R − S_j(R)·Δx − ½W(y sin α + Δx cos α) − T·2Δx/3 + Mₑ] / M, M the top of its contact with the block above
(its height for the last one), and max(P, 0) passes up; the last block needing P > 0 from behind topples upslope.
Goodman and Bray (1976) mirrored about the joints.

Units: lengths in m, areas in m² (of the section), volumes in m³, forces in kN per metre of slope, the totals
of weight in kN, stresses in kPa, angles in degrees, the unit weight in kN/m³; with an automatic slope length,
volumes and weights are per metre (as the planar failure, spec 005, decision 3).
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, replace
from typing import Callable

import numpy as np
from ogr_coreblock.design import NONE, DesignStandard, design_joint, design_water, design_weight
from ogr_coreblock.strength import PARAMETER_SLOTS, StrengthModel, instantaneous, shear_force
from scipy.optimize import brentq

from ogr_suprablock.core.joints.combinations import combinations, restricted
from ogr_suprablock.core.joints.model import MODEL_KEYS, Joints
from ogr_suprablock.core.loads.model import Loads
from ogr_suprablock.core.loads.toppling import toppling_loads, toppling_moment
from ogr_suprablock.core.messages import Said, say
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.slope.model import Slope
from ogr_suprablock.core.support.model import Support
from ogr_suprablock.core.support.toppling import toppling_bolts
from ogr_suprablock.core.toppling.geometry import EQUAL_AREA, TOE, TopplingSection, toppling_section
from ogr_suprablock.core.water.model import Water
from ogr_suprablock.core.water.toppling import toppling_water
from ogr_suprablock.core.wedge.analysis import loads_summary, property_arrays, support_summary, water_summary

#: the limits of the factor of safety (the theory of toppling of the program of reference; decision 5)
LOWEST, HIGHEST = 0.1, 25.0
#: the ratio of the height at which a sliding block pushes the one below (RF-12)
SLIDING_POINT = 0.75
#: the modes of a block
STABLE, TOPPLING, SLIDING = "stable", "toppling", "sliding"
#: two factors of safety this close (relative) are equal: the joint of lower number is the critical one
_TIE = 1e-9
#: the bracket of the force a block needs to slide, kN/m (the root of the sliding equilibrium, RF-11)
_BRACKET = 1e9
#: the grid of the search of the factor of safety: 41 points from 0.1 to 25 (steps of 15 %)
_GRID = np.geomspace(LOWEST, HIGHEST, 41)
#: the relative width at which the search of the first failure stops, and at which a jump is located
_RESOLUTION = 1e-13
_EVENT = 1e-9

#: an external force on a block: (fx, fz) kN/m at the point (x, z) of the section (x into the slope from the
#: toe, z up)
Force = tuple[float, float, float, float]


@dataclass(frozen=True)
class TopplingOptions:
    """What the project settings give the analysis: the design standard of spec 004 (its RF-17) and the
    generation of the blocks (RF-1); the ratio of the point of application of a sliding block (RF-12; spec 008
    makes it editable); and the external forces of each block, kN per metre, from the joint and its section:
    where specs 007 (water), 008 (loads, seismic) and 009 (bolts) add theirs (RF-15); none by default."""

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
    #: the joints to compute, None for all: a sensitivity analysis follows one joint (spec 011)
    only: tuple[int, ...] | None = None


class _Strength:
    """The design strength of a joint property (OGR-CoreBlock 005 and 009): the shear force S(N, A) kN on a
    contact of length A m (per metre) under a normal force N kN, and the tensile strength kPa. With
    Mohr-Coulomb its line, c + σn (tan φ + tan i), is read once from the core and evaluated here; the other
    models ask the core each time."""

    def __init__(self, prop, standard: DesignStandard) -> None:
        values = list(prop.values()) + [0.0] * (PARAMETER_SLOTS - len(prop.values()))
        model = MODEL_KEYS[prop.model]
        designed = design_joint(np.array([int(model)]), np.array([values], dtype=float),
                                np.array([prop.waviness], dtype=float), standard)
        self.model = np.array([int(model)])
        self.params = designed.params.reshape(1, PARAMETER_SLOTS)
        self.waviness = designed.waviness.reshape(1)
        self.factor = float(designed.strength_factor[0])
        unit = shear_force(self.model, self.params, self.waviness, np.array([0.0]), np.array([1.0]),
                           np.array([True]))
        self.tension = float(unit.tensile[0]) / self.factor
        self.linear = model is StrengthModel.MOHR_COULOMB
        if self.linear:
            line = instantaneous(self.model, self.params, self.waviness, np.array([1.0]))
            self.cohesion = float(line.cohesion[0]) / self.factor
            self.friction = float(line.slope[0]) / self.factor
        else:
            at_zero = shear_force(self.model, self.params, self.waviness, np.array([0.0]), np.array([1.0]),
                                  np.array([True]))
            self.cohesion = float(at_zero.shear[0]) / self.factor
            self.friction = math.nan

    def shear(self, normal: float, length: float) -> float:
        """S(N, A), kN; 0 without contact. Mohr-Coulomb keeps its line under tension down to 0, c·A + N tan φ
        ≥ 0: the «shear function» of the theory of toppling of the program of reference with its constraint
        S ≥ 0 (its problem 9 needs it, decision 5); the other models give no strength under tension
        (OGR-CoreBlock 005)."""

        if length <= 0.0:
            return 0.0
        if self.linear:
            return max(0.0, self.cohesion * length + normal * self.friction)
        if normal < 0.0:
            return 0.0
        found = shear_force(self.model, self.params, self.waviness, np.array([normal]), np.array([length]),
                            np.array([True]))
        return float(found.shear[0]) / self.factor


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


@dataclass(frozen=True)
class _State:
    fails: bool
    need: float
    pattern: tuple | None


class _Blocks:
    """The equilibrium of the blocks of one joint (RF-11 to RF-15)."""

    def __init__(self, section: TopplingSection, weights: list[float], joint: _Strength, base: _Strength,
                 ratio: float, forces: list[list[Force]] | None) -> None:
        self.section, self.weights, self.joint, self.base, self.ratio = section, weights, joint, base, ratio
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

    def _sliding(self, along: float, across: float, contact: float, factor: float) -> float:
        """The force P the block needs from the one below not to slide: the root of the sliding equilibrium
        r(P) = along − P − S_b(across − S_j(P)/F)/F."""

        joint, base, dx = self.joint, self.base, self.section.spacing
        if joint.linear and base.linear:
            # Mohr-Coulomb: r is a line by parts, broken where the shear of the joint starts (P₁ = −c_j A / tan φ_j)
            # and where that of the base stops (P₂): the first root from the left, in closed form (the one a
            # bracketing search finds)
            alone = along - max(0.0, base.cohesion * dx + base.friction * across) / factor
            if joint.friction <= 0.0 or base.friction <= 0.0:
                if joint.friction <= 0.0 and base.friction > 0.0:  # the joint gives a constant shear
                    shear = max(0.0, joint.cohesion * contact) / factor
                    return along - max(0.0, base.cohesion * dx + base.friction * (across - shear)) / factor
                return alone
            start = -joint.cohesion * contact / joint.friction
            if alone <= start:
                return alone
            lift = ((across + base.cohesion * dx / base.friction) * factor - joint.cohesion * contact) / joint.friction
            if lift <= start:
                return along
            at_start, at_lift = alone - start, along - lift
            if at_lift <= 0.0:
                return start + at_start * (lift - start) / (at_start - at_lift)
            return along

        def rest(p: float) -> float:
            normal = across - joint.shear(p, contact) / factor
            return along - p - base.shear(normal, dx) / factor

        return brentq(rest, -_BRACKET, _BRACKET, xtol=1e-12, rtol=1e-14, maxiter=1000)

    def walk(self, lo: int, hi: int, factor: float, rows: dict | None = None) -> tuple[float, tuple | None]:
        """The group (lo, hi) at F = ``factor``, from the top down: the need of its toe and which contacts carry a
        force; with ``rows``, each block's row there."""

        joint, base, dx, ratio = self.joint, self.base, self.section.spacing, self.ratio
        step = self.section.step
        linear, cohesion, friction = joint.linear, joint.cohesion, joint.friction
        heights = self.section.heights
        above, slid = 0.0, False
        resisting = base.tension * dx * 0.5 / factor * 2.0 * dx / 3.0
        pattern = [] if self.cohesive else None
        need = 0.0
        for i in range(hi, lo - 1, -1):
            top = self.top[i] if i < hi else 0.0
            height = ratio * top if slid else top
            if above > 0.0:
                length = top - step
                shear = (max(0.0, cohesion * length + above * friction) if linear
                         else joint.shear(above, length)) / factor
            else:
                shear = 0.0
            moment = self.drive[i] + above * height - shear * dx - resisting
            along = self.along[i] + above
            across = self.across[i] + shear
            if i > lo:
                topple = moment / self.lower[i]
                slide = self._sliding(along, across, self.lower[i], factor)
            else:  # the toe: a support on its face, without shear
                topple = moment / heights[i]
                slide = along - base.shear(across, dx) / factor
            need = topple if topple >= slide else slide
            mode = STABLE if need <= 0.0 else (TOPPLING if topple >= slide else SLIDING)
            passed = need if need > 0.0 else 0.0
            if rows is not None:
                rows[i] = _Row(topple, slide, mode, passed, height, above, shear, along, across)
            if pattern is not None and i > lo:
                pattern.append(passed > 0.0)
            above, slid = passed, mode == SLIDING
        return need, (tuple(pattern) if pattern is not None else None)

    def rows(self, lo: int, hi: int, factor: float) -> dict[int, _Row]:
        rows: dict[int, _Row] = {}
        self.walk(lo, hi, factor, rows)
        return rows

    def state(self, lo: int, hi: int, factor: float) -> _State:
        need, pattern = self.walk(lo, hi, factor)
        return _State(need > 0.0, need, pattern)

    def group_fs(self, lo: int, hi: int) -> float:
        """The first F at which the toe of the group fails; ``HIGHEST`` if none up to it (RF-14)."""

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

    def _first(self, lo, hi, a: float, at_a: _State, b: float, at_b: _State) -> float | None:
        """The first failure in (a, b], the toe holding at a; between jumps the need of the toe grows with F."""

        if at_a.pattern == at_b.pattern:
            if not at_b.fails:
                return None
            if at_a.pattern is None:  # continuous: the root of the need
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


def _skipped(joint: int, said: Said) -> dict:
    return {"joint": joint, "reason": said.as_dict()}


def _orientation(slope: Slope, joints: Joints, number: int, prop_key: str, base_key: str,
                 section: TopplingSection, options: TopplingOptions, geometry) -> dict:
    """The result of one toppling joint (RF-16 to RF-18)."""

    joint = _Strength(joints.property(prop_key), options.standard)
    base = _Strength(joints.property(base_key), options.standard)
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
                           1.0 if slope.face.use_default_length else slope.face.length, options.standard)
    if any(loads.forces):
        forces = [list(forces[i] if forces else []) + [(f.fx, f.fz, f.x, f.z) for f in loads.forces[i]]
                  for i in range(len(areas))]
    # the bolts of each block (spec 009, RF-13, RF-14), per metre of slope
    bolts = toppling_bolts(options.support, section, geometry, slope.origin,
                           None if slope.face.use_default_length else slope.face.length, options.bolt_force_couple,
                           options.standard)
    if any(bolts.forces):
        forces = [list(forces[i] if forces else []) + [(f.fx, f.fz, f.x, f.z) for f in bolts.forces[i]]
                  for i in range(len(areas))]
    ratio = options.loads.application.sliding if options.loads is not None else options.sliding_point
    blocks = _Blocks(section, design, joint, base, ratio, forces)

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
            modes[lo] = TOPPLING if toe.toppling >= toe.sliding else SLIDING
    for i, (topple, slide) in single.items():
        if limited != "upper" and min(topple, slide) <= fs * (1.0 + 1e-9):
            modes[i] = TOPPLING if topple <= slide else SLIDING

    length = 1.0 if slope.face.use_default_length else slope.face.length
    out_blocks, thrust_line = [], []
    sin, cos = blocks.sin, blocks.cos
    for i, (area, weight) in enumerate(zip(areas, weights)):
        ext_along, ext_across, _ = blocks.external[i]
        data = {"index": i + 1, "type": types[i], "height": section.heights[i], "area": area, "weight": weight,
                "mode": modes[i], "corners": [list(p) for p in section.corners(i)],
                # its water forces (spec 007, RF-25): the face, the force and its point in the section
                "water_forces": [{"face": w.face, "force": [w.fx, w.fz], "point": [w.x, w.z]} for w in water[i]],
                # the forces of the loads (spec 008, RF-19): the kind, the force and its point in the section
                "load_forces": [{"kind": f.kind, "force": [f.fx, f.fz], "point": [f.x, f.z]} for f in loads.forces[i]],
                # the forces of the bolts (spec 009, RF-19): the pattern or spot bolt, the force, its point and end
                "bolt_forces": [{"source": f.source, "force": [f.fx, f.fz], "point": [f.x, f.z], "end": f.end}
                                for f in bolts.forces[i]]}
        if i in rows:
            row = rows[i]
            lower = section.lower_contact(i)
            below = joint.shear(row.passed, lower) / fs if row.passed > 0.0 and types[i] != TOE else 0.0
            normal = row.across - below
            shear = base.shear(normal, dx) / fs if row.mode == SLIDING else row.along - row.passed
            group = next(v for (lo, hi), v in group_fs.items() if lo <= i <= hi)
            data.update({"fs": _clamped(group)[0], "toppling_force": row.toppling, "sliding_force": row.sliding,
                         "normal_force": row.passed, "thrust_height": row.thrust_height,
                         "thrust_ratio": row.thrust_height / section.heights[i], "joint_shear": below,
                         "base_normal": normal, "base_shear": shear, "base_tension": bool(normal < 0.0)})
            if row.from_above > 0.0:
                thrust_line.append(list(section.point(i, 1.0, row.thrust_height)))
        else:
            topple, slide = single[i]
            normal = design[i] * cos + ext_across
            data.update({"fs": _clamped(min(topple, slide))[0], "toppling_force": 0.0, "sliding_force": 0.0,
                         "normal_force": 0.0, "thrust_height": 0.0, "thrust_ratio": 0.0, "joint_shear": 0.0,
                         "base_normal": normal, "base_shear": design[i] * sin + ext_along,
                         "base_tension": bool(normal < 0.0)})
        out_blocks.append(data)

    volume = {mode: length * sum(a for a, m in zip(areas, modes) if m == mode) for mode in (STABLE, TOPPLING, SLIDING)}
    total = length * sum(areas)
    failing = volume[TOPPLING] + volume[SLIDING]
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
    if upslope:
        warnings.append(say("toppling.upslope", joint=number))
    return {
        "joint": number, "fs": fs, "limited": limited, "spacing": dx, "joint_dip": section.joint_dip,
        "angles": {"base": section.base_angle, "face": section.face_angle, "upper_face": section.upper_angle,
                   "overall_base": section.overall_base},
        "step": section.step, "slope_height": section.height, "unit_weight": unit_weight,
        "slope_length": length, "block_count": len(areas),
        "toe_block": critical_group[0] + 1 if critical_group else None, "crest_block": section.crest_block + 1,
        "bench_truncated": section.bench_truncated,
        "volumes": {"sliding": volume[SLIDING], "toppling": volume[TOPPLING], "stable": volume[STABLE],
                    "failing": failing, "total": total},
        "weights": {"failing": unit_weight * failing, "total": unit_weight * total},
        "blocks": out_blocks, "thrust_line": thrust_line,
        "favourable": favoured,
        "upslope_toppling": upslope, "ignored_point_loads": loads.ignored,
        "warnings": [w.as_dict() for w in warnings],
    }


def toppling_results(slope: Slope, joints: Joints, options: TopplingOptions = TopplingOptions()) -> dict:
    """Every toppling joint of ``slope`` and ``joints`` (values in range) with ``options`` (RF-3 to RF-22)."""

    geometry = slope_geometry(slope)
    summary = {"generation": options.generation, "per_metre": bool(slope.face.use_default_length),
               "over_design": bool(options.standard.over_design), "orientations": [], "skipped": [],
               "critical": None, "min_fs": None, "limited": None, "reason": None,
               "problems": [p.as_dict() for p in geometry.problems], "water": water_summary(options.water),
               "loads": loads_summary(options.loads), "support": support_summary(options.support),
               "bolt_force_couple": bool(options.bolt_force_couple), "optimization": None,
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
        section = toppling_section(slope, geometry, tried.joint, joint.dip, tried.spacing, options.generation)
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


def options_of(settings) -> TopplingOptions:
    """The options of the project settings (spec 001's section, with the fields of specs 004 and 006)."""

    return TopplingOptions(getattr(settings, "design_standard", NONE), getattr(settings, "block_generation", EQUAL_AREA),
                           bolt_force_couple=getattr(settings, "bolt_force_couple", False))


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
