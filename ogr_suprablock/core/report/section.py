# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The ``report`` section of the project (spec 016, RF-18; plan, «Modelo de datos»)::

    {"sections": {"cover": true, …, "figures": true}, "comments": [{"after": "results_summary", "text": "…"}],
     "style": "sans", "cover_image": true, "header": "", "footer": true, "watermark": "", "page_breaks": false,
     "page_size": "a4", "table_rows": 50, "language": "",
     "images": [{"after": "slope", "name": "site.png", "caption": "…", "data": "<base64>"}], "accent": "", "font": "",
     "view_page": {"header": "", "own_footer": false, "footer": ""}}

The last four are of review R02-25 (format 29). It changes no result: out of the fingerprint of the model (``results_independent``, decision 5). The section appeared
in format version 15 (``fileformat``).
"""

from __future__ import annotations

from typing import Any

from ogr_suprablock.core.messages import TYPE_NAMES, FieldError, Term
from ogr_suprablock.core.project.sections import (
    _type_name,
    expect_bool,
    expect_choice,
    expect_object,
    expect_text,
    expect_whole,
    register,
)
from ogr_suprablock.core.report.model import (
    LANGUAGES,
    PAGE_SIZES,
    SECTIONS,
    STYLES,
    Comment,
    Image,
    ReportOptions,
    ViewPage,
    check_report,
)

_KEYS = ("sections", "comments", "style", "cover_image", "header", "footer", "watermark", "page_breaks", "page_size",
         "table_rows", "language", "images", "accent", "font", "view_page")


class ReportSection:
    key = "report"
    since = 15
    #: it changes no result: out of the fingerprint of the model (decision 5)
    results_independent = True

    def default(self) -> ReportOptions:
        return ReportOptions()

    def read(self, data: Any, path: str) -> ReportOptions:
        given = expect_object(data, path, _KEYS)
        shown = expect_object(given["sections"], f"{path}.sections", SECTIONS)
        comments = given["comments"]
        if not isinstance(comments, list):
            raise FieldError("field.type", f"{path}.comments", expected=Term(TYPE_NAMES[list]),
                             found=_type_name(comments))
        read_comments = []
        for index, item in enumerate(comments):
            item = expect_object(item, f"{path}.comments[{index}]", ("after", "text"))
            read_comments.append(Comment(expect_choice(item["after"], f"{path}.comments[{index}].after", SECTIONS),
                                         expect_text(item["text"], f"{path}.comments[{index}].text")))
        images = given["images"]  # review R02-25, RF-3
        if not isinstance(images, list):
            raise FieldError("field.type", f"{path}.images", expected=Term(TYPE_NAMES[list]), found=_type_name(images))
        read_images = []
        for index, item in enumerate(images):
            at = f"{path}.images[{index}]"
            item = expect_object(item, at, ("after", "name", "caption", "data"))
            read_images.append(Image(expect_choice(item["after"], f"{at}.after", SECTIONS),
                                     *(expect_text(item[k], f"{at}.{k}") for k in ("name", "caption", "data"))))
        at = f"{path}.view_page"  # RF-5
        page = expect_object(given["view_page"], at, ("header", "own_footer", "footer"))
        options = ReportOptions(
            images=tuple(read_images), accent=expect_text(given["accent"], f"{path}.accent"),
            font=expect_text(given["font"], f"{path}.font"),
            view_page=ViewPage(expect_text(page["header"], f"{at}.header"),
                               expect_bool(page["own_footer"], f"{at}.own_footer"),
                               expect_text(page["footer"], f"{at}.footer")),
            sections={key: expect_bool(shown[key], f"{path}.sections.{key}") for key in SECTIONS},
            comments=tuple(read_comments),
            style=expect_choice(given["style"], f"{path}.style", STYLES),
            cover_image=expect_bool(given["cover_image"], f"{path}.cover_image"),
            header=expect_text(given["header"], f"{path}.header"),
            footer=expect_bool(given["footer"], f"{path}.footer"),
            watermark=expect_text(given["watermark"], f"{path}.watermark"),
            page_breaks=expect_bool(given["page_breaks"], f"{path}.page_breaks"),
            page_size=expect_choice(given["page_size"], f"{path}.page_size", PAGE_SIZES),
            table_rows=expect_whole(given["table_rows"], f"{path}.table_rows"),
            language=expect_choice(given["language"], f"{path}.language", LANGUAGES))
        check_report(options, path)
        return options

    def write(self, value: ReportOptions) -> dict:
        return {"sections": {key: bool(value.sections[key]) for key in SECTIONS},
                "comments": [{"after": c.after, "text": c.text} for c in value.comments],
                "style": value.style, "cover_image": bool(value.cover_image), "header": value.header,
                "footer": bool(value.footer), "watermark": value.watermark, "page_breaks": bool(value.page_breaks),
                "page_size": value.page_size, "table_rows": int(value.table_rows), "language": value.language,
                "images": [{"after": i.after, "name": i.name, "caption": i.caption, "data": i.data}
                           for i in value.images],
                "accent": value.accent, "font": value.font,
                "view_page": {"header": value.view_page.header, "own_footer": bool(value.view_page.own_footer),
                              "footer": value.view_page.footer}}

    def fingerprint_data(self, value: ReportOptions) -> dict:
        return {}


REPORT = ReportSection()
register(REPORT)
