# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«Support > Bolt Statistics…» (review R01-31, RF-3, RF-4): the variables of the bolt properties in one table.

The sister of «Joints > Joint Statistics…» (spec 012, RF-5), with its commands (copy, paste, 3σ) and its reason: one
row per parameter of each bolt property some pattern or spot bolt uses, those ``bolt_variables`` gives (the capacities
of its type, the shear capacity when used, the bonded length when finite; none of a user-defined bolt). The mean is the
value of the parameter, read only: it is changed in «Support > Bolt Properties…», whose common editor (OGR-CoreBlock
016b) knows nothing of the statistics. :meth:`values` gives the properties as ``bolt_properties_set`` takes them, with
the distributions of the parameters not shown kept.
"""

from __future__ import annotations

from ogr_coreblock.ui.editors.model import Units
from ogr_coreblock.units import Quantity
from ogr_ui.i18n import tr
from ogr_suprablock.core.probabilistic.distribution import of
from ogr_suprablock.core.support.model import bolt_variables
from ogr_suprablock.core.support.section import SUPPORT
from ogr_suprablock.gui.probabilistic.joint_statistics import StatisticsTable


class BoltStatisticsEditor(StatisticsTable):
    """``got`` as ``support_get`` gives it, ``units`` of the project."""

    def __init__(self, got: dict, units: Units, parent=None) -> None:
        self.support = SUPPORT.read(got["support"], "support")
        super().__init__(units, tr("The variables of the bolt properties in use. The mean is the value of each "
                                   "parameter, given in «Support > Bolt Properties…»; the minimum and the maximum are "
                                   "relative to it. A value reaches every bolt of its property."),
                         tr("Bolt property"), "bolt_statistics_table", parent)
        if not self.rows:
            self.reason.setText(tr("No bolt property in use has a parameter that can vary: give a pattern or a spot "
                                   "bolt a property that is not user-defined"))

    def _fill(self) -> None:
        from ogr_coreblock.ui.editors.bolts import slot_name

        for prop in self.support.used_properties():
            for found in bolt_variables(prop):
                self._add_row((prop.key, prop.name), (found.key, slot_name(found.key, prop.bolt_type)),
                              Quantity[found.quantity.upper()], 1.0, found.value, of(prop.distributions, found.key),
                              tr("Give it in «Support > Bolt Properties…»"))

    def invalid_reason(self) -> str:
        return super().invalid_reason() if self.rows else ""

    def values(self) -> dict:
        """The properties with their distributions, as ``bolt_properties_set`` takes them: those of the parameters
        the table does not show (of the other types, not used) are kept."""

        by_property = self._by_property()
        out = []
        for written in SUPPORT.write(self.support)["bolt_properties"]:
            key = written["key"]
            kept = {k: v for k, v in written["statistics"]["distributions"].items()
                    if not any(r[0] == key and r[1] == k for r in self.rows)}
            written["statistics"] = {"distributions": {**kept, **by_property.get(key, {})}}
            out.append(written)
        return {"properties": out}
