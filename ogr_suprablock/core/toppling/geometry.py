# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The toppling blocks of a joint in the section of the slope (spec 006, RF-4 to RF-10, RF-17, RF-18; plan,
«La sección en el marco de la base de los bloques», «Generación», «Tipos»).

**The section** (RF-4; decision 2 of the spec) is the vertical plane in the direction the slope faces, per
metre of slope: the face at θ and the upper face at θu in section (spec 002), the height H, the overall base
inclination β (spec 002) and the base of the blocks perpendicular to the joint, α = 90° − δ with δ the true
dip of the joint. It is worked in the frame of the base of the blocks: u along the base, into the slope, and
v along the joint, from the toe. There the surface is v = u · tan(θ − α) up to the crest (u_c, v_c) and
v_c + (u − u_c) · tan(θu − α) behind it, and the overall base v = u · tan(β − α) (Goodman and Bray 1976).
Block i (from 0 at the toe) spans u ∈ [i·Δx, (i+1)·Δx] and rises from its base at v = i·b, b = Δx · tan(β − α)
the step, to its top at i·b + yᵢ.

**Why a joint makes none** (RF-5), in this order: the face is not steeper than the overall base; the base
of the blocks is more inclined than the overall base (as inclined is a step of nil: spec 008, RF-18); the upper face is not less inclined than the
overall base (it never meets it); the upper face dips into the slope as much as the joint or more; an
overhanging face leans past the normal to the joint (θ ≥ 90° + α). The first four are the limits of the
theory of toppling of the program of reference; the fifth keeps the face a function of u.

**The heights** (RF-7, RF-8; decision 3): with equal area, the top of each block cuts the surface in the
middle of its width, behind the crest too, so that the blocks fill the section between the surface and the
stepped base; with Goodman and Bray (1976), y₁ = a₁ − b, a₁ − b more for every block up to the one whose
joints hold the crest and a₂ + b less behind it, a₁ = Δx · tan(θ − α) and a₂ = Δx · tan(α − θu). Blocks are
made while their height is positive.

**The bench width** (RF-9; decision 4, changed by R02-05 and R03-01): with a given width B, no block is made behind the
first whose rear joint meets the surface behind the crest and whose rear top corner is behind the crest and stands B or
more from it, in a straight line: the blocks that start on the face are always made, however steep it is. That corner is nearer the
crest than the point where its joint meets the surface, for the top of the block cuts the surface in its middle: the
joint can pass B and the block not reach it yet, and one more is made. The width is approximate, as the number of blocks
is whole. The rule is the one that gives the number of blocks of the program of reference in every slope with a bench
width compared (widths of 6 to 25 m, spacings of 2.4 to 5 m, upper faces of up to 10°).

**The block flexure toppling** (spec 018, RF-5): the base is straight and perpendicular to the joint, the overall
base is 90° − δ and the step nil; the conditions above are checked with it.

**Types** (RF-10): two neighbours touch when the lower one rises past the step (y > b); the chains of blocks
in contact are the groups, each with its toe (the lowest), and a block that touches none stands alone.

**The stepped outline** (R01-02): the tops of the blocks and the exposed parts of the joints between them, from the
toe. Point loads and bolts act on it, not on the plane of the face (``core.loads.toppling``, ``core.support.toppling``).

Section coordinates for drawing (RF-17, RF-18): x horizontal into the slope from the toe, z up from it.

Units: lengths and coordinates in m, angles in degrees.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ogr_suprablock.core.messages import Said, say
from ogr_suprablock.core.slope.geometry import SlopeGeometry
from ogr_suprablock.core.slope.model import Slope

#: the generations of the blocks (RF-1)
EQUAL_AREA, GOODMAN_BRAY = "equal_area", "goodman_bray"
GENERATIONS = (EQUAL_AREA, GOODMAN_BRAY)
#: the toppling models (spec 018, RF-1): the block toppling of Goodman and Bray (spec 006) and the block flexure toppling
#: of Amini, Majdi and Veshadi (2012)
BLOCK, BLOCK_FLEXURE = "block", "block_flexure"
TOPPLING_MODELS = (BLOCK, BLOCK_FLEXURE)
#: the types of a block (RF-10)
INDIVIDUAL, TOE, GROUP = "individual", "toe", "group"
#: no slope makes this many blocks: a bound that stops a degenerate generation
_MAX_BLOCKS = 100_000
#: under this (relative to the spacing) two blocks do not touch and a height is no height
_TOL = 1e-9

Point = tuple[float, float]


def _tan(degrees: float) -> float:
    return math.tan(math.radians(degrees))


def _angle(value: float) -> str:
    """An angle as a message writes it: to the thousandth, no trailing zeros."""

    return f"{round(value, 3):g}"


