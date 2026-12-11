# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The probabilistic analysis (spec 012): the distribution of a datum, the random variables of a project, the
calculation of the samples and their summary.

No Qt here: the API exposes it and the window draws it. The distributions, the sampling and the summaries are
OGR-CoreBlock 010's (``ogr_coreblock.statistics``); what is this program's is which data of the slope vary, how they are
kept, how the samples are computed and how the blocks of the three failures are counted.
"""
