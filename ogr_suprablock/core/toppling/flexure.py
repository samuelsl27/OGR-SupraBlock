# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The forces a toppling block needs from the one below, as functions of their levers: the sliding of every block
(spec 006, RF-11) and the flexure of a column of the block flexure toppling (spec 018, RF-8; plan, «Funciones de
necesidad puras»).

**Toppling** (Goodman and Bray 1976; Amini et al. 2012, eq. 2): moments about the lower corner of the base on the
side of the face.

**Sliding** (Goodman and Bray 1976; Amini, Majdi and Veshadi 2012, eqs. 5 and 13): the force P the block needs not to
slide is the root of the equilibrium along and across its base, r(P) = along − P − S_b(across − S_j(P)/F)/F, with
S_j the shear of the joint with the block below over their contact and S_b that of the base, its joint property
(spec 006) or the intact rock that a shearing column breaks through (spec 018). With Mohr-Coulomb and no external
force it is P = Pₙ + [W(sin α − cos α tan φ_b/F) − c_b·Δx/F] / (1 − tan φ_j tan φ_b/F²).

**Flexure** (Amini et al. 2012, eqs. 7 to 10): moments about the middle of the base of the column,
P·L + S_j(P)/F·Δx/2 = Pₙ·Mₙ − Qₙ·Δx/2 + ½·W·y·sin α + Mₑ − M_r, where the bending moment the section resists,
M_r = Δx²/6·(σt/F + N/Δx) (their 9.2), is that at which the tension of the base of a rectangular section under the
moment M and the normal force N, σ = 6M/Δx² − N/Δx, reaches the tensile strength of the rock (beam theory). N is the
weight and the external forces across the base: the shears of the two joints are left out of it (their 8.1, N ≅ W
cos α).

