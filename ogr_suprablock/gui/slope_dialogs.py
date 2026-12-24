# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""«Slope > Geometry…» and «Slope > Properties…» (spec 002, RF-13 to RF-17b, RF-20; plan, «Diálogos
con las piezas de OGR-CoreBlock 016», «Figura explicativa», «Resaltado»).

Each editor is a widget with ``values()``, ``invalid_reason()`` and ``changed``, put in the dialog of
OGR-CoreBlock 016 (``EditorDialog``: Apply, OK and Cancel, grey with the reason while a datum is
bad). The numbers are ``ValueBox``: the unit of the project next to the number, checked while it is
written, selected on entering, Escape only in the box (B8, B12). Their ranges come from the table of
the core (``core.slope.model.FIELDS``), so the dialog says what the file and the API say (RF-16).

The figure is a sketch, not to scale: an oblique view of the slope with its dimensions and angles
named with ``tr()``. The field under the pointer, or the one with the focus, is drawn thicker in the
accent colour (RF-14).
"""

from __future__ import annotations

import math

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ogr_coreblock.ui.editors.fields import ValueBox
from ogr_coreblock.ui.editors.model import Units
from ogr_coreblock.units import Quantity
from ogr_ui.i18n import tr
from ogr_ui.themes import current_theme, theme_color
from ogr_suprablock.api import units as unit_systems
from ogr_suprablock.core.messages import ProjectError
from ogr_suprablock.core.slope.geometry import slope_geometry
from ogr_suprablock.core.probabilistic.distribution import of as distribution_of
from ogr_suprablock.core.slope.model import (
    DIP_DIP_DIRECTION,
    DISTRIBUTED,
    FISHER,
    FISHER_K,
    FISHER_STD,
    Slope,
    field_of,
    turned_upper_face,
)
from ogr_suprablock.core.slope.section import SLOPE
from ogr_suprablock.gui import analysis_off

QUANTITIES = {"angle": Quantity.ANGLE, "length": Quantity.LENGTH, "area": Quantity.AREA,
              "unit_weight": Quantity.UNIT_WEIGHT, "coordinate": Quantity.COORDINATE, "stress": Quantity.STRESS}
#: the strength of the intact rock (spec 018, RF-3): field, label (a text of the interface)
ROCK_FIELDS = (("rock_friction_angle", "Friction angle"), ("rock_cohesion", "Cohesion"),
               ("rock_tensile_strength", "Tensile strength"))

#: the field a box or a mark of the figure stands for, as ``group.name``; the boxes that make a datum
#: automatic stand for that datum, the crack box for the crack
FIGURE_KEYS = ("origin", "face.dip", "face.dip_direction", "face.height", "face.overhanging", "face.length",
               "upper_face.dip", "upper_face.dip_direction", "upper_face.bench_width", "base.inclination",
               "tension_crack.exists", "tension_crack.distance", "tension_crack.minimum_area")
#: the three boxes of the origin
ORIGIN_KEYS = ("origin.x", "origin.y", "origin.z")
_SAME_MARK = {"face.use_default_length": "face.length", "upper_face.use_default_bench_width": "upper_face.bench_width",
              "tension_crack.dip": "tension_crack.exists", "tension_crack.dip_direction": "tension_crack.exists",
              "tension_crack.use_minimum_area": "tension_crack.minimum_area"}


def mark_of(key: str) -> str:
    """The mark of the figure a field stands for."""

    return _SAME_MARK.get(key, key)


def units_of(key: str) -> Units:
    return Units(system=unit_systems.system(key))


def _number_box(group: str, name: str, units: Units, value: float) -> ValueBox:
    rule = field_of(group, name).rule
    box = ValueBox(quantity=QUANTITIES[field_of(group, name).quantity], units=units, minimum=rule.low,
                   maximum=rule.high, include_minimum=rule.include_low, include_maximum=rule.include_high)
    box.set_internal(value)
    box.setObjectName(f"{group}.{name}")
    return box


def _heading(text: str) -> QLabel:
    label = QLabel(text)
    font = label.font()
    font.setBold(True)
    label.setFont(font)
    return label


def _note(text: str) -> QLabel:
    """A short note in the muted colour, under the data it speaks of (review R01-40, RF-1)."""

    label = QLabel(text)
    label.setWordWrap(True)
    label.setStyleSheet(f"color: {theme_color('muted')};")
    return label


def _say(box: QWidget, reason: str) -> None:
    """A field off says why (B6): in its tip, and in the status bar of the window."""

    box.setProperty("disabled_reason", reason)
    box.setToolTip(reason)
    box.setStatusTip(reason)


# ------------------------------------------------------------ the figure (RF-13, RF-14)


class SlopeFigure(QWidget):
    """The sketch of the slope with its dimensions; :meth:`highlight` draws one of them in the
    accent colour."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.highlighted = ""
        self.overhanging = False
        self.crack = False
        #: mark → the rectangle of its label, as last drawn (for the tests and the hover)
        self.labels: dict[str, QRectF] = {}
        self.setMinimumSize(QSize(440, 440))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def highlight(self, key: str) -> None:
        mark = mark_of(key) if key else ""
        if mark != self.highlighted:
            self.highlighted = mark
            self.update()

    def set_state(self, overhanging: bool, crack: bool) -> None:
        if (overhanging, crack) != (self.overhanging, self.crack):
            self.overhanging, self.crack = overhanging, crack
            self.update()

    # ---- drawing
    #: the sketch, in units of the figure (not to scale): crest length, height, bench width, how far the
    #: toe is in front of the crest (behind it when it overhangs), and the distance of the crack
    LENGTH, HEIGHT, BENCH, REACH, OVERHANG, CRACK = 1.0, 0.78, 0.62, 0.30, -0.22, 0.30

    def _project(self, x: float, y: float, z: float) -> QPointF:
        """Oblique view: x along the crest to the right, y back from the crest (drawn up and to the
        right), z up."""

        scale = min(self.width() / 1.85, self.height() / 1.6)
        ox = (self.width() - scale * (self.LENGTH + 0.5 * self.BENCH)) / 2.0 + 0.10 * scale
        oy = self.height() * 0.47
        return QPointF(ox + scale * (x + 0.5 * y), oy - scale * (z + 0.5 * y))

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt API)
        dark = current_theme() == "dark"
        ink = QColor("#e0e0e0" if dark else theme_color("ink"))
        accent = QColor(theme_color("accent"))
        face_fill = QColor("#6b5a43" if dark else "#dcc7a3")
        upper_fill = QColor("#57482f" if dark else "#c4a77d")
        side_fill = QColor("#4a3d29" if dark else "#e8dcc6")
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#1e1e1e" if dark else theme_color("canvas_bg")))
        self.labels = {}

        length, height, bench = self.LENGTH, self.HEIGHT, self.BENCH
        reach = self.OVERHANG if self.overhanging else self.REACH
        p = self._project

        def pen(mark: str, width: float = 1.4, dashed: bool = False) -> QPen:
            chosen = self.highlighted == mark
            result = QPen(accent if chosen else ink, width * (2.2 if chosen else 1.0))
            if dashed:
                result.setStyle(Qt.PenStyle.DashLine)
            return result

        def polygon(points, fill, mark=""):
            painter.setBrush(fill)
            painter.setPen(pen(mark, 1.2) if mark else QPen(ink, 1.0))
            painter.drawPolygon(QPolygonF(list(points)))
            painter.setBrush(Qt.BrushStyle.NoBrush)

        # the slope face, the upper face and the section at the right end (the visible side)
        polygon((p(0, 0, 0), p(length, 0, 0), p(length, -reach, -height), p(0, -reach, -height)), face_fill,
                "face.overhanging")
        polygon((p(0, 0, 0), p(length, 0, 0), p(length, bench, 0), p(0, bench, 0)), upper_fill)
        polygon((p(length, 0, 0), p(length, -reach, -height), p(length, bench, -height), p(length, bench, 0)),
                side_fill)
        toe = p(length, -reach, -height)

        # the slope face: its dip in the section, and its dip direction down the face
        self._arc(painter, toe, p(length, bench, -height), p(length, 0, 0), "face.dip", pen)
        self._label(painter, toe + QPointF(-4, 18), "face.dip", tr("Slope face dip"), pen, align="left")
        tail, tip = p(0.30, -0.08 * reach, -0.25 * height), p(0.30, -0.55 * reach, -0.62 * height)
        self._arrow(painter, tail, tip, "face.dip_direction", pen)
        self._label(painter, tip + QPointF(6, 2), "face.dip_direction", tr("Dip direction"), pen, align="left")

        # the upper face: its dip direction, towards the crest, and its dip at the back
        tail, tip = p(0.30, 0.52 * bench, 0), p(0.30, 0.12 * bench, 0)
        self._arrow(painter, tail, tip, "upper_face.dip_direction", pen)
        self._label(painter, tail + QPointF(-6, -4), "upper_face.dip_direction", tr("Dip direction"), pen,
                    align="right")
        corner = p(length, bench, 0)
        self._arc(painter, corner, p(length, bench, -height), p(0, bench, 0), "upper_face.dip", pen, radius=16)
        self._label(painter, corner + QPointF(-4, -10), "upper_face.dip", tr("Upper face dip"), pen, align="left")

        # the overall base inclination of toppling: from the toe up to the upper face, in the section
        run = min(-reach + height / math.tan(math.radians(36.0)), bench)
        exit_point = p(length, run, -height + (run + reach) * math.tan(math.radians(36.0)))
        painter.setPen(pen("base.inclination", 1.4, dashed=True))
        painter.drawLine(toe, exit_point)
        self._label(painter, (toe + exit_point) / 2.0 + QPointF(10, 6), "base.inclination",
                    tr("Overall base inclination (toppling)"), pen, align="left")

        # dimensions: height on the left, length under the toe, bench width beside the right end
        front = -max(reach, 0.0) - 0.16  # in front of the crest and of the toe
        self._dimension(painter, p(0, front, 0), p(0, front, -height), "face.height",
                        tr("Slope height"), pen, side="left")
        self._dimension(painter, p(0, -reach, -height - 0.14), p(length, -reach, -height - 0.14), "face.length",
                        tr("Slope length"), pen, side="below")
        self._dimension(painter, p(length + 0.13, 0, 0.0), p(length + 0.13, bench, 0.0), "upper_face.bench_width",
                        tr("Bench width"), pen, side="right")

        # the tension crack: a trace on the upper face and down the section; its distance from the crest
        if self.crack:
            top = (p(0, self.CRACK, 0), p(length, self.CRACK, 0))
            low = p(length, self.CRACK + 0.06, -0.36 * height)
            if self.highlighted == "tension_crack.minimum_area":
                painter.setBrush(QColor(accent.red(), accent.green(), accent.blue(), 90))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawPolygon(QPolygonF([top[0], top[1], low, p(0, self.CRACK + 0.06, -0.36 * height)]))
                painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(pen("tension_crack.exists", 1.8))
            painter.drawLine(top[0], top[1])
            painter.drawLine(top[1], low)
            self._label(painter, low + QPointF(8, 2), "tension_crack.exists", tr("Tension crack"), pen, align="left")
            self._label(painter, low + QPointF(8, 20), "tension_crack.minimum_area", tr("Minimum area"), pen,
                        align="left")
            self._dimension(painter, p(-0.06, 0, 0), p(-0.06, self.CRACK, 0), "tension_crack.distance",
                            tr("Distance from crest"), pen, side="left")

        # the origin, the mid-point of the crest
        origin = p(length / 2.0, 0, 0)
        painter.setPen(pen("origin", 1.4))
        painter.setBrush(accent if self.highlighted == "origin" else ink)
        painter.drawEllipse(origin, 3.5, 3.5)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        self._label(painter, origin + QPointF(4, 16), "origin", tr("Origin"), pen, align="left")
        if self.overhanging:
            self._label(painter, p(0.5, -reach, -height) + QPointF(0, -14), "face.overhanging", tr("Overhanging"),
                        pen, align="center")
        painter.end()

    def _label(self, painter: QPainter, at: QPointF, mark: str, text: str, pen, align: str = "left",
               vertical: bool = False) -> None:
        """``text`` beside ``at``: starting there (left), ending there (right) or centred on it; kept
        inside the figure. Its rectangle is kept for the tests."""

        font = QFont(self.font())
        font.setBold(self.highlighted == mark)
        painter.setFont(font)
        painter.setPen(pen(mark))
        metrics = QFontMetrics(font)
        width, height = metrics.horizontalAdvance(text) + 4, metrics.height()
        if vertical:
            box = QRectF(at.x() - height, at.y() - width / 2.0, height, width)
            box.moveTop(min(max(box.top(), 2.0), self.height() - box.height() - 2.0))
            box.moveLeft(max(box.left(), 2.0))
            painter.save()
            painter.translate(box.center())
            painter.rotate(-90)
            painter.drawText(QRectF(-width / 2.0, -height / 2.0, width, height), Qt.AlignmentFlag.AlignCenter, text)
            painter.restore()
        else:
            left = {"left": at.x(), "right": at.x() - width, "center": at.x() - width / 2.0}[align]
            box = QRectF(left, at.y() - height / 2.0, width, height)
            box.moveLeft(min(max(box.left(), 2.0), self.width() - box.width() - 2.0))
            box.moveTop(min(max(box.top(), 2.0), self.height() - box.height() - 2.0))
            painter.drawText(box, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)
        self.labels.setdefault(mark, box)

    def _dimension(self, painter, a: QPointF, b: QPointF, mark: str, text: str, pen, side: str) -> None:
        painter.setPen(pen(mark, 1.2))
        painter.drawLine(a, b)
        self._head(painter, a, b)
        self._head(painter, b, a)
        middle = (a + b) / 2.0
        if side == "left":
            self._label(painter, middle + QPointF(-4, 0), mark, text, pen, vertical=True)
        elif side == "below":
            self._label(painter, middle + QPointF(0, 14), mark, text, pen, align="center")
        else:
            self._label(painter, middle + QPointF(8, 0), mark, text, pen, align="left")

    @staticmethod
    def _head(painter, tip: QPointF, tail: QPointF) -> None:
        dx, dy = tip.x() - tail.x(), tip.y() - tail.y()
        size = math.hypot(dx, dy) or 1.0
        ux, uy = dx / size, dy / size
        for turn in (0.45, -0.45):
            c, s = math.cos(turn), math.sin(turn)
            painter.drawLine(tip, QPointF(tip.x() - 8 * (ux * c - uy * s), tip.y() - 8 * (ux * s + uy * c)))

    def _arrow(self, painter, tail: QPointF, tip: QPointF, mark: str, pen) -> None:
        painter.setPen(pen(mark, 1.6))
        painter.drawLine(tail, tip)
        self._head(painter, tip, tail)

    @staticmethod
    def _arc(painter, centre: QPointF, towards_a: QPointF, towards_b: QPointF, mark: str, pen,
             radius: float = 26.0) -> None:
        """The arc of an angle at ``centre`` between the directions to two points."""

        def angle(point: QPointF) -> float:
            return math.degrees(math.atan2(-(point.y() - centre.y()), point.x() - centre.x()))

        start, end = angle(towards_a), angle(towards_b)
        span = (end - start + 540.0) % 360.0 - 180.0
        painter.setPen(pen(mark, 1.4))
        path = QPainterPath()
        rect = QRectF(centre.x() - radius, centre.y() - radius, 2 * radius, 2 * radius)
        path.arcMoveTo(rect, start)
        path.arcTo(rect, start, span)
        painter.drawPath(path)


