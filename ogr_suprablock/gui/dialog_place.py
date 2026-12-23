# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Where the dialogs of a window open (review R02-23, RF-9): centred on it and whole on its screen.

Qt places a dialog the first time it is shown by taking from the centre of its window the frame of some other window
of the program: the first one with a frame it finds, in an order that is not fixed, or 40 px when it finds none. So the
same dialog opened a few pixels higher now and then. It also does it before the dialog takes the size of its content
(``hold_buttons`` of OGR-GUI sizes it while it is being shown). Here the place depends only on the window and on the
size of the dialog.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QRect, QSize
from PySide6.QtWidgets import QDialog, QStyle, QWidget


def placed(size: QSize, window: QRect, screen: QRect, title: int) -> QRect:
    """The content of a dialog of ``size`` centred on the content of its ``window``, inside ``screen`` with ``title`` px
    kept above it for its title bar."""

    x = window.x() + (window.width() - size.width()) // 2
    y = window.y() + (window.height() - size.height()) // 2
    x = max(min(x, screen.x() + screen.width() - size.width()), screen.x())
    y = max(min(y, screen.y() + screen.height() - size.height()), screen.y() + title)
    return QRect(x, y, size.width(), size.height())


def place(dialog: QWidget) -> None:
    """Put ``dialog`` in its place on the window it belongs to; one without a window stays where Qt puts it."""

    parent = dialog.parentWidget()
    window = parent.window() if parent is not None else None
    if window is None or window.screen() is None:
        return
    title = dialog.style().pixelMetric(QStyle.PixelMetric.PM_TitleBarHeight, None, dialog)
    wanted = placed(dialog.size(), window.geometry(), window.screen().availableGeometry(), title)
    if dialog.geometry() != wanted:
        dialog.setGeometry(wanted)


class _Placer(QObject):
    """Places its dialog while it is being shown: after each size it takes, before it is seen."""

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt API)
        if event.type() in (QEvent.Type.Show, QEvent.Type.Resize) and watched is self.parent():
            place(watched)
        return False


def open_placed(dialog: QDialog, modal: bool = True) -> None:
    """``dialog.open()`` (``dialog.show()`` when not ``modal``) in the place of :func:`place`. A dialog already in view
    stays where the user left it."""

    show = dialog.open if modal else dialog.show
    if dialog.isVisible():
        show()
        return
    placer = _Placer(dialog)
    dialog.installEventFilter(placer)
    try:
        show()
        place(dialog)
    finally:
        dialog.removeEventFilter(placer)  # from now on the user moves it
        placer.deleteLater()


__all__ = ["open_placed", "place", "placed"]