The strengths are objects with ``linear``, ``cohesion`` and ``friction`` (the line of Mohr-Coulomb, design values) and
``shear(normal, length)`` (``_Strength`` of ``analysis``). Units: forces per metre of slope, lengths in m, stresses in
kPa (any coherent units: the tests take those of Amini, MN and m).
"""

from __future__ import annotations

from typing import Callable


def brentq(*args, **kwargs):
    """``scipy.optimize.brentq``, imported the first time it is used, which then takes the place of this function in
    the module (no cost after): SciPy's optimizers cost most of a second to import, and the MCP server must start in
    less than 2 s (spec 017, «Rendimiento»)."""

    from scipy.optimize import brentq as found

    globals()["brentq"] = found
    return found(*args, **kwargs)


#: the bracket of a force a block needs, kN/m
BRACKET = 1e9


def toppling_need(drive: float, above: float, above_height: float, above_shear: float, width: float,
                  resisting: float, lever: float) -> float:
    """The force a block needs from the one below at the height ``lever`` not to topple about the lower corner of its
    base on the side of the face (Goodman and Bray 1976; Amini et al. 2012, eq. 2): [drive + Pₙ·Mₙ − Qₙ·Δx −
    resisting] / lever, with ``drive`` the moment of the weight and the external forces about that corner
    (½W(y sin α − Δx cos α) + Mₑ) and ``resisting`` that of the tension of the base (spec 006, RF-13)."""

    return (drive + above * above_height - above_shear * width - resisting) / lever


def bending_capacity(width: float, tension: float, normal: float, factor: float) -> float:
    """The bending moment M_r = Δx²/6·(σt/F + N/Δx) a column of width Δx resists at its base under the normal force N
    with the tensile strength σt reduced by F (Amini et al. 2012, eq. 9.2; beam theory)."""

    return width * width / 6.0 * (tension / factor + normal / width)


def flexural_need(drive: float, above: float, above_height: float, above_shear: float, width: float, normal: float,
                  tension: float, lever: float, contact: float, joint, factor: float) -> float:
    """The force P a flexural column needs from the one below at the height ``lever`` not to break in flexure (Amini
    et al. 2012, eq. 10): P·lever + S_j(P, contact)/F·Δx/2 = drive + Pₙ·Mₙ − Qₙ·Δx/2 − M_r, with ``drive`` the moment
    of the weight and the external forces about the middle of the base (½·W·y·sin α + Mₑ), ``above`` Pₙ at
    ``above_height`` Mₙ with its shear ``above_shear`` Qₙ (already reduced), and no joint below (``contact`` 0) for the
    toe."""

    return bender(joint, width, tension, factor)(drive, above, above_height, above_shear, normal, lever, contact)


def bender(joint, width: float, tension: float, factor: float) -> Callable[..., float]:
    """:func:`flexural_need` with the joint, the width, the tensile strength and F bound: the walk of a group calls it
    for every column at one F (``analysis``)."""

    half = width / 2.0 / factor
    strength = width * width * tension / factor  # with the normal force, 6·M_r (``bending_capacity``)
    linear = joint is not None and joint.linear
    cohesion, friction = (joint.cohesion, joint.friction) if linear else (0.0, 0.0)

    def need(drive: float, above: float, above_height: float, above_shear: float, normal: float, lever: float,
             contact: float) -> float:
        rhs = drive + above * above_height - above_shear * width / 2.0 - width * (strength / width + normal) / 6.0
        if contact <= 0.0 or joint is None:
            return rhs / lever
        if linear:
            # Mohr-Coulomb: S = max(0, c·A + P tan φ)/F, so the left side is P·lever up to the force where the shear
            # starts and a steeper line after it
            held = cohesion * contact
            if friction <= 0.0:
                return (rhs - (held if held > 0.0 else 0.0) * half) / lever
            alone = rhs / lever
            if alone <= -held / friction:
                return alone
            return (rhs - held * half) / (lever + friction * half)
        return float(brentq(lambda p: p * lever + joint.shear(p, contact) * half - rhs, -BRACKET, BRACKET,
                            xtol=1e-12, rtol=1e-14, maxiter=1000))

    return need


def sliding_need(along: float, across: float, contact: float, factor: float, joint, base, width: float) -> float:
    """The force P the block needs from the one below not to slide on ``base`` (the root of the sliding equilibrium
    r(P) = along − P − S_b(across − S_j(P)/F)/F, spec 006, RF-11; Amini et al. 2012, eqs. 5 and 13), ``width`` the
    length of the base and ``contact`` that of the joint below."""

    return slider(joint, base, width, factor)(along, across, contact)


def slider(joint, base, width: float, factor: float) -> Callable[[float, float, float], float]:
    """:func:`sliding_need` with the joint, the base, the width and F bound: the walk of a group calls it for every
    block at one F (``analysis``)."""

    if not (joint.linear and base.linear):
        def root(along: float, across: float, contact: float) -> float:
            def rest(p: float) -> float:
                normal = across - joint.shear(p, contact) / factor
                return along - p - base.shear(normal, width) / factor

            return float(brentq(rest, -BRACKET, BRACKET, xtol=1e-12, rtol=1e-14, maxiter=1000))

        return root

    # Mohr-Coulomb: r is a line by parts, broken where the shear of the joint starts (P₁ = −c_j A / tan φ_j) and where
    # that of the base stops (P₂): the first root from the left, in closed form (the one a bracketing search finds)
    jc, jf = joint.cohesion, joint.friction
    bc, bf = base.cohesion * width, base.friction

    def need(along: float, across: float, contact: float) -> float:
        held = bc + bf * across
        alone = along - held / factor if held > 0.0 else along
        if jf <= 0.0 or bf <= 0.0:
            if jf <= 0.0 and bf > 0.0:  # the joint gives a constant shear
                shear = jc * contact
                shear = shear / factor if shear > 0.0 else 0.0
                held = bc + bf * (across - shear)
                return along - held / factor if held > 0.0 else along
            return alone
        start = -jc * contact / jf
        if alone <= start:
            return alone
        lift = ((across + bc / bf) * factor - jc * contact) / jf
        if lift <= start:
            return along
        at_start, at_lift = alone - start, along - lift
        if at_lift <= 0.0:
            return start + at_start * (lift - start) / (at_start - at_lift)
        return along

    return need
