# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The site of the suite, opened in the browser of the system (spec 001, decision 47), as OGR InfraBlock does.

**Why this is not the network call AGENTS.md forbids.** The program sends nothing and fetches nothing: it hands a
public address to the browser of the system, and only when the user asks for it. The address carries no data of the
user or of the project.
"""

from __future__ import annotations

from ogr_ui.i18n import tr

WEBSITE = "https://opengeorock.org"
#: how long the status bar keeps the address, in ms: time to read it, or to type it with no browser
MESSAGE_MS = 15000


def _open_url(url: str) -> bool:
    """Hand ``url`` to the browser of the system; whether it was accepted. Looked up at every call: the tests
    replace it, so that no test opens a browser."""

    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QDesktopServices

    return bool(QDesktopServices.openUrl(QUrl(url)))


def open_address(window, url: str) -> bool:
    """Open ``url`` in the browser and say so on the status bar of ``window``; whether the browser took it.

    With no browser the status bar gives the address, to type it by hand: a notice, not a question, so no dialog."""

    try:
        opened = _open_url(url)
    except Exception:  # noqa: BLE001 - a missing browser must not close the program
        opened = False
    if opened:
        message = tr("Opening in your browser: {url}").format(url=url)
    else:
        message = tr("No browser could be opened; the address is {url}").format(url=url)
    window.statusBar().showMessage(message, MESSAGE_MS)
    return opened
