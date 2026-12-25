# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«About OGR SupraBlock», with the look of the ones of OGR InfraBlock and OGR Slip2D (spec 001, RF-31, decision 47)."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QFrame, QGridLayout, QLabel, QVBoxLayout

import ogr_coreblock
import ogr_ui
from ogr_ui.i18n import tr

import ogr_suprablock
from ogr_suprablock.gui import website

LOGO_SIZE = 96
WIDTH = 520


class AboutDialog(QDialog):
    """The program, its versions, who makes it and under which licence. ``window``: the window of the project, whose
    status bar says that the site is being opened."""

    def __init__(self, window) -> None:
        super().__init__(window)
        self.window_of_project = window
        self.setWindowTitle(tr("About OGR SupraBlock"))
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        self.logo = self._logo()
        if self.logo is not None:
            layout.addWidget(self.logo)
        layout.addWidget(self._centred("<h1>OGR SupraBlock</h1>"))
        layout.addWidget(self._centred("<i>" + tr("OpenGeoRock suite") + "</i>"))

        self.rows: dict[str, QLabel] = {}
        table = QGridLayout()
        table.setHorizontalSpacing(16)
        table.setColumnStretch(1, 1)
        layout.addLayout(table)
        for key, name, value in (
                ("version", tr("Version"), ogr_suprablock.__version__),
                ("core", tr("Core"), "OGR-CoreBlock " + ogr_coreblock.__version__),
                ("interface", tr("Interface"), "OGR-GUI " + ogr_ui.__version__),
                ("licence", tr("Licence"), "AGPL-3.0-or-later"),
                ("author", tr("Author"), "Samuel Sáez López"),
                ("institution", tr("Institution"), "Universidad Politécnica de Cartagena (UPCT)"),
                ("website", tr("Website"), "")):
            row = table.rowCount()
            table.addWidget(QLabel("<b>" + name + "</b>"), row, 0)
            self.rows[key] = QLabel(value)
            self.rows[key].setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            table.addWidget(self.rows[key], row, 1)
        site = self.rows["website"]
        site.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        # through the only door to the browser, which the tests replace, not with setOpenExternalLinks
        site.linkActivated.connect(lambda url: website.open_address(self.window_of_project, url))
        self._write_link()

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(line)
        self.paragraphs = [self._paragraph(text) for text in (
            tr("OGR SupraBlock is an open-source program for the stability of rock slopes against planar, wedge and "
               "toppling failure, computed together on one model of the slope and its joints. It is part of "
               "OpenGeoRock, a suite of geotechnical programs."),
            tr("© 2026 Samuel Sáez López. Released under the GNU Affero General Public License v3.0 or later."),
            tr("You may use it freely, also for professional engineering work. If you modify it and let others use your "
               "version remotely over a network, you must offer them its source."),
            "<b>" + tr("There is no warranty of any kind: check the results against independent calculations before "
                       "relying on them.") + "</b>")]
        for paragraph in self.paragraphs:
            layout.addWidget(paragraph)
        layout.addStretch(1)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.setMinimumWidth(WIDTH)
        self.resize(WIDTH, layout.totalHeightForWidth(WIDTH))

    def _logo(self) -> QLabel | None:
        """The icon of the program over its name, or None while it has none."""

        icon = QApplication.windowIcon()
        pixmap = icon.pixmap(QSize(LOGO_SIZE, LOGO_SIZE), self.devicePixelRatioF())
        if icon.isNull() or pixmap.isNull():
            return None
        label = self._centred("")
        label.setPixmap(pixmap)
        return label

    @staticmethod
    def _centred(text: str) -> QLabel:
        label = QLabel(text)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return label

    @staticmethod
    def _paragraph(text: str) -> QLabel:
        label = QLabel(text)
        label.setWordWrap(True)
        return label

    def _write_link(self) -> None:
        site = self.rows["website"]
        site.clear()  # a label given the text it has does nothing
        site.setText(f'<a href="{website.WEBSITE}">{website.WEBSITE}</a>')

    def changeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        # Qt colours a link when it reads the text: with the theme changed from another window, it is written again
        if event.type() == QEvent.Type.PaletteChange and "website" in getattr(self, "rows", {}):
            self._write_link()
        super().changeEvent(event)
