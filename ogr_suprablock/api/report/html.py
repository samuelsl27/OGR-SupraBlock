# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The pieces of HTML of the report (spec 016, RF-8, RF-9; plan, «El informe es HTML hecho en la API»).

Plain HTML 4 with a little CSS, what a browser shows and what Qt's ``QTextDocument`` lays out (it knows tables, anchors,
``page-break-before``, ``data:`` images and a subset of CSS): the same document gives the PDF, the printing and the HTML
file (as the report of OGR Data). Every text is escaped; images go inside as ``data:image/png;base64``.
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


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def css(style: str) -> str:
    """The style sheet of the report in ``style`` («sans» or «serif»)."""

    font = FONTS.get(style, FONTS["sans"])
    return (f"body {{ font-family: {font}; font-size: 10pt; color: #000000; }}\n"
            f"h1 {{ font-size: 16pt; color: {ACCENT}; margin-top: 14pt; margin-bottom: 6pt; }}\n"
            f"h2 {{ font-size: 12.5pt; color: {ACCENT}; margin-top: 10pt; margin-bottom: 4pt; }}\n"
            f"h3 {{ font-size: 11pt; color: #000000; margin-top: 8pt; margin-bottom: 3pt; }}\n"
            f"table {{ border-collapse: collapse; margin-bottom: 6pt; }}\n"
            f"th {{ background-color: {SHADE}; text-align: left; font-weight: bold; }}\n"
            f"td, th {{ border: 1px solid {RULE}; padding: 2pt 5pt; }}\n"
            f"td.number {{ text-align: right; }}\n"
            f"p.note {{ color: #555555; font-size: 9pt; }}\n"
            f"p.warning {{ color: #8a1c1c; }}\n"
            f"p.cover {{ text-align: center; font-size: 12pt; }}\n"
            f"p.cover-title {{ text-align: center; font-size: 24pt; font-weight: bold; color: {ACCENT}; }}\n"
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


def pairs(rows: Sequence[tuple[str, str]], shaded_rows: Sequence[int] = ()) -> str:
    """A table of (name, value) rows; ``shaded_rows`` are the indices of the rows that head a group."""

    if not rows:
        return ""
    out = ['<table width="100%" cellspacing="0" cellpadding="3">']
    for index, (name, value) in enumerate(rows):
        if index in shaded_rows:
            out.append(f'<tr><th colspan="2">{esc(name)}</th></tr>')
        else:
            out.append(f'<tr><td width="55%">{esc(name)}</td><td>{esc(value)}</td></tr>')
    out.append("</table>")
    return "".join(out)


def grid(header: Sequence[str], rows: Sequence[Sequence[str]], numbers: Sequence[int] = ()) -> str:
    """A table with a header row (repeated on each page: ``thead``); the columns in ``numbers`` aligned right."""

    if not header:
        return ""
    # a wide table (the blocks of a toppling joint: 14 columns) in a smaller type, so that its words are not cut
    small = ' style="font-size: 7pt"' if len(header) > 10 else ""
    out = ['<table width="100%" cellspacing="0" cellpadding="2"><thead><tr>']
    out.extend(f"<th{small}>{esc(h)}</th>" for h in header)
    out.append("</tr></thead><tbody>")
    for row in rows:
        out.append("<tr>" + "".join(
            f'<td class="number" align="right"{small}>{esc(c)}</td>' if i in numbers else f"<td{small}>{esc(c)}</td>"
            for i, c in enumerate(row)) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def image(png: bytes, caption: str = "", width: int = 620) -> str:
    """A picture inside the document, with its caption."""

    data = base64.b64encode(png).decode("ascii")
    text = paragraph(caption, "caption") if caption else ""
    return f'<p align="center"><img src="data:image/png;base64,{data}" width="{width}"></p>{text}'


def document(title: str, body: str, style: str, language: str) -> str:
    return (f'<!DOCTYPE html>\n<html lang="{esc(language)}"><head><meta charset="utf-8">'
            f"<title>{esc(title)}</title><style>\n{css(style)}</style></head>\n<body>\n{body}\n</body></html>\n")
