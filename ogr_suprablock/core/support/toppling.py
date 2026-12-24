# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The bolts on the toppling blocks of a joint, in the section of the slope (spec 009, RF-13, RF-14, RF-21; plan,
«Bulones en el vuelco»).

The theory of the program of reference for toppling (§6.2, «Bolts»): «a force equivalent to the tensile capacity is
applied at the two bolt ends. The bolt should pass through the base of a block and be anchored into the bedrock», and
«bolt unit capacity = input capacity / spacing»; the help of the program for slopes: «For the Toppling Analysis,
bolts are modeled as an equivalent End-Anchored bolt and ONLY the tensile capacity of the bolt is taken into
consideration». A bolt anchored in the bedrock is a force at its head, on the block it is installed on (its other end
is in the rock, on no block); one that ends inside another block acts only with «Internal bolts act as a force couple»
(RF-14): its force at the head and the opposite one at its end. A bolt that ends inside its own block does nothing.

In 3D each row j of a pattern is a row of bolts: per metre of slope, n_j · T / L, n_j the heads of the row along the
length L of the slope (decision 5 of the spec; with the automatic length the section is per metre: T / Sh); a spot
bolt, T / L (T per metre). T is the tensile capacity of the force diagram of its property (OGR-CoreBlock 008,
``force_diagram``, with the design properties of the standard, ``design_bolts`` of OGR-CoreBlock 009) where it
crosses the base of the blocks, or, for a couple, where it leaves the block of its head; the direction, the projection
on the section of that of the bolt (x into the slope, z up; along the crest it does no work).

**Where it acts** (R01-02). The head is on the surface of the slope: on the face, on the line of the face at its level
H − h (h its height below the crest); on the upper face, d behind the crest horizontally. Its length, the bedrock and
the end of a couple are measured from it. That is where the program of reference puts a bolt: its batch results of the
toppling tutorial on slope design with one and two bolts, horizontal and inclined, come out to 1e-7 with it (1.0 to
5.9 % apart with the head moved onto the top of the block, which this program did before).

**Which block takes it** (R02-01, R02-03). A bolt, spot or of a row of a pattern, acts on the first block it enters
from its head within its length (the block of the head when the head is inside one). The batch results of the program
of reference come out with it: the spot bolt of its tutorial 4 on slopes (its step 6, 0.740) moved down the face in 16
places, to 2e-4 (what is left is one translation of 2.4 mm of the line of the bolt in those models, the same in the 16:
with it they agree to 1e-7), and up to 19.6 % apart with the block under the head (more factor of safety); a pattern
of 3 × 2.5 m on a joint of its tutorial 9 on support optimisation (1.06933, exact; 1.099 with the block under the
head) and its tables of blocks of steps 3 and 5 of that tutorial, row by row. Its pattern of 2 × 2 m of tutorial 4
gives 1.570 with it, where the program of reference publishes 2.093, the next failure of the toe: there the toe
fails only from F = 1.570 to 1.592, a window it seems to step over (R02-03). The force is given where the bolt enters
that block, on the line of the bolt, so the section draws it on its block: the moments, and with them the factor of
safety, are the same anywhere on that line. A spot bolt that enters no block within its length is left out, and the
result says so; a row that enters none is left out (it is below the toe or behind the last block).

**How many bolts a row has** (R02-03, RF-1). A row of a pattern is the heads i·Sh + dh with |i·Sh + dh| ≤ L / 2, each
counted once. The program of reference counts twice a column that falls exactly on an end of the slope (L / 2 a
whole number of horizontal spacings: with L = 25 m, Sh 2.5, 6.25 or 12.5 m; 13, 7 and 5 bolts a row where this program
counts 11, 5 and 3); its tutorial 9, step 3, publishes 1.333 with it, where this program gives 1.290. A bolt is a bolt:
this program does not copy it (decision of the owner of 2026-12-20).

