# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The 3D view of one failure in a tab (spec 010, RF-2 to RF-4, RF-7, RF-8, RF-15).

The view of OGR-CoreBlock 015 with, over it, the title the program gives (the failure and its factor of safety, or why
there is none) and, under it, the block in view («Block 2»). A frame marks the active view in «All Analyses». A click
makes it active; a double click asks for the tab of its failure or, on a bolt, for its data (R02-17). Until
VTK is loaded (in the background, decision 9) the view is a label that says so; the data given meanwhile is kept and drawn when it arrives.

R01-09: the view frames the whole slope (``frame="all"`` of OGR-CoreBlock v0.1.12: the blocks and the surroundings it
draws), or the blocks when it is asked to, after each data it is given and when it changes size; OGR-CoreBlock keeps the
centre of a camera the user has turned, moved or brought closer, and what fits across the short side of the view.
"""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from ogr_ui.i18n import tr

#: what the view frames (R01-09): the whole slope, the blocks and the surroundings it draws (the solid of the slope,
#: the phreatic surface, the ponded water), or the blocks; the values are those of ``View3DOptions.frame``
SLOPE = "all"
TARGETS = {"slope": SLOPE, "block": "blocks"}


class AnalysisPane(QFrame):
    activated = Signal(str)
    opened = Signal(str)
    bolt_opened = Signal(str)  # R02-17, RF-3: the pattern or spot bolt of a bolt double-clicked («pattern:1»)
    status = Signal(str)
    chosen = Signal(str)  # the key of a block clicked in the view
    look_chosen = Signal(dict)  # R02-28: what the user chose in the menu of the view, as the options «view3d» name it

    def __init__(self, analysis: str, parent=None) -> None:
        super().__init__(parent)
        self.analysis = analysis
        self.setObjectName(f"pane_{analysis}")
        self.setFrameShape(QFrame.Shape.Box)
        self.setLineWidth(2)
        self.view = None
        #: review R01-25, RF-8: while a spot bolt is placed, what a left click on the view is given, (start,
        #: direction) of its line of sight; None otherwise
        self.pick = None
        self._picked = False  # the last click was for ``pick``: a double click is that click twice, no order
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
        # R02-28, RF-3: the orders of the view the project keeps too; ``triggered`` is only what the user chooses
        for action, option in (("wireframe", "wireframe"), ("show_edges", "edges")):
            self.view.actions()[action].triggered.connect(
                lambda checked=False, name=option: self.look_chosen.emit({name: bool(checked)}))
        # R01-09, RF-4: the first picture and each calculation frame the whole slope (set before any data: setting it
        # moves no camera, the next framing uses it)
        self.view.set_options(replace(self.view.options(), frame=SLOPE))
        layout = self.layout()
        layout.replaceWidget(self.placeholder, self.view)
        self.placeholder.hide()
        if self._data is not None:
            self.view.set_data(self._data)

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
            self.view.set_options(replace(self.view.options(), opacity=opacity))

    def set_edges(self, shown: bool) -> None:
        self._look(show_edges=shown)

    def set_look(self, view3d) -> None:
        """The edges, the wireframe and the width of the edges of the options «view3d» (R02-28, RF-3)."""

        self._look(show_edges=bool(view3d["edges"]), wireframe=bool(view3d["wireframe"]),
                   edge_width=float(view3d["edge_width"]))

    def _look(self, **changes) -> None:
        if self.view is None:
            return
        options = replace(self.view.options(), **changes)
        if options != self.view.options():
            self.view.set_options(options)

    # ------------------------------------------------------------ what the view frames (R01-09)

    def frame(self, target: str) -> None:
        """«Zoom to Slope» or «Zoom to Block» (R01-09, RF-3): frame ``target`` now, the cameras before kept for
        «Previous view», and after each calculation and each change of size from now on (RF-2, RF-4). They are
        «Zoom to fit all» and «Zoom to fit» of OGR-CoreBlock, which leave the target in the options of the view."""

        if target not in TARGETS:
            raise ValueError(f"there is no target {target!r}: one of {tuple(TARGETS)}")
        if self.view is None:
            return
        if TARGETS[target] == SLOPE:
            self.view.zoom_fit_all()
        else:
            self.view.zoom_fit()

    def framing(self) -> str:
        """What the view frames now (R01-09): «slope» or «block»."""

        frame = self.view.options().frame if self.view is not None else SLOPE
        return next(name for name, value in TARGETS.items() if value == frame)

    def grab_image(self):
        if self.view is not None:
            return self.view.render_image(max(self.width(), 200), max(self.height(), 200))
        return self.grab().toImage()

    # ------------------------------------------------------------ clicks (RF-3)

    def line_of_sight(self, pos):
        """(start, unit direction) of the line of sight through ``pos`` of the canvas (review R01-25, RF-8), with the
        camera of the panel under it (OGR-CoreBlock 015: ``panels``, ``camera`` and ``ray``); None off every panel."""

        from ogr_coreblock.ui.view3d.camera import ray

        if self.view is None:
            return None
        canvas = self.view.canvas
        for key, _view, rect in canvas.panels():
            if rect.contains(pos):
                return ray(canvas.camera(key), pos.x() - rect.left(), pos.y() - rect.top(), rect.width(),
                           rect.height())
        return None

    def bolt_at(self, pos) -> str:
        """The pattern or spot bolt of the bolt drawn under ``pos`` of the canvas («pattern:1»; R02-17, RF-3), or ""."""

        found = self.view.segment_at(pos, "tip") if self.view is not None else None
        if found is None:
            return ""
        layer = next((s for s in self.view.data().segments if s.key == found[0]), None)
        sources = getattr(layer, "sources", ())
        return sources[found[1]] if found[1] < len(sources) else ""

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt API)
        if self.pick is not None and self.view is not None and watched is self.view.canvas and event.type() in (
                QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease) and \
                event.button() == Qt.MouseButton.LeftButton:
            # review R01-25, RF-8: the click places the bolt and is no turn of the camera nor a choice of block
            if event.type() == QEvent.Type.MouseButtonPress:
                self._picked = True
                self.activated.emit(self.analysis)
                found = self.line_of_sight(event.position())
                if found is not None:
                    self.pick(*found)
            return True
        if event.type() == QEvent.Type.MouseButtonPress:
            self._picked = False
            self.activated.emit(self.analysis)
        elif event.type() == QEvent.Type.MouseButtonDblClick:
            if self._picked:
                return True
            bolt = self.bolt_at(event.position()) if self.view is not None and watched is self.view.canvas and \
                event.button() == Qt.MouseButton.LeftButton else ""
            if bolt:
                self.bolt_opened.emit(bolt)
                return True
            self.opened.emit(self.analysis)
            return True
        return super().eventFilter(watched, event)

    def mousePressEvent(self, event) -> None:  # noqa: N802 (Qt API)
        self.activated.emit(self.analysis)
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802 (Qt API)
        self.opened.emit(self.analysis)
