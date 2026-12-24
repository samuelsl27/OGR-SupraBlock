# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The force diagram of a bolt as the views draw it on the model (R02-11, RF-1, RF-1b, RF-2).

The available tensile force along a bolt and the failure mode that limits it at each point are those of
``force_diagram`` of OGR-CoreBlock 008 with the design properties of the standard of the project
(:func:`.blocks._design_properties`): its ordinate where a joint cuts the bolt is the capacity of that bolt in the
result (spec 009), before its orientation efficiency and its shear capacity. That function gives the capacity at given
distances; what is found here is where each mode begins and ends. Between two of the points where a bolt changes (the
start of its bonded length, the distances of the table of a user-defined one) the capacity is the least of straight
lines, so each mode holds in one interval, whose end is found by refining a grid.

Units: distances and lengths in m, forces in kN.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np
from ogr_coreblock.design import NONE
from ogr_coreblock.support import BoltFailure, BoltType, force_diagram
from ogr_coreblock.support.properties import BONDED_LENGTH

from ogr_suprablock.core.support.blocks import FAILURES, _design_properties, design_bolt

#: the types bonded to the rock (OGR-CoreBlock 008, RF-5, RF-6): the grouted dowel along its bonded length, the others
#: along the whole bolt
_BONDED = (BoltType.GROUTED, BoltType.CABLE, BoltType.SPLIT_SET, BoltType.SWELLEX)
#: how far inside an interval its ends are looked at, relative to the length of the bolt: at the very end of a bolt
#: there is no anchorage and no mode, and at a change of mode two of them tie
_INSIDE = 1e-9
#: the points of each grid that narrows the end of a mode
_GRID = 65


class Piece(NamedTuple):
    """A stretch of a bolt where one mode limits its force: the ``failure`` mode (the names of the results, RF-19 of
    spec 009) and its ``points`` (distance from the head, m; force, kN), joined by straight lines."""

    failure: str
    points: tuple[tuple[float, float], ...]

    @property
    def start(self) -> float:
        return self.points[0][0]

    @property
    def end(self) -> float:
        return self.points[-1][0]


def _nodes(kind: int, params: np.ndarray, table: np.ndarray, length: float) -> list[float]:
    """The ends of the bolt and the distances where its capacity may change of slope within one mode."""

    nodes = {0.0, length}
    if kind == BoltType.GROUTED and params[BONDED_LENGTH] < length:
        nodes.add(length - float(params[BONDED_LENGTH]))
    elif kind == BoltType.USER_DEFINED:
        nodes.update(float(d) for d in table[:, 0] if 0.0 < d < length)
    return sorted(nodes)


def diagram_pieces(kind: int, params: np.ndarray, table: np.ndarray, length: float) -> tuple[Piece, ...]:
    """The stretches of the force diagram of a bolt of type ``kind`` with its six ``params``, its ``table`` (K, 2) and
    its ``length``, from the head to the end (R02-11, RF-1); empty when OGR-CoreBlock refuses the bolt."""

    def at(distances) -> tuple[np.ndarray, np.ndarray]:
        found = force_diagram(np.array([kind]), params[None], np.array([length]), np.asarray(distances)[None], table[None])
        return found.capacity[0], found.failure[0]

    if not length > 0.0 or not np.isfinite(at([0.0])[0]).all():
        return ()
    little = _INSIDE * length
    runs: list[tuple[int, list[tuple[float, float]]]] = []
    nodes = _nodes(kind, params, table, length)
    for a, b in zip(nodes, nodes[1:]):
        low, high = a + little, b - little
        start = a
        while high - low > little:
            mode = at([low])[1][0]
            inner, outer = low, high
            if at([high])[1][0] == mode:
                inner = high
            else:
                while outer - inner > 1e-3 * little:
                    grid = np.linspace(inner, outer, _GRID)
                    last = int(np.argmax(at(grid)[1] != mode)) - 1  # the last point before the first of another mode
                    if (grid[last], grid[last + 1]) == (inner, outer):
                        break  # as near as the numbers can tell
                    inner, outer = float(grid[last]), float(grid[last + 1])
            end = b if inner == high else inner
            if end - start > little:  # a tie at one point is no stretch
                first, final = at([low, inner])[0]
                points = [(start, float(first)), (end, float(final))]
                if runs and runs[-1][0] == mode:
                    joined = runs[-1][1]
                    joined.extend(points[1:] if abs(joined[-1][1] - points[0][1]) <= 1e-6 * max(points[0][1], 1.0)
                                  else points)  # a table that starts or ends with a force jumps there
                else:
                    runs.append((int(mode), points))
                start = end
            low = high if inner == high else outer
    return tuple(Piece(FAILURES[BoltFailure(mode)], tuple(points)) for mode, points in runs)


class BoltDrawing:
    """What the views need of the bolt properties of ``project`` to draw its bolts (R02-11): the colour and the name of
    each, the bonded length and the force diagram of a bolt of a property and a length, each worked out once."""

    def __init__(self, project) -> None:
        support = project.section("support")
        self._properties = {p.key: p for p in support.bolt_properties}
        self._standard = getattr(project.section("settings"), "design_standard", NONE)
        self._support = support
        self._design: dict | None = None
        self._pieces: dict[tuple[str, float], tuple[Piece, ...]] = {}

    def colour(self, key: str, default: str) -> str:
        """The colour of the property ``key``; ``default`` when the project no longer has it (RF-1c)."""

        found = self._properties.get(key)
        return default if found is None else found.colour

    def name(self, key: str) -> str | None:
        found = self._properties.get(key)
        return None if found is None else found.name

    def bonded(self, key: str, length: float) -> float:
        """The bonded length of a bolt of ``length``, measured from its end (RF-2): 0 for a type that is not bonded."""

        found = self._properties.get(key)
        if found is None or found.bolt_type not in _BONDED:
            return 0.0
        percent = found.used_bonded_percent()
        if percent is not None:  # R02-17, RF-1b
            return percent / 100.0 * length
        return min(float(found.values()[BONDED_LENGTH]), length) if found.bolt_type == BoltType.GROUTED else length

    def pieces(self, key: str, length: float) -> tuple[Piece, ...]:
        """The force diagram of a bolt of ``length`` of the property ``key`` (RF-1), empty without it (RF-1c)."""

        if key not in self._properties:
            return ()
        where = (key, float(length))
        if where not in self._pieces:
            if self._design is None:
                self._design = _design_properties(self._support, self._standard)
            kind, params, table = design_bolt(self._design, key, float(length))[:3]
            self._pieces[where] = diagram_pieces(kind, np.asarray(params, dtype=float), np.asarray(table, dtype=float),
                                                 float(length))
        return self._pieces[where]

    def largest(self, bolts) -> float:
        """The largest force of the diagrams of ``bolts``, pairs (property, length), kN; 0 without any."""

        return max((force for key, length in set(bolts) for piece in self.pieces(key, length)
                    for _x, force in piece.points), default=0.0)
