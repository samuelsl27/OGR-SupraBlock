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
P·L + S_j(P)/F·Δx/2 = Pₙ·Mₙ − Qₙ·Δx/2 + ½·W·y·sin α + Mₑ − M_r, where the bending moment the section resists is
M_r = κ·Δx²·(σt/F + N/Δx). With κ = ⅙ (Amini et al. 2012, their 9.2; ``BEAM``) it is the moment at which the tension
of the base of a rectangular section under the moment M and the normal force N, σ = 6M/Δx² − N/Δx, reaches the tensile
strength of the rock (beam theory), and N is the weight and the external forces across the base (their 8.1, N ≅ W
cos α).

The program uses the **calibrated** form of R01-01 (``CALIBRATED``): κ = ⅔, four times that of beam theory, and N =
W cos α + Nₑ + max(0, Qₙ − Qₙ₋₁), the shear of the joint above passed to the base when it exceeds that of the joint
below. It has no published derivation: it is the one that reproduces the 22 verification cases of block flexure
toppling of the program of reference and comes nearest to their finite element results (3.9 % on average, against
14.7 % below them with κ = ½, the plastic section, and 33.8 % below with ⅙).

**Shear through the rock** (Amini et al. 2012, eq. 13; R01-01): the force P a column needs not to shear through the
intact rock of its base, along − P − (c_r·Δx + max(0, across − S_j(P)/F)·tan φ_r)/F = 0, the cohesion of the rock
acting over the whole base. As the sliding of a block of the block flexure toppling, it is first found without the
shear of the joint below, S_j(P), and only a column that needs a force with it.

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
#: the coefficient κ of the bending moment M_r = κ·Δx²·(σt/F + N/Δx) a column resists: beam theory (Amini et al. 2012,
#: eq. 9.2) and the calibrated one of the block flexure toppling (R01-01, RF-3)
BEAM, CALIBRATED = 1.0 / 6.0, 2.0 / 3.0


def toppling_need(drive: float, above: float, above_height: float, above_shear: float, width: float,
                  resisting: float, lever: float) -> float:
    """The force a block needs from the one below at the height ``lever`` not to topple about the lower corner of its
    base on the side of the face (Goodman and Bray 1976; Amini et al. 2012, eq. 2): [drive + Pₙ·Mₙ − Qₙ·Δx −
    resisting] / lever, with ``drive`` the moment of the weight and the external forces about that corner
    (½W(y sin α − Δx cos α) + Mₑ) and ``resisting`` that of the tension of the base (spec 006, RF-13)."""

    return (drive + above * above_height - above_shear * width - resisting) / lever


def bending_capacity(width: float, tension: float, normal: float, factor: float, coefficient: float = BEAM) -> float:
    """The bending moment M_r = κ·Δx²·(σt/F + N/Δx) a column of width Δx resists at its base under the normal force N
    with the tensile strength σt reduced by F: κ = ⅙ (``BEAM``), beam theory (Amini et al. 2012, eq. 9.2), or ⅔
    (``CALIBRATED``, R01-01)."""

    return coefficient * width * width * (tension / factor + normal / width)


def flexural_need(drive: float, above: float, above_height: float, above_shear: float, width: float, normal: float,
                  tension: float, lever: float, contact: float, joint, factor: float, coefficient: float = BEAM,
                  transmitted: bool = False) -> float:
    """The force P a flexural column needs from the one below at the height ``lever`` not to break in flexure (Amini
    et al. 2012, eq. 10): P·lever + S_j(P, contact)/F·Δx/2 = drive + Pₙ·Mₙ − Qₙ·Δx/2 − M_r, with ``drive`` the moment
    of the weight and the external forces about the middle of the base (½·W·y·sin α + Mₑ), ``above`` Pₙ at
    ``above_height`` Mₙ with its shear ``above_shear`` Qₙ (already reduced), ``normal`` the weight and the external
    forces across the base, and no joint below (``contact`` 0) for the toe. M_r is :func:`bending_capacity` with
    ``coefficient``; ``transmitted`` adds max(0, Qₙ − S_j(P)/F) to its normal force (R01-01, RF-2)."""

    return bender(joint, width, tension, factor, coefficient, transmitted)(drive, above, above_height, above_shear,
                                                                           normal, lever, contact)


def _line_root(constant: float, beta: float, lever: float, held: float, friction: float, factor: float) -> float:
    """The first root, from the left, of g(P) = constant + beta·Q(P) − lever·P with the shear of a joint of
    Mohr-Coulomb Q(P) = max(0, held + friction·P)/F: a line until the shear starts and another after it;
    ``BRACKET`` if g never reaches 0."""

    if friction <= 0.0:
        return (constant + beta * (held if held > 0.0 else 0.0) / factor) / lever
    if constant + lever * held / friction <= 0.0:  # g at the start of the shear, P = −held/friction
        return constant / lever
    slope = lever - beta * friction / factor
    if slope <= 0.0:
        return BRACKET
    return (constant + beta * held / factor) / slope