@dataclass(frozen=True)
class TopplingSection:
    """The blocks of one joint in the section. Angles in degrees: ``joint_dip`` δ, ``base_angle`` α = 90° − δ,
    ``face_angle`` θ and ``upper_angle`` θu in section, ``overall_base`` β. Lengths in m: ``height`` H,
    ``spacing`` Δx, ``step`` b and the ``heights`` of the blocks from the toe. ``crest_block``: the index of
    the block whose joints hold the crest; ``crest_u``: the crest along the base; ``bench_truncated``: the bench
    width stopped the blocks."""

    joint_dip: float
    base_angle: float
    face_angle: float
    upper_angle: float
    overall_base: float
    height: float
    spacing: float
    step: float
    heights: tuple[float, ...]
    crest_block: int
    crest_u: float
    bench_truncated: bool = False

    # ---------------------------------------------------- the frame of the base

    @property
    def crest_v(self) -> float:
        crest_x = self.height / _tan(self.face_angle)
        a = math.radians(self.base_angle)
        return -crest_x * math.sin(a) + self.height * math.cos(a)

    def surface(self, u: float) -> float:
        """v of the surface at u: the face up to the crest, the upper face behind it."""

        if u <= self.crest_u:
            return u * _tan(self.face_angle - self.base_angle)
        return self.crest_v + (u - self.crest_u) * _tan(self.upper_angle - self.base_angle)

    def to_section(self, u: float, v: float) -> Point:
        """(x, z) of the point (u, v): x horizontal into the slope from the toe, z up from it."""

        a = math.radians(self.base_angle)
        return (u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a))

    def surface_point(self, u: float) -> Point:
        return self.to_section(u, self.surface(u))

    # ---------------------------------------------------- the blocks

    def base_level(self, i: int) -> float:
        return i * self.step

    def top(self, i: int) -> float:
        return i * self.step + self.heights[i]

    def touches(self, i: int) -> bool:
        """Blocks i and i + 1 touch: block i rises past the base of block i + 1."""

        return i + 1 < len(self.heights) and self.heights[i] - self.step > _TOL * self.spacing

    def upper_contact(self, i: int) -> float:
        """The height on block i, from its base, of the top of its contact with block i + 1 (Mᵢ of Goodman and
        Bray); 0 without contact."""

        if not self.touches(i):
            return 0.0
        return min(self.top(i), self.top(i + 1)) - self.base_level(i)

    def lower_contact(self, i: int) -> float:
        """The height on block i, from its base, of the top of its contact with block i − 1 (Lᵢ of Goodman and
        Bray), which is also the length of that contact; 0 without contact."""

        if i == 0 or not self.touches(i - 1):
            return 0.0
        return min(self.top(i - 1), self.top(i)) - self.base_level(i)

    def groups(self) -> tuple[list[tuple[int, int]], list[int]]:
        """The groups as (toe, top) indices, from the toe, and the blocks that stand alone (RF-10)."""

        groups, individual, start = [], [], 0
        count = len(self.heights)
        for i in range(count):
            if i + 1 < count and self.touches(i):
                continue
            if i > start:
                groups.append((start, i))
            else:
                individual.append(i)
            start = i + 1
        return groups, individual

    def types(self) -> list[str]:
        out = [INDIVIDUAL] * len(self.heights)
        for lo, hi in self.groups()[0]:
            out[lo] = TOE
            for i in range(lo + 1, hi + 1):
                out[i] = GROUP
        return out

    def point(self, i: int, fraction: float, height: float) -> Point:
        """The section point of block i at ``fraction`` of its width from its front joint and ``height`` above
        its base."""

        return self.to_section((i + fraction) * self.spacing, self.base_level(i) + height)

    def corners(self, i: int) -> list[Point]:
        """Its four corners: front and rear of the base, rear and front of the top."""

        return [self.point(i, 0.0, 0.0), self.point(i, 1.0, 0.0), self.point(i, 1.0, self.heights[i]),
                self.point(i, 0.0, self.heights[i])]

    # ---------------------------------------------------- the stepped outline (R01-02)

    def outline(self) -> list[tuple[int | None, Point, Point]]:
        """The stepped outline of the blocks in the section, from the toe: the exposed part of each joint between two
        blocks (of the taller one: the front joint of a block that rises past the one before, the rear joint of one
        that stands above the one after) and the top of each block, as pieces (block, start, end) in section
        coordinates. Where the top of a block is below the base of the next, the step of the overall base shows
        between them: a piece of rock, block None."""

        dx = self.spacing
        pieces: list[tuple[int | None, Point, Point]] = []
        before = 0.0  # the level of the outline at the front joint of block k: the toe, then the top of block k − 1
        for k in range(len(self.heights)):
            u, top, base = k * dx, self.top(k), self.base_level(k)
            if top > before:
                if before < base:
                    pieces.append((None, self.to_section(u, before), self.to_section(u, base)))
                    before = base
                pieces.append((k, self.to_section(u, before), self.to_section(u, top)))
            elif top < before:
                pieces.append((k - 1, self.to_section(u, before), self.to_section(u, top)))
            pieces.append((k, self.to_section(u, top), self.to_section(u + dx, top)))
            before = top
        return pieces

    def outline_at_level(self, z: float) -> tuple[int | None, float, float] | None:
        """(block, x, z): the point of the outline at the level z that a horizontal line from outside the slope meets
        first (the least x); None when the outline does not reach that level."""

        found = None
        tol = _TOL * self.spacing
        for block, (x0, z0), (x1, z1) in self.outline():
            if abs(z1 - z0) <= tol or not min(z0, z1) - tol <= z <= max(z0, z1) + tol:
                continue  # a level piece (vertical joints): the joints at its ends hold its level
            x = x0 + (x1 - x0) * (z - z0) / (z1 - z0)
            if found is None or x < found[1] - tol:
                found = (block, x, z)
        return found

    def outline_below(self, x: float) -> tuple[int | None, float, float] | None:
        """(block, x, z): the point of the outline straight below x that a vertical line from above meets first (the
        highest); None when the outline does not reach that x."""

        found = None
        tol = _TOL * self.spacing
        for block, (x0, z0), (x1, z1) in self.outline():
            if abs(x1 - x0) <= tol or not min(x0, x1) - tol <= x <= max(x0, x1) + tol:
                continue  # an upright piece (vertical joints): the tops at its ends hold its x
            z = z0 + (z1 - z0) * (x - x0) / (x1 - x0)
            if found is None or z > found[2] + tol:
                found = (block, x, z)
        return found


