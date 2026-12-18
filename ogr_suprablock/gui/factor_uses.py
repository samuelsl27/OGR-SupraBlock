# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What each partial factor of a design standard acts on in this program (review R01-20, RF-2 and RF-3).

The editors of OGR-CoreBlock show it under their table of factors and in the tooltip of each row (``factor_uses``,
its spec 016, RF-34 to RF-36). The texts say what the code does, read from where each factor is applied
(OGR-CoreBlock 009): ``design_joint`` on the joints, ``design_weight`` on the weight of each block (with its shotcrete
in the planar and wedge failures), ``design_load`` and ``design_seismic`` on the loads, ``design_water`` on the water,
``design_bolts`` on the bolts and ``design_shotcrete`` on the shotcrete, which the toppling does not take (spec 009,
RF-12). Each is a function: the editors ask again when the language changes.
"""

from __future__ import annotations

from collections.abc import Callable

from ogr_ui.i18n import tr

#: by the key of each factor of ``ogr_coreblock.design.FACTORS``, the text of what it acts on, in the active language
FACTOR_USES: dict[str, Callable[[], str]] = {
    "permanent_unfavourable": lambda: tr(
        "The whole weight of each block (with its shotcrete in the planar and wedge failures) and the permanent loads "
        "that destabilise it, in the three failures"),
    "permanent_favourable": lambda: tr("The permanent loads that stabilise the block, in the three failures"),
    "variable_unfavourable": lambda: tr("The variable loads that destabilise the block, in the three failures"),
    "variable_favourable": lambda: tr(
        "The variable loads that stabilise the block, in the three failures. With 0 such a load does not count"),
    "effective_cohesion": lambda: tr("The cohesion and the tensile strength of the Mohr-Coulomb joints"),
    "shearing_resistance": lambda: tr("tan φ and the waviness of the Mohr-Coulomb joints"),
    "weight_density": lambda: tr(
        "The weight of each block, in the three failures. BS 8006-1:2010 sets it at 0.8, so that the weight goes ×1.5 "
        "with the 1.2 of the permanent actions"),
    "shear_strength_other_models": lambda: tr("The whole strength of the Barton-Bandis and power curve joints"),
    "earth_resistance": lambda: tr("The whole strength of each joint face, with any model, in the three failures"),
    "anchorage_tensile_and_plate": lambda: tr(
        "The tensile and plate capacities of a bolt, the force of a simple bolt and its table"),
    "anchorage_bond": lambda: tr("The bond strength and the anchor capacity of a bolt: its pull-out"),
    "anchorage_shear": lambda: tr("The shear capacity of a bolt"),
    "seismic_coefficient": lambda: tr("The seismic coefficient, in the three failures"),
    "water_pressure": lambda: tr("The force of the water on the faces of each block, in the three failures"),
    "shotcrete_shear_strength": lambda: tr(
        "The shear strength of the shotcrete, in the planar and wedge failures: the toppling does not take the "
        "shotcrete. Eurocode 7 does not deal with shotcrete, and its standards leave this factor at 1"),
}