def _straight_root(constant: float, slope: float) -> float:
    """The root of constant − slope·P; ±``BRACKET`` if the line is flat."""

    if slope != 0.0:
        return constant / slope
    return BRACKET if constant > 0.0 else -BRACKET


def first_root(g: Callable[[float], float]) -> float:
    """The force at which ``g`` (positive: the block needs more) crosses 0, for the strengths without a closed form:
    the root in (−``BRACKET``, ``BRACKET``) if g changes sign there; otherwise the first from 0 upwards, if g(0) > 0
    (``BRACKET`` if none), or from 0 downwards (−``BRACKET`` if none)."""

    low, high = g(-BRACKET), g(BRACKET)
    if low > 0.0 > high:
        return float(brentq(g, -BRACKET, BRACKET, xtol=1e-12, rtol=1e-14, maxiter=1000))
    at_zero = g(0.0)
    if at_zero > 0.0:
        step = 1.0
        while step < BRACKET:
            if g(step) <= 0.0:
                return float(brentq(g, 0.0, step, xtol=1e-12, rtol=1e-14, maxiter=1000))
            step *= 1.5
        return BRACKET
    if low > 0.0:
        return float(brentq(g, -BRACKET, 0.0, xtol=1e-12, rtol=1e-14, maxiter=1000))
    return -BRACKET if at_zero < 0.0 else 0.0


def bender(joint, width: float, tension: float, factor: float, coefficient: float = BEAM,
           transmitted: bool = False) -> Callable[..., float]:
    """:func:`flexural_need` with the joint, the width, the tensile strength, F, κ and the normal force bound: the walk
    of a group calls it for every column at one F (``analysis``)."""

    half = width / 2.0 / factor
    fixed = coefficient * width * width * tension / factor  # M_r without the normal force
    lean = coefficient * width  # M_r per unit of normal force
    linear = joint is not None and joint.linear
    cohesion, friction = (joint.cohesion, joint.friction) if linear else (0.0, 0.0)

    def need(drive: float, above: float, above_height: float, above_shear: float, normal: float, lever: float,
             contact: float) -> float:
        rhs = drive + above * above_height - above_shear * width / 2.0 - fixed - lean * normal
        if contact <= 0.0 or joint is None:
            if transmitted and above_shear > 0.0:
                rhs -= lean * above_shear
            return rhs / lever
        if linear:
            held = cohesion * contact
            if not transmitted:
                # Mohr-Coulomb: g(P) = rhs − Q(P)·Δx/2 − lever·P, a line until the shear Q(P) starts and a steeper
                # one after it
                return _line_root(rhs, -width / 2.0, lever, held, friction, factor)
            # with the shear passed to the base, g is the lesser of rhs − Q(P)·Δx/2 − lever·P and rhs − κΔx·(Qₙ −
            # Q(P)) − Q(P)·Δx/2 − lever·P, so its root the lesser of theirs (R01-01, RF-2); the shear of the joint
            # below follows its line Q(P) = (c·A + P tan φ)/F also under tension, as the program of reference (it
            # changes only forces below −c·A/tan φ, never whether a column needs a force)
            alone = _straight_root(rhs + -width / 2.0 * held / factor, lever + width / 2.0 * friction / factor)
            beta = lean - width / 2.0
            passed = _straight_root(rhs - lean * above_shear + beta * held / factor, lever - beta * friction / factor)
            return passed if passed < alone else alone
        if not transmitted:
            return float(brentq(lambda p: p * lever + joint.shear(p, contact) * half - rhs, -BRACKET, BRACKET,
                                xtol=1e-12, rtol=1e-14, maxiter=1000))

        def g(p: float) -> float:
            below = joint.shear(p, contact) / factor
            gap = above_shear - below
            return rhs - below * width / 2.0 - (lean * gap if gap > 0.0 else 0.0) - lever * p

        return first_root(g)

    return need


