# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 018, decision 2: the combined modes of toppling and sliding of Aydan, Shimizu and Ichikawa (1989) never need
more force than the larger of toppling and sliding, so the block of type 1 needs that larger one (RF-7) and the
program does not use them.

Their equations, for a column of width t and height h on a base at α, pushed by the one above with P at the height h
and its shear μ₂P, the one below at the height h' (the top of their contact), μ₁ the friction of the base and μ₂ that
of the joints, W its weight and m = W/g:

- toppling (their eq. 17): P = [Q(h − tμ₂) + W(h sin α − t cos α)/2] / h';
- sliding (their eq. 13): P = Q + W(sin α − μ₁ cos α) / (1 − μ₁μ₂);
- from sliding to sliding and toppling (eq. 18; S = μ₁N, e = 0, a_y = a_θ = 0, a_x ≥ 0);
- from toppling to sliding and toppling (eq. 19; S = μ₁N, e = 0, a_x = a_θh/2, a_y = −a_θt/2, a_θ ≥ 0), with the
  term of cos α as their eq. 7 asks, μ₁(t² + 4h²) (and as Amini et al. 2012 write it, their 6.2): the printed
  4μ₁(t² + h²) is a misprint.

Their dynamic equations 9 to 11, with y into the base: W sin α + Q − P − S = m·a_x; W cos α + μ₂Q − μ₂P − N = m·a_y;
and the moments about the toe, to which the moment of the force of inertia is added, W sin α·h/2 − W cos α·t/2 + Qh −
μ₂Qt − Ph' = m[a_x·h/2 − a_y·t/2 + (t² + h²)/12·a_θ]. The appendices of the derivations are not in the part of the
paper in ``../Referencias/``: these tests check the equations against those of the body.
"""

from __future__ import annotations

import itertools
import math

G = 9.81


def _toppling(q, w, s, c, t, h, low, mu2):
    return (q * (h - t * mu2) + w * (h * s - t * c) / 2.0) / low


def _sliding(q, w, s, c, mu1, mu2):
    return q + w * (s - mu1 * c) / (1.0 - mu1 * mu2)


def _eq18(q, w, s, c, t, h, low, mu1, mu2):
    return (q * ((1.0 + mu1 * mu2) * h / 2.0 - t * mu2) + w * c * (h * mu1 / 2.0 - t / 2.0)) / \
        (low - (1.0 - mu1 * mu2) * h / 2.0)


def _eq19(q, w, s, c, t, h, low, mu1, mu2, printed=False):
    k = 4.0 * (t * t + h * h) - 6.0 * h * low - mu1 * (6.0 * low * t + 4.0 * mu2 * (t * t + h * h))
    cosine = 4.0 * mu1 * (t * t + h * h) if printed else mu1 * (t * t + 4.0 * h * h)
    return (q * (4.0 * t * t - 2.0 * h * h - 6.0 * mu1 * h * t + mu2 * (mu1 * (2.0 * t * t - 4.0 * h * h) + 6.0 * h * t))
            + w * (s * (4.0 * t * t + h * h - 3.0 * h * t * mu1) - c * (cosine - 3.0 * h * t))) / k


def _moment_residual(p, q, w, s, c, t, h, low, mu2, ax, ay, at):
    m = w / G
    return (w * s * h / 2.0 - w * c * t / 2.0 + q * h - mu2 * q * t - p * low
            - m * (ax * h / 2.0 - ay * t / 2.0 + (t * t + h * h) / 12.0 * at))


def _cases():
    for alpha, mu1_deg, mu2_deg, slender, push in itertools.product(
            (8.0, 20.0, 35.0, 50.0, 70.0), (10.0, 25.0, 40.0), (10.0, 30.0), (0.15, 0.4, 0.8, 1.5), (0.0, 0.5, 2.0)):
        t, h = 1.0, 1.0 / slender
        w = 25.0 * t * h
        a = math.radians(alpha)
        yield (push * w, w, math.sin(a), math.cos(a), t, h, h, math.tan(math.radians(mu1_deg)),
               math.tan(math.radians(mu2_deg)))


def test_the_combined_equations_satisfy_the_dynamic_equations_of_the_paper():
    """Eq. 18 with a_θ = a_y = 0 and eq. 19 with a_x = a_θh/2, a_y = −a_θt/2 leave equations 9 to 11 balanced."""

    for q, w, s, c, t, h, low, mu1, mu2 in _cases():
        m = w / G
        p = _eq18(q, w, s, c, t, h, low, mu1, mu2)
        normal = w * c + mu2 * (q - p)
        ax = (w * s + q - p - mu1 * normal) / m
        assert abs(_moment_residual(p, q, w, s, c, t, h, low, mu2, ax, 0.0, 0.0)) <= 1e-9 * w * h
        p = _eq19(q, w, s, c, t, h, low, mu1, mu2)
        # (10) gives N = W cos α + μ₂(Q − P) + m·a_θ·t/2, and (9) then a_θ
        at = (w * s + q - p - mu1 * (w * c + mu2 * (q - p))) / (m * (h / 2.0 + mu1 * t / 2.0))
        residual = _moment_residual(p, q, w, s, c, t, h, low, mu2, at * h / 2.0, -at * t / 2.0, at)
        assert abs(residual) <= 1e-9 * w * h


def test_a_lone_column_changes_mode_where_equations_6_to_8_say():
    """A column with nothing on it: eq. 17 changes sign at tan α = tan θ (their eq. 6), eq. 18 at tan φ = tan θ (eq.
    8) and eq. 19 at their eq. 7, with tan θ = t/h; the printed eq. 19 does not."""

    t = 1.0
    for slender, alpha in itertools.product((0.2, 0.5, 1.0), (10.0, 30.0, 55.0)):
        h = t / slender
        w = 25.0 * t * h
        a = math.radians(alpha)
        s, c, theta = math.sin(a), math.cos(a), t / h
        # eq. 6
        tilt = math.atan(theta)
        assert abs(_toppling(0.0, w, math.sin(tilt), math.cos(tilt), t, h, h, 0.3)) <= 1e-9 * w
        # eq. 8: μ₁ = tan θ
        assert abs(_eq18(0.0, w, s, c, t, h, h, theta, 0.3)) <= 1e-9 * w
        # eq. 7: tan φ = [tan α(1 + tan²θ) + 3 tan θ(tan α tan θ + 1)] / [3(tan α tan θ + 1) + (1 + tan²θ)]
        ta = math.tan(a)
        mu = (ta * (1.0 + theta ** 2) + 3.0 * theta * (ta * theta + 1.0)) / (3.0 * (ta * theta + 1.0) + 1.0 + theta ** 2)
        assert abs(_eq19(0.0, w, s, c, t, h, h, mu, 0.3)) <= 1e-9 * w
        assert abs(_eq19(0.0, w, s, c, t, h, h, mu, 0.3, printed=True)) > 1e-3 * w


def test_while_they_hold_the_combined_modes_never_need_more_than_toppling_or_sliding():
    """Decision 2: eq. 18 holds while a_x ≥ 0 and eq. 19 while a_θ ≥ 0; both mean P ≤ the force of pure sliding, so
    the larger of toppling and sliding is what the block of type 1 needs."""

    held = 0
    for q, w, s, c, t, h, low, mu1, mu2 in _cases():
        m = w / G
        need = max(_toppling(q, w, s, c, t, h, low, mu2), _sliding(q, w, s, c, mu1, mu2))
        p = _eq18(q, w, s, c, t, h, low, mu1, mu2)
        ax = (w * s + q - p - mu1 * (w * c + mu2 * (q - p))) / m
        if ax >= 0.0:
            assert p <= need + 1e-9 * w, (p, need)
            held += 1
        p = _eq19(q, w, s, c, t, h, low, mu1, mu2)
        at = (w * s + q - p - mu1 * (w * c + mu2 * (q - p))) / (m * (h / 2.0 + mu1 * t / 2.0))
        if at >= 0.0:
            assert p <= need + 1e-9 * w, (p, need)
            held += 1
    assert held > 100
