# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The pages of the report: one layout for the PDF, the printing and the preview (spec 016, RF-2, RF-3, RF-8, RF-9;
plan, «El PDF, la impresión y la vista previa salen de una sola paginación»).

The HTML of the API is laid out once in a ``QTextDocument`` on a reference device of 300 dpi (a ``QPdfWriter`` in
memory), its page the paper less the margins and the bands of the header and the footer. Each page is painted with the
header (its text and a rule), the slice of the document, the footer (the summary of the project and «Page n of N») and
the watermark, scaled to the device painted on: the PDF (``QPdfWriter``, text that can be selected), a printer or the
preview (``QPrinter``). The pages are the same on any device, so the table of contents and the search can name them.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QMarginsF, QPointF, QRectF, QSizeF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QPageLayout,
    QPageSize,
    QPainter,
    QPdfWriter,
    QPen,
    QTextCursor,
    QTextDocument,
    QTextFormat,
    QTextOption,
)

from ogr_suprablock.api.report.html import MARGIN_MM, colours, families
from ogr_suprablock.api.report.texts import FRAME
from ogr_suprablock.core.messages import Said, say

REFERENCE_DPI = 300
#: the height of the band of the header and of the footer
BAND_MM = 10.0
PAGE_SIZES = {"a4": QPageSize.PageSizeId.A4, "letter": QPageSize.PageSizeId.Letter}


def _mm(value: float) -> float:
    return value / 25.4 * REFERENCE_DPI


def page_layout(page_size: str) -> QPageLayout:
    return QPageLayout(QPageSize(PAGE_SIZES.get(page_size, PAGE_SIZES["a4"])), QPageLayout.Orientation.Portrait,
                       QMarginsF(MARGIN_MM, MARGIN_MM, MARGIN_MM, MARGIN_MM), QPageLayout.Unit.Millimeter)


