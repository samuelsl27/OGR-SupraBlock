# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The wedge failure (spec 004): the wedges each pair of joints forms on the slope (``geometry``,
tetrahedral; ``basal``, with a basal joint), their measures and factors of safety (``analysis``), the
settings of the analysis (``settings``) and the analysis registered in the host of the calculation.

The block and its equilibrium are those of OGR-CoreBlock (spec 004: polyhedra and block theory; spec
006: equilibrium of a rigid block); what belongs to the slope is the maximum wedge, its limits and the
results. Internal units: m, m², m³, kN, kPa, kN/m³, degrees.
"""
