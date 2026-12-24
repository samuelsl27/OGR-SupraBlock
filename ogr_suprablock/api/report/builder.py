# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The report of a project as one HTML document (spec 016, RF-2 to RF-8, RF-10; plan, «El informe es HTML hecho en la
API»).

The sections in the order of :data:`ogr_suprablock.core.report.model.SECTIONS`, each shown when its box is ticked and
it has data (decision 6), with an anchor the table of contents points at; the pictures and the comments of the user
after their section; the figures the window took (it gives their PNG). The table of contents can carry the page of each section:
the window lays the document out once, finds the pages and builds it again with them (``pages``).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Mapping, Sequence

from ogr_suprablock.api.report import html, inputs, results
from ogr_suprablock.api.report.context import Context, Translate, same
from ogr_suprablock.api.report.texts import FRAME, SECTION_TITLES, SUMMARY_LABELS
from ogr_suprablock.core.report.model import FRAME_SECTIONS, SECTIONS
from ogr_suprablock.core.summary.model import created_date


@dataclass(frozen=True)
class Figure:
    """A picture of a view or a chart taken by the window, with its caption."""

    caption: str
    png: bytes


#: the content sections and what writes each (None: the builder itself)
_WRITERS: dict[str, Callable] = {
    "project_settings": inputs.project_settings, "slope": inputs.slope,
    "joint_orientations": inputs.joint_orientations, "joint_properties": inputs.joint_properties,
    "water": inputs.water, "loads": inputs.loads, "bolt_properties": inputs.bolt_properties,
    "bolt_patterns": inputs.bolt_patterns, "spot_bolts": inputs.spot_bolts, "shotcrete": inputs.shotcrete,
    "results_summary": results.results_summary, "block_table": results.block_table,
}


def _date(text: str) -> str:
    """A date written the same in every language (ISO 8601, to the minute)."""

    found = created_date(text) if isinstance(text, str) else text
    return found.strftime("%Y-%m-%d %H:%M") if found else ""


def project_title(ctx: Context) -> str:
    """The title of the project: the summary's, else the name of its file, else «Project N» (RF-2)."""

    summary = ctx.project.section("summary")
    if summary.title.strip():
        return summary.title.strip()
    path = ctx.document.path
    if path is not None:
        return path.stem
    return ctx.t(FRAME["untitled"]).format(number=ctx.project_id.lstrip("p"))


def footer_text(ctx: Context, today: datetime | None = None) -> str:
    """What the foot of each page says (RF-2): title, author, company and date, those given."""

    summary = ctx.project.section("summary")
    when = _date(summary.created) or _date(today or datetime.now())
    parts = [project_title(ctx), summary.author.strip(), summary.company.strip(), when]
    return " · ".join(p for p in parts if p)


def _summary_section(ctx: Context) -> str:
    summary = ctx.project.section("summary")
    t = ctx.t
    rows = [(t(SUMMARY_LABELS["title"]), project_title(ctx)), (t(SUMMARY_LABELS["analysis"]), summary.analysis),
            (t(SUMMARY_LABELS["author"]), summary.author), (t(SUMMARY_LABELS["company"]), summary.company),
            (t(SUMMARY_LABELS["created"]), _date(summary.created) or "—")]
    comments = [c for c in summary.comments if c.strip()]
    if comments:
        rows.append((t(SUMMARY_LABELS["comments"]), "\n".join(comments)))
    return html.pairs(rows)


def _cover(ctx: Context, cover_png: bytes | None, today: datetime) -> str:
    from ogr_suprablock.core.project.compute import versions

    summary = ctx.project.section("summary")
    options = ctx.project.section("report")
    t = ctx.t
    program, core = versions()
    out = [html.paragraph(project_title(ctx), "cover-title"), html.paragraph(t(FRAME["report"]), "cover")]
    if summary.analysis.strip():
        out.append(html.paragraph(summary.analysis.strip(), "cover"))
    if cover_png and options.cover_image:
        out.append(html.image(cover_png, width=560))
    for text in (summary.author.strip(), summary.company.strip()):
        if text:
            out.append(html.paragraph(text, "cover"))
    when = _date(summary.created)
    out.append(html.paragraph(t(FRAME["created_on"]).format(date=when) if when
                              else t(FRAME["printed_on"]).format(date=_date(today)), "cover"))
    out.append(html.paragraph(t(FRAME["version"]).format(program=program, core=core), "cover"))
    return "".join(out)


