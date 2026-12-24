# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The options of the report (spec 016, RF-4, RF-8, RF-10, RF-18; plan, «Modelo de datos»).

Which sections are shown (the reference shows each with a box, «Section Visibility»), the comments of the user (each
after a section), the style, the picture of the cover, the text of the header, the footer with the summary and the
page, the watermark, a page break before each section, the size of the page, the rows of the table of blocks and the
language of the report («» the language of the window). The pictures of the views are taken when the report is made
and are not kept (decision 3).

With review R02-25: the user's own pictures, each after a section (RF-3; kept in the project, so that it can be moved
to another computer), the colour of the titles and the font («» those of the style, RF-3c), and the header and the
footer of a printed view (RF-5).
"""

from __future__ import annotations

import base64
import binascii
import re
import struct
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
#: the largest picture of the user, in bytes (review R02-25, RF-3b): the project keeps it, a third longer as text
MOST_IMAGE_BYTES = 10_000_000
#: a colour as «#rrggbb», and the names of font taken: they go into the style of the page, where a quote or a brace
#: would end it (review R02-25, RF-3c)
_COLOUR = re.compile(r"#[0-9a-fA-F]{6}\Z")
_FONT = re.compile(r"[^\W_][\w .+&-]{0,79}\Z")
DEFAULT_TABLE_ROWS, MOST_TABLE_ROWS = 50, 10_000


@dataclass(frozen=True)
class Comment:
    """A comment of the user, put after the section ``after``."""

    after: str
    text: str


def font_taken(name: str) -> bool:
    """Whether ``name`` is a name of font the report takes (review R02-25, RF-3c)."""

    return bool(_FONT.match(name))


def image_size(data: bytes) -> tuple[str, int, int] | None:
    """The type («png», «jpeg») and the size in pixels of a picture from its own header (PNG: ISO/IEC 15948, chunk
    IHDR; JPEG: ISO/IEC 10918-1, the frame marker SOFn); None when it is neither or it is cut before it."""

    if data[:8] == b"\x89PNG\r\n\x1a\n":
        if len(data) < 24 or data[12:16] != b"IHDR":
            return None
        width, height = struct.unpack(">II", data[16:24])
        return ("png", width, height) if width and height else None
    if data[:3] != b"\xff\xd8\xff":
        return None
    at = 2
    while at + 9 <= len(data):
        if data[at] != 0xFF:
            return None
        marker = data[at + 1]
        if marker == 0xFF:  # a fill byte
            at += 1
            continue
        if marker == 0x01 or 0xD0 <= marker <= 0xD8:  # markers without length
            at += 2
            continue
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[at + 5:at + 9])
            return ("jpeg", width, height) if width and height else None
        at += 2 + struct.unpack(">H", data[at + 2:at + 4])[0]
    return None


@dataclass(frozen=True)
class Image:
    """A picture of the user, put after the section ``after`` (review R02-25, RF-3): the name of its file, its caption
    and its bytes in base64 (RFC 4648), as the project keeps them."""

    after: str
    name: str
    caption: str
    data: str

    def raw(self) -> bytes:
        return base64.b64decode(self.data)


@dataclass(frozen=True)
class ViewPage:
    """The header and the footer of a printed view (review R02-25, RF-5): the summary of the project at the foot, or
    with ``own_footer`` the text given (empty, none)."""

    header: str = ""
    own_footer: bool = False
    footer: str = ""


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
    images: tuple[Image, ...] = ()
    accent: str = ""
    font: str = ""
    view_page: ViewPage = field(default_factory=ViewPage)

    def __post_init__(self) -> None:
        object.__setattr__(self, "sections", MappingProxyType(dict(self.sections)))
        object.__setattr__(self, "comments", tuple(self.comments))
        object.__setattr__(self, "images", tuple(self.images))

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
    for index, image in enumerate(options.images):
        check_image(image, f"{path}.images[{index}]")
    if options.accent and not _COLOUR.match(options.accent):
        raise FieldError("report.colour", f"{path}.accent", found=options.accent)
    if options.font and not font_taken(options.font):
        raise FieldError("report.font", f"{path}.font", found=options.font)
    for name, allowed in (("style", STYLES), ("page_size", PAGE_SIZES), ("language", LANGUAGES)):
        found = getattr(options, name)
        if found not in allowed:
            raise FieldError("field.choice", f"{path}.{name}", found=found, allowed=", ".join(allowed))
    if not (1 <= options.table_rows <= MOST_TABLE_ROWS):
        raise FieldError("field.between", f"{path}.table_rows", low=1, high=MOST_TABLE_ROWS, found=options.table_rows)


def check_image(image: Image, path: str) -> None:
    """RF-3b of review R02-25: after a known section, a whole PNG or JPEG of up to 10 MB."""

    if image.after not in SECTIONS:
        raise FieldError("field.choice", f"{path}.after", found=image.after, allowed=", ".join(SECTIONS))
    # the length of the text first: a huge one is not decoded
    if len(image.data) > MOST_IMAGE_BYTES * 4 // 3 + 4:
        raise FieldError("report.image_too_big", f"{path}.data", name=image.name, most=MOST_IMAGE_BYTES // 1_000_000)
    try:
        raw = base64.b64decode(image.data, validate=True)
    except (binascii.Error, ValueError) as error:
        raise FieldError("report.image_unknown", f"{path}.data", name=image.name) from error
    if image_size(raw) is None:
        raise FieldError("report.image_unknown", f"{path}.data", name=image.name)
