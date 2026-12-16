# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Where a window opens and how big (review R01-15, RF-1).

Every project window opened at 1280 × 800: a third of a 4K screen, the table one row high, and the next project
of a maximized one came out small again. Now a project window opens with the size and the state of the project
window used last — the one in front or, with none open, the last one closed, in this session or an earlier one —
moved a little so that it does not hide the one before. The first time, on a screen larger than 1280 × 800, it takes
most of it.

The report window and the window of the bench results open with the size and the state they were closed with.

Nothing here touches the project: the geometry is a preference of the program (``ogr_ui.user_prefs``), in the
folder the tests isolate (``OGR_SETTINGS_DIR``, rule 5).
"""

from __future__ import annotations

import json

from PySide6.QtCore import QByteArray, QPoint, QRect, QSize, Qt
from PySide6.QtGui import QCursor, QGuiApplication
from PySide6.QtWidgets import QWidget

#: the preference with the geometry of the last project window closed (``QWidget.saveGeometry``)
MAIN_KEY = "main_window_geometry"
#: the preferences with the size and the state of the report window and of the bench results (JSON)
REPORT_KEY, BENCH_KEY = "report_window_geometry", "bench_window_geometry"
#: the size a project window had before (spec 001); the least a first one opens at
BASE_SIZE = QSize(1280, 800)
#: the part of the screen a first project window takes when the screen is larger than ``BASE_SIZE``
SCREEN_SHARE = 0.85
#: how far down and right a new project window opens from the one in front
CASCADE = 32


def _screen_of(widget: QWidget | None):
    if widget is not None and widget.screen() is not None:
        return widget.screen()
    return QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()


def cascaded(frame: QRect, available: QRect) -> QPoint:
    """Where the frame of a new window goes: ``CASCADE`` down and right of ``frame`` (that of the window it
    follows), inside ``available``; at its top left corner when it would come out (R01-15, «Casos límite»)."""

    moved = frame.translated(CASCADE, CASCADE)
    if available.contains(moved):
        return moved.topLeft()
    return available.topLeft()


def first_size(screen) -> QSize:
    """The size of the first project window ever: ``SCREEN_SHARE`` of a screen larger than ``BASE_SIZE``, and
    ``BASE_SIZE`` otherwise (as before R01-15)."""

    if screen is None:
        return QSize(BASE_SIZE)
    available = screen.availableGeometry().size()
    share = QSize(int(available.width() * SCREEN_SHARE), int(available.height() * SCREEN_SHARE))
    return share.expandedTo(BASE_SIZE) if share.width() > BASE_SIZE.width() and \
        share.height() > BASE_SIZE.height() else QSize(BASE_SIZE)


def place_project_window(window: QWidget, used: QWidget | None, saved: QByteArray | None) -> str:
    """Put ``window``, not shown yet, where RF-1 says; what it followed: ``"used"``, ``"saved"`` or ``"first"``.

    ``used`` is the project window used last that is still open (or None); ``saved`` what :func:`geometry_of` gave
    when the last one closed (or None)."""

    if used is not None:
        # its normal size: a maximized or minimized window keeps the one it goes back to
        normal = used.normalGeometry() if not used.normalGeometry().isEmpty() else used.geometry()
        window.resize(normal.size())
        # ``move`` places the frame: the frame of the normal geometry, with the margins the window has now
        inner, outer = used.geometry(), used.frameGeometry()
        frame = normal.adjusted(outer.left() - inner.left(), outer.top() - inner.top(),
                                outer.right() - inner.right(), outer.bottom() - inner.bottom())
        screen = _screen_of(used)
        window.move(cascaded(frame, screen.availableGeometry()) if screen is not None else frame.topLeft())
        # maximized or full screen as it is; a minimized one keeps beside it the state it goes back to
        window.setWindowState(used.windowState() & (Qt.WindowState.WindowMaximized | Qt.WindowState.WindowFullScreen))
        return "used"
    if saved is not None and not saved.isEmpty() and window.restoreGeometry(saved):
        # restoreGeometry brings it into a screen that exists (R01-15, «Pantallas que ya no están conectadas»)
        return "saved"
    screen = _screen_of(None)
    size = first_size(screen)
    window.resize(size)
    if screen is not None and size != BASE_SIZE:
        window.move(screen.availableGeometry().center() - QPoint(size.width() // 2, size.height() // 2))
    return "first"


def geometry_of(window: QWidget) -> QByteArray:
    """What :func:`place_project_window` takes back: the geometry and the state of ``window``."""

    return window.saveGeometry()


# ------------------------------------------------------------ the report and the bench results


def size_and_state(window: QWidget) -> str:
    """The normal size of ``window`` and whether it is maximized, as a preference (JSON)."""

    normal = window.normalGeometry() if not window.normalGeometry().isEmpty() else window.geometry()
    return json.dumps({"width": normal.width(), "height": normal.height(), "maximized": window.isMaximized()})


def restore_size_and_state(window: QWidget, text, default: QSize) -> bool:
    """Give ``window``, not shown yet, the size and the state :func:`size_and_state` wrote; ``default`` when there
    is none (or it does not read). Whether there was one."""

    try:
        value = json.loads(text) if isinstance(text, str) and text else None
        size = QSize(int(value["width"]), int(value["height"])) if isinstance(value, dict) else None
    except (TypeError, ValueError, KeyError):
        size = None
    if size is None or size.isEmpty():
        window.resize(default)
        return False
    screen = _screen_of(window.parentWidget())
    if screen is not None:  # a screen smaller than the one it was closed on
        size = size.boundedTo(screen.availableGeometry().size())
    window.resize(size)
    if value.get("maximized"):
        window.setWindowState(window.windowState() | Qt.WindowState.WindowMaximized)
    return True