**What each type of bolt gives** (R02-15). The capacity of its diagram where it goes into the rock under the blocks: the
least of its tension, its pullout and its plate with the bond before that point (or its anchor), as in the other two
failures. In the batch results of the program of reference (42 models of grouted, cable, split set and mechanically
anchored bolts) its toppling takes the tensile capacity T whatever the plate, the bond or the anchor hold: both agree
to 4e-8 where T governs, and where another limit does the program of reference gives more, on the unsafe side (F = 5000
kN where the pullout is 501). ``tension_only`` (decision of the owner of 2026-12-23; off by default) takes T as it
does, to compare; a simple bolt is its force either way, and a user-defined one, which has no T, keeps its table.

**A bolt that ends inside the blocks** (R02-16). It does nothing or, with the box, it is a couple, as the help of the
program of reference says; what that program does is take it as anchored in the rock, with the box and without it
(decision of the owner of 2026-12-20: follow the help). A bolt of 300 kN/m from block 6 to block 8 of a slope of 30 m:
0.671 without the box (the factor without bolts), 0.821 with it, 0.683 in the program of reference and here with the
bolt long enough to reach the rock. The couple adds no force to the whole, it ties its two blocks; the factor may jump
with its force (0.676 with 230 kN/m, 0.820 with 250), where the block of the end and the one between go from toppling to
sliding and push lower (R01-41), and pass that of the same bolt anchored in the rock. The
result says which joints have a couple and which spot bolts end before the rock and do nothing (decision of the owner of
2026-12-23); the rows of a pattern that do nothing are not said.

