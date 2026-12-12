# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The charts of the results (spec 014): what can be plotted of a result, its values, the rules that highlight data,
the regression and the choice of the fitted distribution.

No Qt here: the API makes the charts and the window draws them (plan, «Un paquete `core/charts/` sin Qt»). The
statistics (histogram, cumulative, statistics, best fit, densities) are those of OGR-CoreBlock 010.
"""
