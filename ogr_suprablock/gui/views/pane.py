# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The 3D view of one failure in a tab (spec 010, RF-2 to RF-4, RF-7, RF-8, RF-15).

The view of OGR-CoreBlock 015 with, over it, the title the program gives (the failure and its factor of safety, or why
there is none) and, under it, the block in view («Block 2»). A frame marks the active view in «All Analyses». A click
makes it active; a double click asks for the tab of its failure. Until VTK is loaded (in the background, decision 9) the
view is a label that says so; the data given meanwhile is kept and drawn when it arrives.

R01-09: the view frames the whole slope, or the block when it is asked to, after each data it is given and when it
changes size (``gui.views.framing``); a camera the user has turned, moved or brought closer keeps its centre and what fits
across the short side of the view.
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
        #: what the view frames (R01-09, RF-3, RF-4): «slope» (the whole slope) or «block»
        self.framing = "slope"
        #: the camera of each panel as this view framed it last (R01-09, RF-2): one still equal to it is the program's
        self._framed: dict = {}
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
        actions = self.view.actions()  # R01-09: the orders of OGR-CoreBlock that frame, heard after they act
        actions["zoom_fit"].triggered.connect(self._fitted_by_view)
        for key in ("view_perspective", "view_plan", "view_front", "view_side"):
            actions[key].triggered.connect(self._view_chosen)
        layout = self.layout()
        layout.replaceWidget(self.placeholder, self.view)
        self.placeholder.hide()
        if self._data is not None:
            self.view.set_data(self._data)
            self.frame_cameras()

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
            self.frame_cameras()  # R01-09, RF-4: OGR-CoreBlock frames the block; the view, its target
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

    def set_opacity(self, opacity: float) -> None:
        if self.view is not None and abs(self.view.options().opacity - opacity) > 1e-12:
            from dataclasses import replace

            self.view.set_options(replace(self.view.options(), opacity=opacity))

    def set_edges(self, shown: bool) -> None:
        if self.view is not None and self.view.options().show_edges != shown:
            from dataclasses import replace

            self.view.set_options(replace(self.view.options(), show_edges=shown))

    # ------------------------------------------------------------ what the view frames (R01-09)

    def frame(self, target: str) -> None:
        """«Zoom to Slope» or «Zoom to Block» (R01-09, RF-3): frame ``target`` now, the cameras before kept for
        «Previous view», and after each calculation from now on (RF-4)."""

        from ogr_suprablock.gui.views.framing import TARGETS

        if target not in TARGETS:
            raise ValueError(f"there is no target {target!r}: one of {TARGETS}")
        self.framing = target
        self.frame_cameras(remember=True)

    def frame_cameras(self, remember: bool = False, keys=None) -> None:
        """Every camera of the view (or those of ``keys``) framed on its target where it looks (RF-4)."""

        if self.view is None:
            return
        from ogr_coreblock.ui.view3d.camera import fit

        from ogr_suprablock.gui.views.framing import KEYS, panel_sizes, target_points

        canvas = self.view.canvas
        points = target_points(canvas, self.framing)
        sizes = panel_sizes(canvas, canvas.width(), canvas.height())
        for key in KEYS if keys is None else keys:
            camera = canvas.camera(key)
            if camera is None:
                continue
            canvas.set_camera(key, fit(camera, points, *sizes[key]), remember)
            self._framed[key] = canvas.camera(key).copy()

    def _resized(self, old, new) -> None:
        """RF-2: a camera the view framed is framed again for the new size; one the user changed keeps its centre and
        what fits across the short side (``framing.kept``)."""

        from ogr_coreblock.ui.view3d.camera import fit

        from ogr_suprablock.gui.views.framing import KEYS, kept, panel_sizes, target_points

        canvas = self.view.canvas
        known = old.isValid() and old.width() > 0 and old.height() > 0
        before = panel_sizes(canvas, old.width(), old.height()) if known else {}
        after = panel_sizes(canvas, new.width(), new.height())
        points = None
        for key in KEYS:
            camera = canvas.camera(key)
            if camera is None:
                continue
            framed = self._framed.get(key)
            if framed is not None and camera.same(framed):
                if points is None:
                    points = target_points(canvas, self.framing)
                canvas.set_camera(key, fit(camera, points, *after[key]), remember=False)
                self._framed[key] = canvas.camera(key).copy()
            elif known:
                canvas.set_camera(key, kept(camera, before[key], after[key]), remember=False)

    def _fitted_by_view(self, _checked: bool = False) -> None:
        """«Zoom to fit» of OGR-CoreBlock (its context menu) frames the block: the target of the view becomes the block,
        and the cameras it left count as the program's (R01-09, «Casos límite»)."""

        from ogr_suprablock.gui.views.framing import BLOCK, KEYS

        self.framing = BLOCK
        canvas = self.view.canvas
        self._framed = {key: canvas.camera(key).copy() for key in KEYS if canvas.camera(key) is not None}

    def _view_chosen(self, _checked: bool = False) -> None:
        """A view of OGR-CoreBlock (perspective, plan, front, side), already in «Previous view», framed on the target
        of the view (R01-09, «Casos límite»): it always ends in the single panel."""

        self.frame_cameras(keys=("single",))

    def grab_image(self):
        if self.view is not None:
            return self.view.render_image(max(self.width(), 200), max(self.height(), 200))
        return self.grab().toImage()

    # ------------------------------------------------------------ clicks (RF-3)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt API)
        if event.type() == QEvent.Type.Resize and self.view is not None and watched is self.view.canvas:
            self._resized(event.oldSize(), event.size())
        elif event.type() == QEvent.Type.MouseButtonPress:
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