class _Pointer(QObject):
    """RF-14: the pointer on a field, or the focus in it, highlights its mark; when the pointer
    leaves, the field with the focus has it again."""

    def __init__(self, editor: "SlopeGeometryEditor") -> None:
        super().__init__(editor)
        self.editor = editor

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt API)
        key = watched.property("figure_key")
        if key:
            kind = event.type()
            if kind in (QEvent.Type.Enter, QEvent.Type.FocusIn):
                self.editor.figure.highlight(key)
                if kind == QEvent.Type.FocusIn:
                    self.editor.focused = key
            elif kind == QEvent.Type.Leave:
                self.editor.figure.highlight(self.editor.focused)
        return False


# ------------------------------------------------------------ the geometry (RF-13, RF-16, RF-17, RF-17b)


class SlopeGeometryEditor(QWidget):
    """The fields of «Slope Geometry» on the left, the figure on the right. ``slope`` is what
    ``slope_get`` gives (written, internal units) and ``units`` the key of the project's system. In a probabilistic
    analysis (spec 012, RF-2) each datum that takes a distribution has its button beside it. ``analyses``: the analyses
    on (all when None); the overall base inclination, which only the toppling uses, and the tension crack, which only
    the wedge and the planar failure use, are grey with the analyses that use them off (review R01-40, RF-1)."""

    changed = Signal()

    def __init__(self, slope: dict, units: str, parent=None, probabilistic: bool = False, swept: bool = False,
                 analyses=None) -> None:
        super().__init__(parent)
        self.units = units_of(units)
        #: review R01-40, RF-1: whether an analysis that uses the base and the crack is on
        self.base_used = analysis_off.used(analyses, "toppling")
        self.crack_used = analysis_off.used(analyses, "wedge", "planar")
        self.slope = SLOPE.read(slope, "slope")
        self.probabilistic = probabilistic
        #: key → the button of the distribution of that datum (spec 012)
        self.distributions: dict = {}
        self.focused = ""
        self.boxes: dict[str, ValueBox] = {}
        self.checks: dict[str, QCheckBox] = {}
        self.labels: dict[str, str] = {}  # key → the name of its row, translated
        #: review R02-23, RF-1: the length written, while its box shows the automatic one (None while it shows it)
        self._written_length: float | None = None
        #: review R02-23, RF-3: the dip direction of the face the upper face was last seen with
        self._followed = self.slope.face.dip_direction
        self.figure = SlopeFigure()
        self._pointer = _Pointer(self)

        fields = QVBoxLayout()
        fields.setSpacing(4)
        # the origin, three coordinates in a row
        origin_row = QHBoxLayout()
        for i, key in enumerate(ORIGIN_KEYS):
            box = ValueBox(quantity=Quantity.COORDINATE, units=self.units)
            box.set_internal(self.slope.origin[i])
            box.setObjectName(key)
            self._watch(box, "origin")
            self.boxes[key] = box
            self.labels[key] = tr("Origin point")
            origin_row.addWidget(box)
        form = self._group(fields, tr("Origin point"))
        form.addRow(tr("Origin point"), origin_row)

        face = self._group(fields, tr("Slope face"))
        self._number(face, "face", "dip", tr("Dip"))
        self._number(face, "face", "dip_direction", tr("Dip direction"))
        self._number(face, "face", "height", tr("Height"))
        self._check(face, "face", "overhanging", tr("Overhanging"))
        #: where the slope faces and the angle of its face in section (RF-17b)
        self.facing = QLabel()
        self.facing.setObjectName("facing")
        self.facing.setWordWrap(True)
        self.facing.setStyleSheet(f"color: {theme_color('muted')};")
        face.addRow("", self.facing)
        self._check(face, "face", "use_default_length", tr("Use default length"))
        # review R01-25, RF-2: what the box means, always shown (the dialog keeps its size); review R02-04, RF-2: the
        # length in the units of the project («25 ft»)
        length = unit_systems.short(self.slope.automatic_length, "length", self.units.system.key)
        automatic = QLabel(tr("With the default length the planar failure and the toppling take {length} of slope; "
                              "the wedges are not limited").format(length=length))
        automatic.setObjectName("automatic_length")
        automatic.setWordWrap(True)
        automatic.setStyleSheet(f"color: {theme_color('muted')};")
        face.addRow("", automatic)
        self._number(face, "face", "length", tr("Length"))

        upper = self._group(fields, tr("Upper face"))
        self._number(upper, "upper_face", "dip", tr("Dip"))
        # review R02-23, RF-3: beside the direction (a row of its own would make the dialog higher); hidden, it keeps its
        # room
        self.follow_button = QPushButton()
        self.follow_button.setObjectName("follow_face")
        self.follow_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        policy = self.follow_button.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        policy.setHorizontalPolicy(QSizePolicy.Policy.Maximum)
        self.follow_button.setSizePolicy(policy)
        self.follow_button.setText(self._follow_text(360.0))
        self.follow_button.setVisible(False)
        self.follow_button.clicked.connect(self.follow_face)
        self._number(upper, "upper_face", "dip_direction", tr("Dip direction"), self.follow_button)
        # review R01-29, RF-1: a negative dip written is offered turned. The button takes no focus (the box with the
        # number keeps it); hidden, it keeps its height (R01-15: the dialog does not change height)
        self.turn_button = QPushButton()
        self.turn_button.setObjectName("turn_upper_face")
        self.turn_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        policy = self.turn_button.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        policy.setHorizontalPolicy(QSizePolicy.Policy.Maximum)
        self.turn_button.setSizePolicy(policy)
        # a text from the start: the height it keeps hidden is that of the button with its text
        self.turn_button.setText(self._turn_text((90.0, 180.0), (-90.0, 360.0)))
        self.turn_button.setToolTip(tr("The same plane with a positive dip. It is turned from the dip direction written "
                                       "now: write that direction first"))  # review R02-23, RF-2
        self.turn_button.setVisible(False)
        self.turn_button.clicked.connect(self.turn_upper_face)
        # in a holder always shown: a form drops the spacing of a row whose field is hidden
        holder = QWidget()
        holder_layout = QHBoxLayout(holder)
        holder_layout.setContentsMargins(0, 0, 0, 0)
        holder_layout.addWidget(self.turn_button)
        holder_layout.addStretch(1)
        upper.addRow("", holder)
        self._check(upper, "upper_face", "use_default_bench_width", tr("Use default bench width"))
        self._number(upper, "upper_face", "bench_width", tr("Bench width"))

        base = self._group(fields, tr("Overall base inclination (for toppling)"))
        self._number(base, "base", "inclination", tr("Inclination"))
        # review R01-40, RF-1: said under it while the toppling is off (the settings do not change with the dialog open)
        self.base_note = _note(analysis_off.reason("toppling"))
        self.base_note.setObjectName("base_note")
        self.base_note.setVisible(not self.base_used)
        base.addRow("", self.base_note)

        crack_box = QCheckBox(tr("Tension crack exists"))
        crack_box.setChecked(self.slope.tension_crack.exists)
        crack_box.setObjectName("tension_crack.exists")
        crack_box.setFont(_heading("").font())
        crack_box.toggled.connect(self._changed)
        self._watch(crack_box, "tension_crack.exists")
        self.checks["tension_crack.exists"] = crack_box
        fields.addSpacing(6)
        fields.addWidget(crack_box)
        crack = QFormLayout()
        crack.setVerticalSpacing(3)
        fields.addLayout(crack)
        self._number(crack, "tension_crack", "dip", tr("Dip"))
        self._number(crack, "tension_crack", "dip_direction", tr("Dip direction"))
        self._crack_statistics(crack)
        self._number(crack, "tension_crack", "distance", tr("Distance from crest"))
        self._check(crack, "tension_crack", "use_minimum_area", tr("Define minimum area"))
        self._number(crack, "tension_crack", "minimum_area", tr("Minimum area"))
        self.crack_note = _note(analysis_off.reason("wedge", "planar"))  # review R01-40, RF-1
        self.crack_note.setObjectName("crack_note")
        self.crack_note.setVisible(not self.crack_used)
        crack.addRow("", self.crack_note)
        #: spec 013, RF-17: with the bench design on, the dip of the face and the bench width are not sampled
        self.swept_note = None
        if probabilistic and swept:
            text = tr("The bench design is on: it sweeps the dip of the face and gives the bench width, so their "
                      "distributions are kept and not sampled")
            self.swept_note = QLabel(text)
            self.swept_note.setObjectName("swept_note")
            self.swept_note.setWordWrap(True)
            self.swept_note.setStyleSheet(f"color: {theme_color('muted')};")
            fields.addSpacing(6)
            fields.addWidget(self.swept_note)
            for key in ("face.dip", "upper_face.bench_width"):
                if key in self.distributions:
                    self.distributions[key].setToolTip(text)
        fields.addStretch(1)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(fields, 0)
        layout.addWidget(self.figure, 1)
        self._update()

    # ---- building
    def _group(self, fields: QVBoxLayout, title: str) -> QFormLayout:
        fields.addSpacing(6)
        fields.addWidget(_heading(title))
        form = QFormLayout()
        form.setVerticalSpacing(3)
        fields.addLayout(form)
        return form

    def _watch(self, widget: QWidget, key: str) -> None:
        widget.setProperty("figure_key", key)
        widget.installEventFilter(self._pointer)
        inner = getattr(widget, "lineEdit", None)
        inner = inner() if inner is not None else None  # a combo that is not editable has none
        if inner is not None:
            inner.setProperty("figure_key", key)
            inner.installEventFilter(self._pointer)

    def _number(self, form: QFormLayout, group: str, name: str, label: str, beside_it: QWidget | None = None) -> None:
        """The row of a datum; ``beside_it``, a widget at its right."""

        key = f"{group}.{name}"
        box = _number_box(group, name, self.units, getattr(getattr(self.slope, group), name))
        box.valueChanged.connect(self._changed)
        box.reason_changed.connect(self._changed)
        self._watch(box, key)
        self.boxes[key] = box
        self.labels[key] = label
        if self.probabilistic and key in DISTRIBUTED:  # spec 012, RF-2
            from ogr_suprablock.gui.probabilistic.distribution import beside

            row, button = beside(box, key, QUANTITIES[field_of(group, name).quantity], self.units,
                                 distribution_of(self.slope.distributions, key), lambda label=label: label)
            button.changed.connect(self.changed)
            self.distributions[key] = button
            if beside_it is not None:
                row.layout().addWidget(beside_it)
            form.addRow(label, row)
            return
        if beside_it is None:
            form.addRow(label, box)
            return
        row = QHBoxLayout()
        row.addWidget(box, 1)
        row.addWidget(beside_it)
        form.addRow(label, row)

    # ---- how the orientation of the crack varies (review R02-25, RF-1)
    #: the deviation (degrees) proposed for a crack that has none yet
    DEVIATION = 10.0

    def _crack_statistics(self, form: QFormLayout) -> None:
        """In a probabilistic analysis: the dip and the dip direction each with its distribution, or a Fisher
        distribution of the plane, with a deviation or a K (one box for each, the one in use shown)."""

        self.crack_method = None
        if not self.probabilistic:
            return
        found = self.slope.crack_statistics
        self.crack_method, self.crack_option = QComboBox(), QComboBox()
        self.crack_method.setObjectName("crack_statistics.method")
        self.crack_option.setObjectName("crack_statistics.fisher_option")
        for combo, items, chosen in (
                (self.crack_method, ((tr("Distributions of dip and dip direction"), DIP_DIP_DIRECTION),
                                     (tr("Fisher distribution"), FISHER)), found.method),
                (self.crack_option, ((tr("Standard deviation"), FISHER_STD), (tr("Fisher K"), FISHER_K)),
                 found.fisher_option)):
            for text, value in items:
                combo.addItem(text, value)
            combo.setCurrentIndex(combo.findData(chosen))
            self._watch(combo, "tension_crack.exists")
        self.crack_dispersion = {FISHER_STD: ValueBox(quantity=Quantity.ANGLE, units=self.units, minimum=0.0),
                                 FISHER_K: ValueBox(quantity=Quantity.DIMENSIONLESS, units=self.units, minimum=0.0)}
        given = self.DEVIATION if found.fisher is None else found.fisher
        if found.fisher is None and found.fisher_option == FISHER_K:
            given = self._converted(given, FISHER_K)
        row = QHBoxLayout()
        row.addWidget(self.crack_option)
        for option, box in self.crack_dispersion.items():
            box.set_internal(given if option == found.fisher_option else self._converted(given, option))
            box.setObjectName(f"crack_statistics.fisher:{option}")
            box.setVisible(option == found.fisher_option)
            box.valueChanged.connect(self._changed)
            box.reason_changed.connect(self._changed)
            self._watch(box, "tension_crack.exists")
            row.addWidget(box, 1)
        form.addRow(tr("Orientation varies by"), self.crack_method)
        form.addRow(tr("Fisher dispersion"), row)
        self.crack_method.currentIndexChanged.connect(self._changed)
        self.crack_option.currentIndexChanged.connect(self._crack_option_chosen)

    @staticmethod
    def _converted(value: float, option: str) -> float:
        """The dispersion in the other ``option``: K = (81°/θ)² (Butler 1992, OGR-CoreBlock 010); 0, a fixed plane, is
        0 in both."""

        from ogr_coreblock.statistics import fisher_deviation, fisher_k

        if not value > 0.0:
            return 0.0
        return float((fisher_k if option == FISHER_K else fisher_deviation)(value).value[0])

    def _crack_option_chosen(self, *_args) -> None:
        """RF-1c: the same dispersion, written the other way."""

        option = self.crack_option.currentData()
        other = self.crack_dispersion[FISHER_STD if option == FISHER_K else FISHER_K]
        if not other.invalid_reason():
            self.crack_dispersion[option].set_internal(self._converted(other.internal_value(), option))
        for key, box in self.crack_dispersion.items():
            box.setVisible(key == option)
        self._changed()

    def _update_crack_statistics(self, crack: bool) -> None:
        """Grey, saying why: all of it without the crack, the dispersion with the distributions apart, and those
        distributions with Fisher (RF-1b), which keep what they had."""

        if self.crack_method is None:
            return
        fisher = self.crack_method.currentData() == FISHER
        off = analysis_off.reason("wedge", "planar") if not self.crack_used else \
            "" if crack else tr("Tick «Tension crack exists» to define the crack")
        only = off or ("" if fisher else tr("Only with the Fisher distribution"))
        for widget, reason in ((self.crack_method, off), (self.crack_option, only),
                               *((box, only) for box in self.crack_dispersion.values())):
            widget.setEnabled(not reason)
            _say(widget, reason)
        if not off:
            for key in ("tension_crack.dip", "tension_crack.dip_direction"):
                self.distributions[key].setEnabled(not fisher)
                self.distributions[key].setToolTip(
                    tr("With the Fisher distribution the plane varies as a whole: this distribution is kept and not "
                       "sampled") if fisher else tr("Statistical distribution"))

    def _crack_values(self) -> dict:
        option = self.crack_option.currentData()
        method = self.crack_method.currentData()
        kept = method == FISHER or self.slope.crack_statistics.fisher is not None  # the one proposed is not written
        return {"method": method, "fisher_option": option,
                "fisher": self.crack_dispersion[option].internal_value() if kept else None}

    def _check(self, form: QFormLayout, group: str, name: str, label: str) -> None:
        key = f"{group}.{name}"
        box = QCheckBox(label)
        box.setObjectName(key)
        box.setChecked(getattr(getattr(self.slope, group), name))
        box.toggled.connect(self._changed)
        self._watch(box, key)
        self.checks[key] = box
        form.addRow("", box)

    # ---- state
    def _changed(self, *_args) -> None:
        self._update()
        self.changed.emit()

    def _update(self) -> None:
        """The fields a box turns off say why (B6), the figure follows the boxes, and the line under
        «Overhanging» says where the slope faces (RF-17b)."""

        checked = {key: box.isChecked() for key, box in self.checks.items()}
        self._show_length(checked["face.use_default_length"])
        self._enable("face.length", not checked["face.use_default_length"],
                     tr("Untick «Use default length» to give a length"))
        self._enable("upper_face.bench_width", not checked["upper_face.use_default_bench_width"],
                     tr("Untick «Use default bench width» to give a bench width"))
        # review R01-40, RF-1: the data only analyses off use are grey, saying which ones use them; their value is kept
        self._enable("base.inclination", self.base_used, analysis_off.reason("toppling"))
        crack = checked["tension_crack.exists"]
        crack_keys = ("tension_crack.dip", "tension_crack.dip_direction", "tension_crack.distance",
                      "tension_crack.use_minimum_area")
        if not self.crack_used:
            for key in ("tension_crack.exists", *crack_keys, "tension_crack.minimum_area"):
                self._enable(key, False, analysis_off.reason("wedge", "planar"))
        else:
            self._enable("tension_crack.exists", True, "")
            for key in crack_keys:
                self._enable(key, crack, tr("Tick «Tension crack exists» to define the crack"))
            self._enable("tension_crack.minimum_area", crack and checked["tension_crack.use_minimum_area"],
                         tr("Tick «Tension crack exists» and «Define minimum area» to give a minimum area")
                         if not crack else tr("Tick «Define minimum area» to give a minimum area"))
        self._update_crack_statistics(crack)
        self.figure.set_state(checked["face.overhanging"], crack)
        geometry = None
        if not self._box_reason():
            try:
                geometry = slope_geometry(SLOPE.merged(self.slope, self._shape(), "slope"))
            except ProjectError:
                geometry = None
        if geometry is not None and not geometry.problems:
            self.facing.setText(tr("The slope faces {facing}; its face is at {angle} in section").format(
                facing=self.units.text(geometry.facing, Quantity.ANGLE),
                angle=self.units.text(geometry.face_angle, Quantity.ANGLE)))
        else:
            self.facing.setText("")
        turned = self._turned_upper_face()
        self.turn_button.setVisible(turned is not None)
        if turned is not None:
            self.turn_button.setText(self._turn_text(turned, (self.boxes["upper_face.dip"].internal_value(),
                                                              self.boxes["upper_face.dip_direction"].internal_value())))
        followed = self._face_to_follow()
        self.follow_button.setVisible(followed is not None)
        if followed is not None:
            self.follow_button.setText(self._follow_text(followed))
            self.follow_button.setToolTip(tr("The slope face no longer has the dip direction of the upper face, {direction}: "
                                             "turn the upper face with it").format(
                direction=self.units.text(self._followed, Quantity.ANGLE)))

    # ---- the automatic length (review R02-23, RF-1)
    def _show_length(self, automatic: bool) -> None:
        """With the automatic length its box shows the length computed with, and the one written is kept apart: it comes
        back with the box unticked, and it is what the project keeps (spec 002)."""

        box = self.boxes["face.length"]
        if automatic and self._written_length is None:
            self._written_length = self.slope.face.length if box.invalid_reason() else box.internal_value()
            box.set_internal(self.slope.automatic_length)
        elif not automatic and self._written_length is not None:
            written, self._written_length = self._written_length, None
            box.set_internal(written)

    # ---- the upper face that stays behind (review R02-23, RF-3)
    def _follow_text(self, direction: float) -> str:
        return tr("Turn to {direction} too").format(direction=self.units.text(direction, Quantity.ANGLE))

    def _face_to_follow(self) -> float | None:
        """The new dip direction of the face, when the upper face still has the one the face had; None otherwise."""

        face, upper = self.boxes["face.dip_direction"], self.boxes["upper_face.dip_direction"]
        if face.invalid_reason() or upper.invalid_reason():
            return None
        direction = face.internal_value()
        return direction if direction != self._followed and upper.internal_value() == self._followed else None

    def follow_face(self) -> None:
        """Turn the upper face to the dip direction of the slope face."""

        direction = self._face_to_follow()
        if direction is None:
            return
        self._followed = direction
        self.boxes["upper_face.dip_direction"].set_internal(direction)
        self._changed()

    # ---- a negative dip of the upper face (review R01-29, RF-1)
    def _turn_text(self, turned: tuple[float, float], written: tuple[float, float]) -> str:
        """Both planes: the one it leaves and the one written, whose direction may still be that of a new project (review
        R02-23, RF-2)."""

        dip, direction, before, towards = (self.units.text(v, Quantity.ANGLE) for v in (*turned, *written))
        return tr("Use {dip} towards {direction} (it is {before} towards {towards})").format(
            dip=dip, direction=direction, before=before, towards=towards)

    def _turned_upper_face(self) -> tuple[float, float] | None:
        """The upper face turned, when a negative dip is written in its box: the dip positive and the dip direction
        turned 180° (``turned_upper_face``); None otherwise.

        Since OGR-CoreBlock v0.1.18 the box keeps the number written out of its range, and gives it, also when the
        focus leaves it (review R01-29, RF-2); a text that is no number gives the last valid one, never negative."""

        box, direction = self.boxes["upper_face.dip"], self.boxes["upper_face.dip_direction"]
        if not box.invalid_reason() or direction.invalid_reason():
            return None
        return turned_upper_face(box.internal_value(), direction.internal_value())

    def turn_upper_face(self) -> None:
        """Write the upper face turned in its two boxes (review R01-29, RF-1)."""

        turned = self._turned_upper_face()
        if turned is None:
            return
        self.boxes["upper_face.dip"].set_internal(turned[0])
        self.boxes["upper_face.dip_direction"].set_internal(turned[1])
        self._changed()

    def _enable(self, key: str, on: bool, reason: str) -> None:
        widget = self.boxes.get(key) or self.checks[key]
        widget.setEnabled(on)
        if on:
            widget.setProperty("disabled_reason", "")
            widget.setStatusTip("")
            if key in self.checks:
                widget.setToolTip("")
        else:
            _say(widget, reason)

    def _box_reason(self) -> str:
        for key, box in self.boxes.items():
            reason = box.invalid_reason()
            if not reason:
                continue
            turned = self._turned_upper_face() if key == "upper_face.dip" else None
            if turned is not None:  # review R01-29, RF-1: how it is written
                return tr("{field}: {reason}; an upper face that goes down away from the crest is written with a "
                          "positive dip and the dip direction turned 180°: {dip} towards {direction}").format(
                    field=tr("Upper face dip"), reason=reason, dip=self.units.text(turned[0], Quantity.ANGLE),
                    direction=self.units.text(turned[1], Quantity.ANGLE))
            return tr("{field}: {reason}").format(field=self.labels[key], reason=reason)
        if self.crack_method is not None:
            box = self.crack_dispersion[self.crack_option.currentData()]
            if box.isEnabled() and box.invalid_reason():
                return tr("{field}: {reason}").format(field=tr("Fisher dispersion"), reason=box.invalid_reason())
        return ""

    # ---- what the dialog asks
    def values(self) -> dict:
        """The geometry, in internal units, as ``slope_geometry_set`` takes it."""

        out: dict = {"origin": [self.boxes[key].internal_value() for key in ORIGIN_KEYS]}
        for group in ("face", "upper_face", "base", "tension_crack"):
            out[group] = {}
        for key, box in self.boxes.items():
            group, _, name = key.partition(".")
            if group != "origin":
                out[group][name] = box.internal_value()
        if self._written_length is not None:  # review R02-23, RF-1
            out["face"]["length"] = self._written_length
        for key, box in self.checks.items():
            group, _, name = key.partition(".")
            out[group][name] = box.isChecked()
        if self.distributions:  # spec 012, RF-2
            from ogr_suprablock.gui.probabilistic.distribution import written

            out["distributions"] = written(self.distributions)
        if self.crack_method is not None:  # review R02-25, RF-1
            out["crack_statistics"] = self._crack_values()
        return out

    def _shape(self) -> dict:
        """The values without the distributions, which ``SLOPE.merged`` takes whole."""

        return {k: v for k, v in self.values().items() if k != "distributions"}

    def invalid_reason(self) -> str:
        """Why the dialog cannot be applied: a value out of range (RF-16), or faces that make no slope
        (RF-17); empty when it can."""

        reason = self._box_reason()
        if reason:
            return reason
        try:
            slope = SLOPE.merged(self.slope, self._shape(), "slope")
        except ProjectError as error:
            return error.said.render(tr)
        problems = slope_geometry(slope).problems
        return problems[0].render(tr) if problems else ""

    def set_units(self, units: str) -> None:
        self.units = units_of(units)
        for box in self.boxes.values():
            box.set_units(self.units)
        for button in self.distributions.values():
            button.set_units(self.units)
        if self.crack_method is not None:
            for box in self.crack_dispersion.values():
                box.set_units(self.units)
        self._update()


