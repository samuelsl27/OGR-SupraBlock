# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The planar failure (spec 005): the block each joint forms on the slope (``geometry``) and its measures
and factor of safety (``analysis``, the analysis registered in the host of the calculation).

The block and its equilibrium are those of OGR-CoreBlock (spec 004: polyhedra; spec 005: strength with
waviness; spec 006: equilibrium of a rigid block); what belongs to the slope is the maximum block, the
bench width, the tension crack, the apparent dip and the results. Internal units: m, m², m³, kN, kPa,
kN/m³, degrees.
"""