class ReportPages:
    """The pages of a report built by the API (``found``: what ``report_html`` gives) with its options."""

    def __init__(self, found: dict, options, translate: Callable[[str], str] = lambda text: text) -> None:
        self.found = found
        self.header = found.get("header", "")
        self.footer = found.get("footer", "") if options.footer else ""
        self.watermark = options.watermark.strip()
        self.page_size = options.page_size
        self.style = options.style
        self.font = options.font  # review R02-25, RF-3c
        self.rule = colours(options.accent)[1]
        self.translate = translate
        self._buffer = QBuffer(QByteArray())
        self._buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        self._reference = QPdfWriter(self._buffer)
        self._reference.setResolution(REFERENCE_DPI)
        self._reference.setPageLayout(page_layout(self.page_size))
        rect = self._reference.pageLayout().paintRectPixels(REFERENCE_DPI)
        self.width = float(rect.width())
        self.height = float(rect.height())
        self.band = _mm(BAND_MM)
        self.body = self.height - 2.0 * self.band
        self.document = QTextDocument()
        self.document.documentLayout().setPaintDevice(self._reference)
        self.document.setDocumentMargin(0.0)
        # R01-10, RF-2: lines break only between words (Qt breaks anywhere by default: «Topplin g»); a table too wide
        # for the page comes split by its columns from the API
        option = self.document.defaultTextOption()
        option.setWrapMode(QTextOption.WrapMode.WordWrap)
        self.document.setDefaultTextOption(option)
        self.document.setHtml(found["html"])
        self.document.setPageSize(QSizeF(self.width, self.body))
        self._keep_together()

    # ------------------------------------------------------------ keeping pictures and headings whole

    @staticmethod
    def _has_image(block) -> bool:
        iterator = block.begin()
        while not iterator.atEnd():
            fragment = iterator.fragment()
            if fragment.isValid() and fragment.charFormat().isImageFormat():
                return True
            iterator += 1
        return False

    @staticmethod
    def _set_break(block, on: bool) -> None:
        fmt = block.blockFormat()
        fmt.setPageBreakPolicy(QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore if on
                               else QTextFormat.PageBreakFlag.PageBreak_Auto)
        QTextCursor(block).setBlockFormat(fmt)

    @staticmethod
    def _first_content(block):
        """The block that must share the page of the heading before ``block``: ``block`` itself or, when it opens a
        table, the first cell of its first row of data (after the rows of its header, which repeat on each page):
        a heading with only the header of its table is as alone (R01-10, RF-4)."""

        table = QTextCursor(block).currentTable()
        if table is None:
            return block
        row = min(table.format().headerRowCount(), table.rows() - 1)
        return table.cellAt(row, 0).firstCursorPosition().block()

    def _keep_together(self) -> None:
        """A picture that would cross the foot of a page, and a heading left alone at the foot of one (with nothing of
        its content, or only the header of its table: R01-10, RF-4), start the next page (``QTextDocument`` splits
        neither by itself: a slice of the picture was painted at the foot)."""

        layout = self.document.documentLayout()
        for _ in range(200):  # each break moves what follows: look again from the start
            moved = False
            layout.documentSize()  # the layout is lazy: lay it all out again before reading the places
            block = self.document.begin()
            while block.isValid():
                rect = layout.blockBoundingRect(block)
                first = int((rect.top() + 0.5) // self.body)  # a block at the top of a page is on it
                breaks = block.blockFormat().pageBreakPolicy() & QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore
                if not breaks and rect.top() > 1.0:
                    if self._has_image(block) and int((rect.bottom() - 1.0) // self.body) > first:
                        moved = True
                    elif block.blockFormat().headingLevel() > 0:
                        following = block.next()
                        if following.isValid():
                            after = layout.blockBoundingRect(self._first_content(following))
                            if int((after.top() + min(after.height(), self.body / 20.0)) // self.body) > first:
                                moved = True
                                if following.blockFormat().pageBreakPolicy() & \
                                        QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore:
                                    self._set_break(following, False)  # it goes with its heading now
                if moved:
                    self._set_break(block, True)
                    break
                block = block.next()
            if not moved:
                return

    # ------------------------------------------------------------ what is where

    def page_count(self) -> int:
        return max(1, self.document.pageCount())

    def _page_at(self, y: float) -> int:
        return int(y // self.body) + 1

    def anchor_pages(self) -> dict[str, int]:
        """The page of each anchor of the document (``sec-<key>`` → page, from 1)."""

        out: dict[str, int] = {}
        layout = self.document.documentLayout()
        block = self.document.begin()
        while block.isValid():
            iterator = block.begin()
            while not iterator.atEnd():
                fragment = iterator.fragment()
                if fragment.isValid():
                    for name in fragment.charFormat().anchorNames():
                        if name not in out:
                            out[name] = self._page_at(layout.blockBoundingRect(block).top())
                iterator += 1
            block = block.next()
        return out

    def section_pages(self) -> dict[str, int]:
        """The page of each section of the report, by its key."""

        return {name[4:]: page for name, page in self.anchor_pages().items() if name.startswith("sec-")}

    def find(self, text: str) -> list[int]:
        """The pages where ``text`` is (case ignored), each once, in order."""

        if not text.strip():
            return []
        pages: list[int] = []
        layout = self.document.documentLayout()
        cursor = QTextCursor(self.document)
        while True:
            cursor = self.document.find(text, cursor)
            if cursor.isNull():
                return pages
            block = cursor.block()
            line = block.layout().lineForTextPosition(cursor.selectionStart() - block.position())
            top = layout.blockBoundingRect(block).top() + (line.y() if line.isValid() else 0.0)
            page = self._page_at(top)
            if page not in pages:
                pages.append(page)

    # ------------------------------------------------------------ painting

    def _font(self, size: float, bold: bool = False) -> QFont:
        """The font of the style of the report (the families of its style sheet) at ``size`` points."""

        font = QFont()
        font.setFamilies([f.strip().strip("'") for f in families(self.style, self.font).split(",")])
        font.setPointSizeF(size)
        font.setBold(bold)
        return font

    def paint_page(self, painter: QPainter, index: int) -> None:
        """Page ``index`` (from 0) in the coordinates of the reference device (the painter is scaled to it)."""

        total = self.page_count()
        ink, rule = QColor("#333333"), QColor(self.rule)
        if self.watermark:
            painter.save()
            painter.translate(self.width / 2.0, self.height / 2.0)
            painter.rotate(-45.0)
            painter.setPen(QColor(200, 200, 200))
            painter.setFont(self._font(60.0, True))
            painter.drawText(QRectF(-self.width, -self.height / 4.0, 2.0 * self.width, self.height / 2.0),
                             Qt.AlignmentFlag.AlignCenter, self.watermark)
            painter.restore()
        painter.setFont(self._font(8.0))
        painter.setPen(ink)
        if self.header:
            painter.drawText(QRectF(0.0, 0.0, self.width, self.band * 0.7), Qt.AlignmentFlag.AlignLeft |
                             Qt.AlignmentFlag.AlignBottom, self.header)
            painter.setPen(QPen(rule, REFERENCE_DPI / 150.0))
            painter.drawLine(QPointF(0.0, self.band * 0.8), QPointF(self.width, self.band * 0.8))
            painter.setPen(ink)
        painter.save()
        painter.translate(0.0, self.band)
        painter.setClipRect(QRectF(0.0, 0.0, self.width, self.body))
        painter.translate(0.0, -index * self.body)
        self.document.drawContents(painter, QRectF(0.0, index * self.body, self.width, self.body))
        painter.restore()
        top = self.height - self.band * 0.8
        painter.setPen(QPen(rule, REFERENCE_DPI / 150.0))
        painter.drawLine(QPointF(0.0, top), QPointF(self.width, top))
        painter.setPen(ink)
        area = QRectF(0.0, top, self.width, self.band * 0.8)
        if self.footer:
            painter.drawText(area, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.footer)
        painter.drawText(area, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                         self.translate(FRAME["page"]).format(page=index + 1, pages=total))

    def render(self, device, first: int = 0, last: int | None = None) -> None:
        """The pages ``first`` to ``last`` (all by default) on ``device`` (a QPdfWriter or a QPrinter)."""

        last = self.page_count() - 1 if last is None else last
        painter = QPainter(device)
        scale = device.logicalDpiX() / REFERENCE_DPI
        try:
            for index in range(first, last + 1):
                if index > first:
                    device.newPage()
                painter.save()
                painter.scale(scale, scale)
                self.paint_page(painter, index)
                painter.restore()
        finally:
            painter.end()

    def write_pdf(self, path: str | Path) -> Said | None:
        """The PDF in ``path``; why not, when it cannot be written (RF-15)."""

        target = Path(path)
        try:
            with open(target, "ab"):
                pass
        except OSError as error:
            return say("report.not_written", name=target.name or str(target), reason=error.strerror or str(error))
        writer = QPdfWriter(str(target))
        writer.setResolution(REFERENCE_DPI)
        writer.setPageLayout(page_layout(self.page_size))
        writer.setTitle(self.found.get("title", ""))
        writer.setCreator("OGR SupraBlock")
        self.render(writer)
        del writer  # the file is closed when the writer goes
        return None

    def print_to(self, printer) -> None:
        printer.setPageLayout(page_layout(self.page_size))
        first, last = printer.fromPage(), printer.toPage()
        if first and last:
            self.render(printer, first - 1, min(last, self.page_count()) - 1)
        else:
            self.render(printer)
