# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«File > Print…»: the view or the chart in view on one page, with the project summary at its foot (spec 016, RF-2,
RF-13; plan, «Imprimir una vista»).

The picture is the one «Copy to Clipboard» copies (``ViewsController.image``: VTK views do not paint with ``render()``),
scaled to the page keeping its proportions, above a rule and the summary, or the texts of «Page Setup…» (review R02-25,
RF-5). The preview and the printer dialog are the
system's (``questions.print_preview``: modal, the tests put their answer in its place).
"""

from __future__ import annotations

from PySide6.QtCore import QMarginsF, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPageLayout, QPageSize, QPainter, QPen

MARGIN_MM = 12.0


def landscape_layout() -> QPageLayout:
    return QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Landscape,
                       QMarginsF(MARGIN_MM, MARGIN_MM, MARGIN_MM, MARGIN_MM), QPageLayout.Unit.Millimeter)


def paint_view(device, image: QImage, footer: str, header: str = "") -> None:
    """``image`` on one page of ``device`` (a printer or a PDF writer) with ``footer`` under it and ``header`` over it;
    an empty one takes no room, and one longer than the page ends in «…» (review R02-25, RF-5)."""

    painter = QPainter(device)
    try:
        rect = device.pageLayout().paintRectPixels(device.logicalDpiX()) if hasattr(device, "pageLayout") else \
            painter.viewport()
        width, height = float(rect.width()), float(rect.height())
        dpi = float(device.logicalDpiX())
        band = 10.0 / 25.4 * dpi
        above, below = band if header else 0.0, band if footer else 0.0
        area = QRectF(0.0, above, width, height - above - below)
        if not image.isNull():
            scale = min(area.width() / image.width(), area.height() / image.height())
            size = QRectF(0.0, 0.0, image.width() * scale, image.height() * scale)
            size.moveCenter(area.center())
            painter.drawImage(size, image)
        font = QFont()
        font.setFamilies(["Segoe UI", "Arial", "DejaVu Sans"])
        font.setPointSizeF(8.0)
        painter.setFont(font)
        metrics = QFontMetricsF(font, device)

        def line(text: str, rule: float, room: QRectF) -> None:
            painter.setPen(QPen(QColor("#9db3c8"), dpi / 150.0))
            painter.drawLine(QPointF(0.0, rule), QPointF(width, rule))
            painter.setPen(QColor("#333333"))
            painter.drawText(room, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                             metrics.elidedText(text, Qt.TextElideMode.ElideRight, width))

        if header:
            line(header, band * 0.8, QRectF(0.0, 0.0, width, band * 0.8))
        if footer:
            line(footer, height - band * 0.8, QRectF(0.0, height - band * 0.8, width, band * 0.8))
    finally:
        painter.end()
