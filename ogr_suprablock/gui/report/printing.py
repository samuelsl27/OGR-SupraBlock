# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«File > Print…»: the view or the chart in view on one page, with the project summary at its foot (spec 016, RF-2,
RF-13; plan, «Imprimir una vista»).

The picture is the one «Copy to Clipboard» copies (``ViewsController.image``: VTK views do not paint with ``render()``),
scaled to the page keeping its proportions, above a rule and the summary. The preview and the printer dialog are the
system's (``questions.print_preview``: modal, the tests put their answer in its place).
"""

from __future__ import annotations

from PySide6.QtCore import QMarginsF, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPageLayout, QPageSize, QPainter, QPen

MARGIN_MM = 12.0


def landscape_layout() -> QPageLayout:
    return QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Landscape,
                       QMarginsF(MARGIN_MM, MARGIN_MM, MARGIN_MM, MARGIN_MM), QPageLayout.Unit.Millimeter)


def paint_view(device, image: QImage, footer: str) -> None:
    """``image`` on one page of ``device`` (a printer or a PDF writer) with ``footer`` under it."""

    painter = QPainter(device)
    try:
        rect = device.pageLayout().paintRectPixels(device.logicalDpiX()) if hasattr(device, "pageLayout") else \
            painter.viewport()
        width, height = float(rect.width()), float(rect.height())
        dpi = float(device.logicalDpiX())
        band = 10.0 / 25.4 * dpi
        area = QRectF(0.0, 0.0, width, height - band)
        if not image.isNull():
            scale = min(area.width() / image.width(), area.height() / image.height())
            size = QRectF(0.0, 0.0, image.width() * scale, image.height() * scale)
            size.moveCenter(area.center())
            painter.drawImage(size, image)
        top = height - band * 0.8
        painter.setPen(QPen(QColor("#9db3c8"), dpi / 150.0))
        painter.drawLine(QPointF(0.0, top), QPointF(width, top))
        font = QFont()
        font.setFamilies(["Segoe UI", "Arial", "DejaVu Sans"])
        font.setPointSizeF(8.0)
        painter.setFont(font)
        painter.setPen(QColor("#333333"))
        painter.drawText(QRectF(0.0, top, width, band * 0.8), Qt.AlignmentFlag.AlignLeft |
                         Qt.AlignmentFlag.AlignVCenter, footer)
    finally:
        painter.end()
