# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The views and the results as the user sees them (spec 010), without Qt: the catalogue of the columns of the
table (``columns``), the filters of the results (``filters``), the ``views`` section of the project with the display
options (``model``, ``section``), the geometry of the block in view (``geometry``), the 2D section (``section2d``) and
what the stereonet shows (``stereo``). The window turns these data into Qt, VTK and OGR-CoreBlock pieces; the API
gives them to anyone else.
"""
