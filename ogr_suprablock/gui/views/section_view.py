# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The 2D section of the block in view (spec 010, RF-4, RF-5, RF-22, RF-26, RF-27; plan, «Sección 2D con QPainter»).

It draws the :class:`~ogr_suprablock.core.views.section2d.Section` of the core: the rock, the block (or the toppling
blocks in the colours and letters of their modes), the water, the forces to scale from their points, the thrust line
and the dimensions, whose labels never cover each other (each one is moved along its line, then away from it, until it
touches none placed before). The pointer gives the coordinates in the frame of spec 007. With «Add Phreatic Surface»
the clicks are the points of the surface: Enter, a double click or the context menu finish, Escape cancels and «t»
opens the table of coordinates (RF-26).
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QAction, QColor, QFont, QFontMetricsF, QImage, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QMenu, QWidget

from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color

from ogr_suprablock.gui.views.common import MODE_COLOURS, mode_letter

#: the force kinds the options switch (RF-5): kind → (option, colour key)
FORCE_OPTIONS = {"water": ("water_forces", "water_force"), "seismic": ("seismic_force", "seismic_force"),
                 "external": ("external_forces", "external_force"), "support": ("external_forces", "external_force"),
                 "driving": ("driving_normal", None), "normal": ("driving_normal", None), "weight": (None, None)}


#: the names of the forces at the tips of their arrows (RF-5)
FORCE_NAMES = {"weight": lambda: tr("Weight"), "water": lambda: tr("Water"), "seismic": lambda: tr("Seismic"),
               "external": lambda: tr("External"), "support": lambda: tr("Bolts"), "driving": lambda: tr("Driving"),
               "normal": lambda: tr("Normal")}


