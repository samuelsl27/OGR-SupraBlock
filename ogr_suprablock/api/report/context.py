# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What every section of the report needs (spec 016, RF-6, RF-10): the document, the project, its unit system and
decimals (spec 010), the translation of the language of the report.

Every number is written by :meth:`Context.number` with the unit of its quantity in the unit system of the project
and the decimals of the display options (RF-6, B12): the report has one choice of units, written beside each value.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

from ogr_coreblock.units import Quantity

from ogr_suprablock.api import units as unit_systems
from ogr_suprablock.api.report.texts import CHOICES

Translate = Callable[[str], str]


def same(text: str) -> str:
    return text


@dataclass
class Context:
    workspace: object
    project_id: str
    translate: Translate = same
    language: str = "en"

    @property
    def document(self):
        return self.workspace.get(self.project_id)

    @property
    def project(self):
        return self.document.project

    @property
    def units(self) -> str:
        return self.project.units

    @property
    def decimals(self):
        from ogr_suprablock.api.ops.results import decimals_of

        return decimals_of(self.project)

    def t(self, text: str) -> str:
        return self.translate(text)

    def number(self, value, quantity: str | Quantity = "dimensionless") -> str:
        """``value`` (internal units) with the unit of ``quantity`` in the project («65.00°», «15.00 m»)."""

        if value is None:
            return "—"
        number = float(value)
        if math.isinf(number):
            return "∞"
        q = unit_systems.quantity(quantity)
        return unit_systems.write(number, q, self.units, self.decimals.of(q))

    def grid(self, header, rows, numbers=()) -> str:
        """A table of the report (``html.grid``), split by its columns when it is wider than the page of the options
        (R01-10, RF-2), with the note of each part in the language of the report."""

        from ogr_suprablock.api.report import html
        from ogr_suprablock.api.report.texts import FRAME

        options = self.project.section("report")
        width = html.content_width_pt(options.page_size) / (html.OWN_FONT_MARGIN if options.font else 1.0)
        return html.grid(header, rows, numbers, width=width, part=self.t(FRAME["table_part"]))

    def choice(self, key: str) -> str:
        return self.t(CHOICES.get(key, key))

    def yes(self, flag: bool) -> str:
        return self.choice("yes" if flag else "no")
