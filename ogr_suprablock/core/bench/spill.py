# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The spill width of a failed block on the bench below (spec 013, RF-12; decision 12).

**Wedge** (Gibson, de Bruyn and Walker 2006, as equations 1 and 2 of Langford, Corkum and Curran 2014): the failed
volume V, swollen by the factor K, comes to rest at the toe of a bench face of angle α as a cone or as a pyramid along
the length L of the wedge, its surface at the angle of repose φ; the lesser of the two is the most realistic (Gibson et
al. 2006)::

    R_cone    = ∛( 6 K V / π · (tan α − tan φ) / (tan φ tan α) )
    R_pyramid = √( 6 K V / L · (tan α − tan φ) / (tan φ tan α) )

**Planar block** (per metre, 2D): the swollen area K·A of its section rests as the triangle between the bench, the face
of angle θ and the surface of the pile at φ; its area is W² sin φ sin θ / (2 sin(θ − φ)) (elementary geometry of the
triangle with the angles φ and 180° − θ at its base W), so::

    W = √( 2 K A sin(θ − φ) / (sin φ sin θ) )

with θ the angle of the bench face when the block daylights in the upper half of the face (its material rests on the
face) and that of the sliding plane otherwise (it rests on the scar of the plane): the owner's choice of 2026-12-11.

A face not steeper than the repose holds the material (both are 0). (tan α − tan φ)/(tan φ tan α) = cot φ − cot α, which
at α = 90° is cot φ.

Units: m, m², m³, degrees.
"""

from __future__ import annotations

import math


def _cot(degrees: float) -> float:
    return math.cos(math.radians(degrees)) / math.sin(math.radians(degrees))


def _spread(alpha: float, repose: float) -> float:
    """(tan α − tan φ)/(tan φ tan α) = cot φ − cot α; 0 when the face is not steeper than the repose."""

    return max(0.0, _cot(repose) - _cot(alpha)) if alpha > repose else 0.0


def cone(volume: float, alpha: float, swelling: float, repose: float) -> float:
    """R of the cone (Gibson et al. 2006, equation 1 of Langford et al. 2014), m."""

    return (6.0 * swelling * volume / math.pi * _spread(alpha, repose)) ** (1.0 / 3.0)


def pyramid(volume: float, length: float, alpha: float, swelling: float, repose: float) -> float:
    """R of the pyramid along the length ``length`` of the wedge (equation 2), m; infinite without a length."""

    if not length > 0.0:
        return math.inf
    return math.sqrt(6.0 * swelling * volume / length * _spread(alpha, repose))


def wedge_spill(volume: float, length: float, alpha: float, swelling: float = 1.5, repose: float = 38.0) -> float:
    """The spill width of a failed wedge: the lesser of the cone and the pyramid (Gibson et al. 2006), m."""

    return min(cone(volume, alpha, swelling, repose), pyramid(volume, length, alpha, swelling, repose))


def planar_theta(block_height: float, slope_height: float, alpha: float, plane: float) -> float:
    """θ of a planar block: the face angle when it daylights in the upper half of the face (its height under half the
    slope height), the angle of the sliding plane otherwise (decision 12)."""

    return alpha if block_height < 0.5 * slope_height else plane


def planar_spill(area: float, theta: float, swelling: float = 1.5, repose: float = 38.0) -> float:
    """The spill width of a failed planar block of section ``area`` (m² per metre) resting against a face of angle
    θ, m."""

    if not theta > repose:
        return 0.0
    phi, th = math.radians(repose), math.radians(theta)
    return math.sqrt(2.0 * swelling * area * math.sin(th - phi) / (math.sin(phi) * math.sin(th)))
