# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The options of the report (spec 016, RF-4, RF-8, RF-10, RF-18; plan, «Modelo de datos»).

Which sections are shown (the reference shows each with a box, «Section Visibility»), the comments of the user (each
after a section), the style, the picture of the cover, the text of the header, the footer with the summary and the
page, the watermark, a page break before each section, the size of the page, the rows of the table of blocks and the
language of the report («» the language of the window). The pictures of the views are taken when the report is made
and are not kept (decision 3).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Mapping

from ogr_suprablock.core.messages import FieldError

#: the sections of the report in their order (RF-4); the first three frame the document, the others are its content
SECTIONS: tuple[str, ...] = ("cover", "toc", "title", "project_summary", "project_settings", "slope",
                             "joint_orientations", "joint_properties", "water", "loads", "bolt_properties",
                             "bolt_patterns", "spot_bolts", "shotcrete", "results_summary", "block_data", "block_table",
                             "figures")
FRAME_SECTIONS = ("cover", "toc", "title")
STYLES = ("sans", "serif")
PAGE_SIZES = ("a4", "letter")
#: «» is the language of the window (RF-10)
LANGUAGES = ("", "en", "es")
DEFAULT_TABLE_ROWS, MOST_TABLE_ROWS = 50, 10_000


@dataclass(frozen=True)
class Comment:
    """A comment of the user, put after the section ``after``."""

    after: str
    text: str


@dataclass(frozen=True)
class ReportOptions:
    sections: Mapping[str, bool] = field(default_factory=lambda: {key: True for key in SECTIONS})
    comments: tuple[Comment, ...] = ()
    style: str = "sans"
    cover_image: bool = True
    header: str = ""
    footer: bool = True
    watermark: str = ""
    page_breaks: bool = False
    page_size: str = "a4"
    table_rows: int = DEFAULT_TABLE_ROWS
    language: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "sections", MappingProxyType(dict(self.sections)))
        object.__setattr__(self, "comments", tuple(self.comments))

    def shown(self, key: str) -> bool:
        return bool(self.sections.get(key, True))


def check_report(options: ReportOptions, path: str = "model.report") -> None:
    """Every section known and given; comments after a known section; the choices known; from 1 to 10 000 rows."""

    for key in options.sections:
        if key not in SECTIONS:
            raise FieldError("field.unknown", f"{path}.sections.{key}")
    for key in SECTIONS:
        if key not in options.sections:
            raise FieldError("field.missing", f"{path}.sections.{key}")
    for index, comment in enumerate(options.comments):
        if comment.after not in SECTIONS:
            raise FieldError("field.choice", f"{path}.comments[{index}].after", found=comment.after,
                             allowed=", ".join(SECTIONS))
    for name, allowed in (("style", STYLES), ("page_size", PAGE_SIZES), ("language", LANGUAGES)):
        found = getattr(options, name)
        if found not in allowed:
            raise FieldError("field.choice", f"{path}.{name}", found=found, allowed=", ".join(allowed))
    if not (1 <= options.table_rows <= MOST_TABLE_ROWS):
        raise FieldError("field.between", f"{path}.table_rows", low=1, high=MOST_TABLE_ROWS, found=options.table_rows)