def _heights(section_args: dict, generation: str, bench: float | None) -> tuple[list[float], int, bool]:
    s = TopplingSection(**section_args, heights=(), crest_block=0)
    dx, b = s.spacing, s.step
    a1 = dx * _tan(s.face_angle - s.base_angle)
    a2 = dx * _tan(s.base_angle - s.upper_angle)
    crest_x = s.height / _tan(s.face_angle)

    def reaches_the_bench(i: int, height: float) -> bool:
        """The rear top corner of block i is behind the crest, the bench width or more from it (R02-05, RF-1). Never a
        block whose rear joint meets the face or the crest: with a steep face its corner may be behind the crest in
        plan and far below it, and the slope above it would be left out (R03-01, RF-1)."""

        if (i + 1) * dx <= s.crest_u + _TOL * dx:
            return False
        x, z = s.point(i, 1.0, height)
        return x > crest_x and math.hypot(x - crest_x, z - s.height) >= bench - _TOL * dx

    heights: list[float] = []
    truncated = False
    n = 0
    while n < _MAX_BLOCKS:
        if generation == GOODMAN_BRAY:
            if n == 0:
                y = a1 - b
            elif n * dx <= s.crest_u:  # block n starts in front of the crest: it holds it or is below it
                y = heights[-1] + a1 - b
            else:
                y = heights[-1] - a2 - b
        else:
            y = s.surface((n + 0.5) * dx) - n * b
        if y <= _TOL * dx:
            break
        heights.append(y)
        n += 1
        if bench is not None and reaches_the_bench(n - 1, y):
            truncated = True
            break
    if truncated:  # the bench width stopped a generation that would go on
        y = (heights[-1] - a2 - b if generation == GOODMAN_BRAY else s.surface((n + 0.5) * dx) - n * b)
        truncated = y > _TOL * dx
    crest = min(max(int(math.floor(s.crest_u / dx)), 0), max(len(heights) - 1, 0))
    return heights, crest, truncated


def toppling_section(slope: Slope, geometry: SlopeGeometry, joint: int, dip: float, spacing: float,
                     generation: str, linear: bool = False) -> TopplingSection | Said:
    """The blocks of the toppling joint number ``joint`` (true dip ``dip``, its set's ``spacing``) on ``slope``
    (values in range, ``geometry`` its geometry without problems), or why it makes none (RF-4 to RF-9). ``linear``:
    the block flexure toppling, whose base is straight and perpendicular to the joint, 90° − dip, whatever the overall
    base of the slope (spec 018, RF-5; decision 4)."""

    alpha = 90.0 - dip
    face, upper = float(geometry.face_angle), float(geometry.upper_angle)
    base = alpha if linear else float(slope.base.inclination)
    if face <= base:
        return say("toppling.face_not_above_base", joint=joint, face=_angle(face), base=_angle(base))
    if alpha > base:  # equal: a step of nil, which the theory of the reference admits (spec 008, RF-18)
        return say("toppling.blocks_not_below_base", joint=joint, block_base=_angle(alpha), base=_angle(base))
    if upper >= base:
        return say("toppling.upper_not_below_base", joint=joint, upper=_angle(upper), base=_angle(base))
    if upper <= -dip:
        return say("toppling.upper_steeper_than_joint", joint=joint, upper=_angle(upper), dip=_angle(dip))
    if face >= 90.0 + alpha:
        return say("toppling.face_beyond_joint_normal", joint=joint, face=_angle(face), limit=_angle(90.0 + alpha))
    height = slope.face.height
    crest_x = height / _tan(face)
    a = math.radians(alpha)
    args = dict(joint_dip=dip, base_angle=alpha, face_angle=face, upper_angle=upper, overall_base=base,
                height=height, spacing=spacing, step=spacing * _tan(base - alpha),
                crest_u=crest_x * math.cos(a) + height * math.sin(a))
    heights, crest, truncated = _heights(args, generation, geometry.bench_limit)
    if not heights:
        return say("toppling.no_block", joint=joint)
    return TopplingSection(**args, heights=tuple(heights), crest_block=crest, bench_truncated=truncated)
