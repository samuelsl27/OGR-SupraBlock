# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The pieces of HTML of the report (spec 016, RF-8, RF-9; plan, «El informe es HTML hecho en la API»).

Plain HTML 4 with a little CSS, what a browser shows and what Qt's ``QTextDocument`` lays out (it knows tables, anchors,
``page-break-before``, ``data:`` images and a subset of CSS): the same document gives the PDF, the printing and the HTML
file (as the report of OGR Data). Every text is escaped; images go inside as ``data:image/png;base64``.

A table wider than the page is split by its columns (review R01-10, RF-2): each part repeats the first column and fits
the width of the page, measured with the advance of the characters of a sans serif (:func:`text_width`) and checked
by the tests with Qt's own layout of the pages.
"""

from __future__ import annotations

import base64
import html
from typing import Sequence

#: the fonts of each style (RF-8), from the most to the least wanted; any machine has the last
FONTS = {"sans": "'Segoe UI', Arial, 'DejaVu Sans', sans-serif",
         "serif": "Cambria, 'Times New Roman', 'DejaVu Serif', serif"}
ACCENT = "#1f4e79"
RULE = "#9db3c8"
SHADE = "#e8eef4"
#: how much of white the rules and the shade of the headers have over a colour of the user (review R02-25, RF-3c): what
#: RULE and SHADE have over ACCENT
RULE_WHITE, SHADE_WHITE = 0.57, 0.90
#: the most a picture of the user takes, in CSS pixels: the width of the figures, and the height of a page of letter
#: size less a line for its caption (review R02-25, RF-3)
IMAGE_WIDTH, IMAGE_HEIGHT = 620, 780
#: how much less of the page a table is given with a font of the user, which may be wider than Arial (Verdana, a
#: monospaced one; review R02-25, RF-3c)
OWN_FONT_MARGIN = 1.3
#: the width of the paper and its margin at each side (the pages of the window lay it out so: ``gui.report.pages``)
PAPER_WIDTH_MM = {"a4": 210.0, "letter": 215.9}
MARGIN_MM = 15.0
#: the width of a table
TABLE_WIDTH = "100%"
#: the size of the type of a table of more than ``SMALL_FROM`` columns, and of the others (the body's)
SMALL_TYPE, BODY_TYPE, SMALL_FROM = 8.0, 10.0, 6
#: what a column adds to its text: the padding of its cells (5 pt at each side) and its rules
CELL_PADDING_PT = 12.0
#: how much wider than the advances of Arial a text is taken to be: the serif style, other fonts, kerning
WIDTH_MARGIN = 1.12


def content_width_pt(page_size: str) -> float:
    """The width a table may take on a page of ``page_size`` (a4, letter), in points."""

    paper = PAPER_WIDTH_MM.get(page_size, PAPER_WIDTH_MM["a4"])
    return (paper - 2.0 * MARGIN_MM) / 25.4 * 72.0 * float(TABLE_WIDTH.rstrip("%")) / 100.0


def _advance(character: str) -> float:
    """The advance of ``character`` in em, as Arial's (the widest of its kind; Adobe's metrics of Helvetica/Arial)."""

    if character.isdigit():
        return 0.556
    if character in "ijl":
        return 0.222
    if character in " .,:;!|'·/ft":
        return 0.278
    if character in "-()[]r²³°":
        return 0.4
    if character in "mM%W@":
        return 0.944
    if character in "—…":
        return 1.0
    if character.isupper() or character == "w":
        return 0.722
    if character.islower():
        return 0.556
    return 0.611  # signs, Greek letters, quotes


def text_width(text: str, size: float, bold: bool = False) -> float:
    """The width of ``text`` in points at ``size`` points, a little more than it takes (:data:`WIDTH_MARGIN`)."""

    return sum(_advance(c) for c in text) * size * (1.08 if bold else 1.0) * WIDTH_MARGIN


def column_widths(header: Sequence[str], rows: Sequence[Sequence[str]], numbers: Sequence[int] = (),
                  size: float = BODY_TYPE) -> list[float]:
    """The least width of each column, in points: the longest word of its header (bold) and of its texts, a number
    whole (it is never broken), and the padding of the cell."""

    out = []
    for index, title in enumerate(header):
        words = [text_width(w, size, True) for w in str(title).split()] or [0.0]
        for row in rows:
            cell = str(row[index]) if index < len(row) else ""
            if index in numbers:
                words.append(text_width(cell, size))
            else:
                words.extend(text_width(w, size) for w in cell.split())
        out.append(max(words) + CELL_PADDING_PT)
    return out


def split_columns(widths: Sequence[float], budget: float, keep: int = 1) -> list[list[int]]:
    """The columns of each part of a table whose ``widths`` do not fit in ``budget``: the first ``keep`` columns in
    every part, the others in order, as many in each part as fit (a column that does not fit alone gets a part of its
    own)."""

    head = list(range(min(keep, len(widths))))
    used0 = sum(widths[i] for i in head)
    parts, current, used = [], list(head), used0
    for index in range(len(head), len(widths)):
        if len(current) > len(head) and used + widths[index] > budget:
            parts.append(current)
            current, used = list(head), used0
        current.append(index)
        used += widths[index]
    parts.append(current)
    return parts


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def colours(accent: str = "") -> tuple[str, str, str]:
    """The colour of the titles, of the rules and of the headers of the tables: those of the program, or ``accent``
    («#rrggbb») and two lighter ones of it (review R02-25, RF-3c)."""

    if not accent:
        return ACCENT, RULE, SHADE
    parts = [int(accent[i:i + 2], 16) for i in (1, 3, 5)]

    def lighter(white: float) -> str:
        return "#" + "".join(f"{round(p + (255 - p) * white):02x}" for p in parts)

    return accent, lighter(RULE_WHITE), lighter(SHADE_WHITE)


def families(style: str, font: str = "") -> str:
    """The families of the text: ``font``, the one of the user, before those of ``style`` (review R02-25, RF-3c)."""

    found = FONTS.get(style, FONTS["sans"])
    return f"'{font}', {found}" if font else found


def css(style: str, accent: str = "", font: str = "") -> str:
    """The style sheet of the report in ``style`` («sans» or «serif»), with the colour and the font of the user. The padding of the cells is in CSS pixels (1/96
    in), the unit Qt's ``QTextDocument`` takes for it (a padding in points it ignores, and the numbers of two columns
    touched: R01-10, RF-2); a browser reads them the same."""

    font = families(style, font)
    title, rule, shade = colours(accent)
    return (f"body {{ font-family: {font}; font-size: 10pt; color: #000000; }}\n"
            f"h1 {{ font-size: 16pt; color: {title}; margin-top: 14pt; margin-bottom: 6pt; }}\n"
            f"h2 {{ font-size: 12.5pt; color: {title}; margin-top: 10pt; margin-bottom: 4pt; }}\n"
            f"h3 {{ font-size: 11pt; color: #000000; margin-top: 8pt; margin-bottom: 3pt; }}\n"
            f"h4 {{ font-size: 9pt; font-weight: normal; color: #555555; margin-top: 4pt; margin-bottom: 2pt; }}\n"
            f"table {{ border-collapse: collapse; margin-bottom: 6pt; }}\n"
            f"th {{ background-color: {shade}; text-align: left; font-weight: bold; }}\n"
            f"td, th {{ border: 1px solid {rule}; padding: 1px 6px; }}\n"
            f"td.number {{ text-align: right; }}\n"
            # R01-10, RF-2: the type of a wide table by a class (a style on each cell took the rules and the padding)
            f"td.small, th.small {{ font-size: {SMALL_TYPE:g}pt; }}\n"
            f"p.note {{ color: #555555; font-size: 9pt; }}\n"
            f"p.warning {{ color: #8a1c1c; }}\n"
            f"p.cover {{ text-align: center; font-size: 12pt; }}\n"
            f"p.cover-title {{ text-align: center; font-size: 24pt; font-weight: bold; color: {title}; }}\n"
            f"p.caption {{ text-align: center; font-size: 9pt; color: #333333; }}\n"
            f"p.comment {{ background-color: #fff8dc; padding: 4pt; }}\n")


def anchor(key: str) -> str:
    return f"sec-{key}"


def heading(level: int, text: str, key: str | None = None, page_break: bool = False) -> str:
    style = ' style="page-break-before: always"' if page_break else ""
    name = f'<a name="{anchor(key)}"></a>' if key else ""
    return f"<h{level}{style}>{name}{esc(text)}</h{level}>"


def paragraph(text: str, kind: str = "") -> str:
    klass = f' class="{kind}"' if kind else ""
    return f"<p{klass}>{esc(text)}</p>"


def _pair_table(rows: Sequence[tuple[str, str]]) -> str:
    out = [f'<table width="{TABLE_WIDTH}" cellspacing="0" cellpadding="3">']
    out.extend(f'<tr><td width="55%">{esc(name)}</td><td>{esc(value)}</td></tr>' for name, value in rows)
    out.append("</table>")
    return "".join(out)


def pairs(rows: Sequence[tuple[str, str]], shaded_rows: Sequence[int] = ()) -> str:
    """A table of (name, value) rows; ``shaded_rows`` are the indices of the rows that name a group: each group is a
    heading (h3) with a table of its rows, so that the pages keep the name of a group with its rows (R01-10, RF-4:
    a shaded row inside one table was left alone at the foot of a page, «Rock»)."""

    if not rows:
        return ""
    out, current = [], []
    for index, row in enumerate(rows):
        if index in shaded_rows:
            if current:
                out.append(_pair_table(current))
                current = []
            out.append(heading(3, row[0]))
        else:
            current.append(row)
    if current:
        out.append(_pair_table(current))
    return "".join(out)


def grid(header: Sequence[str], rows: Sequence[Sequence[str]], numbers: Sequence[int] = (), width: float | None = None,
         part: str = "Part {part} of {parts}") -> str:
    """A table with a header row (repeated on each page: ``thead``); the columns in ``numbers`` aligned right. With
    ``width`` (points), a table that does not fit is split by its columns, each part with the first column and a
    small heading before it, ``part`` (R01-10, RF-2)."""

    if not header:
        return ""
    small = len(header) > SMALL_FROM
    size = SMALL_TYPE if small else BODY_TYPE
    head = ' class="small"' if small else ""
    numeric = ' class="number small"' if small else ' class="number"'
    text = ' class="small"' if small else ""
    parts = [list(range(len(header)))]
    if width is not None:
        parts = split_columns(column_widths(header, rows, numbers, size), width)
    out = []
    for number, columns in enumerate(parts, start=1):
        if len(parts) > 1:
            # a heading of its own, so that the pages keep it with its part (R01-10, RF-4)
            out.append(heading(4, part.format(part=number, parts=len(parts))))
        out.append(f'<table width="{TABLE_WIDTH}" cellspacing="0" cellpadding="2"><thead><tr>')
        out.extend(f"<th{head}>{esc(header[i])}</th>" for i in columns)
        out.append("</tr></thead><tbody>")
        for row in rows:
            cells = []
            for i in columns:
                cell = row[i] if i < len(row) else ""
                cells.append(f'<td{numeric} align="right">{esc(cell)}</td>' if i in numbers
                             else f"<td{text}>{esc(cell)}</td>")
            out.append("<tr>" + "".join(cells) + "</tr>")
        out.append("</tbody></table>")
    return "".join(out)


def image(png: bytes, caption: str = "", width: int = 620) -> str:
    """A picture inside the document, with its caption."""

    data = base64.b64encode(png).decode("ascii")
    text = paragraph(caption, "caption") if caption else ""
    return f'<p align="center"><img src="data:image/png;base64,{data}" width="{width}"></p>{text}'


def picture(raw: bytes, caption: str = "") -> str:
    """A picture of the user (PNG or JPEG) at its size, a CSS pixel each of its own, or smaller when it does not fit in
    the page; never bigger (review R02-25, RF-3)."""

    from ogr_suprablock.core.report.model import image_size

    kind, width, height = image_size(raw)
    scale = min(1.0, IMAGE_WIDTH / width, IMAGE_HEIGHT / height)
    data = base64.b64encode(raw).decode("ascii")
    text = paragraph(caption, "caption") if caption else ""
    return (f'<p align="center"><img src="data:image/{kind};base64,{data}" width="{max(1, round(width * scale))}" '
            f'height="{max(1, round(height * scale))}"></p>{text}')


def document(title: str, body: str, style: str, language: str, accent: str = "", font: str = "") -> str:
    return (f'<!DOCTYPE html>\n<html lang="{esc(language)}"><head><meta charset="utf-8">'
            f"<title>{esc(title)}</title><style>\n{css(style, accent, font)}</style></head>\n<body>\n{body}\n</body></html>\n")
