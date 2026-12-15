# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The 3D view of one failure in a tab (spec 010, RF-2 to RF-4, RF-7, RF-8, RF-15).

The view of OGR-CoreBlock 015 with, over it, the title the program gives (the failure and its factor of safety, or why
there is none) and, under it, the block in view («Block 2»). A frame marks the active view in «All Analyses». A click
makes it active; a double click asks for the tab of its failure. Until VTK is loaded (in the background, decision 9) the
view is a label that says so; the data given meanwhile is kept and drawn when it arrives.

Review R01-06: the canvas of OGR-CoreBlock (v0.1.9) marks its scene as stale and does not ask Qt to paint it
(``View3DCanvas._stale``), so a view kept the picture of the model before until the mouse moved it. Until a tag of
OGR-CoreBlock mends it, the view asks for the paint itself, with what is public: after each change it makes, on the
signals and the commands of the view, and on a drag or a key on the canvas. Harmless once mended (Qt joins the requests
of one turn of the events into one paint); it goes in the commit that raises that tag. Request:
``Promps/2026_12_15_suprablock_pide_coreblock_vista_3d_que_no_se_repinta.md``.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from ogr_ui.i18n import tr


class AnalysisPane(QFrame):
    activated = Signal(str)
    opened = Signal(str)
    status = Signal(str)
    chosen = Signal(str)  # the key of a block clicked in the view

    def __init__(self, analysis: str, parent=None) -> None:
        super().__init__(parent)
        self.analysis = analysis
        self.setObjectName(f"pane_{analysis}")
        self.setFrameShape(QFrame.Shape.Box)
        self.setLineWidth(2)
        self.view = None
        self._data = None
        self._title = ""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)
        self.placeholder = QLabel(tr("Preparing the 3D view…"))
        self.placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.placeholder.setWordWrap(True)
        self.message = QLabel()
        self.message.setObjectName("pane_message")
        self.message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.message.setWordWrap(True)
        self.message.hide()
        self.footer = QLabel()
        self.footer.setObjectName("pane_footer")
        layout.addWidget(self.placeholder, 1)
        layout.addWidget(self.message, 0)
        layout.addWidget(self.footer, 0)
        self.set_active(False)
        self.placeholder.installEventFilter(self)

    # ------------------------------------------------------------ the 3D view (decision 9)

    def attach_view(self) -> None:
        """Put the view of OGR-CoreBlock 015 in place of the label (VTK is loaded by now)."""

        if self.view is not None:
            return
        from ogr_coreblock.ui.view3d import View3DWidget

        self.view = View3DWidget(self)
        self.view.set_controls_visible(False)
        self.view.status_text.connect(self.status)
        self.view.selection_changed.connect(self.chosen)
        self.view.canvas.installEventFilter(self)
        # R01-06: what the view of OGR-CoreBlock changes by itself is painted at once
        self.view.options_changed.connect(self._repaint)
        self.view.selection_changed.connect(self._repaint)
        self.view.segment_selection_changed.connect(self._repaint)
        self.view.canvas.view_changed.connect(self._repaint)
        for action in self.view.actions().values():
            action.triggered.connect(self._repaint)
        layout = self.layout()
        layout.replaceWidget(self.placeholder, self.view)
        self.placeholder.hide()
        if self._data is not None:
            self.view.set_data(self._data)
            self._repaint()

    def _repaint(self, *_args) -> None:
        """Ask Qt to paint the canvas (R01-06): one paint for all the changes of a turn of the events, none while the
        view is not on the screen (it paints when it is shown)."""

        if self.view is not None:
            self.view.canvas.update()

    def set_data(self, data, title: str, footer: str, message: str = "") -> None:
        """What the view draws (a ``View3DData``), the title (B5), the block in view and why there is no block."""

        self._data = data
        self._title = title
        self.footer.setText(footer)
        self.footer.setVisible(bool(footer))
        self.message.setText(message)
        self.message.setVisible(bool(message))
        if self.view is not None and data is not None:
            keep = self.view.options()
            self.view.set_data(data)
            self.view.set_options(keep)
            self._repaint()  # R01-06: the new result, not the one before
        if self.view is None:
            self.placeholder.setText(f"{title}\n\n{tr('Preparing the 3D view…')}" if title else
                                     tr("Preparing the 3D view…"))

    def title(self) -> str:
        return self._title

    def data(self):
        return self._data

    def set_active(self, active: bool) -> None:
        """The frame of the active view (RF-2), in the colour of the selection of OGR-CoreBlock."""

        from ogr_coreblock.ui.colours import state_colour

        colour = state_colour("selection") if active else "transparent"
        self.setStyleSheet(f"#pane_{self.analysis} {{ border: 2px solid {colour}; }}")
        self.setProperty("active", active)

    def reset_translation(self) -> None:
        if self.view is not None:
            self.view.reset_separation()
            self._repaint()

    def set_opacity(self, opacity: float) -> None:
        if self.view is not None and abs(self.view.options().opacity - opacity) > 1e-12:
            from dataclasses import replace

            self.view.set_options(replace(self.view.options(), opacity=opacity))
            self._repaint()

    def set_edges(self, shown: bool) -> None:
        if self.view is not None and self.view.options().show_edges != shown:
            from dataclasses import replace

            self.view.set_options(replace(self.view.options(), show_edges=shown))
            self._repaint()

    def grab_image(self):
        if self.view is not None:
            return self.view.render_image(max(self.width(), 200), max(self.height(), 200))
        return self.grab().toImage()

    # ------------------------------------------------------------ clicks (RF-3)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt API)
        kind = event.type()
        if self.view is not None and watched is self.view.canvas and (
                kind == QEvent.Type.KeyPress or
                (kind == QEvent.Type.MouseMove and event.buttons() != Qt.MouseButton.NoButton)):
            # R01-06: a block dragged, or a gesture undone with Escape; the paint comes after the canvas takes the event
            self._repaint()
        if event.type() == QEvent.Type.MouseButtonPress:
            self.activated.emit(self.analysis)
        elif event.type() == QEvent.Type.MouseButtonDblClick:
            self.opened.emit(self.analysis)
            return True
        return super().eventFilter(watched, event)

    def mousePressEvent(self, event) -> None:  # noqa: N802 (Qt API)
        self.activated.emit(self.analysis)
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802 (Qt API)
        self.opened.emit(self.analysis)