def build(workspace, project_id: str, translate: Translate | None = None, language: str = "en",
          figures: Sequence[Figure] = (), cover_png: bytes | None = None, viewed: Mapping | None = None,
          pages: Mapping[str, int] | None = None, progress: Callable | None = None,
          today: datetime | None = None) -> dict:
    """The report of the project ``project_id`` of ``workspace``: ``html`` (the document), ``title``, ``footer`` (the
    text of the foot of the pages), ``sections`` (those in it, in order: key, title, anchor), ``hidden`` (those ticked
    that hide themselves for want of data) and ``language``. ``translate`` gives the texts in the language of the
    report (English without it); ``viewed`` the block in view of each failure (the critical one by default);
    ``progress(done, total)`` is told after each section (and may raise to cancel: ``ogr_ui.background``)."""

    ctx = Context(workspace, project_id, translate or same, language)
    options = ctx.project.section("report")
    today = today or datetime.now()
    t = ctx.t
    content: list[tuple[str, str, str]] = []  # key, title, body
    hidden: list[str] = []
    wanted = [k for k in SECTIONS if k not in FRAME_SECTIONS and options.shown(k)]
    total = len(wanted) + 1
    for done, key in enumerate(wanted, start=1):
        if key == "project_summary":
            body = _summary_section(ctx)
        elif key == "block_data":
            body = results.block_data(ctx, viewed)
        elif key == "figures":
            body = "".join(html.image(f.png, t(FRAME["figure"]).format(number=i, caption=f.caption))
                           for i, f in enumerate(figures, start=1)) or None
        else:
            body = _WRITERS[key](ctx)
        if body:
            content.append((key, t(SECTION_TITLES[key]), body))
        else:
            hidden.append(key)
        if progress is not None:
            progress(done, total)
    # what the user puts after a section: the pictures (review R02-25, RF-3) and the comments
    added: dict[str, str] = {}
    for image in options.images:
        added[image.after] = added.get(image.after, "") + html.picture(image.raw(), image.caption.strip())
    for comment in options.comments:
        if comment.text.strip():
            added[comment.after] = added.get(comment.after, "") + html.paragraph(comment.text.strip(), "comment")
    title = project_title(ctx)
    parts = []
    first = True  # nothing is on the page yet: no break before the first thing written
    if options.shown("cover"):
        parts.append(_cover(ctx, cover_png, today))
        parts.append(added.get("cover", ""))
        first = False
    if options.shown("toc") and content:
        parts.append(html.heading(1, t(SECTION_TITLES["toc"]), "toc", page_break=not first))
        rows = []
        for key, name, _body in content:
            page = str(pages[key]) if pages and key in pages else ""
            rows.append(f'<tr><td><a href="#{html.anchor(key)}">{html.esc(name)}</a></td>'
                        f'<td align="right" width="12%">{html.esc(page)}</td></tr>')
        parts.append(f'<table width="{html.TABLE_WIDTH}" cellspacing="0" cellpadding="2" class="toc">' + "".join(rows) + "</table>")
        parts.append(added.get("toc", ""))
        first = False
    if options.shown("title"):
        parts.append(html.heading(1, title, "title", page_break=not first))
        analysis = ctx.project.section("summary").analysis.strip()
        if analysis:
            parts.append(html.paragraph(analysis))
        parts.append(added.get("title", ""))
        first = False
    for index, (key, name, body) in enumerate(content):
        brk = not first and (options.page_breaks or (index == 0 and not options.shown("title")))
        parts.append(html.heading(1, name, key, page_break=brk))
        parts.append(body)
        parts.append(added.get(key, ""))
        first = False
    if not content and not parts:
        parts.append(html.paragraph(t(FRAME["no_data"])))
    if progress is not None:
        progress(total, total)
    document = html.document(title, "\n".join(p for p in parts if p), options.style, language,
                             options.accent, options.font)
    return {"html": document, "title": title, "footer": footer_text(ctx, today), "header": options.header or title,
            "language": language,
            "sections": [{"key": k, "title": n, "anchor": html.anchor(k)} for k, n, _b in content],
            "hidden": hidden}
