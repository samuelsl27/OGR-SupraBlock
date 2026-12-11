# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The views and the results in the window (spec 010): the tabs of the analyses with their 3D views and their 2D
sections, the table of results, the stereonet, the legend and the dialogs of filters, columns and display options.

The 3D views need VTK (about a second, more the first time): :mod:`.controller` imports it in the background once the
window is shown, so the window still opens in less than 3 s (decision 9). Nothing here keeps the model: everything is
read from the API and the core, and every change goes through the API.
"""
