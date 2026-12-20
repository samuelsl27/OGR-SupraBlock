# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The OGR SupraBlock icon: windows, dialogs, taskbar (spec 020).

The icon set is the suite's (OpenGeoRock icons, Block round 1, December 2026): the rock slope as a block, with a
green wedge sliding out of its face. Small sizes are not scaled down: the 16, 24 and 32 px files are their own
pixel-fitted masters (RF-2), so the icon is built from every PNG and Qt picks the closest one instead of shrinking the
256 px drawing into a blur. ``ogr-suprablock.ico`` (Windows) and ``ogr-suprablock.svg`` (the master) travel with them
for the executable and the installers (spec 021).
"""

from __future__ import annotations

import sys
from pathlib import Path

ICON_DIR = Path(__file__).parent / "icons" / "app"
SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256, 512)
ICO = ICON_DIR / "ogr-suprablock.ico"
SVG = ICON_DIR / "ogr-suprablock.svg"

#: Windows groups taskbar buttons by this id; without one, the window is shown as python.exe, with Python's icon
#: instead of ours (RF-4)
APP_USER_MODEL_ID = "OpenGeoRock.OGRSupraBlock"


def icon_file(size: int) -> Path:
    return ICON_DIR / f"ogr-suprablock-{size}.png"


def app_icon():
    """The program icon, with one pixmap per drawn size (RF-2, RF-3)."""

    from PySide6.QtCore import QSize
    from PySide6.QtGui import QIcon

    icon = QIcon()
    for size in SIZES:
        icon.addFile(str(icon_file(size)), QSize(size, size))
    return icon


def set_windows_app_id() -> bool:
    """Give the process its own taskbar identity on Windows (RF-4; no-op elsewhere).

    Returns whether it was set; a failure only leaves Python's taskbar icon, so it never stops the program from
    starting."""

    if sys.platform != "win32":
        return False
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except (AttributeError, OSError):
        return False
    return True
