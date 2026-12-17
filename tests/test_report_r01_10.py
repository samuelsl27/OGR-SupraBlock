# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Review R01-10 (spec 016, RF-19 to RF-23): the report of a probabilistic analysis gives its random variables, its
wide tables are split by columns without a word cut, it shows no internal code, a heading or the name of a group is
never left at the foot of a page, and the report window says it is preparing the report.

External criteria (rule 1): the random variables published with tutorial 5 of the reference program (not named:
rule 9; the record of its probabilistic step in the review), read back from the cells of the report; the K of Fisher from the
deviation θ, K = (81°/θ)² (Butler 1992); the layout of the pages measured by another engine, Qt's ``QTextDocument``
laid out as the PDF is (the lines of each cell, its width and the page of each block).
"""

from __future__ import annotations

import os
import re
from contextlib import contextmanager
from dataclasses import replace
from html.parser import HTMLParser
from pathlib import Path

from _gui import program, qapp
from _probabilistic import tutorial_5

from ogr_suprablock.api.ops import call
from ogr_suprablock.api.workspace import Workspace
from ogr_suprablock.core.probabilistic.distribution import Distribution
from ogr_suprablock.core.project.document import Document
from ogr_suprablock.core.project.model import default_project

#: the random variables of tutorial 5 as published, by the English name of their row: kind, mean, standard
#: deviation (None: the kind takes none), relative minimum and maximum
PUBLISHED = {
    "Slope face dip": ("normal", 70.0, 3.0, 9.0, 9.0),
    "Upper face dip": ("triangular", 5.0, None, 2.0, 2.0),
    "Joint property «Joint Property 1» · friction angle": ("lognormal", 40.0, 2.0, 2.0, 4.0),
    "Joint property «Joint Property 2» · cohesion": ("lognormal", 5.0, 1.0, 2.0, 3.0),
    "Joint property «Joint Property 2» · friction angle": ("lognormal", 32.0, 2.0, 2.0, 6.0),
}
#: tutorial 5: Fisher with its deviation θ, the joints 2 (65/220, θ 7°) and 4 (45/052, θ 4°)
PUBLISHED_FISHER = {"Joint 2 · dip and dip direction": (65.0, 220.0, 7.0),
                    "Joint 4 · dip and dip direction": (45.0, 52.0, 4.0)}
KIND_NAMES = {"Normal": "normal", "Triangular": "triangular", "Lognormal": "lognormal", "Uniform": "uniform",
              "Beta": "beta", "Exponential": "exponential", "Gamma": "gamma",
              "Uniforme": "uniform", "Exponencial": "exponential"}
NUMBER = re.compile(r"-?\d+(?:[.,]\d+)?")


# ------------------------------------------------------------ helpers


class _Tables(HTMLParser):
    """The headings, notes and tables of a report in order: ("h1"…"h4", text), ("p", text) and
    ("table", [[cell, …], …]); «h4» heads a part of a table split by its columns."""

    def __init__(self) -> None:
        super().__init__()
        self.items: list = []
        self._text: list[str] | None = None
        self._kind = ""
        self._rows: list | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag, attrs):
        if tag in ("h1", "h2", "h3", "h4", "p") and self._rows is None:
            self._kind, self._text = tag, []
        elif tag == "table":
            self._rows = []
        elif tag == "tr" and self._rows is not None:
            self._rows.append([])
        elif tag in ("td", "th") and self._rows is not None:
            self._cell = []

    def handle_endtag(self, tag):
        if tag in ("h1", "h2", "h3", "h4", "p") and self._text is not None and self._rows is None:
            self.items.append((self._kind, "".join(self._text).strip()))
            self._text = None
        elif tag in ("td", "th") and self._cell is not None:
            self._rows[-1].append("".join(self._cell).strip())
            self._cell = None
        elif tag == "table" and self._rows is not None:
            self.items.append(("table", self._rows))
            self._rows = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)
        elif self._text is not None:
            self._text.append(data)


def _items(text: str) -> list:
    parser = _Tables()
    parser.feed(text)
    return parser.items


def _table_after(text: str, heading: str) -> list[list[str]] | None:
    """The rows of the table under ``heading`` (its parts put together again: the first column of each part after
    the first is the one repeated), or None when the heading is not there."""

    items = _items(text)
    at = next((i for i, (kind, value) in enumerate(items) if kind.startswith("h") and value == heading), None)
    if at is None:
        return None
    rows: list[list[str]] | None = None
    for kind, value in items[at + 1:]:
        if kind in ("h1", "h2", "h3"):
            break
        if kind != "table":
            continue
        if rows is None:
            rows = [list(r) for r in value]
        else:
            assert len(value) == len(rows) and all(a[0] == b[0] for a, b in zip(rows, value)), value
            for row, part in zip(rows, value):
                row.extend(part[1:])
    return rows


def _numbers(cell: str) -> list[float]:
    return [float(n.replace(",", ".")) for n in NUMBER.findall(cell)]


def _computed(project):
    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(project))
    call(workspace, "compute", project_id=pid)
    return workspace, pid


def _report(workspace, pid, language: str = "en", **arguments) -> dict:
    translate = None
    if language != "en":
        from ogr_suprablock.gui.report.translate import report_translator

        translate = report_translator(language)
    return call(workspace, "report_html", project_id=pid, language=language, translate=translate, **arguments)


def _tutorial_5(samples: int = 20):
    """Tutorial 5 with its joint properties named as in its file («Joint Property 1» and «2»)."""

    project = tutorial_5(samples=samples)
    joints = project.section("joints")
    p1, p2 = joints.properties
    joints = replace(joints, properties=(replace(p1, name="Joint Property 1"), replace(p2, name="Joint Property 2")))
    return project.with_section("joints", joints)


def _tutorial_5_report(language: str = "en", **options):
    workspace, pid = _computed(_tutorial_5())
    if options:
        call(workspace, "report_options_set", project_id=pid, **options)
    return _report(workspace, pid, language), workspace, pid


# ------------------------------------------------------------ RF-1: the random variables


def _check_variables(rows, names=None):
    header, body = rows[0], rows[1:]
    assert len(header) == 8, header
    by_name = {r[0]: r for r in body}
    names = names or {n: n for n in list(PUBLISHED) + list(PUBLISHED_FISHER)}
    assert len(body) == len(PUBLISHED) + len(PUBLISHED_FISHER), [r[0] for r in body]
    for english, (kind, mean, std, low, high) in PUBLISHED.items():
        row = by_name[names[english]]
        assert KIND_NAMES[row[1]] == kind, row
        assert _numbers(row[2]) == [mean], row
        assert (_numbers(row[3]) or [None]) == [std], row
        assert _numbers(row[4]) == [low] and _numbers(row[5]) == [high], row
        assert _numbers(row[6]) == [round(mean - low, 2)] and _numbers(row[7]) == [round(mean + high, 2)], row
        # the model mounted again from the report: the distribution of the project
        yield english, Distribution(kind, std or 0.0, low, high)
    for english, (dip, direction, theta) in PUBLISHED_FISHER.items():
        row = by_name[names[english]]
        assert "Fisher" in row[1], row
        k = (81.0 / theta) ** 2  # Butler (1992)
        assert [round(n, 1) for n in _numbers(row[1])] == [round(theta, 1), round(k, 1)], row
        assert _numbers(row[2]) == [dip, direction], row
        assert all(not _numbers(cell) for cell in row[3:]), row


def test_the_report_gives_the_random_variables_of_tutorial_5_as_published():
    found, workspace, pid = _tutorial_5_report()
    rows = _table_after(found["html"], "Random Variables")
    assert rows is not None, "no table of the random variables"
    project = workspace.get(pid).project
    slope, joints = project.section("slope"), project.section("joints")
    model = {"Slope face dip": dict(slope.distributions)["face.dip"],
             "Upper face dip": dict(slope.distributions)["upper_face.dip"],
             "Joint property «Joint Property 1» · friction angle": dict(joints.properties[0].distributions)[
                 "friction_angle"],
             "Joint property «Joint Property 2» · cohesion": dict(joints.properties[1].distributions)["cohesion"],
             "Joint property «Joint Property 2» · friction angle": dict(joints.properties[1].distributions)[
                 "friction_angle"]}
    for name, distribution in _check_variables(rows):
        assert distribution == model[name], (name, distribution, model[name])
    assert _table_after(found["html"], "Correlations") is None  # tutorial 5 correlates nothing


def test_the_random_variables_in_spanish():
    found, _workspace, _pid = _tutorial_5_report("es")
    rows = _table_after(found["html"], "Variables aleatorias")
    assert rows is not None
    names = {"Slope face dip": "Buzamiento de la cara", "Upper face dip": "Buzamiento de la cara superior",
             "Joint property «Joint Property 1» · friction angle":
                 "Propiedad de junta «Joint Property 1» · ángulo de fricción",
             "Joint property «Joint Property 2» · cohesion": "Propiedad de junta «Joint Property 2» · cohesión",
             "Joint property «Joint Property 2» · friction angle":
                 "Propiedad de junta «Joint Property 2» · ángulo de fricción",
             "Joint 2 · dip and dip direction": "Junta 2 · buzamiento y dirección de buzamiento",
             "Joint 4 · dip and dip direction": "Junta 4 · buzamiento y dirección de buzamiento"}
    list(_check_variables(rows, names))


def test_a_correlation_applied_is_in_the_report_and_one_not_applied_is_not():
    project = _tutorial_5()
    joints = project.section("joints")
    p1, p2 = joints.properties
    # property 2: c and φ random, correlated; property 1: only φ random, so its correlation does not apply
    joints = replace(joints, properties=(replace(p1, correlate=True, correlation=-0.8),
                                         replace(p2, correlate=True, correlation=-0.5)))
    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(project.with_section("joints", joints)))
    rows = _table_after(_report(workspace, pid)["html"], "Correlations")
    assert rows is not None and len(rows) == 2, rows
    assert rows[1][:2] == ["Joint property «Joint Property 2» · cohesion",
                           "Joint property «Joint Property 2» · friction angle"], rows
    assert _numbers(rows[1][2]) == [-0.5], rows


def test_no_table_when_deterministic_a_note_without_variables_and_the_reason_of_a_bad_one():
    workspace = Workspace(auto_compute=False)
    pid = workspace.add(Document(default_project("metric_kpa")))
    text = _report(workspace, pid)["html"]
    assert "Random Variables" not in text
    project = default_project("metric_kpa")
    project = project.with_section("settings", replace(project.section("settings"), probabilistic=True))
    pid = workspace.add(Document(project))
    items = _items(_report(workspace, pid)["html"])
    at = items.index(("h3", "Random Variables"))
    assert items[at + 1][0] == "p" and "No datum has a distribution" in items[at + 1][1], items[at + 1]
    # a lognormal on the dip of the upper face, 0°: no distribution has that mean
    slope = project.section("slope")
    project = project.with_section("slope", replace(slope, distributions={
        "upper_face.dip": Distribution("lognormal", 1.0, 1.0, 1.0)}))
    pid = workspace.add(Document(project))
    text = _report(workspace, pid)["html"]
    found = re.search(r'<p class="warning">([^<]*Upper face dip[^<]*)</p>', text)
    assert found is not None, "the reason of the bad distribution is not said"


# ------------------------------------------------------------ RF-3: no internal code


CODES = (re.compile(r"\(B\d+\)"), re.compile(r"\bRF-\d+"), re.compile(r"\bR\d\d-\d+"),
         re.compile(r"\b[a-z]+_[a-z_]+\b"), re.compile(r"\b[a-z]+\.[a-z_]+\.?[a-z_]*\b"))


def _visible(text: str) -> str:
    text = re.sub(r"<style>.*?</style>", " ", text, flags=re.S)
    text = re.sub(r'src="data:[^"]*"', " ", text)
    return re.sub(r"<[^>]+>", " ", text)


def test_the_report_shows_no_internal_code():
    for language in ("en", "es"):
        found, _workspace, _pid = _tutorial_5_report(language)
        default = Workspace(auto_compute=True)
        pid = default.add(Document(default_project("metric_kpa")))
        call(default, "compute", project_id=pid)
        for text in (found["html"], _report(default, pid, language)["html"]):
            visible = _visible(text)
            for code in CODES:
                assert not code.search(visible), (language, code.pattern, code.findall(visible)[:5])


# ------------------------------------------------------------ RF-2 and RF-4: the pages


#: the fonts of the two styles of the report (``html.FONTS``) in the folder of fonts of Windows
WINDOWS_FONTS = ("segoeui.ttf", "segoeuib.ttf", "arial.ttf", "arialbd.ttf", "cambria.ttc", "cambriab.ttf",
                 "times.ttf", "timesbd.ttf")
#: their families: the report measures with them, whatever other fonts Qt has
REPORT_FAMILIES = {"Segoe UI", "Arial", "Cambria", "Times New Roman"}


@contextmanager
def _real_fonts():
    """Qt with the fonts of the system. Off screen on Windows Qt has none (``QFontDatabase.families()`` is empty) and
    measures every character as a box of one em: the widths would be no measure of the pages the window makes. The
    fonts the report asks for are added for the test from the folder of Windows and taken away after (rule 5). They are
    added whenever they are not there, not only when Qt has no font: a window opened before in the same process leaves
    the icon fonts in Qt, and the pages were measured with what Qt falls back on (a cell 41 px beyond the page in a
    run of the whole suite in one process, reported by OGR-CoreBlock with its v0.1.14)."""

    from PySide6.QtGui import QFontDatabase

    qapp()
    added = []
    if not REPORT_FAMILIES <= set(QFontDatabase.families()):
        folder = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        added = [QFontDatabase.addApplicationFont(str(folder / name)) for name in WINDOWS_FONTS
                 if (folder / name).exists()]
    try:
        assert QFontDatabase.families(), "no font to measure the pages with"
        yield
    finally:
        for index in added:
            if index >= 0:
                QFontDatabase.removeApplicationFont(index)


def _laid_out(found: dict, options):
    from ogr_suprablock.gui.report.pages import ReportPages

    qapp()
    pages = ReportPages(found, options)
    pages.document.documentLayout().documentSize()
    return pages


def _cell_problems(pages) -> list[str]:
    """What does not fit in the cells of the tables: the text of a cell beyond the page, a line longer than its cell,
    a word cut between two lines. (The frame of a table is no measure: Qt gives it moved right by the border and the
    padding of its cells, while it paints the table from the left margin.)"""

    from PySide6.QtGui import QTextCursor

    layout = pages.document.documentLayout()
    problems = []
    block = pages.document.begin()
    while block.isValid():
        table = QTextCursor(block).currentTable()
        if table is not None:
            right = layout.blockBoundingRect(block).right()
            if right > pages.width + 1.0:
                problems.append(f"a cell {right - pages.width:.0f} px beyond the page: {block.text()[:30]!r}")
            text = block.text()
            lines = block.layout()
            for index in range(lines.lineCount()):
                line = lines.lineAt(index)
                if line.naturalTextWidth() > line.width() + 0.5:
                    problems.append(f"a line longer than its cell: {text!r}")
                if index + 1 < lines.lineCount():
                    end = line.textStart() + line.textLength()
                    if 0 < end < len(text) and not text[end - 1].isspace() and not text[end].isspace() \
                            and text[end - 1] not in "-/·" and text[end - 1].isalnum() and text[end].isalnum():
                        problems.append(f"a word cut: {text!r} at {end}")
        block = block.next()
    return problems


def test_no_table_is_wider_than_the_page_nor_cuts_a_word():
    with _real_fonts():
        for language in ("en", "es"):
            for page_size in ("a4", "letter"):
                for style in ("sans", "serif"):
                    found, workspace, pid = _tutorial_5_report(language, page_size=page_size, style=style)
                    options = workspace.get(pid).project.section("report")
                    problems = _cell_problems(_laid_out(found, options))
                    assert problems == [], (language, page_size, style, problems[:6])
            default = Workspace(auto_compute=True)
            pid = default.add(Document(default_project("metric_kpa")))
            call(default, "compute", project_id=pid)
            found = _report(default, pid, language)
            assert _cell_problems(_laid_out(found, default.get(pid).project.section("report"))) == [], language


def test_the_table_of_blocks_is_split_in_parts_each_with_the_first_column():
    found, workspace, pid = _tutorial_5_report()
    columns = len(call(workspace, "results_table", project_id=pid, analysis="wedge")["columns"])
    items = _items(found["html"])
    at = items.index(("h2", "Wedge: table of blocks"))
    parts = []
    for kind, value in items[at + 1:]:
        if kind in ("h1", "h2", "h3"):
            break
        if kind == "table":
            parts.append(value)
    assert len(parts) >= 2, len(parts)
    assert all(part[0][0] == "ID" for part in parts)
    assert [r[0] for r in parts[0]] == [r[0] for r in parts[-1]]
    assert columns >= 15 and sum(len(part[0]) - 1 for part in parts) + 1 == columns  # each once, the ID in all
    assert any(kind == "h4" and value.startswith("Part 2 of") for kind, value in items[at:])


def test_the_columns_are_split_by_their_widths():
    from ogr_suprablock.api.report.html import split_columns

    widths = [30.0, 100.0, 120.0, 90.0, 200.0, 60.0, 700.0, 40.0]
    parts = split_columns(widths, 400.0)
    assert all(part[0] == 0 for part in parts)
    assert sorted(i for part in parts for i in part[1:]) == list(range(1, len(widths)))
    for part in parts:
        assert sum(widths[i] for i in part) <= 400.0 or len(part) == 2, part
    assert split_columns([30.0, 100.0, 120.0], 400.0) == [[0, 1, 2]]


def _heading_problems(pages) -> list[str]:
    """Each heading (h1–h4) and the first row of its content on the same page: the block after it or, when that is a
    table, the first block of its first row of data."""

    from PySide6.QtGui import QTextCursor

    layout = pages.document.documentLayout()
    problems = []
    block = pages.document.begin()
    while block.isValid():
        if block.blockFormat().headingLevel() > 0 and block.next().isValid():
            following = block.next()
            table = QTextCursor(following).currentTable()
            if table is not None:
                row = min(table.format().headerRowCount(), table.rows() - 1)
                following = table.cellAt(row, 0).firstCursorPosition().block()
            top = layout.blockBoundingRect(block).top()
            after = layout.blockBoundingRect(following)
            if int((top + 0.5) // pages.body) != int((after.bottom() - 1.0) // pages.body):
                problems.append(f"{block.text()!r} alone at the foot of a page")
        block = block.next()
    return problems


def _page_of(pages, text: str, start: int = 0) -> list[int]:
    layout = pages.document.documentLayout()
    out = []
    block = pages.document.begin()
    while block.isValid():
        if block.text() == text:
            out.append(int((layout.blockBoundingRect(block).top() + 0.5) // pages.body))
        block = block.next()
    return out


def test_no_heading_nor_group_is_left_at_the_foot_of_a_page():
    with _real_fonts():
        _headings_with_their_content()


def _headings_with_their_content():
    for page_size in ("a4", "letter"):
        found, workspace, pid = _tutorial_5_report(page_size=page_size)
        pages = _laid_out(found, workspace.get(pid).project.section("report"))
        assert _heading_problems(pages) == [], (page_size, _heading_problems(pages))
        # the group «Rock» of the slope with its unit weight (seen at the foot of page 3 in A4)
        rock = _page_of(pages, "Rock")
        weight = _page_of(pages, "Unit weight")
        assert rock and weight and rock[0] == min(p for p in weight if p >= rock[0]), (page_size, rock, weight)


# ------------------------------------------------------------ RF-5: the report says it is being prepared


def test_the_report_window_is_seen_and_says_it_prepares_the_report():
    from PySide6.QtWidgets import QApplication

    from ogr_suprablock.gui.report import pages as pages_module
    from ogr_suprablock.gui.report import window as window_module

    seen = []
    original = pages_module.ReportPages

    class Watched(original):
        def __init__(self, *args, **kwargs):
            report = getattr(main, "report_window", None)
            busy_label = getattr(report, "busy_label", None)
            seen.append((report is not None and report.isVisible(),
                         busy_label.text() if busy_label is not None and busy_label.isVisible() else "",
                         QApplication.overrideCursor() is not None,
                         report.pages if report is not None else "none"))
            super().__init__(*args, **kwargs)

    window_module.ReportPages = Watched
    try:
        with program() as app:
            main = app.new_project()
            main.recompute()
            report = main.do_report_generator()
            assert seen, "no report made"
            visible, message, busy, pages = seen[0]
            assert visible and message == "Preparing the report…" and busy and pages is None, seen[0]
            assert report.statusBar().currentMessage().endswith("pages") and QApplication.overrideCursor() is None
            assert not report.busy_label.isVisible()
            seen.clear()
            report.generate()
            assert seen and all(m == "Preparing the report…" and b for _v, m, b, _p in seen), seen
            assert QApplication.overrideCursor() is None
            report.close()
    finally:
        window_module.ReportPages = original