Units: lengths and coordinates in m, forces in kN per metre of slope.
"""

from __future__ import annotations

import math
from typing import NamedTuple, Sequence

import numpy as np
from ogr_coreblock.design import DesignStandard
from ogr_coreblock.support import BoltType, force_diagram
from ogr_coreblock.support.properties import TENSILE

from ogr_suprablock.core.slope.geometry import SlopeGeometry
from ogr_suprablock.core.support.blocks import _design_properties, design_bolt
from ogr_suprablock.core.support.layout import frame, sources
from ogr_suprablock.core.support.model import SLOPE_FACE, Support

#: a length under this (relative to the spacing of the blocks) is none
_TINY = 1e-9


class BoltForce(NamedTuple):
    """The force of a bolt on one block, kN/m: its pattern or spot bolt, its components in the section, its point,
    whether it is at the head or, for a couple, at the end, the head of the bolt in the section (where it is drawn
    from; the point of a spot bolt is where it enters its block, R02-01) and, for a pattern, its row from the crest (1
    the first on the face; R02-03, RF-2), 0 for a spot bolt."""

    source: str
    fx: float
    fz: float
    x: float
    z: float
    end: str
    head: tuple[float, float]
    row: int = 0


class TopplingBolts(NamedTuple):
    """The forces of the bolts on each block of a joint, the numbers of the spot bolts that enter no block (R02-01,
    RF-4) and whether a bolt acts with more than its diagram gives, with ``tension_only`` (R02-15, RF-5), whether a
    bolt acts as a couple (R02-16, RF-4) and the numbers of the spot bolts that enter a block, end before the rock and
    do nothing (R02-16, RF-5)."""

    forces: list[list[BoltForce]]
    ignored: list[int]
    above: bool = False
    coupled: bool = False
    short: Sequence[int] = ()


def _head(section, face: str, distance: float) -> tuple[float, float] | None:
    """The head of a bolt in the section: on the slope face ``distance`` below the crest (its level H − h, the face
    line at it), on the upper face ``distance`` behind it horizontally; None below the toe."""

    if face == SLOPE_FACE:
        z = section.height - distance
        if z < -_TINY * section.spacing:
            return None
        return max(z, 0.0) / math.tan(math.radians(section.face_angle)), max(z, 0.0)
    crest_x = section.height / math.tan(math.radians(section.face_angle))
    return crest_x + distance, section.height + distance * math.tan(math.radians(section.upper_angle))


def _entry(section, head, direction, length: float, n: int) -> tuple[int, float] | None:
    """The first block a spot bolt enters from its ``head`` along its ``direction`` in the section within its
    ``length``, and the parameter t ≥ 0 at which it enters (0 when the head is inside it), or None (R02-01, RF-1, RF-4).
    Block k is the rectangle k·Δx ≤ u ≤ (k + 1)·Δx, k·b ≤ v ≤ k·b + yₖ in the frame of the base (Goodman and Bray
    1976); the bolt enters the one it goes into with a length that is not nil, so a head on the joint between two
    blocks goes to the one it penetrates."""

    a = math.radians(section.base_angle)
    u0, v0 = head[0] * math.cos(a) + head[1] * math.sin(a), -head[0] * math.sin(a) + head[1] * math.cos(a)
    du = direction[0] * math.cos(a) + direction[1] * math.sin(a)
    dv = -direction[0] * math.sin(a) + direction[1] * math.cos(a)
    dx = section.spacing
    found = None
    for k in range(n):
        lo, hi = 0.0, length
        for start, rate, low, high in ((u0, du, k * dx, (k + 1) * dx),
                                       (v0, dv, section.base_level(k), section.top(k))):
            if abs(rate) <= 1e-15:
                if not low <= start <= high:
                    lo, hi = 1.0, 0.0
                continue
            first, second = sorted(((low - start) / rate, (high - start) / rate))
            lo, hi = max(lo, first), min(hi, second)
        if hi - lo > _TINY * dx and (found is None or lo < found[1]):
            found = (k, lo)
    return found


def _bedrock_at(section, t_values, head, direction, n: int):
    """The first parameter t (along the bolt from its head) at which the bolt enters the rock under the base of the
    blocks: the base of block k is v = k · step over k·Δx ≤ u < (k + 1)·Δx; in front of the toe, v = 0; behind the last
    block the rock mass. ``t_values`` are the candidates; None if none."""

    a = math.radians(section.base_angle)
    dx, step = section.spacing, section.step

    def uv(t):
        x, z = head[0] + t * direction[0], head[1] + t * direction[1]
        return x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)

    def base(u):
        if u < 0.0:
            return 0.0
        return math.floor(u / dx) * step

    for t in sorted(t for t in t_values if t > _TINY * dx):
        u, v = uv(t)
        before_u, before_v = uv(t - 1e-7 * dx)
        after_u, after_v = uv(t + 1e-7 * dx)
        inside_after = after_u >= n * dx or after_v < base(after_u) - _TINY * dx
        inside_before = before_u >= n * dx or before_v < base(before_u) - _TINY * dx
        if inside_after and not inside_before:
            return t
    return None


def _crossings(section, head, direction, n: int) -> list[float]:
    """Every t at which the bolt meets a line of the base: v = k · step, u = k · Δx (k = 0 … n), the toe level."""

    a = math.radians(section.base_angle)
    du = direction[0] * math.cos(a) + direction[1] * math.sin(a)
    dv = -direction[0] * math.sin(a) + direction[1] * math.cos(a)
    u0 = head[0] * math.cos(a) + head[1] * math.sin(a)
    v0 = -head[0] * math.sin(a) + head[1] * math.cos(a)
    out = []
    for k in range(n + 1):
        if abs(dv) > 1e-15:
            out.append((k * section.step - v0) / dv)
        if abs(du) > 1e-15:
            out.append((k * section.spacing - u0) / du)
    return out


def toppling_bolts(support: Support | None, section, geometry: SlopeGeometry, origin, length: float | None,
                   couple: bool, standard: DesignStandard, tension_only: bool = False) -> TopplingBolts:
    """The forces of the bolts of ``support`` on the blocks of ``section`` (spec 006's ``TopplingSection``) of a slope
    with ``geometry`` and ``origin`` (spec 002), its ``length`` (m; None for the automatic length, per metre), whether
    the bolts inside the blocks act as a couple (RF-14), the design ``standard`` and whether each bolt gives its tensile
    capacity alone (R02-15, RF-4)."""

    count = len(section.heights)
    forces: list[list[BoltForce]] = [[] for _ in range(count)]
    ignored: list[int] = []
    short: list[int] = []
    above = coupled = False
    found = sources(support, geometry)
    if not found or count == 0:
        return TopplingBolts(forces, [])
    props = _design_properties(support, standard)
    back = np.asarray(geometry.back_vector, dtype=float)
    dx = section.spacing
    a = math.radians(section.base_angle)
    run = math.cos(a) - math.tan(math.radians(section.upper_angle - section.base_angle)) * math.sin(a)
    for source in found:
        f = frame(geometry, origin, source.face)
        if source.face == SLOPE_FACE:
            down = -float(f.away[2])
            reach = section.height / down if down > 0.0 else 0.0
        else:
            behind = float(f.away @ back)
            last = (count * dx - section.crest_u) * run
            reach = last / behind if behind > 0.0 and last > 0.0 else 0.0
        b = source.direction
        planar = np.array([float(b @ back), float(b[2])])  # the projection on the section, |planar| ≤ 1
        if np.linalg.norm(planar) <= _TINY:
            continue
        kind, params, table, *_ = design_bolt(props, source.property, source.length)
        whole = float(params[TENSILE]) if tension_only and kind not in (BoltType.SIMPLE, BoltType.USER_DEFINED) else None
        rows = source.rows(reach, length)
        if source.single and not rows:  # below the toe or behind the last block (R02-01, RF-4)
            ignored.append(source.number)
        for number, (w, per_metre) in enumerate(rows, start=1):
            row = 0 if source.single else number
            head = _head(section, source.face, w * (down if source.face == SLOPE_FACE else behind))
            if head is None:
                if source.single:
                    ignored.append(source.number)
                continue
            # a spot bolt and a row of a pattern: the first block the bolt enters from its head (R02-01, RF-1;
            # R02-03, RF-3), its force where it enters it
            entered = _entry(section, head, planar, source.length, count)
            if entered is None:
                if source.single:
                    ignored.append(source.number)
                continue
            i, t_in = entered
            point = (head[0] + t_in * planar[0], head[1] + t_in * planar[1])
            t_rock = _bedrock_at(section, _crossings(section, head, planar, count), head, planar, count)

            def capacity(distance: float) -> float:
                nonlocal above
                given = float(force_diagram(np.array([kind]), params[None], np.array([source.length]),
                                            np.array([[min(max(distance, 0.0), source.length)]]),
                                            table[None]).capacity[0, 0])
                if whole is None:
                    return given
                above = above or whole > given * (1.0 + _TINY)
                return whole

            if t_rock is not None and t_rock <= source.length:
                value = per_metre * capacity(t_rock)
                forces[i].append(BoltForce(source.name, value * planar[0], value * planar[1], point[0], point[1],
                                           "head", head, row))
                continue
            if not couple:
                if source.single:  # R02-16, RF-5
                    short.append(source.number)
                continue
            end = (head[0] + source.length * planar[0], head[1] + source.length * planar[1])
            ue = end[0] * math.cos(a) + end[1] * math.sin(a)
            ve = -end[0] * math.sin(a) + end[1] * math.cos(a)
            k = int(math.floor(ue / dx))
            if not 0 <= k < count or k == i or not section.base_level(k) <= ve <= section.top(k):
                if source.single:
                    short.append(source.number)
                continue
            coupled = True  # R02-16, RF-4
            du = planar[0] * math.cos(a) + planar[1] * math.sin(a)
            leave = ((i + 1) * dx - (head[0] * math.cos(a) + head[1] * math.sin(a))) / du if du > 0.0 else 0.0
            value = per_metre * capacity(leave)
            forces[i].append(BoltForce(source.name, value * planar[0], value * planar[1], point[0], point[1], "head",
                                       head, row))
            forces[k].append(BoltForce(source.name, -value * planar[0], -value * planar[1], end[0], end[1], "end",
                                       head, row))
    return TopplingBolts(forces, ignored, above, coupled, short)