class SectionView(QWidget):
    status = Signal(str)
    surface_drawn = Signal(list)
    table_requested = Signal(list)
    drawing_finished = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("section_view")
        self.setMinimumSize(240, 200)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.section = None
        self.display = None
        self.write = lambda value, quantity: f"{value:.2f}"
        self.drawing: list | None = None
        self._cursor: QPointF | None = None
        self.labels: list[QRectF] = []  # where the last paint put the labels of the dimensions (a test reads them)
        self.drawn_forces: list[str] = []

    # ------------------------------------------------------------ data

    def set_section(self, section, display, write) -> None:
        """The section, the display options (the frozen mapping of the project) and how a value is written with its
        unit (``write(value, quantity)``)."""

        self.section = section
        self.display = display
        self.write = write
        self.update()

    # ------------------------------------------------------------ frame

    def _transform(self, width: float, height: float):
        x0, z0, x1, z1 = self.section.extent
        margin = 0.12 * max(x1 - x0, z1 - z0, 1.0)
        x0, x1, z0, z1 = x0 - margin, x1 + margin, z0 - margin, z1 + margin
        scale = min(width / max(x1 - x0, 1e-9), height / max(z1 - z0, 1e-9))
        ox = (width - scale * (x1 - x0)) / 2.0 - scale * x0
        oz = (height - scale * (z1 - z0)) / 2.0 + scale * z1
        return scale, ox, oz

    def to_screen(self, x: float, z: float, width: float | None = None, height: float | None = None) -> QPointF:
        scale, ox, oz = self._transform(width or self.width(), height or self.height())
        return QPointF(ox + scale * x, oz - scale * z)

    def to_model(self, point: QPointF) -> tuple[float, float]:
        scale, ox, oz = self._transform(self.width(), self.height())
        return (point.x() - ox) / scale, (oz - point.y()) / scale

    # ------------------------------------------------------------ painting

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt API)
        painter = QPainter(self)
        self.paint_into(painter, float(self.width()), float(self.height()))
        painter.end()

    def render_image(self, width: int = 800, height: int = 600) -> QImage:
        image = QImage(width, height, QImage.Format.Format_ARGB32)
        image.fill(QColor(theme_color("canvas_bg")))
        painter = QPainter(image)
        self.paint_into(painter, float(width), float(height))
        painter.end()
        return image

    def paint_into(self, painter: QPainter, width: float, height: float) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        ink = QColor(theme_color("ink"))
        painter.fillRect(QRectF(0, 0, width, height), QColor(theme_color("canvas_bg")))
        self.labels = []
        self.drawn_forces = []
        if self.section is None or not self.section.rock:
            painter.setPen(ink)
            painter.drawText(QRectF(0, 0, width, height), Qt.AlignmentFlag.AlignCenter, tr("No section to show"))
            return
        s, display = self.section, self.display
        colours, view2d = display["colours"], display["view2d"]

        def pt(p):
            return self.to_screen(p[0], p[1], width, height)

        def polygon(points):
            return QPolygonF([pt(p) for p in points])

        # the water first, under the rock (RF-27)
        if s.ponded is not None and view2d["fill_water"]:
            level, x_from, x_to = s.ponded
            water = QColor(colours["ponded_water"])
            water.setAlpha(110)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(water)
            painter.drawPolygon(polygon([(x_from, s.toe[1]), (x_to, s.toe[1]), (x_to, level), (x_from, level)]))
        rock = QColor(colours["slope"])
        painter.setPen(QPen(ink, 1.2))
        painter.setBrush(rock)
        painter.drawPolygon(polygon(s.rock))
        # the blocks
        for mode, outline in s.blocks:
            if not outline:
                continue
            colour = QColor(colours[MODE_COLOURS[mode]] if mode in MODE_COLOURS else colours["block"])
            painter.setPen(QPen(ink, 1.5))
            painter.setBrush(colour)
            poly = polygon(outline)
            painter.drawPolygon(poly)
            if mode in MODE_COLOURS:
                painter.setPen(ink)
                centre = poly.boundingRect().center()
                painter.drawText(QRectF(centre.x() - 12, centre.y() - 8, 24, 16), Qt.AlignmentFlag.AlignCenter,
                                 mode_letter(mode))
        # the phreatic surface and its prolongation, dashed (RF-27)
        if s.phreatic:
            painter.setPen(QPen(QColor(colours["phreatic_surface"]), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPolyline(polygon(s.phreatic))
            dashed = QPen(QColor(colours["phreatic_surface"]), 1.5, Qt.PenStyle.DashLine)
            painter.setPen(dashed)
            for a, b in s.phreatic_extension:
                painter.drawLine(pt(a), pt(b))
        # the thrust line (RF-5)
        if s.thrust_line and view2d["thrust_line"]:
            painter.setPen(QPen(ink, float(view2d["thrust_width"]), Qt.PenStyle.DashDotLine))
            painter.drawPolyline(polygon(s.thrust_line))
        self._paint_forces(painter, s, colours, view2d, width, height, ink)
        if view2d["dimensions"]:
            self._paint_dimensions(painter, s, width, height, ink)
        # the phreatic surface being drawn (RF-26)
        if self.drawing is not None:
            pen = QPen(QColor(colours["phreatic_surface"]), 2, Qt.PenStyle.DashLine)
            painter.setPen(pen)
            points = [pt(p) for p in self.drawing]
            if self._cursor is not None:
                points.append(self._cursor)
            if len(points) >= 2:
                painter.drawPolyline(QPolygonF(points))
            painter.setBrush(QColor(colours["phreatic_surface"]))
            for p in points[:len(self.drawing)]:
                painter.drawEllipse(p, 3, 3)

    def _paint_forces(self, painter, s, colours, view2d, width, height, ink) -> None:
        shown = []
        for force in s.forces:
            option, colour_key = FORCE_OPTIONS.get(force.kind, (None, None))
            if option is not None and not view2d[option]:
                continue
            if force.kind == "weight" and not view2d["driving_normal"]:
                continue
            shown.append((force, colour_key))
        if not shown:
            return
        x0, z0, x1, z1 = s.extent
        size = max(x1 - x0, z1 - z0)
        largest = max(math.hypot(*f.vector) for f, _ in shown) or 1.0
        named: set = set()
        for force, colour_key in shown:
            magnitude = math.hypot(*force.vector)
            if magnitude <= 0.0:
                continue
            length = float(view2d["force_scale"]) * 0.25 * size * magnitude / largest
            dx, dz = force.vector[0] / magnitude * length, force.vector[1] / magnitude * length
            colour = QColor(colours[colour_key]) if colour_key else ink
            start = self.to_screen(force.point[0], force.point[1], width, height)
            end = self.to_screen(force.point[0] + dx, force.point[1] + dz, width, height)
            painter.setPen(QPen(colour, 2))
            painter.drawLine(start, end)
            angle = math.atan2(end.y() - start.y(), end.x() - start.x())
            head = QPolygonF([end, QPointF(end.x() - 9 * math.cos(angle - 0.4), end.y() - 9 * math.sin(angle - 0.4)),
                              QPointF(end.x() - 9 * math.cos(angle + 0.4), end.y() - 9 * math.sin(angle + 0.4))])
            painter.setBrush(colour)
            painter.drawPolygon(head)
            self.drawn_forces.append(force.kind)
            if force.kind in FORCE_NAMES and force.kind not in named:
                named.add(force.kind)  # one label per kind: the toppling has many arrows of the same kind
                text = FORCE_NAMES[force.kind]()
                metrics = QFontMetricsF(painter.font())
                w, h = metrics.horizontalAdvance(text) + 6.0, metrics.height() + 2.0
                box = self._place(QRectF(end.x() + 4.0, end.y() - h / 2.0, w, h), (math.cos(angle), math.sin(angle)),
                                  width, height)
                self.labels.append(box)
                self._label(painter, box, text, colour)

    def _place(self, rect: QRectF, along: tuple[float, float], width: float, height: float) -> QRectF:
        """``rect`` moved along ``along`` (then across it) until it overlaps no label placed before and stays in the
        view."""

        bounds = QRectF(0, 0, width, height)
        ax, ay = along
        tries = [(0.0, 0.0)]
        for step in range(1, 30):
            d = step * 6.0
            tries += [(ax * d, ay * d), (-ax * d, -ay * d), (-ay * d, ax * d), (ay * d, -ax * d)]
        for dx, dy in tries:
            moved = rect.translated(dx, dy)
            if not bounds.contains(moved):
                continue
            if not any(moved.intersects(other) for other in self.labels):
                return moved
        return rect

    def _paint_dimensions(self, painter, s, width, height, ink) -> None:
        font = QFont(painter.font())
        font.setPointSizeF(max(7.0, font.pointSizeF() - 1.0))
        painter.setFont(font)
        metrics = QFontMetricsF(font)
        for dim in s.dimensions:
            text = f"{tr(dim.title)} {self.write(dim.value, dim.quantity)}"
            if dim.kind == "length":
                a = self.to_screen(*dim.start, width, height)
                b = self.to_screen(*dim.end, width, height)
                dx, dy = b.x() - a.x(), b.y() - a.y()
                length = math.hypot(dx, dy)
                if length < 1.0:
                    continue
                ux, uy = dx / length, dy / length
                nx, ny = -uy, ux
                scale, _, _ = self._transform(width, height)
                off = dim.offset * scale
                a2 = QPointF(a.x() + nx * off, a.y() + ny * off)
                b2 = QPointF(b.x() + nx * off, b.y() + ny * off)
                pen = QPen(ink, 0.8)
                painter.setPen(pen)
                painter.drawLine(a, a2)
                painter.drawLine(b, b2)
                painter.drawLine(a2, b2)
                for end, sign in ((a2, 1.0), (b2, -1.0)):
                    painter.drawLine(end, QPointF(end.x() + sign * (ux * 6 + nx * 3), end.y() + sign * (uy * 6 + ny * 3)))
                    painter.drawLine(end, QPointF(end.x() + sign * (ux * 6 - nx * 3), end.y() + sign * (uy * 6 - ny * 3)))
                centre = QPointF((a2.x() + b2.x()) / 2.0, (a2.y() + b2.y()) / 2.0)
                along = (ux, uy)
            else:
                vertex = self.to_screen(*dim.start, width, height)
                radius = 34.0
                painter.setPen(QPen(ink, 0.8))
                rect = QRectF(vertex.x() - radius, vertex.y() - radius, 2 * radius, 2 * radius)
                painter.drawArc(rect, int(dim.from_angle * 16), int((dim.to_angle - dim.from_angle) * 16))
                middle = math.radians((dim.from_angle + dim.to_angle) / 2.0)
                centre = QPointF(vertex.x() + (radius + 14) * math.cos(middle),
                                 vertex.y() - (radius + 14) * math.sin(middle))
                along = (math.cos(middle), -math.sin(middle))
            w, h = metrics.horizontalAdvance(text) + 6.0, metrics.height() + 2.0
            box = self._place(QRectF(centre.x() - w / 2.0, centre.y() - h / 2.0, w, h), along, width, height)
            self.labels.append(box)
            self._label(painter, box, text, ink)

    @staticmethod
    def _label(painter, box: QRectF, text: str, ink: QColor) -> None:
        """A label on a box of the colour of the canvas, so that it reads over the rock and the lines in both themes."""

        back = QColor(theme_color("canvas_bg"))
        back.setAlpha(215)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(back)
        painter.drawRoundedRect(box, 3, 3)
        painter.setPen(ink)
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, text)

    # ------------------------------------------------------------ the pointer and the phreatic surface (RF-22, RF-26)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if self.section is None or not self.section.rock:
            return
        x, z = self.to_model(event.position())
        self.status.emit(tr("x = {x}, z = {z}").format(x=self.write(x, "coordinate"), z=self.write(z, "coordinate")))
        if self.drawing is not None:
            self._cursor = event.position()
            self.update()

    def start_drawing(self) -> None:
        self.drawing = []
        self._cursor = None
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setFocus()
        self.status.emit(tr("Click the points of the phreatic surface from left to right; Enter finishes, Escape "
                            "cancels, T opens the table"))
        self.update()

    def add_point(self, x: float, z: float) -> bool:
        """A point of the surface being drawn; one that does not go to the right of the last is refused (spec 007)."""

        if self.drawing is None:
            return False
        if self.drawing and not x > self.drawing[-1][0]:
            self.status.emit(tr("Each point must be to the right of the one before"))
            return False
        self.drawing.append((float(x), float(z)))
        self.update()
        return True

    def finish_drawing(self) -> None:
        if self.drawing is None:
            return
        points = list(self.drawing)
        self.stop_drawing()
        if len(points) >= 2:
            self.surface_drawn.emit([list(p) for p in points])
        else:
            self.status.emit(tr("A phreatic surface needs two points or more"))

    def stop_drawing(self) -> None:
        self.drawing = None
        self._cursor = None
        self.unsetCursor()
        self.drawing_finished.emit()
        self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if self.drawing is not None and event.button() == Qt.MouseButton.LeftButton:
            self.add_point(*self.to_model(event.position()))
            return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if self.drawing is not None:
            self.finish_drawing()
            return
        super().mouseDoubleClickEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if self.drawing is not None:
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self.finish_drawing()
                return
            if event.key() == Qt.Key.Key_Escape:
                self.stop_drawing()  # Escape ends only the drawing (B8)
                return
            if event.key() == Qt.Key.Key_T:
                points = [list(p) for p in self.drawing]
                self.stop_drawing()
                self.table_requested.emit(points)
                return
        super().keyPressEvent(event)

    def contextMenuEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if self.drawing is None:
            return super().contextMenuEvent(event)
        menu = QMenu(self)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        finish = QAction(tr("Finish the Phreatic Surface"), menu)
        finish.triggered.connect(self.finish_drawing)
        cancel = QAction(tr("Cancel"), menu)
        cancel.triggered.connect(self.stop_drawing)
        menu.addAction(finish)
        menu.addAction(cancel)
        menu.popup(event.globalPos())  # popup, not exec: nothing waits (AGENTS.md)