def shearer(joint, rock, width: float, factor: float) -> Callable[[float, float, float], float]:
    """The force a column of the block flexure toppling needs from the one below not to shear through the intact rock
    of its base (R01-01; Amini et al. 2012, eq. 13), as ``need(along, across, contact)`` with ``along`` and ``across``
    the forces along and across the base, those of the block above included, and ``contact`` the length of the joint
    below (0 for the toe): along − P − (c_r·Δx + max(0, across − S_j(P)/F)·tan φ_r)/F = 0. First without the shear of
    the joint below: only a column that needs a force without it takes it (the program of reference)."""

    held, rubbing = rock.cohesion * width / factor, rock.friction / factor
    linear = joint.linear
    cohesion, friction = (joint.cohesion, joint.friction) if linear else (0.0, 0.0)

    def need(along: float, across: float, contact: float) -> float:
        alone = along - held - (across if across > 0.0 else 0.0) * rubbing
        if alone <= 0.0 or contact <= 0.0:
            return alone
        if linear:
            # P > 0 here, so the shear of the joint below is (c·A + P tan φ)/F: while the base is pressed r(P) is a
            # line of slope tan φ_r tan φ/F² − 1, and −1 once the joint below takes the whole normal force
            loose = along - held
            span = 1.0 - rubbing * friction / factor
            if span > 0.0:
                pressed = (loose - rubbing * (across - cohesion * contact / factor)) / span
                if across - (cohesion * contact + friction * pressed) / factor > 0.0:
                    return pressed
            return loose

        def r(p: float) -> float:
            normal = across - joint.shear(p, contact) / factor
            return along - p - held - (normal if normal > 0.0 else 0.0) * rubbing

        return first_root(r)

    return need


def sliding_need(along: float, across: float, contact: float, factor: float, joint, base, width: float) -> float:
    """The force P the block needs from the one below not to slide on ``base`` (the root of the sliding equilibrium
    r(P) = along − P − S_b(across − S_j(P)/F)/F, spec 006, RF-11; Amini et al. 2012, eqs. 5 and 13), ``width`` the
    length of the base and ``contact`` that of the joint below."""

    return slider(joint, base, width, factor)(along, across, contact)


def slider(joint, base, width: float, factor: float, open_base: bool = False) -> Callable[[float, float, float], float]:
    """:func:`sliding_need` with the joint, the base, the width and F bound: the walk of a group calls it for every
    block at one F (``analysis``).

    ``open_base`` (the block toppling, R01-33, RF-6): the base resists nothing once the shear of the joint below takes
    its whole normal force, N ≤ 0, as the shear function of the base of the theory of toppling of the program of
    reference with its constraint S ≥ 0 (its 15 cases of the review R01-33 with cohesion up to 150 kPa). Without it, the
    line of Mohr-Coulomb of the base goes on under tension down to S = 0 (``_Strength.shear``; spec 006, decision 5);
    the other models give no strength under tension either way."""

    def base_shear(normal: float) -> float:
        return 0.0 if open_base and normal <= 0.0 else base.shear(normal, width)

    if not (joint.linear and base.linear):
        def root(along: float, across: float, contact: float) -> float:
            def rest(p: float) -> float:
                normal = across - joint.shear(p, contact) / factor
                return along - p - base_shear(normal) / factor

            return float(brentq(rest, -BRACKET, BRACKET, xtol=1e-12, rtol=1e-14, maxiter=1000))

        return root

    # Mohr-Coulomb: r is a line by parts, broken where the shear of the joint starts (P₁ = −c_j A / tan φ_j) and where
    # that of the base stops (P₂): the first root from the left, in closed form (the one a bracketing search finds)
    jc, jf = joint.cohesion, joint.friction
    bc, bf = base.cohesion * width, base.friction
    if open_base:
        return _open_need(jc, jf, bc, bf, factor)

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


def _open_need(jc: float, jf: float, bc: float, bf: float, factor: float) -> Callable[[float, float, float], float]:
    """:func:`slider` of Mohr-Coulomb with ``open_base`` (R01-33, RF-6), in closed form: r(P) = along − P − S_b(N)/F with
    N = across − max(0, c_j·A + P tan φ_j)/F and S_b(N) = c_b·Δx + N tan φ_b while N > 0, nil after. r falls along a
    line until the joint starts to shear (P₁ = −c_j·A / tan φ_j), along another until the base opens (N = 0, at
    P₀ = (across·F − c_j·A) / tan φ_j), and with slope −1 after it; at P₀ it rises by c_b·Δx/F. The first root from the
    left: on the first two lines if r reaches 0 before P₀; otherwise along, where r ≥ c_b·Δx/F > 0 just past P₀ meets 0.
    ``bc`` is c_b·Δx, ``bf`` tan φ_b."""

    def strength(normal: float) -> float:
        return bc + bf * normal if normal > 0.0 else 0.0

    def need(along: float, across: float, contact: float) -> float:
        held = jc * contact
        alone = along - strength(across) / factor  # r + P while the joint does not shear
        if jf <= 0.0:  # the joint gives a constant shear, or none
            shear = held / factor if held > 0.0 else 0.0
            return along - strength(across - shear) / factor
        start = -held / jf
        if alone <= start:
            return alone
        opening = (across * factor - held) / jf
        if opening > start:
            at_start, at_open = alone - start, along - opening - bc / factor
            if at_open <= 0.0:  # r is a line between P₁ and P₀
                return start + at_start * (opening - start) / (at_start - at_open)
        return along

    return need
