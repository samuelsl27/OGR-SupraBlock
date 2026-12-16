# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Where the labels of the 2D section go (review R01-16, RF-1 and RF-4; plan, decisions 1 to 3).

A label is placed around its anchor (the middle of the line of a dimension, the arc of an angle, the tip of an
arrow), in rings 6 px apart, starting with the direction it prefers. It takes the first place inside the view that
touches no **hard** obstacle (the blocks, the heads of the arrows, the labels already placed) nor a **soft** one (the
shafts of the arrows, the bolts, the lines of the other dimensions: an obstacle of the label's own ``owner`` does not
count); if there is none, the first that touches no hard obstacle; if there is none either
(a tiny view), the place it started from. A label that ends up away from its anchor is joined to it by a line.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QLineF, QPointF, QRectF
from PySide6.QtGui import QPainterPath, QPainterPathStroker, QPolygonF

#: the step between two rings of places and how many directions each ring tries
STEP = 6.0
DIRECTIONS = 16
#: a label further than this from its anchor gets a line to it (px)
LEADER = 3.0
#: how many rings further a place free of soft obstacles is looked for after one free of hard ones
SOFT_RINGS = 6


class LabelLayout:
    """The obstacles of one painting of the section and the labels placed on it (in screen pixels)."""

    def __init__(self, width: float, height: float, margin: float = 2.0) -> None:
        self.bounds = QRectF(margin, margin, width - 2.0 * margin, height - 2.0 * margin)
        self._hard: list[tuple[QRectF, QPainterPath, object]] = []
        self._soft: list[tuple[QRectF, QPainterPath, object]] = []
        self.labels: list[QRectF] = []
        self.leaders: list[QLineF] = []

    # ------------------------------------------------------------ obstacles

    def add_polygon(self, points, hard: bool = True, owner=None) -> None:
        """A closed polygon (a block, the head of an arrow)."""

        polygon = points if isinstance(points, QPolygonF) else QPolygonF([QPointF(*p) if not isinstance(p, QPointF)
                                                                         else p for p in points])
        if polygon.size() < 3:
            return
        path = QPainterPath()
        path.addPolygon(polygon)
        path.closeSubpath()
        (self._hard if hard else self._soft).append((path.boundingRect(), path, owner))

    def add_line(self, start: QPointF, end: QPointF, width: float = 4.0, hard: bool = False, owner=None) -> None:
        """A segment as wide as ``width`` px (the shaft of an arrow, a bolt)."""

        line = QPainterPath(start)
        line.lineTo(end)
        stroker = QPainterPathStroker()
        stroker.setWidth(width)
        path = stroker.createStroke(line)
        (self._hard if hard else self._soft).append((path.boundingRect(), path, owner))

    # ------------------------------------------------------------ placing

    @staticmethod
    def _hits(rect: QRectF, obstacles, owner) -> bool:
        for box, path, of in obstacles:
            if (owner is None or of != owner) and box.intersects(rect) and path.intersects(rect):
                return True
        return False

    def _free(self, rect: QRectF, soft: bool, owner=None) -> bool:
        if not self.bounds.contains(rect):
            return False
        if any(rect.intersects(other) for other in self.labels):
            return False
        if self._hits(rect, self._hard, owner):
            return False
        return not (soft and self._hits(rect, self._soft, owner))

    def _candidates(self, anchor: QPointF, w: float, h: float, prefer: tuple[float, float], centred: bool):
        """(ring, centre) of the places to try: the anchor itself when the label may cover it (a dimension: the label
        goes on its line), then rings of growing distance from the anchor, each starting from the direction
        ``prefer`` and going alternately to either side of it."""

        if centred:
            yield 0, QPointF(anchor)
        start = math.atan2(prefer[1], prefer[0]) if prefer != (0.0, 0.0) else 0.0
        reach = math.hypot(self.bounds.width(), self.bounds.height())
        ring = 0
        while ring * STEP <= reach:
            gap = 2.0 + ring * STEP  # from the anchor to the nearest side of the label
            for k in range(DIRECTIONS):
                turn = (k + 1) // 2 * (1 if k % 2 else -1)
                angle = start + turn * 2.0 * math.pi / DIRECTIONS
                ux, uy = math.cos(angle), math.sin(angle)
                along = gap + abs(ux) * w / 2.0 + abs(uy) * h / 2.0
                yield ring, QPointF(anchor.x() + ux * along, anchor.y() + uy * along)
            ring += 1

    def place(self, anchor: QPointF, w: float, h: float, prefer: tuple[float, float] = (0.0, 0.0),
              centred: bool = False, owner=None) -> QRectF:
        """The box of a label ``w`` × ``h`` px for ``anchor`` (see the module), added to the labels placed; the line to
        its anchor, if it needs one, is added to ``leaders``. Once a place free of hard obstacles is found, a place
        free of both is looked for only in the next ``SOFT_RINGS`` rings: a label does not go far to spare a shaft."""

        first = fallback = None
        chosen = None
        for ring, centre in self._candidates(anchor, w, h, prefer, centred):
            if fallback is not None and ring > fallback[0] + SOFT_RINGS:
                break
            rect = QRectF(centre.x() - w / 2.0, centre.y() - h / 2.0, w, h)
            if first is None:
                first = rect
            if self._free(rect, soft=True, owner=owner):
                chosen = rect
                break
            if fallback is None and self._free(rect, soft=False, owner=owner):
                fallback = (ring, rect)
        if chosen is None:
            chosen = fallback[1] if fallback is not None else first
        self.labels.append(chosen)
        self._leader(anchor, chosen)
        return chosen

    def _leader(self, anchor: QPointF, rect: QRectF) -> None:
        nearest = QPointF(min(max(anchor.x(), rect.left()), rect.right()),
                          min(max(anchor.y(), rect.top()), rect.bottom()))
        if math.hypot(nearest.x() - anchor.x(), nearest.y() - anchor.y()) > LEADER:
            self.leaders.append(QLineF(anchor, nearest))
