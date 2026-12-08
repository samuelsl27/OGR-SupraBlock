# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The joints: the joint sets with their orientations and the joint properties (``model``), their
section of the project file (``section``), the combinations each failure tries (``combinations``) and
the import of joints from a file (``importing``) (spec 003).

The joints are given once and each failure takes what it needs: the wedge, pairs of orientations; the
planar and the toppling, each orientation within the lateral limits of its set. Internal units: m and
degrees; the strength parameters in the units of OGR-CoreBlock 005 (kPa, degrees).
"""
