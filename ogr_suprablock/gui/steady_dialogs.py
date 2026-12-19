# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Dialogs that keep their size and their buttons while their content changes (review R01-39).

A dialog of Qt takes the minimum size of its content as its own, and grows as soon as that minimum passes its size:
a row that appears (a user-defined bolt, 156 px), a note, or the reason of a bad datum under the editor moved OK
under the pointer, and the click fell outside. Here the content goes into a scroll area and the minimum size of the
dialog is fixed when it is first shown, at what its content asks for then: it opens whole and cannot be made smaller
than that (RF-3); afterwards what appears takes room inside, and what no longer fits scrolls (RF-1, RF-2).

A local copy until OGR-GUI gives the scroll area and :func:`hold_buttons` (``ogr_ui.dialog_size``) and OGR-CoreBlock's
``EditorDialog`` uses them (request of 2026-12-19 in ``Promps/``, copied to OGR InfraBlock): then this module goes
and the dialogs are built on ``EditorDialog`` again.
"""

from __future__ import annotations

from PySide6.QtCore import QCoreApplication, QEvent, QObject, QSize
from PySide6.QtWidgets import QFrame, QScrollArea, QSizePolicy, QWidget

from ogr_coreblock.ui.editors.fields import EditorDialog

#: the least a dialog opens with, as OGR-CoreBlock's ``EditorDialog`` (spec 016)
AT_LEAST = QSize(480, 320)


class SteadyScrollArea(QScrollArea):
    """The content of a dialog, which scrolls instead of growing the dialog.

    Until :meth:`freeze` it asks for its whole content: as wide as its minimum plus the vertical bar, as high as its
    text wrapped at that width, and its full ``sizeHint`` (a plain ``QScrollArea`` caps that at 36 × 24 lines, and
    the dialogs would open smaller and with a bar). After it, it keeps that width as its least, so a wider row scrolls
    sideways instead of moving the buttons to the right, and asks for only a few lines of height.
    """

    #: the least height after :meth:`freeze`, in lines of text
    FLOOR_LINES = 4

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self._frozen: QSize | None = None

    def hold(self, body: QWidget) -> None:
        """Take ``body`` in, with the background of the dialog (``setWidget`` makes it paint its own)."""

        self.setWidget(body)
        body.setAutoFillBackground(False)
        self.viewport().setAutoFillBackground(False)

    def _bar(self) -> int:
        return self.verticalScrollBar().sizeHint().width()

    def need(self) -> QSize:
        """What the content needs to be seen whole: its minimum width, and its height at that width."""

        body = self.widget()
        frame = 2 * self.frameWidth()
        if body is None:
            return QSize(frame, frame)
        # as the scroll area lays its widget out (Qt's qSmartMinSize): a content that cannot shrink takes its hint
        least = body.minimumSizeHint()
        hint, policy = body.sizeHint(), body.sizePolicy()
        shrink = QSizePolicy.PolicyFlag.ShrinkFlag.value
        if not policy.horizontalPolicy().value & shrink:
            least.setWidth(max(least.width(), hint.width()))
        if not policy.verticalPolicy().value & shrink:
            least.setHeight(max(least.height(), hint.height()))
        least = least.expandedTo(body.minimumSize())
        height = least.height()
        layout = body.layout()
        if layout is not None and layout.hasHeightForWidth():
            # a wrapped label asks for more lines the narrower it is: measured at the least width
            height = max(height, layout.totalHeightForWidth(least.width()))
        elif body.hasHeightForWidth():
            height = max(height, body.heightForWidth(least.width()))
        return QSize(least.width() + self._bar() + frame, height + frame)

    def freeze(self) -> None:
        """Keep the least width the content has now and ask for only a few lines of height from now on."""

        floor = self.FLOOR_LINES * self.fontMetrics().lineSpacing() + 2 * self.frameWidth()
        need = self.need()
        self._frozen = QSize(need.width(), min(need.height(), floor))
        self.updateGeometry()

    def minimumSizeHint(self) -> QSize:  # noqa: N802 (Qt API)
        return QSize(self._frozen) if self._frozen is not None else self.need()

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt API)
        body = self.widget()
        need = self.need()
        if body is None:
            return need
        hint = body.sizeHint()
        frame = 2 * self.frameWidth()
        return QSize(max(hint.width() + self._bar() + frame, need.width()),
                     max(hint.height() + frame, need.height()))


class _FirstShow(QObject):
    """Sizes its dialog when it is first shown, once its content is polished (before, a hidden row or a chart asks
    for less). A child of the dialog found by name, without a Python reference back to it (as ``ogr_ui``'s
    ``_WrappedHeight``, D310)."""

    NAME = "ogr_suprablock_steady"

    def __init__(self, dialog: QWidget, scroll: SteadyScrollArea, at_least: QSize) -> None:
        super().__init__(dialog)
        self.setObjectName(self.NAME)
        self.scroll, self.at_least = scroll, QSize(at_least)
        self.done = False
        dialog.installEventFilter(self)

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 (Qt API)
        if not self.done and event.type() == QEvent.Type.Show and obj is self.parent():
            self.done = True
            # the content lays itself out again once shown (the tabs of «Bolt properties» asked for 120 px more
            # after this event than during it): those pending layouts first, then it is measured
            QCoreApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
            size_steadily(obj, self.scroll, self.at_least)
        return False


def size_steadily(dialog: QWidget, scroll: SteadyScrollArea, at_least: QSize = AT_LEAST) -> None:
    """Fix the minimum size of ``dialog`` at what its layout needs with ``scroll`` asking for its whole content, open
    it at the size its content asks for (at least ``at_least``), both no higher than its screen, then freeze
    ``scroll``."""

    layout = dialog.layout()
    layout.activate()
    least = layout.totalMinimumSize()
    if layout.hasHeightForWidth():
        least.setHeight(max(least.height(), layout.totalHeightForWidth(least.width())))
    size = dialog.sizeHint().expandedTo(at_least).expandedTo(least)
    if layout.hasHeightForWidth():
        size.setHeight(max(size.height(), layout.totalHeightForWidth(size.width())))
    screen = dialog.screen()
    if screen is not None:
        # a content taller than the screen scrolls inside it (RF-3); the width stays that of the content, as before
        # (the dialogs fit 1366 px, which their tests check, and a narrower screen is not a case of the suite)
        room = screen.availableGeometry().height()
        least.setHeight(min(least.height(), room))
        size = QSize(max(min(size.width(), screen.availableGeometry().width()), least.width()),
                     min(size.height(), room))
    scroll.freeze()
    # set by hand, so that the layout no longer changes it when the content does; Qt marks a minimum as set by hand
    # only when its value changes, and the layout has just set this same value: through 0 first
    dialog.setMinimumSize(0, 0)
    dialog.setMinimumSize(least)
    dialog.resize(size)


def hold_buttons(dialog: QWidget, body: QWidget, at_least: QSize = AT_LEAST) -> SteadyScrollArea:
    """Put ``body``, already in the layout of ``dialog``, into a :class:`SteadyScrollArea` in its place (same
    position and stretch), and size ``dialog`` steadily when it is first shown (RF-1 to RF-3)."""

    scroll = SteadyScrollArea(dialog)
    replaced = dialog.layout().replaceWidget(body, scroll)
    if replaced is None:
        raise ValueError("the body is not in the layout of the dialog")
    del replaced  # the layout item of the body: Qt gives its ownership to the caller
    scroll.hold(body)
    _FirstShow(dialog, scroll, at_least)
    return scroll


class SteadyEditorDialog(EditorDialog):
    """OGR-CoreBlock's ``EditorDialog`` with its editor in a :class:`SteadyScrollArea`; the reason of a bad datum and
    the buttons stay outside, always in view. ``editor`` is still the editor."""

    def __init__(self, editor: QWidget, title, parent=None) -> None:
        super().__init__(editor, title, parent)
        self.scroll = hold_buttons(self, editor)
        self._sized = True  # sized by ``hold_buttons``, not by ``open_at_content_size`` in ``EditorDialog.showEvent``