# ------------------------------------------------------------ the properties (RF-11, RF-15)


class SlopePropertiesEditor(QWidget):
    """«Slope Properties»: the unit weight of the rock on the page «Material Strength», with the strength of the intact
    rock of the block flexure toppling (spec 018, RF-3: grey, saying why, with the block toppling, ``flexure`` False),
    and the water of the slope on the page «Water Parameters» (spec 007, RF-22; as the reference, capture 043).
    ``water`` is what ``slope_get`` gives; one step «Slope properties» takes both. In a probabilistic analysis the unit
    weight, the rock and the water have the buttons of their distributions (spec 012, RF-2). ``analyses``: the analyses
    on (all when None): with the toppling off the rock says it, and with the wedge and the planar failure off, the
    water of the crack (review R01-40, RF-1). ``filled``: the critical planar block, for the level of the water «percent
    filled» (review R02-23, RF-4)."""

    changed = Signal()

    def __init__(self, slope: dict, units: str, water: dict | None = None, parent=None,
                 probabilistic: bool = False, flexure: bool = False, analyses=None, filled=None) -> None:
        super().__init__(parent)
        from ogr_suprablock.core.water.model import Water
        from ogr_suprablock.core.water.section import WATER
        from ogr_suprablock.gui.water_dialogs import WaterEditor

        self.units = units_of(units)
        current = SLOPE.read(slope, "slope") if slope else Slope()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        material = QWidget()
        page = QVBoxLayout(material)
        page.addWidget(_heading(tr("Material strength")))
        form = QFormLayout()
        page.addLayout(form)
        self.unit_weight = _number_box("material", "unit_weight", self.units, current.material.unit_weight)
        self.unit_weight.valueChanged.connect(self.changed)
        self.unit_weight.reason_changed.connect(self.changed)
        self.distributions: dict = {}
        if probabilistic:  # spec 012, RF-2
            from ogr_suprablock.gui.probabilistic.distribution import beside

            row, button = beside(self.unit_weight, "material.unit_weight", Quantity.UNIT_WEIGHT, self.units,
                                 distribution_of(current.distributions, "material.unit_weight"),
                                 lambda: tr("Unit weight"))
            button.changed.connect(self.changed)
            self.distributions["material.unit_weight"] = button
            form.addRow(tr("Unit weight"), row)
        else:
            form.addRow(tr("Unit weight"), self.unit_weight)
        # spec 018, RF-3: the intact rock with Mohr-Coulomb, only for the block flexure toppling
        page.addWidget(_heading(tr("Shear strength of the intact rock (Mohr-Coulomb)")))
        rock = QFormLayout()
        page.addLayout(rock)
        # review R01-40, RF-1: with the toppling off, its reason first (it is the one to settle first)
        toppling = analysis_off.used(analyses, "toppling")
        flexure = flexure and toppling
        self.flexure = flexure
        self.rock: dict[str, ValueBox] = {}
        why = "" if flexure else tr("Only the block flexure toppling uses it: choose it in «Project Settings > "
                                    "Toppling»") if toppling else analysis_off.reason("toppling")
        for name, label in ROCK_FIELDS:
            box = _number_box("material", name, self.units, getattr(current.material, name))
            box.valueChanged.connect(self.changed)
            box.reason_changed.connect(self.changed)
            box.setEnabled(flexure)
            box.setToolTip(why)
            box.setProperty("disabled_reason", why)
            self.rock[name] = box
            key = f"material.{name}"
            if probabilistic and flexure:  # their distributions only where they are used (spec 012, RF-2)
                from ogr_suprablock.gui.probabilistic.distribution import beside

                quantity = QUANTITIES[field_of("material", name).quantity]
                row, button = beside(box, key, quantity, self.units, distribution_of(current.distributions, key),
                                     lambda text=label: tr(text))
                button.changed.connect(self.changed)
                self.distributions[key] = button
                rock.addRow(tr(label), row)
            else:
                rock.addRow(tr(label), box)
        self.rock_note = QLabel(why)
        self.rock_note.setWordWrap(True)
        self.rock_note.setVisible(not flexure)
        page.addWidget(self.rock_note)
        page.addStretch(1)
        self.tabs.addTab(material, tr("Material Strength"))
        self.water = WaterEditor(water if water is not None else WATER.write(Water()), self.units,
                                 current.tension_crack.exists, probabilistic=probabilistic,
                                 crack_used=analysis_off.used(analyses, "wedge", "planar"),
                                 toe=-current.face.height, filled=filled)
        self.water.changed.connect(self.changed)
        self.tabs.addTab(self.water, tr("Water Parameters"))

    def values(self) -> dict:
        out = {"material": {"unit_weight": self.unit_weight.internal_value(),
                            **{name: box.internal_value() for name, box in self.rock.items()}},
               "water": self.water.values()}
        if self.distributions or self.water.distributions:  # spec 012, RF-2
            from ogr_suprablock.gui.probabilistic.distribution import written

            out["distributions"] = {**written(self.distributions), **written(self.water.distributions)}
        return out

    def invalid_reason(self) -> str:
        reason = self.unit_weight.invalid_reason()
        if reason:
            return tr("{field}: {reason}").format(field=tr("Unit weight"), reason=reason)
        for name, label in ROCK_FIELDS:
            box = self.rock[name]
            reason = box.invalid_reason() if box.isEnabled() else ""
            if reason:
                return tr("{field}: {reason}").format(field=tr(label), reason=reason)
        return self.water.invalid_reason()

    def set_units(self, units: str) -> None:
        self.units = units_of(units)
        self.unit_weight.set_units(self.units)
        for box in self.rock.values():
            box.set_units(self.units)
        self.water.set_units(self.units)
