# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The 2D section of the block in view (spec 010, RF-4, RF-5, RF-22, RF-26, RF-27; plan, «Sección 2D con QPainter»).

It draws the :class:`~ogr_suprablock.core.views.section2d.Section` of the core: the rock, the block (or the toppling
blocks in the colours and letters of their modes), the water, the bolts, the forces to scale from their points, the
thrust line and the dimensions. Review R01-16: the labels go last, placed by ``section_labels.LabelLayout`` outside the
blocks, off the heads of the arrows and off each other, with a line to their anchor when they end up away from it
(RF-1, RF-4); the lines of the dimensions are moved to their left in the frame of the model, as the core gives them
(RF-4); the bolts, the level of the water given by an elevation and the phreatic surface the method does not use, thin
and dashed (RF-2). The pointer gives the coordinates in the frame of spec 007. With «Add Phreatic Surface»
the clicks are the points of the surface: Enter, a double click or the context menu finish, Escape cancels and «t»
opens the table of coordinates (RF-26).
"""

from __future__ import annotations

import math

from PySide6.QtCore import QLineF, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QAction, QColor, QFont, QFontMetricsF, QImage, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QMenu, QWidget

from ogr_ui.i18n import tr
from ogr_ui.themes import theme_color

from ogr_suprablock.core.views.geometry import diagram_height
from ogr_suprablock.gui.views.common import BOLT_COLOURS, MODE_COLOURS, mode_letter
from ogr_suprablock.gui.views.section_labels import LabelLayout

#: the force kinds the options switch (RF-5): kind → (option, colour key)
FORCE_OPTIONS = {"water": ("water_forces", "water_force"), "seismic": ("seismic_force", "seismic_force"),
                 "external": ("external_forces", "external_force"), "support": ("external_forces", "external_force"),
                 "driving": ("driving_normal", None), "normal": ("driving_normal", None), "weight": (None, None)}


#: the radius of the arc of an angle (px) and the length of its sides beyond it (R01-16, RF-4)
ARC_RADIUS, ARC_SIDE = 34.0, 10.0
#: the width of the largest pressure of the water on a joint, as a part of the height of the slope (R02-10, RF-6)
PRESSURE_WIDTH = 0.2
#: the length and the half angle of the head of an arrow (px, radians)
HEAD_LENGTH, HEAD_ANGLE = 9.0, 0.4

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
        self.bolts = None
        self.write = lambda value, quantity: f"{value:.2f}"
        self.drawing: list | None = None
        self._cursor: QPointF | None = None
        # what the last paint drew, for the tests (R01-16): the boxes of the labels and the lines to their anchors, the
        # arrows (start, tip, head), the lines and arcs of the dimensions (as polylines), the bolts and the level
        self.labels: list[QRectF] = []
        self.leaders: list[QLineF] = []
        self.drawn_forces: list[str] = []
        self.arrows: list[tuple[QPointF, QPointF, QPolygonF]] = []
        self.dimension_lines: list[list[QPointF]] = []
        self.drawn_bolts: list[QLineF] = []
        #: R02-11: the bonded lengths, and each stretch of a force diagram (its failure mode, its outline)
        self.drawn_bonded: list[QLineF] = []
        self.drawn_diagrams: list[tuple[str, QPolygonF]] = []
        self.drawn_water: list[QLineF] = []
        #: R02-10: the free surface inside the block and the diagrams of pressure on the joints, with their values
        self.drawn_surface: list[QPolygonF] = []
        self.drawn_pressure: list[QPolygonF] = []
        self.pressure_texts: list[str] = []

    # ------------------------------------------------------------ data

    def set_section(self, section, display, write, bolts=None) -> None:
        """The section, the display options (the frozen mapping of the project), how a value is written with its
        unit (``write(value, quantity)``) and how its bolts are drawn (``BoltDrawing`` of the core, R02-11; None: in the
        colour of a bolt with no property)."""

        self.section = section
        self.bolts = bolts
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
        self.labels, self.leaders, self.drawn_forces, self.arrows = [], [], [], []
        self.dimension_lines, self.drawn_bolts, self.drawn_water = [], [], []
        self.drawn_bonded, self.drawn_diagrams = [], []
        self.drawn_surface, self.drawn_pressure, self.pressure_texts = [], [], []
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
        layout = LabelLayout(width, height)
        # the blocks
        for mode, outline in s.blocks:
            if not outline:
                continue
            colour = QColor(colours[MODE_COLOURS[mode]] if mode in MODE_COLOURS else colours["block"])
            painter.setPen(QPen(ink, 1.5))
            painter.setBrush(colour)
            poly = polygon(outline)
            painter.drawPolygon(poly)
            layout.add_polygon(poly)  # R01-16, RF-1: no label over a block
            if mode in MODE_COLOURS:
                painter.setPen(ink)
                centre = poly.boundingRect().center()
                painter.drawText(QRectF(centre.x() - 12, centre.y() - 8, 24, 16), Qt.AlignmentFlag.AlignCenter,
                                 mode_letter(mode))
        # the phreatic surface and its prolongation, dashed (RF-27); one the method does not use, thin and dashed
        # (R01-16, RF-2: it is not the water of the calculation)
        water_colour = QColor(colours["phreatic_surface"])
        painter.setBrush(Qt.BrushStyle.NoBrush)
        if s.phreatic:
            painter.setPen(QPen(water_colour, 2) if s.phreatic_used else QPen(water_colour, 1.0, Qt.PenStyle.DashLine))
            painter.drawPolyline(polygon(s.phreatic))
            painter.setPen(QPen(water_colour, 1.5 if s.phreatic_used else 1.0, Qt.PenStyle.DashLine))
            for a, b in s.phreatic_extension:
                painter.drawLine(pt(a), pt(b))
        # the level of the water given by an elevation, inside the rock (R01-16, RF-2)
        painter.setPen(QPen(water_colour, 2))
        for a, b in s.water_level:
            line = QLineF(pt(a), pt(b))
            painter.drawLine(line)
            self.drawn_water.append(line)
        # the ponded water in the joints (R02-10, RF-6): its free surface in the block and its pressure on the joints
        for piece in s.joint_water:
            line = polygon(piece)
            painter.drawPolyline(line)
            self.drawn_surface.append(line)
        pressure_labels = self._paint_pressure(painter, s, colours, pt, layout) if view2d["water_forces"] else []
        # the bolts that act on the block, from the head, in the colour of their property and thicker along their bonded
        # length (R01-16, RF-2; R02-11, RF-2), over their force diagrams
        if display["results"]["force_diagrams"] and self.bolts is not None:
            self._paint_diagrams(painter, s, polygon)
        for bolt in s.bolts:
            line = QLineF(pt(bolt.head), pt(bolt.end))
            colour = QColor(BOLT_COLOURS[""] if self.bolts is None
                            else self.bolts.colour(bolt.property, BOLT_COLOURS[""]))
            painter.setPen(QPen(colour, 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(line)
            bonded = 0.0 if self.bolts is None else self.bolts.bonded(bolt.property, bolt.length)
            if bonded > 0.0:
                thick = QLineF(line.pointAt(1.0 - bonded / bolt.length), line.p2())
                painter.setPen(QPen(colour, 5.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
                painter.drawLine(thick)
                self.drawn_bonded.append(thick)
            self.drawn_bolts.append(line)
            layout.add_line(line.p1(), line.p2())
        # the thrust line (RF-5)
        if s.thrust_line and view2d["thrust_line"]:
            painter.setPen(QPen(ink, float(view2d["thrust_width"]), Qt.PenStyle.DashDotLine))
            painter.drawPolyline(polygon(s.thrust_line))
        force_labels = self._paint_forces(painter, s, colours, view2d, width, height, ink, layout)
        dimension_labels = self._paint_dimensions(painter, s, width, height, ink, layout) if view2d["dimensions"] else []
        self._paint_labels(painter, layout, dimension_labels + pressure_labels, force_labels)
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

    def _paint_diagrams(self, painter, s, polygon) -> None:
        """The force diagram of each bolt (R02-11, RF-1): a translucent band per failure mode standing on its line. The bolts that share a line on the section (a row of a pattern) are
        filled once, or the fills would add up to an opaque one."""

        lines = {}
        for bolt in s.bolts:
            place = tuple(round(v, 6) for v in (*bolt.head, *bolt.end))
            lines.setdefault((place, bolt.property, bolt.length), bolt)
        largest = self.bolts.largest((b.property, b.length) for b in lines.values())
        sizes = [math.hypot(max(x for x, _ in o) - min(x for x, _ in o), max(z for _, z in o) - min(z for _, z in o))
                 for _mode, o in s.blocks if o]
        if largest <= 0.0 or not sizes:
            return
        heads = {tuple(round(v, 6) for v in b.head) for b in lines.values()}
        # the largest block: the last one of a toppling may be a sliver
        scale = diagram_height([max(sizes)], [(x, 0.0, z) for x, z in sorted(heads)]) / largest
        for bolt in lines.values():
            dx, dz = bolt.end[0] - bolt.head[0], bolt.end[1] - bolt.head[1]
            size = math.hypot(dx, dz)
            if size <= 1e-9:  # a bolt square to the section
                continue
            nx, nz = (-dz / size, dx / size) if dx >= 0.0 else (dz / size, -dx / size)  # square to it, up
            for piece in self.bolts.pieces(bolt.property, bolt.length):
                foot = [(bolt.head[0] + x / bolt.length * dx, bolt.head[1] + x / bolt.length * dz)
                        for x, _ in piece.points]
                top = [(x + scale * f * nx, z + scale * f * nz) for (x, z), (_, f) in zip(foot, piece.points)]
                colour = QColor(BOLT_COLOURS[piece.failure])
                painter.setPen(QPen(colour, 1.0))
                fill = QColor(colour)
                fill.setAlpha(110)
                painter.setBrush(fill)
                outline = polygon([foot[0], *top, foot[-1]])
                painter.drawPolygon(outline)
                self.drawn_diagrams.append((piece.failure, outline))
        painter.setBrush(Qt.BrushStyle.NoBrush)

    def _paint_pressure(self, painter, s, colours, pt, layout: LabelLayout) -> list:
        """The pressure of the water on the plane and the crack of a planar block (R02-10, RF-6): a translucent band out
        of the block, as wide as the pressure, all to one scale; gives the values where it bends, to place."""

        largest = max((u for d in s.joint_pressure for _, u in d.points), default=0.0)
        if largest <= 0.0:
            return []
        heights = [z for _, z in s.profile]
        scale = PRESSURE_WIDTH * (max(heights) - min(heights)) / largest
        colour = QColor(colours["water_force"])
        fill = QColor(colour)
        fill.setAlpha(90)
        out = []
        for diagram in s.joint_pressure:
            nx, nz = diagram.outward
            foot = [pt(p) for p, _ in diagram.points]
            top = [pt((x + scale * u * nx, z + scale * u * nz)) for (x, z), u in diagram.points]
            painter.setPen(QPen(colour, 1.0))
            painter.setBrush(fill)
            band = QPolygonF([*foot, *reversed(top)])
            painter.drawPolygon(band)
            self.drawn_pressure.append(band)
            for a, b, (_, u) in zip(foot, top, diagram.points):
                if u <= 1e-9 * largest:
                    continue
                painter.drawLine(a, b)
                size = math.hypot(b.x() - a.x(), b.y() - a.y()) or 1.0
                text = self.write(u, "stress")
                self.pressure_texts.append(text)
                out.append((text, b, ((b.x() - a.x()) / size, (b.y() - a.y()) / size), colour, False, None))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        return out

    def _paint_forces(self, painter, s, colours, view2d, width, height, ink, layout: LabelLayout) -> list:
        """The arrows; their heads and shafts become obstacles of the labels (R01-16, RF-4: no label covers a head;
        before, the box of the name was painted 4 px right of the tip, over the head of an inclined arrow). Gives the
        names to place: one per kind of force, at its first arrow (the toppling has many of the same kind)."""

        shown = []
        for force in s.forces:
            option, colour_key = FORCE_OPTIONS.get(force.kind, (None, None))
            if option is not None and not view2d[option]:
                continue
            if force.kind == "weight" and not view2d["driving_normal"]:
                continue
            shown.append((force, colour_key))
        if not shown:
            return []
        x0, z0, x1, z1 = s.extent
        size = max(x1 - x0, z1 - z0)
        largest = max(math.hypot(*f.vector) for f, _ in shown) or 1.0
        named: set = set()
        names = []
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
            head = QPolygonF([end, QPointF(end.x() - HEAD_LENGTH * math.cos(angle - HEAD_ANGLE),
                                           end.y() - HEAD_LENGTH * math.sin(angle - HEAD_ANGLE)),
                              QPointF(end.x() - HEAD_LENGTH * math.cos(angle + HEAD_ANGLE),
                                      end.y() - HEAD_LENGTH * math.sin(angle + HEAD_ANGLE))])
            painter.setBrush(colour)
            painter.drawPolygon(head)
            self.arrows.append((start, end, head))
            self.drawn_forces.append(force.kind)
            layout.add_polygon(head)
            layout.add_line(start, end)
            if force.kind in FORCE_NAMES and force.kind not in named:
                named.add(force.kind)
                names.append((FORCE_NAMES[force.kind](), end, (math.cos(angle), math.sin(angle)), colour, False, None))
        return names

    def _paint_labels(self, painter, layout: LabelLayout, dimensions: list, forces: list) -> None:
        """The labels, last and over everything (R01-16, RF-1): the dimensions first (they are always read), then the
        names of the forces; each with a line to its anchor when it is away from it. An item: (text, anchor, preferred
        direction, colour, whether it may go on its anchor, the owner of its own lines)."""

        base = QFont(painter.font())
        small = QFont(base)
        small.setPointSizeF(max(7.0, base.pointSizeF() - 1.0))
        placed = []
        for font, items in ((small, dimensions), (base, forces)):
            metrics = QFontMetricsF(font)
            for text, anchor, prefer, colour, inline, owner in items:
                w, h = metrics.horizontalAdvance(text) + 6.0, metrics.height() + 2.0
                lines = len(layout.leaders)
                box = layout.place(anchor, w, h, prefer, centred=inline, owner=owner)
                placed.append((font, box, text, colour, layout.leaders[-1] if len(layout.leaders) > lines else None))
        self.labels = list(layout.labels)
        self.leaders = list(layout.leaders)
        for _font, _box, _text, colour, leader in placed:
            if leader is not None:
                painter.setPen(QPen(colour, 0.8))
                painter.drawLine(leader)
        for font, box, text, colour, _leader in placed:
            painter.setFont(font)
            self._label(painter, box, text, colour)
        painter.setFont(base)

    def _paint_dimensions(self, painter, s, width, height, ink, layout: LabelLayout) -> list:
        """The lines and arcs of the dimensions; gives their labels to place. Review R01-16, RF-4: a line is moved to its
        left in the frame of the model (z up), as ``Dimension`` says (the screen, y down, moved it to its right); an
        angle is drawn at its vertex with its two sides."""

        out = []
        pen = QPen(ink, 0.8)
        scale, _, _ = self._transform(width, height)
        first = len(self.dimension_lines)
        for number, dim in enumerate(s.dimensions):
            text = f"{tr(dim.title)} {self.write(dim.value, dim.quantity)}"
            owner = ("dimension", number)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            if dim.kind == "length":
                (sx, sz), (ex, ez) = dim.start, dim.end
                length = math.hypot(ex - sx, ez - sz)
                if length * scale < 1.0:
                    continue
                nx, nz = -(ez - sz) / length, (ex - sx) / length  # the left of the line, z up
                off = dim.offset
                a = self.to_screen(sx, sz, width, height)
                b = self.to_screen(ex, ez, width, height)
                a2 = self.to_screen(sx + nx * off, sz + nz * off, width, height)
                b2 = self.to_screen(ex + nx * off, ez + nz * off, width, height)
                painter.drawLine(a, a2)
                painter.drawLine(b, b2)
                painter.drawLine(a2, b2)
                dx, dy = b2.x() - a2.x(), b2.y() - a2.y()
                span = math.hypot(dx, dy) or 1.0
                ux, uy = dx / span, dy / span
                vx, vy = -uy, ux
                for end, sign in ((a2, 1.0), (b2, -1.0)):
                    painter.drawLine(end, QPointF(end.x() + sign * (ux * 6 + vx * 3), end.y() + sign * (uy * 6 + vy * 3)))
                    painter.drawLine(end, QPointF(end.x() + sign * (ux * 6 - vx * 3), end.y() + sign * (uy * 6 - vy * 3)))
                self.dimension_lines += [[a, a2], [b, b2], [a2, b2]]
                centre = QPointF((a2.x() + b2.x()) / 2.0, (a2.y() + b2.y()) / 2.0)
                away = (a2.x() - a.x(), a2.y() - a.y())
                norm = math.hypot(*away) or 1.0
                # on its line if there is room; else away from what it measures
                out.append((text, centre, (away[0] / norm, away[1] / norm), ink, True, owner))
            else:
                vertex = self.to_screen(*dim.start, width, height)
                radius = ARC_RADIUS * dim.radius
                rect = QRectF(vertex.x() - radius, vertex.y() - radius, 2 * radius, 2 * radius)
                painter.drawArc(rect, int(round(dim.from_angle * 16)), int(round((dim.to_angle - dim.from_angle) * 16)))
                arc = []
                for k in range(13):
                    angle = math.radians(dim.from_angle + (dim.to_angle - dim.from_angle) * k / 12.0)
                    arc.append(QPointF(vertex.x() + radius * math.cos(angle), vertex.y() - radius * math.sin(angle)))
                self.dimension_lines.append(arc)
                for side in (dim.from_angle, dim.to_angle):  # its two sides (R01-16, RF-4)
                    angle = math.radians(side)
                    tip = QPointF(vertex.x() + (radius + ARC_SIDE) * math.cos(angle),
                                  vertex.y() - (radius + ARC_SIDE) * math.sin(angle))
                    painter.drawLine(vertex, tip)
                    self.dimension_lines.append([vertex, tip])
                middle = math.radians((dim.from_angle + dim.to_angle) / 2.0)
                anchor = QPointF(vertex.x() + radius * math.cos(middle), vertex.y() - radius * math.sin(middle))
                out.append((text, anchor, (math.cos(middle), -math.sin(middle)), ink, False, owner))
            # its lines are soft obstacles of the labels of the other dimensions (R01-16, RF-1)
            for line in self.dimension_lines[first:]:
                for a, b in zip(line, line[1:]):
                    layout.add_line(a, b, width=3.0, owner=owner)
            first = len(self.dimension_lines)
        return out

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
        text = tr("x = {x}, z = {z}").format(x=self.write(x, "coordinate"), z=self.write(z, "coordinate"))
        if self.drawing is not None:
            # review R01-18, RF-2: while it draws, what to do stays beside the coordinates
            text = f"{text} · {self.drawing_prompt()}"
            self._cursor = event.position()
            self.update()
        self.status.emit(text)

    @staticmethod
    def drawing_prompt() -> str:
        return tr("Click the points of the phreatic surface from left to right; Enter finishes, Escape cancels, T "
                  "opens the table")

    def start_drawing(self) -> None:
        self.drawing = []
        self._cursor = None
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setFocus()
        self.status.emit(self.drawing_prompt())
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

    def stop_drawing(self, quiet: bool = False) -> None:
        """The drawing ends, however it ends: the status bar stops asking for points (review R01-18, RF-2: the text
        stayed in its place until the pointer moved over a section, for the rest of the session). ``quiet``: without
        ``drawing_finished``, for a view taken away while it draws."""

        self.drawing = None
        self._cursor = None
        self.unsetCursor()
        self.status.emit("")
        if not quiet:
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

