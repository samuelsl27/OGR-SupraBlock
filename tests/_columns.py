# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the tests of the columns share (R01-14): the fonts of Windows off screen, and what a table cuts.

Off screen on Windows Qt has no font (``QFontDatabase.families()`` is empty) and measures every character as a box
of one em: no width would be a measure of the window. ``real_fonts`` adds the interface font of Windows for the test
and takes it away after (rule 5), as the tests of the pages of the report do (R01-10).

``cuts`` says what a table does not show whole, measured with Qt's own pieces and not with the code that sizes the
columns: a header (each of its lines, when it is broken), a cell (what its delegate asks for), a list in a cell (the
text it shows), a number box in a cell (the text of its line) and a label in a cell.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path

from _gui import qapp
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QComboBox,
    QLabel,
    QStyle,
    QStyleOptionComboBox,
    QStyleOptionFrame,
    QStyleOptionHeaderV2,
    QStyleOptionViewItem,
)

#: the interface fonts of Windows (Segoe UI and its bold, for the headers and the critical row)
WINDOWS_FONTS = ("segoeui.ttf", "segoeuib.ttf", "segoeuisl.ttf", "seguisb.ttf", "seguisym.ttf")


@contextmanager
def real_fonts():
    """Qt with the interface font of Windows, at the size of its interface (9 pt), and as it was after."""

    from PySide6.QtGui import QFont, QFontDatabase

    application = qapp()
    added = []
    font = application.font()
    if not QFontDatabase.families():
        folder = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        added = [QFontDatabase.addApplicationFont(str(folder / name)) for name in WINDOWS_FONTS
                 if (folder / name).exists()]
        application.setFont(QFont("Segoe UI", 9))
    try:
        assert QFontDatabase.families(), "no font to measure the tables with"
        yield
    finally:
        if added:
            application.setFont(font)
        for index in added:
            if index >= 0:
                QFontDatabase.removeApplicationFont(index)


def _header_lines(header, logical: int) -> list[str]:
    shown = header.shown_text(logical) if hasattr(header, "shown_text") else None
    if shown is None:
        shown = header.model().headerData(logical, header.orientation())
    return str(shown or "").split("\n")


def _header_need(header, logical: int, line: str) -> int:
    option = QStyleOptionHeaderV2()
    header.initStyleOption(option)
    header.initStyleOptionForIndex(option, logical)
    option.text = line
    size = header.style().sizeFromContents(QStyle.ContentsType.CT_HeaderSection, option, QSize(), header)
    if header.isSortIndicatorShown():  # as QHeaderView::sectionSizeFromContents: the room of the sort indicator
        size.setWidth(size.width() + size.height() + header.style().pixelMetric(QStyle.PixelMetric.PM_HeaderMargin,
                                                                               option, header))
    return size.width()


def _combo_need(combo: QComboBox) -> int:
    option = QStyleOptionComboBox()
    combo.initStyleOption(option)
    text = combo.fontMetrics().horizontalAdvance(combo.currentText())
    if not combo.itemIcon(combo.currentIndex()).isNull():
        text += combo.iconSize().width() + 4
    size = QSize(text, combo.fontMetrics().height())
    return combo.style().sizeFromContents(QStyle.ContentsType.CT_ComboBox, option, size, combo).width()


def _line_room(line) -> int:
    """The width a line edit has for its text: what its style leaves for its contents (Windows 11 keeps 4 px each
    side), less its text margins and the 2 px each side Qt keeps (``QLineEditPrivate::horizontalMargin``)."""

    option = QStyleOptionFrame()
    line.initStyleOption(option)
    contents = line.style().subElementRect(QStyle.SubElement.SE_LineEditContents, option, line)
    margins = line.textMargins()
    return contents.width() - margins.left() - margins.right() - 4


def cuts(view, rows=None) -> list[tuple]:
    """What ``view`` (a table) does not show whole: ``(what, row, column, text, width, needed)``, in its rows
    ``rows`` (all by default). A column wider than the view is no cut: the view scrolls."""

    out = []
    model = view.model()
    header = view.horizontalHeader()
    grid = 1 if view.showGrid() else 0
    rows = range(model.rowCount()) if rows is None else rows
    for column in range(model.columnCount()):
        if header.isSectionHidden(column):
            continue
        width = header.sectionSize(column)
        lines = _header_lines(header, column)
        for line in lines:
            need = _header_need(header, column, line)
            if width < need:
                out.append(("header", -1, column, line, width, need))
        if len(lines) > 1 and header.height() < header.fontMetrics().lineSpacing() * len(lines):
            out.append(("header height", -1, column, "\n".join(lines), header.height(),
                        header.fontMetrics().lineSpacing() * len(lines)))
        option = QStyleOptionViewItem()
        option.initFrom(view)
        for row in rows:
            index = model.index(row, column)
            widget = view.indexWidget(index)
            if widget is None:
                # the delegate reads the font, the icon and the alignment of the cell (FontRole: the critical row)
                need = view.itemDelegateForIndex(index).sizeHint(option, index).width()
                if width - grid < need:
                    out.append(("cell", row, column, model.data(index), width - grid, need))
                continue
            if isinstance(widget, QComboBox):
                need, have, text = _combo_need(widget), widget.width(), widget.currentText()
            elif isinstance(widget, QAbstractSpinBox):
                line = widget.lineEdit()
                text = line.text()
                need, have = line.fontMetrics().horizontalAdvance(text) + 1, _line_room(line)
            elif isinstance(widget, QLabel):
                need, have, text = widget.sizeHint().width(), widget.width(), widget.text()
            else:
                continue
            if have < need:
                out.append(("widget", row, column, text, have, need))
    return out
