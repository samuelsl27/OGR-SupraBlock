# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The toppling failure (spec 006): the blocks each toppling joint makes in the section of the slope
(``geometry``) and their equilibrium and factor of safety (``analysis``, the analysis registered in the host
of the calculation).

The block toppling of Goodman and Bray (1976): rectangular blocks on a stepped base, from the top down each
stable, toppling or sliding, the stability of the whole in the toe block; the factor of safety is the
reduction of the strength of the joints that brings the toe to limiting equilibrium (Alejano and Alonso
2005). The strength of the joints and the design values are those of OGR-CoreBlock (specs 005 and 009).
Internal units: m, m², m³, kN, kN/m, kPa, kN/m³, degrees.
"""
