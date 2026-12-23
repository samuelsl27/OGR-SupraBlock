# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The random shear strength of a joint property in its design values (review R02-19, RF-3, RF-4).

In a sample of a probabilistic analysis whose property draws its shear strength, τ = k · τm: τm the criterion of its
model with its mean parameters and k the factor of the sample, of mean 1 and deviation the coefficient of variation
(typical values 0.15 to 0.35: Miller, Girard and McHugh 2000). As τm · k is lognormal, or gamma, with the mean τm and
the same coefficient of variation whatever τm is, k does not need the normal stress, which in the toppling changes with
the block and the factor of safety.

The waviness (σn · tan i, Miller 1988) and the tensile strength are other data: k does not touch them.
"""

from __future__ import annotations

import numpy as np

from ogr_coreblock.design import design_joint
from ogr_coreblock.strength import StrengthModel


def design_strength(model, params, waviness, multipliers, standard):
    """The design joint properties of OGR-CoreBlock 009 (``design_joint``) with the shear strength of the criterion of
    each multiplied by its factor of ``multipliers`` (N,); with every factor 1, what the core gives, to the bit.

    Mohr-Coulomb: k · (c + σn tan φ) is its line with k · c and arctan(k tan φ). Power curve: k · (c + a (σn + d)^b) is
    its curve with k · c and k · a. Barton-Bandis has no parameters that give it: the divisor of its strength is divided
    by k, and the tangent of its waviness too, which leaves σn tan i as it was; it has no tensile strength.

    ``params`` (N, 4) in the order of ``MODELS`` (kPa, degrees), ``waviness`` (N,) in degrees; the factors without
    unit."""

    designed = design_joint(model, params, waviness, standard)
    k = np.asarray(multipliers, dtype=float).reshape(-1)
    if np.all(k == 1.0):
        return designed
    model = np.asarray(model).reshape(-1)
    params, waviness = np.array(designed.params, dtype=float), np.array(designed.waviness, dtype=float)
    divisor = np.array(designed.strength_factor, dtype=float)
    mohr, power, barton = (np.flatnonzero((model == int(kind)) & (k != 1.0)) for kind in (
        StrengthModel.MOHR_COULOMB, StrengthModel.POWER_CURVE, StrengthModel.BARTON_BANDIS))
    params[mohr, 0] *= k[mohr]
    params[mohr, 1] = np.degrees(np.arctan(k[mohr] * np.tan(np.radians(params[mohr, 1]))))
    params[power, 0] *= k[power]
    params[power, 2] *= k[power]
    divisor[barton] /= k[barton]
    waviness[barton] = np.degrees(np.arctan(np.tan(np.radians(waviness[barton])) / k[barton]))
    return designed._replace(params=params, waviness=waviness, strength_factor=divisor)
